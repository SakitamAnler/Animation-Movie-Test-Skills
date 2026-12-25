"""Helpers shared by the command-line entry points. Python >= 3.10."""
import hashlib
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path


def read(path):
    return Path(path).read_text(encoding="utf-8-sig")


def load(path):
    return json.loads(read(path))


def local_settings():
    skill = Path(__file__).resolve().parents[1]
    home = Path(os.getenv("CODEX_HOME") or Path.home()/".codex").resolve()
    config = home / "live2d-runtime/local.json"
    # Only read the user's configuration. Never import settings next to a project skill.
    installed = skill == home/"skills/live2d" or skill.parts[-3:] == (".agents", "skills", "live2d")
    if installed and config.is_file():
        settings = load(config)
        for k in ("EASYVTUBER_ROOT", "LIVE_SKILL_ROOT", "THA4_ROOT", "CUBISM_CORE",
                  "LIVE2D_DEVICE", "LIVE2D_THA4_WEIGHTS", "COMFY_PYTHON"):
            value = settings.get(k)
            if value and not os.environ.get(k):
                os.environ[k] = value


local_settings()


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def inside(base, item):
    base = Path(base).resolve()
    path = (base / item).resolve()
    if path == base or not path.is_relative_to(base):
        raise ValueError(f"Path escapes directory: {item}")
    return path


def tool_root(name, value=None, required=True):
    """Do not import Python code discovered by searching the working directory."""
    home = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex")
    key, folder, check = {
        "easy": ("EASYVTUBER_ROOT", "easyvtuber-live2d", "workflow.py"),
        "live": ("LIVE_SKILL_ROOT", "live", "render.py"),
    }[name]
    path = Path(value or os.getenv(key) or home / "skills" / folder).expanduser().resolve()
    if not (path / "scripts" / check).is_file():
        if required:
            raise ValueError(f"Missing {check}, set {key} or pass --{name} (trusted checkout)")
        return None
    return path


def add_scripts(name, value):
    root = tool_root(name, value)
    sys.path.insert(0, str(root / "scripts"))
    return root


def run_cli(main):
    try:
        main()
    except subprocess.CalledProcessError as exc:
        raise SystemExit(f"步骤执行失败，退出码 {exc.returncode}。请按上方原因处理，再用 guide --job 检查可续做的步骤。") from exc
    except zipfile.BadZipFile as exc:
        raise SystemExit("模型 ZIP 无效或内容校验失败，请保留原件，核对下载是否完整。") from exc
    except (ValueError, OSError, KeyError, RuntimeError, TypeError, ImportError) as exc:
        raise SystemExit(f"ERROR: {exc}") from exc
