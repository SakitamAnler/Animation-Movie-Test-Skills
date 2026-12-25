"""Local collector-card jobs. Keep the renderer and all artwork outside the skill."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

CACHE = Path.home() / ".cache" / "flashcard"
SETTINGS = CACHE / "runtime.json"
RAW = "01_raw_layers"
CONFIG = "card_config.json"
PREVIEW = "03_processed/preview_composite.png"
STAMP = "preview.sha256"
EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
LAYERS = ("bg", "fg", "mid_depth", "back", "near", "far")


def read(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return data


def runtime(override=None):
    if override:
        return Path(sys.executable), override.resolve()
    if not SETTINGS.exists():
        raise ValueError("请先运行 install.py 配置渲染器，或用 --engine 指定本地 holo-card-3d。")
    data = read(SETTINGS)
    return Path(data["python"]), Path(data["engine"])


def run(python, engine, stage, job, *extra):
    script = engine / "scripts" / "run_pipeline.py"
    if not script.is_file():
        raise FileNotFoundError(script)
    subprocess.run([python, script, "--workdir", job, "--stage", stage, *extra],
                   env={**os.environ, "PYTHONUTF8": "1"}, check=True)


def inputs(folder):
    files = {}
    for file in folder.iterdir():
        if file.suffix.lower() in EXTENSIONS and file.is_file():
            if file.stem in files:
                raise ValueError(f"重复图层 {file.stem}，请只保留一个版本。")
            files[file.stem] = file
    if "mid" not in files:
        raise ValueError(f"{folder} 中缺少主体 mid 图片。")
    return files


def create(job, image=None, previous=None, config=None, title=None, theme=None, **layers):
    if previous:
        files = inputs(previous / RAW)
        options = read(previous / CONFIG)
    else:
        files = {"mid": image}
        options = {"title": image.stem, "badge": "SAR", "subtitle": "全息收藏卡",
                   "label_mode": "page_only", "key_color": "auto",
                   "material_preset": "sar_quicksand", "lighting_preset": "gallery_neutral",
                   "holo_pattern": "starburst", "bg_preset": "celestial_nebula",
                   "fallback_frame": "classic_sar_gold", "seed": 606}
    files.update({k: v for k, v in layers.items() if v})
    if "back" in files:
        options["scene_tier"] = "legendary"
    overrides = read(config) if config else {}
    options.update(overrides)
    if title:
        options["title"] = title
    if "back" in files and options.get("scene_tier") != "legendary":
        raise ValueError("自定义卡背需要 scene_tier=legendary。")
    if theme and "fg" not in files and options.get("key_color") not in ("auto", "rgba"):
        raise ValueError("主题边框使用透明图，请把主体先抠成透明 PNG 或使用 key_color=auto。")
    for path in files.values():
        if not path.is_file() or path.suffix.lower() not in EXTENSIONS:
            raise ValueError(f"需要 PNG、JPEG 或 WebP 图片文件：{path}")
    job.mkdir(parents=True, exist_ok=False)
    (job / RAW).mkdir()
    for name, src in files.items():
        shutil.copyfile(src, job / RAW / (name + src.suffix.lower()))
    def save(data):
        (job / CONFIG).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    save(options)
    if theme:
        python, engine, name = theme
        subprocess.run([python, engine / "scripts/theme_packs.py", "--apply", name, "--workdir", job],
                       env={**os.environ, "PYTHONUTF8": "1"}, check=True)
        save({**read(job / CONFIG), **overrides, "title": options["title"]})


def fingerprint(job):
    digest = hashlib.sha256()
    processed = job / "03_processed"
    for file in [job / CONFIG, *sorted(inputs(job / RAW).values()),
                 processed / "scene_meta.json", *sorted(processed.glob("*.png"))]:
        if file.name == "qa_keyframes.png":
            continue
        digest.update(file.name.encode())
        digest.update(hashlib.sha256(file.read_bytes()).digest())
    return digest.hexdigest()


def require_preview(job):
    if (not (job / PREVIEW).is_file() or not (job / STAMP).is_file()
            or (job / STAMP).read_text() != fingerprint(job)):
        raise ValueError("缺少有效预览或素材已变更，请用 preview --from-job 在新目录重做预览。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, help="Use this holo-card-3d checkout with the current Python")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("check")
    commands.add_parser("themes")
    preview = commands.add_parser("preview")
    preview.add_argument("job", type=Path)
    source = preview.add_mutually_exclusive_group(required=True)
    source.add_argument("--image", type=Path)
    source.add_argument("--from-job", type=Path)
    for layer in LAYERS:
        preview.add_argument("--" + layer.replace("_", "-"), type=Path)
    preview.add_argument("--config", type=Path)
    preview.add_argument("--title")
    preview.add_argument("--theme", help="Apply a local theme pack to a new image")
    export = commands.add_parser("export")
    export.add_argument("job", type=Path)
    export.add_argument("--html-only", action="store_true")
    export.add_argument("--workers", type=int, default=4)
    commands.add_parser("verify").add_argument("job", type=Path)
    args = parser.parse_args()
    python, engine = runtime(args.engine)
    job = getattr(args, "job", Path.cwd()).resolve()

    def stage(name, *extra):
        run(python, engine, name, job, *extra)

    if args.action == "themes":
        subprocess.run([python, engine / "scripts/theme_packs.py", "--list"], check=True,
                       env={**os.environ, "PYTHONUTF8": "1"})
    elif args.action == "check":
        stage("env")
    elif args.action == "preview":
        if args.theme and args.from_job:
            raise ValueError("切换主题请用 --image 指定原主体，避免沿用旧主题的背景和边框。")
        stage("env")
        create(job, args.image, args.from_job, args.config, args.title,
               theme=(python, engine, args.theme) if args.theme else None,
               **{name: getattr(args, name) for name in LAYERS})
        stage("matte")
        stage("prepare")
        stage("preview")
        if not (job / PREVIEW).is_file():
            raise FileNotFoundError(job / PREVIEW)
        (job / STAMP).write_text(fingerprint(job), encoding="ascii")
        print(job / PREVIEW)
    elif args.action == "verify":
        require_preview(job)
        stage("verify")
    else:
        require_preview(job)
        output = job / "output"
        if any(output.glob("holographic_card.*")):
            raise FileExistsError("已有成品，请用 preview --from-job 创建新版以保留原件。")
        stage("html")
        # Keep the upstream notice with the embedded renderer when sharing a single HTML file.
        html = output / "holographic_card.html"
        notice = (engine / "LICENSE").read_text(encoding="utf-8")
        with html.open("a", encoding="utf-8") as handle:
            handle.write(f"\n<!-- https://github.com/deepslit/holo-card-3d\n{notice}\n-->\n")
        if not args.html_only:
            stage("render", "--workers", str(args.workers))
            stage("verify")
        print(output)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as exc:
        sys.exit(f"flashcard: {exc}")
