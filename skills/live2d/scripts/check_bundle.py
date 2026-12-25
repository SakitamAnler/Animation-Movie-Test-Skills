"""Inspect the actual model references and optional EasyVtuber Core samples."""
import argparse
from pathlib import Path

from common import inside, load, run_cli, save, sha


def resources(model, require_vts=False):
    model = Path(model).resolve(strict=True)
    root = model.parent
    used, found = set(), {model}
    refs = load(model)["FileReferences"]

    def resource(item):
        if not item or Path(item).is_absolute() or ".." in item.replace("\\", "/").split("/"):
            raise ValueError(f"Invalid package path {item}")
        path = inside(root, item)
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Missing/empty: {item}")
        found.add(path)
        return load(path) if path.suffix.lower() == ".json" else path

    def motion(name):
        curves = resource(name)["Curves"]
        used.update(c["Id"] for c in curves if c["Target"] == "Parameter")

    moc = resource(refs["Moc"])
    with moc.open("rb") as f:
        if f.read(4) != b"MOC3":
            raise ValueError("Invalid MOC3 header")
    if not refs["Textures"]:
        raise ValueError("Empty atlas list")
    for name in refs["Textures"]:
        from PIL import Image
        with Image.open(resource(name)) as img:
            img.verify()
    for key in ("Pose", "DisplayInfo", "UserData"):
        if refs.get(key):
            resource(refs[key])
    if refs.get("Physics"):
        for setting in resource(refs["Physics"])["PhysicsSettings"]:
            used.update(i["Source"]["Id"] for i in setting["Input"])
            used.update(o["Destination"]["Id"] for o in setting["Output"])
    for group in refs.get("Motions", {}).values():
        for m in group:
            motion(m["File"])
            if m.get("Sound"):
                resource(m["Sound"])
    for exp in refs.get("Expressions", []):
        used.update(p["Id"] for p in resource(exp["File"])["Parameters"])
    for group in load(model).get("Groups", []):
        if group.get("Target") == "Parameter":
            used.update(group["Ids"])
    vts = []
    for v in root.glob("*.vtube.json"):
        conf = load(v)
        ref = conf["FileReferences"]
        if ref.get("Model") != model.name:
            continue
        resource(v.name)
        vts.append(v.name)
        if ref.get("Icon"):
            resource(ref["Icon"])
        if ref.get("IdleAnimation"):
            motion(ref["IdleAnimation"])
        params = conf.get("ParameterSettings", [])
        if require_vts and not params:
            raise ValueError("No VTS parameter mappings")
        used.update(p["OutputLive2D"] for p in params if p.get("OutputLive2D"))
    if require_vts and len(vts) != 1:
        raise ValueError("Expected exactly one matching .vtube.json")
    return dict(files={p.relative_to(root).as_posix(): sha(p) for p in sorted(found)},
                used=sorted(used), vts=vts, moc_sha256=sha(moc), texture_count=len(refs["Textures"]))


def inspect_core(dump, bundle, isolation=None):
    import numpy as np
    info, meta, frames = dump["info"], dump["meta"], dump["frames"]
    if info.get("consistency") != 1 or not info["loaded"] or info.get("engine") != "cubism":
        raise ValueError("Official Core load/consistency missing")
    if info.get("moc_sha256", bundle["moc_sha256"]) != bundle["moc_sha256"]:
        raise ValueError("Stale Core dump")
    pids = set(info["params"])
    used = set(bundle["used"])
    for f in frames:
        used.update(f["pose"])
        if len(f["dr"]) != len(meta):
            raise ValueError("Drawable count mismatch")
    if used - pids:
        raise ValueError(f"Unknown Core parameters: {sorted(used-pids)}")
    ids = [m["id"] for m in meta]
    if not frames or not ids or len(set(ids)) != len(ids):
        raise ValueError("Empty samples or duplicate drawables")
    ppu = float(info["canvas"]["ppu"])
    if not np.isfinite(ppu) or ppu <= 0:
        raise ValueError("Bad pixels-per-unit")
    flips = collapses = triangles = initial_flat = 0
    for j, m in enumerate(meta):
        if not 0 <= m["tex"] < bundle["texture_count"] or any(not 0 <= i < len(meta) for i in m["masks"]):
            raise ValueError(f"Bad texture or mask: {ids[j]}")
        xy = np.asarray([f["dr"][j]["pos"] for f in frames], dtype=float)
        idx = np.asarray(m["idx"], dtype=int).reshape(-1, 3)
        if (not np.isfinite(xy).all() or not np.isfinite(m["uv"]).all()
                or xy.shape[1] != len(m["uv"]) or not idx.size
                or idx.min() < 0 or idx.max() >= xy.shape[1] // 2):
            raise ValueError(f"Invalid mesh: {ids[j]}")
        xy = xy.reshape(len(frames), -1, 2) * ppu
        a, b, c = (xy[:, i, :] for i in idx.T)
        u, v = b - a, c - a
        area = u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]
        signs = np.sign(np.where(abs(area) < 1e-8, 0, area))
        flips += int((signs * signs[0] < 0).sum())
        collapses += int(((signs == 0) & (signs[0] != 0)).sum())
        initial_flat += int((signs[0] == 0).sum())
        triangles += len(idx)
    if flips or collapses or initial_flat:
        raise ValueError(f"Mesh flips={flips}, collapsed={collapses}, flat at first pose={initial_flat}")
    checks = []
    for case in (isolation or {}).get("cases", []):
        a, b = case["frames"]
        if not 0 <= a < len(frames) or not 0 <= b < len(frames) or a == b:
            raise ValueError("Bad isolation pair")
        left, right = frames[a]["pose"], frames[b]["pose"]
        changed = {k for k in set(left) | set(right) if left.get(k) != right.get(k)}
        if not changed or changed != set(case["changed"]):
            raise ValueError(f"Uncontrolled pose differences: {sorted(changed)}")
        keep, move = set(case["fixed"]), set(case["moving"])
        if not keep or not move or keep & move or (keep | move) - set(ids):
            raise ValueError("Check exact drawable IDs and isolation groups")
        tol = float(case["tolerance_px"])
        if not np.isfinite(tol) or tol < 0:
            raise ValueError("Invalid tolerance")
        delta = {}
        for name in sorted(keep | move):
            j = ids.index(name)
            x, y = (np.array(frames[i]["dr"][j]["pos"]) for i in (a, b))
            delta[name] = float(np.linalg.norm((x - y).reshape(-1, 2), axis=1).max() * ppu)
        if any(delta[n] > tol for n in keep) or any(delta[n] <= tol for n in move):
            raise ValueError(f"Isolation failed, vertex motion (px): {delta}")
        checks.append(delta)
    if isolation is not None and not checks:
        raise ValueError("Empty isolation checks")
    return dict(version=info["core_version"], parameter_count=len(pids), frames=len(frames),
                triangles_per_frame=triangles, flips=flips, isolation_px=checks,
                bound_to_moc="moc_sha256" in info)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", type=Path)
    p.add_argument("core", type=Path, nargs="?")
    p.add_argument("--vts", action="store_true")
    p.add_argument("--isolation", type=Path)
    p.add_argument("--report", type=Path)
    a = p.parse_args()
    report = resources(a.model, a.vts)
    if a.isolation and not a.core:
        p.error("--isolation needs Core samples")
    if a.core:
        report["core"] = inspect_core(load(a.core), report, load(a.isolation) if a.isolation else None)
        print("Core:", report["core"])
    if a.report:
        save(a.report, report)
    print("Referenced files:", len(report["files"]), "VTS:", report["vts"])


if __name__ == "__main__":
    run_cli(main)
