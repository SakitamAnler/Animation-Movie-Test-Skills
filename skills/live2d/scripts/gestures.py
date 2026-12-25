"""Add artist-reviewed gesture keyforms to Easy's P3 compile in this process only."""
import math
import re
import runpy
import sys
from pathlib import Path

import numpy as np

from common import load, run_cli, save, sha


def validate(cfg):
    w, h = cfg["canvas"]
    if min(w, h) <= 0:
        raise ValueError("Invalid master size")
    controls = cfg["controls"]
    if not controls or not cfg["layers"]:
        raise ValueError("Specify controls and exact layer chains")
    for name, values in controls.items():
        if not re.fullmatch(r"Param[A-Za-z0-9_]{1,58}", name):
            raise ValueError("Unusable parameter ID: " + name)
        if (len(values) < 2 or 0 not in values or not np.isfinite(values).all()
                or sorted(set(values)) != values):
            raise ValueError("Supply ordered, unique keys including neutral 0 for " + name)
    used = set()
    for layer, chain in cfg["layers"].items():
        ids = [k["id"] for k in chain]
        if not ids or len(ids) != len(set(ids)) or set(ids) - controls.keys():
            raise ValueError(f"Unknown or duplicate controls on {layer}")
        if math.prod(len(controls[k]) for k in ids) > 256:
            raise ValueError("Split excessively large chains into separate deformers")
        used.update(ids)
        for k in chain:
            coords = k["pivot"] + k.get("shift", [0, 0]) + [k.get("degrees", 0)]
            if len(coords) != 5 or not np.isfinite(coords).all():
                raise ValueError("Invalid transform for " + layer)
            if "ramp" in k:
                ramp = np.array(k["ramp"], float)
                if ramp.shape != (2,2) or not np.isfinite(ramp).all() or np.linalg.norm(ramp[1]-ramp[0]) < 1:
                    raise ValueError("Weight ramp needs distinct root and endpoint")
    if used != controls.keys():
        raise ValueError(f"Unbound controls: {controls.keys()-used}")


def transform(vertices, chain, pose):
    """Apply distal controls first. Ramps use source coordinates even after rotation."""
    src = np.asarray(vertices, float)
    q = src.copy()
    for k in chain:
        weight = 1.0
        if "ramp" in k:
            root, end = np.array(k["ramp"], float)
            axis = end-root
            u = np.clip((src-root) @ axis / (axis @ axis), 0, 1)
            weight = (u*u*(3-2*u))[:, None]
        value = pose[k["id"]]
        angle = math.radians(value * k.get("degrees", 0))
        c, s = math.cos(angle), math.sin(angle)
        pivot = np.asarray(k["pivot"])
        moved = (q-pivot) @ np.array([[c,s],[-s,c]]) + pivot
        moved += np.asarray(k.get("shift", [0,0]))*value
        q += weight*(moved-q)
    return q


def extend_compiler(mod, cfg, dest):
    """Use the exact native mesh points and deformer box passed by p3_compiler."""
    validate(cfg)
    controls = cfg["controls"]
    clashes = set(controls) & {p[0] for p in mod.ALL_MODEL_PARAMS}
    if clashes:
        raise ValueError(f"Upstream already owns {clashes}")
    mod.ALL_MODEL_PARAMS = list(mod.ALL_MODEL_PARAMS) + [
        (k, v[0], v[-1], 0., k[5:]) for k, v in controls.items()]
    grid, convert, original = mod.grid_mesh, mod.to_uv, mod.MocBuilder
    current = {}

    def traced_grid(layer, *args, **kwargs):
        mesh = grid(layer, *args, **kwargs)
        current.clear()
        current.update(name=layer["name"], points=mesh[0])
        return mesh

    def traced_uv(vertices, box):
        if vertices is current.get("points"):
            current["box"] = list(map(float, box))
        return convert(vertices, box)

    class Builder(original):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            if [self.W, self.H] != cfg["canvas"]:
                raise ValueError("Gesture canvas does not match the PSD")
            self.map = {}

        def add_mesh(self, mid, part, parent, texture, uvs, tris, bindings, keyforms, **kwargs):
            name = current.get("name")
            chain = cfg["layers"].get(name) if not mid.endswith("_trans") else None
            if chain:
                if bindings or len(keyforms) != 1 or name in self.map:
                    raise ValueError(f"{name} has pre-existing animation; split out a separate drawable")
                if "box" not in current:
                    raise ValueError("Cannot trace deformer box in this Easy version")
                v, box = current["points"], current["box"]
                if not np.allclose(convert(v, box), keyforms[0], atol=1e-6):
                    raise ValueError(f"Unexpected UV mapping for {name}")
                bindings = [(k["id"], controls[k["id"]]) for k in chain]
                keyforms = []
                for ix in mod.product_keys(bindings):
                    pose = {key: vals[i] for (key, vals), i in zip(bindings, ix)}
                    uv = convert(transform(v, chain, pose), box)
                    if not np.isfinite(uv).all() or uv.min() < -.001 or uv.max() > 1.001:
                        raise ValueError(f"{name} moves beyond its deformer. Refit coverage for {pose}")
                    keyforms.append(uv)
                for key in ("opacities", "draw_orders"):
                    if kwargs.get(key) is not None:
                        kwargs[key] = list(kwargs[key])*len(keyforms)
                self.map[name] = dict(drawable=mid, parent=parent, parameters=[k[0] for k in bindings],
                                      keyforms=len(keyforms), vertices=len(v), box=box)
                current.clear()
            return super().add_mesh(mid, part, parent, texture, uvs, tris, bindings, keyforms, **kwargs)

        def build(self, *args, **kwargs):
            missing = cfg["layers"].keys() - self.map.keys()
            if missing:
                raise ValueError(f"Missing gesture layers: {sorted(missing)}")
            raw = super().build(*args, **kwargs)
            import hashlib
            digest = hashlib.sha256(raw).hexdigest()
            save(dest / ("bindings-" + digest[:16] + ".json"),
                 dict(moc_sha256=digest, layers=self.map, profile=cfg))
            return raw

    mod.grid_mesh, mod.to_uv, mod.MocBuilder = traced_grid, traced_uv, Builder


def main():
    profile, entry, *argv = sys.argv[1:]
    entry = Path(entry).resolve(strict=True)
    if entry.name != "workflow.py" or argv[0] != "build":
        raise ValueError("Expected Easy workflow.py build")
    cfg = load(profile)
    src = Path(argv[1]) / (argv[2] + ".psd")
    if sha(src) != cfg["psd_sha256"]:
        raise ValueError("Gesture profile belongs to another PSD")
    if str(entry.parent) not in sys.path:
        sys.path.insert(0, str(entry.parent))
    import p3_compiler
    extend_compiler(p3_compiler, cfg, Path(argv[3]) / "gesture-evidence")
    sys.argv = [str(entry), *argv]
    runpy.run_path(str(entry), run_name="__main__")


if __name__ == "__main__":
    run_cli(main)
