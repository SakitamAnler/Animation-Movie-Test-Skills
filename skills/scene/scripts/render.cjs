'use strict'
const {stage}=require('./browser.cjs')
const {parseArgs}=require('node:util')
const {spawn,spawnSync}=require('node:child_process')
const fs=require('node:fs'),path=require('node:path')
const {once}=require('node:events')
const number=(arg,lo,hi,int=false)=>{
 const n=Number(arg)
 if(!Number.isFinite(n)||n<lo||n>hi||(int&&!Number.isInteger(n)))throw Error('无效参数 '+arg)
 return n
}
function configure(){
 const saved=path.join(require('./deps.cjs').cache,'ffmpeg.txt')
 const {values:v,positionals:p}=parseArgs({allowPositionals:true,options:{
  mode:{type:'string',default:'film'},route:{type:'string'},portrait:{type:'boolean'},shot:{type:'string'},fps:{type:'string',default:'24'},
  width:{type:'string'},seconds:{type:'string'},crf:{type:'string',default:'16'},
  ffmpeg:{type:'string',default:process.env.SCENE_FFMPEG||(fs.existsSync(saved)?fs.readFileSync(saved,'utf8').trim():'ffmpeg')},browser:{type:'string'},
  force:{type:'boolean'},help:{type:'boolean',short:'h'}}})
 if(v.help||p.length!==2){
  console.log('node render.cjs index.html out.mp4 [--mode film|layers|loop|story] [--route 1,2] [--portrait] [--shot 1] [--width 1920] [--fps 24] [--seconds 8] [--ffmpeg path] [--browser msedge|chrome|chromium|path] [--force]')
  process.exit(v.help?0:2)
 }
 if(!['film','layers','loop','story'].includes(v.mode))throw Error('未知导出方式')
 if(v.portrait&&v.mode!=='story')throw Error('竖屏运镜请使用 --mode story --portrait')
 if(v.route!==undefined&&(v.mode!=='story'||!/^([123],)*[123]$/.test(v.route)))throw Error('仅 story 模式使用 --route 1,2 这样的选项序号')
 if(['film','story'].includes(v.mode)&&(v.shot||v.seconds))throw Error('成片沿用网页的镜头顺序与时长，单镜头请用 loop 或 layers')
 if(!fs.statSync(p[0]).isFile()||path.extname(p[0]).toLowerCase()!=='.html'||path.extname(p[1]).toLowerCase()!=='.mp4')throw Error('需要 HTML 输入和 MP4 输出')
 if(fs.existsSync(p[1])&&!v.force)throw Error('目标文件已存在，指定新文件，或确认后使用 --force')
 const opts={mode:v.mode,route:v.route,portrait:v.portrait,index:v.shot?number(v.shot,1,10000,true)-1:null,width:number(v.width??(v.portrait?1080:1920),320,v.portrait?4320:7680,true),
  fps:number(v.fps,1,60,true),seconds:v.seconds?number(v.seconds,1,600):null}
 if(opts.width%2)throw Error('视频宽度应为偶数')
 const test=spawnSync(v.ffmpeg,['-hide_banner','-encoders'],{encoding:'utf8',windowsHide:true})
 if(test.error||test.status!==0)throw Error('无法启动 FFmpeg，请指定 --ffmpeg 可执行文件路径或先运行 python install.py --strict')
 if(!/\blibx264\b/.test(test.stdout))throw Error('FFmpeg 需要 libx264，请用 --ffmpeg 指定现有程序')
 return {file:p[0],out:path.resolve(p[1]),opts,ffmpeg:v.ffmpeg,channel:v.browser,crf:number(v.crf,0,35,true)}
}
// This function runs inside our local album. Every frame uses a specified timestamp.
async function setup({mode,index,width,seconds}){
 const A=window.sceneApp,S=window.Scenery
 if(A.screen&&mode!=='loop')throw Error('独立放映页使用 --mode loop')
 if(A.screen&&seconds&&Math.abs(seconds-A.shots[0].duration)>1e-5)throw Error('放映页保留原始演出时长')
 if(A.story&&mode!=='loop')throw Error('试读页使用 --mode story，或 --mode loop 导出单镜头')
 A.suspend()
 const list=index==null?(mode==='loop'?[0]:A.shots.map((_,i)=>i)):[index]
 if(!A.shots[list[0]])throw Error('镜头序号越界')
 const players=await Promise.all(list.map(i=>A.getShot(i)))
 if(mode==='film')await A.prepareFilm()
 const [W,H]=players[0].p.canvas,h=Math.max(2,2*Math.round(H/W*width/2)),scale=width/1920
 if(players.some(s=>s.p.canvas[0]*H!==s.p.canvas[1]*W))throw Error('连续放映需要相同的画幅比例')
 const canvas=S.board(width,h),duration=mode==='film'?A.duration:mode==='loop'?(seconds||players[0].p.duration):(seconds||8)*players.length
 const steps=seconds||8
 function breakdown(i,t){
  const shot=players[i],p=shot.p,layers=p.layers
  const v=t/steps,f=x=>S.clamp(x),g=(a,b)=>S.ramp(a,b,v)
  const actor=layers.find(l=>l.effect==='actor'),vis={},alpha={}
  const groups=[...new Set(layers.filter(l=>!l.rig).map(l=>l.group))]
  // Resolve from the complete backing surface toward camera. Keep registration fixed at the reveal.
  let z=g(.097,.244)*(1-g(.353,.495))
  const take=g(.395,.547),back=g(.677,.904)
  const live=layers.filter(l=>l.effect!=='actor'&&S.enable(l,p,{}))
  const off=Object.fromEntries((p.peel?.length?p.peel:live.slice(Math.max(1,Math.floor(live.length*.47))).map(l=>l.id)).map(k=>[k,false]))
  const env=live.filter(l=>!S.enable(l,p,off))
  for(const [j,l] of env.entries()){
   const order=j/Math.max(1,env.length-1)
   const d=1-S.smooth((take-(1-order)*.52)/.48)
   const r=S.smooth((back-order*.60)/.40)
   alpha[l.id]=Math.max(d,r)
  }
  if(actor){vis[actor.id]=true;alpha[actor.id]=g(.762,.898)}
  const x=(i%2?1:-1)*(.91-1.82*S.smooth(v))
  shot.render(canvas,{t,vis,alpha,x,y:.28*Math.cos(v*Math.PI),push:.016*g(.62,1),
    split:z,boardMode:'ink',fx:true})
  const c=canvas
  c.save();c.scale(scale,scale)
  const bar=c.createLinearGradient(0,0,0,180)
  bar.addColorStop(0,'rgba(4,16,25,.64)');bar.addColorStop(1,'rgba(4,16,25,0)')
  c.fillStyle=bar;c.fillRect(0,0,1920,180)
  c.textBaseline='middle';c.fillStyle='#ffda9e';c.font='600 25px Arial'
  c.fillText(String(list[i]+1).padStart(2,'0'),64,67)
  c.fillRect(118,53,2,27)
  c.fillStyle='#ffffff';c.font='600 34px "Microsoft YaHei","Noto Sans CJK SC",sans-serif'
  c.fillText(p.title,146,67,980)
  c.font='500 27px "Microsoft YaHei","Noto Sans CJK SC",sans-serif'
  c.textAlign='right'
  const note=v<.395?layers.length+' 层':v<.548?'移开前景':v<.675?'遮挡处补全':v<.854?'从远到近':actor?'人物入镜':'合成'
  c.fillText(note,1858,67)
  const k=live.reduce((sum,l)=>sum+(alpha[l.id]??1),0)/live.length
  const n=groups.length,span=Math.min(60,440/n)
  for(let j=0;j<n;j++){
   c.fillStyle='rgba(255,255,255,.30)';c.fillRect(1858-(n-j)*span,105,span-5,4)
   c.fillStyle='#ffd799';c.fillRect(1858-(n-j)*span,105,(span-5)*f(k*n-j),4)
  }
  c.restore()
 }
 window.frameAt=t=>{
  if(A.screen)A.renderAt(canvas,t)
  else if(mode==='film')A.movie(canvas,t)
  else if(mode==='loop'){
   const shot=players[0],p=shot.p
   shot.render(canvas,{...S.cycle(p,t*p.duration/duration),boardMode:'ink'})
  }else{
   const i=Math.min(players.length-1,Math.floor(t/steps))
   breakdown(i,t-i*steps)
  }
  return canvas.canvas.toDataURL('image/jpeg',.979).split(',')[1]
 }
 return {duration,w:width,h}
}
async function main(){
 const {file,out,opts,ffmpeg,channel,crf}=configure()
 const tmp=out+'.'+process.pid+'.part.mp4'
 fs.mkdirSync(path.dirname(out),{recursive:true})
 try{
  await stage(file,async page=>{
   const {duration,w,h,route}=await page.evaluate(opts.mode==='story'?require('./story-film.cjs'):setup,opts)
   if(route)console.log('放映路线',route.join(' → '))
   const frames=Math.round(duration*opts.fps),fps=String(opts.fps)
   if(!frames||!Number.isFinite(frames))throw Error('无效帧数')
   console.log(opts.mode,w+'×'+h,frames,'frames',fps+'fps')
   const proc=spawn(ffmpeg,['-nostdin','-hide_banner','-loglevel','error','-n','-f','image2pipe','-framerate',fps,'-vcodec','mjpeg','-i','pipe:0',
    '-an','-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p',
    '-c:v','libx264','-crf',String(crf),'-preset','medium','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
    '-movflags','+faststart',tmp],{windowsHide:true,stdio:['pipe','ignore','inherit']})
   let failure
   proc.stdin.on('error',err=>{failure=err})
   const done=once(proc,'close')
   try{
    for(let j=0;j<frames;j++){
     const data=Buffer.from(await page.evaluate(t=>window.frameAt(t),j/opts.fps),'base64')
     if(failure||proc.exitCode!=null)throw failure||Error('FFmpeg 提前退出')
     if(!proc.stdin.write(data))await Promise.race([once(proc.stdin,'drain'),done.then(()=>{throw Error('FFmpeg 中断')})])
     if((j+1)%(opts.fps*5)===0||j===frames-1)console.log(j+1,'/',frames)
    }
   }finally{proc.stdin.end()}
   const [code]=await done
   if(code!==0||failure)throw failure||Error('FFmpeg 退出码 '+code)
   const check=spawnSync(ffmpeg,['-v','error','-xerror','-i',tmp,'-map','0:v:0','-f','null','-','-progress','pipe:1'],{encoding:'utf8',windowsHide:true})
   const actual=Array.from((check.stdout||'').matchAll(/^frame=(\d+)/gm)).at(-1)
   if(check.status!==0||Number(actual?.[1])!==frames)throw Error('视频解码帧数不正确 '+check.stderr)
  },{channel})
  fs.renameSync(tmp,out);console.log('已逐帧解码核对',out)
 }finally{if(fs.existsSync(tmp))fs.unlinkSync(tmp)}
}
main().catch(e=>{console.error(e.message);process.exitCode=1})
