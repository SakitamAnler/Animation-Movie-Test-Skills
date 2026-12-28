'use strict'
// The user provides two registered plates with identical alpha. Solve for
// the smallest normal-blend opacity that reproduces each channel in sRGB.
const assert=require('node:assert/strict')
const fs=require('node:fs')
const path=require('node:path')
function separate(clean,lit){
 assert(clean.length===lit.length&&clean.length%4===0,'请提供同画布 RGBA')
 const pass=Buffer.alloc(clean.length)
 let count=0,peak=0
 for(let i=0;i<clean.length;i+=4){
  const alpha=clean[i+3]
  assert(alpha===lit[i+3],'承托面的透明轮廓有变化，先对齐蒙版')
  if(!alpha)continue
  let opacity=0
  for(let j=i;j<i+3;j++){
   let delta=lit[j]-clean[j]
   if(delta)opacity=Math.max(opacity,Math.ceil(Math.abs(delta)*255/(delta>0?255-clean[j]:clean[j])))
  }
  if(!opacity)continue
  assert(alpha===255,'光照修改越过不透明区，收紧受光蒙版或先补全承托面')
  pass[i+3]=opacity
  for(let j=i;j<i+3;j++){
   const value=clean[j]+Math.round((lit[j]-clean[j])*255/opacity)
   assert(value>=0&&value<=255)
   pass[j]=value
   const merged=Math.round((pass[j]*opacity+clean[j]*(255-opacity))/255)
   peak=Math.max(peak,Math.abs(merged-lit[j]))
  }
  ++count
 }
 return {pass,count,peak}
}
module.exports={separate}
if(require.main===module)(async()=>{
 const [base,painted,out,...rest]=process.argv.slice(2)
 assert(base&&painted&&out&&/\.png$/i.test(out)&&!rest.length,'用法 node scripts/lighting.cjs 无投影.png 有投影.png 光影层.png')
 assert(!fs.existsSync(out),'输出已存在，请换名保存')
 const sharp=require('./deps.cjs').dep('sharp')
 async function read(file){
  assert(fs.statSync(file).isFile())
  return sharp(file,{limitInputPixels:67108864}).toColourspace('srgb').ensureAlpha().raw().toBuffer({resolveWithObject:true})
 }
 const a=await read(base),b=await read(painted)
 const {width,height}=a.info
 assert(width===b.info.width&&height===b.info.height,'图像大小不同，禁止自动缩放')
 const {pass,count,peak}=separate(a.data,b.data)
 assert(count>0,'两张底片没有可见差别')
 const data=await sharp(pass,{raw:{width,height,channels:4}}).png().toBuffer()
 fs.mkdirSync(path.dirname(path.resolve(out)),{recursive:true})
 fs.writeFileSync(out,data,{flag:'wx'})
 console.log('光影覆盖',count,'像素 · 普通混合回算最大通道误差',peak)
})().catch(e=>{console.error(e.message);process.exitCode=1})
