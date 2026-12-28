'use strict'
// Only uploads the selected environment textures. A figure, flattened frame or
// camera transform is never used as a shader input.
window.SceneAmbience = (p, art) => {
 const waves=p.ambience, list=new Map(), surface=document.createElement('canvas')
 const gl=surface.getContext('webgl2',{alpha:true,premultipliedAlpha:true,preserveDrawingBuffer:true,antialias:false})
 if(!gl)throw Error('环境动效需要 WebGL 2。可用支持硬件加速的浏览器，或查看导出视频。')
 const program=gl.createProgram()
 function shader(type,source){
  const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s)
  if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s))
  gl.attachShader(program,s)
 }
 shader(gl.VERTEX_SHADER,`#version 300 es
 precision highp float;
 out vec2 uv;
 void main(){
   vec2 a=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));
   gl_Position=vec4(a*2.-1.,0.,1.);
   uv=vec2(a.x,1.-a.y);
 }`)
 shader(gl.FRAGMENT_SHADER,`#version 300 es
 precision highp float;
 in vec2 uv;
 out vec4 frag;
 uniform sampler2D plate;
 uniform vec4 box,area[8],data[8];
 uniform vec3 tone[8];
 uniform int count;
 float hash21(vec2 v){return fract(52.982*fract(dot(v,vec2(.06711056,.00583715))));}
 void main(){
   vec2 pt=box.xy+uv*box.zw;
   vec2 offset=vec2(0.);
   vec3 light=vec3(0.);
   float dark=0.;
   vec2 driftA=vec2(0.),driftB=vec2(0.);
   float blendCloud=0.;
   for(int i=0;i<8;i++){
     if(i>=count)break;
     vec2 q=(pt-area[i].xy)/area[i].zw;
     if(min(q.x,q.y)<0.||max(q.x,q.y)>1.)continue;
     int kind=int(data[i].x);
     float power=data[i].y, t=data[i].z, amp=data[i].w;
     vec2 lip=min(q,1.-q);
     float feather=smoothstep(0.,.087,min(lip.x,lip.y));
     float x=q.x,y=q.y;
     if(kind==0){
       // Perspective-compressed wave fronts. The distant waterline has zero excursion.
       float s=log(1.+y*4.1);
       float a=sin(82.*s+.42*sin(20.*x)-t*2.+2.*x);
       float b=sin(165.*s+6.*x-t*3.+2.1*sin(43.*x+.4*cos(t)));
       float c=sin(187.*x+35.*s+t);
       float u=power*feather*(.12+.88*smoothstep(0.,.62,y));
       offset+=amp*u*vec2(.68*a+.32*b,.17*b+.06*c);
       float ridge=pow(max(0.,.59*a+.41*b),5.)*smoothstep(.16,.91,c);
       light+=tone[i]*(.42*ridge*u);
     }else if(kind==1||kind==8){
       // Wind reaches the free tips last. Keep roots and crop sides attached.
       float tip=kind==8?y:1.-y;
       float m=tip*tip*power*smoothstep(0.,.09,lip.x)*smoothstep(0.,.065,1.-tip);
       float f=sin(t+1.25*tip-4.5*x)+.3*sin(2.*t-7.2*x+3.*tip)+.17*sin(3.*t-31.*x+3.8*y);
       float dx=amp*m*(.7+.47*f);
       offset+=vec2(dx,-.08*abs(dx)*tip);
     }else if(kind==2||kind==3){
       vec2 d=q-.5-vec2(.14*sin(t),.063*cos(t));
       float k=feather*exp(-10.*dot(d,d))*power;
       if(kind==2)light+=.36*k*tone[i];
       else dark+=.45*k;
     }else if(kind==4){
       vec2 r=vec2((x-.5)*.6,y-.5);
       float radius=length(r),ph=radius*80.-t;
       float m=feather*smoothstep(0.,.04,radius)*power*exp(-5.*radius);
       offset+=amp*m*vec2(.6,1.)*sin(ph)*r/max(.001,radius);
       light+=tone[i]*m*max(0.,cos(ph))*.27;
     }else if(kind==7){
       // Two overlapping advection phases. Each texture wraps only when its
       // contribution is zero. The skyline stays pinned to the lower edge.
       float phase=fract(t/6.28318530718);
       float rise=1.-smoothstep(.55,.97,y);
       vec2 flow=vec2(1.-.37*y+.10*sin(9.*x+t),.068*sin(9.*x+.57*y+sin(t)));
       flow*=amp*power*rise*smoothstep(0.,.052,lip.x);
       offset+=flow*(.49*sin(t+1.45*y)+.1*sin(7.*x+2.*t));
       driftA=.65*flow*(phase-.5);
       driftB=.65*flow*(fract(phase+.5)-.5);
       blendCloud=.5+.5*cos(t);
     }else if(kind==6){
       // Multiple elliptic rain impacts, confined to the lit water alpha.
       vec2 cells=vec2(7.,10.);
       vec2 cell=floor(q*cells);
       float seed=hash21(cell+vec2(4.73,8.12));
       float life=fract(t/6.28318530718+seed);
       float jitter=hash21(cell+vec2(5.49,13.71));
       vec2 pos=vec2(.5+.24*(jitter-.5),.5+.36*(seed-.5));
       vec2 delta=(fract(q*cells)-pos)*area[i].zw/cells;
       delta.y*=mix(6.,4.,y);
       float size=mix(.17,.35,y)*(.73+.27*jitter);
       float r=length(delta)/(area[i].z/cells.x*size);
       float wave=abs(r-mix(.03,1.,life));
       float ring=1.-smoothstep(.02,.097,wave);
       float trail=1.-smoothstep(.01,.075,abs(r-life+.18));
       light+=power*tone[i]*feather*(ring+.36*trail)*pow(sin(3.14159265*life),2.)*.87;
     }else{
       vec2 cell=vec2(19.,10.)*q;
       float id=hash21(floor(cell));
       vec2 pos=.5+vec2(.29*sin(t+id*34.),.36*cos(t+id*241.));
       float shine=smoothstep(.68,1.,sin(id*86.+t));
       float v=length(fract(cell)-pos);
       light+=power*feather*shine*tone[i]*.72*(1.-smoothstep(.008,.06,v));
     }
   }
   vec4 c=texture(plate,uv+(offset+driftA)/box.zw);
   if(blendCloud>0.)c=mix(c,texture(plate,uv+(offset+driftB)/box.zw),blendCloud);
   frag=vec4(clamp(c.rgb*(1.-dark)+(c.a-c.rgb)*light,0.,c.a),c.a);
 }`)
 gl.linkProgram(program)
 if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program))
 const loc=n=>gl.getUniformLocation(program,n), U=Object.fromEntries(['box','area','tone','data','count'].map(n=>[n,loc(n)]))
 const kinds=['water','wind','light','shade','ripple','dust','splash','cloud']
 const rain=new Map()
 let w=1,h=1
 for(const l of p.layers){
  const entries=waves.passes.filter(q=>q.target===l.id)
  if(!entries.length)continue
  if(entries.length>8||l.effect==='actor'||l.rig||l.performance||l.pins)throw Error('环境作用面不适用 '+l.id)
   if(entries[0].type==='rain'){
     if(entries.length!==1||!['drizzle','shower'].includes(l.effect))throw Error('请提供单独的透明雨丝层')
     rain.set(l.id,{e:entries[0],near:l.effect==='shower',m:art.get(l.id)})
     continue
   }
  const img=art.get(l.id), tw=img.naturalWidth, th=img.naturalHeight
  w=Math.max(w,tw);h=Math.max(h,th)
  const tex=gl.createTexture()
  gl.bindTexture(gl.TEXTURE_2D,tex)
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true)
  for(const id of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,id,gl.CLAMP_TO_EDGE)
  for(const id of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,id,gl.LINEAR)
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img)
  if(gl.getError()!==gl.NO_ERROR)throw Error('无法打开动效纹理 '+l.id)
  const area=new Float32Array(entries.flatMap(e=>e.rect))
  const tone=new Float32Array(entries.flatMap(e=>(e.color||'#fff4d8').slice(1).match(/../g).map(v=>parseInt(v,16)/255)))
  list.set(l.id,{tex,tw,th,entries,area,tone,values:new Float32Array(entries.length*4)})
 }
 surface.width=w;surface.height=h;gl.useProgram(program)
 const targets=new WeakSet()
 function paint(c,id,t,rect,intensity,mix={}){
   const tau=((t/waves.duration)%1+1)%1
   const sheet=rain.get(id)
   if(sheet){
     const {e,near,m}=sheet,n=e.power.length,u=tau*n,k=Math.floor(u)%n,f=u-Math.floor(u)
     const power=e.power[k]*(1-f)+e.power[(k+1)%n]*f
     const gain=power*intensity*(mix.rain??1)
     if(gain<=0)return true
     const [x,y,w,h]=rect,dx=-w*((tau*(near?2:1))%1),dy=h*((tau*e.cycles)%1)
     c.save();c.globalAlpha*=gain;c.beginPath();c.rect(x,y,w,h);c.clip()
     for(const a of [dx,dx+w])for(const b of [dy-h,dy])c.drawImage(m,x+a,y+b,w,h)
     c.restore()
     return true
   }
   const item=list.get(id)
   if(!item||!intensity||item.entries.every(e=>mix[e.type]===0))return false
   if(gl.isContextLost())throw Error('动效渲染器已暂停，请关闭其他渲染窗口后重新打开')
   const {tex,tw,th,entries,area,tone,values}=item
   for(const [i,e] of entries.entries()){
     const n=e.power.length,u=tau*n,k=Math.floor(u)%n,f=u-Math.floor(u)
     const power=e.power[k]*(1-f)+e.power[(k+1)%n]*f
     values.set([e.anchor==='top'?8:kinds.indexOf(e.type),power*intensity*(mix[e.type]??1),(e.phase||0)+Math.PI*2*tau*e.cycles,e.amplitude||0],4*i)
   }
   gl.bindTexture(gl.TEXTURE_2D,tex);gl.viewport(0,h-th,tw,th)
   // Image smoothing can sample one texel beyond a sub-rectangle. Leave
   // transparent padding, even when the previous draw used a larger plate.
   gl.clear(gl.COLOR_BUFFER_BIT)
   gl.uniform4fv(U.box,rect);gl.uniform1i(U.count,entries.length)
   gl.uniform4fv(U.area,area);gl.uniform3fv(U.tone,tone);gl.uniform4fv(U.data,values)
   gl.drawArrays(gl.TRIANGLES,0,3)
   c.drawImage(surface,0,0,tw,th,...rect)
   return true
 }
 // Settle the target's canvas backend before the first plate. In Chromium
 // the first GPU copy can change how earlier layers are resampled mid-frame.
 paint.rain=rain
 paint.prepare=c=>{
   if(targets.has(c))return
   c.drawImage(surface,0,0,1,1,0,0,1,1)
   targets.add(c)
 }
 return paint
}
