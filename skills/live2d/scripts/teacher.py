"""Select a real PyTorch backend and exercise the THA4 teacher before a full build."""
import contextlib
import importlib.util
import os
import sys
import time

from teacher_assets import DIGESTS, MODE, REPO, assets, verify

DEVICES = ("auto", "rocm", "directml", "cpu", "cuda", "mps")


def candidates(torch, requested, dml, errors=None):
    """ROCm intentionally exposes torch.cuda APIs. DirectML requires its own device."""
    if requested not in DEVICES:
        raise ValueError(f"Unknown teacher device {requested}")
    if requested == "cpu":
        return ["cpu"]
    result = []
    for label, api in (("rocm" if getattr(torch.version, "hip", None) else "cuda", torch.cuda),
                       ("mps", getattr(torch.backends, "mps", None))):
        try:
            if api and api.is_available():
                result.append(label)
        except (OSError, RuntimeError, ImportError, AssertionError) as exc:
            if label == requested:
                raise
            if errors is not None:
                errors.append(f"{label}: {str(exc)[:360]}")
    if dml:
        result.append("directml")
    result.append("cpu")
    if requested == "auto":
        return result
    if requested not in result:
        raise ValueError(f"当前 PyTorch 不支持指定设备 {requested}，可用 {result}。请检查 ComfyUI 解释器或选 cpu。")
    return [requested]


def activate(torch, backend):
    if backend == "directml":
        import torch_directml
        dev = torch_directml.device()
        if dev.type == "cpu":
            raise RuntimeError("DirectML returned a CPU device")
        return dev, "DirectML"
    if backend in ("cuda", "rocm"):
        dev = torch.device("cuda")
        return dev, torch.cuda.get_device_name(torch.cuda.current_device())
    if backend == "cpu":
        torch.set_num_threads(min(8, torch.get_num_threads()))
    return torch.device(backend), backend


def smoke(torch, dev, root, weights):
    """Run both image and flow outputs with a changed pose. No user artwork required."""
    sys.path.insert(0, str(root / "src"))
    try:
        from tha4.poser.modes import mode_07
        from tha4.poser.modes.pose_parameters import get_pose_parameters
        start = time.monotonic()
        with contextlib.redirect_stdout(sys.stderr), torch.inference_mode():
            model = mode_07.create_poser(dev, {k: str(weights / (k + ".pt")) for k in DIGESTS})
            pp = get_pose_parameters()
            img = torch.linspace(-1., 1., 512).repeat(1, 4, 512, 1).to(dev)
            flows = []
            for angle in (0., .20):
                pose = torch.zeros((1, pp.get_parameter_count()), device=dev)
                pose[0, pp.get_parameter_index("head_x")] = angle
                out = model.get_posing_outputs(img, pose)
                for value, channels in ((out[0], 4), (out[3], 2)):
                    if (value.device.type != dev.type or tuple(value.shape) != (1, channels, 512, 512)
                            or not torch.isfinite(value.cpu()).all().item()):
                        raise RuntimeError("Invalid THA4 image or flow")
                flows.append(out[3].cpu())
                del out
            delta = (flows[0] - flows[1]).abs().max().item()
            if delta <= 1e-6:
                raise RuntimeError("THA4 head motion is static")
            return {"poses": 2, "max_flow_delta": delta, "seconds": round(time.monotonic() - start, 2)}
    finally:
        sys.path.pop(0)


def choose(requested=None, probe=False):
    requested = requested or os.getenv("LIVE2D_DEVICE", "auto")
    root, weights = assets()
    if probe:
        if not root or not (root / MODE).is_file():
            raise ValueError(f"THA4 缺少源码 {MODE}，使用 --tha4 或 --with-tha4。{REPO}")
        verify(weights)
    import torch
    errors = []
    dml = requested in ("auto", "directml") and importlib.util.find_spec("torch_directml") is not None
    options = candidates(torch, requested, dml, errors)
    for backend in options:
        try:
            dev, name = activate(torch, backend)
            info = dict(requested=requested, backend=backend, name=name, device=str(dev),
                        torch=str(torch.__version__), hip=getattr(torch.version, "hip", None),
                        torch_path=getattr(torch, "__file__", None),
                        interpreter=sys.executable, probe=None, failed_attempts=errors)
            if probe:
                info["probe"] = smoke(torch, dev, root, weights)
            return info
        except (RuntimeError, OSError, ImportError, ValueError, AssertionError, AttributeError) as exc:
            errors.append(f"{backend}: {str(exc)[:360]}")
    raise RuntimeError("THA4 设备检测失败 " + " | ".join(errors))
