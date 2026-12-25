"""Offline functional checks. No GPU, user assets, remote endpoints or installed skills."""
import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import comfy
import native
from common import inside, load, save, sha
from check_bundle import inspect_core, resources
from live2d import command, verified_build, verify_archive
from shot import beat_indices, check_pose, motion3, scene_samples


class TemporaryFiles(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.art = self.root / "测试 画布.png"
        data = np.zeros((32, 48, 4), dtype=np.uint8)
        data[2:28, 8:36] = [70, 100, 120, 255]
        data[4, 11] = [1, 2, 3, 87]
        Image.fromarray(data).save(self.art)

    def cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, "-B", ROOT / "scripts/live2d.py", *map(str, args)],
                                capture_output=True, encoding="utf-8", errors="replace")
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result

    def model(self):
        p = self.root / "test.model3.json"
        (self.root / "test.moc3").write_bytes(b"MOC3" + bytes(64))
        save(p, {"FileReferences": {"Moc": "test.moc3", "Textures": [self.art.name]}})
        return p


class JobTests(TemporaryFiles):
    def test_variant_and_archive_are_bound_to_reviewed_files(self):
        job = self.root
        name = "avatar_transbrow"
        model_dir = job / "build/p3" / ("model_" + name)
        model_dir.mkdir(parents=True)
        model = model_dir / (name + ".model3.json")
        save(model, {"FileReferences": {"Moc": "test.moc3", "Textures": ["atlas.png"]}})
        save(model_dir / (name + "_nophys.model3.json"), {"diagnostic": True})
        (model_dir / "atlas.png").write_bytes(self.art.read_bytes())
        (model_dir / "test.moc3").write_bytes(b"MOC3" + bytes(64))
        save(model_dir / (name + ".vtube.json"), {"FileReferences": {"Model": model.name},
                                                 "ParameterSettings": [{"OutputLive2D": "ParamX"}]})
        save(job / "p1/layers_manifest_avatar.json", {"fixture": True})
        (job / "p1/avatar.psd").write_bytes(b"fixture")
        stamp = dict(psd=sha(job / "p1/avatar.psd"), manifest=sha(job / "p1/layers_manifest_avatar.json"))
        result = dict(source_sha256=stamp, variants={name: dict(hard_failures=[], soft_blocking=[], vts_sim_passed=True)})
        save(job / "build/result.json", result)
        items = verified_build(job, name)
        self.assertIn(model, items)
        self.assertFalse(any("_nophys" in p.name for p in items))
        ledger = dict(reviews=[dict(stage="build", variant=name)], source={"path": "fixture"}, tier="head")
        cmd = command(ledger, job, self.root, "package")
        self.assertIn(str(model_dir), cmd)
        (job / "release").mkdir()
        archive = job / "release" / (name + "_VTS.zip")
        with zipfile.ZipFile(archive, "w") as out:
            for file in resources(model, True)["files"]:
                out.write(model_dir / file, model_dir.name + "/" + file)
        self.assertEqual(archive, verify_archive(job, name))
        with zipfile.ZipFile(archive, "a") as out:
            out.writestr("unexpected.txt", "private")
        with self.assertRaisesRegex(ValueError, "ZIP"):
            verify_archive(job, name)
        result["variants"][name]["hard_failures"] = ["mouth_mask"]
        save(job / "build/result.json", result)
        with self.assertRaisesRegex(ValueError, "Unresolved"):
            verified_build(job, name)

    def test_ledger_checks_source_evidence_and_reopens(self):
        job = self.root / "a b"
        self.cli("init", job, "--source", self.art, "--brief", "preserve alpha", "--target", "psd")
        self.cli("init", job, "--source", self.art, "--brief", "duplicate", ok=False)
        self.cli("step", job, "build", "--execute", ok=False)
        self.cli("step", job, "matte", "--keep-alpha", "--execute")
        with Image.open(self.art) as before, Image.open(job / "p0/art.png") as after:
            self.assertEqual(before.tobytes(), after.tobytes())
        proof = job / "p0/matte_preview.png"
        self.cli("review", job, "matte", "--note", "fixture", "--files", proof)
        self.assertEqual(json.loads(self.cli("status", job).stdout)["next_review"], "ownership")
        proof.write_bytes(b"changed")
        self.assertIn("Stale evidence", self.cli("status", job, ok=False).stderr)
        self.cli("reopen", job, "matte", "--note", "repeat")
        ledger = load(job / "job.json")
        self.assertFalse(ledger["reviews"])
        self.assertEqual(len(ledger["prior_reviews"]), 1)
        self.art.write_bytes(b"master changed")
        self.assertIn("Source changed", self.cli("status", job, ok=False).stderr)

    def test_model_resource_change(self):
        job = self.root / "review"
        self.cli("init", job, "--source", self.model(), "--brief", "reference", "--target", "video")
        (self.root / "test.moc3").write_bytes(b"MOC3" + bytes(120))
        self.assertIn("resources changed", self.cli("status", job, ok=False).stderr)

    def test_path_containment(self):
        with self.assertRaises(ValueError):
            inside(self.root, "../outside")
        with self.assertRaises(ValueError):
            inside(self.root, self.root.parent / "different")
        self.assertEqual(inside(self.root, self.art), self.art)


class ComfyTests(TemporaryFiles):
    def setUp(self):
        super().setUp()
        self.task = self.root / "input.manual_task.json"
        self.run = self.root / "try01"
        self.target = self.root / "cache/a.png"
        save(self.task, dict(input_images=[str(self.art)], prompt="test @IMAGE1",
                             expected_output_png="cache/a.png", tag="demo"))
        self.args = NS(run=self.run, task=self.task, template=ROOT / "examples/ph3.api.json",
                       job=self.root, cwd=self.root, seed=40, canvas="48x32", output="13",
                       redraw=False, input_dir=self.root, port=8188, prompt_id=None)
        buf = io.StringIO()
        self.log = redirect_stdout(buf)
        self.log.__enter__()
        self.addCleanup(self.log.__exit__, None, None, None)

    def test_one_submit_matching_history_and_explicit_accept(self):
        a = self.args
        comfy.prepare(a)
        self.assertFalse(self.target.exists())
        info = comfy.verify(self.run)
        a.approved_graph = info["graph_sha"]
        graph = load(self.run / "api.json")
        self.assertEqual(graph["5"]["inputs"]["width"], 48)
        self.assertEqual(graph["5"]["inputs"]["prompt"], "test @IMAGE1")
        history = {"good": {"status": {"status_str": "success"}, "prompt": [1, "good", graph],
                            "outputs": {"13": {"images": [
                                {"filename": "output.png", "subfolder": "", "type": "output"}]}}}}
        posts = []

        def request(port, route, data=None, binary=False):
            if route == "/object_info":
                return {v["class_type"]: {} for v in graph.values()}
            if route == "/queue":
                return {"queue_running": [], "queue_pending": []}
            if route == "/prompt":
                posts.append(data)
                return {"prompt_id": "good"}
            if route == "/history/good":
                return history
            if route.startswith("/view?") and binary:
                return self.art.read_bytes()
            self.fail(route)

        with patch.object(comfy, "request", request):
            comfy.submit(a, info)
            with self.assertRaises(FileExistsError):
                comfy.submit(a, info)
            self.assertEqual(posts, [{"prompt": graph}])
            history["good"]["prompt"][1] = "wrong"
            with self.assertRaises(ValueError):
                comfy.collect(a, info)
            history["good"]["prompt"][1] = "good"
            comfy.collect(a, info)
        self.assertFalse(self.target.exists())
        a.approved_image, a.note = "invalid", "reviewed fixture"
        with self.assertRaises(ValueError):
            comfy.accept(a, info)
        a.approved_image = sha(self.art)
        comfy.accept(a, info)
        self.assertEqual(sha(self.art), sha(self.target))
        with self.assertRaises(FileExistsError):
            comfy.accept(a, info)

    def test_canvas_graph_and_reference_constraints(self):
        a = self.args
        a.canvas = "4096x4096"
        with self.assertRaises(ValueError):
            comfy.prepare(a)
        with self.assertRaises(ValueError):
            comfy.png(self.art.read_bytes(), [4096, 4096])
        a.canvas = "48x32"
        bad = load(a.template)
        bad["14"] = {"class_type": "ImageScale", "inputs": {}}
        a.template = self.root / "bad.json"
        save(a.template, bad)
        with self.assertRaises(ValueError):
            comfy.prepare(a)
        bad.pop("14")
        bad["4"]["inputs"]["image"] = "@IMAGE2"
        save(a.template, bad)
        with self.assertRaises(ValueError):
            comfy.prepare(a)
        self.assertFalse(self.run.exists())

    def test_graph_changed_after_review(self):
        comfy.prepare(self.args)
        save(self.run / "api.json", {})
        with self.assertRaises(ValueError):
            comfy.verify(self.run)

    def test_native_trace_expansion_and_crop_data(self):
        def save_image(path, rgba):
            Image.fromarray(rgba).save(path)

        fake = NS(macro_crop=lambda source, box: source[1:19:2, 3:25:2].copy(), save_rgba=save_image)
        native.install_trace(fake, self.root / "native")
        with Image.open(self.art) as im:
            src = np.asarray(im)
        part = fake.macro_crop(src, [3, 1, 25, 19])
        reference = self.root / "small.png"
        fake.save_rgba(reference, part)
        (self.root / "p0").mkdir()
        (self.root / "p0/art.png").write_bytes(self.art.read_bytes())
        save(self.root / "job.json", dict(source={"size": [48, 32]}))
        task = load(self.task)
        task["input_images"] = [str(reference)]
        save(self.task, task)
        a = self.args
        a.mode, a.out, a.prompt = "expand", self.root / "part", self.root / "prompt.txt"
        a.prompt.write_text("use original canvas")
        native.create(a)
        full = load(a.out / "full.manual_task.json")
        with Image.open(full["input_images"][0]) as im:
            np.testing.assert_array_equal(np.asarray(im), src)
        a.reviewed_plate, a.note = self.art, "approved test plate"
        native.place(a)
        with Image.open(self.target) as im:
            np.testing.assert_array_equal(np.asarray(im), src[1:19, 3:25])
        self.assertIn(str(self.target), load(self.root / "native/placed_index.json"))


class CoreTests(TemporaryFiles):
    def setUp(self):
        super().setUp()
        self.bundle = resources(self.model())
        a, b = [0, 0, 1, 0, 0, 1], [0, 0, 1, 0, 0, 1.2]
        self.dump = dict(
            info=dict(loaded=True, consistency=1, engine="cubism", core_version="fixture",
                      params=["ParamWind"], canvas=dict(ppu=100)),
            meta=[dict(id=x, tex=0, masks=[], idx=[0, 1, 2], uv=a) for x in ["bang", "sleeve"]],
            frames=[dict(pose={}, dr=[dict(pos=a), dict(pos=a)]),
                    dict(pose={"ParamWind": 1}, dr=[dict(pos=b), dict(pos=a)])])
        self.iso = {"cases": [dict(frames=[0, 1], changed=["ParamWind"], fixed=["sleeve"],
                                    moving=["bang"], tolerance_px=.05)]}

    def test_target_moves_and_sleeve_does_not(self):
        d = inspect_core(self.dump, self.bundle, self.iso)
        self.assertAlmostEqual(d["isolation_px"][0]["bang"], 20)
        self.dump["frames"][1]["dr"][1] = self.dump["frames"][1]["dr"][0]
        with self.assertRaisesRegex(ValueError, "Isolation failed"):
            inspect_core(self.dump, self.bundle, self.iso)

    def test_nothing_moves_is_not_a_pass(self):
        self.dump["frames"][1]["dr"] = self.dump["frames"][0]["dr"]
        with self.assertRaisesRegex(ValueError, "Isolation failed"):
            inspect_core(self.dump, self.bundle, self.iso)

    def test_flip_and_unknown_pose_and_stale_core(self):
        frame = self.dump["frames"][1]
        frame["dr"][0]["pos"] = [0, 0, 0, 1, 1, 0]
        with self.assertRaisesRegex(ValueError, "flips=1"):
            inspect_core(self.dump, self.bundle)
        frame["pose"] = {"Unknown": 1}
        with self.assertRaisesRegex(ValueError, "Unknown Core"):
            inspect_core(self.dump, self.bundle)
        self.dump["info"]["moc_sha256"] = "wrong"
        with self.assertRaisesRegex(ValueError, "Stale"):
            inspect_core(self.dump, self.bundle)

    def test_vts_and_missing_or_unsafe_resource(self):
        m = self.model()
        with self.assertRaises(ValueError):
            resources(m, True)
        save(self.root / "test.vtube.json", {"FileReferences": {"Model": m.name, "Icon": "missing.png"},
                                             "ParameterSettings": [{"OutputLive2D": "Bad"}]})
        with self.assertRaisesRegex(ValueError, "Missing"):
            resources(m, True)
        save(m, {"FileReferences": {"Moc": "../escape.moc3", "Textures": [self.art.name]}})
        with self.assertRaisesRegex(ValueError, "Invalid package path"):
            resources(m)


class MotionTests(unittest.TestCase):
    def test_peak_frames_and_motion_counts(self):
        frames = [dict(ParamEyeLOpen=x) for x in [1, 1, .6, 0, .4, .7, 1, 1]]
        self.assertTrue({2, 3, 4, 5} <= set(beat_indices(frames)))
        data = motion3(frames, 30, True)
        self.assertEqual(data["Meta"]["TotalPointCount"], 9)
        self.assertEqual(data["Meta"]["TotalSegmentCount"], 8)
        self.assertEqual(data["Curves"][0]["Segments"][-2:], [8/30, 1])

    def test_single_physics_driver(self):
        scene = dict(duration=1, fps=30, size=[128, 128], keys={"Head": 1})
        limits = {"Head": [-1, 1, 0], "Hair": [-1, 1, 0]}
        physics = [{"Output": [{"Destination": {"Id": "Hair"}}]}]
        def simulate(group, poses, ranges):
            self.assertEqual(len(poses), 60)
            return {"Hair": [0.25] * len(poses)}
        args = (scene, limits, physics, lambda x, t: x, simulate)
        base, actual = scene_samples(*args)
        self.assertEqual(len(base), 30)
        self.assertNotIn("Hair", base[0])
        self.assertEqual(actual[-1]["Hair"], .25)
        scene["keys"]["Hair"] = 1
        with self.assertRaisesRegex(ValueError, "Duplicate physics"):
            scene_samples(*args)
        with self.assertRaises(ValueError):
            check_pose({"Head": 2}, limits)


if __name__ == "__main__":
    unittest.main()
