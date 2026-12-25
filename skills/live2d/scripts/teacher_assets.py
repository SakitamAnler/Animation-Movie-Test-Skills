"""THA4 mode_07 source and weights. Only the installer may fetch with explicit opt-in."""
from pathlib import Path
import hashlib
import os
import shutil
import tempfile
import urllib.request
import zipfile

REPO = "https://github.com/pkhungurn/talking-head-anime-4-demo"
REVISION = "320640116abd604de22d7b56faec85b4d95770e0"
MODE = "src/tha4/poser/modes/mode_07.py"
MODELS = REPO + "#download-the-modelsdataset-files"
# Public model archive linked in the pinned upstream README (direct download).
ARCHIVE = ("https://www.dropbox.com/scl/fi/7wec0sur7449iqgtlpi3n/tha4-models.zip"
           "?rlkey=0f9d1djmbvjjjn09469s1adx8&dl=1")
# Digests of the five reference mode_07 files tested with this module.
DIGESTS = {
    "body_morpher": "882b1f7f0ff1cc4bed9d9fd21bd55a465f9dc9861c016de984d6f2105ea2f073",
    "eyebrow_decomposer": "0648f8f649212b0ebba62630d289112395862d486d927d28a1dda12583e42178",
    "eyebrow_morphing_combiner": "07211acbba94eec777b894abfef6fe14504a9066dfd97fe828f1889f6031201a",
    "face_morpher": "64487e894d6a6d7fdac8c9103ab8dcb7313ea0cb19d58116863a6b696ed2faaa",
    "upscaler": "a6bc1c8ad2c56ee25d7a8e29796f922d9210c65ed2969fa512726278a5e2cb0f",
}


def missing(folder):
    files = [name + ".pt" for name in DIGESTS]
    return [f for f in files if not folder or not (folder / f).is_file() or not (folder / f).stat().st_size]


def weights_dir(root, explicit=None):
    if explicit:
        return Path(explicit).expanduser().resolve()
    if root:
        folders = [Path(root) / sub for sub in ("data/tha4", "data/models/mode_07")]
        return min(folders, key=lambda folder: len(missing(folder)))
    return None


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


class WeightError(ValueError):
    """Missing or invalid official model data."""


def verify(folder):
    bad = missing(folder)
    if not bad:
        bad = [f"{key}.pt" for key, wanted in DIGESTS.items() if digest(folder / f"{key}.pt") != wanted]
    if bad:
        raise WeightError(f"THA4 mode_07 权重缺失或与发布版不符 {', '.join(bad)}\n{MODELS}")


def assets():
    value = os.getenv("THA4_ROOT")
    root = Path(value).expanduser().resolve() if value else None
    weights = weights_dir(root, os.getenv("LIVE2D_THA4_WEIGHTS"))
    return root, weights


def unpack(archive, dest):
    """Read only named regular data, never extract paths or run downloaded pickle code."""
    with zipfile.ZipFile(archive) as z:
        for name in DIGESTS:
            filename = name + ".pt"
            entries = [e for e in z.infolist() if e.filename.split("/")[-1] == filename]
            if len(entries) != 1 or not 0 < entries[0].file_size <= 200_000_000:
                raise ValueError(f"权重 ZIP 中 {filename} 缺失、重复或大小异常")
            with z.open(entries[0]) as src, (dest / filename).open("xb") as out:
                shutil.copyfileobj(src, out, 1024 * 1024)
    verify(dest)


def import_weights(runtime, local_zip=None):
    dest = runtime / ("mode_07-" + REVISION[:8])
    if dest.exists():
        verify(dest)
        return dest
    with tempfile.TemporaryDirectory(dir=runtime, prefix="teacher-") as tmp:
        archive = local_zip or Path(tmp) / "tha4-models.zip"
        if not local_zip:
            print("THA4 mode_07 · CC BY-NC 4.0 · 约 610 MB", MODELS, flush=True)
            with urllib.request.urlopen(ARCHIVE, timeout=90) as src, archive.open("xb") as out:
                for data in iter(lambda: src.read(1024 * 1024), b""):
                    if out.tell() + len(data) > 800_000_000:
                        raise ValueError("THA4 archive size exceeded")
                    out.write(data)
        stage = Path(tmp) / "weights"
        stage.mkdir()
        try:
            unpack(archive, stage)
        except (zipfile.BadZipFile, EOFError) as error:
            raise ValueError(f"无效的模型 ZIP，使用 --tha4-weights 指向本地文件。{MODELS}") from error
        stage.rename(dest)
    return dest
