"""A still painting is legitimate. Environmental passes must never target a performer."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import ambient
import scene
from actor_replay import partition,bounds

class Ambient(unittest.TestCase):
    def setUp(self):
        self.shot={'id':'bay','canvas':[640,360],'layers':[
            {'id':'sea','plane':[0]},{'id':'girl','effect':'actor','plane':[8]},
            {'id':'hand','parent':'girl'},{'id':'glove','requires':['hand']},
            {'id':'bridge','motionGroup':'supports'}],
            'protectedRegions':[{'id':'pier','rect':[10,95,30,20]}]}
        self.layer=dict(target='sea',type='water',amplitude=3,rect=[50,60,500,260],
                        cycles=1,power=[[0,.3],[.4,.9],[1,.3]])
        self.plan=dict(scene='bay',duration=2,fps=30,event='夕阳落到波纹上',passes=[self.layer])

    def test_static_camera_with_six_local_controls(self):
        for kind in ambient.EFFECTS:
            if kind in ('rain','splash','cloud'):
                continue
            self.layer['type']=kind
            self.assertEqual(ambient.validate(self.plan,self.shot),60)

    def test_rain_only_on_dedicated_full_plates(self):
        self.layer.update(type='rain',rect=[0,0,640,360],amplitude=0)
        with self.assertRaisesRegex(ValueError,'雨丝'):
            ambient.validate(self.plan,self.shot)
        for role in ('drizzle','shower'):
            self.shot['layers'][0]['effect']=role
            self.assertEqual(ambient.validate(self.plan,self.shot),60)
        for bad in ({'rect':[1,1,600,338]},{'amplitude':1},{'color':'#334455'}):
            plan=copy.deepcopy(self.plan)
            plan['passes'][0].update(bad)
            with self.assertRaisesRegex(ValueError,'雨丝'):
                ambient.validate(plan,self.shot)
        self.plan['passes'].append(dict(self.layer))
        with self.assertRaisesRegex(ValueError,'一条'):
            ambient.validate(self.plan,self.shot)

    def test_rain_impacts_only_illuminate_water(self):
        self.layer.update(type='splash',amplitude=0)
        with self.assertRaisesRegex(ValueError,'积水'):
            ambient.validate(self.plan,self.shot)
        self.shot['layers'][0]['effect']='ripples'
        self.assertEqual(ambient.validate(self.plan,self.shot),60)
        self.layer['amplitude']=1
        with self.assertRaisesRegex(ValueError,'积水'):
            ambient.validate(self.plan,self.shot)

    def test_cloud_has_a_separate_layer_and_a_fixed_horizon(self):
        self.layer.update(type='cloud')
        with self.assertRaisesRegex(ValueError,'cloud'):
            ambient.validate(self.plan,self.shot)
        self.shot['layers'][0]['effect']='cloud'
        self.assertEqual(ambient.validate(self.plan,self.shot),60)
        self.shot['layers'][0]['motionGroup']='cliff'
        with self.assertRaisesRegex(ValueError,'连续结构'):
            ambient.validate(self.plan,self.shot)

    def test_foliage_can_hang_from_above(self):
        self.layer.update(anchor='top')
        with self.assertRaisesRegex(ValueError,'固定端'):
            ambient.validate(self.plan,self.shot)
        self.layer.update(type='wind')
        self.assertEqual(ambient.validate(self.plan,self.shot),60)

    def test_actor_and_related_masks_protected(self):
        for layer in ('girl','hand','glove'):
            self.layer['target']=layer
            for effect in ambient.EFFECTS:
                self.layer['type']=effect
                with self.assertRaisesRegex(ValueError,'人物'):
                    ambient.validate(self.plan,self.shot)

    def test_cannot_warp_a_structural_plate(self):
        self.layer['target']='bridge'
        with self.assertRaisesRegex(ValueError,'连续结构'):
            ambient.validate(self.plan,self.shot)
        self.layer.update(target='sea',rect=[0,0,600,300])
        with self.assertRaisesRegex(ValueError,'pier'):
            ambient.validate(self.plan,self.shot)

    def test_reject_unbounded_controls(self):
        for override in [dict(cycles=2.5),dict(cycles=0),dict(power=1.2),dict(target='unknown'),
                         dict(phase=float('nan')),dict(power=[[0,0],[1,.1]]),dict(power=[[.5,0],[.1,0]]),
                         dict(rect=[-1,0,128,108]),dict(color='#aab0'),dict(amplitude=99),dict(camera={})]:
            bad=copy.deepcopy(self.plan)
            bad['passes'][0].update(override)
            with self.subTest(override=override),self.assertRaises(ValueError):
                ambient.validate(bad,self.shot)

    def test_published_sample_runs_offline(self):
        bend=ROOT/'examples/bend'
        src,p,_=scene.parse(bend)
        baked=bend/'breeze.live.json'
        spec=scene.read(baked)
        self.assertEqual(ambient.validate(spec,p,True),180)
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'loop.html'
            scene.preview([src],target,ambience=baked,screen=True,empty=True)
            self.assertNotIn(str(src.parent),target.read_text('utf-8'))
            bad=Path(tmp)/'bad.json'
            spec['projectHash']='0'*64
            bad.write_text(json.dumps(spec),'utf-8')
            with self.assertRaisesRegex(ValueError,'重新编译'):
                scene.preview([src],target,ambience=bad,screen=True)
            spec['passes'][0]['power'].pop()
            with self.assertRaisesRegex(ValueError,'不完整'):
                ambient.validate(spec,p,True)

    def test_showcase_requires_a_real_ordered_partition(self):
        bend=ROOT/'examples/bend'
        cfg=scene.read(bend/'showcase.json')
        _,shot,_=scene.parse(bend)
        self.assertEqual(len(scene.showcase_info(bend/'showcase.json',shot,lambda f:'id')['sheets']),5)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'showcase.json'
            out=Path(tmp)/'out.html'
            scene.preview([bend],out,screen=True,empty=True,showcase=bend/'showcase.json')
            doc=out.read_text('utf-8')
            self.assertIn('window.installShowcase',doc)
            self.assertNotIn(str(bend),doc)
            with self.assertRaisesRegex(ValueError,'--screen'):
                scene.preview([bend],out,showcase=bend/'showcase.json')
            layers=cfg['sheets'][0]['layers']
            for invalid in [layers[::-1],layers[:-1],layers+layers[:1],['unknown']]:
                bad=copy.deepcopy(cfg)
                bad['sheets'][0]['layers']=invalid
                f.write_text(json.dumps(bad),'utf-8')
                with self.assertRaisesRegex(ValueError,'原有顺序'):
                    scene.showcase_info(f,shot,str)
            for filename in ['../art.png','z:/a.png','./showcase.json']:
                f.write_text(json.dumps(dict(cfg,back=filename)),'utf-8')
                with self.assertRaises(ValueError):
                    scene.showcase_info(f,shot,str)

    def test_empty_export_omits_actor_assets(self):
        bend=ROOT/'examples/bend'
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/'sky.png').write_bytes((bend/scene.read(bend/'project.json')['layers'][0]['file']).read_bytes())
            pick=scene.read(bend/'project.json')
            upper=pick['layers'][-1]
            (d/'actor.png').write_bytes((bend/upper['file']).read_bytes())
            pick={k:v for k,v in pick.items() if k in ['id','schema','canvas','title']}
            pick['layers']=[dict(id='sky',name='天',group='空镜',plane=[0],file='sky.png'),
                            dict(id='cast',name='人',group='角色',plane=[0],effect='actor',file='actor.png',rect=upper['rect'])]
            (d/'project.json').write_text(json.dumps(pick),'utf-8')
            scene.preview([d],d/'zero.html',screen=True,empty=True)
            html=(d/'zero.html').read_text('utf-8')
            self.assertNotIn(scene.inline_image(d/'actor.png'),html)
            self.assertIn(scene.inline_image(d/'sky.png'),html)

class Performer(unittest.TestCase):
    def test_cache_only_static_bottom_prefix(self):
        m=[{}, {}, {}]
        samples=[{'dr':[dict(ro=0,op=1,pos=[0,0]),dict(ro=1,op=1,pos=[t,0]),dict(ro=2,op=1,pos=[1,0])]} for t in [0,1]]
        a,b=partition(m,samples)
        self.assertEqual((a,b),({0},{1,2}))
        self.assertEqual(bounds(b,samples,dict(w=100,h=100,ox=50,oy=55,ppu=10),100,100),[47,52,16,6])
        samples[-1]['dr'][1]['ro']=-1
        self.assertEqual(partition(m,samples)[0],set())
        samples[-1]['dr'][1]['ro']=1
        m[0]['masks']=[1]
        self.assertEqual(partition(m,samples)[0],set())

    def test_deny_model_retarget_and_modified_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            files=['0.webp','1.webp']
            for name in files:(d/name).write_bytes(name.encode())
            manifest=dict(format='scene-actor/1',actor='hero',canvas=[10,10],rect=[1,2,3,4],
                          fps=30,loop=True,frames=files,sha256={k:hashlib.sha256(k.encode()).hexdigest() for k in files})
            dest=d/'actor.json'
            dest.write_text(json.dumps(manifest),'utf-8')
            layer=dict(id='hero',effect='actor',plane=[5],rig={'rect':[22,9,100,100]})
            with self.assertRaisesRegex(ValueError,'匹配独立人物'):
                scene.performance(dest,[dict(layer,effect='water')],str)
            with self.assertRaisesRegex(ValueError,'刚性'):
                scene.performance(dest,[dict(layer,plane=[3,1,0])],str)
            (d/files[0]).write_bytes(b'altered')
            with self.assertRaisesRegex(ValueError,'清单不匹配'):
                scene.performance(dest,[layer],str)
