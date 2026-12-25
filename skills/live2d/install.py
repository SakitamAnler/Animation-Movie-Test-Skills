"""Install the live2d skill. Stdlib only. No network unless --with-tools is explicit."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile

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
    "references": "casebook.md comfy.md dialogue.md parts.md release.md rig-motion.md runbook.md performance.md",
    "examples": "handoff.md isolation.json parts.csv ph3.api.json poses.json probes.json face-only.json performance.json gestures.json full-scene.json",
    "scripts": "check_bundle.py comfy.py common.py find-local.ps1 layers.py live2d.py native.py ranges.cjs shot.py gestures.py motion3_source.py performance.py",
    "tests": "test_workflow.py test_gestures.py",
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


def tools(home, runtime, args):
    cfg = runtime / "local.json"
    settings = json.loads(cfg.read_text(encoding="utf-8")) if cfg.exists() else {}
    for kind, (url, marker, revision) in SOURCES.items():
        key = "EASYVTUBER_ROOT" if kind == "easy" else "LIVE_SKILL_ROOT"
        opt = getattr(args,kind) or os.getenv(key) or settings.get(key)
        existing = home / "skills" / ("easyvtuber-live2d" if kind == "easy" else "live")
        path = Path(opt).expanduser().resolve() if opt else existing
        if not opt and not (path/marker).is_file() and args.with_tools:
            path = runtime / kind
            if not path.exists():
                with tempfile.TemporaryDirectory(dir=runtime, prefix="fetch-") as tmp:
                    clone = Path(tmp) / kind
                    run("git", "clone", "--no-checkout", url, clone)
                    run("git", "-C", clone, "checkout", "--detach", revision)
                    if not (clone / marker).is_file():
                        raise ValueError(f"Missing {marker} in {kind} checkout")
                    clone.rename(path)
        if (path/marker).is_file():
            settings[key] = str(path.resolve())
        elif opt or args.with_tools:
            raise ValueError(f"Missing {key}: {path / marker}")
    for k, path in (("CUBISM_CORE", args.core), ("THA4_ROOT", args.tha4)):
        opt = path or os.getenv(k) or settings.get(k)
        if opt:
            src = Path(opt).expanduser().resolve(strict=True)
            check = src if k == "CUBISM_CORE" else src/"src/tha4/poser/modes/mode_07.py"
            if not check.is_file():
                raise ValueError(f"Check {k}: {check}")
            settings[k] = str(src)
    if args.with_tools:
        venv = runtime / "venv"
        if not venv.exists():
            run(sys.executable, "-m", "venv", venv)
        exe = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        run(exe, "-m", "pip", "install", "-r", HERE / "requirements.txt")
    else:
        exe = Path(args.python or settings.get("Python") or sys.executable).absolute()
    if not exe.is_file():
        raise ValueError("Check Python executable")
    settings["Python"] = str(exe)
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
    print("Open a new Codex session and type $live2d.")
    print("Tool settings:", cfg)
    print("Run doctor with:", settings["Python"], target/"scripts/live2d.py", "doctor --target full")
    for key in ("EASYVTUBER_ROOT","LIVE_SKILL_ROOT","CUBISM_CORE","THA4_ROOT"):
        if not settings.get(key):
            print("Not configured:", key)
    return target


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--home", default=os.getenv("CODEX_HOME") or Path.home()/".codex", type=Path)
    ap.add_argument("--install",action="store_true")
    ap.add_argument("--update",action="store_true")
    ap.add_argument("--with-tools",action="store_true",help="Clone missing Easy/live and install base pip packages in an isolated venv")
    for key in ("easy","live","core","tha4","python"):
        ap.add_argument("--"+key,type=Path)
    a = ap.parse_args()
    home = a.home.expanduser().resolve()
    if not a.install:
        print(f"Dry run: {len(list(sources()))} files → {home/'skills/live2d'}")
        print("Add --install to write, --with-tools to fetch missing tooling, --update to replace an existing copy with a backup.")
        return
    if a.with_tools and a.python:
        ap.error("Use --python for an existing environment or --with-tools for a new one")
    install(home,a)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Installation failed: {exc}") from exc
