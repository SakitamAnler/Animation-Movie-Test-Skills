"""Install live2d. Only --with-tools and --with-tha4 request network access."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile

from scripts.cubism_sdk import GUIDE, require_core
from scripts import comfy_env, teacher_assets as tha

HERE = Path(__file__).resolve().parent
EASY_REV = "15f60358a878a5ebeaee89d645e5e307fd337067"
LIVE_REV = "dcc5ee8384497c351b725ec1eff23ba17c16377d"
SOURCES = {
    "easy": ("https://github.com/yuyuyzl/EasyVtuberLive2D.git", "scripts/workflow.py", EASY_REV),
    "live": ("https://github.com/vibe-motion/live.git", "scripts/render.py", LIVE_REV),
}
FILESET = {
    ".": "SKILL.md README.md requirements.txt install.py .gitignore .gitattributes",
    "agents": "openai.yaml",
    "references": "casebook.md comfy.md dependencies.md dialogue.md parts.md release.md rig-motion.md runbook.md performance.md start.md",
    "examples": "handoff.md isolation.json parts.csv ph3.api.json poses.json probes.json face-only.json performance.json gestures.json full-scene.json",
    "scripts": "check_bundle.py comfy.py comfy_env.py common.py cubism_sdk.py delivery.py find-local.ps1 guidance.py intake.py layers.py live2d.py native.py ranges.cjs shot.py gestures.py motion3_source.py performance.py psd_input.py teacher.py teacher_assets.py teacher_build.py",
    "tests": "test_workflow.py test_gestures.py test_sdk.py test_runtime.py test_guidance.py",
}


def sources():
    for folder, files in FILESET.items():
        for file in files.split():
            rel = Path(folder) / file
            src = HERE / rel
            if not src.is_file() or not src.resolve().is_relative_to(HERE):
                raise ValueError("Bad or missing release file: " + str(rel))
            yield rel


def run(*args):
    subprocess.run(list(map(str, args)), check=True)


def checkout(path, url, revision, marker):
    if path.exists():
        return
    with tempfile.TemporaryDirectory(dir=path.parent, prefix="fetch-") as tmp:
        clone = Path(tmp) / "repo"
        run("git", "clone", "--no-checkout", url, clone)
        run("git", "-C", clone, "checkout", "--detach", revision)
        if not (clone / marker).is_file():
            raise ValueError(f"Missing {marker} in {url}")
        clone.rename(path)


def teacher_setup(runtime, settings, args):
    source = args.tha4 or os.getenv("THA4_ROOT") or settings.get("THA4_ROOT")
    root = Path(source).expanduser().resolve() if source else None
    if not root and args.with_tha4:
        root = runtime / "tha4"
        checkout(root, tha.REPO + ".git", tha.REVISION, tha.MODE)
    if root:
        if not (root / tha.MODE).is_file():
            raise ValueError(f"THA4 源码目录缺少 {tha.MODE}。{tha.REPO}")
        settings["THA4_ROOT"] = str(root)
    stored = settings.get("LIVE2D_THA4_WEIGHTS")
    if args.tha4 and not tha.missing(tha.weights_dir(root)):
        stored = None
    supplied = args.tha4_weights or os.getenv("LIVE2D_THA4_WEIGHTS") or stored
    if supplied:
        folder = Path(supplied).expanduser().resolve(strict=True)
        if folder.is_file():
            folder = tha.import_weights(runtime, folder)
        if tha.missing(folder) and args.with_tha4:
            folder = tha.import_weights(runtime)
        tha.verify(folder)
        settings["LIVE2D_THA4_WEIGHTS"] = str(folder)
    else:
        settings.pop("LIVE2D_THA4_WEIGHTS", None)
        folder = tha.weights_dir(root)
        if args.with_tha4:
            if tha.missing(folder):
                folder = tha.import_weights(runtime)
                settings["LIVE2D_THA4_WEIGHTS"] = str(folder)
            else:
                tha.verify(folder)
    if args.device:
        settings["LIVE2D_DEVICE"] = args.device


def tools(home, runtime, args):
    cfg = runtime / "local.json"
    settings = json.loads(cfg.read_text(encoding="utf-8")) if cfg.exists() else {}
    for kind, (url, marker, revision) in SOURCES.items():
        if args.target == "psd" and kind == "live" and not args.live:
            continue
        key = "EASYVTUBER_ROOT" if kind == "easy" else "LIVE_SKILL_ROOT"
        opt = getattr(args,kind) or os.getenv(key) or settings.get(key)
        existing = home / "skills" / ("easyvtuber-live2d" if kind == "easy" else "live")
        path = Path(opt).expanduser().resolve() if opt else existing
        if not opt and not (path/marker).is_file() and args.with_tools:
            path = runtime / kind
            checkout(path, url, revision, marker)
        if (path/marker).is_file():
            settings[key] = str(path.resolve())
        elif opt or args.with_tools:
            raise ValueError(f"Missing {key}: {path / marker}")
    core = args.core or os.getenv("CUBISM_CORE") or settings.get("CUBISM_CORE")
    if core and (args.target != "psd" or args.core):
        settings["CUBISM_CORE"] = str(require_core(core))
    comfy = args.comfy_python or (not args.python and settings.get("COMFY_PYTHON"))
    if comfy:
        source = comfy_env.interpreter(comfy)
        exe = comfy_env.bridge(runtime, source, args.with_tools, args.target)
        settings["COMFY_PYTHON"] = str(source)
    elif args.with_tools:
        venv = runtime / "venv"
        if not venv.exists():
            run(sys.executable, "-m", "venv", venv)
        exe = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        run(exe, "-m", "pip", "install", *comfy_env.requirements(args.target).values())
    else:
        exe = Path(args.python or settings.get("Python") or sys.executable).absolute()
        settings.pop("COMFY_PYTHON", None)
    if not exe.is_file():
        raise ValueError("Check Python executable")
    settings["Python"] = str(exe)
    if args.target not in ("psd", "video"):
        teacher_setup(runtime, settings, args)
    return settings


def install(home, args):
    runtime = home / "live2d-runtime"
    target = home / "skills/live2d"
    files = list(sources())
    if HERE == target.resolve():
        raise ValueError("Run the installer from the cloned or unzipped repository, not the installed copy")
    if target.exists() and not args.update:
        raise ValueError("Already installed. Inspect existing files, then use --update for a backed-up upgrade.")
    if target.is_symlink() or (target.exists() and target.resolve() != target):
        raise ValueError("Install destination is redirected; check the registered path first")
    runtime.mkdir(parents=True, exist_ok=True)
    settings = tools(home, runtime, args)
    target.parent.mkdir(parents=True, exist_ok=True)
    cfg = runtime / "local.json"
    backup = home / "backups" / ("live2d-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f"))
    with tempfile.TemporaryDirectory(dir=home, prefix="install-live2d-") as tmp:
        stage = Path(tmp) / "live2d"
        for f in files:
            (stage/f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(HERE/f, stage/f)
            if (stage/f).read_bytes() != (HERE/f).read_bytes():
                raise ValueError("Copy verification failed: " + str(f))
        if cfg.exists() or target.exists():
            backup.mkdir(parents=True, exist_ok=False)
            if cfg.exists():
                shutil.copyfile(cfg, backup/"local.json")
        if target.exists():
            target.rename(backup/"live2d")
            print("Previous installation:", backup)
        try:
            stage.rename(target)
            temp = Path(tmp)/"local.json"
            temp.write_text(json.dumps(settings, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
            temp.replace(cfg)
        except Exception:
            if target.exists():
                target.rename(stage)
            if (backup/"live2d").exists():
                (backup/"live2d").rename(target)
            raise
    print("Installed", len(files), "files:",target)
    print("打开 Codex 新会话，输入 $live2d。可以直接附上立绘、PSD、模型目录或 ZIP。")
    print("先不做角色时可以说「$live2d 检查这台电脑做完整模型还缺什么」。")
    onboarding(target, settings, cfg, args.target)
    return target


def onboarding(target, settings, cfg, goal):
    print("首次使用", target / "references/start.md")
    print("Tool settings:", cfg)
    prefix = "& " if os.name == "nt" else ""
    print(f'{prefix}"{settings["Python"]}" "{target / "scripts/live2d.py"}" guide --target {goal}')
    if goal != "psd" and not settings.get("CUBISM_CORE"):
        print("\n" + GUIDE)
        print('也可在安装脚本所在目录执行 python install.py --configure-core "解压后的 SDK 目录"\n')
    print("依赖说明", target / "references/dependencies.md")
    print("只调用 $live2d。拆层用 EasyVtuberLive2D，补画按需用本机 ComfyUI。")
    if goal != "psd":
        print("已有模型出片用 Easy + live + Node.js + Web Core + FFmpeg，无需 THA4。")
    if goal != "psd" and not shutil.which("node"):
        print("模型回读缺少 Node.js https://nodejs.org/")
    for kind, key in (("easy","EASYVTUBER_ROOT"), ("live","LIVE_SKILL_ROOT")):
        if goal == "psd" and kind == "live":
            continue
        print(kind, settings.get(key) or f"缺失，加 --with-tools 获取 {SOURCES[kind][0]}")
    if goal in ("psd", "video"):
        print("当前目标无需教师环境。后续要从立绘建模时，再用 --configure --target full 配置。")
        return
    root = settings.get("THA4_ROOT")
    missing = tha.missing(tha.weights_dir(root, settings.get("LIVE2D_THA4_WEIGHTS")))
    print("从立绘或 PSD 建模还需 PyTorch、THA4 源码和 mode_07 五个权重。")
    if not root:
        print("THA4 源码缺失", tha.REPO)
    if missing:
        print("缺失权重", ", ".join(missing), tha.MODELS)
    if not root or missing:
        print("可以复用 --comfy-python、--tha4 和 --tha4-weights。确认使用条款后可选 --with-tha4 自动补齐（权重约 610 MB，CC BY-NC 4.0）。")
    print("安装后可用技能目录的 install.py --configure 配置依赖，无需重新安装技能。")


def installed_target(home):
    """Project installs keep tools in the user's Codex home, outside the project and its lockfile."""
    target = HERE if HERE.parts[-3:] == (".agents", "skills", "live2d") else home / "skills/live2d"
    if not (target / "SKILL.md").is_file():
        raise ValueError("请先安装 live2d。项目安装请从 .agents/skills/live2d/install.py 配置。"
                         "用户安装可用 --home 指向已安装技能的 Codex 主目录。")
    return target


def configure(home, args):
    """Support users who installed only the skill folder, without a collection checkout."""
    target = installed_target(home)
    runtime = home / "live2d-runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    cfg = runtime / "local.json"
    settings = tools(home, runtime, args)
    if cfg.exists():
        backup = home / "backups" / ("live2d-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f"))
        backup.mkdir(parents=True, exist_ok=False)
        shutil.copyfile(cfg, backup / "local.json")
    with tempfile.TemporaryDirectory(dir=runtime) as tmp:
        staged = Path(tmp) / "local.json"
        staged.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        staged.replace(cfg)
    onboarding(target, settings, cfg, args.target)


def configure_core(home, path):
    core = require_core(path)
    cfg = home / "live2d-runtime/local.json"
    installed_target(home)
    settings = json.loads(cfg.read_text(encoding="utf-8")) if cfg.exists() else {}
    settings["CUBISM_CORE"] = str(core)
    cfg.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cfg.parent) as tmp:
        staged = Path(tmp) / "local.json"
        staged.write_text(json.dumps(settings, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        staged.replace(cfg)
    print("已保存 CUBISM_CORE", core)
    if os.getenv("CUBISM_CORE") and Path(os.environ["CUBISM_CORE"]).expanduser().resolve() != core:
        print("注意：环境变量 CUBISM_CORE 会覆盖本地配置，请同步更新或取消该变量。")
    print("在 Codex 输入「$live2d 检查模型回放环境」验证配置。")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--home", default=os.getenv("CODEX_HOME") or Path.home()/".codex", type=Path)
    ap.add_argument("--install",action="store_true")
    ap.add_argument("--configure", action="store_true", help="Configure dependencies after installation without replacing the skill")
    ap.add_argument("--target", choices=("psd", "video", "full", "model", "from-psd"), default="full",
                    help="Only provision dependencies for this task. psd skips live/FFmpeg, video skips PSD tooling")
    ap.add_argument("--configure-core", type=Path, help="Save an extracted Web SDK folder or Core JS after installation")
    ap.add_argument("--update",action="store_true")
    ap.add_argument("--with-tools",action="store_true",help="Clone missing Easy/live and install base pip packages in an isolated venv")
    ap.add_argument("--comfy-python", type=Path, help="Reuse trusted ComfyUI Python/torch in a private venv")
    ap.add_argument("--with-tha4", action="store_true", help="Fetch missing THA4 code and official mode_07 weights (~610 MB, CC BY-NC 4.0)")
    ap.add_argument("--tha4-weights", type=Path, help="Local mode_07 directory or official tha4-models.zip")
    ap.add_argument("--device", choices=("auto","rocm","directml","cpu","cuda","mps"))
    for key in ("easy","live","core","tha4","python"):
        ap.add_argument("--"+key,type=Path)
    a = ap.parse_args()
    if a.target in ("psd", "video") and any((a.with_tha4, a.tha4, a.tha4_weights, a.device)):
        ap.error("当前目标不需要教师。请省略 THA4 和设备参数，或选择 --target full。")
    home = a.home.expanduser().resolve()
    if a.configure_core:
        if a.install or a.configure or a.update or a.with_tools or a.with_tha4 or any((a.core,a.easy,a.live,a.tha4,a.python,a.tha4_weights,a.comfy_python,a.device)):
            ap.error("Use --configure-core alone after installation, or --core with --install")
        configure_core(home, a.configure_core)
        return
    if (a.with_tools or a.comfy_python) and a.python:
        ap.error("Use --python alone for a complete environment, or --comfy-python with --with-tools")
    if a.configure:
        if a.install or a.update:
            ap.error("Choose --configure for settings only, or --install [--update] to install the skill")
        configure(home, a)
        return
    if not a.install:
        print(f"Dry run: {len(list(sources()))} files → {home/'skills/live2d'}")
        print("Add --install to write, --with-tools for Easy/live, --update for a backed-up upgrade.")
        print("可使用 --comfy-python 复用本地 PyTorch。仅建模需 THA4。--with-tha4 会补齐源码和权重（约 610 MB，CC BY-NC 4.0）。")
        return
    install(home,a)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Installation failed: {exc}") from exc
