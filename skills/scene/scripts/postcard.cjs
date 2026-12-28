'use strict'
// Render a pair for the README from the same self-contained page as the reader.
// No screen capture, network, UI chrome or flattened mock layers.
const {stage}=require('./browser.cjs')
const {dep}=require('./deps.cjs')
const {parseArgs}=require('node:util')
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict')
const sharp=dep('sharp')
function init({focus,offset,cycles}){
 const A=window.sceneApp,S=window.Scenery
 if(!A?.sampleDeck)throw Error('请传使用 --showcase 导出的放映页')
 A.suspend()
 const W=1600,H=640,D=1.25,aspect=A.shots[0].canvas[0]/A.shots[0].canvas[1]
 if(aspect<1.3||aspect>2.42)throw Error('双栏动图使用 1.30 到 2.42 的横画幅')
 const {sin,cos,PI,min,max,abs,round}=Math
 const tau=PI*2,clamp=S.clamp,lerp=(a,b,k)=>a+(b-a)*k
 // Extend the presentation independently. Rain, lips and blinks always play
 // in real time. Each move accelerates gently and has a longer landing.
 const ramp=(a,b,x)=>{
   const t=clamp((x-a)/(b-a)),r=.26,f=.39,area=1-r*.5-f*.6
   if(t<r){const u=t/r;return r*(u**3-.5*u**4)/area}
   if(t<=1-f)return (t-r*.5)/area
   const v=(1-t)/f
   return 1-f*v**4*(1-.6*v)/area
 }
 const board=(w=W*D,h=H*D)=>S.board(Math.round(w),Math.round(h))
 const bg=board(),out=board(),shot=board(900,900/aspect)
 bg.scale(D,D);out.scale(D,D)
 const grad=(g,colors)=>{for(const [p,c] of colors)g.addColorStop(p,c);return g}
 function mist(c,x,y,w,h,col,mid,end,turn=0){
   c.save();c.translate(x,y);c.rotate(turn);c.scale(w,h)
   c.fillStyle=grad(c.createRadialGradient(0,0,0,0,0,1),[[0,col],[.48,mid],[1,end]])
   c.fillRect(-1,-1,2,2);c.restore()
 }
 let seed=68043
 function rand(){seed=(seed*1664525+1013904223)>>>0;return seed/4294967296}
 // Opal studio with a matte tabletop. All light is drawn behind the art.
 bg.fillStyle=grad(bg.createLinearGradient(0,0,W,H),[[0,'#d1e5e1'],[.4,'#f8f8ee'],[1,'#c8dfea']])
 bg.fillRect(0,0,W,H)
 mist(bg,9,23,610,516,'#94c4b9e3','#b9d6bd94','#9acab100')
 mist(bg,1600,2,590,570,'#8db6cde1','#c0dfe8ac','#cfe2ea00')
 mist(bg,780,280,820,452,'#fffef7','#fffef8ad','#fefef500')
 for(let i=0;i<162;i++){
   const x=(i%2?W:0)+(i%2?-1:1)*rand()**2*430,y=-60+rand()**1.75*369,r=12+52*rand()
   bg.save();bg.globalAlpha=.16+.36*rand()
   if(i%5)mist(bg,x,y,r,r*.85,'#fffef7ce','#fffef6ad','#fcfdfa00')
   else mist(bg,x,y,r*1.45,r*.73,'#6a93a77d','#54809345','#62819100',rand()-.4)
   bg.restore()
 }
 bg.fillStyle=grad(bg.createLinearGradient(0,310,0,H),[[0,'#e3efeb00'],[.65,'#fffef8ea'],[1,'#dee9e999']])
 bg.fillRect(0,310,W,H-310)
 mist(bg,844,555,1144,164,'#fffefaea','#fafdfbce','#f8fdfd00')
 const surface=document.createElement('canvas')
 surface.width=W*D;surface.height=H*D
 const gl=surface.getContext('webgl2',{premultipliedAlpha:true,preserveDrawingBuffer:true,antialias:true,alpha:true})
 if(!gl)throw Error('生成双栏展示需要 WebGL 2')
 const pr=gl.createProgram()
 function shader(kind,code){
  const s=gl.createShader(kind);gl.shaderSource(s,code);gl.compileShader(s)
  if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s))
  gl.attachShader(pr,s)
 }
 shader(gl.VERTEX_SHADER,`#version 300 es
  uniform vec3 ctr,u,v;
  uniform vec2 extent;
  out vec2 uv;
  void main(){
    uv=vec2(float(gl_VertexID&1),float(gl_VertexID>>1));
    vec3 p=ctr+u*(uv.x-.5)*extent.x+v*(uv.y-.5)*extent.y;
    float r=1.-p.z/2650.;
    gl_Position=vec4((p.x-800.)/800.,(320.-p.y)/320.,0.,r);
  }`)
 shader(gl.FRAGMENT_SHADER,`#version 300 es
  precision highp float;
  uniform sampler2D img;
  uniform vec2 extent;
  uniform vec4 fx;
  in vec2 uv;
  out vec4 frag;
  void main(){
    float radius=min(extent.x,extent.y)*.041;
    vec2 d=abs((uv-.5)*extent)-extent*.5+radius;
    float edge=radius-(length(max(d,vec2(0.)))+min(max(d.x,d.y),0.));
    float aa=clamp(fwidth(edge),.4,3.);
    float mask=smoothstep(0.,aa,edge);
    vec2 q=vec2((uv.x-.5)*fx.x+fx.y,uv.y);
    vec4 p=texture(img,q);
    float glass=fx.z;
    vec4 film=vec4(.92,.973,1.,1.)*(glass*(.09+.18*(1.-uv.y)));
    float refl=1.-smoothstep(.0,.26,abs(uv.x+uv.y*.36-fx.w));
    film+=vec4(.82,.92,.99,1.)*glass*refl*.112;
    vec4 col=p+film*(1.-p.a);
    vec3 chrome=mix(vec3(.18,.3,.37),vec3(.93,.98,1.),.49+.44*sin(uv.x*8.+uv.y*6.+fx.w*4.));
    float border=(1.-smoothstep(1.6,1.6+aa,edge));
    float bevel=1.-smoothstep(.5,.5+aa,abs(edge-3.9));
    float a=max(border,bevel*.58);
    frag=mix(col,vec4(mix(chrome,vec3(1.,.984,.90),bevel),1.),a)*mask;
  }`)
 gl.linkProgram(pr)
 if(!gl.getProgramParameter(pr,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(pr))
 gl.useProgram(pr)
 const uni=Object.fromEntries(['ctr','u','v','extent','fx'].map(k=>[k,gl.getUniformLocation(pr,k)]))
 gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA)
 gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true)
 const textures=Object.create(null)
 function draw(id,source,c,u,v,w,h,glass,sweep,span=1,center=.5){
   let tex=textures[id];const fresh=!tex
   if(!tex)tex=textures[id]=gl.createTexture()
   gl.bindTexture(gl.TEXTURE_2D,tex)
   if(fresh){
     gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE)
     gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE)
     gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR)
     gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR)
   }
   if(id!=='back'||fresh){
     gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,source)
     gl.generateMipmap(gl.TEXTURE_2D)
   }
   gl.uniform3fv(uni.ctr,c);gl.uniform3fv(uni.u,u);gl.uniform3fv(uni.v,v)
   gl.uniform2f(uni.extent,w,h);gl.uniform4f(uni.fx,span,center,glass,sweep)
   gl.drawArrays(gl.TRIANGLE_STRIP,0,4)
 }
 function pose(yaw,pitch,roll){
   const a=cos(yaw),b=sin(yaw),c=cos(pitch),d=sin(pitch),e=cos(roll),s=sin(roll)
   return [[a*e,a*s,-b],[b*d*e-c*s,b*d*s+c*e,a*d],[b*c*e+d*s,b*c*s-d*e,a*c]]
 }
 function shadow([x,y,z],v,w,h,opacity){
   const scale=2650/(2650-z-v[2]*h/2)
   x=W/2+(x+v[0]*h/2-W/2)*scale;y=H/2+(y+v[1]*h/2-H/2)*scale+17
   out.save();out.globalAlpha=opacity
   mist(out,x,y+6,w*.78,26,'#233d4b60','#253f532d','#39515700')
   mist(out,x+3,y+3,w*.53,10,'#223b4862','#32536249','#37516000')
   out.restore()
 }
 const reverse=document.getElementById('reverse')
 const n=A.sampleDeck(0,768).length
 const left=leftWidth=>[leftWidth/2+42,300,0]
 const reflect=board()
 window.duet=function(f){
   f=f%1
   const k=f*tau,t=(f*cycles+offset)%1*A.duration
   const yaw=-.28*sin(k+.84),rx=.09*cos(k*2),angle=.054*sin(k-.64)
   const pos=-.8*sin(k+.84),vert=.24*sin(2*k)
   A.renderAt(shot,t,{x:pos,y:vert})
   gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT)
   out.drawImage(bg.canvas,0,0,W,H)
   const leftW=592,leftH=496,span=min(1,leftW/(leftH*aspect))
   const [uu,vv]=pose(yaw,rx,angle),at=left(leftW)
   at[1]+=sin(k+.07)*8
   shadow(at,vv,leftW,leftH,.76)
   draw('full',shot.canvas,at,uu,vv,leftW,leftH,0,.6+sin(k),span,clamp(focus,span/2,1-span/2))
   // The pose is shared from left to right. The plate folds, then turns to
   // show the companion sky. Every layer is sampled at this exact same time.
   const opened=1-ramp(.094,.289,f)+ramp(.753,.952,f)
   const turn=ramp(.338,.464,f)-ramp(.551,.685,f)
   const pitch=.04-.024*cos(k*2),roll=.021*sin(k*2)+.085*opened
   const rot=lerp(-.08,1.221,opened)+PI*turn
   const [u,v,l]=pose(rot,pitch,roll)
   const size=lerp(min(466,795/aspect),min(399,705/aspect),opened)
   const wd=size*aspect,center=[1112,298-6*sin(k),0]
   const gap=opened*(842-wd*.36)/(n-1)
   if(cos(rot)<0){
     shadow(center,v,wd*max(.07,abs(u[0])),size,.75)
     draw('back',reverse,center,u.map(q=>-q),v,wd,size,0,f*6-2)
   }else if(opened<.001){
     shadow(center,v,wd*max(.07,abs(u[0])),size,.75)
     draw('flat',shot.canvas,center,u,v,wd,size,0,f*6-2)
   }else{
     const sheets=A.sampleDeck(t,768,{x:pos,y:vert})
     for(let i=0;i<n;i++){
       const z=(i-(n-1)/2)*gap
       const c=center.map((q,j)=>q+l[j]*z)
       // Compensate the local viewing angle at the edge of a wide frame.
       const theta=rot-opened*(Math.atan2(c[0]-W/2,2650-c[2])+(i===n-1 ? .052 : 0))
       const [a,b]=pose(theta,pitch,roll)
       shadow(c,b,wd*max(.07,abs(a[0])),size,lerp(.75/n,.78,opened))
       draw('layer'+i,sheets[i],c,a,b,wd,size,opened,.6+.93*sin(k+.42*i))
     }
   }
   reflect.clearRect(0,0,W*D,H*D)
   reflect.save();reflect.scale(D,D);reflect.translate(0,551);reflect.scale(1,-.42);reflect.translate(0,-551)
   reflect.drawImage(surface,0,0,W,H);reflect.restore()
   reflect.globalCompositeOperation='destination-in'
   reflect.fillStyle=grad(reflect.createLinearGradient(0,545*D,0,640*D),[[0,'#ffffff38'],[.5,'#ffffff13'],[1,'#ffffff00']])
   reflect.fillRect(0,0,W*D,H*D);reflect.globalCompositeOperation='source-over'
   out.drawImage(reflect.canvas,0,0,W,H);out.drawImage(surface,0,0,W,H)
   return out.canvas.toDataURL('image/png').split(',')[1]
 }
 return {duration:A.duration*cycles,n}
}

async function run(){
 const {values:q,positionals:args}=parseArgs({allowPositionals:true,options:{
  width:{type:'string',default:'960'},fps:{type:'string',default:'16'},quality:{type:'string',default:'76'},
  focus:{type:'string',default:'.5'},offset:{type:'string',default:'0'},cycles:{type:'string',default:'1'},proof:{type:'boolean'},help:{type:'boolean',short:'h'}}})
 if(q.help||args.length!==2){
  console.log('node postcard.cjs 展台.html 新目录 [--width 960 --fps 16 --quality 76 --focus 0.5 --offset 0 --cycles 2 --proof]')
  process.exit(q.help?0:2)
 }
 const [file,dir]=args
 const cycles=Number(q.cycles)
 assert(Number.isInteger(cycles)&&cycles>=1&&cycles<=4,'--cycles 需要 1 到 4 个完整表演循环')
 const w=Number(q.width),h=Math.round(w*.4),fps=Number(q.fps),quality=Number(q.quality),focus=Number(q.focus),offset=Number(q.offset)
 assert(Number.isInteger(w)&&w>=400&&w<=1440&&Number.isInteger(fps)&&fps>=6&&fps<=30,'宽度 400 到 1440，帧率 6 到 30')
 assert(Number.isInteger(quality)&&quality>=40&&quality<=100&&focus>=0&&focus<=1&&offset>=0&&offset<1,'质量 40 到 100，焦点和起始相位使用 0 到 1 的比例')
 const dest=x=>path.join(dir,x)
 assert(!fs.existsSync(dir),'请指定尚不存在的独立目录')
 const frames=[]
 let total,ms
 await stage(file,async page=>{
   const {duration,n}=await page.evaluate(init,{focus,offset,cycles})
   total=Math.round(fps*duration);ms=Math.round(duration*1000)
   assert(q.proof||(total>=2&&total*w*h*4<=420*1024*1024),'请降低帧率或画幅，动图原始帧预算 420 MiB')
   console.log(n+' 组，'+duration+' 秒，'+total+' 帧')
   fs.mkdirSync(dir,{recursive:true})
   const picks=q.proof?[0,.2,.289,.385,.463,.52,.624,.703,.812,.96,1]:Array.from({length:total},(_,i)=>i/total)
   for(const [i,f] of picks.entries()){
     const input=Buffer.from(await page.evaluate(f=>window.duet(f),f),'base64')
     const cut=sharp(input).resize(w,h,{fit:'fill'}).removeAlpha()
     if(q.proof||!i)await cut.clone().webp({quality:93}).toFile(dest(q.proof?'frame-'+i+'.webp':'still.webp'))
     if(!q.proof)frames.push(await cut.raw().toBuffer())
   }
 })
 if(q.proof)return
 const delay=frames.map((_,i)=>Math.round((i+1)*ms/total)-Math.round(i*ms/total))
 const output=dest('loop.webp')
 const raw=Buffer.concat(frames);frames.length=0
 await sharp(raw,{raw:{width:w,height:h*total,channels:3,pageHeight:h}}).webp({quality,effort:5,loop:0,delay}).toFile(output)
 const m=await sharp(output,{animated:true}).metadata()
 assert(m.pages===total&&m.delay.reduce((a,b)=>a+b,0)===ms&&m.loop===0&&m.pageHeight===h,'动图时长或帧数不符')
 console.log(w+'×'+h,fs.statSync(output).size+' bytes',output)
}
run().catch(e=>{console.error(e.message);process.exitCode=1})
