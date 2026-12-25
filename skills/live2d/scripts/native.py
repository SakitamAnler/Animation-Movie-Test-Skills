"""Trace actual Easy crop coordinates and bridge full-size reviewed plates to manual cache."""
import argparse
import hashlib
import runpy
import sys
import weakref
from pathlib import Path

from PIL import Image

from common import add_scripts, inside, load, read, run_cli, save, sha


def install_trace(nb, root):
    """Observe macro_crop → save_rgba pairs for this process without editing upstream."""
    crop, write = nb.macro_crop, nb.save_rgba
    table = {}
    index = root / "index.json"
    root.mkdir(parents=True, exist_ok=True)
    save(index, {})

    def traced_crop(source, box, *args, **kwargs):
        result = crop(source, box, *args, **kwargs)
        key = id(result)
        digest = hashlib.sha256(source.tobytes()).hexdigest()
        f = root / (digest + ".png")
        if not f.exists():
            write(str(f), source)
        table[key] = (weakref.ref(result, lambda ref: table.pop(key, None)),
                      dict(box=list(map(int, box)), full=str(f), full_sha=sha(f),
                           canvas=list(map(int, source.shape[1::-1]))))
        return result

    def traced_write(path, rgba):
        result = write(path, rgba)
        f = Path(path).resolve()
        records = load(index)
        if id(rgba) in table and table[id(rgba)][0]() is rgba:
            records[str(f)] = dict(table[id(rgba)][1], crop_sha=sha(f))
        else:
            records.pop(str(f), None)
        save(index, records)
        return result

    nb.macro_crop, nb.save_rgba = traced_crop, traced_write


def trace(args):
    entry, root, *argv = args
    entry = Path(entry).resolve(strict=True)
    sys.path.insert(0, str(entry.parent))
    import nb3_runner
    install_trace(nb3_runner, Path(root).resolve())
    sys.argv = [str(entry), *argv]
    runpy.run_path(str(entry), run_name="__main__")


def create(a):
    root = a.job.resolve()
    source = root / "p0/art.png"
    ledger = load(root / "job.json")
    canvas = ledger["source"]["size"]
    with Image.open(source) as im:
        if list(im.size) != canvas or any(n % 16 for n in im.size):
            raise ValueError("Check master alignment. Do not use a padded or rescaled canvas here.")
    if a.mode == "id":
        add_scripts("easy", a.easy)
        from p1_parse_color_id import build_color_id_prompt
        prompt, refs, tag = build_color_id_prompt(ledger["tier"]), [str(source)], "full_color_id"
        record = dict(canvas=canvas)
    else:
        t = load(a.task)
        index = load(root / "native/index.json")
        placed = root / "native/placed_index.json"
        if placed.exists():
            index.update(load(placed))
        refs, boxes = [], []
        for item in t["input_images"]:
            f = Path(item).resolve(strict=True)
            rec = index.get(str(f))
            if not rec or rec["crop_sha"] != sha(f) or rec["canvas"] != canvas or sha(rec["full"]) != rec["full_sha"]:
                raise ValueError(f"No verified full-canvas parent for {f}. Trace again or resolve manually.")
            refs.append(rec["full"])
            boxes.append(rec["box"])
        if not boxes or any(box != boxes[0] for box in boxes):
            raise ValueError("Task has no common exact source ROI")
        prompt, tag = read(a.prompt).strip(), t["tag"]
        dest = inside(root, a.cwd.resolve() / t["expected_output_png"])
        if dest.suffix != ".png" or dest.exists() or not prompt:
            raise ValueError("Check prompt or manual output (must be a new PNG)")
        record = dict(canvas=canvas, box=boxes[0], task=str(a.task.resolve()), task_sha=sha(a.task),
                      target=str(dest), input_hashes=[sha(x) for x in t["input_images"]])
    folder = inside(root, a.out.resolve())
    folder.mkdir(parents=True, exist_ok=False)
    save(folder / "mapping.json", record)
    save(folder / "full.manual_task.json", dict(tag=tag, expected_output_png=str(folder / "plate.png"),
         input_images=refs, prompt=prompt, aspect_ratio=f"{canvas[0]}:{canvas[1]}", image_size="native"))
    print(folder / "full.manual_task.json", "canvas", canvas, "ROI", record.get("box"))


def place(a):
    folder = inside(a.job, a.out.resolve())
    rec = load(folder / "mapping.json")
    dest = inside(a.job, rec["target"])
    if sha(rec["task"]) != rec["task_sha"] or not a.note.strip():
        raise ValueError("Stale task or missing visual review")
    task = load(rec["task"])
    if [sha(f) for f in task["input_images"]] != rec["input_hashes"]:
        raise ValueError("Stale crop inputs")
    source = a.reviewed_plate or (folder / "plate.png")
    with Image.open(source) as im:
        if im.format != "PNG" or list(im.size) != rec["canvas"] or "A" not in im.getbands():
            raise ValueError("Expected a reviewed full-size transparent PNG")
        crop = im.convert("RGBA").crop(tuple(rec["box"]))
        lo, hi = crop.getchannel("A").getextrema()
        if lo == 255 or hi == 0:
            raise ValueError("Empty or completely opaque crop. Check alpha processing.")
        dest.parent.mkdir(exist_ok=True, parents=True)
        with dest.open("xb") as out:
            crop.save(out, format="PNG")
    save(folder / "placed.json", dict(review=a.note, source=str(source.resolve()), sha256=sha(source),
         crop_sha256=sha(dest), box=rec["box"], dimensions=crop.size))
    index = a.job / "native/placed_index.json"
    entries = load(index) if index.exists() else {}
    entries[str(dest)] = dict(box=rec["box"], canvas=rec["canvas"], crop_sha=sha(dest),
                              full=str(source.resolve()), full_sha=sha(source))
    save(index, entries)
    print("Cropped without scaling:", dest, crop.size)


def main():
    if sys.argv[1:2] == ["_trace"]:
        return trace(sys.argv[2:])
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    for name in ("id", "expand", "place"):
        s = sub.add_parser(name)
        s.add_argument("job", type=Path)
        s.add_argument("out", type=Path)
        if name == "id":
            s.add_argument("--easy")
        if name == "expand":
            for flag in ("task", "cwd", "prompt"):
                s.add_argument("--" + flag, required=True, type=Path)
        if name == "place":
            s.add_argument("--reviewed-plate", type=Path)
            s.add_argument("--note", required=True)
    a = p.parse_args()
    return place(a) if a.mode == "place" else create(a)


if __name__ == "__main__":
    run_cli(main)
