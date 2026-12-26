"""Trusted tool locations. Never read executable paths from an art project."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

HOME = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser().resolve()
ROOT = Path(os.environ.get("EXPRESSION_HOME") or HOME / "expression-runtime").expanduser().resolve()
SKILL = Path(__file__).resolve().parents[1]
VN = ("https://github.com/TongjiAI4E/VN_Sprite_Expression_Workflow.git",
      "8364bb7be003d1ba9eb0b5a29393790baa5bde13")
EASY = ("https://github.com/yuyuyzl/EasyVtuberLive2D.git",
        "15f60358a878a5ebeaee89d645e5e307fd337067")
VENV = ROOT / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def settings():
    live = HOME / "live2d-runtime" / "local.json"
    local = ROOT / "local.json"
    old = read(live) if live.is_file() else {}
    cfg = read(local) if local.is_file() else {}
    defaults = {
        "VN_ROOT": ROOT / "vn",
        "EASYVTUBER_ROOT": old.get("EASYVTUBER_ROOT") or ROOT / "easy",
        "CUBISM_CORE": old.get("CUBISM_CORE") or "",
        "Python": VENV if VENV.exists() else sys.executable,
    }
    env = {**cfg, **{k: os.environ[k] for k in defaults if k != "Python" and os.environ.get(k)}}
    return {k: str(env.get(k) or v) for k, v in defaults.items()}


def run(args, **kwargs):
    return subprocess.run([str(a) for a in args], check=True, **kwargs)


def node_ok():
    node = shutil.which("node")
    if not node:
        return False
    version = subprocess.check_output([node, "--version"], text=True)
    match = re.match(r"v(\d+)\.(\d+)", version)
    return bool(match and tuple(map(int, match.groups())) >= (20, 9))


def check(cfg, model=False):
    vn = Path(cfg["VN_ROOT"])
    checks = {"Node >=20.9": node_ok(),
              "VN workflow": all((vn / f).is_file() for f in
                                 ["run.py", "build.cjs", "verify.py", "validate.cjs", "package-lock.json"])}
    if checks["Node >=20.9"] and checks["VN workflow"]:
        result = subprocess.run(["node", "-e", "require('sharp');require('ag-psd')"],
                                cwd=vn, capture_output=True)
        checks["sharp / ag-psd"] = result.returncode == 0
    modules = "PIL,numpy,psd_tools" + (",scipy,cv2" if model else "")
    try:
        result = subprocess.run([cfg["Python"], "-I", "-c",
                                 f"import sys,{modules};sys.exit(sys.version_info<(3,10))"],
                                capture_output=True)
        checks["Python >=3.10 / " + modules] = result.returncode == 0
    except OSError:
        checks["Python"] = False
    if model:
        easy = Path(cfg["EASYVTUBER_ROOT"]) / "scripts"
        checks["EasyVtuberLive2D"] = all((easy / name).is_file() for name in
                                         ("moc3_writer.py", "p3_compiler.py", "p15_edges.py", "core_dump.cjs"))
        checks["Official Cubism Web Core JS"] = Path(cfg["CUBISM_CORE"]).is_file()
    return checks


def require(cfg, model=False):
    missing = [name for name, ok in check(cfg, model).items() if not ok]
    if missing:
        raise ValueError("Missing: " + ", ".join(missing) + ". See install.py --check"
                         + (" --model" if model else "") + " and README.md.")
