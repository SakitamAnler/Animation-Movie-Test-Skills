"""Package only known customer files. Check all archived bytes before publishing."""
from pathlib import Path
import hashlib
import os
import re
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

from project import local, require, result, sha
from runtime import read


def items(folder):
    if (folder / "manifest.json").exists():
        info = result(folder)
        report = read(local(folder, "qa/report.json"))
        master = "masters/Expressions.psd"
        require(sha(local(folder, master)) == report["master"], "Master was changed after export.")
        return [master, "preview/index.html"] + [f"{part}/{key}.png" for key in info["poses"]
                                                for part in ("exports/native", "preview")]
    report = read(local(folder, "qa/core.json"))
    name = report["model"]
    require(re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,39}", name) and report["consistency"] is True,
            "Invalid model report.")
    prefix = "VTubeStudio/" + name + "/"
    manifest = read(local(folder, prefix + name + ".model3.json"))["FileReferences"]
    vtube = read(local(folder, prefix + name + ".vtube.json"))
    files = {name + ext for ext in (".moc3", ".model3.json", ".vtube.json")} | {"icon.png", "base.png"}
    require(manifest["Moc"] == name+".moc3" and vtube["FileReferences"]["Model"] == name+".model3.json",
            "Invalid model references.")
    files.update(manifest["Textures"])
    files.update(e["File"] for e in manifest["Expressions"])
    files.update(e["File"] for group in manifest["Motions"].values() for e in group)
    require(set(report["files"]) == files, "Unexpected model file list.")
    for filename in sorted(files):
        require(re.fullmatch(r"[\w-]+\.(?:png|moc3|(?:model3|exp3|motion3|vtube)\.json)", filename),
                "Unexpected runtime file.")
        require(sha(local(folder, prefix + filename)) == report["files"][filename], f"Changed: {filename}")
    return [prefix + file for file in sorted(files)]


def pack(args):
    dest = args.zip.absolute()
    require(dest.suffix.lower() == ".zip" and not dest.is_symlink(), "Supply a regular .zip path.")
    current = sha(dest) if dest.is_file() else None
    require((not dest.exists() and not args.replace_sha256) or
            (current and args.replace_sha256 == current), "Choose a new ZIP or confirm the current SHA-256.")
    files = items(args.source)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        scratch = Path(tmp) / "delivery.zip"
        with ZipFile(scratch, "x", compression=ZIP_DEFLATED, compresslevel=4) as z:
            for filename in files:
                z.write(local(args.source, filename), filename)
        with ZipFile(scratch) as z:
            require(z.namelist() == files and z.testzip() is None, "ZIP verification failed.")
            for filename in files:
                digest = hashlib.sha256()
                with z.open(filename) as f:
                    for block in iter(lambda: f.read(1 << 20), b""):
                        digest.update(block)
                require(digest.hexdigest() == sha(local(args.source, filename)), f"ZIP changed: {filename}")
        if current:
            require(not dest.is_symlink() and sha(dest) == current, "ZIP changed during packaging.")
            os.replace(scratch, dest)
        else:
            os.link(scratch, dest)
    print(dest, sha(dest))
