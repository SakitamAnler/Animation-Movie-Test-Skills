"""Read authored Cubism parameter curves directly, without a second easing pass."""
from bisect import bisect_left
import math
from pathlib import Path

from common import inside, load, sha


def idle_path(model, report):
    candidates = []
    for filename in report["vts"]:
        config = load(inside(model.parent, filename))
        name = config["FileReferences"].get("IdleAnimation")
        if name:
            candidates.append((inside(model.parent, name), config))
    if len(candidates) != 1:
        raise ValueError("No unique VTS idle animation. Choose --motion or author --scene explicitly.")
    return candidates[0]


def _cubic(a, b, c, d, t):
    q = 1-t
    return a*q**3 + 3*b*q*q*t + 3*c*q*t*t + d*t**3


def evaluator(data):
    if len(data) < 2 or not all(math.isfinite(v) for v in data):
        raise ValueError("Bad motion curve")
    times, values, segments = [data[0]], [data[1]], []
    i = 2
    while i < len(data):
        kind = data[i]
        if kind not in (0, 1, 2, 3):
            raise ValueError("Unknown motion3 segment")
        count = 6 if kind == 1 else 2
        part = data[i+1:i+count+1]
        if len(part) != count or part[-2] <= times[-1]:
            raise ValueError("Truncated curve or non-increasing time")
        if kind == 1 and not (times[-1] <= part[0] <= part[2] <= part[4]):
            raise ValueError("Nonmonotonic Bezier time controls")
        times.append(part[-2])
        values.append(part[-1])
        segments.append((kind, part))
        i += count+1

    def sample(t):
        if t <= times[0]:
            return values[0]
        if t >= times[-1]:
            return values[-1]
        j = bisect_left(times, t)
        if abs(t-times[j]) < 1e-10:
            return values[j]
        x, y = times[j-1], values[j-1]
        kind, part = segments[j-1]
        if kind == 2:
            return y
        if kind == 3:
            return values[j]
        if kind == 0:
            return y + (values[j]-y) * (t-x) / (times[j]-x)
        a, b, c, d, end, val = part
        lo, hi = 0.0, 1.0
        for _ in range(32):
            mid = (lo+hi)/2
            if _cubic(x, a, c, end, mid) < t:
                lo = mid
            else:
                hi = mid
        return _cubic(y, b, d, val, (lo+hi)/2)
    return sample


def replay_scene(model, report, motion, fps, size):
    config = {}
    if motion is None:
        path, config = idle_path(model, report)
    else:
        path = Path(motion).resolve(strict=True)
    doc = load(path)
    meta = doc["Meta"]
    if doc["Version"] != 3 or len(doc["Curves"]) != meta["CurveCount"]:
        raise ValueError("Invalid motion3 metadata")
    keys = {}
    for curve in doc["Curves"]:
        if curve["Target"] != "Parameter":
            raise ValueError("Model and PartOpacity curves require a compatible player")
        name = curve["Id"]
        if name in keys:
            raise ValueError(f"Duplicate track {name}")
        evaluator(curve["Segments"])
        keys[name] = curve["Segments"]
    duration = float(meta["Duration"])
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Invalid motion duration")
    phys = config.get("PhysicsSettings", {})
    strength = float(phys.get("PhysicsStrength", 100)) if phys.get("Use", True) else 0.0
    if not math.isfinite(strength) or not 0 <= strength <= 200:
        raise ValueError("Invalid physics strength")
    return dict(duration=round(fps*duration)/fps, fps=fps, size=size, loop=bool(meta.get("Loop")),
                keys=keys, interpolation="motion3", source_duration=duration,
                source_motion=path.name, source_sha256=sha(path), source_mode="vts_idle" if config else "motion",
                physics_strength=strength)


def track_report(base, ranges, required):
    spans = {}
    for name in base[0]:
        values = [p[name] for p in base]
        spans[name] = [min(values), max(values)]
    animated = {k for k, (lo, hi) in spans.items() if hi-lo > 1e-6}
    if set(required) - animated:
        raise ValueError(f"Required tracks absent or static: {sorted(set(required)-animated)}")
    return dict(animated=sorted(animated), span=spans, unkeyed=sorted(set(ranges)-set(spans)))
