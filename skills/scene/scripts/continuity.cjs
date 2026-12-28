'use strict'
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path')
const plane=l=>JSON.stringify(l.pins?['pins',l.pins]:l.plane?[l.plane[0],l.plane[1]??0,l.plane[2]??0]:null)
const moving=new Set(['actor','leaves','branch','drape','bloom','near','reflection','cloud','drizzle','shower'])
// A rigid native plate can combine multiple edit layers. Carry the transitive
// lock set to the tuning page, even when the pieces share no visibility edge.
function locks(p,list){
 const members=new Map(),nodes=new Map(p.layers.map(l=>[l.id,l]))
 const owner=new Map(list.flatMap(g=>g.layers.map(id=>[id,g])))
 const clusters=new Map(list.map(g=>[g.key,new Set([g.key])]))
 function unite(ids){
  const groups=ids.map(k=>owner.get(k)).filter(Boolean)
  if(groups.length<2)return
  assert(groups.every(q=>q.distance===groups[0].distance),'连续结构必须同距 '+ids.join(' / '))
  const union=new Set(groups.flatMap(q=>[...clusters.get(q.key)]))
  for(const k of union)clusters.set(k,union)
 }
 for(const layer of p.layers){
  if(layer.motionGroup){
   if(!members.has(layer.motionGroup))members.set(layer.motionGroup,[])
   const group=members.get(layer.motionGroup)
   assert(!moving.has(layer.effect)&&(!group.length||plane(nodes.get(group[0]))===plane(layer)),
          '独立形变或运动面不一致 '+layer.id)
   group.push(layer.id)
  }
  const host=nodes.get(layer.parent)
  if(host&&(layer.follow||layer.contacts?.length||plane(layer)===plane(host)))unite([host.id,layer.id])
 }
 for(const ids of members.values())unite(ids)
 for(const seam of p.joins||[])unite(seam.layers)
 return [...new Set(clusters.values())].filter(t=>t.size>1).map(t=>[...t].sort()).sort((a,b)=>a[0].localeCompare(b[0]))
}

// Only compare rectangles explicitly declared unchanged. This catches a fake
// patch shared by ALL export variants which an export-vs-master diff misses.
async function protect(p,root,ctx){
 const report=[],[w,h]=p.canvas
 if(!p.protectedRegions?.length)return report
 const sharp=require('./deps.cjs').dep('sharp')
 for(const area of p.protectedRegions){
  const [x,y,width,height]=area.rect,tol=area.tolerance??4
  const source=fs.realpathSync(path.resolve(root,area.source)),rel=path.relative(fs.realpathSync(root),source)
  assert(!path.isAbsolute(rel)&&!rel.startsWith('..'+path.sep),'保护区源图越界')
  const img=sharp(source,{limitInputPixels:268435456})
  const meta=await img.metadata()
  assert(meta.width===w&&meta.height===h&&x>=0&&y>=0&&x+width<=w&&y+height<=h,'保护区须同坐标')
  const original=await img.extract({left:x,top:y,width,height}).toColourspace('srgb').ensureAlpha().raw().toBuffer()
  const actual=ctx.getImageData(x,y,width,height).data
  let max=0,count=0,worst=[x,y]
  for(let i=0;i<actual.length;i+=4){
   const delta=Math.max(...[0,1,2,3].map(k=>Math.abs(actual[i+k]-original[i+k])))
   if(delta>max){max=delta;worst=[x+i/4%width,y+Math.floor(i/4/width)]}
   if(delta>tol)count++
  }
  if(count)throw Error('原画保护区 '+area.id+' 有 '+count+' 个像素超出容差 '+tol+'，峰值 '+max+' 位于 '+worst.join(',')+'。检查切线、补片和叠色')
  report.push({id:area.id,rect:area.rect,tolerance:tol,max,worst,overTolerance:count})
 }
 return report
}
// Verify that every tagged layer actually exists at a marked join. Coordinates
// refer to the design canvas; crop offsets are removed only when sampling.
function support(p,l,read){
 const [ox,oy,w,h]=l.rect||[0,0,...p.canvas]
 const rows=[]
 for(const q of p.joins||[]){
  if(q.radius===undefined||!q.layers.includes(l.id))continue
  assert(Number.isInteger(q.radius)&&q.radius>=0&&q.radius<=64,'接缝检查半径无效')
  for(const [x,y] of q.points){
   const u=Math.round(x)-ox,v=Math.round(y)-oy,r=q.radius
   const left=Math.max(0,u-r),top=Math.max(0,v-r),right=Math.min(w,u+r+1),bottom=Math.min(h,v+r+1)
   let min=Infinity
   if(left<right&&top<bottom){
    const alpha=read(left,top,right-left,bottom-top)
    for(let j=top;j<bottom;j++)for(let i=left;i<right;i++)
     if(alpha(i-left,j-top)>16)min=Math.min(min,Math.hypot(i-u,j-v))
   }
   assert(min<=r,'接缝 '+q.id+' 的 '+l.id+' 在 ('+x+','+y+') 附近没有有效像素，请重查坐标或补全素材')
   rows.push({join:q.id,layer:l.id,point:[x,y],nearest:+min.toFixed(2)})
  }
 }
 return rows
}
module.exports={locks,protect,support}
