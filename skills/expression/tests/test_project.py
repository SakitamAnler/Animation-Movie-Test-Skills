"""Offline, standard-library project and delivery checks."""
from argparse import Namespace
from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from delivery import pack
from project import box, ids, label, local, output, sha
from runtime import save


class ProjectTests(unittest.TestCase):
    def test_default_plan_does_not_create_runtime(self):
        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / "runtime"
            result = subprocess.run([sys.executable, "-B", SKILL / "install.py"], capture_output=True,
                                    text=True, env={**os.environ, "EXPRESSION_HOME": str(dest)}, check=True)
            self.assertIn("Plan only", result.stdout)
            self.assertFalse(dest.exists())

    def test_names_and_coordinates(self):
        self.assertEqual(ids(["smile", "wink_l"]), ["smile", "wink_l"])
        for bad in [["a", "a"], [], ["../a"], ["A"], ["con"], ["a.png"]]:
            with self.subTest(ids=bad), self.assertRaises(ValueError):
                ids(bad)
        with self.assertRaises(ValueError):
            label("<script>")
        self.assertEqual(box([3, 4, 5, 6], [8, 10]), (3, 4, 8, 10))
        for rect in ([0, 0, 0, 1], [-1, 1, 1, 1], [0, 0, 9, 1], [1.5, 1, 2, 3]):
            with self.assertRaises(ValueError):
                box(rect, [8, 10])

    def test_paths_and_publication(self):
        with TemporaryDirectory() as tmp:
            job = Path(tmp) / "job"
            with self.assertRaises(RuntimeError):
                with output(job) as folder:
                    (folder / "half").touch()
                    raise RuntimeError("interrupted")
            self.assertFalse(job.exists())
            with output(job) as folder:
                (folder / "done").touch()
            self.assertEqual(local(job, "done"), (job / "done").resolve())
            for path in ("../job/done", "C:/example", "missing.png"):
                with self.assertRaises(ValueError):
                    local(job, path)
            with self.assertRaises(ValueError):
                with output(job):
                    pass

    def test_delivery_excludes_private_material_and_rejects_changed_target(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            dst = root / "approved.zip"
            group = root / "VTubeStudio/Actor"
            group.mkdir(parents=True)
            save(group / "Actor.model3.json", {"FileReferences": {
                "Moc": "Actor.moc3", "Textures": ["base.png"], "Expressions": [], "Motions": {}}})
            save(group / "Actor.vtube.json", {"FileReferences": {"Model": "Actor.model3.json"}})
            for f in ("base.png", "icon.png", "Actor.moc3"):
                (group / f).write_bytes(b"fixture")
            save(root / "qa/core.json", {"model": "Actor", "consistency": True,
                                        "files": {f.name: sha(f) for f in group.iterdir()}})
            (group / "private.txt").touch()
            args = Namespace(source=root, zip=dst, replace_sha256=None)
            pack(args)
            with ZipFile(dst) as archive:
                self.assertEqual(len(archive.namelist()), 5)
                self.assertNotIn("VTubeStudio/Actor/private.txt", archive.namelist())
            args.replace_sha256 = sha(dst)
            dst.write_bytes(b"personal edits")
            with self.assertRaises(ValueError):
                pack(args)
            self.assertEqual(dst.read_bytes(), b"personal edits")


if __name__ == "__main__":
    unittest.main()
