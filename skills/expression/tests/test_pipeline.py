"""Opt-in offline fixtures. No personal art or network access."""
from argparse import Namespace
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from runtime import read, save, settings
from project import PARTS, result, sha


@unittest.skipUnless(os.environ.get("EXPRESSION_TEST_ART") == "1", "set EXPRESSION_TEST_ART=1 with static dependencies")
class PipelineTests(unittest.TestCase):
    def setUp(self):
        from PIL import Image
        from assembly import layers

        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.home = h = Path(work.name)
        self.cfg = settings()
        base = Image.new("RGBA", (128, 128))
        base.paste((230, 220, 212, 255), (12, 12, 116, 116))
        base.save(h / "base.png")
        entries = {"base": {"file": "base.png"}}
        for key, x, y, width, height in [
            ("bl", 78, 30, 18, 3), ("br", 32, 30, 18, 3), ("el", 78, 45, 17, 13),
            ("er", 32, 45, 17, 13), ("lip", 55, 88, 18, 2), ("shutl", 78, 55, 17, 2),
            ("shutr", 32, 55, 17, 2), ("open", 55, 86, 18, 12), ("tired", 78, 50, 17, 7),
        ]:
            Image.new("RGBA", (width, height), (55, 60, 88, 255)).save(h / (key+".png"))
            entries[key] = {"file": key+".png", "x": x, "y": y}
        self.mapping = {"size": [128, 128], "crop": [4, 4, 120, 120], "files": entries, "base": "base",
                        "poses": {"smile": self.pose(), "blink": self.pose("shutl", "shutr"),
                                  "speak": self.pose(mouth="open")}}
        save(h / "map.json", self.mapping)
        layers(Namespace(map=h / "map.json", previous=None, out=h / "v1"), self.cfg)

    @staticmethod
    def pose(left="el", right="er", mouth="lip"):
        return {"parts": dict(zip(PARTS, ["bl", "br", left, right, mouth]))}

    def test_append_compare_choose(self):
        from PIL import Image
        from assembly import layers, compare, choose

        h = self.home
        first = result(h / "v1")
        self.assertEqual(len(first["layers"]), 8)
        self.mapping["poses"] = {"sleepy": self.pose(left="tired")}
        save(h / "more.json", self.mapping)
        layers(Namespace(map=h / "more.json", previous=h / "v1", out=h / "v2"), self.cfg)
        before = result(h / "v2")
        for key, pose in first["poses"].items():
            self.assertEqual(before["poses"][key], pose)
        options = []
        for i in range(2):
            patch = Image.new("RGBA", (32, 24))
            patch.paste((105, 41, 53, 255), (9, 8, 25, 10+i*3))
            options.append(h / f"option{i}.png")
            patch.save(options[-1])
        compare(Namespace(source=h / "v2", pose="sleepy", box=[48, 80, 32, 24],
                          options=options, out=h / "study"))
        self.assertEqual(result(h / "v2"), before)
        args = Namespace(source=h / "v2", study=h / "study", out=h / "v3", letter="A")
        choose(args, self.cfg)
        after = result(h / "v3")
        self.assertEqual(sha(h / "v3/preview/sleepy.png"), sha(h / "study/A.png"))
        self.assertEqual(after["poses"]["sleepy"]["approved_mouth"]["letter"], "A")
        for key in first["poses"]:
            self.assertEqual(after["poses"][key], before["poses"][key])
        args.out = h / "bad"
        (h / "study/ink-A.png").write_bytes(options[1].read_bytes())
        with self.assertRaises(ValueError):
            choose(args, self.cfg)
        self.assertFalse(args.out.exists())

    @unittest.skipUnless(os.environ.get("EXPRESSION_TEST_MODEL") == "1", "requires Easy and official Core")
    def test_face_model(self):
        from model import build, TRACK

        h = self.home
        save(h / "move.json", {"name": "Fixture", "angle": 0, "blink": "blink", "speak": "speak"})
        build(Namespace(source=h / "v1", motion=h / "move.json", out=h / "model"), self.cfg)
        self.assertTrue(read(h / "model/qa/core.json")["consistency"])
        folder = h / "model/VTubeStudio/Fixture"
        for preset in folder.glob("*.exp3.json"):
            params = {p["Id"] for p in read(preset)["Parameters"]}
            self.assertFalse(params.intersection(TRACK.values()))


if __name__ == "__main__":
    unittest.main()
