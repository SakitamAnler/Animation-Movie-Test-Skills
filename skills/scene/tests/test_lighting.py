"""Check light, drawing order and the independent replay on copies of the example.
The stand-in layers serve only as test data for the parser, not a character.
"""
import hashlib
import json
import os
import subprocess
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import scene


class CharacterLight(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.d = Path(folder.name)
        sample = ROOT/'examples/bend'
        project = scene.read(sample/'project.json')
        self.project = {k:project[k] for k in ['schema','id','title','canvas']}
        back,front,actor = project['layers'][0],project['layers'][1],project['layers'][-1]
        for source,target in [(back,'base'),(front,'near'),(actor,'actor')]:
            shutil.copyfile(sample/source['file'],self.d/(target+'.png'))
        self.tone = ['#364864',.27,'#eeeaff']
        self.actor = dict(id='guest',effect='actor',name='站位',file='actor.png',group='表演',
                          plane=[5],rect=actor['rect'],
                          occlusion=dict(front=['near'],behind=['base']),
                          lighting=dict(tone=self.tone,mask='actor.png',
                                        protect=[[.4,.2,.1,.15,.45]]))
        self.project['layers'] = [
            dict(id='base',name='底片',file='base.png',group='后景',plane=[0]),
            self.actor,
            dict(id='near',name='测试前景',group='近景',rect=front['rect'],file='near.png',plane=[10])]
        files = ['actor.png','near.png']
        w,h = actor['rect'][2:]
        self.manifest = dict(format='scene-actor/1',actor='guest',canvas=[w,h],rect=[0,0,w,h],
             fps=1,loop=True,frames=files,
             sha256={n:hashlib.sha256((self.d/n).read_bytes()).hexdigest() for n in files})
        self.replay = self.d/'actor.json'
        self.replay.write_text(json.dumps(self.manifest),encoding='utf-8')

    def save(self):
        (self.d/'project.json').write_text(json.dumps(self.project),encoding='utf-8')

    def test_replay_inherits_the_grade_not_the_old_actor(self):
        layer = dict(self.actor,rig=dict(tone=self.tone,rimFade=[.1,.8],rect=[82,10,*self.manifest['canvas']]))
        del layer['lighting']['tone']
        scene.performance(self.replay,[layer],str)
        self.assertNotIn('rig',layer)
        self.assertEqual(layer['lighting']['tone'],self.tone)
        self.assertEqual(layer['lighting']['rimFade'],[.1,.8])
        self.assertEqual(layer['performance']['dest'][:2],[82,10])
        self.assertEqual(layer['occlusion'],self.actor['occlusion'])

    def test_raw_preserved_if_no_request_or_explicitly_disabled(self):
        self.assertIsNone(scene.receiver({'rig':{'rect':[0,0,10,10]}}))
        disabled = dict(self.actor,lighting=False,rig=dict(tone=self.tone))
        scene.performance(self.replay,[disabled],str)
        self.assertFalse(disabled['lighting'])
        self.assertNotIn('rig',disabled)
        override = dict(disabled,lighting=dict(tone=['#edfdaa',0]),rig=dict(tone=self.tone))
        self.assertEqual(scene.receiver(override)['tone'],['#edfdaa',0])

    def test_first_detect_order_instead_of_compensating_with_opacity(self):
        self.save()
        self.assertEqual(scene.parse(self.d)[1]['layers'][1]['occlusion']['front'],['near'])
        for relation in [dict(front=['base']),dict(behind=['near']),dict(behind=['absent']),
                         dict(front=['guest']),dict(front=['near','near']),dict(behind='near'),
                         dict(nearest=['near'])]:
            with self.subTest(relation=relation),self.assertRaises(ValueError):
                self.actor['occlusion']=relation
                self.save()
                scene.parse(self.d)

    def test_no_actor_light_on_a_landscape_layer(self):
        self.project['layers'][0]['lighting']=self.actor['lighting']
        self.save()
        with self.assertRaisesRegex(ValueError,'独立人物层'):
            scene.parse(self.d)

    def test_receiver_rejects_unbounded_fields_or_a_weather_texture(self):
        for bad in [dict(tone=['not-a-color',.2]),dict(tone=[False,.3]),dict(tone=['#ffffff',True]),
                    dict(rimFade=[.7,.4]),dict(rimStrength=3),dict(direction=[0,0]),dict(direction=[float('nan'),0]),
                    dict(bounce=['#ffd490',1.1]),dict(driver=dict(target='base',type='rain',strength=.9)),
                    dict(driver=dict(target='base',type='shade',strength=.2,delay=-1)),
                    dict(protect=[[.4,.5,0,.25,.5]]),dict(protect=[[.4,.5,.25,.25,.5]]*9),
                    dict(alpha=.5),dict(uv=[1,1])]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                scene.receiver(dict(self.actor,lighting=dict(tone=self.tone)|bad))

    def test_receiver_mask_uses_replay_canvas_not_scene_or_patch(self):
        self.save()
        html = self.d/'with.html'
        scene.preview([self.d],html,screen=True,actor=self.replay)
        page = html.read_text('utf-8')
        self.assertIn('SceneReceiver',page)
        self.assertNotIn(str(self.d),page)
        self.assertIn(self.manifest['sha256']['actor.png'][:24],page)
        self.actor['lighting']['mask']='base.png'
        self.save()
        with self.assertRaisesRegex(ValueError,'回放原画布'):
            scene.preview([self.d],self.d/'bad.html',screen=True,actor=self.replay)
        self.assertFalse((self.d/'bad.html').exists())

    def test_missing_driver_cannot_be_silently_ignored(self):
        self.actor['lighting']['driver']=dict(target='base',type='shade',strength=.26)
        self.save()
        with self.assertRaisesRegex(ValueError,'唯一的受光来源'):
            scene.preview([self.d],self.d/'bad.html',screen=True,actor=self.replay)

    def test_empty_page_never_embeds_character_or_light_map(self):
        self.save()
        page = self.d/'empty.html'
        scene.preview([self.d],page,screen=True,empty=True)
        self.assertNotIn(scene.inline_image(self.d/'actor.png'),page.read_text('utf-8'))

@unittest.skipUnless(os.getenv('SCENE_TEST_RENDER') == '1', 'Set SCENE_TEST_RENDER=1 for the local rendering stack')
class ScreenMotion(unittest.TestCase):
    def test_mask_edges_patch_upload_and_interrupted_turn(self):
        base = ROOT/'examples/bend'
        with tempfile.TemporaryDirectory() as folder:
            page = Path(folder)/'turn.html'
            scene.preview([base], page, screen=True, empty=True,
                          ambience=base/'breeze.live.json', showcase=base/'showcase.json')
            result = subprocess.run(['node', ROOT/'tests/receiver.cjs', page],
                                    capture_output=True, timeout=110)
            self.assertEqual(result.returncode, 0, result.stderr+result.stdout)
