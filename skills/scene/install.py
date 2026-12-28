"""Inspect the local scene runtime. No network access unless --install-deps is requested."""
import argparse
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("SCENE_CACHE", Path.home()/".cache"/"gal-scene")).expanduser().resolve()
PACKAGES = ["sharp@0.35.6", "@napi-rs/canvas@1.2.1", "ag-psd@34.3.0", "playwright-core@1.66.1"]


def remember(name, value):
    CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=CACHE, encoding="utf-8", delete=False) as f:
        f.write(str(value))
    Path(f.name).replace(CACHE/name)


def modules(root, names, node):
    root = root.expanduser().resolve(strict=True)
    if root.name != "node_modules":
        root = (root/"node_modules").resolve(strict=True)
    for name in names:
        mod = (root/name).resolve(strict=True)
        subprocess.run([node, "-e", "require(process.argv[1])", str(mod)], check=True, cwd=HERE)
    return root


def copy_skill():
    target = Path(os.environ.get("CODEX_HOME", Path.home()/".codex"))/"skills"/"scene"
    if HERE == target.resolve():
        print("当前路径已是用户技能目录")
        return
    if target.exists() or target.is_symlink():
        sys.exit(f"保留现有目录 {target}，确认备份后再更新。")
    if not (HERE/"SKILL.md").is_file() or any(p.is_symlink() for p in HERE.rglob("*")):
        sys.exit("未找到完整技能或检测到符号链接")
    target.parent.mkdir(parents=True, exist_ok=True)
    ignore = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".pytest_cache", "node_modules")
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staging = Path(tmp)/"scene"
        shutil.copytree(HERE, staging, ignore=ignore)
        staging.rename(target)
    print(f"已安装 {target}。在新对话输入 $scene；列表未刷新时重启 Codex。")


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user", action="store_true", help="Copy this skill to the current Codex user, without replacing an installed copy.")
    parser.add_argument("--reuse", type=Path, help="Existing Node module directory with sharp, @napi-rs/canvas, ag-psd.")
    parser.add_argument("--browser-modules", type=Path, help="Existing node_modules containing playwright-core.")
    parser.add_argument("--ffmpeg", type=Path)
    parser.add_argument("--install-deps", action="store_true", help="Use npm to install the pinned packages in the private cache.")
    parser.add_argument("--strict", action="store_true", help="Check all video tools and remember an automatically located Python FFmpeg binary.")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        sys.exit("需要 Python 3.10 或更高版本")
    if args.user:
        copy_skill()
    print(f"项目检查和原图预览可用。运行环境缓存 {CACHE}",flush=True)
    missing = [n for n in ("psd_tools", "numpy", "PIL") if not importlib.util.find_spec(n)]
    if missing:
        print("独立 PSD 回读还缺", "、".join(missing), "。可复用有这些包的 Python。")
    ff = args.ffmpeg or os.environ.get("SCENE_FFMPEG") or shutil.which("ffmpeg")
    if not ff and (CACHE/"ffmpeg.txt").is_file():
        ff=(CACHE/"ffmpeg.txt").read_text("utf8").strip()
    from_python = False
    if not ff and importlib.util.find_spec("imageio_ffmpeg"):
        import imageio_ffmpeg
        ff=imageio_ffmpeg.get_ffmpeg_exe()
        from_python=True
    if ff:
        encoder=subprocess.run([str(ff), "-hide_banner", "-encoders"], capture_output=True, check=True)
        if b"libx264" not in encoder.stdout:
            sys.exit("FFmpeg 缺少 libx264")
        if args.ffmpeg or (from_python and (args.strict or args.user or args.reuse or args.install_deps or args.browser_modules)):
            ff=Path(shutil.which(str(ff)) or ff).resolve(strict=True)
            remember("ffmpeg.txt", ff)
        elif from_python:
            print(f'Python 检测到单独的编码器。运行 python install.py --ffmpeg "{ff}" 供 Node 复用。',flush=True)
        print(f"视频编码可用 {ff}",flush=True)
    else:
        print("未发现 FFmpeg。导出时设置 --ffmpeg 或 SCENE_FFMPEG。")
    node = shutil.which("node")
    if not node:
        if args.strict or args.reuse or args.browser_modules or args.install_deps:
            sys.exit("需要 Node.js")
        print("制图、网页压缩与视频导出需要 Node.js 22.12+")
        return
    if args.install_deps:
        npm = shutil.which("npm")
        if not npm:
            sys.exit("缺少 npm")
        runtime = CACHE/"runtime"
        runtime.mkdir(parents=True, exist_ok=True)
        subprocess.run([npm,"install","--prefix",str(runtime),"--no-fund","--no-audit","--save-exact",*PACKAGES], check=True, cwd=runtime)
    if args.reuse:
        remember("modules.txt", modules(args.reuse, ["sharp","@napi-rs/canvas","ag-psd"], node))
    if args.browser_modules:
        remember("browser.txt", modules(args.browser_modules, ["playwright-core"], node))
    js = """const {dep}=require('./scripts/deps.cjs')
    for(const n of ['sharp','@napi-rs/canvas','ag-psd','playwright-core']){
        try{dep(n);console.log('OK',n)}catch(e){console.error('缺少或无法加载',n);process.exitCode=1}
    }"""
    result = subprocess.run([node, "-e", js], cwd=HERE)
    print("视频另需已安装的 Edge 或 Chrome，可指定浏览器可执行路径。")
    if args.strict and (result.returncode or not ff):
        sys.exit(1)


if __name__ == "__main__":
    try:
        run()
    except (OSError,subprocess.CalledProcessError) as e:
        sys.exit(f"配置未完成 {e}")
