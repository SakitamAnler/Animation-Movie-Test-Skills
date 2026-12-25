"""Offline tests for device policy, isolated installs, and staged THA4 resources."""
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile

MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE / "scripts"))
import comfy_env
import teacher
import teacher_assets as assets
import teacher_build
from live2d import command


def backend(hip=None, gpu=True):
    return NS(cuda=NS(is_available=lambda: gpu, current_device=lambda: 0, get_device_name=lambda i: "Test"),
              version=NS(hip=hip), backends=NS(), __version__="test",
              get_num_threads=lambda: 4, set_num_threads=lambda n: None, device=lambda s: s)


class Routing(unittest.TestCase):
    def test_broken_driver_does_not_prevent_cpu(self):
        t = backend("6.3")
        t.cuda.is_available = lambda: (_ for _ in ()).throw(RuntimeError("driver not ready"))
        errors = []
        self.assertEqual(teacher.candidates(t, "auto", False, errors), ["cpu"])
        self.assertEqual(errors, ["rocm: driver not ready"])
        self.assertEqual(teacher.candidates(t, "cpu", True), ["cpu"])
        with self.assertRaisesRegex(RuntimeError, "driver not ready"):
            teacher.candidates(t, "rocm", False)

    def test_hip_uses_cuda_interface_and_is_not_nvidia(self):
        amd = backend("6.3")
        self.assertEqual(teacher.candidates(amd, "auto", True), ["rocm", "directml", "cpu"])
        self.assertEqual(teacher.activate(amd, "rocm")[0], "cuda")
        with self.assertRaises(ValueError):
            teacher.candidates(amd, "cuda", False)
        self.assertEqual(teacher.candidates(backend(), "auto", False), ["cuda", "cpu"])

    def test_no_driver_cpu_directml_and_explicit_selection(self):
        t = backend("6.3", False)
        self.assertEqual(teacher.candidates(t, "auto", True), ["directml", "cpu"])
        self.assertEqual(teacher.candidates(t, "auto", False), ["cpu"])
        with self.assertRaises(ValueError):
            teacher.candidates(t, "rocm", False)
        with patch.dict(sys.modules, torch_directml=NS(device=lambda: NS(type="privateuseone"))):
            self.assertEqual(teacher.activate(t, "directml")[0].type, "privateuseone")

    def test_auto_reports_failure_explicit_backend_does_not_silently_fallback(self):
        with patch.dict(sys.modules, torch=backend("6.3")), \
                patch.object(teacher.importlib.util, "find_spec", return_value=None), \
                patch.object(teacher, "activate", side_effect=[RuntimeError("GPU failed"), ("cpu", "cpu")]):
            found = teacher.choose("auto")
            self.assertEqual(found["backend"], "cpu")
            self.assertIn("GPU failed", found["failed_attempts"][0])
        with patch.dict(sys.modules, torch=backend("6.3")), \
                patch.object(teacher.importlib.util, "find_spec", return_value=None), \
                patch.object(teacher, "activate", side_effect=RuntimeError("GPU failed")):
            with self.assertRaisesRegex(RuntimeError, "GPU failed"):
                teacher.choose("rocm")


class Resources(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.home = self.root / "Codex 测试"
        self.payload = {key: ("fake " + key).encode() for key in assets.DIGESTS}
        digests = {k: hashlib.sha256(v).hexdigest() for k, v in self.payload.items()}
        ctx = patch.dict(assets.DIGESTS, digests)
        ctx.start()
        self.addCleanup(ctx.stop)

    def test_alternate_folder_beats_empty_default(self):
        main = self.root / "data/tha4"
        alt = self.root / "data/models/mode_07"
        main.mkdir(parents=True)
        alt.mkdir(parents=True)
        for k, v in self.payload.items():
            (alt / (k+".pt")).write_bytes(v)
        self.assertEqual(assets.weights_dir(self.root), alt)
        assets.verify(alt)
        (alt / "upscaler.pt").write_bytes(b"")
        self.assertEqual(assets.missing(alt), ["upscaler.pt"])

    def test_local_zip_cache_and_no_external_paths(self):
        path = self.root / "official.zip"
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("../../ignore", b"ignored")
            for k, v in self.payload.items():
                z.writestr("sub/"+k+".pt", v)
        with patch.object(assets.urllib.request, "urlopen", side_effect=AssertionError("unexpected fetch")):
            result = assets.import_weights(self.root, path)
            self.assertEqual(result, assets.import_weights(self.root))
            self.assertEqual(len(list(result.iterdir())), 5)
            self.assertFalse((self.root/"ignore").exists())

    def test_corrupted_weight_is_never_activated(self):
        path = self.root / "broken.zip"
        with zipfile.ZipFile(path, "w") as z:
            for k in self.payload:
                z.writestr(k+".pt", b"truncated")
        with self.assertRaisesRegex(ValueError, "face_morpher"):
            assets.import_weights(self.root, path)
        self.assertEqual(list(self.root.iterdir()), [path])

    def test_comfy_interpreter_requires_unique_choice(self):
        exe = self.root / "python_embeded/python.exe"
        exe.parent.mkdir()
        exe.touch()
        self.assertEqual(comfy_env.interpreter(self.root), exe)
        (self.root / "python.exe").touch()
        with self.assertRaises(ValueError):
            comfy_env.interpreter(self.root)

    def test_no_torch_in_auto_installed_packages(self):
        self.assertFalse(any("torch" in dep for dep in comfy_env.PACKAGES.values()))

    def test_isolated_environment_reuses_torch_without_changing_source(self):
        original = self.root / "ComfyUI 便携版" / ".venv"
        subprocess.run([sys.executable, "-IB", "-m", "venv", "--without-pip", original], check=True)
        exe = comfy_env.interpreter(original.parent)
        site = Path(comfy_env.probe(exe)["purelib"])
        torch = site / "torch" / "__init__.py"
        torch.parent.mkdir()
        torch.write_text("__version__ = 'test'\n", encoding="utf-8")
        before = {str(f.relative_to(site)): f.read_bytes() for f in site.rglob("*") if f.is_file()}
        runtime = self.root / "codex runtime"
        runtime.mkdir()
        private = comfy_env.bridge(runtime, exe, False)
        self.assertEqual(private, comfy_env.bridge(runtime, exe, False))
        self.assertTrue(private.is_relative_to(runtime))
        self.assertEqual(Path(comfy_env.probe(private)["torch"]), torch)
        subprocess.run([private, "-I", "-c", "import torch; assert torch.__version__=='test'"], check=True)
        self.assertEqual(before, {str(f.relative_to(site)): f.read_bytes() for f in site.rglob("*") if f.is_file()})

    def test_runtime_evidence_only_for_new_neural_rigs(self):
        path = self.root / "rig_bundle.json"
        report = self.root / "teacher-runtime.json"
        path.write_text('{"preview_only":true}', encoding="utf-8")
        self.assertEqual(teacher_build.record_rig(path, None, {}), [])
        self.assertFalse(report.exists())
        t = {key: {"reliable": True} for key in ("eye_wink_L", "eye_wink_R", "eye_happy_wink_L", "eye_happy_wink_R")}
        t["mouth"] = {"reliable": False}
        path.write_text(json.dumps(dict(preview_only=False, rig_source="tha4_v9", expressions={"teacher": t})), encoding="utf-8")
        self.assertEqual(teacher_build.record_rig(path, path.stat().st_mtime_ns, {}), [])
        self.assertFalse(report.exists())
        self.assertEqual(teacher_build.record_rig(path, None, {"backend": "cpu"}), ["mouth"])
        data = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(data["backend"], "cpu")
        self.assertEqual(data["rig_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual(data["unreliable"], ["mouth"])

    def test_installed_folder_can_configure_without_replacing_skill(self):
        env = {k: v for k, v in os.environ.items() if k not in (
            "EASYVTUBER_ROOT", "LIVE_SKILL_ROOT", "THA4_ROOT", "CUBISM_CORE",
            "LIVE2D_THA4_WEIGHTS", "LIVE2D_DEVICE", "COMFY_PYTHON")}
        env.update(CODEX_HOME=str(self.home), PYTHONUTF8="1")
        def run(path, *args):
            return subprocess.run([sys.executable, "-B", path, *args], env=env, cwd=self.root,
                                  capture_output=True, encoding="utf-8")
        setup = run(MODULE / "install.py", "--install")
        self.assertEqual(setup.returncode, 0, setup.stderr)
        folder = self.home / "skills/live2d"
        script = folder / "install.py"
        cfg = self.home / "live2d-runtime/local.json"
        cfg.unlink()  # Simulate an installation from a skill-only ZIP.
        marker = folder / "custom.txt"
        marker.write_text("keep", encoding="utf-8")
        root = self.root / "source"
        (root / assets.MODE).parent.mkdir(parents=True)
        (root / assets.MODE).touch()
        result = run(script, "--configure", "--tha4", root, "--device", "rocm")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("body_morpher.pt", result.stdout)
        self.assertNotIn("THA4 源码缺失", result.stdout)
        previous = cfg.read_bytes()
        self.assertNotEqual(run(script, "--configure", "--tha4-weights", self.root).returncode, 0)
        self.assertEqual(cfg.read_bytes(), previous)
        self.assertEqual(run(script, "--configure", "--device", "cpu").returncode, 0)
        current = json.loads(cfg.read_text(encoding="utf-8"))
        self.assertEqual(current["LIVE2D_DEVICE"], "cpu")
        self.assertEqual(current["THA4_ROOT"], str(root))
        self.assertEqual(marker.read_text(encoding="utf-8"), "keep")
        self.assertTrue(any(p.read_bytes() == previous for p in (self.home/"backups").glob("*/local.json")))

    def test_install_missing_dependencies_lists_only_appropriate_requirements(self):
        env = {k:v for k,v in os.environ.items() if k not in (
            "EASYVTUBER_ROOT","LIVE_SKILL_ROOT","THA4_ROOT","CUBISM_CORE","LIVE2D_THA4_WEIGHTS","LIVE2D_DEVICE")}
        env.update(CODEX_HOME=str(self.home), PYTHONUTF8="1")
        def run(*args):
            return subprocess.run([sys.executable, "-B", *args], cwd=self.root, env=env,
                                  capture_output=True, encoding="utf-8")
        setup = run(MODULE/"install.py", "--install", "--device", "cpu")
        self.assertEqual(setup.returncode, 0, setup.stderr)
        ctl = self.home/"skills/live2d/scripts/live2d.py"
        full = run(ctl, "doctor", "--target", "full")
        self.assertEqual(full.returncode, 2)
        report = json.loads(full.stdout)
        self.assertEqual(len(report["teacher"]["missing_weights"]), 5)
        self.assertIn(assets.REPO, str(report["next_steps"]))
        self.assertIn("EasyVtuberLive2D", str(report["next_steps"]))
        video = json.loads(run(ctl, "doctor", "--target", "video").stdout)
        self.assertNotIn("teacher", video)
        psd = json.loads(run(ctl, "doctor", "--target", "psd").stdout)
        for key in ("teacher_device","CUBISM_CORE","live","node"):
            self.assertNotIn(key, psd["checks"])

    def test_gesture_build_also_uses_selected_device(self):
        (self.root/"p1").mkdir()
        (self.root/"p1/avatar.psd").write_bytes(b"fixture")
        (self.root/"gestures.json").touch()
        cmd = command({"reviews":[], "source":{"path":"input.psd"}, "tier":"fullbody"}, self.root, self.root, "build", "rocm")
        self.assertEqual(Path(cmd[1]).name, "teacher_build.py")
        self.assertEqual(cmd[2:5], ["--device","rocm","--gestures"])
        self.assertEqual(Path(cmd[6]).name,"workflow.py")
