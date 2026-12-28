"""Measure relative translation of real left/right captures. Does not render images."""
from __future__ import annotations
import math
from pathlib import Path
from continuity import require


def measure(root, spec):
    try:
        import cv2 as cv
        import numpy as np
    except ImportError as exc:
        raise ValueError("实机图像测量需要可导入 cv2 和 numpy 的 Python，可复用已有图像环境") from exc
    root=Path(root).resolve()
    require(isinstance(spec,dict),"测量计划需要对象")
    frames=spec.get("frames")
    require(isinstance(frames,list) and len(frames)==2,"需要左、右两个视角的截图")
    def read(name):
        require(isinstance(name,str) and name and ":" not in name and "\\" not in name and not Path(name).is_absolute(),"请提供测量目录内的相对路径")
        path=(root/name).resolve()
        require(path.is_relative_to(root) and path.is_file() and path.suffix.lower() in {".png",".jpg",".jpeg",".webp"},"截图不存在或越界")
        im=cv.imdecode(np.frombuffer(path.read_bytes(),dtype=np.uint8),cv.IMREAD_GRAYSCALE)
        require(im is not None and im.size<=67108864,"截图解码失败或过大")
        return im
    left,right=map(read,frames)
    require(left.shape==right.shape,"截图尺寸不一致，须固定窗口和镜头")
    h,w=left.shape
    def dims(a,n):
        return isinstance(a,list) and len(a)==n and all(type(v) is int and v>=0 for v in a)
    search=spec.get("search")
    require(dims(search,2) and 0<search[0]<w and 0<search[1]<h,"search 需要横纵最大匹配半径")
    dx,dy=search
    groups=spec.get("groups")
    require(isinstance(groups,list) and groups,"至少提供一组结构标记")
    def threshold(k,d):
        v=spec.get(k,d)
        require(type(v) in (int,float) and math.isfinite(v) and 0<v<=max(w,h),k+" 无效")
        return v
    tolerance=threshold("maxSlip",1.25)
    movement=threshold("minTravel",3)
    parallax=threshold("minParallax",2)
    errors=[]
    report=dict(canvas=[w,h],frames=frames,groups={},errors=errors)
    def match(rect):
        require(dims(rect,4),"标记需要左图像素坐标 [x,y,宽,高]")
        x,y,r,s=rect
        require(r>=10 and s>=10 and x+r<=w and y+s<=h,"标记过小或越界")
        patch=left[y:y+s,x:x+r]
        require(patch.std()>=4,"标记缺少清晰纹理，请换一个特征点")
        u,v=max(0,x-dx),max(0,y-dy)
        field=cv.matchTemplate(right[v:y+s+dy,u:x+r+dx],patch,cv.TM_CCOEFF_NORMED)
        _,peak,_,(i,j)=cv.minMaxLoc(field)
        require(0<i<field.shape[1]-1 and 0<j<field.shape[0]-1,"匹配触及搜索边界，请增大搜索区或更换标记")
        def sub(a,b,c):
            a,b,c=map(float,(a,b,c))
            return .5*(a-c)/(a-2*b+c) if a+c<2*b else 0
        shift=[round(float(u+i-x+sub(*field[j,i-1:i+2])),3),round(float(v+j-y+sub(*field[j-1:j+2,i])),3)]
        field[max(0,j-3):j+4,max(0,i-3):i+4]=-1
        margin=float(peak-field.max())
        require(peak>=.82 and margin>.015,"匹配过弱或有多个近似峰，请避开反光、角色、字幕或重复纹理")
        return dict(rect=rect,shift=shift,peak=round(peak,4),margin=round(margin,4))
    shifts={}
    for group in groups:
        require(isinstance(group,dict) and isinstance(group.get("id"),str) and group["id"] and group["id"] not in report["groups"],"测量组名缺失或重复")
        key=group["id"]
        regions=group.get("regions")
        require(isinstance(regions,dict) and regions and (len(regions)>1 or group.get("control") is True),"连续结构至少取两个标记，独立对照物设 control 为 true")
        row=report["groups"][key]={"regions":{}}
        for name,rect in regions.items():
            try:
                row["regions"][name]=match(rect)
            except ValueError as exc:
                errors.append(f"{key}/{name} 无法判读，{exc}")
        loc=[item["shift"] for item in row["regions"].values()]
        if not loc:
            continue
        shifts[key]=np.median(loc,axis=0).tolist()
        slip=max(math.dist(a,b) for a in loc for b in loc)
        row["maxSlip"]=round(slip,3)
        if slip>tolerance:
            errors.append(f"{key} 标记相对滑移约 {slip:.2f}px")
    require(any(len(g["regions"])>=2 and not g.get("control") for g in groups),"请标记一处连续结构")
    if max((math.hypot(*q) for q in shifts.values()),default=0)<movement:
        errors.append("两张截图的位移不足，请实际横移后重新取样")
    controls=[k["id"] for k in groups if k.get("control")]
    if controls:
        for key in controls:
            relative=max((math.dist(shifts[key],q) for n,q in shifts.items() if n not in controls and key in shifts),default=0)
            report["groups"][key]["relativeTravel"]=round(relative,3)
            if relative<parallax:
                errors.append(f"{key} 与主结构的相对位移不足，无法确认保留了视差")
    else:
        report["note"]="没有独立远近对照物，只能检查接缝。"
    return report
