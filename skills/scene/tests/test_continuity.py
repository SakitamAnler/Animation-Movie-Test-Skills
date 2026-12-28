"""Regression coverage for structural connections, not a preferred number of layers."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import scene
import continuity as c
from measure import measure

def example():
    p={"id":"curve","canvas":[1280,720],"layers":[
        {"id":"sky","plane":[1]}, {"id":"village","plane":[12],"motionGroup":"land"},
        {"id":"road","plane":[12],"motionGroup":"land"},
        {"id":"track","plane":[12],"parent":"road","motionGroup":"land"},
        {"id":"leaf","plane":[47],"effect":"leaves"}],
        "joins":[{"id":"turn","layers":["track","village","road"],"points":[[621,330],[529,411],[744,500]]}]}
    plan={"scene":"curve","amplitude":1.9,"plates":[
        {"name":l["id"],"key":l["id"],"layers":[l["id"]],"distance":d}
        for l,d in zip(p["layers"],[5.8,1.12,1.12,1.12,.56])]}
    bind={"scene":"s1","plates":{g["key"]:"live-"+g["key"] for g in plan["plates"]}}
    actual={"scenes":[{"id":"s1","layers":[{"id":"live-"+g["key"],"distance":g["distance"]} for g in plan["plates"]]}]}
    return p,plan,actual,bind


class Connections(unittest.TestCase):
    def setUp(self):
        self.p,self.plan,self.actual,self.bind=example()

    def report(self,**kw):
        return c.audit(self.p,scene.valid_id,self.plan,self.actual,self.bind,width=720,**kw)

    def test_fixed_and_independent(self):
        r=self.report(strict=True)
        self.assertEqual(r["locks"],[["road","track","village"]])
        self.assertEqual(r["errors"],[])
        self.assertEqual(r["runtime"][0]["estimatedSweepPx"],0)

    def test_one_landscape_is_valid_without_a_fake_foreground(self):
        self.p["layers"]=self.p["layers"][:1]
        self.p["joins"]=[]
        self.plan["plates"]=self.plan["plates"][:1]
        self.plan["amplitude"]=0
        r=c.audit(self.p,scene.valid_id,self.plan,strict=True)
        self.assertEqual((r["errors"],r["locks"]),([],[]))
        self.plan["plates"]=[]
        with self.assertRaisesRegex(ValueError,"底片"):
            c.audit(self.p,scene.valid_id,self.plan)

    def test_engine_mismatch_despite_valid_export(self):
        self.actual["scenes"][0]["layers"][1]["distance"]=3.15
        r=self.report()
        self.assertEqual(r["plan"][0]["estimatedSweepPx"],0)
        self.assertAlmostEqual(r["runtime"][0]["estimatedSweepPx"],15.74,places=2)
        self.assertIn("village",r["errors"][0])

    def test_wrong_scene_or_ambiguous_id(self):
        self.bind["plates"]["track"]="live-road"
        with self.assertRaisesRegex(ValueError,"逐一"):
            self.report()
        self.bind["scene"]="unrelated"
        with self.assertRaisesRegex(ValueError,"目标场景"):
            self.report()

    def test_independent_wind_on_structural_cut(self):
        self.p["layers"][1]["effect"]="leaves"
        with self.assertRaisesRegex(ValueError,"独立形变"):
            self.report()

    def test_different_pin_despite_matching_plane(self):
        self.p["layers"][1]["pins"]=[[0,12],[500,25],[1280,12]]
        with self.assertRaisesRegex(ValueError,"锚点"):
            self.report()

    def test_pin_interior_mismatch(self):
        self.p["layers"][1].pop("motionGroup")
        self.p["layers"][1].update(pins=[[0,12],[525,38],[1280,12]],parent="road",follow=True)
        self.p["joins"][0]["points"]=[[0,300],[1280,350]]
        with self.assertRaisesRegex(ValueError,"525"):
            self.report()

    def test_equal_depth_without_a_shared_control(self):
        self.p["layers"][1].pop("motionGroup")
        with self.assertRaisesRegex(ValueError,"滑杆"):
            self.report()

    def test_malformed_join(self):
        seam=self.p["joins"][0]
        for key,val in [("layers",["track","bad"]),("points",[[1,1],[1,1]]),("points",[[0,0],[0,float("nan")]]),("radius",True)]:
            with self.subTest(key=key):
                self.p["joins"]=[{**seam,key:val}]
                with self.assertRaises(ValueError):
                    self.report()

    def test_free_motion_needs_review(self):
        layer=self.p["layers"][-1]
        layer["parent"]="road"
        self.assertTrue(self.report(strict=True)["errors"])
        layer["motionReason"]="Detached from paving, only foliage above the wall."
        self.assertEqual(self.report(strict=True)["errors"],[])

    def test_missing_member_of_full_scene(self):
        self.p["layers"].pop(1)
        with self.assertRaisesRegex(ValueError,"已知图层"):
            self.report()

    def test_runtime_reordering_and_local_warp(self):
        layers=self.actual["scenes"][0]["layers"]
        layers[1],layers[2]=layers[2],layers[1]
        layers[2]["depthMap"]="slope"
        self.assertEqual(len(self.report()["errors"]),2)

    def test_bend_uses_distinct_groups_at_equal_distance(self):
        ex=ROOT/'examples'/'bend'
        _,p,_=scene.parse(ex)
        r=c.audit(p,scene.valid_id,scene.read(ex/'layout.json'),strict=True)
        self.assertFalse(r["errors"])
        self.assertIn(["post","rail","road"],r["locks"])
        self.assertIn(["flowers","house","stone"],r["locks"])
        self.assertEqual(len(r["joins"]),3)


@unittest.skipUnless(os.getenv('SCENE_TEST_RENDER')=='1','Requires local Node packages')
class Export(unittest.TestCase):
    def node(self,script):
        r=subprocess.run(['node','-e',script,ROOT/'scripts'],input=json.dumps(example()).encode(),capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr.decode(errors='replace'))

    def test_single_environment_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            orig=ROOT/'examples/bend'
            ref=scene.read(orig/'project.json')
            sky=ref['layers'][0]
            source=orig/sky['file']
            (d/'sky.png').write_bytes(source.read_bytes())
            ref={k:v for k,v in ref.items() if k in ('id','canvas','title','schema')}
            ref['layers']=[dict(id='sky',file='sky.png',plane=[0],group='空镜',name='整景')]
            (d/'project.json').write_text(json.dumps(ref),encoding='utf-8')
            plan=dict(scene=ref['id'],amplitude=0,plates=[dict(key='sky',name='整景',distance=1,layers=['sky'])])
            (d/'plan.json').write_text(json.dumps(plan),encoding='utf-8')
            scene.preview([d],d/'source.html')
            r=subprocess.run([sys.executable,ROOT/'scripts/scene.py','planes',d,d/'plan.json','--out',d/'one'],capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr+r.stdout)
            m=scene.read(d/'one/manifest.json')
            self.assertEqual(len(m['plates']),1)
            self.assertEqual(m['suggestedBlockFields']['mouseParallaxEnabled'],'false')
            scene.align([d/'one'],d/'align.html')
            self.assertIn('01-sky.webp',(d/'align.html').read_text(encoding='utf-8'))

    def test_collapse_and_preserve(self):
        self.node("""const {compact,layout}=require(process.argv[1]+'/planes.cjs'), a=require('node:assert/strict')
const [p,plan]=JSON.parse(require('node:fs').readFileSync(0,'utf8'))
const result=compact(p,plan)
a.equal(result.plates.length,3)
a.deepEqual(result.plates[1].layers,['village','road','track'])
a.equal(plan.plates.length,5)
plan.plates[2].keepSeparate=true
a.equal(compact(p,plan).plates.length,5)
delete plan.plates[2].keepSeparate
p.peel=['road']
a.equal(compact(p,plan).plates.length,5)
plan.plates[1].distance=3.15
a.throws(()=>layout(p,plan),/同距/)""")

    def test_real_support_and_original_patch(self):
        self.node("""const {support,protect}=require(process.argv[1]+'/continuity.cjs'),a=require('node:assert/strict')
const [p]=JSON.parse(require('node:fs').readFileSync(0,'utf8'))
p.joins[0].radius=2
const l={...p.layers[1],rect:[499,265,450,340]}
a.throws(()=>support(p,l,()=>()=>0),/有效像素/)
a.equal(support(p,l,()=>()=>255).length,3)
const root=require('node:path').resolve(process.argv[1],'../examples/bend')
p.protectedRegions=[{id:'curve',source:'reference.png',rect:[20,30,12,20]}]
const ctx={getImageData:()=>({data:new Uint8Array(12*20*4)})}
a.rejects(protect(p,root,ctx),/保护区/).catch(e=>{console.error(e);process.exitCode=1})""")

    def test_non_matching_amplitude_cannot_tear_a_group(self):
        self.node("""const fs=require('node:fs'),vm=require('node:vm'),a=require('node:assert/strict')
const [p]=JSON.parse(fs.readFileSync(0,'utf8')),window={}
vm.runInNewContext(fs.readFileSync(process.argv[1]+'/../assets/stage.js','utf8'),{window})
const S=window.Scenery
const travel={village:.8,track:.1,road:1,leaf:.7}
a.deepEqual(p.layers.map(l=>S.amplitude(l,p,travel)),[1,.8,.8,.8,.7])
a.equal(S.enable(p.layers[2],p,{village:false}),true)
a.equal(S.enable(p.layers[3],p,{road:false}),false)""")


@unittest.skipUnless(importlib.util.find_spec("cv2") and importlib.util.find_spec("numpy"),'Optional match dependencies')
class Captures(unittest.TestCase):
    def test_static_or_shifted(self):
        # Synthetic measurement arrays only, unrelated to any art asset.
        import cv2
        import numpy as np
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            image=np.random.default_rng(9).integers(0,255,(100,240),dtype=np.uint8)
            def write(name,a):
                (root/name).write_bytes(cv2.imencode('.png',a)[1].tobytes())
            write('a.png',image)
            spec=dict(frames=['a.png','b.png'],search=[24,5],groups=[
                dict(id="road",regions=dict(a=[30,35,24,28],b=[80,42,28,20])),
                dict(id="sea",control=True,regions=dict(c=[160,22,28,24]))])
            write('b.png',image)
            self.assertTrue(measure(root,spec)["errors"])
            other=np.roll(image,14,axis=1)
            write('b.png',other)
            self.assertTrue(measure(root,spec)["errors"])
            other[:,138:]=np.roll(image,4,axis=1)[:,138:]
            write('b.png',other)
            self.assertFalse(measure(root,spec)["errors"])
            other[:,70:125]=np.roll(image,9,axis=1)[:,70:125]
            write('b.png',other)
            self.assertTrue(measure(root,spec)["errors"])
