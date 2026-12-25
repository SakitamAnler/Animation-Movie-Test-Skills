"""Produce review evidence from an EasyVtuber flat PSD in master coordinates."""
import argparse
from copy import copy
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

from common import add_scripts, load, run_cli, save, sha


PALETTE = {
    "front_hair": "f34038", "side_hair": "2266ff", "back_hair": "702599", "ponytail": "9026aa",
    "hair_accessory": "fc28bf", "hair_shadow": "ab626a", "face": "ffdd58", "ear": "fb9f43",
    "eye": "00dbee", "iris": "168ebb", "brow": "74423b", "mouth": "ff6c9a", "hand": "abed46",
    "arm": "67c854", "skirt": "394b95", "ribbon": "00bd83", "collar": "d9ccef",
    "neck": "d59f79", "shirt": "ebe9eb", "leg": "bb8ccd",
}


def color(role):
    key = next((k for k in PALETTE if role == k or role.startswith(k + "_")), None)
    return tuple(bytes.fromhex(PALETTE.get(key, "999999")))


def flat(im, bg):
    result = Image.new("RGB", im.size, bg)
    result.paste(im, mask=im.getchannel("A"))
    return result


def probe(stack, spec, output, composite):
    """Displace the foreground relative to the underplate. ROI is in source pixels."""
    x, y, r, b = spec["roi"]
    h, w = stack[0].rgba.shape[:2]
    if not (0 <= x < r <= w and 0 <= y < b <= h):
        raise ValueError("Invalid ROI")
    front, under = set(spec["front"]), set(spec["under"])
    order = {l.name: i for i, l in enumerate(stack)}
    if not front or not under or max(order[k] for k in under) >= min(order[k] for k in front):
        raise ValueError("Check front/under stack order")
    shifts = spec["shifts"]
    if not shifts:
        raise ValueError("Specify measured displacements")
    mx, my = max(abs(dx) for dx, _ in shifts), max(abs(dy) for _, dy in shifts)
    x0, y0, x1, y1 = max(0, x-mx), max(0, y-my), min(w, r+mx), min(h, b+my)
    roi = np.s_[y-y0:b-y0, x-x0:r-x0]
    layers = []
    for layer in stack:
        l = copy(layer)
        l.rgba = l.rgba[y0:y1, x0:x1]
        layers.append(l)
    output.mkdir()
    def view(label, show=None, offset=None):
        vis = {l.name: l.visible and (show is None or l.name in show) for l in layers}
        im = composite(layers, visible_overrides=vis, offsets=offset)[roi]
        Image.fromarray(im).save(output / (label + ".png"))
        flat(Image.fromarray(im), (13, 118, 119)).save(output / (label + "-teal.png"))
        return im[..., 3] >= 128
    baseline = view("rest")
    a = view("front", front)
    z = view("under", under)
    view("without-front", set(order)-front)
    if not a.any() or not z.any():
        raise ValueError(f"{output.name}: no visible foreground or underplate in ROI (check clips)")
    maps = []
    for i, (dx, dy) in enumerate(shifts):
        mask = view(f"shift-{i:02d}", offset={k: (dx, dy) for k in front})
        lost = baseline & ~mask
        Image.fromarray(lost).save(output / f"lost-{i:02d}.png")
        maps.append(dict(dx=dx, dy=dy, lost_alpha_px=int(lost.sum())))
    return dict(spec=spec, overlap_px=int((a & z).sum()), shifts=maps)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("psd", "manifest", "source", "out"):
        p.add_argument("--" + arg, type=Path, required=True)
    p.add_argument("--easy")
    p.add_argument("--probes", type=Path, help="JSON list of foreground/underplate seam tests")
    p.add_argument("--export", action="store_true", help="Also export numbered full-canvas PNGs")
    p.add_argument("--custom-roles", action="store_true", help="Diagnostic only, retain unknown role warnings")
    a = p.parse_args()
    add_scripts("easy", a.easy)
    from psd_packager import read_psd_layers, validate_manifest, composite_ps
    with Image.open(a.source) as im:
        size = im.size
    manifest = load(a.manifest)
    if tuple(manifest["canvas"]) != size:
        raise ValueError("Manifest canvas differs from master")
    layers, canvas = read_psd_layers(str(a.psd))
    if tuple(canvas) != size or not layers:
        raise ValueError("Empty or wrong-sized PSD")
    warnings = validate_manifest(manifest, layers)
    errors = validate_manifest(manifest, layers, strict_roles=False) if a.custom_roles else warnings
    if errors:
        raise ValueError(errors[:10])
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    if a.export:
        (out / "png").mkdir()
    report = dict(source_sha256=sha(a.source), psd_sha256=sha(a.psd), manifest_sha256=sha(a.manifest),
                  canvas=size, palette=PALETTE, custom_roles=a.custom_roles, warnings=warnings,
                  threshold=128, layers=[], probes=[])
    base = Image.fromarray(composite_ps(layers))
    base.save(out / "rest.png")
    flat(base, "#172137").save(out / "dark.png")
    flat(base, "#fcfbf9").save(out / "light.png")
    if a.probes:
        for i, spec in enumerate(load(a.probes)):
            report["probes"].append(probe(layers, spec, out / f"probe-{i:02d}", composite_ps))
    sheet = None
    for i, (l, meta) in enumerate(zip(layers, manifest["layers"], strict=True)):
        if l.visible != bool(meta.get("visible_default", True)):
            raise ValueError(f"Visibility mismatch: {l.name}")
        image = Image.fromarray(l.rgba)
        tag = f"{i:03d}"
        if a.export:
            image.save(out / "png" / f"{tag}.png")
        bbox = image.getchannel("A").getbbox()
        if not bbox:
            raise ValueError(f"Empty layer: {l.name}")
        x0, y0, x1, y1 = bbox
        crop = image.crop(bbox)
        alpha = l.rgba[y0:y1, x0:x1, 3]
        mask = (alpha >= 128).astype(np.uint8)
        count, _, stats, _ = cv2.connectedComponentsWithStats(mask)
        pieces = sorted((int(v) for v in stats[1:, cv2.CC_STAT_AREA]), reverse=True)
        rgb = color(meta["role"])
        report["layers"].append(dict(number=tag, name=l.name, role=meta["role"], bbox=bbox,
                                     visible=bool(l.visible), rgb=rgb, components=count - 1,
                                     largest_areas=pieces[:10], smallest_area=min(pieces, default=0)))
        if i % 20 == 0:
            sheet = Image.new("RGB", (1280, 5 * 300), "#182034")
        x, y = i % 4 * 320, (i % 20 // 4)*300
        crop.thumbnail((302, 250), Image.Resampling.LANCZOS)
        sheet.paste(crop, (x+(320-crop.width)//2, y+10+(250-crop.height)//2), crop.getchannel("A"))
        draw = ImageDraw.Draw(sheet)
        draw.rectangle([x+8, y+267, x+28, y+286], fill=rgb)
        draw.text((x+36, y+270), f"{tag} {meta['role']} {'ON' if l.visible else 'OFF'}", fill="white")
        if i % 20 == 19 or i == len(layers)-1:
            sheet.save(out / f"pieces-{i//20:02d}.png")
        # In-memory labels only, after the actual composite and exports are finished.
        l.rgba[y0:y1, x0:x1, :3] = rgb
    Image.fromarray(composite_ps(layers)).save(out / "ownership.png")
    save(out / "layers.json", report)
    print(out, size, len(layers), "layers. Inspect images before accepting.")


if __name__ == "__main__":
    run_cli(main)
