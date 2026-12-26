"""Project format and safety checks. This module uses only the standard library."""
import hashlib
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import contextmanager

from runtime import read

PARTS = ("brow_left", "brow_right", "eye_left", "eye_right", "mouth")
ALL = (*PARTS, "blush_left", "blush_right")
DEFAULT = ("neutral", "joy", "surprised", "angry", "sad", "shy")
DEVICES = {"con", "prn", "aux", "nul", *(f"{x}{i}" for x in ("com", "lpt") for i in range(1, 10))}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def ids(values):
    require(isinstance(values, (list, dict)) and 1 <= len(values) <= 32, "Expected 1–32 expressions.")
    for key in values:
        require(isinstance(key, str) and re.fullmatch("[a-z][a-z0-9_]{0,39}", key)
                and key not in DEVICES, f"Invalid expression ID: {key!r}")
    require(len(set(values)) == len(values), "Duplicate expression IDs.")
    return list(values)


def label(value):
    require(isinstance(value, str) and 0 < len(value.strip()) <= 64
            and not any(c in "<>&" or ord(c) < 32 for c in value), "Use a short plain-text label.")
    return value


def sha(file):
    h = hashlib.sha256()
    with file.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def local(root, name):
    require(isinstance(name, str) and name and ":" not in name and "\\" not in name
            and not Path(name).is_absolute() and ".." not in Path(name).parts, f"Invalid path: {name!r}")
    file = (root / name).resolve()
    require(file.is_relative_to(root.resolve()) and file.is_file(), f"Missing or external file: {name}")
    return file


def box(rect, size):
    require(isinstance(rect, (tuple, list)) and len(rect) == 4
            and all(type(n) is int for n in rect), "Expected [left,top,width,height] in pixels.")
    x, y, w, h = rect
    require(x >= 0 and y >= 0 and w > 0 and h > 0 and x+w <= size[0] and y+h <= size[1],
            f"Rectangle {rect} outside canvas {size}.")
    return x, y, x+w, y+h


@contextmanager
def output(path):
    require(not path.exists() and not path.is_symlink(), f"Choose a new output directory: {path}")
    path = path.absolute()
    path.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=path.parent, prefix=".expression-") as tmp:
        work = Path(tmp) / "new"
        work.mkdir()
        yield work
        require(not path.exists() and not path.is_symlink(), "Output was created during processing.")
        work.rename(path)


def result(path, exports=True):
    info = read(local(path, "manifest.json"))
    require(info["format"] == "expression/1", "Expected an expression output directory.")
    box(info["crop"], info["size"])
    for key, data in info["layers"].items():
        require(re.fullmatch("p[0-9a-f]{16}", key) and data["role"] in ALL, "Unknown layer.")
        box(data["bounds"], info["size"])
        require(sha(local(path, f"layers/{key}.png")) == data["sha256"], "Changed layer: " + key)
    for key in ids(info["poses"]):
        pose = info["poses"][key]
        label(pose["label"])
        require(set(PARTS) <= pose["parts"].keys() <= set(ALL), "Missing or unknown feature in " + key)
        for role, ref in pose["parts"].items():
            require(info["layers"][ref]["role"] == role, "Layer role mismatch in " + key)
        if exports:
            require(sha(local(path, f"exports/native/{key}.png")) == pose["sha256"], "Changed PNG: " + key)
    require(sha(local(path, "layers/base.png")) == info["base"], "Changed base layer.")
    return info
