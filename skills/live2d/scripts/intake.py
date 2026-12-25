"""Recognise a single supplied asset. Only read local data, never execute a model package."""
from pathlib import Path, PurePosixPath
import os
import shutil
import stat
import tempfile
import zipfile

from common import inside, load, sha


def reserved(part):
    return os.path.isreserved(part) if hasattr(os.path, "isreserved") else Path(part).is_reserved()


def model_entry(names):
    entries = [name for name in names if name.endswith(".model3.json")
               and not name.endswith("_nophys.model3.json")
               and "__MACOSX" not in PurePosixPath(name).parts]
    if len(entries) != 1:
        if not entries:
            raise ValueError("没有找到 .model3.json。请选择含模型入口、.moc3 和贴图的完整目录或 ZIP。")
        raise ValueError("找到多个模型入口，请指定要用的 .model3.json 文件。\n" + "\n".join(sorted(entries)[:12]))
    return entries[0]


def archive_files(archive):
    """Whitelist data files. Keep only the selected model subtree on import."""
    names, seen = {}, set()
    try:
        for member in archive.infolist():
            if member.is_dir():
                continue
            parts = member.filename.replace("\\", "/").split("/")
            name = "/".join(parts)
            if (any(p in ("", ".", "..") or ":" in p or p.rstrip(" .") != p
                    or reserved(p) for p in parts)
                    or stat.S_ISLNK(member.external_attr >> 16) or name.casefold() in seen):
                raise ValueError(f"ZIP 内存在越界、重复或不安全路径，未导入 {name}")
            seen.add(name.casefold())
            if name.lower().endswith((".json", ".moc3", ".png", ".jpg", ".jpeg", ".webp", ".wav", ".ogg", ".mp3")):
                names[name] = member
    except (KeyError, UnicodeError) as exc:
        raise ValueError("无法读出模型 ZIP 的文件名。请先提供解压后的模型目录。") from exc
    return names


def identify(source):
    p = Path(source).expanduser().resolve(strict=True)
    if p.is_dir():
        if (p / "job.json").is_file():
            raise ValueError(f"这是已有任务。请使用 guide --job \"{p}\" 继续，保留原记录。")
        entry = model_entry([f.relative_to(p).as_posix() for f in p.rglob("*.model3.json") if f.is_file()])
        p = inside(p, entry)
    if p.name.endswith(".model3.json"):
        return p, "video"
    if p.name.endswith(".vtube.json"):
        cfg = load(p)["FileReferences"]
        return inside(p.parent, cfg["Model"]).resolve(strict=True), "video"
    if p.suffix.lower() == ".zip":
        try:
            with zipfile.ZipFile(p) as z:
                model_entry(archive_files(z))
        except zipfile.BadZipFile as exc:
            raise ValueError("ZIP 文件无效，无法读取 VTS 模型目录。") from exc
        return p, "video"
    if p.suffix.lower() in (".psd", ".psb"):
        return p, "from-psd"
    if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"):
        return p, "full"
    if p.suffix.lower() == ".moc3":
        raise ValueError("单个 .moc3 缺少贴图和配置。请提供含 .model3.json 的角色目录或完整 ZIP。")
    if p.suffix.lower() == ".cmo3":
        raise ValueError("这是 Cubism 编辑器工程。请提供已导出的运行模型目录，包含 .model3.json、.moc3 和贴图。")
    if p.suffix.lower() == ".json":
        raise ValueError("动作或配置文件需要对应的模型。请提供含 .model3.json、.moc3 和贴图的完整目录。")
    raise ValueError("请提供立绘、分层 PSD、完整模型目录、.model3.json 或 VTS ZIP。")


def import_zip(path, job):
    """Check references before publishing a private copy. Preserve the source archive."""
    from check_bundle import resources
    if job.exists():
        raise ValueError("任务目录已存在，使用 guide --job 继续，或为新版本指定空闲路径。")
    job.parent.mkdir(parents=True, exist_ok=True)
    original = sha(path)
    with tempfile.TemporaryDirectory(dir=job.parent, prefix="model-check-") as tmp:
        root = Path(tmp)
        with zipfile.ZipFile(path) as z:
            listing = archive_files(z)
            entry = model_entry(listing)
            folder = PurePosixPath(entry).parent
            if sum(item.file_size for item in listing.values()) > shutil.disk_usage(root).free:
                raise ValueError("可用磁盘空间不足，无法展开模型。")
            for name, member in listing.items():
                if not PurePosixPath(name).is_relative_to(folder):
                    continue
                dest = inside(root, name)
                dest.parent.mkdir(parents=True, exist_ok=True)
                with z.open(member) as src, dest.open("xb") as output:
                    shutil.copyfileobj(src, output, 1024 * 1024)
        model = inside(root, entry)
        bundle = resources(model)
        if sha(path) != original:
            raise ValueError("导入期间 ZIP 已改变，请重新检查。")
        stage = Path(tempfile.mkdtemp(dir=root))
        # Never expose unrelated archive entries to the project or its executable search paths.
        for name in bundle["files"]:
            dest = inside(stage, name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(inside(model.parent, name), dest)
        if resources(stage / model.name)["files"] != bundle["files"]:
            raise ValueError("复制后的模型与 ZIP 引用不一致。")
        job.mkdir()
        stage.rename(job / "input")
    return job / "input" / model.name, dict(path=str(path), sha256=original, entry=entry)
