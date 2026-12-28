'use strict'
// A portable same-frame wipe, plus a false-colour map derived from the
// rendered alpha planes. No project paths or executable input in the report.
const {stage}=require('./browser.cjs')
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
async function main(){
 const [page,file,seconds='0',width='1600',...rest]=process.argv.slice(2)
 const t=Number(seconds),W=Number(width)
 assert(page&&file&&/\.html$/i.test(file)&&!fs.existsSync(file)&&!rest.length,'用法 node scripts/light-proof.cjs 放映页.html 新对照.html [秒数] [宽度]')
 assert(Number.isFinite(t)&&t>=0&&Number.isInteger(W)&&W>=480&&W<=4096,'时间或宽度无效')
 const data=await stage(page,async tab=>tab.evaluate(({t,W})=>{
  const A=window.sceneApp
  if(!A?.screen)throw Error('需要 --screen 的独立表演')
  A.suspend()
  const shot=A.shot.p,idx=shot.layers.findIndex(x=>x.performance)
  const player=shot.layers[idx]
  if(!player?.lighting)throw Error('先设置独立人物照明，再用 --live2d 导出')
  if(t>=shot.duration)throw Error('所选时刻超出镜头')
  const H=Math.round(W*shot.canvas[1]/shot.canvas[0])
  if(H<1||H*W>16777216)throw Error('缩小输出宽度')
  const c=Scenery.board(W,H),ctx=c.canvas
  const grab=(time,opt={})=>{A.renderAt(c,time,opt);return c.getImageData(0,0,W,H)}
  const preview=(time,opt)=>{A.renderAt(c,time,opt);return ctx.toDataURL('image/webp',.975)}
  const only=new Set([player.id])
  const front=new Set(shot.layers.slice(idx+1).map(l=>l.id))
  const back=new Set(shot.layers.slice(0,idx+1).map(l=>l.id))
  const off=preview(t,{gain:{lighting:0}}),on=preview(t,{}),under=preview(t,{only:back})
  const raw=grab(t,{only,gain:{lighting:0}}).data,lit=grab(t,{only}).data
  const fg=grab(t,{only:front}).data
  const plane=c.createImageData(W,H),out=plane.data
  let extent=0,centre=0,overlap=0,touch=0,intersectionX=0
  for(let k=0;k<out.length;k+=4){
   const a=raw[k+3]/255,b=fg[k+3]/255
   if(raw[k+3]!==lit[k+3])throw Error('明暗改变了透明轮廓')
   extent+=a;centre+=((k/4)%W)*a
   if(a*b>.01){overlap++;intersectionX+=(k/4)%W}
   if(a>0&&(raw[k]!==lit[k]||raw[k+1]!==lit[k+1]||raw[k+2]!==lit[k+2]))touch++
   for(let j=0;j<3;j++){
    const rear=[27,49,67][j],actor=[158,211,232][j],near=[115,200,140][j],hit=[255,176,72][j]
    out[k+j]=(rear*(1-a)+actor*a)*(1-b)+b*(near*(1-a)+hit*a)
   }
   out[k+3]=255
  }
  if(!extent)throw Error('画面没有可见人物')
  c.putImageData(plane,0,0)
  const mask=ctx.toDataURL()
  // Use the actual extrema of the bound scalar, with the actor frozen.
  const d=player.lighting.driver
  const pass=d&&shot.ambience?.passes.find(v=>v.target===d.target&&v.type===d.type)
  let change
  if(pass){
   const powers=pass.power
   const when=op=>((powers.indexOf(op(...powers))/powers.length+(d.delay||0))%1)*shot.duration
   const left=when(Math.min),right=when(Math.max)
   change={left,right,low:preview(left,{freezeActor:true}),high:preview(right,{freezeActor:true})}
  }
  return {off,on,under,mask,W,H,t,touch,overlap,change,centre:centre/(extent*W),cross:overlap?intersectionX/(overlap*W):null}
 },{W,t}))
 const template=fs.readFileSync(path.join(__dirname,'../assets/light-proof.html'),'utf8')
 const payload=JSON.stringify(data).replace(/</g,'\\u003c')
 const html=template.replace('<!--DATA-->',()=>payload)
 fs.mkdirSync(path.dirname(path.resolve(file)),{recursive:true})
 fs.writeFileSync(file,html,{flag:'wx'})
 console.log(path.basename(file),data.W+'×'+data.H,data.t+'s','受光像素',data.touch,'前景交叠',data.overlap)
}
main().catch(e=>{console.error(e.message);process.exitCode=1})
