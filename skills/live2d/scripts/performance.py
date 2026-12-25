"""Create a separate VTS runtime and verify the actual animated package against a decoded shot."""
import argparse
import hashlib
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from check_bundle import resources
from common import inside, load, run_cli, save, sha
from cubism_sdk import require_core
from motion3_source import idle_path, replay_scene, track_report


def stage(model, out, motion):
    bundle = resources(model, True)
    if motion:
        src = load(motion)
        if src.get("Version") != 3 or not src["Meta"].get("Loop") or not src["Curves"]:
            raise ValueError("A new VTS idle needs a reviewed looping motion3")
        if any(c["Target"] != "Parameter" for c in src["Curves"]):
            raise ValueError("Only parameter motions are supported")
    else:
        idle_path(model, bundle)
    out.mkdir(parents=True, exist_ok=False)
    for rel in bundle["files"]:
        dest = inside(out, rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(inside(model.parent, rel), dest)
    if motion:
        vt = inside(out, bundle["vts"][0])
        vp = load(vt)
        mp = load(out/model.name)
        name = "Live2D_" + sha(motion)[:16] + ".motion3.json"
        if (out/name).exists() and sha(out/name) != sha(motion):
            raise ValueError("Conflicting motion")
        shutil.copyfile(motion, out/name)
        vp["FileReferences"]["IdleAnimation"] = name
        group = mp["FileReferences"].setdefault("Motions", {}).setdefault("Idle", [])
        if not any(curve["File"] == name for curve in group):
            group.append({"File":name, "FadeInTime":.15, "FadeOutTime":.15})
        save(vt, vp)
        save(out/model.name, mp)
    if resources(out/model.name, True)["moc_sha256"] != bundle["moc_sha256"]:
        raise ValueError("Model changed when staging")
    print(out/model.name)


def validate_plan(plan, ranges=None, drawables=None):
    """Catch missing controls and wrong mesh names before rendering a full movie."""
    groups, hands = plan["groups"], plan["visible_hands"]
    if type(hands) is not int or hands not in (0,1,2):
        raise ValueError("Check how many visible hands need animation")
    required = {"head","expression","body","hair"} | {f"hand{i+1}" for i in range(hands)}
    missing = [k for k in sorted(required) if not groups.get(k)]
    if missing:
        raise ValueError(f"缺少必要的动作组 {missing}。请按实际可见手数检查 performance.json。")
    for group, controls in groups.items():
        if not isinstance(controls, list) or not all(isinstance(c, str) and c for c in controls):
            raise ValueError(f"动作组 {group} 需要参数名称列表。")
        if ranges is not None and set(controls) - set(ranges):
            raise ValueError(f"{group} 含模型没有的参数 {sorted(set(controls) - set(ranges))}，请核对 neutral/controls.json。")
    seen = set()
    for name in required:
        if name.startswith("hand") and len(set(groups[name])) < 3:
            raise ValueError(f"Map the arm, wrist and at least one finger for {name}")
        if name.startswith("hand"):
            if seen.intersection(groups[name]):
                raise ValueError("Hand controls must be independently addressable")
            seen.update(groups[name])
    covered = set()
    for p in plan["probes"]:
        group, parameter = p["group"], p["parameter"]
        if (parameter not in groups.get(group, []) or not isinstance(p["fixed"], list)
                or not p["fixed"] or p["target"] in p["fixed"]):
            raise ValueError(f"Invalid isolation group {group}")
        if drawables is not None:
            unknown = {p["target"], *p["fixed"]} - set(drawables)
            if unknown:
                raise ValueError(f"{parameter} 指向不存在的网格 {sorted(unknown)}，核对实际模型后再渲染。")
        if not math.isfinite(p["min_px"]) or p["min_px"] <= 0:
            raise ValueError("Specify a positive visible displacement in source pixels")
        covered.add((group,parameter))
    for group in required:
        if group.startswith("hand") or group == "hair":
            if any((group,k) not in covered for k in groups[group]):
                raise ValueError("Missing independent movement tests for " + group)


def make_checks(plan, samples, ranges):
    validate_plan(plan)
    track_report(samples, ranges, {p for group in plan["groups"].values() for p in group})
    cases, poses = [], []
    for p in plan["probes"]:
        group, parameter = p["group"], p["parameter"]
        vals = [f[parameter] for f in samples]
        lo, hi = vals.index(min(vals)), vals.index(max(vals))
        poses.extend([{parameter: vals[i]} for i in (lo,hi)])
        cases.append(dict(parameter=parameter, group=group, lo=lo, hi=hi, target=p["target"],
                          min_px=p["min_px"], fixed=p["fixed"]))
    return cases, poses


def measure(cases, dump, movie, scene):
    import cv2
    import numpy as np
    info = dump["info"]
    if info["engine"] != "cubism" or not info["loaded"] or info["consistency"] != 1:
        raise ValueError("Core failed")
    canvas = info["canvas"]
    ids = [v["id"] for v in dump["meta"]]
    ppu = canvas["ppu"]
    # Decode the delivered file, not earlier frame PNGs.
    cap = cv2.VideoCapture(str(movie))
    needed = {c[k] for c in cases for k in ("lo","hi")}
    decoded, count = {}, 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if list(frame.shape[:2][::-1]) != scene["size"]:
                raise ValueError("Video size mismatch")
            if count in needed:
                decoded[count] = frame
            count += 1
        if count != round(scene["fps"] * scene["duration"]) or abs(cap.get(cv2.CAP_PROP_FPS)-scene["fps"]) > .01:
            raise ValueError("Decode mismatch")
    finally:
        cap.release()
    w,h = scene["size"]
    scale = min(w/canvas["w"], h/canvas["h"])
    for i, case in enumerate(cases):
        first, last = dump["frames"][2*i:2*i+2]
        delta = {}
        for name in [case["target"],*case["fixed"]]:
            index = ids.index(name)
            a,b = (f["dr"][index] for f in (first,last))
            xy, uv = (np.asarray(obj["pos"]).reshape(-1,2) for obj in (a,b))
            delta[name] = float(np.linalg.norm(xy-uv,axis=1).max()*ppu)
            if name in case["fixed"]:
                if delta[name] > .05 or a["ro"] != b["ro"] or abs(a["op"]-b["op"]) > 1e-5:
                    raise ValueError(f"Unrelated mesh changed: {case['parameter']} → {name}")
                continue
            if max(a["op"],b["op"]) < .05 or delta[name] < case["min_px"]:
                raise ValueError(f"No visible isolated motion: {name}, delta={delta[name]:.3f}")
            # For an unzoomed idle, locate the source mesh in the exported video.
            points = np.vstack([xy,uv])*[ppu,-ppu] + [canvas["ox"], canvas["oy"]]
            points = points*scale + [(w-canvas["w"]*scale)/2, (h-canvas["h"]*scale)/2]
            x,y = np.maximum(np.floor(points.min(0)).astype(int), 0)
            r,bottom = np.minimum(np.ceil(points.max(0)).astype(int), [w,h])
            if r <= x or bottom <= y:
                raise ValueError("Off-screen target " + name)
            region = np.s_[y:bottom, x:r]
            diff = cv2.absdiff(decoded[case["lo"]][region], decoded[case["hi"]][region])
            case["roi"] = [int(k) for k in (x,y,r,bottom)]
            case["changed_pixels_over_8"] = int((diff.max(axis=2) > 8).sum())
            if case["changed_pixels_over_8"] < 4:
                raise ValueError("No visible change in the decoded target region " + name)
        case["isolated_px"] = delta
    return count


def verify(model, shot, plan, out, easy):
    bundle = resources(model, True)
    report = load(shot/"report.json")
    scene = load(shot/"scene.json")
    movie = inside(shot/"out",report["render"]["video"])
    if (report["files"] != bundle["files"] or report["render"]["sha256"] != sha(movie)
            or report["scene_sha256"] != sha(shot/"scene.json")
            or report["core"]["flips"] or not report["core"]["bound_to_moc"]):
        raise ValueError("Stale model, scene, movie or Core evidence")
    source = replay_scene(model,bundle,None,scene["fps"],scene["size"])
    if scene != source or not scene["loop"]:
        raise ValueError("Full delivery needs a looping replay of the actual VTS idle")
    samples = load(shot/"samples.json")
    ranges = load(shot/"ranges.json")
    if (len(samples) != report["render"]["decoded_frames"] or report["core"]["frames"] != len(samples)+1
            or report["sampled_indices"] != list(range(len(samples)))):
        raise ValueError("Shot coverage mismatch")
    from motion3_source import evaluator
    for name, seq in source["keys"].items():
        fn = evaluator(seq)
        if any(abs(fn(i*source["source_duration"]/len(samples))-frame[name]) > 1e-6
               for i,frame in enumerate(samples)):
            raise ValueError(f"Idle track mismatch: {name}")
    cases, poses = make_checks(plan, samples, ranges)
    out.mkdir(parents=True, exist_ok=False)
    save(out/"plan.json", plan)
    save(out/"isolation-poses.json", poses)
    moc = inside(model.parent, load(model)["FileReferences"]["Moc"])
    subprocess.run(["node", easy/"scripts/core_dump.cjs", moc, out/"isolation-poses.json",
                    out/"isolated.json"], check=True)
    count = measure(cases, load(out/"isolated.json"), movie, scene)
    result = dict(model=model.name, files=bundle["files"], moc_sha256=sha(moc),
                  motion_sha256=source["source_sha256"], movie_sha256=sha(movie),
                  decoded_frames=count, fps=scene["fps"], checks=cases, plan_sha256=sha(out/"plan.json"),
                  visual_review_required=True)
    save(out/"performance.json",result)
    print(out/"performance.json")


def pack(model, proof, shot, out, note):
    bundle = resources(model, True)
    record = load(proof/"performance.json")
    report = load(shot/"report.json")
    movie = inside(shot/"out",report["render"]["video"])
    if (record["files"] != bundle["files"] or sha(movie) != record["movie_sha256"]
            or record["plan_sha256"] != sha(proof/"plan.json") or not note.strip()):
        raise ValueError("Evidence changed or visual review not recorded")
    out.mkdir(parents=True, exist_ok=False)
    archive = out/"VTS-with-idle.zip"
    folder = model.parent.name
    with zipfile.ZipFile(archive,"x",zipfile.ZIP_DEFLATED) as z:
        for rel in bundle["files"]:
            z.write(inside(model.parent,rel),folder+"/"+rel)
    with zipfile.ZipFile(archive) as z:
        if z.testzip() or len(z.namelist()) != len(bundle["files"]):
            raise ValueError("Unexpected VTS package contents")
        for name,digest in bundle["files"].items():
            if hashlib.sha256(z.read(folder+"/"+name)).hexdigest() != digest:
                raise ValueError("Runtime archive mismatch")
    shutil.copyfile(movie,out/"performance.mp4")
    save(out/"delivery.json",dict(record, visual_review_required=False, visual_review=note,
                                  archive_sha256=sha(archive), actual_vts_app_test="separate evidence required"))
    print(archive)


def produce(args, model, easy):
    plan = load(args.plan)
    validate_plan(plan)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    child = [sys.executable, Path(__file__).with_name("shot.py").resolve(), "--easy", easy]
    if args.live:
        child += ["--live", Path(args.live).resolve()]
    if args.scene:
        if not load(args.scene).get("loop"):
            raise ValueError("A full scene must be authored as a loop")
        subprocess.run(child + ["--model", model, "--scene", args.scene, "--frames", "0",
                                "--out", out/"authored"], check=True)
        args.motion = out/"authored/base.motion3.json"
    folder = out / "runtime" / ("model_" + model.name.removesuffix(".model3.json"))
    stage(model, folder, args.motion)
    target = folder / model.name
    tracked = sorted({n for vs in plan["groups"].values() for n in vs})
    subprocess.run(child + ["--model", target, "--idle", "--fps", str(args.fps),
                    "--size", *map(str,args.size), "--out", out/"shot",
                    "--require-motion", *tracked], check=True)
    verify(target, out/"shot", plan, out/"proof", easy)
    print("Inspect",out/"shot/out/loop.mp4","and peak frames before packing.")


def main():
    from common import tool_root
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode",required=True)
    for mode in ["stage","verify","pack","produce"]:
        s = sub.add_parser(mode)
        s.add_argument("--model",type=Path,required=True)
        s.add_argument("--out",type=Path,required=True)
        if mode == "produce":
            source = s.add_mutually_exclusive_group()
            source.add_argument("--scene",type=Path)
            source.add_argument("--motion",type=Path)
            s.add_argument("--fps",type=int,choices=[15,20,30,60],default=60)
            s.add_argument("--size",type=int,nargs=2,default=[1440,1440])
            s.add_argument("--live")
        elif mode == "stage":
            s.add_argument("--motion",type=Path)
        else:
            s.add_argument("--shot",type=Path,required=True)
        if mode in ("verify","produce"):
            s.add_argument("--plan",type=Path,required=True)
            s.add_argument("--easy")
            s.add_argument("--core",default=os.getenv("CUBISM_CORE"))
        if mode == "pack":
            s.add_argument("--proof",type=Path,required=True)
            s.add_argument("--visual-review",required=True)
    a = p.parse_args()
    model = a.model.resolve(strict=True)
    if a.mode == "stage":
        stage(model, a.out, a.motion)
    elif a.mode in ("verify","produce"):
        a.core = str(require_core(a.core))
        os.environ["CUBISM_CORE"] = a.core
        easy = tool_root("easy", a.easy)
        if a.mode == "produce":
            produce(a,model,easy)
        else:
            verify(model,a.shot, load(a.plan), a.out, easy)
    else:
        pack(model,a.proof,a.shot,a.out,a.visual_review)


if __name__ == "__main__":
    run_cli(main)
