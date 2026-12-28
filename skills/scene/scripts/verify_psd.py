"""Compare PSD content, not just its saved thumbnail. Requires psd-tools, Pillow, NumPy."""
from pathlib import Path
import sys
import json
import numpy as np
from PIL import Image
from psd_tools import PSDImage
from scene import parse


def verify(source):
    path,p,_=parse(source)
    folder=path.parent
    psd=PSDImage.open(folder/'scene.psd')
    if tuple(psd.size)!=tuple(p['canvas']):
        raise ValueError("画布尺寸变化")
    leaves=[]
    for g in psd:
        if not g.is_group():
            raise ValueError("顶层只能有图组")
        if g.visible:
            leaves.extend((g.name,l) for l in g)
    if len(leaves)!=len(p['layers']):
        raise ValueError("工作层数量变化")
    result=[]
    for (g,layer),meta in zip(leaves,p['layers']):
        if layer.name!=meta['name'] or g!=meta['group'] or layer.visible!=meta.get('visible',True):
            raise ValueError(f"{layer.name} 组、名称、可见性或顺序有误")
        expect=Image.open(folder/meta["file"]).convert("RGBA")
        a,b=meta.get('rect',[0,0])[:2]
        left,top,right,bottom=layer.bbox
        orig=expect.crop((left-a,top-b,right-a,bottom-b))
        if expect.getchannel('A').getbbox()!=(left-a,top-b,right-a,bottom-b):
            raise ValueError(f"{layer.name} 裁切坐标不一致")
        A=np.asarray(orig,dtype=np.uint8)
        B=np.asarray(layer.topil().convert("RGBA"),dtype=np.uint8)
        if not np.array_equal(A[:,:,3],B[:,:,3]) or np.any(np.any(A[:,:,:3]!=B[:,:,:3],axis=2)&(A[:,:,3]>0)):
            raise ValueError(f"{layer.name} 有效像素改动")
        result.append(meta['id'])
    check=Image.open(folder/'neutral.png').convert('RGB')
    preview=psd.topil().convert('RGB')
    diff=np.abs(np.asarray(check,dtype=np.int16)-np.asarray(preview,dtype=np.int16))
    if diff.max()>1:
        raise ValueError("嵌入的合成预览与导出 PNG 不符")
    report=dict(canvas=psd.size,groups=len(psd),pixel_matched_layers=result,composite_max=int(diff.max()))
    (folder/'checks'/'psd-pixels.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f"{p['title']} · {len(psd)} 组，{len(result)} 层可见像素及 alpha 与原位 PNG 一致，预览最大误差 {diff.max()}")


if __name__=='__main__':
    if len(sys.argv)<2:
        sys.exit('verify_psd.py <project directory> [...]')
    for root in sys.argv[1:]:
        verify(root)
