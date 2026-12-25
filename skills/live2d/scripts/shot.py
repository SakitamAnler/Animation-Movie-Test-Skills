"""Read a real Cubism model, verify poses, and render with live's custom renderer."""
import argparse
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

from common import add_scripts, load, run_cli, save, sha
from check_bundle import inspect_core, resources
from motion3_source import evaluator, replay_scene, track_report


def beat_indices(samples):
    """Sample extrema, blink events and intermediate eyelid poses, not just equal intervals."""
    indices = {0, len(samples) - 1}
    for key in samples[0]:
        vals = [pose[key] for pose in samples]
        lo, hi = min(vals), max(vals)
        if hi - lo < 1e-6:
            continue
        indices.update((vals.index(lo), vals.index(hi)))
        if "Eye" in key and key.endswith("Open"):
            mid = (lo + hi) / 2
            for i in range(1, len(vals)):
                if (vals[i-1] < mid) != (vals[i] < mid):
                    indices.update((i-1, i))
    return sorted(indices)


def beat_sheets(out, samples, size):
    from PIL import Image, ImageDraw
    picks = beat_indices(samples)
    h = round(320 * size[1] / size[0])
    for i in range(0, len(picks), 12):
        group = picks[i:i+12]
        sheet = Image.new("RGB", (320 * min(4, len(group)), (h + 22) * ((len(group)+3)//4)), "#182034")
        draw = ImageDraw.Draw(sheet)
        for j, idx in enumerate(group):
            x, y = j % 4 * 320, j // 4 * (h + 22)
            with Image.open(out / "frames" / f"f{idx:03d}.png") as im:
                sheet.paste(im.resize((320, h), Image.Resampling.LANCZOS), (x, y))
            draw.text((x+8, y+h+3), f"frame {idx}", fill="white")
        sheet.save(out / "out" / f"beats-{i//12:02d}.jpg", quality=94)
    return picks


def check_pose(pose, ranges):
    for name, value in pose.items():
        if name not in ranges:
            raise ValueError(f"Unknown track: {name}")
        lo, hi, _ = ranges[name]
        if not math.isfinite(value) or not lo - 1e-6 <= value <= hi + 1e-6:
            raise ValueError(f"{name}={value} outside [{lo}, {hi}]")


def scene_samples(scene, ranges, physics, track, simulate):
    fps, dur, loop = scene["fps"], scene["duration"], scene.get("loop", False)
    if fps not in (15, 20, 30, 60) or not isinstance(fps, int) or not isinstance(loop, bool):
        raise ValueError("Choose 15/20/30/60 fps and a boolean loop")
    n, step = round(fps * dur), 60 // fps
    if n < 2 or abs(n - fps * dur) > 1e-6:
        raise ValueError("Duration × fps must be an integer of at least 2")
    if len(scene["size"]) != 2 or any(not isinstance(x, int) or x < 2 or x % 2 for x in scene["size"]):
        raise ValueError("Even positive width and height required")
    keys = scene["keys"]
    if not keys:
        raise ValueError("No animation tracks")
    owned = {o["Destination"]["Id"] for g in physics for o in g["Output"]}
    if owned & keys.keys():
        raise ValueError(f"Duplicate physics drive: {sorted(owned & keys.keys())}")
    if scene.get("interpolation") == "motion3":
        functions = {k: evaluator(v) for k, v in keys.items()}
        duration = scene["source_duration"]
        if loop and any(abs(fn(0)-fn(duration)) > 1e-5 for fn in functions.values()):
            raise ValueError("Loop endpoints differ. Review motion blending before exporting a loop.")
        frames = [{k: fn(i*duration/(n*step)) for k, fn in functions.items()} for i in range(n*step)]
        for pose in frames:
            check_pose(pose, ranges)
    else:
        for name, curve in keys.items():
            track(curve, 0)
            for value in ([v for _, v in curve] if isinstance(curve, list) else [curve]):
                check_pose({name: value}, ranges)
            if loop and abs(track(curve, 0) - track(curve, 1)) > 1e-6:
                raise ValueError(f"Unclosed loop: {name}")
        denom = n if loop else n - 1
        frames = [{k: track(curve, min(1, i / (denom * step))) for k, curve in keys.items()}
                  for i in range(n * step)]
    base = frames[::step]
    # Warm up with complete cycles for loops. Export only the last cycle.
    work = [dict(p) for p in (frames * (3 if loop else 1))]
    for group in physics:
        result = simulate(group, work, ranges)
        for name, values in result.items():
            for pose, val in zip(work, values, strict=True):
                lo, hi, default = ranges[name]
                factor = scene.get("physics_strength", 100) / 100
                pose[name] = min(hi, max(lo, default + factor*(float(val) - default)))
    samples = work[-len(frames)::step]
    for pose in samples:
        check_pose(pose, ranges)
    return base, samples


def motion3(base, fps, loop):
    curves = []
    for key in base[0]:
        values = [s[key] for s in base]
        values.append(values[0] if loop else values[-1])
        seg = [0, values[0]]
        for i, value in enumerate(values[1:], 1):
            seg.extend([0, i / fps, value])
        curves.append(dict(Target="Parameter", Id=key, Segments=seg))
    n, k = len(base), len(curves)
    return dict(Version=3, Meta=dict(Duration=n / fps, Fps=fps, Loop=loop,
                AreBeziersRestricted=True, CurveCount=k, TotalSegmentCount=k * n,
                TotalPointCount=k * (n + 1), UserDataCount=0, TotalUserDataSize=0), Curves=curves)


def render_video(out, scene, pages, data, indices, preview):
    import cv2
    import numpy as np
    from PIL import Image
    import raster
    import render
    from motion import track

    for m in data["meta"]:
        if m["flags"] & 3:
            raise ValueError("This rasterizer does not support additive/multiply blending")
    atlas = raster.Atlas([np.asarray(Image.open(f).convert("RGBA")) for f in pages])
    c = data["info"]["canvas"]
    # Approximate a mip level from neutral pixel density, not from atlas size alone.
    # Filter premultiplied RGBA to preserve fine hair edges. Files are never changed.
    aa = float(scene.get("antialias", 1.25))
    if not 1 <= aa <= 3:
        raise ValueError("antialias should be between 1 and 3")
    zoom = scene.get("camera", {}).get("zoom", 1.0)
    maxzoom = max(v for _, v in zoom) if isinstance(zoom, list) else float(zoom)
    output_scale = min(scene["size"][0]/c["w"], scene["size"][1]/c["h"])*aa*maxzoom
    for j, page in enumerate(atlas.pages):
        h, w = page.shape[:2]
        ratios = []
        for item, state in zip(data["meta"], data["frames"][0]["dr"]):
            if item["tex"] != j:
                continue
            uv = np.ptp(np.asarray(item["uv"]).reshape(-1,2), axis=0)*[w,h]
            xy = np.ptp(np.asarray(state["pos"]).reshape(-1,2), axis=0)*c["ppu"]
            if min(uv) > 4 and min(xy) > 4:
                ratios.extend(xy/uv)
        if ratios:
            ratio = min(1.0, max(.2, float(np.percentile(ratios, 85))*output_scale*1.12))
            if ratio < .98:
                atlas.pages[j] = cv2.resize(page, (round(w*ratio),round(h*ratio)), interpolation=cv2.INTER_AREA)
    bg = np.array(scene.get("background", [249, 247, 251]), dtype=np.float32)
    if bg.shape != (3,) or not np.isfinite(bg).all() or bg.min() < 0 or bg.max() > 255:
        raise ValueError("Expected background RGB in 0..255")
    camera = scene.get("camera", {})
    x, y = camera.get("anchor", [.5, .5])
    if not (0 <= x <= 1 and 0 <= y <= 1):
        raise ValueError("Camera anchor is a fraction of the canvas")
    lookup = {i: j + 1 for j, i in enumerate(indices)}

    class Shot:
        def __init__(self, proj, desc):
            self.w, self.h = desc["size"]
            self.fps, self.loop = desc["fps"], desc.get("loop", False)
            self.n = round(desc["duration"] * self.fps)
            self.pieces = data["meta"]
            self.cam_mode, self.zoom = "cubism", camera.get("zoom", 1)

        def frame(self, i):
            z = track(self.zoom, i / (self.n if self.loop else self.n - 1))
            if z <= 0 or not math.isfinite(z):
                raise ValueError("Invalid zoom")
            w, h = round(self.w * aa), round(self.h * aa)
            s = min(w / c["w"], h / c["h"])
            sp = SimpleNamespace(w=w, h=h, s=s * z,
                                 tx=(w - c["w"] * s) / 2 + s * c["w"] * x * (1-z),
                                 ty=(h - c["h"] * s) / 2 + s * c["h"] * y * (1-z))
            img = raster.render(data, lookup[i], sp, atlas)
            if (w, h) != (self.w, self.h):
                img = cv2.resize(img, (self.w,self.h), interpolation=cv2.INTER_AREA)
            return np.uint8(np.clip(img[..., :3]*255 + (1-img[..., 3:])*bg, 0, 255) + .5)

    # live expects ffmpeg on PATH. The fallback lives only for this call.
    oldargs, oldpath = sys.argv, os.environ.get("PATH", "")
    with tempfile.TemporaryDirectory() as tmp:
        try:
            sys.argv = ["render.py", str(out)]
            if preview:
                sys.argv += ["--frames", ",".join(map(str, indices))]
            elif not shutil.which("ffmpeg"):
                import imageio_ffmpeg
                exe = Path(tmp) / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
                shutil.copy(imageio_ffmpeg.get_ffmpeg_exe(), exe)
                os.environ["PATH"] = tmp + os.pathsep + oldpath
            render.main(Shot)
        finally:
            sys.argv, os.environ["PATH"] = oldargs, oldpath
    if preview:
        return dict(preview_indices=indices)
    video = out / "out" / ("loop.mp4" if scene.get("loop") else "live.mp4")
    cap = cv2.VideoCapture(str(video))
    count, fps = 0, cap.get(cv2.CAP_PROP_FPS)
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if list(frame.shape[:2][::-1]) != scene["size"]:
                raise ValueError("Decoded dimensions do not match the scene")
            count += 1
    finally:
        cap.release()
    if count != len(indices) or abs(fps - scene["fps"]) > .01:
        raise ValueError(f"Video decode mismatch: {count} frames, {fps} fps")
    return dict(video=video.name, decoded_frames=count, fps=fps, sha256=sha(video))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--scene", type=Path)
    mode.add_argument("--idle", action="store_true", help="Play the matching VTS idle (default)")
    mode.add_argument("--motion", type=Path, help="Play an existing parameter-only motion3.json")
    p.add_argument("--fps", type=int, default=60, choices=[15,20,30,60], help="Idle or motion output fps")
    p.add_argument("--size", nargs=2, type=int, default=[1080,1080], help="Idle or motion width height")
    p.add_argument("--require-motion", nargs="+", default=[], help="Fail if any named control is missing or static")
    mode.add_argument("--poses", type=Path, help="Audit exact parameter values without rendering")
    p.add_argument("--frames", help="Preview subset, zero-based comma-separated")
    p.add_argument("--isolation", type=Path)
    p.add_argument("--easy")
    p.add_argument("--live")
    p.add_argument("--core", default=os.getenv("CUBISM_CORE"))
    a = p.parse_args()
    if not a.core or not Path(a.core).is_file():
        p.error("Set CUBISM_CORE to trusted official live2dcubismcore.min.js")
    if (a.poses and (a.frames or a.require_motion)) or (not a.poses and a.isolation):
        p.error("Use --frames and --require-motion for video and --isolation with --poses")
    os.environ["CUBISM_CORE"] = str(Path(a.core).resolve())
    easy = add_scripts("easy", a.easy)
    model, out = a.model.resolve(), a.out.resolve()
    report = resources(model)
    refs = load(model)["FileReferences"]
    moc = model.parent / refs["Moc"]
    out.mkdir(parents=True, exist_ok=False)
    subprocess.run(["node", Path(__file__).with_name("ranges.cjs").resolve(), moc, out / "ranges.json"], check=True)
    ranges = load(out / "ranges.json")
    if not a.poses:
        add_scripts("live", a.live)
        from motion import track
        from cubism_physics_sim import simulate_physics_web_exact
        scene = load(a.scene) if a.scene else replay_scene(model, report, a.motion, a.fps, a.size)
        settings = load(model.parent / refs["Physics"])["PhysicsSettings"] if refs.get("Physics") else []
        base, samples = scene_samples(scene, ranges, settings, track, simulate_physics_web_exact)
        indices = [int(x) for x in a.frames.split(",")] if a.frames else list(range(len(samples)))
        if any(i < 0 or i >= len(samples) for i in indices) or len(set(indices)) != len(indices):
            raise ValueError("Invalid preview frame indices")
        report["tracks"] = track_report(base, ranges, a.require_motion)
        report["source"] = {k:scene[k] for k in ("source_mode","source_motion","source_sha256","physics_strength") if k in scene}
        report["source"].setdefault("source_mode", "scene")
        active = report["tracks"]["animated"]
        print("Animated controls:", len(active), ", ".join(active), flush=True)
        for name in report["vts"]:
            idle = load(model.parent / name)["FileReferences"].get("IdleAnimation")
            if idle:
                available = {c["Id"] for c in load(model.parent / idle)["Curves"] if c["Target"]=="Parameter"}
                omitted = sorted(available - set(active))
                if omitted:
                    print("NOTICE: idle tracks absent or static:", ", ".join(omitted), flush=True)
                    report["tracks"]["idle_missing_or_static"] = omitted
        report.update(physics_groups=len(settings), sampled_indices=indices)
        save(out / "scene.json", scene)
        report["scene_sha256"] = sha(out / "scene.json")
        save(out / "base.motion3.json", motion3(base, scene["fps"], scene.get("loop", False)))
        save(out / "samples.json", samples)
        poses = [{}] + [samples[i] for i in indices]
    else:
        poses = load(a.poses)
        if not poses or poses[0] != {}:
            raise ValueError("Begin --poses with {} as the neutral reference")
        for pose in poses:
            check_pose(pose, ranges)
    save(out / "poses.json", poses)
    dest = out / "core.json"
    subprocess.run(["node", easy / "scripts/core_dump.cjs", moc, out / "poses.json", dest], check=True)
    data = load(dest)
    if [f["pose"] for f in data["frames"]] != poses or sha(moc) != report["moc_sha256"]:
        raise ValueError("Core output does not match poses or model changed")
    data["info"]["moc_sha256"] = report["moc_sha256"]
    # Avoid expanding large Core arrays into indented JSON.
    import json
    with dest.open("w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"), allow_nan=False)
    report["core"] = inspect_core(data, report, load(a.isolation) if a.isolation else None)
    if not a.poses:
        report["render"] = render_video(out, scene, [model.parent / f for f in refs["Textures"]],
                                        data, indices, bool(a.frames))
        if not a.frames:
            report["render"]["beat_indices"] = beat_sheets(out, samples, scene["size"])
    save(out / "report.json", report)
    print(out / "report.json")


if __name__ == "__main__":
    run_cli(main)
