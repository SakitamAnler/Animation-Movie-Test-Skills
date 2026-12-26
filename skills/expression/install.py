"""Show a plan by default. Only --install creates files or contacts the network."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))
from runtime import EASY, ROOT, SKILL, VN, VENV, check, node_ok, run, save, settings


def obtain(source, dest):
    url, revision = source
    if dest.exists():
        head = subprocess.check_output(["git", "-C", dest, "rev-parse", "HEAD"], text=True).strip()
        if head != revision:
            raise ValueError(f"{dest} is at {head}. Use an explicit reuse path or a new EXPRESSION_HOME.")
        return
    with TemporaryDirectory(dir=ROOT) as tmp:
        work = Path(tmp) / "checkout"
        run(["git", "init", "-q", work])
        run(["git", "-C", work, "remote", "add", "origin", url])
        run(["git", "-C", work, "fetch", "--depth=1", "origin", revision])
        run(["git", "-C", work, "checkout", "--detach", revision])
        work.rename(dest)


def configure(args):
    cfg = settings()
    for key, path in [("VN_ROOT", args.vn), ("EASYVTUBER_ROOT", args.easy),
                      ("CUBISM_CORE", args.core), ("Python", args.python)]:
        if path:
            cfg[key] = str(path.expanduser().resolve())
    if args.install:
        if ROOT.is_relative_to(SKILL) or ROOT.is_relative_to(SKILL.parent):
            raise ValueError("Choose EXPRESSION_HOME outside the skills directory.")
        if not node_ok():
            raise ValueError("Install Node.js 22.20+ (VN minimum 20.9).")
        if not args.python:
            cfg["Python"] = str(VENV)
        managed_vn = Path(cfg["VN_ROOT"]) == ROOT / "vn" and not args.vn
        managed_easy = Path(cfg["EASYVTUBER_ROOT"]) == ROOT / "easy" and not args.easy
        if managed_vn and not shutil.which("npm"):
            raise ValueError("Install npm with Node.js.")
        ROOT.mkdir(parents=True, exist_ok=True)
        if managed_vn:
            obtain(VN, ROOT / "vn")
            if not check(cfg).get("sharp / ag-psd"):
                run([shutil.which("npm"), "ci", "--no-fund", "--no-audit"], cwd=ROOT / "vn")
        if args.model and managed_easy:
            obtain(EASY, ROOT / "easy")
        if not args.python:
            if not VENV.is_file():
                run([sys.executable, "-m", "venv", ROOT / "venv"])
            req = "requirements-model.txt" if args.model else "requirements.txt"
            run([VENV, "-m", "pip", "install", "-r", SKILL / req])
    checks = check(cfg, args.model)
    for name, ok in checks.items():
        print("OK  " if ok else "MISS", name)
    for key, value in cfg.items():
        if args.model or key in {"Python", "VN_ROOT"}:
            print(key, "=", value or "(not set)")
    if args.model and not checks["Official Cubism Web Core JS"]:
        print("Download Cubism SDK for Web yourself: https://www.live2d.com/en/sdk/download/web/")
        print("Pass --core /path/to/Core/live2dcubismcore.min.js or set CUBISM_CORE.")
    if args.install and all(checks.values()):
        target = ROOT / "local.json"
        if target.exists() and not args.update:
            from runtime import read
            if read(target) != cfg:
                raise ValueError("Configuration differs. Review it, then add --update to switch paths.")
        new = ROOT / ("local-" + str(os.getpid()) + ".tmp")
        save(new, cfg)
        new.replace(target)
        print("Saved", target)
    return 0 if all(checks.values()) else 1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Read-only local dependency check")
    mode.add_argument("--install", action="store_true", help="Install or register paths outside the skill")
    p.add_argument("--model", action="store_true", help="Include the optional facial rig toolchain")
    p.add_argument("--update", action="store_true", help="Allow switching existing runtime paths")
    for name in ("vn", "easy", "core", "python"):
        p.add_argument("--" + name, type=Path, help="Reuse a trusted path without modifying it")
    args = p.parse_args()
    if not args.install and not args.check:
        print("Plan only. No downloads or changes.")
        print("Runtime:", ROOT)
        print("Static: Git, Node.js + npm, Python 3.10+, requirements.txt, npm ci")
        print("VN:", *VN)
        print("Art: supply aligned clean face and expressions or existing pixel layers.")
        if args.model:
            print("Optional face model:", *EASY, "requirements-model.txt; supply licensed Cubism Web Core.")
        print("Use --check to inspect, --install to prepare. --vn, --python, --easy, --core reuse trusted paths.")
        return 0
    return configure(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
