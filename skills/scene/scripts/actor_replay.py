"""Render the transparent actor pass of a verified live2d shot. No scenery or relighting."""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

from scene import child, need, read, valid_id, atomic_text


def sha(src):
    with src.open('rb') as f:
        digest=hashlib.sha256()
        for buf in iter(lambda:f.read(1<<20),b''):
            digest.update(buf)
    return digest.hexdigest()


def partition(meta,frames):
    """Only cache topology and geometry that are invariant behind all moving art."""
    n=len(meta)
    need(n and frames and all(len(f['dr'])==n for f in frames),'Core 帧与网格数量不同')
    ordered=sorted(range(n),key=lambda i:frames[0]['dr'][i]['ro'])
    prefix=set()
    for k in ordered:
        # A mask can animate even when its consumer is static.
        if meta[k].get('masks') or any(f['dr'][k]!=frames[0]['dr'][k] for f in frames[1:]):
            break
        if any(any(r['ro']<=f['dr'][k]['ro'] for i,r in enumerate(f['dr']) if i not in prefix and i!=k)
               for f in frames):
            break
        prefix.add(k)
    return prefix,set(range(n))-prefix


def bounds(active,frames,c,w,h):
    lo=[w,h]
    hi=[0,0]
    unit=min(w/c['w'],h/c['h'])
    for fr in frames:
        for i in active:
            d=fr['dr'][i]
            if d['op']<=0:
                continue
            for axis,origin,sign in [(0,c['ox'],1),(1,c['oy'],-1)]:
                v=d['pos'][axis::2]
                n1,n2=(min(v),max(v)) if sign>0 else (-max(v),-min(v))
                off=([w,h][axis]-unit*c[['w','h'][axis]])*.5
                lo[axis]=min(lo[axis],math.floor(off+unit*(origin+n1*c['ppu']))-3)
                hi[axis]=max(hi[axis],math.ceil(off+unit*(origin+n2*c['ppu']))+3)
    x,y=max(0,lo[0]),max(0,lo[1])
    rw,rh=min(w,hi[0])-x,min(h,hi[1])-y
    need(rw>0 and rh>0,'没有可见的活动网格，请检查模型和表演')
    return [x,y,rw,rh]


def build(args):
    import numpy as np
    import cv2
    from PIL import Image
    model,take,out=args.model.resolve(),args.take.resolve(),args.out.resolve()
    need(valid_id(args.actor),'人物层 id 无效')
    job=read(take/'scene.json')
    report=read(take/'report.json')
    need(report['scene_sha256']==sha(take/'scene.json'),'动作清单与表演不匹配')
    need(report['core']['bound_to_moc'] and not report['core']['flips'],'原模型回读未通过')
    def asset(name):
        p=child(model.parent,name)
        need(sha(p)==report['files'].get(name),'模型或纹理不属于同一次表演 '+name)
        return p
    asset(model.name)
    refs=read(model)['FileReferences']
    moc=sha(asset(refs['Moc']))
    need(moc==report['moc_sha256'],'模型哈希不符')
    if job.get('source_motion'):
        need(sha(child(model.parent,job['source_motion']))==job['source_sha256'],'表演动作来源不符')
    samples=read(take/'samples.json')
    n=round(job['duration']*job['fps'])
    need(len(samples)==n and 1<n<=3600 and 1<=job['fps']<=120,'表演长度异常')
    need(256<=args.width<=4096,'人物渲染宽度应为 256 至 4096')
    easy=args.easy.resolve()
    sys.path.insert(0,str(easy/'scripts'))
    import raster
    need(Path(raster.__file__).resolve().is_relative_to(easy),'请指定经核对的 EasyVtuberLive2D 目录')
    need(not out.exists(),'请给人物回放一个新目录')
    out.mkdir(parents=True)
    # Re-read the actual typed poses rather than interpreting a face as a body rig.
    if args.core_dump:
        core=args.core_dump.resolve()
    elif report.get('sampled_indices')==list(range(n)):
        core=take
    else:
        poses=out/'poses.json'
        poses.write_text(json.dumps([{}]+samples,allow_nan=False),encoding='utf-8')
        core=out/'readback'
        subprocess.run([sys.executable,args.live2d.resolve()/'scripts/shot.py','--model',model,
                        '--easy',easy,'--out',core,'--poses',poses],check=True)
    need(read(core/'poses.json')==[{}]+samples,'回读动作与已选表演不符')
    cr=read(core/'report.json')
    need(cr['core']['bound_to_moc'] and cr['moc_sha256']==moc and not cr['core']['flips'],'请检查 Core 回读')
    data=read(core/'core.json')
    meta=data['meta']
    samples=data['frames'][1:]
    need(len(samples)==n and data['info']['moc_sha256']==moc and data['info']['consistency']==1,'Core 数据不完整')
    need(not any(m['flags']&3 for m in meta),'此导出器不支持特殊混合。请用角色渲染器导出透明序列')
    canvas=data['info']['canvas']
    w=args.width
    h=round(w*canvas['h']/canvas['w'])
    need(1<=h<=8192 and w*h<=16777216,'角色画幅过大')
    fixed,active=partition(meta,samples)
    need(active,'导出的表演没有活动网格')
    rect=bounds(active,samples,canvas,w,h)
    atlas=raster.Atlas([np.asarray(Image.open(asset(f)).convert('RGBA')) for f in refs['Textures']])
    files={}
    def render(frame,ids,area):
        x,y,rw,rh=area
        aa=2 if rw*rh<=1250000 else 1
        unit=min(w/canvas['w'],h/canvas['h'])
        sp=SimpleNamespace(w=rw*aa,h=rh*aa,s=unit*aa,
            tx=((w-canvas['w']*unit)*.5-x)*aa,ty=((h-canvas['h']*unit)*.5-y)*aa)
        rgba=raster.render(data,frame+1,sp,atlas,only=ids)
        if aa>1:
            rgba=cv2.resize(rgba,(rw,rh),interpolation=cv2.INTER_AREA)
        alpha=rgba[:,:,3:4]
        np.divide(rgba[:,:,:3],alpha,out=rgba[:,:,:3],where=alpha>1e-6)
        pixels=np.uint8(np.clip(rgba*255+.5,0,255))
        dest=io.BytesIO()
        Image.fromarray(pixels).save(dest,format='WEBP',lossless=True,method=3)
        buf=dest.getvalue()
        digest=hashlib.sha256(buf).hexdigest()
        name=digest[:24]+'.webp'
        if name not in files:
            (out/name).write_bytes(buf)
            files[name]=digest
        return name
    back=render(0,fixed,[0,0,w,h]) if fixed else None
    cache={}
    frames=[]
    for i,s in enumerate(samples):
        token=tuple((k,r['ro'],r['op'],tuple(r['pos'])) for k,r in enumerate(s['dr']) if r['op']>0 or meta[k].get('masks'))
        # The visibility of mask drivers is unrelated to their role as masks.
        if any(m.get('masks') for m in meta):
            token=i
        if token not in cache:
            cache[token]=render(i,active,rect)
        frames.append(cache[token])
    need(len(set(frames))>1,'所有动作帧完全相同')
    result=dict(format='scene-actor/1',actor=args.actor,base=back,canvas=[w,h],rect=rect,frames=frames,
                fps=job['fps'],loop=bool(job.get('loop')),sha256=files,
                source=dict(model=moc,poses=sha(core/'poses.json'),motion=job.get('source_sha256'),
                            fixed=[meta[k]['id'] for k in sorted(fixed)],active=[meta[k]['id'] for k in sorted(active)]))
    print(atomic_text(out/'actor.json',json.dumps(result,ensure_ascii=False,indent=2)+'\n'))
    print(f'{n} 帧 · {len(set(frames))} 张独立透明帧 · 活动区域 {rect}')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('model','take','out','easy','live2d'):
        ap.add_argument('--'+arg,type=Path,required=True)
    ap.add_argument('--core-dump',type=Path)
    ap.add_argument('--actor',required=True)
    ap.add_argument('--width',type=int,default=1536)
    build(ap.parse_args())
