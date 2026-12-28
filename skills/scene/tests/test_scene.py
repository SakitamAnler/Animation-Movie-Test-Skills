import base64
import copy
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE/"scripts"))
import scene
import comfy

EX = HERE/"examples"/"bend"


class Cases(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.home=Path(self.dir.name)
        self.root=self.home/"人工坐标 空格"
        shutil.copytree(EX,self.root)
        self.path=self.root/"project.json"
        self.project=scene.read(self.path)
        self.layers={v['id']:v for v in self.project['layers']}

    def save(self):
        self.path.write_text(json.dumps(self.project,ensure_ascii=False), encoding="utf-8-sig")

    def reject(self,reason):
        self.save()
        with self.assertRaisesRegex(scene.Invalid,reason):
            scene.parse(self.path)

    def test_demo(self):
        _,p,w=scene.parse(self.root)
        self.assertEqual(w,[])
        self.assertEqual(len(p['layers']),22)
        self.assertEqual(len({v['group'] for v in p['layers']}),7)
        self.assertGreater(len(p['peel']),4)

    def test_parent_cycle(self):
        self.layers['asphalt']['parent']='post'
        self.reject('循环')

    def test_cross_group_cycle(self):
        self.layers['town']['requires']=['foam']
        self.reject('循环')

    def test_bad_support(self):
        for value in ('town', ['town'], ['no-layer'], ['town','town'], [None]):
            with self.subTest(value=value):
                self.layers['foam']['requires']=value
                self.reject('requires|缺失或重复')

    def test_missing_probe_target(self):
        self.project['probes'][0]['hide']=['no-rail']
        self.reject('未知图层')

    def test_bad_probe(self):
        self.project['probes'][0]['keep']=['rail']
        self.reject('冲突')

    def test_sky_independent(self):
        self.layers['sky']['requires']=['rail']
        self.reject('底片')

    def test_weather(self):
        for effect in ('drizzle','shower','signal'):
            self.layers['cloud']['effect']=effect
            self.save()
            scene.parse(self.path)
        self.project['track']='bad/track'
        self.reject('track')

    def test_contact(self):
        self.layers['post']['plane'][0]+=3
        self.reject('与承托层')

    def test_pin_foldover(self):
        self.layers['rail']['pins'][2][0]=0
        self.reject('翻面')

    def test_source_size(self):
        self.layers['sky']['rect'][2]-=1
        self.reject('登记尺寸')

    def test_outside(self):
        self.layers['cloud']['file']='../original.png'
        self.reject('路径越界')

    def test_repeated_group(self):
        self.layers['close']['group']='海天'
        self.reject('图组不连续')

    def test_duplicate(self):
        self.layers['close']['id']='SEA'
        self.reject('重复')

    def test_duplicate_path(self):
        self.layers['close']['file']=self.layers['cloud']['file']
        self.reject('重复')

    def test_backplate(self):
        self.layers['sky']['visible']=False
        self.reject('底片')

    def test_peel(self):
        self.project['peel'].append('sky')
        self.reject('peel')

    def test_no_nan(self):
        self.project['safe']=float("nan")
        self.reject('数字')

    def test_text_safe(self):
        value='</script><script>bad()</script>'
        self.project['title']=value
        self.save()
        out=scene.preview([self.root],self.home/'test.html')
        data=out.read_text("utf8")
        self.assertNotIn(value,data)
        self.assertIn(r'\u003c/script\u003e',data)
        self.assertIn("data:image/png;base64",data)

    def test_album_id(self):
        with self.assertRaisesRegex(scene.Invalid,"镜头 id 重复"):
            scene.preview([self.path,self.path],self.home/"test.html")

    def test_unknown_link(self):
        self.layers['sea']['follow']=True
        self.reject("follow")

    def test_no_wet_surface(self):
        self.layers['asphalt']['effect']='ripples'
        self.reject("water")

    def test_reference_never_rendered_as_a_layer(self):
        self.project['reference']=self.layers['sky']['file']
        self.reject("对照底图")

    def test_rig(self):
        self.layers['close'].update(effect='actor',rig=dict(file="bad.json",rect=[0,0,1280,720]))
        (self.root/'bad.json').write_text(json.dumps(dict(base="x",tiles=[],crop=[0,0,10,10],open=[[0,1]],brow=1,mouth=[2])))
        self.save()
        with self.assertRaisesRegex(scene.Invalid,'表情索引'):
            scene.preview([self.path],self.home/"test.html")

    def test_corrupt_header(self):
        f=self.root/self.layers['close']['file']
        f.write_bytes(f.read_bytes()[:31])
        self.reject("PNG 文件头")

    def test_reader(self):
        q=scene.read(EX/'story.json')
        self.assertIs(q,scene.validate_story(q,[self.project]))
        trial=scene.preview([self.path],self.home/'read.html',story=EX/'story.json')
        self.assertIn('id="dialogue"',trial.read_text('utf8'))
        with self.assertRaisesRegex(scene.Invalid,'高分辨率'):
            scene.preview([self.path],trial,story=EX/'story.json',full_textures=True)

    def test_story_invalid_cue(self):
        for pair,err in [
            (dict(scene='none'),'未知场景'),
            (dict(portrait=[1.1,.2]),'焦点'),
            (dict(camera=[0,0,2]),'运镜越界'),
            (dict(hide=['sky']),'底片'),
            (dict(hide=['post'],show=['post']),'同时显示'),
            (dict(actor=True),'角色图层'),
            (dict(captionPosition='middle'),'字幕位置'),
            (dict(next='start'),'回路'),
            (dict(next=None),'阅读路线'),
            (dict(seconds=0),'时长'),
            (dict(choices=[{'goto':'start','text':'bad'}]),'选项'),
        ]:
            with self.subTest(pair=pair):
                data=scene.read(EX/'story.json')
                data['cues'][0].update(pair)
                with self.assertRaisesRegex(scene.Invalid,err):
                    scene.validate_story(data,[self.project])

    def test_inspect_modes(self):
        for opts in (dict(master=True),dict(story=EX/'story.json'),dict(notes=EX/'project.json')):
            with self.assertRaisesRegex(scene.Invalid,'逐层对照'):
                scene.preview([self.root],self.home/'test.html',inspect=True,**opts)
        page=scene.preview([self.root],self.home/'test.html',inspect=True)
        self.assertIn('逐层对照',page.read_text(encoding='utf-8'))

    def test_offline_comfy(self):
        for url in ('http://example.org:8188','http://127.0.0.1:8188/a','https://localhost:8000','http://u:p@127.0.0.1:8000'):
            with self.assertRaises(scene.Invalid):
                comfy.Client(url)
        self.assertEqual(comfy.Client("http://127.0.0.1:8196/").base, "http://127.0.0.1:8196")
        with self.assertRaisesRegex(scene.Invalid,'API'):
            comfy.preflight({"nodes":[]},{})
        graph={"1":{"class_type":"UNETLoader","inputs":{"unet_name":"missing"}},
               "2":{"class_type":"SaveImage","inputs":{"images":["1",0],"filename_prefix":"scene"}}}
        nodes={"SaveImage":{"input":{}}, "UNETLoader":{"input":{"required":{"unet_name":[["existing"]]}}}}
        with self.assertRaisesRegex(scene.Invalid,"找不到"):
            comfy.preflight(graph,nodes)
        graph["1"]["inputs"]["unet_name"]="existing"
        self.assertEqual(comfy.preflight(graph,nodes)[0],["2"])


@unittest.skipUnless(os.environ.get("SCENE_TEST_RENDER")=="1","Set SCENE_TEST_RENDER=1 for the local rendering stack")
class Render(unittest.TestCase):
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"示例 有空格"
            cli=[sys.executable,str(HERE/'scripts'/'scene.py')]
            def call(args,success=True):
                result=subprocess.run(args,cwd=tmp,capture_output=True)
                if success:
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                else:
                    self.assertNotEqual(result.returncode,0)
            build=cli+['assemble',EX/'recipe.json','--out',root]
            call(build)
            call(build,False)
            call(cli+['pack',root])
            call(cli+['psd',root])
            call([sys.executable,HERE/'scripts'/'verify_psd.py',root])
            page=root/'album.html'
            call(cli+['preview',root,'--optimized','--out',page])
            self.assertTrue(page.is_file())
            report=scene.read(root/'checks'/'psd-pixels.json')
            self.assertEqual(report['composite_max'],0)
            self.assertEqual(len(report['pixel_matched_layers']),22)
            call(['node',HERE/'scripts'/'render.cjs',page,root/'short.mp4','--width','640','--mode','loop','--seconds','1','--fps','6'])
            self.assertGreater((root/'short.mp4').stat().st_size,1000)
            inspection=root/'inspect.html'
            call(cli+['preview',root,'--optimized','--inspect','--out',inspection])
            call(['node',HERE/'scripts'/'inspect-check.cjs',inspection,root/'review'])
            check=scene.read(root/'review'/'inspect.json')
            self.assertEqual(check['layers'],22)
            self.assertEqual(check['minimumAlpha'],255)
            read_out=root/'reading.html'
            short=scene.read(EX/'story.json')
            short['cues']=short['cues'][:1]
            short['cues'][0]['seconds']=2
            shot=root/'two.json'
            shot.write_text(json.dumps(short),encoding='utf-8')
            call(cli+['preview',root,'--optimized','--story',shot,'--out',read_out])
            call(['node',HERE/'scripts'/'render.cjs',read_out,root/'film.mp4','--width','360','--mode','story','--portrait','--fps','2'])
            self.assertGreater((root/'film.mp4').stat().st_size,1000)
            scene_file=root/'project.json'
            original=scene_file.read_bytes()
            scene_file.write_bytes(original+b'\n')
            with self.assertRaisesRegex(scene.Invalid,'缓存过期'):
                scene.preview([root],page,optimized=True)
            scene_file.write_bytes(original)
            ref=root/'original.png'
            og=ref.read_bytes()
            ref.write_bytes(og+b'\\n')
            with self.assertRaisesRegex(scene.Invalid,'对照底图'):
                scene.preview([root],page,optimized=True)
            ref.write_bytes(og)
            png=root/'layers'/'post.png'
            png.write_bytes(png.read_bytes()+b'\n')
            with self.assertRaisesRegex(scene.Invalid,'缓存过期'):
                scene.preview([root],page,optimized=True)

    def test_regions_motion_and_contacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/'maps'
            view=Path(tmp)/'test.html'
            scene.preview([EX],view,inspect=True)
            code=['node',HERE/'scripts'/'maps.cjs',dest,view]
            r=subprocess.run(code,capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr+r.stdout)
            item=scene.read(dest/'maps.json')['shots'][0]
            self.assertEqual(item['id'],'bend')
            self.assertEqual(len(item['contacts']),11)
            self.assertLess(item['maxDifference'],1)
            for key in ['motion','regions']:
                f=dest/('bend-'+key+'.png')
                self.assertEqual(scene.header(f)[:2],tuple(item['canvas']))
            self.assertNotEqual((dest/'bend-motion.png').read_bytes(),(dest/'bend-regions.png').read_bytes())
            self.assertNotEqual(subprocess.run(code,capture_output=True).returncode,0)

    def test_engine_plates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'背景导出'
            plan=scene.read(EX/'layout.json')
            json_file=Path(tmp)/'layout.json'
            source=[sys.executable,HERE/'scripts'/'scene.py','planes',EX,json_file,'--out',root]
            def check(ok,w=640):
                json_file.write_text(json.dumps(plan),encoding='utf-8')
                r=subprocess.run([*source,'--width',str(w)],capture_output=True)
                self.assertEqual(r.returncode==0,ok,r.stderr+r.stdout)
            plan['plates'][0]['layers'].reverse()
            check(False)
            plan['plates'][0]['layers'].reverse()
            rail=next(g for g in plan['plates'] if 'rail' in g['layers'])
            original=rail['distance']
            rail['distance']=2
            check(False)
            rail['distance']=original
            check(False,2048)
            check(True)
            r=scene.read(root/'manifest.json')
            self.assertEqual(r['canvas'],[640,360])
            self.assertEqual(len(r['plates']),13)
            self.assertLess(r['compare']['mae'],1)
            self.assertTrue(all((root/q['file']).exists() for q in r['plates']))
            check(False)
            panel=Path(tmp)/'底片试配.html'
            scene.align([root],panel)
            text=panel.read_text('utf-8')
            self.assertIn('保存试配方案',text)
            self.assertIn('01-haze.webp',text)
            self.assertNotIn(str(root),text)
            with self.assertRaises(scene.Invalid):
                scene.align([root,root],panel)
            with self.assertRaises(scene.Invalid):
                scene.align([root],Path(tmp)/'outside'/'index.html')
            plate=next(x for x in r['plates'] if 'rail' in x['from'])
            self.assertIn('road',plate['requires'])
            r['plates'][0]['requires']=[r['plates'][0]['key']]
            (root/'manifest.json').write_text(json.dumps(r),'utf-8')
            with self.assertRaisesRegex(scene.Invalid,'循环'):
                scene.align([root],panel)
            r['plates'][0]['requires']=[]
            (root/'manifest.json').write_text(json.dumps(r),'utf-8')
            (root/plate['file']).write_bytes(b'bad')
            with self.assertRaisesRegex(scene.Invalid,'内容'):
                scene.align([root],panel)
            self.assertEqual(panel.read_text('utf-8'),text)

    def test_plate_dependency_cycle(self):
        script=HERE/'scripts'/'planes.cjs'
        code="""const {layout}=require(process.argv[1])
const p={id:'s',layers:[{id:'base'},{id:'shade',parent:'base',requires:['roof']},{id:'roof',parent:'base'}]}
const plan={scene:'s',amplitude:2,plates:[
  {layers:['base','shade'],key:'lane',name:'Lane',distance:.75},
  {layers:['roof'],key:'roof',name:'Roof',distance:.75}]}
const assert=require('node:assert/strict')
assert.throws(()=>layout(p,plan),/循环/)
plan.plates[0].layers.pop()
plan.plates.splice(1,0,{layers:['shade'],key:'shade',name:'Shadow',distance:.75})
assert.equal(layout(p,plan).length,3)"""
        result=subprocess.run(['node','-e',code,script],capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_merged_dependencies(self):
        script=HERE/'scripts'/'planes.cjs'
        code="""const {layout}=require(process.argv[1])
const p=require(process.argv[2]),plan=require(process.argv[3])
const assert=require('node:assert/strict')
const merge=(key,target)=>{
 const trial=structuredClone(plan),g=trial.plates.findIndex(l=>l.key===key)
 const [q]=trial.plates.splice(g,1)
 const next=trial.plates.find(l=>l.key===target)
 next.layers.unshift(...q.layers)
 return trial
}
assert.equal(layout(p,plan).length,13)
assert.throws(()=>layout(p,merge('foam','town')),/误关/)
assert.throws(()=>layout(p,merge('flowers','house')),/需要保留/)"""
        result=subprocess.run(['node','-e',code,script,EX/'project.json',EX/'layout.json'],capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_light_pass(self):
        script=HERE/'scripts'/'lighting.cjs'
        # Exercise every scalar pair including pure black and white.
        source="""const {separate}=require(process.argv[1])
const assert=require('node:assert/strict')
let a=Buffer.alloc(65536*4,255),b=Buffer.from(a)
for(let i=0;i<65536;i++){a[4*i]=i%256;b[4*i]=i>>8}
const result=separate(a,b)
assert.equal(result.peak,0);assert.equal(result.count,65280)
assert.throws(()=>separate([4,0,0,40],[49,0,0,40]))
assert.throws(()=>separate([4,0,0,255],[49,0,0,40]))
assert.equal(separate([49,0,0,0],[4,0,0,0]).count,0)"""
        subprocess.run(['node','-e',source,script],check=True)
        with tempfile.TemporaryDirectory() as tmp:
            layer=Path(tmp)/"局部受光.png"
            args=['node',script,EX/'layers'/'sky.png',EX/'reference.png',layer]
            trial=subprocess.run(args,capture_output=True)
            self.assertEqual(trial.returncode,0,trial.stdout+trial.stderr)
            self.assertGreater(layer.stat().st_size,500)
            self.assertNotEqual(subprocess.run(args,capture_output=True).returncode,0)

    def test_repairs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'cutouts'
            shutil.copytree(EX,root)
            q=scene.read(root/'recipe.json')
            q['layers']=q['layers'][:2]
            q['layers'][0]['repairs']=[dict(source="layers/sky.png",
                mask={"path":"M10 10 L200 50 Q230 100 15 100Z","feather":1.5})]
            q['layers'][1]['mask']={'source':'layers/cloud.png','channel':'alpha'}
            q['layers'][1]['edge']={'reach':2,'amount':.5,'shrink':.2}
            q['peel']=['cloud']
            q.pop('probes',None)
            q.pop('joins',None)  # This two-layer fixture omits the harbour, wall and road.
            f=root/'repair.json'
            f.write_text(json.dumps(q),encoding='utf-8')
            p=subprocess.run([sys.executable,str(HERE/'scripts'/'scene.py'),'assemble',str(f),'--out',str(root/'out')],capture_output=True)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            self.assertEqual(len(scene.parse(root/'out')[1]['layers']),2)


if __name__=='__main__':
    unittest.main()
