'use strict'
// Assemble native plates and local patches at author-supplied pixel coordinates.
// Paths are in source pixels. The recipe is input data, never evaluated as code.
const {dep}=require('./deps.cjs')
const {decontaminate}=require('./matte.cjs')
const sharp=dep('sharp')
const {createCanvas,Path2D}=dep('@napi-rs/canvas')
const path=require('node:path'),fs=require('node:fs'),crypto=require('node:crypto')
const assert=require('node:assert/strict')
const unit=(v,lo=0,hi=1)=>{assert(Number.isFinite(v)&&v>=lo&&v<=hi,'参数越界 '+v);return v}
const sat=x=>Math.max(0,Math.min(1,x))
function frame(spec,root,seen){
 const name=spec.source
 assert(typeof name==='string'&&name&&!name.includes('\\')&&!name.includes(':')&&!path.isAbsolute(name),'需要项目内相对路径')
 const file=fs.realpathSync(path.join(root,name)),rel=path.relative(root,file)
 assert(!path.isAbsolute(rel)&&!rel.startsWith('..'+path.sep)&&fs.statSync(file).isFile(),'素材越界 '+name)
 const b=fs.readFileSync(file)
 assert((b[0]===137&&b.toString('ascii',1,4)==='PNG')||(b[0]===255&&b[1]===216)||b.toString('ascii',8,12)==='WEBP','只接受 PNG、WebP 和 JPEG')
 seen[name]=crypto.createHash('sha256').update(b).digest('hex')
 return sharp(b,{limitInputPixels:134217728}).toColourspace('srgb').ensureAlpha()
}
async function coverage(spec,root,seen,w,h){
 const {mask}=spec
 if(!mask)return null
 assert(!!mask.source!==!!mask.path,'每张蒙版仅指定路径或图片之一')
 let plane=Buffer.alloc(w*h)
 if(mask.source){
  const {data,info}=await frame(mask,root,seen).raw().toBuffer({resolveWithObject:true})
  assert(info.width===w&&info.height===h,'蒙版与素材必须等大')
  const channel={alpha:3,red:0,green:1,blue:2,gray:-1}[mask.channel||'gray']
  assert(Number.isInteger(channel),'不支持的蒙版通道')
  for(let i=0;i<w*h;i++)plane[i]=channel===-1?Math.round(data[4*i]*.2126+data[4*i+1]*.7152+data[4*i+2]*.0722):data[4*i+channel]
 }else{
  const ctx=createCanvas(w,h).getContext('2d')
  assert(typeof mask.path==='string'&&/^[Mm]/.test(mask.path.trim()),'蒙版需要 SVG path d')
  ctx.fillStyle='#fff';ctx.fill(new Path2D(mask.path),'evenodd')
  const rgba=ctx.getImageData(0,0,w,h).data
  for(let i=0;i<w*h;i++)plane[i]=rgba[4*i+3]
 }
 if(mask.invert)for(let i=0;i<plane.length;i++)plane[i]=255-plane[i]
 if(mask.feather){
  plane=await sharp(plane,{raw:{width:w,height:h,channels:1}}).blur(unit(mask.feather,.3,96)).greyscale().raw().toBuffer()
 }
 return plane
}
async function fragment(spec,root,seen,W,H){
 const {data,info}=await frame(spec,root,seen).raw().toBuffer({resolveWithObject:true})
 const {width:w,height:h}=info
 const loc=spec.at||[0,0]
 assert(Array.isArray(loc)&&loc.length===2&&loc.every(Number.isInteger),'at 填 [x,y] 像素整数')
 const [x,y]=loc
 assert(x>=0&&y>=0&&x+w<=W&&y+h<=H,'画面越界 '+spec.source)
 assert(spec.at||(w===W&&h===H),'局部输入须给出 at 原始坐标 '+spec.source)
 const mask=await coverage(spec,root,seen,w,h)
 const opacity=unit(spec.opacity??1)
 for(let i=0;i<w*h;i++)data[4*i+3]=Math.round(data[4*i+3]*opacity*(mask?mask[i]/255:1))
 if(spec.edge){
  let {amount=.65,shrink=.18,reach=3}=spec.edge
  unit(amount);unit(shrink)
  decontaminate(data,w,h,{amount,shrink,reach})
 }
 assert(data.some((v,i)=>i%4===3&&v),'蒙版无可见像素 '+spec.source)
 return {input:data,raw:{width:w,height:h,channels:4},left:x,top:y}
}
async function assemble(recipe,destination){
 const root=path.dirname(fs.realpathSync(recipe)),target=path.resolve(destination)
 const source=JSON.parse(fs.readFileSync(recipe,'utf8').replace(/^\uFEFF/,'')),[W,H]=source.canvas
 assert([W,H].every(v=>Number.isInteger(v)&&v>=1&&v<=16384)&&W*H<=67108864,'无效画布')
 assert(!fs.existsSync(target),'请指定全新的输出目录，保留旧版')
 fs.mkdirSync(path.dirname(target),{recursive:true})
 const tmp=fs.mkdtempSync(path.join(path.dirname(target),'.scene-draft-'))
 try{
  const spec={...source,layers:[]},seen=Object.create(null),ids=new Set()
  fs.mkdirSync(path.join(tmp,'layers'))
  if(source.reference){
   const ref=frame({source:source.reference},root,seen)
   const meta=await ref.metadata()
   assert(meta.width===W&&meta.height===H,'原图对照必须为设计尺寸')
   spec.reference='original.png'
   await ref.png().toFile(path.join(tmp,spec.reference))
  }
  if(source.protectedRegions){
   const regions=new Map()
   spec.protectedRegions=[]
   for(const area of source.protectedRegions){
    if(!regions.has(area.source)){
     const original=frame({source:area.source},root,seen)
     const meta=await original.metadata()
     assert(meta.width===W&&meta.height===H,'保护区源图必须是原画布尺寸')
     const name='guard-'+(regions.size+1)+'.png'
     await original.png().toFile(path.join(tmp,name))
     regions.set(area.source,name)
    }
    spec.protectedRegions.push({...area,source:regions.get(area.source)})
   }
  }
  for(const item of source.layers){
   const {source:file,mask,edge,opacity,at,repairs=[],...meta}=item
   assert(/^[a-zA-Z0-9][\w-]{0,63}$/.test(meta.id||'')&&!ids.has(meta.id.toLowerCase()),'图层 id 无效或重名')
   assert(!meta.rig&&!meta.rect&&!meta.file,'输入采用 source、at，角色动态资料在生成项目后登记')
   ids.add(meta.id.toLowerCase())
   let base=await fragment(item,root,seen,W,H)
   const art=base.raw.width===W&&base.raw.height===H
      ?sharp(base.input,{raw:base.raw}):sharp({create:{width:W,height:H,channels:4,background:'#00000000'}})
   const overlays=base.raw.width===W&&base.raw.height===H?[]:[base]
   for(const part of repairs)overlays.push(await fragment(part,root,seen,W,H))
   if(overlays.length)art.composite(overlays)
   meta.file='layers/'+meta.id+'.png'
   await art.png().toFile(path.join(tmp,meta.file))
   spec.layers.push(meta)
  }
  fs.writeFileSync(path.join(tmp,'sources.json'),JSON.stringify({source,sha256:seen},null,2))
  fs.writeFileSync(path.join(tmp,'project.json'),JSON.stringify(spec,null,2))
  const {pack}=require('./package.cjs')
  await pack('audit',path.join(tmp,'project.json'))
  if(process.env.SCENE_PYTHON){
   const check=require('node:child_process').spawnSync(process.env.SCENE_PYTHON,[path.join(__dirname,'scene.py'),'check',tmp],{stdio:'inherit',windowsHide:true})
   assert.equal(check.status,0,'镜头的坐标或显隐关系不通过')
  }
  fs.renameSync(tmp,target)
 }catch(e){
  console.error('临时文件保留在',tmp);throw e
 }
 console.log(target)
}
module.exports={assemble,coverage}
if(require.main===module)assemble(...process.argv.slice(2)).catch(e=>{console.error(e.message);process.exitCode=1})
