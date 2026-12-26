"""A facial-only Live2D rig from approved pixel layers. No body or hair controls."""
import math
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import uuid

import numpy as np
from PIL import Image

from assembly import png
from project import box, local, output, require, result, sha
from runtime import read, run, save

LEFT, RIGHT, TALK = "ParamEyeLOpen", "ParamEyeROpen", "ParamMouthOpenY"
TRACK = {"eye_left": LEFT, "eye_right": RIGHT, "mouth": TALK}
KEYS = [f"N{i}" for i in range(1, 9)] + list("ASDFGHJKLQWERTYUIOPZXCVB")


def sources(folder, info, plan, spec):
    layers = {}
    for key, meta in info["layers"].items():
        x, y, w, h = meta["bounds"]
        ink = png(folder / f"layers/{key}.png", (w, h))
        layers[key] = dict(name=key, role=meta["role"], x0=x, y0=y, rgba=np.asarray(ink))
    ends = {}
    for role in TRACK:
        entry = plan["speak" if role == "mouth" else "blink"]
        if isinstance(entry, str):
            require(entry in info["poses"], "Use an existing pose ID or supply endpoint patches.")
            ends[role] = info["poses"][entry]["parts"][role]
        else:
            data = entry[role]
            key = "extra_" + role
            ink = png(local(spec.parent, data["file"]))
            x, y = data["x"], data["y"]
            a, b, c, d = box(info["crop"], info["size"])
            rect = box([x, y, *ink.size], info["size"])
            require(a <= x and b <= y and rect[2] <= c and rect[3] <= d and ink.getchannel("A").getbbox(),
                    "Endpoint must be a nonempty face patch.")
            layers[key] = dict(name=key, role=role, x0=x, y0=y, rgba=np.asarray(ink))
            ends[role] = key
        require(any(p["parts"][role] != ends[role] for p in info["poses"].values()),
                f"Supply a distinct moving endpoint for {role}.")
    return layers, ends


def center(layer):
    y, x = np.nonzero(layer["rgba"][..., 3])
    return np.array([layer["x0"] + (x.min()+x.max()+1)/2, layer["y0"] + (y.min()+y.max()+1)/2])


def deform(vertices, layer, selected, control, endpoint, angle):
    """Positive local scaling keeps the grid oriented, including the eyelash tips."""
    role = layer["role"]
    if role not in TRACK:
        return vertices, selected
    speech = role == "mouth"
    opened = control
    at_end = layer is endpoint
    if not speech and at_end:
        return vertices, selected + (1-selected)*float(np.clip((.22-opened)/.14, 0, 1))
    if speech and not at_end:
        return vertices, selected * float(np.clip((.16-opened)/.12, 0, 1))
    rot = np.array([[math.cos(angle), -math.sin(angle)], [math.sin(angle), math.cos(angle)]])
    origin = center(layer)
    uv = (vertices-origin) @ rot
    if speech:
        # A pose with a resting open mouth starts at the painted endpoint.
        amount = (1-selected)*opened + selected*(1-.55*math.sin(math.pi*opened))
        uv[:, 0] *= .84 + .16*amount
        uv[:, 1] *= .08 + .92*amount
        alpha = selected + (1-selected)*float(np.clip((opened-.04)/.12, 0, 1))
    else:
        amount = opened*opened*(3-2*opened)
        uv[:, 1] *= .09 + .91*amount
        origin += (center(endpoint)-origin)*(1-amount)
        alpha = selected*float(np.clip((opened-.08)/.14, 0, 1))
    return uv @ rot.T + origin, alpha


def compile_rig(info, layers, ends, angle, out, source):
    from moc3_writer import MocBuilder, grid_mesh, pack_atlas, product_keys

    w, h = info["size"]
    require(max(w, h) <= 4096, "This face rig supports canvases up to 4096; retain the original PSD.")
    size = max(256, 1 << (max(w, h)-1).bit_length())
    base = Image.new("RGBA", (size, size))
    base.paste(png(source / "layers/base.png", (w, h)), (0, 0))
    base.save(out / "base.png")
    textures = ["base.png"]
    page = max(max(x["rgba"].shape[:2]) for x in layers.values()) + 64
    page = max(1024, 1 << (page-1).bit_length())
    require(page <= 4096, "Reduce transparent margins on feature patches.")
    rects, atlas, _ = pack_atlas(list(layers.values()), page)
    for i, image in enumerate(atlas):
        textures.append(f"face-{i}.png")
        Image.fromarray(image).save(out / textures[-1])
    model = MocBuilder(w, h)
    for param in [LEFT, RIGHT, TALK]:
        model.add_param(param, 0, 1, float(param != TALK))
    poses = info["poses"]
    controls = {key: "ParamInk" + str(i+1) for i, key in enumerate(layers)}
    states = {key: {pid: int(k in p["parts"].values()) for k, pid in controls.items()}
              for key, p in poses.items()}
    for pid, value in next(iter(states.values())).items():
        model.add_param(pid, 0, 1, value)
    quad = np.array([[0., 0.], [w, 0.], [0., h], [w, h]])
    model.add_mesh("ArtBase", model.add_part("PartBase"), None, 0, quad/size,
                   np.array([[0, 1, 2], [1, 3, 2]]), [], [model.px_to_unit(quad).ravel()], draw_orders=[10])
    for i, ((key, layer), rect) in enumerate(zip(layers.items(), rects), 1):
        require(rect is not None, f"Empty feature {key}")
        step = max(3, math.ceil(max(layer["rgba"].shape[:2])/32))
        v, tri, uv = grid_mesh(layer, rect, step, page_size=page)
        role = layer["role"]
        bindings = [(controls[key], [0, 1])]
        if role in TRACK:
            bindings.append((TRACK[role], [0, .04, .08, .16, .22, .38, .55, .76, 1]))
        frames, opacity = [], []
        for indices in product_keys(bindings):
            vals = [b[1][idx] for b, idx in zip(bindings, indices)]
            points, alpha = deform(v, layer, vals[0], vals[-1], layers.get(ends.get(role)), angle)
            frames.append(model.px_to_unit(points).ravel())
            opacity.append(alpha)
        model.add_mesh("ArtInk"+str(i), model.add_part("PartInk"+str(i)), None, rect[0]+1,
                       uv, tri, bindings, frames, opacities=opacity, draw_orders=[100+i]*len(frames))
    return model.build(), textures, states


def motion(seconds, tracks):
    curves, points, segments = [], 0, 0
    for pid, keys in tracks.items():
        require(keys[0][0] == 0 and keys[-1][0] == seconds and keys[0][1] == keys[-1][1],
                "Motion must loop to rest.")
        values = list(keys[0])
        points += 1
        for (ta, a), (tb, b) in zip(keys, keys[1:]):
            values.extend([1, (ta*2+tb)/3, a, (ta+tb*2)/3, b, tb, b])
            points += 3
            segments += 1
        curves.append(dict(Target="Parameter", Id=pid, Segments=values))
    return dict(Version=3, Meta=dict(Duration=seconds, Fps=30, Loop=True, AreBeziersRestricted=True,
                CurveCount=len(curves), TotalSegmentCount=segments, TotalPointCount=points,
                UserDataCount=0, TotalUserDataSize=0), Curves=curves, UserData=[])


def studio(name, out, poses, textures, states, source, info):
    from p3_compiler import build_vtube_json

    config = build_vtube_json(name, vowel_lipsync=False)
    stable = lambda key: uuid.uuid5(uuid.NAMESPACE_URL, f"expression/{name}/{key}").hex
    config["ModelID"] = stable("model")
    config["ParameterSettings"] = [s for s in config["ParameterSettings"] if s["OutputLive2D"] in TRACK.values()]
    config["PhysicsSettings"]["Use"] = False
    config["ModelPositionMovement"]["Use"] = False
    config["FileReferences"]["Icon"] = "icon.png"
    config["HotkeySettings"] = dict(UseOnScreenHotkeys=True, UseKeyboardHotkeys=True,
                                    SendOnScreenHotkeysToPC=True, OnScreenHotkeyAlpha=85)
    config["Hotkeys"] = []
    refs = dict(Moc=name+".moc3", Textures=textures, Expressions=[])
    for i, key in enumerate([*poses, None]):
        file, title = "", "恢复跟踪"
        if key is not None:
            file, title = key+".exp3.json", poses[key]["label"]
            params = [dict(Id=pid, Value=value, Blend="Overwrite") for pid, value in states[key].items()]
            save(out / file, dict(Type="Live2D Expression", FadeInTime=.14, FadeOutTime=.14, Parameters=params))
            refs["Expressions"].append(dict(Name=key, File=file))
        config["Hotkeys"].append(dict(
            HotkeyID=stable("switch/" + (key or "_reset")), Name=title, Folder="", AutoCreated=False,
            Action="ToggleExpression" if key else "RemoveAllExpressions", File=file,
            Triggers=dict(Trigger1=KEYS[i] if key else "N9", Trigger2="", Trigger3="",
                          ScreenButton=(i+1 if i < 8 else i+2) if key else 9),
            IsActive=True, IsGlobal=False, Minimized=False, StopsOnLastFrame=False, DeactivateAfterKeyUp=False,
            DeactivateAfterSeconds=False, DeactivateAfterSecondsAmount=10., FadeSecondsAmount=.14,
            OnScreenHotkeyColor=dict(r=1., g=1., b=1., a=1.)))
    blink = [(0, 1), (1.2, 1), (1.36, 0), (1.44, 0), (1.68, 1), (3.6, 1)]
    talk = [(0, 0), (.24, .64), (.48, .15), (.77, .94), (1.04, .08), (1.42, .53), (1.76, 0), (2, 0)]
    refs["Motions"] = {}
    for title, clip in [("Idle", motion(3.6, {LEFT: blink, RIGHT: blink})), ("Talk", motion(2, {TALK: talk}))]:
        filename = title+".motion3.json"
        save(out / filename, clip)
        refs["Motions"][title] = [dict(File=filename, FadeInTime=.15, FadeOutTime=.15)]
    groups = [dict(Target="Parameter", Name="EyeBlink", Ids=[LEFT, RIGHT]),
              dict(Target="Parameter", Name="LipSync", Ids=[TALK])]
    save(out / (name+".model3.json"), dict(Version=3, FileReferences=refs, Groups=groups))
    save(out / (name+".vtube.json"), config)
    icon = png(source / f"exports/native/{next(iter(poses))}.png").crop(box(info["crop"], info["size"]))
    icon.thumbnail((512, 512), Image.Resampling.LANCZOS)
    icon.save(out / "icon.png")


def inspect_core(binary, states, cfg, controls):
    """Sample actual preset endpoints and independent eye/mouth channels with official Core."""
    samples = []
    for state in states.values():
        samples.extend([state, {**state, LEFT: 0}, {**state, RIGHT: 0},
                        {**state, TALK: .5}, {**state, TALK: 1}, state])
    with TemporaryDirectory(prefix="expression-core-") as tmp:
        src, dst = Path(tmp) / "poses.json", Path(tmp) / "core.json"
        save(src, samples)
        run(["node", Path(cfg["EASYVTUBER_ROOT"]) / "scripts/core_dump.cjs", binary, src, dst],
            env={**os.environ, "CUBISM_CORE": cfg["CUBISM_CORE"]})
        doc = read(dst)
    meta, frames = doc["info"], doc["frames"]
    require(meta.get("loaded") and meta.get("consistency") == 1 and meta["engine"] == "cubism",
            "Official Core could not confirm this moc3.")
    require(set(meta["params"]) == {*TRACK.values(), *controls} and len(frames) == len(samples),
            "Core returned incomplete controls or samples.")
    moving = [False] * 3
    for idx, state in enumerate(states.values()):
        rest, left, right, half, full, reset = [f["dr"] for f in frames[idx*6:idx*6+6]]
        expected = {"ArtBase": 1, **{"ArtInk"+str(i): state[k] for i, k in enumerate(controls, 1)}}
        for i, mesh in enumerate(doc["meta"]):
            require(abs(rest[i]["op"] - expected[mesh["id"]]) < .001, "Incorrect resting layer.")
            for sample in (rest, left, right, half, full, reset):
                require(np.isfinite(sample[i]["pos"]).all(), "Non-finite mesh vertices.")
                if mesh["id"] == "ArtBase":
                    require(sample[i] == rest[i], "Fixed artwork moved.")
            for ch, changed in enumerate((left, right, full)):
                moving[ch] |= abs(rest[i]["op"] - changed[i]["op"]) > .1
        require(reset == rest, "Pose did not return to rest.")
    require(all(moving), "An eye or mouth does not respond to tracking.")
    return {"core": meta["core_version"], "consistency": True, "poses": list(states),
            "samples": len(frames), "moc_sha256": sha(binary), "visual_review": "pending",
            "vtube_studio": "not_checked", "camera": "not_checked"}


def build(args, cfg):
    sys.path.insert(0, str(Path(cfg["EASYVTUBER_ROOT"]) / "scripts"))
    info = result(args.source)
    plan = read(args.motion)
    name = plan["name"]
    require(re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,39}", name), "Use a simple ASCII model name.")
    angle = math.radians(float(plan["angle"]))
    require(abs(angle) <= math.pi/2, "Check clockwise eye-line angle in degrees.")
    layers, ends = sources(args.source, info, plan, args.motion)
    with output(args.out) as root:
        out = root / "VTubeStudio" / name
        out.mkdir(parents=True)
        data, textures, states = compile_rig(info, layers, ends, angle, out, args.source)
        binary = out / (name+".moc3")
        binary.write_bytes(data)
        studio(name, out, info["poses"], textures, states, args.source, info)
        report = inspect_core(binary, states, cfg, list(next(iter(states.values()))))
        report["files"] = {f.name: sha(f) for f in out.iterdir() if f.is_file()}
        report["model"] = name
        save(root / "qa/core.json", report)
