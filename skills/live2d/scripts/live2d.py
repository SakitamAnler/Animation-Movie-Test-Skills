"""Local job ledger and resumable EasyVtuber commands. No automatic approval."""
import argparse
import contextlib
import importlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from common import load, run_cli, save, sha, tool_root
from cubism_sdk import GUIDE, core_path
from teacher import DEVICES, choose
import teacher_assets as tha

SPLIT = ["matte", "ownership", "m0", "split"]
ROUTES = {"psd": SPLIT, "model": SPLIT + ["build", "release", "movie"],
          "full": SPLIT + ["build", "release", "movie"], "video": ["model_input", "movie"],
          "from-psd": ["split", "build", "release", "movie"]}
ACTIONS = {"matte": ["matte"], "ownership": ["plan", "apply"], "m0": ["m0"],
           "split": ["split", "inventory", "adopt", "hair", "occlusion"], "build": ["profile", "build"],
           "release": ["package"], "model_input": ["inspect"], "movie": ["perform", "verify", "deliver", "replay"]}


def now():
    return datetime.now(timezone.utc).isoformat()


def environment(a):
    checks = {"python>=3.10": sys.version_info >= (3, 10)}
    guidance = []
    broken = {}
    for name in ["PIL", "numpy", "cv2"] + ([] if a.target == "video" else ["scipy", "psd_tools"]):
        try:
            with contextlib.redirect_stdout(sys.stderr):
                importlib.import_module(name)
            checks[name] = True
        except (ImportError, OSError, ValueError, RuntimeError, AttributeError) as exc:
            checks[name] = False
            broken[name] = str(exc)[:400]
    if broken:
        guidance.append("Python 基础包缺失或无法加载 " + ", ".join(broken)
                        + "。核对配置的解释器，再用 install.py --configure --with-tools 补齐。")
    easy = tool_root("easy", a.easy, False)
    movie = "movie" in ROUTES[a.target]
    build = "build" in ROUTES[a.target]
    if not build and (a.probe_teacher or a.device):
        raise ValueError("只有 full、model 或 from-psd 需要 THA4 教师。")
    files = ["core_dump.cjs"] if a.target != "psd" else []
    if movie:
        live = tool_root("live", a.live, False)
        checks["live"] = str(live) if live and (live / "scripts/motion.py").is_file() else False
        checks["ffmpeg or imageio_ffmpeg"] = shutil.which("ffmpeg") or bool(importlib.util.find_spec("imageio_ffmpeg"))
        if not checks["ffmpeg or imageio_ffmpeg"]:
            guidance.append("MP4 编码需要 FFmpeg 或 imageio-ffmpeg，用 --with-tools 补齐。https://ffmpeg.org/")
        files += ["raster.py", "cubism_physics_sim.py"]
    if a.target != "video":
        files += ["psd_packager.py", "p1_hair_probe.py", "p1_occlusion_probe.py", "env_doctor.py",
                  "review_plan.py", "p0_matte_defringe.py", "p1_parse_color_id.py", "p1_pipeline.py"]
    if build:
        files += ["package_vts.py", "workflow.py", "p2_distill_cli.py", "teacher_probe.py"]
        if easy:
            from teacher_build import checked_source, SCRIPTS
            try:
                for filename in SCRIPTS:
                    checked_source(easy / "scripts", filename)
                checks["Easy_teacher_adapter"] = True
            except (ValueError, OSError) as exc:
                checks["Easy_teacher_adapter"] = False
                guidance.append(f"{exc} 用 --easy 指向兼容版本。https://github.com/yuyuyzl/EasyVtuberLive2D/tree/15f60358a878a5ebeaee89d645e5e307fd337067")
        root, folder = tha.assets()
        absent = tha.missing(folder)
        checks["THA4_source"] = bool(root and (root / tha.MODE).is_file())
        checks["THA4_weights"] = not absent
        teacher = dict(source=str(root) if root else None, weights=str(folder) if folder else None,
                       missing_weights=absent, comfy_python=os.getenv("COMFY_PYTHON"))
        if not checks["THA4_source"]:
            guidance.append(f"THA4 源码缺失。指向含 {tha.MODE} 的 --tha4 目录。{tha.REPO}")
        if absent:
            guidance.append(f"缺少 {', '.join(absent)}。用 --tha4-weights 指定目录或原版 ZIP。{tha.MODELS}")
        if absent or not checks["THA4_source"]:
            guidance.append("如需下载，在安装时显式加 --with-tha4（权重约 610 MB，CC BY-NC 4.0）。")
        try:
            probe = a.probe_teacher and checks["THA4_source"] and not absent
            with contextlib.redirect_stdout(sys.stderr):
                teacher.update(choose(a.device, probe=probe))
            checks["torch"] = True
            if teacher["backend"] == "cpu":
                guidance.append("当前选择 CPU，完整采样耗时较长。")
        except (RuntimeError, ImportError, OSError, AssertionError, ValueError, AttributeError) as exc:
            teacher["error"] = str(exc)
            checks["torch"] = "torch" in sys.modules
            if isinstance(exc, tha.WeightError):
                checks["THA4_weights"] = False
                guidance.append("校验失败，请用 --tha4-weights 指定原版 ZIP 或完整权重目录。")
            elif not checks["torch"]:
                guidance.append("请检查 ComfyUI 实际使用的 Python 和 PyTorch。可用 --comfy-python 复用。https://pytorch.org/get-started/locally/")
            else:
                guidance.append("检查 teacher.error 和设备后端。可在相同环境加 --device cpu --probe-teacher 交叉验证。")
        checks["teacher_device"] = "backend" in teacher
        if a.probe_teacher:
            checks["teacher_probe"] = bool(teacher.get("probe"))
    if a.target != "psd":
        checks["node"] = shutil.which("node")
        checks["CUBISM_CORE"] = core_path(os.getenv("CUBISM_CORE")) is not None
    checks["EasyVtuberLive2D"] = str(easy) if easy else False
    missing = [f for f in files if not easy or not (easy / "scripts" / f).is_file()]
    report = dict(target=a.target, interpreter=sys.executable, checks=checks, missing_scripts=missing)
    if broken:
        report["import_errors"] = broken
    if build:
        report["teacher"] = teacher
    if not easy:
        guidance.append("EasyVtuberLive2D 用于分层、编译和模型回读。--easy 或 --with-tools · https://github.com/yuyuyzl/EasyVtuberLive2D")
    elif missing:
        guidance.append("EasyVtuberLive2D 脚本不全。检查 missing_scripts，或用 --easy 指向完整的兼容版本。")
    if movie and not checks["live"]:
        guidance.append("live 用于编排与出片。--live 或 --with-tools · https://github.com/vibe-motion/live")
    if a.target != "psd" and not checks["node"]:
        guidance.append("模型回读需 Node.js · https://nodejs.org/")
    if guidance:
        report["next_steps"] = guidance
    if checks.get("CUBISM_CORE") is False:
        report["CUBISM_CORE_help"] = GUIDE.splitlines()
    return report


def doctor(a):
    report = environment(a)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not all(report["checks"].values()) or report["missing_scripts"]:
        raise SystemExit(2)


def fingerprint(file):
    path = Path(file).resolve(strict=True)
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"Missing or empty evidence: {path}")
    return {"path": str(path), "sha256": sha(path)}


def has_psd(j):
    return j["target"] == "from-psd" or j["source"].get("kind") == "psd"


def job_route(j):
    route = ROUTES[j["target"]]
    return route[route.index("split"):] if has_psd(j) else route


def init(a):
    from PIL import Image
    from intake import identify, import_zip
    job = a.job.resolve()
    if job.exists():
        raise ValueError(f"任务目录已存在。使用 guide --job \"{job}\" 继续或指定新的版本目录。")
    path, detected = identify(a.source)
    if detected == "from-psd" and a.target == "full":
        a.target = "from-psd"
    if (a.target == "video") != (detected == "video"):
        raise ValueError("模型请用 video，立绘请用 full，分层 PSD 请用 from-psd。")
    archive = None
    if path.suffix.lower() == ".zip":
        path, archive = import_zip(path, job)
    source = fingerprint(path)
    if archive:
        source["archive"] = archive
    p = Path(source["path"])
    if a.target == "video":
        if not p.name.endswith(".model3.json"):
            raise ValueError("video requires a model3.json")
        from check_bundle import resources
        source["resources"] = resources(p)["files"]
    else:
        with Image.open(p) as im:
            if (detected == "from-psd") != (im.format == "PSD") or (a.target == "from-psd" and im.format != "PSD"):
                raise ValueError("Choose from-psd for an existing PSD")
            if im.getexif().get(274, 1) != 1:
                raise ValueError("Resolve EXIF orientation into a separate approved master first")
            source.update(size=list(im.size), mode=im.mode)
    if not archive:
        job.mkdir(parents=True, exist_ok=False)
    if detected == "from-psd":
        source["kind"] = "psd"
        (job / "raw").mkdir()
        shutil.copyfile(p, job / "raw/avatar.psd")
    j = dict(schema=1, created=now(), target=a.target, source=source, tier=a.tier,
             brief=a.brief, shot_only=a.shot_only, reviews=[], prior_reviews=[])
    save(job / "job.json", j)
    print(job, "→", job_route(j)[0])


def validate(j):
    route = job_route(j)
    if fingerprint(j["source"]["path"]) != {k: j["source"][k] for k in ("path", "sha256")}:
        raise ValueError("Source changed. Start a new revision.")
    if j["source"].get("resources"):
        from check_bundle import resources
        if resources(j["source"]["path"])["files"] != j["source"]["resources"]:
            raise ValueError("Model resources changed. Start a new revision.")
    for i, review in enumerate(j["reviews"]):
        if review["stage"] != route[i] or not review["files"]:
            raise ValueError("Invalid review order")
        for old in review["files"]:
            path = Path(old["path"])
            if not path.is_file() or sha(path) != old["sha256"]:
                raise ValueError(f"Stale evidence at {route[i]}: {path}. Reopen {route[i]} or fork a revision.")
    return next(iter(route[len(j["reviews"]):]), None)


def command(j, job, easy, act, device=None):
    p1, art = job / "p1", job / "p0/art.png"
    work, build = p1 / "work", job / "build"
    tag, psd = "avatar", p1 / "avatar.psd"
    variant = next((r.get("variant", tag) for r in j["reviews"] if r["stage"] == "build"), tag)
    if variant not in ("avatar", "avatar_transbrow"):
        raise ValueError("Unknown package variant")
    manifest = p1 / "layers_manifest_avatar.json"
    gen = ["--backend", "manual", "--input", art, "--tier", j["tier"],
           "--short-edge", str(min(j["source"].get("size", [0])))]
    split = ["p1_pipeline.py", *gen, "--out-dir", p1, "--tag", tag, "--quality", "balanced", "--concurrency", "1"]
    cmds = {
        "matte": ["p0_matte_defringe.py", "--input", j["source"]["path"], "--out", art,
                  "--preview", job / "p0/matte_preview.png", "--mode", "auto"],
        "plan": ["p1_parse_color_id.py", *gen, "--work-dir", work],
        "apply": ["review_plan.py", work, job / "ownership.json"],
        "m0": [*split, "--stop-after", "wave1a"],
        "split": split,
        "hair": ["p1_hair_probe.py", "--psd", psd, "--out", p1 / "hair_probe"],
        "occlusion": ["p1_occlusion_probe.py", "--psd", psd, "--manifest", manifest,
                      "--orig", work / "orig_normalized.png", "--out", p1 / "occlusion_review"],
        "profile": ["workflow.py", "fit-profile", p1, tag, job / "fit.json"],
        "package": ["package_vts.py", "--model-dir", build / "p3" / ("model_" + variant),
                    "--audit", build / "review" / variant / "audit.json", "--reviewed", "--out", job / "release"],
    }
    if act == "build":
        cmds[act] = ["workflow.py", "build", p1, tag, build, "--profile", job / "fit.json",
                     "--reviewed-psd", sha(psd), "--gpu-fraction", ".22", "--transbrow", "auto"]
    cmd = cmds[act]
    prefix = [sys.executable]
    if act == "build":
        prefix.append(str(Path(__file__).with_name("teacher_build.py").resolve()))
        if device:
            prefix.extend(["--device", device])
        if (job / "gestures.json").exists():
            prefix.extend(["--gestures", str(job / "gestures.json")])
    return [*prefix, str(easy / "scripts" / cmd[0]), *map(str, cmd[1:])]


def verified_build(job, variant):
    from check_bundle import resources
    root = job / "build"
    report = root / "result.json"
    data = load(report)
    if data["source_sha256"] != {"psd": sha(job / "p1/avatar.psd"),
                                 "manifest": sha(job / "p1/layers_manifest_avatar.json")}:
        raise ValueError("Stale build source")
    selected = data["variants"][variant]
    if selected["hard_failures"] or selected["soft_blocking"] or not selected["vts_sim_passed"]:
        raise ValueError("Unresolved build failures, inspect result.json")
    review = root / "review" / variant
    folder = root / "p3" / ("model_" + variant)
    model = folder / (variant + ".model3.json")
    records = [report, folder / "build_report.json", review / "audit.json",
               review / "extended.json", review / "vts_sim.json"]
    records.extend(folder / name for name in resources(model, True)["files"])
    return records


def verify_archive(job, variant):
    from check_bundle import resources
    folder = job / "build/p3" / ("model_" + variant)
    files = resources(folder / (variant + ".model3.json"), True)["files"]
    archive = job / "release" / (variant + "_VTS.zip")
    import hashlib
    with zipfile.ZipFile(archive) as bundle:
        expected = {folder.name + "/" + k: v for k, v in files.items()}
        if sorted(bundle.namelist()) != sorted(expected):
            raise ValueError("ZIP runtime file list differs from reviewed model")
        for name, digest in expected.items():
            if hashlib.sha256(bundle.read(name)).hexdigest() != digest:
                raise ValueError("Changed archive entry: " + name)
    return archive


def verify_performance(job, j, directory):
    directory = directory.resolve()
    evidence = directory/"delivery.json"
    record = load(evidence)
    movie, package = directory/"performance.mp4", directory/"VTS-with-idle.zip"
    if not record.get("visual_review") or record.get("visual_review_required", True):
        raise ValueError("Full performance still needs a visual review")
    if not record.get("checks") or record.get("decoded_frames", 0) < 2:
        raise ValueError("Missing movement or video evidence")
    if sha(movie) != record["movie_sha256"] or sha(package) != record["archive_sha256"]:
        raise ValueError("Movie or VTS package changed after approval")
    if j["target"] == "video":
        from check_bundle import resources
        digest = resources(j["source"]["path"])["moc_sha256"]
    else:
        variant = next(r["variant"] for r in j["reviews"] if r["stage"]=="build")
        digest = sha(job/"build/p3"/("model_"+variant)/(variant+".moc3"))
    if digest != record["moc_sha256"]:
        raise ValueError("Performance is from another model")
    return [movie, package, evidence]


def existing_alpha(j, job, execute):
    from PIL import Image
    if not execute:
        print("Preserve existing alpha and prepare three background previews")
        return
    folder = job / "p0"
    folder.mkdir(exist_ok=True)
    with Image.open(j["source"]["path"]) as src:
        image = src.convert("RGBA")
    lo, hi = image.getchannel("A").getextrema()
    if lo == 255 or hi == 0:
        raise ValueError("Source has no usable transparency")
    sheet = Image.new("RGB", (image.width * 3, image.height))
    for i, color in enumerate(("#141722", "#24b292", "#f7f5f1")):
        tile = Image.new("RGB", image.size, color)
        tile.paste(image, mask=image.getchannel("A"))
        sheet.paste(tile, (i * image.width, 0))
    with (folder / "art.png").open("xb") as f:
        image.save(f, format="PNG")
    sheet.save(folder / "matte_preview.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    from guidance import guide_args
    guide_args(sub.add_parser("guide", help="根据素材和任务记录给出中文引导，不自动安装或生图"), ROUTES)
    for mode in ("doctor", "init", "status", "review", "reopen", "step"):
        p = sub.add_parser(mode)
        if mode != "doctor":
            p.add_argument("job", type=Path)
        if mode in ("doctor", "init"):
            p.add_argument("--target", choices=ROUTES, default="full")
        if mode in ("doctor", "step"):
            p.add_argument("--easy")
            p.add_argument("--device", choices=DEVICES, help="THA4 device for this check or build")
        if mode == "doctor":
            p.add_argument("--live")
            p.add_argument("--probe-teacher", action="store_true", help="Verify weights and run two real THA4 poses")
        if mode == "init":
            p.add_argument("--shot-only", action="store_true", help="Explicitly requested isolated camera or expression shot only")
            p.add_argument("--source", required=True)
            p.add_argument("--tier", choices=["head", "fullbody"], default="fullbody")
            p.add_argument("--brief", required=True)
        if mode in ("review", "reopen"):
            p.add_argument("stage")
            p.add_argument("--note", required=True)
        if mode == "review":
            p.add_argument("--delivery", type=Path, help="Checked performance delivery directory")
            p.add_argument("--files", nargs="+", required=True, type=Path)
            p.add_argument("--variant", choices=["avatar", "avatar_transbrow"])
        if mode == "step":
            p.add_argument("action", choices=sum(ACTIONS.values(), []))
            p.add_argument("--execute", action="store_true")
            p.add_argument("--color-id", type=Path, help="Full-canvas Color-ID for plan")
            p.add_argument("--master", type=Path, help="Same-canvas source PNG for the adopt step")
            p.add_argument("--trace-crops", action="store_true", help="Record full-size parents and exact crop boxes")
            p.add_argument("--keep-alpha", action="store_true", help="Preserve an approved transparent source")
            p.add_argument("--visual-review-complete", action="store_true")
            p.add_argument("--note", help="审片记录，正式打包时必填")
            p.add_argument("--take", type=Path, help="本轮表演的独立目录，默认为任务目录下 perform01")
            p.add_argument("--delivery", type=Path, help="最终交付目录，默认为任务目录下 delivery")
            p.add_argument("--live", help="已验证的 live 项目路径")
            p.add_argument("--size", nargs=2, type=int, default=[1440,1440])
            p.add_argument("--fps", type=int, choices=[15,20,30,60], default=60)
            source = p.add_mutually_exclusive_group()
            source.add_argument("--scene", type=Path)
            source.add_argument("--motion", type=Path)
    a = parser.parse_args()
    if a.mode == "guide":
        from guidance import guide
        return guide(a, ROUTES, environment, init, validate)
    if a.mode == "doctor":
        return doctor(a)
    if a.mode == "init":
        if a.shot_only and a.target != "video":
            raise ValueError("Only use --shot-only for a scoped video request")
        return init(a)
    job = a.job.resolve()
    ledger = job / "job.json"
    j = load(ledger)
    if a.mode == "reopen":
        i = [r["stage"] for r in j["reviews"]].index(a.stage)
        j["prior_reviews"].append(dict(time=now(), reason=a.note, invalidated=j["reviews"][i:]))
        j["reviews"] = j["reviews"][:i]
        save(ledger, j)
    stage = validate(j)
    if a.mode == "step":
        if a.device and a.action != "build":
            raise ValueError("--device 只适用于建模阶段的 build。")
        if a.action not in ACTIONS.get(stage, []) or (has_psd(j) and a.action == "split"):
            raise ValueError(f"Cannot execute {a.action} at {stage}")
        if a.master and a.action != "adopt":
            raise ValueError("--master 只用于 adopt 接入同源母图。")
        if a.action in ("inventory", "adopt"):
            if not has_psd(j):
                raise ValueError("inventory 和 adopt 仅用于已有 PSD。")
            from psd_input import run_psd_step
            return run_psd_step(a, j, job)
        if stage in ("model_input", "movie"):
            from delivery import run_step
            return run_step(a, j, job)
        if a.keep_alpha:
            if a.action != "matte" or a.trace_crops or a.color_id:
                raise ValueError("--keep-alpha only applies to matte")
            return existing_alpha(j, job, a.execute)
        if a.action == "matte":
            from PIL import Image
            with Image.open(j["source"]["path"]) as src:
                if src.convert("RGBA").getchannel("A").getextrema()[0] < 255:
                    raise ValueError("Source contains alpha. Review it and use --keep-alpha or prepare a separate master.")
        easy = tool_root("easy", a.easy)
        cmd = command(j, job, easy, a.action, a.device)
        if a.trace_crops:
            if a.action not in ("m0", "split"):
                raise ValueError("--trace-crops requires m0 or split")
            cmd = [sys.executable, str(Path(__file__).with_name("native.py").resolve()), "_trace",
                   cmd[1], str(job / "native"), *cmd[2:]]
        if a.color_id:
            if a.action != "plan":
                raise ValueError("--color-id only applies to plan")
            cmd.extend(["--color-id-image", str(a.color_id.resolve(strict=True))])
        print(json.dumps(cmd, ensure_ascii=False), flush=True)
        if a.execute:
            if a.action == "package" and not a.visual_review_complete:
                raise ValueError("Packaging requires --visual-review-complete after upstream audits and visual checks")
            if a.action == "matte":
                (job / "p0").mkdir(exist_ok=True)
            result = subprocess.run(cmd, cwd=easy, env=dict(os.environ, NB3_BACKEND="manual"))
            raise SystemExit(result.returncode)
        return
    if a.mode == "review":
        if stage != a.stage or not a.note.strip():
            raise ValueError(f"Expected {stage} with review notes")
        files = {f.resolve() for f in a.files}
        if a.variant and stage != "build":
            raise ValueError("Choose the package variant at build review")
        required = {"matte": ["p0/art.png"], "ownership": ["ownership.json", "p1/work/color_id_masks.npz"],
                    "m0": ["p1/work/w1_hair_m0_review.png"],
                    "split": ["p1/avatar.psd", "p1/layers_manifest_avatar.json", "p1/avatar_closed_mouth_composite.png",
                              "p1/edges/report.json", "p1/qc/qc_report.json"]}
        targets = [job / name for name in required.get(stage, [])]
        extra = {}
        if stage == "model_input":
            from delivery import checked_neutral
            targets.extend(checked_neutral(job / "neutral", j["source"]))
        if stage == "build":
            extra["variant"] = a.variant or "avatar"
            targets.extend(verified_build(job, extra["variant"]))
            if (job / "gestures.json").is_file():
                name = extra["variant"]
                digest = sha(job / "build/p3" / ("model_" + name) / (name + ".moc3"))
                binding = job / "build/gesture-evidence" / ("bindings-" + digest[:16] + ".json")
                if load(binding)["profile"] != load(job / "gestures.json"):
                    raise ValueError("Gesture controls changed after build")
                targets.extend([binding, job / "gestures.json"])
        if stage == "release":
            targets.append(verify_archive(job, j["reviews"][-1]["variant"]))
        if stage == "movie" and not j.get("shot_only", False):
            from delivery import checked_replay, current_paths
            dest = (a.delivery or current_paths(job)[1]).resolve()
            targets.extend(verify_performance(job, j, dest))
            targets.extend(checked_replay(dest))
            extra["delivery"] = str(dest)
        files.update(targets)
        if ledger in files:
            raise ValueError("The ledger cannot be its own evidence")
        if stage == "matte":
            from PIL import Image
            with Image.open(job / "p0/art.png") as im:
                if list(im.size) != j["source"]["size"] or "A" not in im.getbands():
                    raise ValueError("Matte must match master dimensions and include alpha")
        if stage == "ownership":
            plan = load(job / "p1/work/scene_plan.json")
            if (load(job / "ownership.json").get("reviewed") is not True
                    or plan.get("ownership_reviewed") is not True
                    or plan["ownership_sha256"] != sha(job / "p1/work/color_id_masks.npz")
                    or plan["input_sha256"] != sha(job / "p0/art.png")):
                raise ValueError("Review ownership.json and apply it to the current masks first")
        if stage == "split" and load(job / "p1/layers_manifest_avatar.json")["canvas"] != j["source"]["size"]:
            raise ValueError("Manifest does not match master canvas")
        if stage == "split":
            edge = load(job / "p1/edges/report.json")
            if not edge["roundtrip"] or edge["psd_sha256"] != sha(job / "p1/avatar.psd"):
                raise ValueError("P1.5 roundtrip failed or is stale")
            qc = load(job / "p1/qc/qc_report.json")
            if not qc.get("pass") or qc.get("all_errors"):
                raise ValueError(f"分层验收尚未通过，请检查 p1/qc/qc_report.json {qc.get('all_errors')}")
        j["reviews"].append(dict(time=now(), stage=stage, note=a.note,
                                 files=[fingerprint(p) for p in sorted(files)], **extra))
        save(ledger, j)
        stage = validate(j)
    excluded = {"split"} if has_psd(j) else {"inventory", "adopt"}
    steps = [v for v in ACTIONS.get(stage, []) if v not in excluded]
    print(json.dumps(dict(target=j["target"], brief=j["brief"], next_review=stage, actions=steps,
                          reviewed=[r["stage"] for r in j["reviews"]]), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run_cli(main)
