"""Compile $live scalar tracks for material-local playback. No camera, no actor inputs."""
from __future__ import annotations
import hashlib
import importlib.util
import math
from pathlib import Path
import re


def require(cond, message):
    if not cond:
        raise ValueError(message)


EFFECTS=('water','wind','light','shade','ripple','dust','rain','splash','cloud')


def finite(n):
    return type(n) in (int,float) and math.isfinite(n)


def actor_ids(shot):
    return {l['id'] for l in shot['layers'] if l.get('effect')=='actor' or l.get('rig')}


def validate(spec, shot, baked=False):
    require(type(spec) is dict and spec.get('scene')==shot['id'],'环境计划的镜头不匹配')
    require(isinstance(spec.get('event'),str) and spec['event'].strip(),'写明环境里发生的变化')
    keys={'scene','event','duration','fps','passes'}
    if baked:
        keys.update({'format','engine','projectHash'})
        require(spec.get('format')=='scene-live/1' and spec.get('engine')=='live.motion.track','请重新编译环境轨道')
    require(not set(spec)-keys,'环境计划只允许事件、时长、帧率与局部效果。人物、镜头单独控制')
    fps=spec.get('fps')
    d=spec.get('duration')
    require(type(fps) is int and 12<=fps<=120 and finite(d) and 1<=d<=120 and abs(round(fps*d)-fps*d)<1e-7,
            '帧率与时长需要对应完整帧数')
    count=round(fps*d)
    controls=spec.get('passes')
    require(isinstance(controls,list) and 1<=len(controls)<=64,'需要 1 到 64 个环境效果')
    layers={l['id']:l for l in shot['layers']}
    rigid=set(k for j in shot.get('joins',[]) for k in j['layers'])
    w,h=shot['canvas']
    actors=actor_ids(shot)
    while True:
        more={l['id'] for l in shot['layers'] if l.get('parent') in actors or actors.intersection(l.get('requires',[]))}
        if more.issubset(actors):
            break
        actors.update(more)
    for i,p in enumerate(controls):
        require(isinstance(p,dict) and isinstance(p.get('target'),str) and p['target'] in layers,f'第 {i+1} 项须指定现有环境层')
        k=p['target']
        layer=layers[k]
        require(sum(isinstance(q,dict) and q.get('target')==k for q in controls)<=8,f'{k} 同时最多 8 项环境效果')
        require(not layer.get('pins'),f'{k} 的分段透视锚点须保留，请另选受光面')
        require(k not in actors,
                f'{k} 是人物或其附属物，环境轨道不能修改它')
        require(set(p)<={'target','type','cycles','phase','power','amplitude','rect','color','anchor'},f'{k} 出现未支持的环境字段')
        kind=p.get('type')
        require(kind in EFFECTS,f'{k} 局部动效类型无效')
        if 'anchor' in p:
            require(kind=='wind' and p['anchor'] in ('top','bottom'),f'{k} 风的固定端只能用 top 或 bottom')
        rect=p.get('rect')
        require(isinstance(rect,list) and len(rect)==4 and all(finite(n) for n in rect),f'{k} 需原画中的局部矩形')
        x,y,a,b=rect
        require(x>=0 and y>=0 and a>=4 and b>=4 and x+a<=w and y+b<=h,f'{k} 局部范围超出原画')
        u,v,m,n=layer.get('rect',[0,0,w,h])
        require(x<u+m and x+a>u and y<v+n and y+b>v,f'{k} 没有与目标图层相交')
        if kind=='rain':
            require(layer.get('effect') in ('drizzle','shower') and rect==[0,0,w,h] and
                    [u,v,m,n]==rect and k not in rigid and not layer.get('motionGroup') and
                    not layer.get('contacts'),f'{k} 雨丝需要覆盖原画的独立透明 drizzle 或 shower 层')
            require(sum(e.get('target')==k for e in controls if isinstance(e,dict))==1,
                    f'{k} 雨丝层只接受一条雨势轨道')
            require(not p.get('amplitude') and not p.get('phase') and 'color' not in p,
                    f'{k} 雨丝的颜色和方向来自原画和景深，请用 cycles 和 power 控制')
        if kind=='splash':
            require(layer.get('effect')=='ripples' and not p.get('amplitude'),
                    f'{k} 雨点只在独立 ripples 积水层上受光，保持位移为零')
        if kind=='cloud':
            require(layer.get('effect')=='cloud' and sum(e.get('target')==k and e.get('type')=='cloud' for e in controls if isinstance(e,dict))==1,
                    f'{k} 云的漂移只用于单独 cloud 层，每层一条漂移轨道')
        if kind in ('water','wind','ripple','cloud'):
            require(not (layer.get('pins') or layer.get('motionGroup') or layer.get('contacts') or k in rigid),f'{k} 是连续结构，禁止形变')
            for r in shot.get('protectedRegions',[]):
                l,t,rw,rh=r['rect']
                if l<x+a and l+rw>x and t<y+b and t+rh>y:
                    raise ValueError(f'{k} 的范围经过保护区 {r["id"]}，请缩小形变区')
        amp=p.get('amplitude',0)
        require(finite(amp) and abs(amp)<=min(a,b)*.18,f'{k} 局部幅度过大')
        require(type(p.get('cycles')) is int and 1<=p['cycles']<=min(64,count/4),f'{k} 请用整数周期闭环')
        require(finite(p.get('phase',0)) and abs(p.get('phase',0))<=50,f'{k} 相位无效')
        require(isinstance(p.get('color','#ffffff'),str) and re.fullmatch(r'#[0-9a-fA-F]{6}',p.get('color','#ffffff')),f'{k} 颜色格式无效')
        power=p.get('power')
        if baked:
            require(isinstance(power,list) and len(power)==count and all(finite(t) and 0<=t<=1 for t in power),f'{k} 采样轨道不完整')
        elif not (finite(power) and 0<=power<=1):
            require(isinstance(power,list) and 2<=len(power)<=256 and all(isinstance(z,list) and len(z)==2 and
                    all(finite(b) and 0<=b<=1 for b in z) for z in power) and all(a[0]<b[0] for a,b in zip(power,power[1:]))
                    and power[0][1]==power[-1][1],f'{k} 的力度曲线需按时间递增且首尾一致')
    return count


def compile_passes(spec, shot, project, root):
    # root comes from the user installation or an explicit command-line setting.
    # Never import Python referenced by artwork or a supplied JSON document.
    count=validate(spec,shot)
    py=Path(root).resolve()/'scripts'/'motion.py'
    require(py.is_file(),'需要本机 $live 的 scripts/motion.py，请用 --live-root 指定已核对的技能目录')
    module=importlib.util.spec_from_file_location('_installed_live_motion',py)
    live=importlib.util.module_from_spec(module)
    try:
        module.loader.exec_module(live)
    except ImportError as e:
        raise ValueError('请用能导入 numpy 与 cv2 的 $live Python 编译环境轨道') from e
    out=dict(spec,format='scene-live/1',engine='live.motion.track',
             projectHash=hashlib.sha256(project.read_bytes()).hexdigest(),passes=[])
    for p in spec['passes']:
        power=[round(live.track(p['power'],i/count),7) for i in range(count)]
        out['passes'].append(dict(p,power=power))
    validate(out,shot,True)
    return out
