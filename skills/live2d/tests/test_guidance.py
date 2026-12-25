"""Exercise the first-use, recovery and delivery paths with isolated local fixtures."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from PIL import Image

MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE / "scripts"))
from common import load, save, sha
from comfy_env import interpreter, requirements
from delivery import checked_replay, replay_indices
from guidance import current_step, readiness, setup_notes
from intake import identify, import_zip
from performance import validate_plan


class GuidedWorkflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.job = self.root / "工作 文件" / "r01"
        self.home = self.root / "Codex"
        self.env = dict(os.environ, CODEX_HOME=str(self.home), PYTHONUTF8="1")
        for key in ("EASYVTUBER_ROOT", "LIVE_SKILL_ROOT", "CUBISM_CORE", "THA4_ROOT", "LIVE2D_DEVICE",
                    "LIVE2D_THA4_WEIGHTS", "COMFY_PYTHON"):
            self.env.pop(key, None)
        self.image = self.root / "立绘.png"
        Image.new("RGBA", (32,48), (64,80,91,185)).save(self.image)

    def call(self, *args, ok=True):
        r = subprocess.run([sys.executable, "-B", *map(str, args)], cwd=self.root, env=self.env,
                           capture_output=True, encoding="utf-8")
        self.assertEqual(r.returncode == 0, ok, r.stderr + r.stdout)
        return r.stdout if ok else r.stderr

    def package(self, extra=None):
        source = self.root / "角色 模型.zip"
        model = {"FileReferences":{"Moc":"a.moc3","Textures":["atlas/一.png"]}}
        with zipfile.ZipFile(source, "w") as bundle:
            bundle.writestr("role/a.model3.json", json.dumps(model))
            bundle.writestr("role/a.moc3", b"MOC3" + bytes(64))
            bundle.write(self.image, "role/atlas/一.png")
            bundle.writestr("role/extra.png", b"not referenced")
            bundle.writestr("role/tool.py", b"raise SystemExit(5)")
            if extra:
                bundle.writestr(extra, "ignored")
        return source

    def test_first_message_is_short_read_only_and_offers_all_routes(self):
        out = self.call(MODULE/"scripts/live2d.py", "guide")
        for fragment in ("立绘", "PSD", "ZIP", "环境"):
            self.assertIn(fragment, out)
        self.assertLessEqual(len(out.splitlines()), 4)
        self.assertFalse(self.home.exists())

    def test_nested_comfy_folder_requires_one_unambiguous_python(self):
        path = self.root/"ComfyUI/ComfyUI/.venv/Scripts/python.exe"
        path.parent.mkdir(parents=True)
        path.touch()
        self.assertEqual(interpreter(self.root), path)
        other = self.root/"ComfyUI_windows_portable/python_embeded/python.exe"
        other.parent.mkdir(parents=True)
        other.touch()
        with self.assertRaisesRegex(ValueError,"唯一"):
            interpreter(self.root)
        self.assertEqual(interpreter(other), other)

    def test_setup_separates_actor_and_next_stage_without_listing_raw_errors(self):
        report = dict(checks={"EasyVtuberLive2D":"ok", "CUBISM_CORE":False, "live":False,
                              "THA4_source":False, "THA4_weights":False, "torch":True},
                      teacher={"missing_weights":["face_morpher.pt"]}, missing_scripts=[])
        result = "\n".join(setup_notes(report,readiness(report,"split"),"split"))
        for text in ("现在能做", "可交给 Codex", "需要你", "还缺 1 个", "live2d.com/zh-CHS", "610 MB"):
            self.assertIn(text, result)
        self.assertNotIn("face_morpher.pt", result)
        self.assertNotIn("重新下载", result)

    def test_resume_finds_a_single_job_and_checks_hashes_before_suggesting_steps(self):
        ctl = MODULE/"scripts/live2d.py"
        path = self.root/"jobs/示例角色/r01"
        self.call(ctl, "init", path, "--target", "psd", "--source", self.image, "--brief", "请检查发片")
        ledger = sha(path/"job.json")
        r = json.loads(self.call(ctl,"guide","--resume","--json"))
        self.assertEqual((r["job"],r["brief"],r["stage"]), (str(path),"请检查发片","matte"))
        self.assertEqual(ledger, sha(path/"job.json"))
        self.image.write_bytes(b"changed")
        self.assertIn("Source changed", self.call(ctl,"guide","--resume",ok=False))

    def test_resume_lists_versions_and_never_selects_by_mtime(self):
        ctl = MODULE/"scripts/live2d.py"
        for name in ("r02", "r01"):
            self.call(ctl, "init", self.job.parent/name, "--target", "psd", "--source", self.image, "--brief", name)
        r = json.loads(self.call(ctl,"guide","--resume", self.job.parent,"--json"))
        self.assertEqual({Path(row["job"]).name for row in r["candidates"]}, {"r01", "r02"})
        self.assertNotIn("action", r)
        self.assertNotIn("environment", r)
        self.assertIn("单独使用", self.call(ctl, "guide", "--resume", "--begin", ok=False))
        (self.job/"job.json").write_text("{}", encoding="utf8")
        r = json.loads(self.call(ctl,"guide","--resume", self.job.parent,"--json"))
        self.assertTrue(r["issues"])
        self.assertEqual(len(r["candidates"]), 1)

    def test_psd_install_and_guide_never_ask_for_sdk_or_teacher(self):
        result = self.call(MODULE/"install.py", "--install", "--target", "psd")
        self.assertNotIn("live2d.com/", result)
        self.assertNotIn("610 MB", result)
        self.assertNotIn("imageio_ffmpeg", requirements("psd"))
        self.assertNotIn("psd_tools", requirements("video"))
        path = self.home/"skills/live2d"
        self.assertTrue((path/"references/start.md").is_file())
        out = json.loads(self.call(path/"scripts/live2d.py", "guide", "--target", "psd", "--json"))
        self.assertEqual(out["missing_now"], ["EasyVtuberLive2D"])
        self.assertNotIn("teacher", out["environment"])
        self.assertNotIn("CUBISM_CORE", out["environment"]["checks"])

    def test_guide_inspects_then_starts_and_resumes_without_overwriting(self):
        script = MODULE/"scripts/live2d.py"
        args = ["guide", "--source", self.image, "--target", "psd", "--json"]
        data = json.loads(self.call(script, *args))
        self.assertEqual(data["stage"], "matte")
        self.assertFalse(self.job.exists())
        args.extend(["--begin", "--job", self.job, "--brief", "只拆分，不改比例"])
        result = json.loads(self.call(script, *args))
        self.assertEqual(result["canvas"], [32,48])
        self.assertEqual(result["action"], "matte")
        ledger = sha(self.job/"job.json")
        self.call(script, *args, ok=False)
        self.assertEqual(ledger, sha(self.job/"job.json"))
        self.assertEqual(json.loads(self.call(script, "guide", "--job", self.job, "--json"))["brief"], result["brief"])
        self.image.write_bytes(b"changed")
        self.assertIn("Source changed", self.call(script, "guide", "--job", self.job, ok=False))

    def test_model_zip_to_job_omits_unreferenced_data_and_scripts(self):
        source = self.package()
        old = sha(source)
        script = MODULE/"scripts/live2d.py"
        out = json.loads(self.call(script,"guide","--source",source,"--begin","--job",self.job,
                                   "--brief","用这个角色做实际演示","--json"))
        self.assertEqual((out["target"],out["action"]), ("video","inspect"))
        stored = load(self.job/"job.json")["source"]
        self.assertEqual(stored["archive"]["sha256"], old)
        self.assertEqual(old, sha(source))
        self.assertEqual(set(stored["resources"]), {"a.model3.json","a.moc3","atlas/一.png"})
        self.assertFalse((self.job/"input/extra.png").exists())
        self.assertFalse((self.job/"input/tool.py").exists())
        self.assertEqual(identify(self.job/"input")[0].name, "a.model3.json")
        self.assertNotIn("teacher", out["environment"])
        self.call(script,"review",self.job,"model_input","--note","仅有文件","--files",source,ok=False)

    def test_existing_psd_inventory_preserves_original_and_stops_at_requested_scope(self):
        from psd_tools import PSDImage
        src = self.root / "角色.psd"
        with Image.open(self.image) as im:
            PSDImage.frompil(im).save(src)
        before = sha(src)
        script = MODULE / "scripts/live2d.py"
        out = json.loads(self.call(script, "guide", "--target", "psd", "--source", src, "--begin",
                                   "--job", self.job, "--brief", "只核对现有分层", "--json"))
        self.assertEqual(out["stages"], ["split"])
        self.assertEqual(out["action"], "inventory")
        self.assertNotIn("teacher", out["environment"])
        self.call(script, "step", self.job, "inventory", "--execute")
        inv = load(self.job / "raw/inventory.json")
        self.assertEqual(inv["canvas"], [32,48])
        self.assertFalse(inv["can_stage"])
        self.assertIn("manifest", inv["missing"])
        self.assertIn("待补", self.call(script, "guide", "--job", self.job))
        self.call(script, "step", self.job, "adopt", "--execute", ok=False)
        self.assertFalse((self.job/"p1").exists())
        self.assertEqual(before, sha(src))
        self.assertEqual(before, sha(self.job/"raw/avatar.psd"))

    def test_guide_rejects_different_target_in_existing_job(self):
        script = MODULE / "scripts/live2d.py"
        self.call(script, "init", self.job, "--target", "psd", "--source", self.image, "--brief", "保留原图")
        expected = sha(self.job / "job.json")
        self.assertIn("新建版本", self.call(script,"guide","--job",self.job,"--target","video",ok=False))
        self.assertEqual(expected, sha(self.job / "job.json"))

    def test_archive_escape_collision_and_ambiguity_do_not_publish_a_job(self):
        for entry in ("../bad.png", "role/A.moc3", r"role\..\bad.exe", "role/another.model3.json"):
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                import_zip(self.package(entry), self.job)
            self.assertFalse(self.job.exists())
        self.assertFalse((self.root/"bad.png").exists())

    def test_unknown_or_incomplete_asset_gets_recovery_instructions(self):
        p = self.root/"test.moc3"
        p.write_bytes(b"MOC3")
        with self.assertRaisesRegex(ValueError,"贴图"):
            identify(p)
        with self.assertRaisesRegex(ValueError,"完整目录"):
            identify(self.root)

    def test_later_dependencies_do_not_block_layer_review(self):
        report = dict(checks={"EasyVtuberLive2D": "trusted", "THA4_source":False,
                              "CUBISM_CORE":False, "live":False}, missing_scripts=[])
        self.assertEqual(readiness(report,"split")["missing_now"], [])
        self.assertIn("THA4 源码", readiness(report,"build")["missing_now"])
        self.assertIn("live", readiness(report,"movie")["missing_now"])

    def test_resume_after_render_verify_pack_and_replay(self):
        job, j = self.job, {"target":"video"}
        save(job/"performance.json", {})
        self.assertEqual(current_step(job,j,"movie")[1], "perform")
        save(job/"perform01/shot/samples.json", [{},{}])
        self.assertIn("0/2", current_step(job,j,"movie")[0])
        save(job/"perform01/shot/report.json", {})
        self.assertEqual(current_step(job,j,"movie")[1], "verify")
        save(job/"perform01/proof/performance.json", {})
        self.assertEqual(current_step(job,j,"movie")[1], "deliver")
        save(job/"delivery/delivery.json", {})
        self.assertEqual(current_step(job,j,"movie")[1], "replay")
        save(job/"delivery/replay.json", {})
        self.assertIsNone(current_step(job,j,"movie")[1])

    def test_failed_audit_points_to_face_repair_without_reinstalling(self):
        failure = dict(hard_failures=[],soft_blocking=["nonmonotonic_mouth","tha4_teacher_mismatch"],vts_sim_passed=True)
        save(self.job/"build/result.json", {"variants":{"avatar":failure}})
        message, action = current_step(self.job,{"target":"full"},"build")
        self.assertIsNone(action)
        self.assertIn("唇线", message)
        self.assertIn("相同姿态", message)

    def test_missing_drawable_or_parameter_fails_before_production(self):
        plan = load(MODULE/"examples/performance.json")
        params = {s for ids in plan["groups"].values() for s in ids}
        art = {s for p in plan["probes"] for s in [p["target"], *p["fixed"]]}
        validate_plan(plan, params, art)
        with self.assertRaisesRegex(ValueError, "模型没有的参数"):
            validate_plan(plan, set(), art)
        with self.assertRaisesRegex(ValueError, "不存在的网格"):
            validate_plan(plan, params, set())

    def test_replay_requires_all_peaks_and_unchanged_files(self):
        job = self.job
        job.mkdir(parents=True)
        zip_path = job/"VTS-with-idle.zip"
        zip_path.write_bytes(b"zip")
        movie = job/"performance.mp4"
        movie.write_bytes(b"movie")
        record = dict(archive_sha256=sha(zip_path), motion_sha256="x", movie_sha256=sha(movie),
                      visual_review="inspected", visual_review_required=False, decoded_frames=12,
                      checks=[dict(lo=1,hi=6),dict(lo=6,hi=9)])
        save(job/"delivery.json",record)
        self.assertEqual(replay_indices(record),[0,1,6,9,11])
        results = {str(i):dict(rendered="source",reopened="source") for i in [0,1,6,9,11]}
        def write():
            save(job/"replay.json",dict(delivery_sha256=sha(job/"delivery.json"), archive_sha256=sha(zip_path),
                                        motion_sha256="x",frames=results))
        write()
        checked_replay(job)
        results["1"]["reopened"] = "different"
        write()
        with self.assertRaises(ValueError):
            checked_replay(job)
        del results["1"]
        write()
        with self.assertRaises(ValueError):
            checked_replay(job)
        movie.write_bytes(b"stale")
        with self.assertRaises(ValueError):
            checked_replay(job)
