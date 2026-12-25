"""Offline checks for project boundaries and an opt-in end-to-end smoke test."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import flashcard as fc

IMAGE = ROOT / "examples/orbit.png"
CONFIG = ROOT / "examples/orbit.json"


class Jobs(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.job = self.root / "星环 v1"

    def test_revision_is_independent_and_keeps_source(self):
        fc.create(self.job, IMAGE, config=CONFIG)
        patch = self.root / "调整.json"
        patch.write_text('{"lighting_preset":"soft_pastel"}')
        new = self.root / "v2"
        fc.create(new, previous=self.job, config=patch, title="新版")
        options = fc.read(new / fc.CONFIG)
        self.assertEqual(options["title"], "新版")
        self.assertEqual(options["lighting_preset"], "soft_pastel")
        self.assertEqual(options["seed"], fc.read(CONFIG)["seed"])
        self.assertEqual(fc.read(self.job / fc.CONFIG)["title"], fc.read(CONFIG)["title"])
        (new / fc.RAW / "mid.png").write_bytes(b"changed")
        self.assertEqual((self.job / fc.RAW / "mid.png").read_bytes(), IMAGE.read_bytes())

    def test_existing_job_is_never_replaced(self):
        fc.create(self.job, IMAGE, title="keep")
        with self.assertRaises(FileExistsError):
            fc.create(self.job, IMAGE, title="lost")
        self.assertEqual(fc.read(self.job / fc.CONFIG)["title"], "keep")

    def test_missing_layer_does_not_claim_job(self):
        with self.assertRaises(ValueError):
            fc.create(self.job, IMAGE, bg=self.root / "missing.jpg")
        self.assertFalse(self.job.exists())

    def test_back_enables_flip(self):
        fc.create(self.job, IMAGE, back=IMAGE)
        self.assertEqual(fc.read(self.job / fc.CONFIG)["scene_tier"], "legendary")
        self.assertTrue((self.job / fc.RAW / "back.png").is_file())

    def test_changed_art_and_settings_invalidate_preview(self):
        fc.create(self.job, IMAGE)
        with self.assertRaises(ValueError):
            fc.require_preview(self.job)
        preview = self.job / fc.PREVIEW
        preview.parent.mkdir()
        preview.write_bytes(b"preview")
        (preview.parent / "scene_meta.json").write_text("{}")
        (self.job / fc.STAMP).write_text(fc.fingerprint(self.job))
        fc.require_preview(self.job)
        for name in [fc.CONFIG, "01_raw_layers/mid.png", fc.PREVIEW]:
            path = self.job / name
            saved = path.read_bytes()
            path.write_bytes(saved + b" ")
            with self.assertRaises(ValueError):
                fc.require_preview(self.job)
            path.write_bytes(saved)

    @unittest.skipUnless(os.getenv("FLASHCARD_INTEGRATION") == "1", "requires configured renderer")
    def test_real_preview_and_offline_page(self):
        cli = [sys.executable, ROOT / "scripts/flashcard.py"]
        subprocess.run([*cli, "preview", self.job, "--image", IMAGE, "--config", CONFIG], check=True)
        self.assertGreater((self.job / fc.PREVIEW).stat().st_size, 10000)
        meta = fc.read(self.job / "03_processed/scene_meta.json")
        self.assertEqual(meta["scene_tier"], "legendary")
        self.assertFalse(meta["asset_lint"]["warnings"])
        cmd = [*cli, "export", self.job, "--html-only"]
        subprocess.run(cmd, check=True)
        page = self.job / "output/holographic_card.html"
        data = page.read_text(encoding="utf-8")
        self.assertIn("webgl2", data)
        self.assertIn("MIT License", data)
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        self.assertEqual(page.read_text(encoding="utf-8"), data)


if __name__ == "__main__":
    unittest.main()
