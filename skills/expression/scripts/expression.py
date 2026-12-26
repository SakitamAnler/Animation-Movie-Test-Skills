"""Prepare, assemble, refine and deliver same-canvas character expressions."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

from project import DEFAULT, result
from runtime import check, require, run, settings


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command")
    guide = sub.add_parser("guide", help="Inspect prerequisites and identify the next step")
    guide.add_argument("--model", action="store_true")
    guide.add_argument("--source", type=Path, help="Artwork, PSD, work folder or an earlier result")
    init = sub.add_parser("init", help="Save an immutable reference and an uncalibrated face rig")
    init.add_argument("job", type=Path)
    init.add_argument("--image", type=Path, required=True)
    init.add_argument("--crop", nargs=3, type=int, required=True, metavar=("LEFT", "TOP", "SIDE"))
    init.add_argument("--ids", nargs="+", default=list(DEFAULT))
    for cmd, source, helptext in [
        ("build", "job", "Run the VN assembler on aligned local face art"),
        ("layers", "map", "Reuse PSD pixel layers or positioned PNG parts"),
        ("compare", "source", "Preview lip candidates without changing any approved result"),
        ("choose", "source", "Apply an approved preview by letter to a new edition"),
        ("model", "source", "Create an independent face-only model from a finished result"),
    ]:
        mode = sub.add_parser(cmd, help=helptext)
        mode.add_argument(source, type=Path)
        mode.add_argument("--out", type=Path, required=True)
        if cmd in ("build", "layers"):
            mode.add_argument("--previous", type=Path, help="Append to this earlier result")
        elif cmd == "compare":
            mode.add_argument("--pose", required=True)
            mode.add_argument("--box", nargs=4, type=int, required=True, metavar=("X", "Y", "W", "H"))
            mode.add_argument("--options", type=Path, required=True, nargs="+")
        elif cmd == "choose":
            mode.add_argument("--study", type=Path, required=True)
            mode.add_argument("--letter", required=True)
        else:
            mode.add_argument("--motion", type=Path, required=True)
    package = sub.add_parser("pack", help="Create a verified static or model ZIP")
    package.add_argument("source", type=Path)
    package.add_argument("--zip", type=Path, required=True)
    package.add_argument("--replace-sha256", help="Only for an explicitly approved replacement")
    return p


def guide(args, cfg):
    path = args.source
    for key, ok in check(cfg, args.model).items():
        print("OK  " if ok else "MISS", key)
    if not path:
        print("Provide an illustration, PSD, or the folder of the last approved export.")
    elif not path.exists():
        raise ValueError("No such source: " + str(path))
    elif path.is_file() and path.suffix.lower() == ".psd":
        print("Inspect pixel layers and map names to roles. Reuse with layers, without redrawing.")
    elif path.is_file() and path.suffix.lower() in {".zip", ".json", ".moc3"}:
        print("Inspect the existing model and settings. Locate matching layers before rebinding.")
    elif path.is_file():
        print("Select the character, check alpha, then init; prepare clean face and aligned expressions.")
    elif (path / "manifest.json").exists():
        info = result(path)
        print("Existing poses:", ", ".join(info["poses"]))
        print("Append with --previous, compare one mouth, choose the approved ink, model or pack.")
    elif (path / "project.json").exists():
        print("Calibrate rig.json, check sources/clean.png and sources/expressions/, then build.")
    elif (path / "qa/core.json").exists():
        print("Inspect VTubeStudio/ and qa/core.json. Review the actual motion before packing.")
    else:
        print("Find project.json, manifest.json, or a layered PSD. Do not overwrite this folder.")


def main():
    args = parser().parse_args()
    cfg = settings()
    if not args.command:
        args = parser().parse_args(["guide"])
    if args.command == "guide":
        return guide(args, cfg)
    if args.command == "pack":
        from delivery import pack
        return pack(args)
    if not Path(cfg["Python"]).is_file():
        raise ValueError("Missing Python runtime. See install.py --check.")
    if os.path.normcase(os.path.abspath(cfg["Python"])) != os.path.normcase(os.path.abspath(sys.executable)):
        if os.environ.get("_EXPRESSION_PYTHON"):
            raise ValueError("Configured Python path does not resolve. Pass the actual venv executable.")
        run([cfg["Python"], Path(__file__).resolve(), *sys.argv[1:]],
            env={**os.environ, "_EXPRESSION_PYTHON": "1"})
        return
    if args.command in {"build", "layers", "choose", "model"}:
        require(cfg, args.command == "model")
    if args.command == "model":
        from model import build
        build(args, cfg)
    else:
        import assembly
        if args.command in {"init", "compare"}:
            getattr(assembly, args.command)(args)
        else:
            getattr(assembly, args.command)(args, cfg)
    print("Created", args.job if args.command == "init" else args.out)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, ImportError, subprocess.CalledProcessError) as error:
        sys.exit(f"expression: {error}. See README.md and install.py --check.")
