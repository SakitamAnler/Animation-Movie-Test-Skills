'use strict'
// Export contiguous backing plates for an editor that moves each image rigidly.
// The calling Python command has checked layer assets, dependencies and geometry.
const {dep}=require('./deps.cjs')
const sharp=dep('sharp')
const {createCanvas,loadImage}=dep('@napi-rs/canvas')
const path=require('node:path'),fs=require('node:fs'),crypto=require('node:crypto')
const assert=require('node:assert/strict')
const {locks,protect,support}=require('./continuity.cjs')
const digest=b=>crypto.createHash('sha256').update(b).digest('hex')
const read=file=>JSON.parse(fs.readFileSync(file,'utf8').replace(/^\uFEFF/,''))
const surface=(w,h)=>createCanvas(w,h).getContext('2d')
function layout(p,plan){
 const list=plan.plates
 assert(plan.scene===p.id&&Array.isArray(list)&&list.length>=1&&list.length<=256,'需要本场景的底片计划')
 assert(Number.isFinite(plan.amplitude)&&plan.amplitude>=0&&plan.amplitude<=100,'鼠标幅度应为 0 到 100 的百分数')
 const names=new Set(),owners=new Map()
 const layers=p.layers.filter(l=>l.visible!==false&&l.effect!=='actor')
 assert(layers.length&&layers[0]===p.layers[0],'计划须有独立底片')
 assert.deepEqual(list.flatMap(o=>o.layers),layers.map(l=>l.id),'计划须从底到前连续覆盖全部可见环境层，不能交叉、重复或跳层')
 for(const g of list){
  assert(/^[a-zA-Z0-9_-]{1,50}$/.test(g.key)&&g.name?.trim()&&!names.has(g.key.toLowerCase()),'缺少板名或 key 重复')
  names.add(g.key.toLowerCase())
  assert(Array.isArray(g.layers)&&g.layers.length>0,'不能有空板')
  assert(g.keepSeparate===undefined||typeof g.keepSeparate==='boolean','keepSeparate 应为布尔值')
  assert(Number.isFinite(g.distance)&&g.distance>=.1&&g.distance<=100,'distance 应在 0.1 到 100')
  for(const id of g.layers)owners.set(id,g)
 }
 for(const l of layers){
  const host=owners.get(l.parent),g=owners.get(l.id)
  for(const k of [l.parent,...(l.requires||[])].filter(Boolean))assert(owners.has(k),'缺少承托 '+k)
  if(l.parent&&(l.follow||l.contacts?.length||l.pins||String(l.plane)===String(layers.find(h=>h.id===l.parent).plane))){
   assert(g.distance===host.distance,'刚性接点必须同距 '+l.id+' / '+l.parent)
  }
 }
 const graph=visibility(p,list),resolved=new Set()
 while(graph.size){
  const ready=Array.from(graph).filter(([,v])=>Array.from(v).every(k=>resolved.has(k)))
  assert(ready.length,'合片使显隐关系循环，请把投影或道具单独成片 '+Array.from(graph.keys()).join(','))
  for(const [k] of ready){resolved.add(k);graph.delete(k)}
 }
 // A DAG can still hide unrelated material after two source layers merge.
 // Compare closures for every single-plate cut, then check explicit art reveals.
 const deps=visibility(p,list)
 const close=(start,edges)=>{
  const block=new Set(start)
  for(let previous=-1;previous!==block.size;){
   previous=block.size
   for(const [key,parents] of edges)if(Array.from(parents).some(k=>block.has(k)))block.add(key)
  }
  return block
 }
 const original=layers.map(l=>[l.id,[l.parent,...(l.requires||[])].filter(Boolean)])
 const plateCut=keys=>{
  const gone=close(keys,deps)
  return new Set(list.flatMap(g=>gone.has(g.key)?g.layers:[]))
 }
 for(const g of list){
  const expected=close(g.layers,original),actual=plateCut([g.key])
  for(const id of actual)assert(expected.has(id),'合片后隐藏 '+g.name+' 会误关 '+id+'，请从 '+owners.get(id).name+' 拆出独立的依附层')
  for(const id of expected)assert(actual.has(id),'隐藏 '+g.name+' 后还有残留 '+id)
 }
 for(const probe of p.probes||[]){
  const actual=plateCut((probe.hide||[]).map(id=>owners.get(id)?.key).filter(Boolean))
  for(const id of probe.keep||[])if(owners.has(id))assert(!actual.has(id),'撤层检查 '+probe.id+' 需要保留 '+id+'，请调整 '+owners.get(id).name+' 的分组')
  for(const id of probe.absent||[])if(owners.has(id))assert(actual.has(id),'撤层检查 '+probe.id+' 仍有残留 '+id)
 }
 locks(p,list)
 return list
}
// An overlap on a sheet is not sufficient to infer ownership. Retain the
// actual project dependency edges and collapse only edges inside one plate.
function visibility(p,list){
 const owner=new Map(list.flatMap(g=>g.layers.map(id=>[id,g.key])))
 const dependencies=new Map(list.map(g=>[g.key,new Set()]))
 for(const l of p.layers){
  const child=owner.get(l.id)
  if(!child)continue
  for(const id of [l.parent,...(l.requires||[])].filter(Boolean)){
   const host=owner.get(id)
   if(host&&host!==child)dependencies.get(child).add(host)
  }
 }
 return dependencies
}
async function run(){
 let [project,planFile,out,w]=process.argv.slice(2)
 assert(out,'python scripts/scene.py planes 场景目录 计划.json --out 新文件夹 [--width 1920]')
 project=fs.realpathSync(project);out=path.resolve(out)
 const root=path.dirname(project),p=read(project),plan=read(planFile),plates=layout(p,plan)
 const dependencies=visibility(p,plates)
 const [W,H]=p.canvas
 const width=w?Number(w):W,height=width*H/W
 assert([W,H,width,height].every(n=>Number.isInteger(n)&&n>0&&n<=16384)&&width<=W&&W*H<=134217728,'需要与原图等比例的整数尺寸，只能等大或缩小')
 assert(!fs.existsSync(out),'输出目录已存在，请换名')
 const raw={width:W,height:H,channels:4},sg=surface(W,H),base=surface(width,height)
 const get=c=>Buffer.from(c.getImageData(0,0,c.canvas.width,c.canvas.height).data.buffer)
 const ready=buffer=>sharp(buffer,{raw}).resize(width,height,{fit:'fill',kernel:'mitchell'})
 const result={title:p.title,scene:p.id,canvas:[width,height],source:[W,H],
  referenceHash:digest(fs.readFileSync(project)),order:'bottom-first',plates:[],exclude:p.layers.filter(l=>l.visible===false||l.effect==='actor').map(l=>l.id),
  suggestedBlockFields:{mouseParallaxEnabled:String(plan.amplitude>0),mouseParallaxAmplitude:String(plan.amplitude),mouseParallaxEdgeEase:'35',mouseParallaxReturnOnLeave:'true',mouseParallaxScaleMode:'auto'},
  notes:'离线素材与试配建议。须在 Studio 中按实际导入路径、场景 id 和画面效果校准。'}
 fs.mkdirSync(path.dirname(out),{recursive:true})
 const tmp=fs.mkdtempSync(path.join(path.dirname(out),'.plates-'))
 try{
  for(let index=0;index<plates.length;index++){
   const g=plates[index],plane=surface(W,H)
   const id=String(index+1).padStart(2,'0')+'-'+g.key+'.webp'
   for(const key of g.layers){
    const l=p.layers.find(x=>x.id===key)
    const file=fs.realpathSync(path.join(root,l.file)),rel=path.relative(root,file)
    assert(!path.isAbsolute(rel)&&!rel.startsWith('..'+path.sep),'素材越界')
    const im=await loadImage(fs.readFileSync(file)),[x,y,a,b]=l.rect||[0,0,W,H]
    assert(a===im.width&&b===im.height,'图层尺寸错误 '+key)
    const samples=support(p,l,(left,top,w,h)=>{
     const crop=surface(w,h)
     crop.drawImage(im,-left,-top)
     const pixels=crop.getImageData(0,0,w,h).data
     return (i,j)=>pixels[(j*w+i)*4+3]
    })
    if(samples.length)(result.support??=[]).push(...samples)
    plane.drawImage(im,x,y);sg.drawImage(im,x,y)
   }
   let encoded=ready(get(plane))
   if(index&&width<W){
    // Resampling after compositing is not equivalent to compositing after
    // resampling. Match partial coverage to the downsampled master. Never
    // change alpha or put any pigment into previously transparent pixels.
    const top=await encoded.raw().toBuffer()
    const target=await ready(get(sg)).raw().toBuffer(),under=get(base)
    for(let k=0;k<top.length;k+=4){
     const a=top[k+3]
     if(a===0||a===255)continue
     const strength=Math.min(1,a/24)
     for(let j=0;j<3;j++){
      const need=under[k+j]+(target[k+j]-under[k+j])*255/a
      const near=top[k+j],delta=Math.min(24,Math.max(-24,need-near))
      top[k+j]=Math.min(255,Math.max(0,Math.round(near+delta*strength)))
     }
    }
    encoded=sharp(top,{raw:{width,height,channels:4}})
   }
   const pixels=await encoded.webp({lossless:true,effort:3}).toBuffer()
   fs.writeFileSync(path.join(tmp,id),pixels)
   const back=await loadImage(fs.readFileSync(path.join(tmp,id)))
   assert(back.width===width&&back.height===height,'输出尺寸不符')
   base.drawImage(back,0,0)
   if(process.env.SCENE_CHECK_EDGES){
    const original=await ready(get(sg)).raw().toBuffer(),now=get(base)
    let sum=0,high=0
    for(let k=0;k<now.length;k+=4){
     const d=Math.max(Math.abs(now[k]-original[k]),Math.abs(now[k+1]-original[k+1]),Math.abs(now[k+2]-original[k+2]))
     if(d>4)high++
     sum+=d
    }
    console.log(g.key,'above 4',high,'mean',+(sum/(width*height)).toFixed(4))
   }
   const stat=await sharp(pixels).ensureAlpha().extractChannel('alpha').raw().toBuffer()
   assert(stat.some(v=>v>0)&&(!index?stat.every(v=>v===255):stat.some(v=>v<255)),index?'意外全透明或全幅覆盖 '+id:'底片露空')
   result.plates.push({name:g.name,key:g.key,distance:g.distance,file:id,hash:digest(pixels),from:g.layers,requires:Array.from(dependencies.get(g.key))})
  }
  result.motionLocks=locks(p,plates)
  result.protectedRegions=await protect(p,root,sg)
  const original=await ready(get(sg)).raw().toBuffer(),now=get(base)
  assert.equal(now.length,original.length)
  let sum=0,max=0,high=0
  for(let k=0;k<now.length;k+=4){
   assert.equal(now[k+3],255,'中性构图透明')
   let local=0
   for(let j=0;j<3;j++){const d=Math.abs(now[k+j]-original[k+j]);sum+=d;if(d>max)max=d;local=Math.max(local,d)}
   if(local>4)high++
  }
  const pixels=width*height
  result.compare={mae:+(sum/pixels/3).toFixed(6),max,over4:high,pixels}
  assert(result.compare.mae<1&&high/pixels<.03,'重组偏差较大，检查层次与透明边 '+JSON.stringify(result.compare))
  fs.writeFileSync(path.join(tmp,'layout.json'),JSON.stringify(plan,null,2)+'\n')
  fs.writeFileSync(path.join(tmp,'manifest.json'),JSON.stringify(result,null,2)+'\n')
  fs.renameSync(tmp,out)
  console.log(p.title,width+'×'+height,result.plates.length,'张 · 平均通道差',result.compare.mae,'最大',max)
 }catch(e){console.error('未发布，待查临时目录',tmp);throw e}
}
// Only combine adjacent, explicitly locked art with no individual use in a
// probe, effect or reveal. Never reorder to "reach" another compatible plate.
function compact(p,plan){
 layout(p,plan)
 const byId=new Map(p.layers.map(l=>[l.id,l]))
 const keep=new Set([...(p.peel||[]),...(p.probes||[]).flatMap(q=>q.hide)])
 const order=new Map(p.layers.map((l,i)=>[l.id,i]))
 const candidate=g=>{
  if(g.keepSeparate||g.layers.some(k=>keep.has(k)||byId.get(k).effect||byId.get(k).requires?.length))return null
  const tags=new Set(g.layers.map(k=>byId.get(k).motionGroup))
  return tags.size===1?[...tags][0]:null
 }
 let result=structuredClone(plan)
 for(let i=1;i<result.plates.length-1;){
  const a=result.plates[i],b=result.plates[i+1],tag=candidate(a)
  if(!tag||tag!==candidate(b)||a.distance!==b.distance||order.get(a.layers.at(-1))+1!==order.get(b.layers[0])){i++;continue}
  const trial=structuredClone(result)
  trial.plates.splice(i,2,{key:a.key,name:a.name+' · '+b.name,distance:a.distance,layers:[...a.layers,...b.layers]})
  try{layout(p,trial);result=trial;i=Math.max(1,i-1)}
  catch(err){if(err.code!=='ERR_ASSERTION')throw err;i++}
 }
 return result
}
module.exports={layout,visibility,compact}
if(require.main===module)run().catch(e=>{console.error(e.message);process.exitCode=1})
