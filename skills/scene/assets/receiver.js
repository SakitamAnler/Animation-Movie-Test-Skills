'use strict'
// Scene composition, after a complete Live2D frame. No geometry or UV warping.
// The light pass reads only the current portrait and an optional local mask.
// It shares a scalar time cue with the environment, never a weather texture.
window.SceneReceiver = (p,layer,mask)=>{
 const L=layer.lighting, perf=layer.performance, [w,h]=perf.canvas
 const s=document.createElement('canvas');s.width=w;s.height=h
 const gl=s.getContext('webgl2',{alpha:true,premultipliedAlpha:true,antialias:false,preserveDrawingBuffer:true,depth:false,stencil:false})
 if(!gl)throw Error('人物受光需要 WebGL 2。也可在副本中把人物的 lighting 设为 false 后导出原色。')
 if(Math.max(w,h)>gl.getParameter(gl.MAX_TEXTURE_SIZE))throw Error('人物纹理超过设备上限，请使用相同比例的表演预览')
 const pg=gl.createProgram()
 function shader(type,src){
   const sh=gl.createShader(type)
   gl.shaderSource(sh,src);gl.compileShader(sh)
   if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh))
   gl.attachShader(pg,sh)
 }
 shader(gl.VERTEX_SHADER,`#version 300 es
 precision highp float;
 out vec2 uv;
 void main(){
   vec2 a=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));
   gl_Position=vec4(a*2.-1.,0.,1.);uv=vec2(a.x,1.-a.y);
 }`)
 shader(gl.FRAGMENT_SHADER,`#version 300 es
 precision highp float;
 in vec2 uv;out vec4 frag;
 uniform sampler2D portrait,paint;
 uniform vec4 fill,edge,bounce,areas[8];
 uniform float protection[8],level,shade,angle;
 uniform int count,hasPaint;
 uniform vec2 lightDir,fade;
 float inside(vec2 q){
   if(any(lessThan(q,vec2(0.)))||any(greaterThan(q,vec2(1.))))return 0.;
   return texture(portrait,q).a;
 }
 void main(){
   ivec2 dim=textureSize(portrait,0);
   vec4 src=texelFetch(portrait,ivec2(uv*vec2(dim)),0);
   if(src.a==0.||level<=0.){frag=src;return;}
   vec3 rgb=src.rgb/src.a;
   float lum=dot(rgb,vec3(.2126,.7152,.0722));
   float receive=level;
   if(hasPaint==1)receive*=texelFetch(paint,ivec2(uv*vec2(dim)),0).r;
   float reduce=0.;
   for(int i=0;i<8;i++){
     if(i>=count)break;
     float r=length((uv-areas[i].xy)/areas[i].zw);
     reduce=max(reduce,(1.-smoothstep(.56,1.,r))*protection[i]);
   }
   receive*=1.-reduce;
   vec2 D=normalize(lightDir);
   float key=smoothstep(-.55,.45,dot(uv-.5,D));
   // Keep ink and deep fabric dark. Light falls from the sky and reflects
   // from below. Soft zones protect eyes, lips and skin without hard borders.
   float y=smoothstep(0.,1.,uv.y);
   float sky=key*(1.-smoothstep(.08,.55,uv.y))*smoothstep(.62,.97,lum);
   float strength=fill.a*(.45+.59*y+.21*(1.-key))*(1.-.41*sky);
   vec3 result=mix(rgb,fill.rgb*(.22+.78*lum),min(.82,strength));
   vec2 centre=vec2(.50+.26*sin(angle),.43+.11*cos(angle));
   vec2 d=(uv-centre)*vec2(1.,1.35);
   float cloud=shade*(.29+.71*exp(-4.1*dot(d,d)))*(1.-.27*sky);
   result*=vec3(1.)-max(0.,cloud)*vec3(1.0,.90,.71);
   float up=smoothstep(.22,.90,uv.y);
   float halfTone=(1.-abs(2.*lum-1.));
   result+=(1.-result)*bounce.rgb*bounce.a*(.11+.89*up)*(.26+.74*key)*(.26+.74*halfTone);
   if(cloud<0.){
     // On pale silver hair a plain additive light clips to white. Preserve
     // pigment contrast and let the direction of the reflected light show.
     vec3 tint=edge.a>0.?edge.rgb:(bounce.a>0.?bounce.rgb:vec3(1.,.92,.83));
     float sun=(-cloud)*(.38+1.65*key);
     float glazing=min(.60,sun*(.48+2.14*sky+key*.43));
     result*=mix(vec3(1.),tint,glazing);
     result+=(1.-result)*tint*tint*min(.75,sun*1.8)*(.25+.75*smoothstep(.1,.53,lum));
     result+=(1.-result)*mix(vec3(.84,.97,1.)*.28,tint*.32,smoothstep(0.,.02,-cloud))*sky;
   }else result+=(1.-result)*vec3(.84,.97,1.)*sky*.28;
   if(edge.a>0.){
     // Inward falloff uses the CURRENT alpha, including gaps in hair and
     // fingers. No exterior halo, no tracing of internal eye or mouth lines.
     vec2 dir=D*min(float(dim.x),float(dim.y))/vec2(dim);
     float line=1.-(.47*inside(uv+dir*.0017)+.34*inside(uv+dir*.0046)+.19*inside(uv+dir*.010));
     float rim=line*edge.a*(1.-smoothstep(fade.x,fade.y,uv.y))*(.37+.63*key);
     result+=(1.-result)*edge.rgb*rim*(1.-max(0.,cloud))*(.26+.74*smoothstep(.05,.55,lum));
   }
   frag=vec4(clamp(mix(rgb,result,receive),0.,1.)*src.a,src.a);
 }`)
 gl.linkProgram(pg)
 if(!gl.getProgramParameter(pg,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(pg))
 gl.useProgram(pg);gl.disable(gl.DITHER)
 const U=n=>gl.getUniformLocation(pg,n)
 const color=hex=>hex.slice(1).match(/../g).map(v=>parseInt(v,16)/255)
 const [tint,amount,rim]=L.tone,[up,ratio]=L.bounce||['#000000',0]
 gl.uniform4f(U('fill'),...color(tint),amount)
 gl.uniform4f(U('edge'),...color(rim||'#000000'),rim?(L.rimStrength??.56):0)
 gl.uniform4f(U('bounce'),...color(up),ratio)
 gl.uniform2f(U('lightDir'),...(L.direction||[.8,-.42]))
 gl.uniform2f(U('fade'),...(L.rimFade||[.6,.98]))
 gl.uniform1i(U('count'),L.protect?.length||0)
 if(L.protect?.length){
  gl.uniform4fv(U('areas'),L.protect.flatMap(q=>q.slice(0,4)))
  gl.uniform1fv(U('protection'),L.protect.map(q=>q[4]))
 }
 const texture=(unit,key)=>{
   const tex=gl.createTexture()
   gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,tex)
   for(const c of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,c,gl.CLAMP_TO_EDGE)
   for(const c of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,c,gl.LINEAR)
   gl.uniform1i(U(key),unit)
 }
 gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true)
 texture(1,'paint')
 if(mask){
   if(mask.naturalWidth!==w||mask.naturalHeight!==h)throw Error('人物受光蒙版尺寸有误')
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,mask)
 }else gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([255,255,255,255]))
 gl.uniform1i(U('hasPaint'),Number(!!mask))
 texture(0,'portrait')
 const D=L.driver
 const pass=D?p.ambience.passes.find(x=>x.target===D.target&&x.type===D.type):null
 const level=U('level'),shade=U('shade'),angle=U('angle')
 const [x,y,rw,rh]=perf.rect
 const crop=document.createElement('canvas');crop.width=rw;crop.height=rh
 const patch=crop.getContext('2d')
 let loaded=false,prev=null
 gl.viewport(0,0,w,h)
 return (source,t,gain=1,mix={},key)=>{
  if(gl.isContextLost())throw Error('人物受光上下文丢失，请重新打开场景')
  if(!loaded){
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,source)
    if(gl.getError()!==gl.NO_ERROR)throw Error('无法上传受光表演帧')
    loaded=true
  }else if(prev!==key){
    patch.clearRect(0,0,rw,rh)
    patch.drawImage(source,x,y,rw,rh,0,0,rw,rh)
    gl.texSubImage2D(gl.TEXTURE_2D,0,x,y,gl.RGBA,gl.UNSIGNED_BYTE,crop)
  }
  prev=key
  let strength=0,a=0
  if(pass){
    const t0=((t/p.ambience.duration-(D.delay||0))%1+1)%1
    const n=pass.power.length,k=t0*n,i=Math.floor(k)%n,u=k-Math.floor(k)
    const power=pass.power[i]*(1-u)+pass.power[(i+1)%n]*u
    strength=D.strength*(mix[pass.type]??1)*power*(pass.type==='light'?-.7:1)
    a=(pass.phase||0)+2*Math.PI*t0*pass.cycles
  }
  gl.uniform1f(level,gain);gl.uniform1f(shade,strength);gl.uniform1f(angle,a)
  gl.drawArrays(gl.TRIANGLES,0,3)
  return s
 }
}
