"""Run the pinned Easy workflow in a child process with a private P2 adapter."""
import argparse
import hashlib
import os
from pathlib import Path
import runpy
import sys
import tempfile

from common import load, run_cli, save, sha
from teacher import DEVICES, choose
from teacher_assets import assets

# LF-normalized files in EasyVtuberLive2D 15f60358. Never edit the user's checkout.
SCRIPTS = {
    "p2_distill_cli.py": "097d13ef49b20c4661d86320f44af2c578aae383d08e3ce4c3414abb84dfcae0",
    "teacher_probe.py": "5a918f4a8271c7d75298c7d74be0ffd81f104a6ca3cf18f1910d959f55158ebe",
}


def checked_source(easy, name):
    code = (easy / name).read_text(encoding="utf-8")
    if hashlib.sha256(code.encode()).hexdigest() != SCRIPTS[name]:
        raise ValueError(f"Easy 接口有变化 {name}，请使用已验证的 15f60358 版本，保留原安装。")
    return code


def prepare(easy, dest, backend, batch):
    for name in SCRIPTS:
        code = checked_source(easy, name)
        if name == "p2_distill_cli.py":
            start = code.index("    dev = torch.device(")
            end = code.index("\n", start)
            dev = "cuda" if backend == "rocm" else backend
            if backend == "directml":
                line = "    import torch_directml\n    dev = torch_directml.device()"
            else:
                line = f"    dev = torch.device({dev!r})"
            code = code[:start] + line + code[end:]
            # Use the verified directory even if data/tha4 contains only placeholder.txt.
            code = code.replace('w_dir = os.path.join(tha4_root, "data", "tha4")',
                                'w_dir = os.environ["LIVE2D_THA4_WEIGHTS"]')
            loop = "for iy,ay in enumerate(NORM_KEYS_9):"
            code = code.replace(loop, loop + '\n                print(f"THA4 {name} row {iy+1}/9", flush=True)')
            code = code.replace("    from spatial_teacher import capture",
                                '    print("THA4 spatial poses", flush=True)\n    from spatial_teacher import capture')
        else:
            # Bound peak memory without dropping any of the mouth poses.
            code = code.replace("batch_sz = 64", f"batch_sz = {batch}")
            loop = "for s0 in range(0, len(face_poses), batch_sz):"
            code = code.replace(loop, loop + '\n            if s0 % 64 == 0: print(f"THA4 mouth {s0}/{len(face_poses)}", flush=True)')
        (dest / name).write_text(code, encoding="utf-8")


def record_rig(rig, before, info):
    """Record a fresh teacher run separately from calibration, compilation and QA."""
    if not rig.is_file() or rig.stat().st_mtime_ns == before:
        return []
    data = load(rig)
    if data.get("preview_only", True) or not data.get("rig_source", "").startswith("tha4"):
        return []
    teacher = data["expressions"]["teacher"]
    required = ("eye_wink_L", "eye_wink_R", "eye_happy_wink_L", "eye_happy_wink_R", "mouth")
    failed = [key for key in required if not teacher.get(key, {}).get("reliable")]
    save(rig.with_name("teacher-runtime.json"), dict(info, rig_sha256=sha(rig), unreliable=failed))
    return failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=DEVICES)
    parser.add_argument("--gestures", type=Path)
    parser.add_argument("entry", type=Path)
    parser.add_argument("args", nargs=argparse.REMAINDER)
    a = parser.parse_args()
    entry = a.entry.resolve(strict=True)
    if entry.name != "workflow.py" or len(a.args) < 4 or a.args[0] not in ("teacher", "build"):
        parser.error("Expected Easy workflow.py teacher/build FOLDER TAG OUTPUT")
    if any(opt.split("=")[0] in ("--tha4-root", "--rig", "--reuse-rig") for opt in a.args):
        parser.error("Use THA4_ROOT for local training. Use Easy directly to reuse an existing rig.")
    root, weights = assets()
    info = choose(a.device, probe=True)
    os.environ["LIVE2D_THA4_WEIGHTS"] = str(weights)
    backend = info["backend"]
    batch = 4 if backend in ("cpu", "directml", "rocm", "mps") else 8
    info["mouth_batch"] = batch
    print("THA4 backend:", backend, info["name"], "mouth batch:", batch, flush=True)
    for error in info["failed_attempts"]:
        print("THA4 fallback:", error, file=sys.stderr)
    rig = Path(a.args[3]) / "p2/rig_bundle.json"
    before = rig.stat().st_mtime_ns if rig.is_file() else None
    with tempfile.TemporaryDirectory(prefix="live2d-p2-") as tmp:
        prepare(entry.parent, Path(tmp), backend, batch)
        sys.path[:0] = [tmp, str(entry.parent)]
        sys.argv = [str(entry), *a.args, "--tha4-root", str(root)]
        try:
            if a.gestures:
                import gestures
                sys.argv.insert(0, "gestures.py")
                sys.argv[1:1] = [str(a.gestures)]
                gestures.main()
            else:
                runpy.run_path(str(entry), run_name="__main__")
        finally:
            failed = record_rig(rig, before, info)
            if failed:
                print(f"THA4 已运行，表情可靠性检查未通过 {', '.join(failed)}。"
                      "请检查闭嘴线、口腔、眼部拆层和人脸取景后重新采样。", file=sys.stderr)


if __name__ == "__main__":
    run_cli(main)
