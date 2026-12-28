"""Check a layered shot and build an offline preview. Uses Python 3.10+ stdlib."""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
import continuity
from continuity import at

SKILL = Path(__file__).resolve().parents[1]
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
def valid_id(value):
    return (isinstance(value,str) and ID.fullmatch(value) and
            value not in {"constructor","prototype","toString","valueOf","hasOwnProperty"} and
            not re.fullmatch(r"con|aux|prn|nul|com[0-9]|lpt[0-9]",value,re.I))
IMG = {"image/png", "image/webp", "image/jpeg"}


class Invalid(ValueError):
    pass


def need(ok, why):
    if not ok:
        raise Invalid(why)


def child(base, s):
    need(isinstance(s, str) and s and "\\" not in s and ":" not in s, f"素材请用相对路径 {s!r}")
    part = Path(s)
    need(not part.is_absolute() and '..' not in part.parts, f"路径越界 {s!r}")
    p = (base / part).resolve()
    need(p.is_relative_to(base.resolve()) and p.is_file(), f"缺少或越界的素材 {s!r}")
    return p


def read(file):
    return json.loads(Path(file).read_text(encoding="utf-8-sig"))


def header(file):
    with file.open("rb") as fp:
        head = fp.read(33)
    need(head[:8] == b"\x89PNG\r\n\x1a\n" and head[8:16] == b"\x00\x00\x00\rIHDR"
         and len(head) == 33 and zlib.crc32(head[12:29]) == int.from_bytes(head[29:33], 'big'),
         f"PNG 文件头无效 {file.name}")
    w, h, bits, color = struct.unpack(">IIBB", head[16:26])
    need(0 < w <= 32768 and 0 < h <= 32768 and color in (0, 2, 3, 4, 6), f"PNG 尺寸或类型错误 {file.name}")
    return w, h, color


def vector(a, n, why, integers=False):
    def valid(x):
        return type(x) in ((int,) if integers else (float, int)) and math.isfinite(x)
    need(isinstance(a, list) and len(a) == n and all(valid(x) for x in a), why)


def parse(file):
    p = Path(file).resolve()
    if p.is_dir():
        p /= "project.json"
    d = read(p)
    need(isinstance(d, dict) and d.get('schema') == 1, "project.json 需要 schema 1")
    need(isinstance(d.get("title"), str) and d["title"].strip(), "缺少场景标题")
    need(valid_id(d.get("id")), "场景 id 请用简短英文数字或连字符")
    vector(d.get("canvas"), 2, "canvas 需要两个整数", True)
    W, H = d["canvas"]
    need(0 < W <= 16384 and 0 < H <= 16384, "画布尺寸越界")
    safe, duration = d.get('safe', .92), d.get("duration", 16)
    vector([safe, duration], 2, "safe 与 duration 需要数字")
    need(.5 <= safe <= 1 and 2 <= duration <= 600, "裁切或时长越界")
    d.update(safe=safe, duration=duration)
    if 'focus' in d:
        vector(d["focus"], 2, "对焦点坐标无效")
        need(all(0 <= v <= 1 for v in d["focus"]), "焦点越界")
    layers = d.get("layers")
    need(isinstance(layers, list) and layers, "场景需要一张完整底片")
    ids, groups, paths, warnings = set(), [], set(), []
    for i, a in enumerate(layers):
        need(isinstance(a, dict), f"第 {i+1} 层需要对象")
        k = a.get("id")
        need(valid_id(k) and k.lower() not in {name.lower() for name in ids}, f"重复或无效图层 id {k}")
        ids.add(k)
        for f in ("name", "group"):
            need(isinstance(a.get(f), str) and a[f].strip(), f"{k} 缺少 {f}")
        if not groups or a['group'] != groups[-1]:
            need(a['group'] not in groups, f"{k} 图组不连续。合并同组相邻层以免 PSD 错序")
            groups.append(a['group'])
        f = child(p.parent, a.get('file'))
        need(f not in paths, f"{k} 不能重复使用同一文件堆叠整图")
        paths.add(f)
        w, h, ct = header(f)
        r = a.get("rect", [0, 0, W, H])
        vector(r, 4, f"{k} rect 需要四个像素整数", True)
        x, y, rw, rh = r
        need((w,h) == (rw,rh), f"{k} 文件为 {w}×{h}，与登记尺寸 {rw}×{rh} 不符，请登记原图坐标而非拉伸")
        need(0 <= x and 0 <= y and x+w <= W and y+h <= H, f"{k} 超出画布")
        if i == 0:
            need(r == [0, 0, W, H] and a.get('visible',True) and a.get('effect')!='actor', "第一层应为同画布可见环境底片")
        elif ct not in (3, 4, 6) and w == W and h == H:
            raise Invalid(f"{k} 整幅上层没有 alpha 通道")
        plane = a.get("plane")
        need(isinstance(plane, list) and len(plane) in (1,3), f"{k} 的 plane 参数无效")
        vector(plane, len(plane), f"{k} 的 plane 须为有限数")
        P, dx, dy = plane if len(plane) == 3 else [plane[0],0,0]
        limit = max(abs(P+dx*q+dy*s) for q in (0,1) for s in (0,1))
        if "pins" in a:
            pins = a['pins']
            need(isinstance(pins, list) and len(pins)>=2, f"{k} 缺少锚点")
            for pair in pins:
                vector(pair,2,f"{k} 锚点格式错误")
            need(pins[0][0] == 0 and pins[-1][0] == W and
                 all(b[0]-a0[0]>abs(b[1]-a0[1]) for a0,b in zip(pins,pins[1:])), f"{k} 锚点需覆盖全宽，移动时不能翻面")
            limit=max(abs(v) for _,v in pins)
        need(abs(dx)/W+abs(dy)*.34/H < .95 and limit <= W/3, f"{k} 变形过大或翻面")
        if limit > min(W/2*(1-safe),H/2*(1-safe)/.34):
            warnings.append(f'{k} 位移超出保守安全边，请检查四角是否露边')
        if "visible" in a:
            need(type(a["visible"]) is bool, f"{k} visible 应为布尔值")
        if "effect" in a:
            need(isinstance(a["effect"],str) and a["effect"] in {"water","leaves","bloom","cloud","near","branch","drape","reflection","dust","actor","drizzle","shower","signal","ripples"},f"{k} 未知动效")
        if 'parent' in a:
            need(isinstance(a['parent'], str), f'{k} 的 parent 需要 id')
        if 'follow' in a:
            need(type(a["follow"]) is bool and 'parent' in a, f"{k} 的 follow 需要布尔值和承托层")
        if 'rig' in a:
            need(isinstance(a['rig'], dict), f"{k} 角色配置格式错误")
            child(p.parent, a['rig'].get('file'))
            vector(a['rig'].get('rect'),4,f"{k} 缺少人物位置")
            need(a.get("effect")=="actor" and all(0<n<=4*max(W,H) for n in a['rig']['rect'][2:]),f"{k} 人物尺寸超限或缺少 actor")
            if 'rimFade' in a['rig']:
                fade=a['rig']['rimFade']
                vector(fade,2,f"{k} 轮廓光渐隐范围无效")
                need(0<=fade[0]<fade[1]<=1, f"{k} 轮廓光渐隐越界")
            if 'tone' in a['rig']:
                tone=a['rig']['tone']
                need(isinstance(tone,list) and len(tone) in (2,3) and type(tone[1]) in (float,int) and
                     0<=tone[1]<=1 and all(isinstance(t,str) and re.fullmatch("#[A-Fa-f0-9]{6}",t) for t in tone[::2]), f"{k} 人物光色无效")
        if 'occlusion' in a:
            rel=a['occlusion']
            need(a.get('effect')=='actor' and isinstance(rel,dict) and set(rel)<= {'behind','front'},
                 f'{k} 遮挡关系请在人物上写 behind 和 front')
            for side in ('behind','front'):
                others=rel.get(side,[])
                need(isinstance(others,list) and all(valid_id(t) for t in others) and len(set(others))==len(others),
                     f'{k} 的 {side} 要写不重复的图层 id')
                side_ids=[obj.get('id') for obj in (layers[:i] if side=='behind' else layers[i+1:]) if isinstance(obj,dict)]
                need(all(t in side_ids for t in others),f"{k} 遮挡次序错误，请将 {', '.join(t for t in others if t not in side_ids)} 放在人物{'后方' if side=='behind' else '前方'}")
        if 'lighting' in a:
            need(a.get('effect')=='actor',f'{k} 受光参数属于独立人物层')
            receiver(a)
            if a['lighting'] and 'mask' in a['lighting']:
                child(p.parent,a['lighting']['mask'])
        if a.get('effect')=='ripples':
            need('water' in a, f"{k} 涟漪区域需要 water")
        if 'water' in a:
            vector(a['water'],4,f'{k} 波光区格式错误')
            x0,y0,ww,hh=a['water']
            need(0<=x0<x0+ww<=1.000001 and 0<=y0<y0+hh<=1.000001,f"{k} 波光应落在画面内")
        if 'contacts' in a:
            need(isinstance(a['contacts'],list) and 'parent' in a,f'{k} 需要承托层')
            for pt in a['contacts']:
                vector(pt,2,f'{k} 接点坐标无效')
                need(0 <= pt[0] <= W and 0 <= pt[1] <= H, f'{k} 接点越界')
    byid={l['id']:l for l in layers}
    if 'peel' in d:
        peel=d['peel']
        need(isinstance(peel,list) and all(isinstance(v,str) and v in ids for v in peel)
             and len(set(peel))==len(peel) and layers[0]['id'] not in peel,
             "peel 应指向不同的上层 id，保留底片")
    if 'probes' in d:
        probes=d['probes']
        need(isinstance(probes,list),"probes 需要数组")
        names=set()
        for case in probes:
            need(isinstance(case,dict) and valid_id(case.get("id")) and case["id"] not in names,"核查状态的 id 无效或重复")
            names.add(case['id'])
            for k in ['hide','keep','absent']:
                v=case.get(k,[])
                need(isinstance(v,list) and all(isinstance(x,str) and x in ids for x in v),"核查状态含未知图层")
            need(case.get('hide') and layers[0]['id'] not in case['hide'] and not (
              set(case['hide']+case.get('absent',[])) & set(case.get('keep',[]))), "核查状态的预期冲突")
    if 'screenTime' in d:
        vector([d['screenTime']],1,'screenTime 格式错误')
        need(1 <= d['screenTime'] <= 600, "单镜头放映时长越界")
    if 'track' in d:
        need(valid_id(d['track']), "同机位 track 需要有效 id")
    # Parent carries the geometry. Extra supports only control visibility.
    from graphlib import TopologicalSorter, CycleError
    graph = TopologicalSorter()
    for a in layers:
        k, extra = a['id'], a.get('requires',[])
        need(isinstance(extra,list) and all(isinstance(x,str) for x in extra), f"{k} 的 requires 需要 id 数组")
        deps = ([a['parent']] if 'parent' in a else []) + extra
        need(len(set(deps)) == len(deps) and all(x in ids for x in deps), f"{k} 承托关系缺失或重复")
        need(k != layers[0]['id'] or not deps, "底片应独立可见")
        graph.add(k, *deps)
    try:
        graph.prepare()
    except CycleError as e:
        raise Invalid("承托关系循环 " + " → ".join(e.args[1])) from e
    for a in layers:
        for x,y in a.get('contacts',[]):
            drift=abs(at(a,x,y,W,H)-at(byid[a['parent']],x,y,W,H))
            need(drift<=1.25, f"{a['id']} 在 ({x},{y}) 与承托层相差 {drift:.2f}px，修正深度锚点")
    try:
        continuity.source(d,valid_id)
    except ValueError as exc:
        raise Invalid(str(exc)) from exc
    areas=d.get("protectedRegions",[])
    need(isinstance(areas,list),"protectedRegions 需要区域数组")
    guards=set()
    for area in areas:
        need(isinstance(area,dict) and valid_id(area.get("id")) and area["id"] not in guards,"保护区标识无效或重复")
        guards.add(area["id"])
        src=child(p.parent,area.get("source"))
        need(src not in paths and header(src)[:2]==(W,H),"保护区源图需要同画布的独立 PNG")
        vector(area.get("rect"),4,"保护区需要原图整数坐标",True)
        x,y,w,h=area["rect"]
        need(0<=x<x+w<=W and 0<=y<y+h<=H,"保护区越界")
        tolerance=area.get("tolerance",4)
        need(type(tolerance) is int and 0<=tolerance<=32,"保护区容差应为 0 到 32 的整数")
    if 'reference' in d:
        f=child(p.parent,d['reference'])
        need(f not in paths, "对照底图不能同时出现在活动分层")
        need(header(f)[:2]==(W,H),"对照图尺寸不匹配")
    need(sum(l.get("effect")=="actor" for l in layers)<=1,"一个镜头只支持一个可控人物。其余站位可以先作为普通图层。")
    return p,d,warnings


def inline_image(path):
    mime={'.webp':'webp','.png':'png','.jpg':'jpeg'}[path.suffix.lower()]
    return 'data:image/'+mime+';base64,'+base64.b64encode(path.read_bytes()).decode('ascii')


def atomic_text(out,text):
    out=Path(out).resolve()
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=out.parent,delete=False) as fp:
        fp.write(text)
    Path(fp.name).replace(out)
    return out


def script_json(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')


def validate_story(book,shots):
    """A small shot list for reading and timing art, with finite forward choices."""
    data={q['id']:q for q in shots}
    need(isinstance(book,dict) and isinstance(book.get('cover'),str) and book['cover'] in data,"故事封面镜头不存在")
    cues=book.get('cues')
    need(isinstance(cues,list) and 1<=len(cues)<=1000,"故事需要 1 到 1000 个段落")
    need(all(isinstance(c,dict) and valid_id(c.get("id")) for c in cues),"段落 id 无效")
    idx={c['id']:i for i,c in enumerate(cues)}
    need(len(idx)==len(cues),"段落 id 重复")
    aspect={round(p["canvas"][0]/p["canvas"][1],6) for p in shots}
    need(len(aspect)==1,"试读镜头应采用相同画幅")
    reachable={0}
    for f in ("kicker","ending"):
        need(isinstance(book.get(f,""),str) and len(book.get(f,""))<=50,"片头或收尾文案过长")
    for i,c in enumerate(cues):
        k=c['id']
        need(i in reachable,f"没有通往 {k} 的阅读路线")
        need(isinstance(c.get("scene"),str) and c["scene"] in data,f"{k} 引用了未知场景")
        p=data[c["scene"]]
        ids={l['id'] for l in p['layers']}
        need(isinstance(c.get("text"),str) and 0<len(c["text"].strip())<=76, f"{k} 需要 1 至 76 个字符，长对白请分页")
        need(isinstance(c.get("speaker",""),str) and len(c.get("speaker",""))<=14, f"{k} 发言者名称无效")
        actor=next((l for l in p['layers'] if l.get("effect")=='actor'),None)
        need(type(c.get('actor',False)) is bool and (not c.get('actor') or actor),f"{k} 缺少可用的角色图层")
        for f in ('hide','show'):
            val=c.get(f,[])
            need(isinstance(val,list) and all(isinstance(x,str) and x in ids for x in val),f"{k} 引用了未知图层")
        off=set(c.get("hide",[]))
        need(not (off & set(c.get("show",[]))) and p['layers'][0]['id'] not in off,f"{k} 不能遮掉底片或同时显示隐藏一层")
        if actor:
            need(actor["id"] not in off | set(c.get('show',[])),f"{k} 人物请使用 actor 开关")
        if 'portrait' in c:
            vector(c['portrait'],2,f"{k} 竖屏取景需要起止焦点")
            need(all(0<=v<=1 for v in c['portrait']),f"{k} 竖屏焦点越界")
        target=c.get("camera",[0,0,0])
        vector(target,3,f"{k} 的 camera 需要水平、垂直和推进量")
        need(max(abs(v) for v in target[:2])<=1 and 0<=target[2]<=.25,f"{k} 运镜越界")
        sec=c.get('seconds',5)
        vector([sec],1,'段落时长无效')
        need(2<=sec<=120,f"{k} 段落时长越界")
        need(c.get("captionPosition","bottom") in ("bottom","top"),f"{k} 字幕位置无效")
        need(c.get("optionsSide","center") in ("left","right","center"), f"{k} 选项位置无效")
        choices=c.get("choices",[])
        need(isinstance(choices,list) and len(choices) in (0,2,3) and not (choices and 'next' in c),f"{k} 选项应为 2 至 3 项且不能同时指定 next")
        targets=[]
        for opt in choices:
            need(isinstance(opt,dict) and isinstance(opt.get('text'),str) and 0<len(opt['text'].strip())<=22, f"{k} 选项文字无效")
            targets.append(opt.get('goto'))
        if not choices:
            if 'next' in c:
                if c['next'] is not None:
                    targets.append(c['next'])
            elif i+1<len(cues):
                reachable.add(i+1)
        for dst in targets:
            need(isinstance(dst,str) and dst in idx and idx[dst]>i,f"{k} 后续段落不存在或形成回路")
            reachable.add(idx[dst])
    return book


def receiver(layer):
    """Carry light calibration across a rig replacement, never the old face."""
    spec=layer.get('lighting',{})
    if spec is False:
        return None
    allowed={'tone','direction','rimFade','rimStrength','bounce','driver','protect','mask'}
    need(isinstance(spec,dict) and not set(spec)-allowed,'人物受光配置包含未知字段')
    def strength(n):
        return type(n) in (int,float) and 0<=n<=1
    def color(s):
        return isinstance(s,str) and re.fullmatch('#[0-9a-fA-F]{6}',s)
    rig=layer.get('rig',{})
    pars={**{k:rig[k] for k in ('tone','rimFade') if k in rig},**spec}
    if not spec and not pars.get('tone'):
        return None
    tone=pars.get('tone')
    need(isinstance(tone,list) and len(tone) in (2,3) and color(tone[0]) and strength(tone[1])
         and (len(tone)==2 or color(tone[2])),'人物受光需要色值、强度和可选的轮廓光色')
    if 'bounce' in pars:
        b=pars['bounce']
        need(isinstance(b,list) and len(b)==2 and color(b[0]) and strength(b[1]),'反射光需要颜色和强度')
    if 'direction' in pars:
        xy=pars['direction']
        vector(xy,2,'来光方向需要横纵两个数')
        need(0<sum(a*a for a in xy)<=4,'来光方向不能为零，建议写单位向量')
    if 'rimFade' in pars:
        s=pars['rimFade']
        vector(s,2,'轮廓光范围需要上下位置')
        need(0<=s[0]<s[1]<=1,'轮廓光渐隐范围越界')
    need(strength(pars.get('rimStrength',0)),'轮廓强度请写 0 到 1')
    if 'driver' in pars:
        d=pars['driver']
        need(isinstance(d,dict) and set(d)<={'target','type','strength','delay'} and valid_id(d.get('target'))
             and d.get('type') in ('shade','cloud','light') and strength(d.get('strength')) and strength(d.get('delay',0)),
             '受光只能取一条光斑、云或投影曲线，写明目标、强度和可选的周期延迟')
    zones=pars.get('protect',[])
    need(isinstance(zones,list) and len(zones)<=8,'最多 8 个柔边保护区域')
    for zone in zones:
        vector(zone,5,'保护区域要写中心、半径及减弱程度')
        need(all(strength(x) for x in zone) and min(zone[2:4])>0,'保护区域请用人物画布的 0 到 1 坐标')
    return pars


def performance(path, layers, image_id):
    a=read(path)
    need(isinstance(a,dict) and a.get('format')=='scene-actor/1','请使用 actor_replay.py 的回放清单')
    actor=next((l for l in layers if l.get('effect')=='actor' and l['id']==a.get('actor')),None)
    need(actor,'人物回放必须匹配独立人物层')
    rect=actor.get('rig',{}).get('rect') or actor.get('rect')
    need(rect and 'pins' not in actor and len(actor['plane'])==1,'表演需要矩形站位和刚性位移')
    vector(a.get('canvas'),2,'人物画布不符',True)
    vector(a.get('rect'),4,'活动范围不符',True)
    x,y,w,h=a['rect']
    W,H=a['canvas']
    need(0<=x<x+w<=W<=8192 and 0<=y<y+h<=H<=8192,'人物活动范围越界')
    need(abs(rect[2]/rect[3]-W/H)<.002,'人物画幅不同，请更正站位，禁止拉伸')
    need(isinstance(a.get('frames'),list) and 1<len(a['frames'])<=3600 and type(a.get('loop')) is bool
         and type(a.get('fps')) is int and 1<=a['fps']<=120,'回放时序无效')
    cache={}
    def ident(name):
        if name not in cache:
            f=child(path.resolve().parent,name)
            need(f.suffix.lower() in ('.webp','.png') and hashlib.sha256(f.read_bytes()).hexdigest()==a['sha256'].get(name),
                 '人物透明帧与清单不匹配')
            cache[name]=image_id(f)
        return cache[name]
    frames=[ident(f) for f in a['frames']]
    need(len(set(frames))>1,'人物回放没有变化')
    lighting=receiver(actor)
    if lighting:
        actor['lighting']=lighting
    actor.pop('rig',None)
    actor['performance']=dict(canvas=a['canvas'],dest=rect,rect=a['rect'],frames=frames,
           base=ident(a['base']) if a.get('base') else None,fps=a['fps'],loop=a['loop'])


def showcase_info(file, shot, image_id):
    """A gallery is a reversible view of one shot. It never rewrites the layer stack."""
    cfg=read(file)
    need(isinstance(cfg,dict) and cfg.get('schema')==1,'展台需要 schema 1')
    sheets=cfg.get('sheets')
    need(isinstance(sheets,list) and 2<=len(sheets)<=8,'展台需要 2 到 8 组连续底片')
    groups=[]
    def label(s):
        need(isinstance(s,str) and 1<=len(s.strip())<=32,'展台名称需要 1 到 32 个字符')
        return s.strip()
    for group in sheets:
        need(isinstance(group,dict) and isinstance(group.get('layers'),list) and group['layers'],'展台分组不能为空')
        title=label(group.get('label'))
        groups.append(dict(label=title,en=label(group.get('en',title)),layers=group['layers']))
    need([i for g in groups for i in g['layers']]==[l['id'] for l in shot['layers']],
         '展台必须按原有顺序覆盖每层一次。请检查漏层、重叠和前后关系')
    back=child(Path(file).resolve().parent,cfg.get('back'))
    need(back.suffix.lower() in ('.webp','.png','.jpg'),'背面请用 PNG、WebP 或 JPG')
    if back.suffix.lower()=='.png':
        w,h,_=header(back)
        need(abs(w/h/(shot['canvas'][0]/shot['canvas'][1])-1)<.005,'背面比例须与正面相同')
    title=label(cfg.get('backLabel','背面'))
    return dict(sheets=groups,back=image_id(back),backLabel=title,backEn=label(cfg.get('backEn','Reverse')),
                backTime=label(cfg['backTime']) if 'backTime' in cfg else '')


def preview(files,output,title='场景预览',optimized=False,notes=None,master=False,story=None,full_textures=False,inspect=False,
            ambience=None,actor=None,screen=False,empty=False,showcase=None):
    album={'title':title, 'shots':[], 'rigs':{}, 'images':{}, 'studies':[]}
    def image_id(f):
        k=hashlib.sha256(f.read_bytes()).hexdigest()[:24]
        if k not in album['images']:
            album['images'][k]=inline_image(f)
        return k
    need(story is None or (not notes and not master),"试读页与选稿和母版渲染分开导出")
    need(not full_textures or ((story or screen) and optimized),"高分辨率纹理需要 --optimized 和 --story 或 --screen")
    need(not inspect or not (notes or story or master or full_textures),"逐层对照单独导出，可用 --optimized")
    need(not (ambience or actor or screen) or (len(files)==1 and not (inspect or notes or story)),
         '环境、表演与放映页使用一个独立镜头。拆层、试读和选稿分别导出')
    need(not empty or (screen and not actor),'空镜只用于独立放映页，无需载入表演')
    need(not showcase or screen,'展台需要 --screen')
    keys=set()
    for file in files:
        p,d,warnings=parse(file)
        need(d["id"] not in keys, "镜头 id 重复")
        keys.add(d["id"])
        for s in warnings:
            print("检查 ",s)
        if optimized or master:
            index=read(p.parent/'web'/'index.json')
            need(index["project"]==hashlib.sha256(p.read_bytes()).hexdigest(),'网页缓存过期，请重跑打包')
            if not story and not screen:
                d["cover"]=image_id(child(p.parent/'web',index["cover"]))
        if 'reference' in d and not master and not story and not inspect and not screen:
            original=child(p.parent,d['reference'])
            if optimized:
                info=index.get('reference',{})
                need(info.get('hash')==hashlib.sha256(original.read_bytes()).hexdigest(),'对照底图已变更，请重跑打包')
                original=child(p.parent/'web',info.get('file'))
                need(info.get('previewHash')==hashlib.sha256(original.read_bytes()).hexdigest(),'对照预览已变更，请重跑打包')
            d['comparison']=image_id(original)
        if ambience:
            from ambient import validate
            spec=read(ambience)
            validate(spec,d,True)
            need(spec.get('projectHash')==hashlib.sha256(p.read_bytes()).hexdigest(),'环境与镜头不符，先重新编译轨道')
            d['ambience']=spec
        if actor:
            performance(actor,d['layers'],image_id)
            for layer in d['layers']:
                cfg=layer.get('lighting')
                if not cfg or 'performance' not in layer:
                    continue
                if 'mask' in cfg:
                    mask=child(p.parent,cfg['mask'])
                    need(mask.suffix.lower()=='.png' and list(header(mask)[:2])==layer['performance']['canvas'],
                         '受光蒙版须与人物回放原画布等大，使用 PNG，禁止缩放')
                    cfg['mask']=image_id(mask)
                if 'driver' in cfg:
                    driver=cfg['driver']
                    matching=[e for e in d.get('ambience',{}).get('passes',[])
                              if (e['target'],e['type'])==(driver['target'],driver['type'])]
                    need(len(matching)==1,'找不到唯一的受光来源，请核对环境轨道或去掉 driver')
        if screen:
            d['screenEmpty']=bool(empty)
            performer=next((l.get('performance') for l in d['layers'] if l.get('performance')),None)
            if ambience:
                d['duration']=spec['duration']
            elif performer:
                d['duration']=len(performer['frames'])/performer['fps']
            if performer and ambience:
                cycles=spec['duration']*performer['fps']/len(performer['frames'])
                need(abs(cycles-round(cycles))<1e-6 and (cycles==1 or performer['loop']),
                     '请按原始表演时长或完整循环调整环境时长，不拉伸人物动作')
            if not empty:
                need(not any(l.get('effect')=='actor' and l.get('rig') for l in d['layers']) or performer,
                     '人物演出请用 --live2d 载入模型回放。仅看环境可用 --empty')
            else:
                people={l['id'] for l in d['layers'] if l.get('effect')=='actor'}
                while True:
                    drop={l['id'] for l in d['layers'] if l.get('parent') in people or people.intersection(l.get('requires',[]))}
                    if drop.issubset(people):
                        break
                    people.update(drop)
                d['layers']=[l for l in d['layers'] if l['id'] not in people]
                d.pop('line',None)
        for l in d['layers']:
            if screen and 'performance' in l:
                continue
            f=child(p.parent,l['file'])
            if optimized or master:
                info=index["layers"][l["id"]]
                need(info['hash']==hashlib.sha256(f.read_bytes()).hexdigest(),f"{l['id']} 缓存过期")
                if master:
                    l['effectRect']=info['rect']
                else:
                    playback=(story or screen) and not full_textures and 'read' in info
                    f=child(p.parent/'web',info['read' if playback else 'file'])
                    expected=info.get('readHash' if playback else 'previewHash')
                    need(expected and expected==hashlib.sha256(f.read_bytes()).hexdigest(), f"{l['id']} 网页图层缓存过期，请重跑打包")
                    l['rect']=info['rect']
            l['asset']=image_id(f)
            if inspect:
                l.pop('rig',None)
            if l.get('rig'):
                r=child(p.parent,l['rig']['file'])
                key=hashlib.sha256(r.read_bytes()).hexdigest()[:24]
                if key not in album['rigs']:
                    rig=read(r)
                    vector(rig.get("crop"),4,'人物面部裁切区域无效')
                    need(all(v>0 for v in rig['crop'][2:]),'人物面部尺寸无效')
                    need(isinstance(rig.get('open'),list) and rig['open'] and
                         all(isinstance(q,list) and len(q)==2 for q in rig['open']) and
                         isinstance(rig.get('mouth'),list) and rig['mouth'],'人物眼睛或口型序列无效')
                    used=[rig['brow'],*rig['mouth'],*(v for pair in rig['open'] for v in pair)]
                    need(all(type(v) is int and 0<=v<len(rig['tiles']) for v in used),'人物表情索引越界')
                    for tile in rig['tiles']:
                        need(isinstance(tile,list) and len(tile)==3,'人物图块尺寸无效')
                        vector(tile[:2],2,'人物图块坐标无效')
                    for uri in [rig['base']]+[t[2] for t in rig['tiles']]:
                        need(isinstance(uri,str) and re.match(r"^data:image/(png|webp|jpeg);base64,[A-Za-z0-9+/=]+$",uri),'人物只允许嵌入本地图像')
                    album["rigs"][key]=rig
                l['rig']['key']=key
        album['shots'].append(d)
    if notes:
        for item in read(notes):
            need(isinstance(item.get('title'),str) and isinstance(item.get('note'),str),'选稿需要 title 和 note')
            f=child(Path(notes).resolve().parent,item['file'])
            album['studies'].append(dict(title=item['title'],note=item['note'],asset=image_id(f)))
    def asset(name):
        return (SKILL/'assets'/name).read_text(encoding='utf-8')
    if story:
        album['story']=validate_story(read(story),album['shots'])
    name='screen' if screen else 'inspect' if inspect else 'reader' if story else 'stage'
    engine=(asset('ambient.js')+'\n' if ambience else '')+(asset('receiver.js')+'\n' if actor else '')+asset('stage.js')
    style=asset(name+'.css')
    if showcase:
        album['showcase']=showcase_info(showcase,album['shots'][0],image_id)
        style+='\n'+asset('showcase.css')
        engine+='\n'+asset('showcase.js')
    html=asset(name+'.html').replace('/*STYLE*/',style).replace('/*ENGINE*/',engine).replace('/*UI*/',asset('screen.js' if screen else 'inspect.js' if inspect else 'reader.js' if story else 'ui.js')).replace('<!--ALBUM-->',script_json(album))
    return atomic_text(output,html)


def align(dirs, output):
    """Publish a relative, relocatable plate viewer. Never open or edit a game project."""
    from urllib.parse import quote
    target=Path(output).resolve()
    need(target.suffix.lower()=='.html','试配页需要 .html')
    groups={}
    for d in dirs:
        base=Path(d).resolve()
        need(base.is_relative_to(target.parent),'请把试配页放在所有底片的共同上级目录内')
        mf=child(base,'manifest.json')
        m=read(mf)
        sid=m.get('scene')
        need(valid_id(sid) and m.get('order')=='bottom-first','需要由后向前的场景底片')
        plan=read(child(base,'layout.json'))
        need(plan.get('scene')==sid and isinstance(m.get('title'),str),'计划与底片不一致')
        vector(m.get('canvas'),2,'底片尺寸无效',True)
        vector(m.get('source'),2,'原图尺寸无效',True)
        w,h=m['canvas']
        sw,sh=m['source']
        need(0<w<=sw<=16384 and 0<h<=sh<=16384 and w*sh==sw*h,'画面比例不一致')
        plates=m['plates']
        need(isinstance(plates,list) and 1<=len(plates)<=256,'一个镜头需要 1 到 256 张底片')
        need(type(plan.get('amplitude')) in (float,int) and 0<=plan['amplitude']<=100,'幅度超出范围')
        need(len(plates)==len(plan['plates']),'底片数量不符')
        keys=set()
        items=[]
        for n,(q,v) in enumerate(zip(plates,plan['plates']),1):
            k=q['key']
            need(isinstance(k,str) and re.fullmatch(r'[a-zA-Z0-9_-]{1,50}',k)
                 and k.lower() not in keys,'底片标识无效或重复')
            keys.add(k.lower())
            need(type(q['distance']) in (int,float) and .1<=q['distance']<=100,'距离超出范围')
            need(isinstance(q['name'],str) and q['name'].strip() and isinstance(q['from'],list)
                 and q['from'] and all(valid_id(i) for i in q['from']),'缺少来源或名称')
            need((q['name'],k,q['distance'],q['from'])==(v['name'],v['key'],v['distance'],v['layers']),
                 '底片与原分组不符')
            name=q['file']
            need(name==f'{n:02d}-{k}.webp','底片编号不符')
            img=child(base,name)
            data=img.read_bytes()
            need(hashlib.sha256(data).hexdigest()==q['hash'],'文件内容已变动 '+name)
            need(data[:4]==b'RIFF' and data[8:12]==b'WEBP' and len(data)>25,'无效的 WebP '+name)
            if data[12:16]==b'VP8L' and data[20]==47:
                bits=int.from_bytes(data[21:25],'little')
                size=((bits&16383)+1,((bits>>14)&16383)+1)
            elif data[12:16]==b'VP8X' and not data[20]&2:
                size=(1+int.from_bytes(data[24:27],'little'),1+int.from_bytes(data[27:30],'little'))
            else:
                raise Invalid('需要静态无损底片 '+name)
            need(size==(w,h),'实际 WebP 尺寸不符 '+name)
            deps=q.get('requires')
            need(isinstance(deps,list) and all(isinstance(d,str) for d in deps),'缺少承托关系，请用当前版本重新导出')
            need(type(v.get('keepSeparate',False)) is bool,'keepSeparate 需要布尔值')
            items.append(dict(key=k,name=q['name'],distance=q['distance'],layers=q['from'],requires=deps,keepSeparate=v.get('keepSeparate',False),
                              file=name))
        pending={x['key']:set(x['requires']) for x in items}
        while pending:
            ready={k for k,v in pending.items() if not v}
            need(ready,'底片承托缺失或产生循环，请检查投影与前景')
            pending={k:v-ready for k,v in pending.items() if k not in ready}
        locks=m.get('motionLocks')
        if 'motionLocks' in m:
            need(isinstance(locks,list),'运动组记录格式错误')
            used=set()
            distances={item['key']:item['distance'] for item in items}
            for lock in locks:
                need(isinstance(lock,list) and len(lock)>1 and all(isinstance(k,str) and k in keys for k in lock)
                     and len(lock)==len(set(lock)) and used.isdisjoint(lock),'运动组含未知或重复底片')
                need(len({distances[k] for k in lock})==1,'运动组内距离不一致')
                used.update(lock)
        group=groups.setdefault(sid,dict(title=m['title'],scene=sid,plates=items,locks=locks,amplitude=plan['amplitude'],
                                          source=m['source'],hash=m['referenceHash'],versions=[]))
        need(group['source']==m['source'] and group['hash']==m['referenceHash'] and
             group['plates']==items and group['locks']==locks and group['amplitude']==plan['amplitude'],'同镜头不同尺寸的版本不一致')
        need(all(z['w']!=w for z in group['versions']),'同一镜头有重复尺寸')
        relative=base.relative_to(target.parent).as_posix()
        group['versions'].append(dict(w=w,h=h,dir=quote(relative,safe='/')+'/'))
        group['versions'].sort(key=lambda z:z['w'])
    need(groups,'请提供至少一个底片目录')
    def asset(n):
        return (SKILL/'assets'/('align.'+n)).read_text(encoding='utf-8')
    html=asset('html').replace('/*STYLE*/',asset('css')).replace('/*APP*/',asset('js'))
    return atomic_text(target,html.replace('<!--MEDIA-->',script_json(list(groups.values()))))


def cli():
    ap=argparse.ArgumentParser(description=__doc__)
    opts=ap.add_subparsers(dest='mode',required=True)
    make=opts.add_parser('assemble')
    make.add_argument('recipe',type=Path)
    make.add_argument('--out',type=Path,required=True)
    runtime=opts.add_parser('planes',help='按连续的原层顺序整理游戏用背景，写入一个新的独立目录')
    runtime.add_argument('project',type=Path)
    runtime.add_argument('plan',type=Path)
    runtime.add_argument('--out',type=Path,required=True)
    runtime.add_argument('--width',type=int)
    compact=opts.add_parser('compact',help='合并可同移、连续且无需单独控制的底片。保留原计划与 PSD')
    compact.add_argument('project',type=Path)
    compact.add_argument('plan',type=Path)
    compact.add_argument('--out',type=Path,required=True)
    calibration=opts.add_parser('align',help='导出可移植的底片试配页，按承托关系控制显隐')
    calibration.add_argument('dirs',nargs='+',type=Path)
    calibration.add_argument('--out',type=Path,required=True)
    check=opts.add_parser('check')
    check.add_argument('projects',type=Path,nargs='+')
    join=opts.add_parser('continuity',help='检查连续结构、分组计划和 Studio 回读的实际距离')
    join.add_argument('project',type=Path)
    for key in ('plan','runtime','bindings','out'):
        join.add_argument('--'+key,type=Path)
    join.add_argument('--width',type=int,default=1920)
    join.add_argument('--strict',action='store_true',help='对未说明的附着物独立运动也停止验收')
    measure=opts.add_parser('measure',help='用同机位实机截图测量滑移，需 cv2、numpy')
    measure.add_argument('spec',type=Path)
    measure.add_argument('--out',type=Path,required=True)
    live=opts.add_parser('live',help='用已安装的 live 采样环境曲线，人物和镜头独立')
    live.add_argument('project',type=Path)
    live.add_argument('plan',type=Path)
    live.add_argument('--live-root',type=Path,default=Path(os.getenv('LIVE_SKILL_ROOT') or SKILL.parent/'live'))
    live.add_argument('--out',type=Path,required=True)
    view=opts.add_parser('preview')
    view.add_argument('projects',nargs='+',type=Path)
    view.add_argument('--out',type=Path,required=True)
    view.add_argument('--title',default='场景预览')
    view.add_argument('--ambience',type=Path,help='已编译的环境轨道')
    view.add_argument('--live2d',type=Path,help='独立人物的透明表演清单')
    view.add_argument('--screen',action='store_true',help='单镜头放映页，环境和人物可单独开关')
    view.add_argument('--showcase',type=Path,help='给 --screen 加旋转、翻面和分层展台，传入展台 JSON')
    view.add_argument('--empty',action='store_true',help='只导出环境，不载入人物表演')
    format_mode=view.add_mutually_exclusive_group()
    format_mode.add_argument('--optimized',action='store_true')
    format_mode.add_argument('--master',action='store_true')
    view.add_argument('--studies',type=Path)
    view.add_argument('--inspect',action='store_true',help='按原画坐标点选图层，拖动滑杆检查撤层前后')
    view.add_argument('--full-textures',action='store_true',help='采用原尺寸 WebP 纹理供竖屏取景')
    view.add_argument('--story',type=Path,help='独立的视觉小说试读清单，与工具画册分开导出')
    for cmd in ('pack','audit','psd'):
        sub=opts.add_parser(cmd)
        sub.add_argument('projects',type=Path,nargs='+')
    a=ap.parse_args()
    if a.mode=='live':
        from ambient import compile_passes
        src,project,_=parse(a.project)
        need(a.out.suffix.lower()=='.json' and not a.out.exists(),'请给环境轨道一个新 JSON 文件名')
        data=compile_passes(read(a.plan),project,src,a.live_root)
        print(atomic_text(a.out,json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n'))
        return
    if a.mode=='measure':
        from measure import measure as compare_frames
        need(a.out.suffix.lower()=='.json' and a.out.resolve()!=a.spec.resolve(),'请给报告单独的 JSON 路径')
        report=compare_frames(a.spec.resolve().parent,read(a.spec))
        print(atomic_text(a.out,json.dumps(report,ensure_ascii=False,indent=2)+'\n'))
        need(not report['errors'],'\n'.join(report['errors']))
        return
    if a.mode=='continuity':
        src,p,_=parse(a.project)
        files=(a.plan,a.runtime,a.bindings)
        report=continuity.audit(p,valid_id,*(read(f) if f else None for f in files),width=a.width,strict=a.strict)
        text=json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)
        if a.out:
            need(a.out.suffix.lower()=='.json' and a.out.resolve() not in [src,*[f.resolve() for f in files if f]],'请给报告单独的 JSON 路径')
            print(atomic_text(a.out,text+'\n'))
        else:
            print(text)
        need(not report['errors'],'\n'.join(report['errors']))
        return
    if a.mode=='align':
        print(align(a.dirs,a.out))
        return
    if a.mode=='compact':
        node=shutil.which('node')
        need(node,'底片规划需要 Node.js')
        project,_,_=parse(a.project)
        need(a.out.suffix.lower()=='.json' and not a.out.exists(),'请为精简计划指定新的 JSON 文件')
        script=SKILL/'scripts'/'planes.cjs'
        code="""const fs=require('node:fs'),read=f=>JSON.parse(fs.readFileSync(f,'utf8').replace(/^\\uFEFF/,''))
const [script,proj,plan]=process.argv.slice(1)
process.stdout.write(JSON.stringify(require(script).compact(read(proj),read(plan))))"""
        run=subprocess.run([node,'-e',code,str(script),str(project),str(a.plan.resolve())],stdout=subprocess.PIPE)
        need(run.returncode==0,'原计划未通过检查，请先修复接点和分组')
        new=json.loads(run.stdout)
        print(len(read(a.plan)['plates']),'→',len(new['plates']),'张底片')
        print(atomic_text(a.out,json.dumps(new,ensure_ascii=False,indent=2)+'\n'))
        return
    if a.mode=='planes':
        node=shutil.which('node')
        need(node,'背景导出需要 Node.js')
        project,_,_=parse(a.project)
        args=[node,str(SKILL/'scripts'/'planes.cjs'),str(project),str(a.plan),str(a.out)]
        if a.width is not None:
            args.append(str(a.width))
        need(subprocess.run(args).returncode==0,'请检查分层计划、画布和输出位置。')
        return
    if a.mode=='assemble':
        node=shutil.which('node')
        need(node,'合成需要 Node.js')
        result=subprocess.run([node,str(SKILL/'scripts'/'assemble.cjs'),str(a.recipe),str(a.out)],
                              env={**os.environ,'SCENE_PYTHON':sys.executable})
        need(result.returncode==0,'没有覆盖正式素材。检查清单后重试。')
        return
    if a.mode=='preview':
        need(a.out.suffix.lower()=='.html','预览输出须为 .html')
        print(preview(a.projects,a.out,a.title,a.optimized,a.studies,a.master,a.story,a.full_textures,a.inspect,
                      a.ambience,a.live2d,a.screen,a.empty,a.showcase))
        return
    for f in a.projects:
        src,proj,messages=parse(f)
        for s in messages:
            print('检查 ',s)
        print(f"{proj['title']} · {len(proj['layers'])} 层 · 坐标和依赖已检查",flush=True)
        if a.mode=='check':
            risks=continuity.review(proj)
            if risks:
                print('请复核附着点的相对运动', '、'.join(' / '.join(pair) for pair in risks))
            if proj.get('protectedRegions'):
                print('原画保护区将在 audit、pack、psd 或 planes 时检查像素。')
        if a.mode!='check':
            node=shutil.which("node")
            need(node, "深度验收和制图需要 Node.js，先运行 install.py 检查")
            result=subprocess.run([node,str(SKILL/'scripts'/'package.cjs'),a.mode,str(src)])
            need(result.returncode==0,'检查输出，修正失败项后重新运行')


if __name__=='__main__':
    try:
        cli()
    except (OSError,ValueError,KeyError,TypeError) as e:
        sys.exit(f"无法完成：{e}")
