"""Build a private venv with read access to ComfyUI's Python packages, including PyTorch."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

# No torch wheel, accelerator package, or dependency resolver is ever sent to pip here.
PACKAGES = {
    "numpy": "numpy>=1.24", "scipy": "scipy>=1.10", "cv2": "opencv-python>=4.8",
    "PIL": "Pillow>=10.3", "psd_tools": "psd-tools>=1.9", "attrs": "attrs>=23",
    "imageio_ffmpeg": "imageio-ffmpeg>=0.5",
}
PROBE = """
import sys,sysconfig,importlib.util as u,json,os,struct
def origin(key):
    spec=u.find_spec(key)
    return spec.origin if spec else None
print(json.dumps(dict(
    abi=[sys.implementation.cache_tag, struct.calcsize("P"), sysconfig.get_config_var("Py_GIL_DISABLED") or 0],
    python=list(sys.version_info[:2]), prefix=sys.prefix, purelib=sysconfig.get_path("purelib"),
    torch=origin("torch"), venv=bool(origin("venv")), pip=bool(origin("pip")),
    missing=[key for key in %r if not u.find_spec(key)])))
""" % list(PACKAGES)


def interpreter(path):
    path = Path(path).expanduser().absolute()  # Resolve the directory, never dereference venv/bin/python.
    if path.is_file():
        return path
    names = ("python_embeded/python.exe", "python_embedded/python.exe", "python.exe",
             "Scripts/python.exe", "bin/python", ".venv/Scripts/python.exe", ".venv/bin/python",
             "ComfyUI/.venv/Scripts/python.exe", "ComfyUI/.venv/bin/python",
             "ComfyUI_windows_portable/python_embeded/python.exe",
             "ComfyUI/ComfyUI/.venv/Scripts/python.exe", "ComfyUI/ComfyUI/.venv/bin/python",
             "venv/Scripts/python.exe", "venv/bin/python")
    found = [path / item for item in names if (path / item).is_file()]
    if len(found) != 1:
        raise ValueError(f"请用 --comfy-python 指定唯一的 ComfyUI Python 可执行文件，找到 {found}")
    return found[0]


def probe(exe):
    p = subprocess.run([str(exe), "-IB", "-c", PROBE], text=True, capture_output=True, timeout=60)
    if p.returncode or not p.stdout.strip():
        raise ValueError(f"无法检查 ComfyUI Python {exe} {p.stderr[-400:]}")
    return json.loads(p.stdout.splitlines()[-1])


def requirements(target):
    skip = ({"scipy", "psd_tools", "attrs"} if target == "video"
            else {"imageio_ffmpeg"} if target == "psd" else set())
    return {name: spec for name, spec in PACKAGES.items() if name not in skip}


def bridge(runtime, source, fill, target_name="full"):
    """Link a trusted site-packages directory. Never run pip against the source interpreter."""
    base = probe(source)
    if base["python"] < [3, 10] or not base["torch"]:
        raise ValueError("指定的 ComfyUI Python 需为 3.10+ 且已安装 PyTorch，请核对实际启动解释器。")
    site = Path(base["torch"]).parent.parent.resolve()
    builder = source
    if not base["venv"]:
        # Windows embedded Python often ships without venv. The launcher must match its ABI.
        host = probe(sys.executable)
        if not host["venv"] or host["abi"] != base["abi"]:
            raise ValueError(f"便携版缺少 venv，请用相同架构的 Python {'.'.join(map(str, base['python']))} 运行安装器。")
        builder = sys.executable
    key = hashlib.sha256(json.dumps([str(source), str(site), base["abi"]]).encode()).hexdigest()[:16]
    env = runtime / ("comfy-" + key)
    exe = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if env.is_symlink() or env.resolve() != env or env.resolve() == Path(base["prefix"]).resolve():
        raise ValueError("Unexpected ComfyUI bridge destination")
    if not exe.is_file():
        subprocess.run([str(builder), "-IB", "-m", "venv", "--without-pip", env], check=True)
    private = probe(exe)
    target = Path(private["purelib"]).resolve()
    if (private["abi"] != base["abi"] or Path(private["prefix"]).resolve() != env
            or not target.is_relative_to(env) or target == site):
        raise ValueError("无法隔离 ComfyUI 环境，未安装任何包")
    # Keep the path ASCII-safe for Windows Python 3.10, including non-ASCII usernames.
    pth = target / "live2d-comfy.pth"
    if pth.is_symlink():
        raise ValueError("Unexpected .pth link")
    pth.write_text(f"import sys,site; sys.dont_write_bytecode=True; site.addsitedir({ascii(str(site))})\n",
                   encoding="ascii")
    linked = probe(exe)
    if linked["torch"] != base["torch"]:
        raise ValueError("PyTorch 路径未指向指定的 ComfyUI，已停止")
    print("复用 ComfyUI PyTorch", linked["torch"])
    required = requirements(target_name)
    wheels = [required[key] for key in linked["missing"] if key in required]
    if wheels:
        if not fill:
            print("缺少基础包", wheels, "加 --with-tools 可仅补齐这些项目")
        else:
            if not linked["pip"]:
                subprocess.run([exe, "-IB", "-m", "ensurepip"], check=True)
            print("仅向独立目录补充", wheels, flush=True)
            subprocess.run([exe, "-IB", "-m", "pip", "--isolated", "install", "--disable-pip-version-check",
                            "--no-deps", "--only-binary=:all:", "--target", target, *wheels], check=True)
            after = probe(exe)
            missing = set(after["missing"]).intersection(required)
            if missing or after["torch"] != base["torch"]:
                raise ValueError(f"未能完成隔离安装 {sorted(missing)}")
    return exe
