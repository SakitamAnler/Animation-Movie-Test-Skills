"""Configure the renderer once. Without arguments only print the plan."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import venv

from scripts.flashcard import CACHE, SETTINGS, run

REPO = "https://github.com/deepslit/holo-card-3d.git"
REV = "ade0286c1b8b9a62322ebcf38344e119028199e2"


def download():
    engine = CACHE / REV
    if not engine.exists():
        subprocess.run(["git", "init", engine], check=True)
    if not (engine / "scripts/run_pipeline.py").is_file():
        subprocess.run(["git", "-C", engine, "fetch", "--depth=1", REPO, REV], check=True)
        subprocess.run(["git", "-C", engine, "checkout", "--detach", REV], check=True)
    head = subprocess.check_output(["git", "-C", engine, "rev-parse", "HEAD"], text=True)
    if head.strip() != REV:
        raise ValueError(f"Unexpected renderer version at {engine}")
    env = CACHE / "venv"
    venv.create(env, with_pip=True)
    python = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    subprocess.run([python, "-m", "pip", "install", "-r", engine / "requirements.txt"], check=True)
    return python, engine


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--install", action="store_true", help="Fetch pinned source and install into a private venv")
    mode.add_argument("--reuse", type=Path, help="Use a trusted checkout and this Python, no downloads")
    args = parser.parse_args()
    if not args.install and not args.reuse:
        print(f"来源 {REPO} @ {REV}\n目录 {CACHE}\n--install 下载源码、NumPy、Pillow 和 OpenCV")
        print("--reuse PATH 复用本地源码和当前 Python。两种方式都在检查通过后记录路径。")
        if SETTINGS.exists():
            print(SETTINGS.read_text(encoding="utf-8"))
        return
    CACHE.mkdir(parents=True, exist_ok=True)
    python, engine = download() if args.install else (Path(sys.executable), args.reuse.resolve())
    for file in ("LICENSE", "scripts/check_env.py", "scripts/prepare_assets.py",
                 "scripts/build_html_card.py", "scripts/render_card.py", "scripts/verify_outputs.py",
                 "scripts/matte_layers.py", "assets/frames/classic_sar_gold.png", "assets/palettes.json"):
        if not (engine / file).is_file():
            raise FileNotFoundError(engine / file)
    run(python, engine, "env", CACHE)
    data = json.dumps({"python": str(python), "engine": str(engine)}, indent=2, ensure_ascii=False)
    temp = SETTINGS.with_suffix(".tmp")
    temp.write_text(data, encoding="utf-8")
    temp.replace(SETTINGS)
    print(SETTINGS)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"flashcard: {exc}")
