"""Read-only first contact and next steps from the active job's actual evidence."""
import contextlib
import io
import json
from pathlib import Path
import sys

from common import load
from cubism_sdk import URL
from intake import identify
from teacher_assets import MODELS, REPO

GOALS = {
    "full": "立绘 → 分层与可重建资料、VTS 动作包、演示视频",
    "psd": "立绘 → 分层 PSD、原尺寸部件和遮挡检查",
    "from-psd": "分层 PSD → 验层、绑定、VTS 动作包和演示视频",
    "model": "立绘 → VTS 动作包和绑定资料，视频只用于内部验证",
    "video": "已有模型 → 检查已有动作、编排、回放和交付",
}
STAGES = {
    "matte": ("确认母图与抠图", "看发丝、指缝与袖口在深浅底上的边缘。", "parts.md"),
    "ownership": ("确认部件前后关系", "从发根追到发梢，检查手指前后被遮住的发片。", "parts.md"),
    "m0": ("检查前发总成", "单独看刘海、鬓发和耳边，检查有无混入脸或衣服。", "parts.md"),
    "split": ("检查分层和补画", "逐层移开复核接缝，以同画布回读 PSD 和质检报告。", "parts.md"),
    "build": ("绑定和编译", "逐项验证头、眼、嘴、手指和发片，检查衣服是否串动。", "rig-motion.md"),
    "release": ("核对基础模型包", "打包前审查模型，基础包还需加入实际待机动作。", "release.md"),
    "model_input": ("读取现有模型", "回读实际控制、贴图、待机及物理，区分缺绑定和缺动作。", "performance.md"),
    "movie": ("制作并验证表演", "按真实手数和控制制作动作，解码视频并从交付 ZIP 重新回放。", "performance.md"),
}
WELCOME = [
    "发一张立绘，我会检查分层、绑定和动作，交付 VTube Studio 模型包与演示视频。",
    "已有分层 PSD 可以直接发。已有模型请给完整目录或 ZIP，单个 .moc3 缺少贴图和配置。",
    "也可以直接说「只拆 PSD」「先查环境」「继续上次」「修手边白线」。",
]
REPAIRS = {
    "nonmonotonic_mouth": "逐档查看嘴巴张开的顺序，核对闭嘴线、唇线与口腔遮罩。",
    "tha4_teacher_mismatch": "用相同姿态并排看教师与模型，先关闭物理定位头脸偏差，再独立检查头发与衣服。",
    "mouth_mask": "检查口腔遮罩和裁切关系，再回读 PSD。",
}


def guide_args(p, routes):
    p.add_argument("--source", type=Path, help="立绘、PSD、模型目录、入口文件或 ZIP")
    p.add_argument("--job", type=Path, help="已有任务目录，或配合 --begin 创建新版本")
    p.add_argument("--resume", type=Path, nargs="?", const=Path("jobs"),
                   help="只读查找当前项目 jobs 下的任务，也可指定工程父目录")
    p.add_argument("--target", choices=routes)
    p.add_argument("--begin", action="store_true", help="在新的 --job 目录登记 --source，默认只读")
    p.add_argument("--brief", help="本轮用户确认的目标与约束")
    p.add_argument("--tier", choices=("head", "fullbody"), default="fullbody")
    p.add_argument("--probe-teacher", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(easy=None, live=None, device=None, shot_only=False)


def resume_job(a, routes):
    """Inspect standard task locations, never pick the most recent file by timestamp."""
    if a.job or a.source or a.begin or a.target or a.brief:
        raise ValueError("查找续作时单独使用 guide --resume [工程父目录]。知道版本路径时用 --job。")
    root = a.resume.expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"没找到工程目录 {root}。请提供曾经使用的工作区或包含 job.json 的版本目录。")
    found, issues = [], []
    for pattern in ("job.json", "*/job.json", "*/*/job.json"):
        for path in sorted(root.glob(pattern)):
            if not path.resolve().is_relative_to(root) or not path.is_file():
                continue
            try:
                j = load(path)
                if (j["schema"] != 1 or j["target"] not in routes or not isinstance(j["reviews"], list)
                        or not isinstance(j["source"]["path"], str)):
                    raise ValueError("无法识别的任务记录")
                found.append(dict(job=str(path.parent), target=j["target"], reviewed=len(j["reviews"])))
            except (KeyError, TypeError, ValueError, OSError) as exc:
                issues.append(f"{path} · {exc}")
    if len(found) == 1 and not issues:
        return Path(found[0]["job"])
    hint = ("找到多个版本。按已确认的角色和版本选定后使用 guide --job，不能凭修改时间决定。"
            if len(found) > 1 else "请核对工作区和任务记录，指定含 job.json 的版本目录。")
    if a.json:
        print(json.dumps(dict(candidates=found, issues=issues, next=hint), ensure_ascii=False, indent=2))
    else:
        print(hint)
        for option in found:
            print(f'  {option["job"]}　{GOALS[option["target"]]}　已登记 {option["reviewed"]} 项')
        for warning in issues:
            print("记录异常　" + warning)
    return None


def current_step(job, j, stage):
    """Suggest a single action, never write a review or assume an existing file passed it."""
    action = None
    if stage is None:
        return "所有登记的验收均已完成，交付前核对用户要求的文件和实机验证范围。", action
    if not job:
        return "提供原始素材后可开始。已有角色请保留整个模型文件夹。", action
    def has(name):
        return (job / name).is_file()
    if stage == "matte":
        if has("p0/art.png"):
            return "查看 p0/matte_preview.png，放大检查发丝和指缝，通过后登记抠图证据。", None
        return "先看原图与透明度。已有正确透明通道时保留原透明度。", "matte"
    if stage == "ownership":
        if has("p1/work/scene_plan.json") and load(job / "p1/work/scene_plan.json").get("ownership_reviewed"):
            return "核对已应用的归属图与母图，登记蒙版和分区证据。", None
        if has("ownership.json"):
            return "逐项核对 ownership.json 的前后关系，确认后应用。", "apply"
        if has("p1/work/ownership.template.json"):
            return "根据模板和当前角色填写 ownership.json。先查手、耳朵和前发交界。", None
        if has("gen/id01/plate.png"):
            return "确认同尺寸分区图后，使用 --color-id 指向 gen/id01/plate.png 生成计划。", "plan"
        return "准备同画布分区图。缺失处用已选本机工作流补画，检查 ComfyUI 模型和节点。", None
    if stage == "m0":
        if has("p1/work/w1_hair_m0_review.png"):
            return "查看 p1/work/w1_hair_m0_review.png，检查总成是否夹带脸、耳或手。", None
        return "生成前发总成，遇到待补图请求先完成本地补画并核对。", "m0"
    if stage == "split":
        if not has("p1/avatar.psd"):
            if j["target"] == "from-psd" or j.get("source", {}).get("kind") == "psd":
                if not has("raw/inventory.json"):
                    return "读取 PSD 的实际图层、分组、蒙版和同源检查记录。", "inventory"
                inv = load(job / "raw/inventory.json")
                if inv["can_stage"]:
                    return f"发现 {inv['layer_count']} 层和候选清单。核对同源母图后用 adopt 接入副本。", "adopt"
                return f"读取到 {inv['layer_count']} 层。" + " ".join(inv["issues"]) + " 参看 runbook 第 6 节。", None
            return "按已审过的分区拆层，按需在原图坐标补画。", "split"
        if not has("p1/qc/qc_report.json") or not has("p1/edges/report.json"):
            return "检查边缘精修和回读记录，缺报告先补齐，避免对同一文件重复精修。", None
        qc = load(job / "p1/qc/qc_report.json")
        if not qc.get("pass"):
            return f"分层检查未通过，先修复 {qc.get('all_errors')} 并回读。", None
        for name, folder in (("hair", "hair_probe"), ("occlusion", "occlusion_review")):
            if not (job / "p1" / folder).exists():
                if name == "occlusion" and not has("p1/work/orig_normalized.png"):
                    return "撤层对照缺少同源母图。请先核实原画来自本版，再放入 p1/work/orig_normalized.png。", None
                return "分别输出发片与撤层检查，逐个查看接点。", name
        return "运行 layers.py 做双底和分层检查，审查后登记 PSD 证据。", None
    if stage == "build":
        if has("build/result.json"):
            problems = []
            for variant, report in load(job / "build/result.json")["variants"].items():
                errors = report["hard_failures"] + report["soft_blocking"]
                if not report["vts_sim_passed"]:
                    errors.append("vts_sim")
                if errors:
                    problems.extend(f"{variant} · {err} {REPAIRS.get(err, '查看对应的模型审核报告。')}" for err in errors)
            return ("\n".join(problems) or "核对 Core 极值、VTS 模拟和真实视觉证据后登记通过的版本。"), None
        if has("build/p2/teacher-runtime.json"):
            failures = load(job / "build/p2/teacher-runtime.json").get("unreliable")
            if failures:
                return f"教师已运行，复核 {failures} 的分层和取景，再重新采样。", None
        if (job / "build").exists():
            return "已存在未完成的构建。核对日志与审查结果，先定位失败阶段，避免覆盖或重复运行。", None
        if has("fit.json"):
            return "检查 fit.json 和角色专用手势绑定，完成教师预检后编译。", "build"
        return "依据已审核的 PSD 生成本次绑定配置。", "profile"
    if stage == "release":
        if (job / "release").exists():
            return "核对基础 ZIP 的模型、贴图、物理与映射，核对后登记。", None
        return "完成模型视觉审查后打基础包。", "package"
    if stage == "model_input":
        if has("neutral/report.json"):
            return "查看 neutral/report.json 与 controls.json，核对手数、独立控制、待机文件和映射后登记。", None
        return "先用官方 Core 读取实际模型，输出可用控制与待机信息。", "inspect"
    if j.get("shot_only"):
        return "只按已指定的镜头制作并检查独立视频，不声明完整动作包已通过。", None
    from delivery import current_paths
    take, delivery, proof = current_paths(job)
    if (delivery / "replay.json").is_file():
        return f"核对 {delivery.name} 中的 ZIP、视频、回放与审片记录，全部通过再登记 movie。", None
    if (delivery / "delivery.json").is_file():
        return "解压已打包模型，回放首尾和动作峰值，与原始渲染逐帧比对。", "replay"
    if (proof / "performance.json").is_file():
        return f"查看 {take.name}/shot/out/loop.mp4 与峰值图。审片通过后附真实笔记交付。", "deliver"
    if (take / "shot/report.json").is_file():
        return "已有渲染报告。先确认检查进程是否结束，若中断可单独补验，无需重新渲染。", "verify"
    if (take / "shot/samples.json").is_file():
        frames = sum(1 for _ in (take / "shot/frames").glob("f*.png"))
        total = len(load(take / "shot/samples.json"))
        return f"检测到 {frames}/{total} 帧。先检查正在运行的渲染进程与日志，不要重复提交。", None
    if take.exists():
        return "已有表演目录。先查运行日志与当前进程，修复中断原因后用 --take 指定新版本。", None
    if has("performance.json"):
        return "按已核对的表演计划回放。没有待机或要改编时显式指定 --scene 或 --motion。", "perform"
    return "根据模型真实参数与可见手数填写 performance.json，指定手和头发的目标与受保护网格。", None

DISPLAY = {
    "THA4_source": "THA4 源码", "THA4_weights": "THA4 五个权重", "teacher_device": "推理设备",
    "teacher_probe": "THA4 双姿态实测", "CUBISM_CORE": "Cubism SDK for Web 的 Core",
    "Easy_teacher_adapter": "Easy 蒸馏脚本版本", "torch": "PyTorch", "node": "Node.js",
    "ffmpeg or imageio_ffmpeg": "FFmpeg", "PIL": "Pillow", "cv2": "OpenCV", "psd_tools": "psd-tools",
}
LATER = {"THA4_source", "THA4_weights", "teacher_device", "teacher_probe", "torch", "Easy_teacher_adapter"}
MEDIA = {"live", "ffmpeg or imageio_ffmpeg"}


def readiness(report, stage):
    checks = report["checks"]
    failed = {k for k, v in checks.items() if not v}
    if report["missing_scripts"]:
        failed.add("EasyVtuberLive2D")
    postponed = set()
    if stage in ("matte", "ownership", "m0", "split"):
        postponed = LATER | MEDIA | {"node", "CUBISM_CORE"}
    if stage in ("build", "model_input", "release"):
        postponed = MEDIA
    if stage in ("movie", "release"):
        postponed |= LATER
    if stage is None:
        postponed = failed
    def names(keys):
        return [DISPLAY.get(k, k) for k in sorted(keys)]
    tools = ("EasyVtuberLive2D", "live", "node", "CUBISM_CORE", "ffmpeg or imageio_ffmpeg",
             "torch", "THA4_source", "THA4_weights", "teacher_probe")
    return dict(ready=names(k for k in tools if checks.get(k) and k not in failed),
                missing_now=names(failed - postponed), missing_later=names(failed & postponed))


def setup_notes(report, health, stage):
    """Separate actionable help from the detailed technical diagnostics in environment."""
    if not (health["missing_now"] or health["missing_later"]):
        return []
    c, result = report["checks"], []
    if not health["missing_now"] and stage in ("matte", "ownership", "m0", "split"):
        result.append("现在能做　先检查母图和分层。后续工具可在绑定或出片前补齐。")
    if not c.get("python>=3.10", True):
        result.append("解释器　先定位 Python 3.10 或更新版本。")
    if (not c.get("EasyVtuberLive2D", True) or not c.get("live", True) or report.get("import_errors")
            or not c.get("ffmpeg or imageio_ffmpeg", True)):
        result.append("可交给 Codex　查找已有项目，按本次目标补齐工具和基础包。无需逐个安装技能。")
    if (report.get("missing_scripts") and c.get("EasyVtuberLive2D")) or not c.get("Easy_teacher_adapter", True):
        result.append("需要修复　现有 Easy 项目缺文件或版本不符。保留原件，检查兼容版本。")
    if not c.get("node", True):
        result.append("模型回放　需要 Node.js，可先检查本机安装。https://nodejs.org/")
    if not c.get("torch", True):
        result.append("可复用　先确认 ComfyUI 使用的 Python 和 PyTorch，避免重新下载。")
    if not c.get("THA4_source", True):
        result.append("绑定用的 THA4 源码　可指定已有项目，或取得兼容版本。\n  " + REPO)
    if not c.get("THA4_weights", True):
        count = len(report.get("teacher", {}).get("missing_weights", []))
        reason = f"还缺 {count} 个文件" if count else "校验未通过"
        result.append(f"THA4 权重　{reason}。有目录或原版 ZIP 可直接给路径。"
                      "下载原版约 610 MB，先确认 CC BY-NC 4.0 许可。\n  " + MODELS)
    if not c.get("teacher_device", True) and c.get("torch"):
        result.append("推理异常　先核对当前 Python、权重与设备，查看诊断记录中的 teacher.error。")
    if not c.get("CUBISM_CORE", True):
        result.append("需要你　已有 Web SDK 请告诉我解压目录。否则请在官网阅读条款并下载 Cubism SDK for Web。\n  " + URL)
    if health["missing_now"]:
        result.append("可以直接说　「$live2d 先复用本机已有工具，帮我补齐当前缺项，再检查一次。」")
    return result


def guide(a, routes, environment, init, validate):
    if a.resume:
        a.job = resume_job(a, routes)
        if not a.job:
            return
    job = a.job.expanduser().resolve() if a.job else None
    j, detected, path = {}, None, None
    if a.begin and (not job or not a.source or not (a.brief or "").strip()):
        raise ValueError("新建任务需要 --job 新目录、--source 素材和 --brief 本轮要求。预检可省略 --begin。")
    if job and job.exists():
        if a.begin or a.source or a.target:
            raise ValueError("检测到已有目录。续作只用 guide --job 目录，换素材请新建版本。")
        if not (job / "job.json").is_file():
            raise ValueError("此目录缺少 job.json。已有模型目录请用 --source，续作请选择含 job.json 的任务目录。")
        j = load(job / "job.json")
        stage = validate(j)
        a.target = j["target"]
        path = Path(j["source"]["path"])
    elif job and not a.begin:
        raise ValueError("找不到已有任务。使用 --source 预检，确认后加 --begin、--job 和 --brief 建档。")
    else:
        if a.source:
            path, detected = identify(a.source)
            if detected == "from-psd" and a.target == "full":
                a.target = "from-psd"
            possible = ("video",) if detected == "video" else (detected, "psd", "model")
            if a.target and a.target not in possible:
                raise ValueError(f"素材与目标不匹配，建议使用 --target {detected}。")
            a.target = a.target or detected
        if not a.target:
            if a.probe_teacher:
                raise ValueError("请先选择完整建模目标 --target full。")
            if a.json:
                print(json.dumps(dict(welcome=WELCOME, routes=GOALS), ensure_ascii=False, indent=2))
            else:
                print("\n".join(WELCOME))
            return
        stage = "split" if detected == "from-psd" else routes[a.target][0]
    # A completed job is checked from its hashes. Opening the result needs no model-building stack.
    report = environment(a) if stage is not None or a.probe_teacher else dict(checks={}, missing_scripts=[])
    if a.begin:
        if not report["checks"].get("PIL"):
            raise ValueError("建档依赖 Pillow。先用 install.py --configure --with-tools 配好环境。")
        with contextlib.redirect_stdout(io.StringIO()):
            init(a)
        j = load(job / "job.json")
        stage = validate(j)
    health = readiness(report, stage)
    title, review, doc = STAGES.get(stage, ("已验收", "交付时标明实际验证范围。", "release.md"))
    next_step, action = current_step(job, j, stage)
    if not path:
        if health["missing_now"]:
            next_step = "复查当前环境，缺项排除前无需提供角色。"
        elif health["missing_later"]:
            next_step = "可先准备素材，进入后续步骤前再复查所需工具。"
        elif a.target in ("psd", "video"):
            next_step = "基础环境检查通过，可以提供" + ("立绘。" if a.target == "psd" else "完整模型目录或 ZIP。")
        elif not report.get("teacher", {}).get("probe"):
            next_step = "基础检查通过。用 doctor --target full --probe-teacher 验证实际推理。"
        else:
            next_step = "已通过双姿态推理与依赖检查。需要补画时再核对 ComfyUI 工作流。"
        action = None
    elif not job:
        next_step = "已识别素材。核对本次目标后用 --begin 在独立版本目录建档，原文件保持不变。"
    info = dict(target=a.target, goal=GOALS[a.target], source=str(path) if path else None,
                job=str(job) if job else None, brief=j.get("brief", a.brief), stage=stage,
                reviewed=[i["stage"] for i in j.get("reviews", [])], title=title, review=review,
                guide="references/" + doc, next=next_step, action=action, **health, environment=report)
    info["setup"] = setup_notes(report, health, stage)
    if j.get("source", {}).get("size"):
        info["canvas"] = j["source"]["size"]
    route = routes[a.target]
    if detected == "from-psd" or j.get("source", {}).get("kind") == "psd":
        route = route[route.index("split"):]
        if a.target == "psd":
            info["goal"] = "已有 PSD → 分层检查、接点和遮挡证据"
        elif a.target == "model":
            info["goal"] = "已有 PSD → VTS 动作包和绑定资料，视频只用于内部验证"
    info["stages"] = route
    if job and not stage and j["reviews"][-1].get("delivery"):
        info["delivery"] = j["reviews"][-1]["delivery"]
    if job and stage == "movie":
        from delivery import current_paths
        info["paths"] = dict(zip(("take", "delivery", "proof"), map(str, current_paths(job))))
    if a.json:
        print(json.dumps(info, ensure_ascii=False, indent=2))
    else:
        print("本次目标　" + info["goal"])
        if path:
            print("素材　" + str(path))
        if job:
            if a.resume:
                print("已定位工程　" + str(job))
            print("进度　" + str(len(info["reviewed"])) + "/" + str(len(route)) + "　" + title)
        for key, label in (("ready", "已检测到"), ("missing_now", "当前缺少"), ("missing_later", "后续需要")):
            if info[key]:
                print(label + "　" + "、".join(info[key]))
        if stage and a.target in ("psd", "video"):
            print("本次不需要 THA4 或 PyTorch。" if a.target == "video" else "本次不需要 THA4、live 或 Web SDK。")
        for step in info["setup"]:
            print(step)
        if "teacher" in report and report["teacher"].get("backend"):
            t = report["teacher"]
            print(("双姿态预检通过　" if t.get("probe") else "候选设备，尚未实测　") + t["backend"])
        print(("补齐后　" if health["missing_now"] else "下一步　") + next_step)
        if job and stage:
            print("验收要点　" + review)
        if "delivery" in info:
            print("交付目录　" + info["delivery"])
        if action:
            print(f'执行者预览　step "{job}" {action}')
    # A guide can succeed while prerequisites for later stages are missing.
    # Keep doctor as the strict environment gate and use the explicit status fields above.
