"""Keep the VN work window at native scale and compose approved features on one base."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import shutil
import sys

import numpy as np
from PIL import Image, ImageOps
from psd_tools import PSDImage

from project import ALL, PARTS, box, ids, label, local, output, require, result, sha
from runtime import SKILL, read, run, save


def png(path, size=None):
    with Image.open(path) as image:
        require(image.format == "PNG" and not image.is_animated and (not size or image.size == tuple(size)),
                f"Expected a still PNG {size or ''}: {path}")
        return image.convert("RGBA")


def init(args):
    with Image.open(args.image) as image:
        require(not image.is_animated, "Choose one frame first.")
        source = ImageOps.exif_transpose(image).convert("RGBA")
    x, y, n = args.crop
    require(16 <= n <= 4096, "Use a 16–4096 pixel native face window.")
    crop = [x, y, n, n]
    ref = source.crop(box(crop, source.size))
    with output(args.job) as root:
        folder = root / "sources"
        (folder / "expressions").mkdir(parents=True)
        source.save(folder / "original.png")
        ref.save(folder / "face-reference.png")
        save(root / "project.json", {"crop": crop, "size": source.size, "source": sha(folder / "original.png")})
        save(root / "rig.json", {"expressions": ids(args.ids), "labels": {},
             "parts": dict.fromkeys(PARTS), "cleanup_regions": {}, "skinSamples": [],
             "featherReferencePixels": 3})
    if source.getchannel("A").getextrema()[0] == 255:
        print("Opaque source. Isolate the character before promising transparency.")
    print("Next: calibrate rig.json and supply aligned clean.png + expression PNGs under sources/.")


def check_pose_files(job, rig, n):
    keys = ids(rig["expressions"])
    for key in keys:
        label(rig.get("labels", {}).get(key, key))
    required = ALL if "embarrassed" in keys else PARTS
    require(set(required) <= rig["parts"].keys() <= set(ALL), "Check feature roles in rig.json.")
    for name in ("parts", "cleanup_regions"):
        for role, ellipse in rig.get(name, {}).items():
            require(role in ALL and isinstance(ellipse, list) and len(ellipse) == 4
                    and all(type(v) in (int, float) and np.isfinite(v) for v in ellipse)
                    and 0 <= ellipse[0] < n and 0 <= ellipse[1] < n
                    and 0 < ellipse[2] <= n and 0 < ellipse[3] <= n,
                    f"Calibrate {name}.{role} as [cx,cy,rx,ry].")
    require(rig["skinSamples"], "Measure skinSamples away from ink and shadows.")
    files = ["clean.png", "face-reference.png"] + [f"expressions/{key}.png" for key in keys]
    if rig.get("hairMask"):
        require(rig["hairMask"] == "sources/hair-mask.png", "Use sources/hair-mask.png.")
        files.append("hair-mask.png")
    for name in files:
        png(local(job, "sources/" + name), (n, n))
    return files


def add(root, info, role, image, x, y):
    require(role in ALL, f"Invalid role {role}")
    bounds = image.getchannel("A").getbbox()
    require(bounds, f"Empty {role}. Check the clean face, mask and alignment.")
    part = image.crop(bounds)
    rect = [x + bounds[0], y + bounds[1], *part.size]
    x0, y0, x1, y1 = box(rect, info["size"])
    a, b, c, d = box(info["crop"], info["size"])
    require(a <= x0 < x1 <= c and b <= y0 < y1 <= d, f"{role} exceeds the approved face window.")
    code = hashlib.sha256((role + str(rect)).encode() + part.tobytes()).hexdigest()
    key = "p" + code[:16]
    dest = root / "layers" / (key + ".png")
    if key not in info["layers"]:
        dest.parent.mkdir(exist_ok=True)
        part.save(dest)
        info["layers"][key] = {"role": role, "bounds": rect, "sha256": sha(dest)}
    return key


def start(root, base, crop, previous=None):
    box(crop, base.size)
    (root / "layers").mkdir()
    if previous:
        info = result(previous)
        require(list(base.size) == info["size"] and list(crop) == info["crop"],
                "Previous canvas or face window changed.")
        require(base.tobytes() == png(previous / "layers/base.png").tobytes(),
                "The clean base changed. Reuse the original clean layer and calibration.")
        for key in ["base", *info["layers"]]:
            shutil.copyfile(previous / f"layers/{key}.png", root / f"layers/{key}.png")
        return info
    base.save(root / "layers/base.png")
    return {"format": "expression/1", "size": list(base.size), "crop": list(crop),
            "base": sha(root / "layers/base.png"), "layers": {}, "poses": {}}


def place(image, rect, part):
    x, y, w, h = rect
    require(part.size == (w, h), "Layer bounds do not match its PNG.")
    image.alpha_composite(part, (x, y))


def compose(root, info, key):
    image = png(root / "layers/base.png", info["size"])
    parts = info["poses"][key]["parts"]
    for role in ALL:
        if role in parts:
            name = parts[role]
            place(image, info["layers"][name]["bounds"], png(root / f"layers/{name}.png"))
    return image


def build(args, cfg):
    job = args.job
    project = read(local(job, "project.json"))
    original = local(job, "sources/original.png")
    require(sha(original) == project["source"], "Original changed. Keep a separate project for new art.")
    source = png(original, project["size"])
    crop = project["crop"]
    x, y, n, height = crop
    require(n == height and 16 <= n <= 4096, "Expected a square native crop.")
    rect = box(crop, source.size)
    rig = read(local(job, "rig.json"))
    files = check_pose_files(job, rig, n)
    require(source.crop(rect).tobytes() == png(job / "sources/face-reference.png").tobytes(),
            "The face reference must match the unchanged source crop.")
    with TemporaryDirectory(prefix="vn-expression-") as temp, output(args.out) as root:
        vn = Path(temp)
        (vn / "sources/expressions").mkdir(parents=True)
        for name in files:
            shutil.copyfile(job / "sources" / name, vn / "sources" / name)
        shutil.copyfile(vn / "sources/face-reference.png", vn / "sources/original.png")
        rig.update(source="sources/original.png", clean="sources/clean.png",
                   crop=[0, 0, n, n], referenceSize=[n, n])
        save(vn / "rig.json", rig)
        run([sys.executable, Path(cfg["VN_ROOT"]) / "run.py", "--root", vn])
        report = read(vn / "qa/verification.json")
        require(report["passed"] is True, "VN validation did not pass.")
        base = source.copy()
        base.paste(png(vn / "layers/01-clean-base.png", (n, n)), (x, y))
        info = start(root, base, crop, args.previous)
        require(info.get("source", project["source"]) == project["source"], "Different original.")
        info["source"] = project["source"]
        allowed = np.asarray(png(vn / "qa/allowed-mask.png"))[:, :, 0] > 0
        require(not allowed.all(), "Restrict edits to measured features.")
        for key in rig["expressions"]:
            require(key not in info["poses"], f"Duplicate pose {key}. Append only new IDs.")
            ref = {}
            for role in (ALL if key == "embarrassed" else PARTS):
                ink = png(vn / f"layers/{key}__{role}.png", (n, n))
                require(not np.any(np.asarray(ink)[:, :, 3][~allowed]), "Ink outside approved mask.")
                ref[role] = add(root, info, role, ink, x, y)
            info["poses"][key] = {"label": rig.get("labels", {}).get(key, key), "parts": ref}
            made = compose(root, info, key)
            require(made.crop(rect).tobytes() == png(vn / f"exports/native/{key}.png").tobytes(),
                    f"{key}: review part overlap, transparency, or layer order.")
        save(root / "qa/vn.json", report)
        shutil.copyfile(vn / "qa/allowed-mask.png", root / "qa/allowed-mask.png")
        finish(root, info, cfg)


def layers(args, cfg):
    """Reuse ordinary pixel layers from a PSD, or positioned PNGs beside the mapping."""
    mapping = read(args.map)
    folder = args.map.resolve().parent
    names = {}
    if "psd" in mapping:
        doc = PSDImage.open(local(folder, mapping["psd"]))
        require(list(doc.size) == mapping["size"], "PSD canvas mismatch.")
        for layer in doc.descendants():
            if not layer.is_group():
                names.setdefault(layer.name, []).append(layer)

    def get(name):
        if "psd" in mapping:
            require(len(names.get(name, [])) == 1, f"Missing or ambiguous PSD layer: {name}")
            layer = names[name][0]
            require(layer.kind == "pixel" and not layer.has_mask() and not layer.clipping
                    and layer.opacity == 255 and layer.blend_mode.value == b"norm",
                    f"Bake effects, masks and blend modes into a separate RGBA asset: {name}")
            return layer.topil().convert("RGBA"), layer.left, layer.top
        entry = mapping["files"][name]
        return png(local(folder, entry["file"])), entry.get("x", 0), entry.get("y", 0)

    plate, x, y = get(mapping["base"])
    box([x, y, *plate.size], mapping["size"])
    base = Image.new("RGBA", tuple(mapping["size"]))
    base.paste(plate, (x, y))
    with output(args.out) as root:
        info = start(root, base, mapping["crop"], args.previous)
        for key in ids(mapping["poses"]):
            require(key not in info["poses"], f"Duplicate pose {key}.")
            pose = mapping["poses"][key]
            roles = pose["parts"]
            require(set(PARTS) <= roles.keys() <= set(ALL), "Map both eyes, both brows and mouth.")
            refs = {role: add(root, info, role, *get(name)) for role, name in roles.items()}
            info["poses"][key] = {"label": label(pose.get("label", key)), "parts": refs}
        finish(root, info, cfg)


def gallery(folder, titles):
    from html import escape

    items = "".join(f'<figure><img src="{key}.png" alt="{escape(name)}">'
                    f'<figcaption>{escape(name)}</figcaption></figure>' for key, name in titles.items())
    (folder / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        '<title>Expressions</title><style>body{background:#f4f5f9;color:#263654;font:16px system-ui;'
        'display:grid;gap:18px;grid-template-columns:repeat(auto-fit,minmax(min(270px,100%),1fr));'
        'margin:4%}figure{margin:0;padding:14px;background:white;border-radius:16px}'
        'img{display:block;width:100%}figcaption{text-align:center;margin-top:12px}</style>' + items,
        encoding="utf-8")


def finish(root, info, cfg):
    keys = ids(info["poses"])
    used = {key for pose in info["poses"].values() for key in pose["parts"].values()}
    for key in set(info["layers"]) - used:
        (root / f"layers/{key}.png").unlink()
        del info["layers"][key]
    info["layers"] = {key: data for role in ALL for key, data in info["layers"].items()
                      if data["role"] == role}
    for folder in ["exports/native", "masters", "preview", "qa"]:
        (root / folder).mkdir(exist_ok=True, parents=True)
    base = png(root / "layers/base.png", info["size"])
    alpha = base.getchannel("A").tobytes()
    crop = box(info["crop"], base.size)
    titles, seen = {}, set()
    for key in keys:
        pose = info["poses"][key]
        titles[key] = label(pose["label"])
        image = compose(root, info, key)
        require(image.getchannel("A").tobytes() == alpha, f"{key}: ink crosses a transparent edge.")
        target = root / f"exports/native/{key}.png"
        image.save(target)
        digest = sha(target)
        require(not pose.get("sha256") or pose["sha256"] == digest,
                f"Unrelated expression changed: {key}. Keep the same PNG encoder or reuse original files.")
        require(digest not in seen, f"{key}: duplicate pose. Supply a distinct expression.")
        seen.add(digest)
        pose["sha256"] = digest
        image.crop(crop).save(root / f"preview/{key}.png")
    gallery(root / "preview", titles)
    save(root / "manifest.json", info)
    run(["node", SKILL / "scripts/master.cjs", cfg["VN_ROOT"], root])
    master = root / "masters/Expressions.psd"
    doc = PSDImage.open(master)
    require(doc.size == tuple(info["size"]) and len(doc) == 1 + len(info["layers"]),
            "PSD canvas or layer count mismatch.")
    save(root / "qa/report.json", {"master": sha(master), "layers": len(doc), "poses": keys,
         "transparent_pixels_present": base.getchannel("A").getextrema()[0] == 0,
         "alpha_preserved": True, "psd_readback": True, "photoshop_checked": False,
         "visual_review": "pending"})
    print(f"{len(keys)} poses, {len(doc)} pixel layers. Review preview/index.html.")


def compare(args):
    info = result(args.source)
    require(args.pose in info["poses"], "Unknown expression.")
    require(2 <= len(args.options) <= 8, "Supply 2–8 transparent mouth patches in A, B, C order.")
    x, y, w, h = args.box
    box(args.box, info["size"])
    a, b, c, d = box(info["crop"], info["size"])
    require(a <= x < x+w <= c and b <= y < y+h <= d, "Mouth box outside face.")
    pose = info["poses"][args.pose]
    ax, ay, bx, by = box(info["layers"][pose["parts"]["mouth"]]["bounds"], info["size"])
    require(x <= ax < bx <= x+w and y <= ay < by <= y+h, "Include the entire old lip contour.")
    for role, ref in pose["parts"].items():
        if role.startswith(("eye_", "brow_")):
            l, t, r, bot = box(info["layers"][ref]["bounds"], info["size"])
            require(r <= x or l >= x+w or bot <= y or t >= y+h, "The mouth box overlaps the eyes or brows.")
    original = compose(args.source, info, args.pose)
    del pose["parts"]["mouth"]
    under = compose(args.source, info, args.pose)
    with output(args.out) as root:
        names = {"original": "原版"}
        original.crop((a, b, c, d)).save(root / "original.png")
        choices = {}
        for i, option in enumerate(args.options):
            letter = chr(65+i)
            ink = png(option, (w, h))
            require(ink.getchannel("A").getbbox() and ink.getchannel("A").getextrema()[0] == 0,
                    "Use isolated lip ink with transparency.")
            edited = under.copy()
            place(edited, args.box, ink)
            require(edited.getchannel("A").tobytes() == original.getchannel("A").tobytes(),
                    "Patch crosses a transparent edge.")
            ink.save(root / f"ink-{letter}.png")
            edited.crop((a, b, c, d)).save(root / (letter + ".png"))
            choices[letter] = {"ink": sha(root / f"ink-{letter}.png"), "face": sha(root / (letter + ".png"))}
            names[letter] = letter
        require(len({c["face"] for c in choices.values()} | {sha(root / "original.png")}) == len(names),
                "Duplicate mouth candidates.")
        gallery(root, names)
        save(root / "choices.json", {"manifest": sha(args.source / "manifest.json"), "pose": args.pose,
             "bounds": args.box, "options": choices})


def choose(args, cfg):
    info = result(args.source)
    choice = read(local(args.study, "choices.json"))
    require(sha(args.source / "manifest.json") == choice["manifest"], "These choices belong to a different revision.")
    letter = args.letter.upper()
    require(len(letter) == 1 and letter in "ABCDEFGH" and letter in choice["options"], "Unknown choice.")
    approved = choice["options"][letter]
    ink = local(args.study, f"ink-{letter}.png")
    face = local(args.study, f"{letter}.png")
    require(sha(ink) == approved["ink"] and sha(face) == approved["face"], "Candidate changed since preview.")
    x, y, w, h = choice["bounds"]
    box(choice["bounds"], info["size"])
    with output(args.out) as root:
        info = start(root, png(args.source / "layers/base.png"), info["crop"], args.source)
        pose = info["poses"][choice["pose"]]
        pose["parts"]["mouth"] = add(root, info, "mouth", png(ink, (w, h)), x, y)
        pose.pop("sha256")
        pose["approved_mouth"] = {"letter": letter, "sha256": sha(ink)}
        preview = compose(root, info, choice["pose"]).crop(box(info["crop"], info["size"]))
        require(preview.tobytes() == png(face).tobytes(), "Final face differs from selected preview.")
        finish(root, info, cfg)
