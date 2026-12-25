"""Exercise first-run help and SDK configuration in a clean, disposable Codex home."""
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1]
URL = "https://www.live2d.com/zh-CHS/sdk/download/web/"


class SdkOnboarding(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.env = dict(os.environ, CODEX_HOME=str(self.home), PYTHONUTF8="1")
        for name in ("CUBISM_CORE", "THA4_ROOT", "EASYVTUBER_ROOT", "LIVE_SKILL_ROOT",
                     "LIVE2D_DEVICE", "LIVE2D_THA4_WEIGHTS", "COMFY_PYTHON"):
            self.env.pop(name, None)
        self.skill = self.home / "skills/live2d"
        self.cfg = self.home / "live2d-runtime/local.json"
        self.sdk = self.home / "Web SDK 测试"
        self.js = self.sdk / "Core/live2dcubismcore.min.js"
        self.js.parent.mkdir(parents=True)
        self.js.write_text("// Test path only", encoding="utf-8")

    def call(self, script, *args, status=0):
        p = subprocess.run([sys.executable, "-B", script, *args], env=self.env, cwd=self.home,
                           text=True, encoding="utf-8", capture_output=True)
        self.assertEqual(p.returncode, status, p.stderr)
        return p.stdout + p.stderr

    def doctor(self, target):
        # Other optional tools are intentionally absent.
        return json.loads(self.call(self.skill / "scripts/live2d.py", "doctor", "--target", target, status=2))

    def test_first_use_then_configure_without_reinstall(self):
        self.assertIn(URL, self.call(MODULE / "install.py", "--install"))
        self.assertIn(URL, str(self.doctor("video")["CUBISM_CORE_help"]))
        self.assertNotIn("CUBISM_CORE_help", self.doctor("psd"))
        old = json.loads(self.cfg.read_text(encoding="utf-8"))
        for path in (self.sdk, self.js.parent, self.js):
            self.call(self.skill / "install.py", "--configure-core", path)
            self.assertEqual(json.loads(self.cfg.read_text(encoding="utf-8")),
                             dict(old, CUBISM_CORE=str(self.js)))
        result = self.doctor("video")
        self.assertTrue(result["checks"]["CUBISM_CORE"])
        self.assertNotIn("CUBISM_CORE_help", result)

    def test_project_install_keeps_config_outside_the_project(self):
        root = self.home / "作品 空间"
        project = root / ".agents/skills/live2d"
        shutil.copytree(MODULE, project, ignore=shutil.ignore_patterns("__pycache__", ".git"))
        before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
        self.call(project / "install.py", "--configure-core", self.sdk)
        message = self.call(project / "install.py", "--configure", "--target", "video")
        self.assertIn(str(project / "scripts/live2d.py"), message)
        self.assertEqual(json.loads(self.cfg.read_text(encoding="utf-8"))["CUBISM_CORE"], str(self.js))
        self.assertFalse(self.skill.exists())
        self.assertEqual(before, {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()})
        # A project cannot redirect the configured SDK through an adjacent local.json.
        fake = root / ".agents/live2d-runtime/local.json"
        fake.parent.mkdir()
        fake.write_text('{"CUBISM_CORE": "no-such-file"}', encoding="utf-8")
        self.skill = project
        self.env["CUBISM_CORE"] = ""
        self.assertTrue(self.doctor("video")["checks"]["CUBISM_CORE"])
        self.env["CUBISM_CORE"] = str(self.home / "explicit-missing.js")
        self.assertFalse(self.doctor("video")["checks"]["CUBISM_CORE"])
        self.env.pop("CUBISM_CORE")
        self.cfg.unlink()
        self.assertFalse(self.doctor("video")["checks"]["CUBISM_CORE"])

    def test_collection_checkout_is_not_an_installed_project(self):
        checkout = self.home / "repo/skills/live2d"
        shutil.copytree(MODULE, checkout, ignore=shutil.ignore_patterns("__pycache__", ".git"))
        output = self.call(checkout / "install.py", "--configure", status=1)
        self.assertIn("请先安装", output)
        self.assertFalse(self.cfg.exists())

    def test_bad_path_preserves_previous_settings(self):
        self.assertNotIn(URL, self.call(MODULE / "install.py", "--install", "--core", self.sdk))
        before = self.cfg.read_bytes()
        archive = self.home / "SDK.zip"
        archive.touch()
        error = self.call(MODULE / "install.py", "--configure-core", archive, status=1)
        self.assertIn(URL, error)
        self.assertEqual(self.cfg.read_bytes(), before)
        self.js.unlink()
        self.assertIn(URL, str(self.doctor("full")["CUBISM_CORE_help"]))

    def test_render_without_core_points_to_official_download(self):
        model = self.home / "model.model3.json"
        model.write_text("{}", encoding="utf-8")
        for script, args in (("shot.py", []), ("performance.py", ["produce", "--plan", "plan.json"])):
            output = self.call(MODULE / "scripts" / script, *args, "--model", model,
                               "--out", self.home / "preview", status=1)
            self.assertIn(URL, output)
