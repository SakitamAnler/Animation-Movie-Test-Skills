"""Prepare, submit once, collect by exact prompt ID and accept an Easy manual task."""
import argparse
import http.client
import io
import json
import re
import shutil
import urllib.parse
from pathlib import Path

from PIL import Image

from common import inside, load, run_cli, save, sha


def request(port, route, data=None, binary=False):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
    try:
        body = None if data is None else json.dumps(data, allow_nan=False).encode()
        conn.request("GET" if body is None else "POST", route, body, {"Content-Type": "application/json"})
        resp = conn.getresponse()
        payload = resp.read()
        if resp.status != 200:
            raise ValueError(f"HTTP {resp.status}: {payload[:500]!r}")
        return payload if binary else json.loads(payload)
    finally:
        conn.close()


def png(data, canvas):
    with Image.open(io.BytesIO(data)) as im:
        if im.format != "PNG" or list(im.size) != canvas or getattr(im, "n_frames", 1) != 1:
            raise ValueError(f"Expected one PNG at {canvas}, received {im.format}, {im.size}")
        im.verify()
    with Image.open(io.BytesIO(data)) as im:
        im.load()


def build_graph(template, values, output):
    seen = set()

    def replace(v):
        if isinstance(v, list):
            return [replace(x) for x in v]
        if isinstance(v, dict):
            return {k: replace(x) for k, x in v.items()}
        if isinstance(v, str) and v.startswith("@"):
            if v not in values:
                raise ValueError(f"Unknown or missing input: {v}")
            seen.add(v)
            return values[v]
        return v

    graph = replace(template)
    if values.keys() - seen:
        raise ValueError(f"Missing graph placeholders: {sorted(values.keys() - seen)}")
    if graph[output]["class_type"] != "SaveImage":
        raise ValueError("Select a SaveImage output node")
    for k, node in graph.items():
        cls = node["class_type"]
        if not isinstance(node.get("inputs"), dict):
            raise ValueError("Use API format, not a UI workflow")
        if re.search(r"upscale|resize|imagescale|latentscale|downscale", cls, re.I):
            raise ValueError(f"Resampling node in native graph: {k} {cls}")
        if cls == "SaveImage" and k != output:
            raise ValueError("Keep only one SaveImage in the reviewed graph")
        if cls == "LoadImage" and not template[k]["inputs"]["image"].startswith("@IMAGE"):
            raise ValueError("Do not reuse a stale LoadImage filename")
    return graph


def prepare(a):
    task = load(a.task)
    if not re.fullmatch(r"[1-9]\d*x[1-9]\d*", a.canvas):
        raise ValueError("--canvas should be WIDTHxHEIGHT")
    width, height = map(int, a.canvas.split("x"))
    refs = []
    values = {"@WIDTH": width, "@HEIGHT": height, "@PROMPT": task["prompt"],
              "@SEED": a.seed, "@PREFIX": "live2d/" + sha(a.task)[:12] + "_" + str(a.seed)}
    for i, path in enumerate(task["input_images"], 1):
        f = Path(path).resolve(strict=True)
        with Image.open(f) as im:
            if im.getexif().get(274, 1) != 1:
                raise ValueError(f"Normalize orientation: {f.name}")
            if im.size != (width, height) and not a.redraw:
                raise ValueError(f"Input {i} differs from master. Check crop vs native workflow.")
            if im.format not in {"PNG", "JPEG", "WEBP"}:
                raise ValueError("Only PNG, JPEG or WEBP references")
            size, ext = list(im.size), {"PNG":".png","WEBP":".webp","JPEG":".jpg"}[im.format]
            im.load()
        digest = sha(f)
        name = "live2d_" + digest[:20] + ext
        refs.append(dict(path=str(f), name=name, sha256=digest, size=size))
        values["@IMAGE" + str(i)] = name
    graph = build_graph(load(a.template), values, a.output)
    dest = inside(a.job, a.cwd.resolve() / task["expected_output_png"])
    if dest.exists() or dest.suffix.lower() != ".png":
        raise ValueError("Expected a new PNG cache destination within --job")
    a.run.mkdir(parents=True, exist_ok=False)
    save(a.run / "api.json", graph)
    info = dict(task=str(a.task.resolve()), task_sha=sha(a.task), target=str(dest),
                job=str(a.job.resolve()), refs=refs, mode="redraw" if a.redraw else "same-grid",
                seed=a.seed, output=a.output, canvas=[width, height], graph_sha=sha(a.run / "api.json"))
    save(a.run / "request.json", info)
    print("Prepared only. Inspect api.json, graph SHA256", info["graph_sha"])


def verify(run):
    info = load(run / "request.json")
    if sha(info["task"]) != info["task_sha"] or sha(run / "api.json") != info["graph_sha"]:
        raise ValueError("Stale task or API graph")
    if any(sha(ref["path"]) != ref["sha256"] for ref in info["refs"]):
        raise ValueError("An input changed")
    return info


def submit(a, info):
    if a.approved_graph != info["graph_sha"]:
        raise ValueError("Review the resolved graph and supply its SHA256")
    if not a.input_dir.is_dir():
        raise ValueError("Supply the local ComfyUI input directory")
    graph = load(a.run / "api.json")
    nodes = request(a.port, "/object_info")
    missing = {n["class_type"] for n in graph.values()} - nodes.keys()
    if missing:
        raise ValueError(f"Missing node types: {sorted(missing)}")
    queue = request(a.port, "/queue")
    if queue["queue_running"] or queue["queue_pending"]:
        raise ValueError("Queue busy. Do not interrupt other work.")
    for ref in info["refs"]:
        dest = inside(a.input_dir, ref["name"])
        if not dest.exists():
            with Path(ref["path"]).open("rb") as inp, dest.open("xb") as out:
                shutil.copyfileobj(inp, out)
        if sha(dest) != ref["sha256"]:
            raise ValueError(f"Conflicting input: {dest}")
    # Interrupted POSTs must be reconciled, never replayed automatically.
    with (a.run / "submitted.json").open("x", encoding="utf-8") as lock:
        json.dump({"port": a.port, "graph_sha": info["graph_sha"]}, lock)
    result = request(a.port, "/prompt", {"prompt": graph})
    save(a.run / "response.json", result)
    print("prompt_id", result["prompt_id"])


def collect(a, info):
    post = load(a.run / "submitted.json")
    if post["graph_sha"] != info["graph_sha"]:
        raise ValueError("Wrong submitted graph")
    pid = a.prompt_id or load(a.run / "response.json")["prompt_id"]
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", pid):
        raise ValueError("Invalid prompt ID")
    history = request(post["port"], "/history/" + pid)
    if pid not in history:
        raise ValueError("Not in history yet. Check queue and retry collect only.")
    h = history[pid]
    save(a.run / "history.json", {pid: h})
    if h["status"]["status_str"] != "success":
        raise ValueError("ComfyUI did not succeed. Inspect history.json")
    if h["prompt"][1] != pid or h["prompt"][2] != load(a.run / "api.json"):
        raise ValueError("History graph differs. Inspect before using any result.")
    images = h["outputs"][info["output"]]["images"]
    if len(images) != 1 or images[0].get("type") != "output":
        raise ValueError("Expected exactly one final output")
    item = images[0]
    params = {k: item[k] for k in ("filename", "subfolder", "type")}
    data = request(post["port"], "/view?" + urllib.parse.urlencode(params), binary=True)
    png(data, info["canvas"])
    candidate = a.run / "candidate.png"
    with candidate.open("xb") as f:
        f.write(data)
    save(a.run / "result.json", dict(prompt_id=pid, output=params, sha256=sha(candidate)))
    print("Candidate only. Review image and alpha:", candidate, sha(candidate))


def accept(a, info):
    candidate = a.run / "candidate.png"
    if not a.note.strip() or a.approved_image != load(a.run / "result.json")["sha256"] or sha(candidate) != a.approved_image:
        raise ValueError("Review the exact candidate and document the decision")
    dest = inside(info["job"], info["target"])
    data = candidate.read_bytes()
    png(data, info["canvas"])
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as f:
        f.write(data)
    save(a.run / "accepted.json", dict(note=a.note, sha256=sha(dest), dest=str(dest)))
    print("Accepted. Resume the same manual command:", dest)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="op", required=True)
    for name in ("prepare", "submit", "collect", "accept"):
        p = sub.add_parser(name)
        p.add_argument("run", type=Path)
        if name == "prepare":
            for item in ("task", "template", "job", "cwd"):
                p.add_argument("--" + item, required=True, type=Path)
            p.add_argument("--output", required=True)
            p.add_argument("--seed", required=True, type=int)
            p.add_argument("--canvas", required=True)
            p.add_argument("--redraw", action="store_true", help="For a newly authorized master only")
        if name == "submit":
            p.add_argument("--approved-graph", required=True)
            p.add_argument("--port", default=8188, type=int)
            p.add_argument("--input-dir", type=Path, required=True)
        if name == "collect":
            p.add_argument("--prompt-id", help="Recover a verified prompt_id after lost POST response")
        if name == "accept":
            p.add_argument("--approved-image", required=True)
            p.add_argument("--note", required=True)
    a = ap.parse_args()
    if a.op == "prepare":
        prepare(a)
    else:
        {"submit": submit, "collect": collect, "accept": accept}[a.op](a, verify(a.run))


if __name__ == "__main__":
    run_cli(main)
