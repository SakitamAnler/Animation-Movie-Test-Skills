"""Independent test of deformers. Core integration runs only with local tool paths set."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from gestures import extend_compiler, transform, validate
from common import load, save
from motion3_source import evaluator, replay_scene, track_report
from performance import make_checks
from live2d import verify_performance


class MotionTests(unittest.TestCase):
    def test_face_only_cannot_replace_hand_performance(self):
        plan = load(ROOT/"examples/performance.json")
        face = load(ROOT/"examples/face-only.json")
        with self.assertRaisesRegex(ValueError, "absent or static"):
            make_checks(plan, [{k:v for k in face["keys"]} for v in [0,1]], {})
        keys = {k:0 for k in load(ROOT/"examples/full-scene.json")["keys"]}
        frames = [keys, {k:1 for k in keys}]
        cases, poses = make_checks(plan,frames,{})
        self.assertEqual(len(cases),10)
        self.assertEqual(len(poses),20)
        plan["probes"].pop(2)
        with self.assertRaisesRegex(ValueError,"Missing independent"):
            make_checks(plan,frames,{})

    def test_unsigned_video_cannot_close_the_full_job(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            save(root/"delivery.json",dict(visual_review_required=True))
            with self.assertRaisesRegex(ValueError,"visual review"):
                verify_performance(root,{},root)

    def test_linear_stepped_inverse_and_cubic(self):
        fn = evaluator([0.,0., 0,1.,1., 2,2.,2., 3,3.,3., 1,3.3,3.2,3.7,3.8,4,4])
        self.assertEqual([fn(x) for x in [0,.4,1.5,2,2.5,3,4]], [0,.4,1.,2.,3.,3.,4.])
        self.assertAlmostEqual(fn(3.5), 3.5)
        with self.assertRaises(ValueError):
            evaluator([0.,0.,1,1,1])

    def test_load_exact_idle_and_block_static_hands(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            report = {"vts": ["A.vtube.json"]}
            save(root / "A.vtube.json", {"FileReferences": {"IdleAnimation": "hands.motion3.json"},
                                          "PhysicsSettings": {"Use": True, "PhysicsStrength":72}})
            save(root / "hands.motion3.json", {"Version": 3, "Meta": {"Duration": 1, "CurveCount":1},
                 "Curves": [{"Target":"Parameter","Id":"Wrist","Segments":[0,0,0,1,1]}]})
            scene = replay_scene(root / "A.model3.json", report, None, 60, [1080, 1080])
            self.assertEqual(set(scene["keys"]), {"Wrist"})
            self.assertEqual(scene["physics_strength"], 72)
            with self.assertRaises(ValueError):
                track_report([{"Wrist":0},{"Wrist":0}], {}, ["Wrist"])
            with self.assertRaises(ValueError):
                track_report([{"Angle":1},{"Angle":2}], {}, ["Wrist"])

    def test_root_pin(self):
        chain = [{"id":"A","pivot":[0,0],"shift":[25,0],"ramp":[[0,0],[0,100]]}]
        m = transform([[0,0],[0,100]], chain, {"A":1})
        np.testing.assert_array_equal(m, [[0,0],[25,100]])

    def test_reject_unbound(self):
        with self.assertRaises(ValueError):
            validate(dict(canvas=[100,100],controls={"ParamA":[0,1],"ParamB":[0,1]},
                          layers={"test":[dict(id="ParamA",pivot=[1,0],degrees=4)]}))


@unittest.skipUnless(os.getenv("CUBISM_CORE") and os.getenv("EASYVTUBER_ROOT"), "needs local Easy and official Core")
class RealBuilder(unittest.TestCase):
    def test_write_and_read_gesture_mesh(self):
        root = Path(os.environ["EASYVTUBER_ROOT"]) / "scripts"
        sys.path.insert(0, str(root))
        self.addCleanup(sys.path.remove, str(root))
        import p3_compiler as mod
        cfg = dict(canvas=[256,256],controls={"ParamWrist":[0,.5,1],"ParamPoint":[0,1]},
                   layers={"Finger":[dict(id="ParamPoint",pivot=[95,90],degrees=8),
                                     dict(id="ParamWrist",pivot=[90,130],degrees=-14)]})
        with tempfile.TemporaryDirectory() as folder, patch.multiple(mod, **{
                k:getattr(mod,k) for k in ("MocBuilder","grid_mesh","to_uv","ALL_MODEL_PARAMS")}):
            out = Path(folder)
            extend_compiler(mod, cfg, out)
            b = mod.MocBuilder(256,256)
            b.add_part("Root")
            for key, values in cfg["controls"].items():
                b.add_param(key, min(values), max(values), 0)
            box = [0,0,256,256]
            rect = mod.rect_grid(box,4,4).reshape(-1,2)
            b.add_warp("Parent","Root",None,4,4,[],[b.px_to_unit(rect)])
            for i, name in enumerate(["Finger","Collar"]):
                layer = dict(name=name,x0=80,y0=64,rgba=np.full((52,20,4),255,np.uint8))
                v,tri,tex = mod.grid_mesh(layer,(0,0,0,76,60,28,60),8,page_size=256)
                uv = mod.to_uv(v,box)
                b.add_mesh("Mesh"+str(i),"Root","Parent",0,tex,tri,[],[uv],opacities=None,masks=[])
            (out/"test.moc3").write_bytes(b.build())
            save(out/"poses.json",[{},{"ParamWrist":1},{"ParamPoint":1}])
            subprocess.run(["node",root/"core_dump.cjs",out/"test.moc3",out/"poses.json",out/"core.json"],
                           capture_output=True, check=True)
            d = load(out/"core.json")
            self.assertEqual(d["info"]["consistency"],1)
            for i in [1,2]:
                for k in [0,1]:
                    points = np.array(d["frames"][i]["dr"][k]["pos"])
                    base = np.array(d["frames"][0]["dr"][k]["pos"])
                    movement = abs(points-base).max()*256
                    if k == 0:
                        self.assertGreater(movement, 1)
                    else:
                        self.assertLess(movement, .01)
