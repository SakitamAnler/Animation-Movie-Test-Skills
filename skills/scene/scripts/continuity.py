"""Geometry checks in original pixels and in a rigid-plate game export.

A PSD folder controls editing. A motionGroup controls camera motion.
An extra visibility requirement never establishes a spatial constraint.
"""
from __future__ import annotations
from collections import defaultdict
import math


def require(test, reason):
    if not test:
        raise ValueError(reason)


def at(layer, x, y, w, h):
    if layer.get("pins"):
        for (u, a), (v, b) in zip(layer["pins"], layer["pins"][1:]):
            if x <= v:
                return a + (b-a)*(x-u)/(v-u)
    a,b,c = layer["plane"] if len(layer["plane"]) == 3 else [layer["plane"][0], 0, 0]
    return a + b*x/w + c*y/h


def field(layer):
    if "pins" in layer:
        return ("pins", layer["pins"])
    a = layer["plane"]
    return ("plane", a if len(a) == 3 else [a[0], 0, 0])


def linked(layer, host):
    return bool(layer.get("follow") or layer.get("contacts") or field(layer) == field(host))


def dial(layer, layers):
    # Same ownership as assets/stage.js. The parent graph is already acyclic.
    while True:
        if "motionGroup" in layer:
            return ("group", layer["motionGroup"])
        parent = layers.get(layer.get("parent"))
        if not parent or not linked(layer, parent):
            return ("layer", layer["id"])
        layer = parent


def membership(p):
    result = defaultdict(list)
    for layer in p["layers"]:
        if "motionGroup" in layer:
            result[layer["motionGroup"]].append(layer["id"])
    return dict(result)


def sample(points, layers):
    # Plane differences are affine on every segment between consecutive pins.
    # Check inner knot crossings, including a bend whose endpoints coincide.
    xs = {v[0] for layer in layers for v in layer.get("pins", [])}
    yield from points
    for (a,b), (u,v) in zip(points, points[1:]):
        for x in sorted(xs):
            if min(a,u) < x < max(a,u):
                yield x, b+(v-b)*(x-a)/(u-a)


MOVING = {"actor", "leaves", "branch", "drape", "bloom", "near", "reflection", "cloud", "drizzle", "shower"}


def source(p, valid_id):
    """Validate declared locks and continuous joins. Never infer a lock from PSD order."""
    w,h = p["canvas"]
    layers = {layer["id"]:layer for layer in p["layers"]}
    for key, layer in layers.items():
        if "motionGroup" in layer:
            require(valid_id(layer["motionGroup"]), f"{key} 的 motionGroup 无效")
        if "motionReason" in layer:
            require(isinstance(layer["motionReason"], str) and layer["motionReason"].strip(), f"{key} 缺少独立移动理由")
    for group, members in membership(p).items():
        require(len(members) >= 2, f"运动组 {group} 只有一个成员，请移除多余分组")
        lead = layers[members[0]]
        for key in members:
            layer = layers[key]
            require(field(lead) == field(layer), f"运动组 {group} 的 {members[0]} 与 {key} 位移面或锚点不一致")
            require(layer.get("effect") not in MOVING, f"运动组 {group} 中 {key} 的独立形变会拉开接缝，请只让游离部分运动")
            host = layers.get(layer.get("parent"))
            if host and linked(layer,host):
                require(host.get("motionGroup") == group, f"{key} 与承托层 {host['id']} 共用接点，须归入同一运动组")
    joins = p.get("joins", [])
    require(isinstance(joins, list), "joins 需要接缝数组")
    seen, rows = set(), []
    for q in joins:
        require(isinstance(q, dict) and valid_id(q.get("id")) and q["id"] not in seen, "重复或无效的接缝 id")
        name = q["id"]
        seen.add(name)
        if "radius" in q:
            require(type(q["radius"]) is int and 0<=q["radius"]<=64, f"接缝 {name} 的像素检查半径应为 0 到 64")
        keys, points = q.get("layers"), q.get("points")
        require(isinstance(keys,list) and len(keys)>=2 and all(isinstance(k,str) and k in layers for k in keys)
                and len(keys)==len(set(keys)), f"接缝 {name} 需要至少两个不同的已知图层")
        require(isinstance(points,list) and 2<=len(points)<=512, f"接缝 {name} 至少标注首尾两点")
        for r in points:
            require(isinstance(r,list) and len(r)==2 and all(type(n) in (int,float) and math.isfinite(n) for n in r)
                    and 0<=r[0]<=w and 0<=r[1]<=h, f"接缝 {name} 坐标越界")
        require(len({tuple(t) for t in points})>=2, f"接缝 {name} 不能只重复一个点")
        parts = [layers[k] for k in keys]
        require(not any(l.get("effect") in MOVING for l in parts), f"接缝 {name} 受到独立形变影响")
        peak, where, count = 0, points[0], 0
        for x,y in sample(points,parts):
            values = [at(l,x,y,w,h) for l in parts]
            delta = max(values)-min(values)
            count += 1
            if delta > peak:
                peak, where = delta, [x,y]
        require(peak<=1.25, f"接缝 {name} 在 {where} 单侧偏移 {peak:.2f}px，检查首尾和中段的位移面")
        require(len({dial(l,layers) for l in parts})==1, f"接缝 {name} 的幅度滑杆可分离，请设置 motionGroup 或共享接点")
        rows.append(dict(id=name,layers=keys,samples=count,maxSourceDrift=round(peak,6),worstPoint=where))
    return rows


def review(p):
    """Flag an unreviewed structural edge without silently binding a loose object."""
    layers = {l["id"]:l for l in p["layers"]}
    risks = []
    for l in p["layers"]:
        host = layers.get(l.get("parent"))
        if not host or l.get("motionReason") or l.get("contacts"):
            continue
        if field(l)==field(host) and l.get("effect") not in MOVING:
            continue
        if any(l["id"] in q["layers"] and host["id"] in q["layers"] for q in p.get("joins",[])):
            continue
        risks.append([host["id"],l["id"]])
    return risks


def plate_locks(p, plates):
    """Transitive closure, including plates combining pieces of multiple structures."""
    owner = {k:t["key"] for t in plates for k in t["layers"]}
    sets = {t["key"]:{t["key"]} for t in plates}
    def join(keys):
        keys = {owner[k] for k in keys if k in owner}
        if not keys:
            return
        merged = set.union(*(sets[k] for k in keys))
        for k in merged:
            sets[k] = merged
    by_id = {l["id"]:l for l in p["layers"]}
    for ids in membership(p).values():
        join(ids)
    for seam in p.get("joins",[]):
        join(seam["layers"])
    for l in p["layers"]:
        host = by_id.get(l.get("parent"))
        if host and linked(l,host):
            join([l["id"],host["id"]])
    return [list(group) for group in sorted({tuple(sorted(v)) for v in sets.values() if len(v)>1})]


def distance(x):
    return type(x) in (int,float) and .1<=x<=100


def audit(p, valid_id, plan=None, runtime=None, bindings=None, width=1920, strict=False):
    rows = source(p,valid_id)
    flags = review(p)
    result = dict(scene=p["id"],motionGroups=membership(p),joins=rows,review=flags,errors=[])
    errors = result["errors"]
    if strict and flags:
        errors.append("待核对附着关系 " + "、".join(" / ".join(q) for q in flags))
    if plan is None:
        require(runtime is None and bindings is None, "实机回读需要 --plan")
        return result
    require(1<=width<=65536, "验收宽度无效")
    require(isinstance(plan,dict) and plan.get("scene")==p["id"], "计划与镜头不符")
    amp = plan.get("amplitude")
    require(type(amp) in (int,float) and 0<=amp<=100, "幅度无效")
    plates = plan.get("plates")
    require(isinstance(plates,list) and 1<=len(plates)<=256, "底片计划无效")
    keys = []
    for plate in plates:
        require(isinstance(plate,dict) and isinstance(plate.get("key"),str) and plate["key"] and plate["key"] not in keys
                and distance(plate.get("distance")) and isinstance(plate.get("layers"),list) and plate["layers"], "底片标识、距离或成员无效")
        keys.append(plate["key"])
    active = [l["id"] for l in p["layers"] if l.get("visible",True) and l.get("effect")!="actor"]
    require([k for t in plates for k in t["layers"]]==active, "计划须按顺序覆盖全部可见环境图层")
    expected = {t["key"]:t["distance"] for t in plates}
    locks = plate_locks(p,plates)
    result.update(width=width,amplitude=amp,locks=locks)
    def assess(values,tag):
        reports = []
        for members in locks:
            ds = [values[k] for k in members]
            drift = (1/min(ds)-1/max(ds))*2*width*amp/100
            reports.append(dict(keys=members,distances=ds,estimatedSweepPx=round(drift,4)))
            if min(ds)!=max(ds):
                errors.append(f"{tag} 同一连接面出现不同距离 {' / '.join(members)}，水平往返预计相差 {drift:.2f}px")
        result[tag] = reports
    assess(expected,"plan")
    require((runtime is None)==(bindings is None), "--runtime 和 --bindings 必须同时提供")
    if runtime is None:
        return result
    scenes = runtime.get("scenes",[]) if isinstance(runtime,dict) else []
    require(isinstance(bindings,dict) and isinstance(bindings.get("scene"),str) and isinstance(scenes,list), "需要 Studio 的场景回读和绑定表")
    match = [s for s in scenes if isinstance(s,dict) and s.get("id")==bindings["scene"]]
    require(len(match)==1 and isinstance(match[0].get("layers"),list), "回读中没有唯一的目标场景")
    ids = bindings.get("plates")
    require(isinstance(ids,dict) and set(ids)==set(keys) and all(isinstance(i,str) and i for i in ids.values())
            and len(set(ids.values()))==len(keys), "绑定表必须逐一对应计划 key 与 Studio 图层 id")
    live = match[0]["layers"]
    require(all(isinstance(l,dict) and isinstance(l.get("id"),str) for l in live), "回读缺少图层 id")
    index = {l["id"]:l for l in live}
    require(len(index)==len(live) and all(i in index for i in ids.values()), "回读缺少已绑定图层或图层重复")
    bound = {key:index[ids[key]] for key in keys}
    require(all(distance(l.get("distance")) for l in bound.values()), "实际距离缺失或越界")
    result["revision"] = match[0].get("revision")
    result["extraLayers"] = [l["id"] for l in live if l["id"] not in ids.values()]
    if [l["id"] for l in live if l["id"] in ids.values()]!=[ids[k] for k in keys]:
        errors.append("实际遮挡顺序偏离底片计划")
    for key, layer in bound.items():
        if layer["distance"]!=expected[key]:
            errors.append(f"{key} 距离应为 {expected[key]}，实机为 {layer['distance']}")
    for members in locks:
        first = bound[members[0]]
        if any(bound[k].get("offset")!=first.get("offset") or bound[k].get("depthMap") for k in members):
            errors.append("连接面有不同偏移或额外深度变形，须逐帧复核 " + " / ".join(members))
    assess({key:l["distance"] for key,l in bound.items()},"runtime")
    return result
