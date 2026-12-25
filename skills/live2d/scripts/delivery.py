"""Job-aware Core inspection, performance production and real archive playback."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

from check_bundle import resources
from common import inside, load, save, sha, tool_root
from intake import import_zip
from motion3_source import idle_path

HERE = Path(__file__).resolve().parent
VTS_GUIDE = "https://github.com/DenchiSoft/VTubeStudio/wiki/Loading-your-own-Models"


def model_path(j, job):
    if j["target"] == "video":
        return Path(j["source"]["path"])
    variant = next(r["variant"] for r in j["reviews"] if r["stage"] == "build")
    return job / "build/p3" / ("model_" + variant) / (variant + ".model3.json")


def current_paths(job):
    """Read the last explicitly selected take. A new revision must not reuse another take's proof."""
    marker = job / "current-take.json"
    data = load(marker) if marker.is_file() else {}
    take = Path(data.get("take", job / "perform01")).resolve()
    return take, Path(data.get("delivery", job / "delivery")).resolve(), Path(data.get("proof", take / "proof")).resolve()


def checked_neutral(out, source):
    report = load(out / "report.json")
    if (report["files"] != source["resources"] or not report["core"]["bound_to_moc"]
            or report["core"]["flips"] or not report["core"]["frames"]
            or load(out / "poses.json")[0] != {}):
        raise ValueError("中立姿态或模型资源不匹配，重新读取当前模型。")
    files = [out / name for name in ("report.json", "poses.json", "ranges.json")]
    if (out / "controls.json").is_file():
        files.append(out / "controls.json")
    return files


def inspect(model, job, j, easy):
    poses = job / "neutral-poses.json"
    if poses.exists() and load(poses) != [{}]:
        raise ValueError("neutral-poses.json 已有其他内容，请先保留旧版本。")
    save(poses, [{}])
    out = job / "neutral"
    subprocess.run([sys.executable, HERE / "shot.py", "--model", model, "--out", out,
                    "--poses", poses, "--easy", easy], check=True)
    checked_neutral(out, j["source"])
    data, bundle = load(out / "core.json"), load(out / "report.json")
    moves, issues = [], []
    idle = None
    if len(bundle["vts"]) != 1:
        issues.append("缺少唯一匹配的 .vtube.json。先核对 VTS 配置与模型入口，再制作完整运行包。")
    else:
        ref = load(inside(model.parent, bundle["vts"][0]))
        if not ref.get("ParameterSettings"):
            issues.append("缺少 VTS 参数映射，先核对参数范围和输入。")
        idle = ref["FileReferences"].get("IdleAnimation")
        if idle:
            moves = [c["Id"] for c in load(inside(model.parent, idle))["Curves"] if c["Target"] == "Parameter"]
        else:
            issues.append("没有待机文件，按模型参数编排新动作，使用 --scene 或 --motion。")
    ranges = load(out / "ranges.json")
    result = dict(moc_sha256=bundle["moc_sha256"], parameters=ranges, canvas=data["info"]["canvas"],
                  drawables=[d["id"] for d in data["meta"]], idle=idle, idle_parameter_ids=moves,
                  missing=issues, note="参数存在不代表画面有动作。结合母图设置可见手数与独立网格检查。")
    save(out / "controls.json", result)
    print(f"官方 Core 回读通过。{len(ranges)} 个参数，{len(result['drawables'])} 个网格，"
          f"待机文件引用 {len(moves)} 个参数。详情见 neutral/controls.json。")
    for issue in issues:
        print(issue)


def evidence(delivery):
    record = load(delivery / "delivery.json")
    if (not record.get("visual_review") or record.get("visual_review_required", True)
            or not record.get("checks") or record["decoded_frames"] < 2
            or record["archive_sha256"] != sha(delivery / "VTS-with-idle.zip")
            or record["movie_sha256"] != sha(delivery / "performance.mp4")):
        raise ValueError("交付包、视频或审片记录已改变，不能沿用上一次的证据。")
    return record


def replay_indices(record):
    indices = {0, record["decoded_frames"] - 1}
    for case in record["checks"]:
        indices.update((case["lo"], case["hi"]))
    if any(not isinstance(i, int) or not 0 <= i < record["decoded_frames"] for i in indices):
        raise ValueError("动作检查时间点超出成片范围。")
    return sorted(indices)


def checked_replay(delivery):
    record = evidence(delivery)
    replay = load(delivery / "replay.json")
    if (replay["delivery_sha256"] != sha(delivery / "delivery.json")
            or replay["archive_sha256"] != record["archive_sha256"]
            or replay["motion_sha256"] != record["motion_sha256"]
            or sorted(map(int, replay["frames"])) != replay_indices(record)
            or any(not f["rendered"] or f["rendered"] != f["reopened"] for f in replay["frames"].values())):
        raise ValueError("ZIP 复播记录缺失或已失效，重新执行 replay。")
    return [delivery / "replay.json"]


def replay(delivery, shot, easy, live):
    record = evidence(delivery)
    report, scene = load(shot / "report.json"), load(shot / "scene.json")
    if (report["files"] != record["files"] or report["render"]["sha256"] != record["movie_sha256"]
            or sha(shot / "scene.json") != report["scene_sha256"] or scene["fps"] != record["fps"]
            or report["source"]["source_sha256"] != record["motion_sha256"]):
        raise ValueError("交付模型、动作或视频与指定镜头不符，请核对 --take 和 --delivery。")
    selected = replay_indices(record)
    with tempfile.TemporaryDirectory(prefix="live2d-replay-", dir=delivery.parent) as temp:
        tmp = Path(temp)
        model, src = import_zip(delivery / "VTS-with-idle.zip", tmp / "unpacked")
        bundle = resources(model, True)
        motion, _ = idle_path(model, bundle)
        if (src["sha256"] != record["archive_sha256"] or bundle["files"] != record["files"]
                or sha(motion) != record["motion_sha256"] or bundle["moc_sha256"] != record["moc_sha256"]):
            raise ValueError("从交付包重新打开的资源与审片时不同。")
        out = tmp / "played"
        subprocess.run([sys.executable, HERE / "shot.py", "--model", model, "--out", out,
                        "--easy", easy, "--live", live, "--idle", "--fps", str(scene["fps"]),
                        "--size", *map(str, scene["size"]), "--frames", ",".join(map(str, selected))], check=True)
        played = load(out / "report.json")
        if (played["sampled_indices"] != selected or played["files"] != record["files"]
                or played["source"]["source_sha256"] != record["motion_sha256"]
                or not played["core"]["bound_to_moc"] or played["core"]["flips"]):
            raise ValueError("重新打开后 Core 或待机动作与成片不一致。")
        frames = {}
        for index in selected:
            name = f"frames/f{index:03d}.png"
            original, repeated = sha(shot / name), sha(out / name)
            if not original or original != repeated:
                raise ValueError(f"复播第 {index} 帧不同，检查待机、贴图、物理和相同的渲染环境。")
            frames[str(index)] = dict(rendered=original, reopened=repeated)
    save(delivery / "replay.json", dict(delivery_sha256=sha(delivery / "delivery.json"),
                                        archive_sha256=record["archive_sha256"], motion_sha256=record["motion_sha256"],
                                        size=scene["size"], fps=scene["fps"], frames=frames))
    checked_replay(delivery)
    instructions = (
        "# 先看动作，再导入模型\n\n"
        f"打开 performance.mp4 看完整循环。成片共 {record['decoded_frames']} 帧，每秒 {record['fps']} 帧。"
        f"已从交付 ZIP 重新载入模型和待机动作，核对首尾与动作峰值共 {len(frames)} 帧。\n\n"
        "1. 解压 VTS-with-idle.zip，保留整个角色目录和贴图子目录。\n"
        "2. 在 VTube Studio 中打开 Live2DModels 文件夹，将解压出的角色目录放入，保留已有同名模型的备份。\n"
        "3. 在模型列表里选择新角色。先观察待机动作，再按需测试跟踪。若动作不同，先核对加载的版本和待机文件。\n\n"
        f"[VTube Studio 官方导入说明]({VTS_GUIDE})\n\n"
        "delivery.json 记录动作检查，replay.json 记录复播结果。这里验证了官方 Core 离线回放，"
        "VTube Studio 实机加载及面捕需要单独验证。\n"
    )
    (delivery / "使用说明.md").write_text(instructions, encoding="utf-8")
    print(f"已从交付 ZIP 复播并比对 {len(frames)} 帧。见 {delivery / 'replay.json'}")


def run_step(a, j, job):
    model = model_path(j, job)
    previous, dest, proof_dir = current_paths(job)
    take = (a.take or previous).resolve()
    delivery = (a.delivery or dest).resolve()
    if take != previous or a.action == "perform":
        proof_dir = take / "proof"
    def remember():
        save(job / "current-take.json", dict(take=str(take), delivery=str(delivery), proof=str(proof_dir)))
    plan = job / "performance.json"
    if j.get("shot_only") and a.action != "inspect":
        raise ValueError("这是单镜头任务。用 shot.py 渲染指定镜头，完整交付另建任务。")
    if a.action != "perform" and (a.scene or a.motion):
        raise ValueError("--scene 和 --motion 只适用于 perform。")
    if not a.execute:
        print(json.dumps(dict(action=a.action, model=str(model), execute=False,
                              plan=str(plan), take=str(take), delivery=str(delivery),
                              review_required=a.action == "deliver"), ensure_ascii=False, indent=2))
        return
    easy = tool_root("easy", a.easy)
    if a.action == "inspect":
        return inspect(model, job, j, easy)
    live = tool_root("live", a.live)
    if a.action == "perform":
        if not plan.is_file():
            raise ValueError("先根据实际模型填写任务目录的 performance.json。见 references/performance.md。")
        if take.exists():
            raise ValueError("表演目录已存在，请检查已有结果或用 --take 指定新版本。")
        if delivery.exists():
            raise ValueError("已有交付包。新表演请用 --delivery 指定新的交付目录，保留旧版。")
        from performance import validate_plan
        control_file = job / "neutral/controls.json"
        controls = load(control_file) if j["target"] == "video" and control_file.is_file() else {}
        validate_plan(load(plan), controls.get("parameters"), controls.get("drawables"))
        bundle = resources(model, True)
        if not (a.scene or a.motion):
            idle_path(model, bundle)
        cmd = [sys.executable, HERE / "performance.py", "produce", "--model", model, "--out", take,
               "--plan", plan, "--easy", easy, "--live", live, "--size", *map(str, a.size), "--fps", str(a.fps)]
        if a.scene:
            cmd.extend(["--scene", a.scene.resolve(strict=True)])
        if a.motion:
            cmd.extend(["--motion", a.motion.resolve(strict=True)])
        remember()
        subprocess.run(cmd, check=True)
        print("请审查实际视频、双手和头发动作峰值。通过后执行 deliver，并附审片记录。")
        return
    runtime = take / "runtime" / ("model_" + model.name.removesuffix(".model3.json")) / model.name
    source = resources(model)["moc_sha256"]
    if a.action == "verify":
        from performance import verify
        if resources(runtime, True)["moc_sha256"] != source:
            raise ValueError("待验证的镜头使用了另一个模型。")
        if proof_dir.exists():
            n = 2
            while (take / f"proof{n:02d}").exists():
                n += 1
            proof_dir = take / f"proof{n:02d}"
        verify(runtime, take / "shot", load(plan), proof_dir, easy)
        remember()
        return
    proof = load(proof_dir / "performance.json")
    if (source != proof["moc_sha256"] or proof["plan_sha256"] != sha(proof_dir / "plan.json")
            or load(plan) != load(proof_dir / "plan.json")):
        raise ValueError("表演证据与本任务的模型或动作检查计划不符。")
    if a.action == "deliver":
        if not a.visual_review_complete or not (a.note or "").strip():
            raise ValueError("正式打包前须实际审片，提供 --visual-review-complete 和 --note 审片记录。")
        from performance import pack
        pack(runtime, proof_dir, take / "shot", delivery, a.note)
        remember()
    replay(delivery, take / "shot", easy, live)
    remember()
