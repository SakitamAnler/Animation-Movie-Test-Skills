'use strict'
window.Scenery = (()=>{
 const TAU=Math.PI*2
 const clamp=(n,l=0,h=1)=>Math.min(h,Math.max(l,n))
 const smooth=x=>{x=clamp(x);return x*x*(3-2*x)}
 const ramp=(a,b,v)=>smooth((v-a)/(b-a))
 function decode(src){
  return new Promise((done,fail)=>{const im=new Image();im.onload=()=>done(im);im.onerror=()=>fail(Error('图像解码失败'));im.src=src})
 }
 function board(w,h){const c=document.createElement('canvas');c.width=w;c.height=h;return c.getContext('2d',{alpha:true})}
 const make=(n,fn)=>Array.from({length:n},(_,i)=>fn(i))
 const frac=x=>x-Math.floor(x)
 const noise=x=>frac(Math.sin(x*429.323+11.17)*7932.4)
 function depth(l,x,y,w,h){
  if(l.pins){const P=l.pins;let i=1;while(i<P.length-1&&x>P[i][0])i++
   let a=P[i-1],b=P[i];return a[1]+(x-a[0])/(b[0]-a[0])*(b[1]-a[1])}
  const [k,u=0,v=0]=l.plane;return k+u*x/w+v*y/h
 }
 function supports(l){
  return l.parent?[l.parent,...(l.requires||[])]:l.requires||[]
 }
 function enable(l,shot,vis){
  const stack=[l],seen=new Set()
  while(stack.length){
   const t=stack.pop()
   if(!t||!(vis[t.id]??(t.visible!==false)))return false
   if(seen.has(t.id))continue
   seen.add(t.id)
   for(const key of supports(t))stack.push(shot.layers.find(y=>y.id===key))
  }
  return true
 }
 // Visibility stays independent. Cross-folder motion groups share a single
 // deterministic dial, even when the visibility parent is a later layer.
 function dial(l,p){
  while(l.parent&&!l.motionGroup){
   const host=p.layers.find(v=>v.id===l.parent)
   if(!l.follow&&!l.contacts?.length&&
      (l.pins||host.pins?String(l.pins)!==String(host.pins):
        [0,1,2].some(i=>(l.plane[i]??0)!==(host.plane[i]??0))))break
   l=host
  }
  return l.motionGroup?p.layers.find(v=>v.motionGroup===l.motionGroup):l
 }
 function amplitude(l,p,travel){
  let n=1
  while(l){
   const host=dial(l,p)
   n*=travel[host.id]??1
   if(host.motionGroup)break
   l=host.parent?p.layers.find(y=>y.id===host.parent):null
  }
  return n
 }
 function opacity(l,p,alpha){
  const stack=[l],seen=new Set()
  let n=1
  while(stack.length){
   const t=stack.pop()
   if(seen.has(t.id))continue
   seen.add(t.id)
   n*=alpha[t.id]??1
   for(const key of supports(t))stack.push(p.layers.find(y=>y.id===key))
  }
  return n
 }
 function cycle(s,t){
  const a=(t/s.duration)*TAU
  return {x:.78*Math.sin(a),y:.48*Math.sin(2*a),push:.022*(1-Math.cos(a)),t}
 }
 async function rigData(pack,info){
  const r=pack.rigs[info.key]
  const [base,...art]=await Promise.all([decode(r.base),...r.tiles.map(t=>decode(t[2]))])
  const [x,y,w,h]=info.rect
  const scale=Math.min(1,2304/w)
  const ctx=board(Math.round(w*scale),Math.round(h*scale)),q=ctx.canvas.width/w
  const [fx,fy,fw,fh]=r.crop.map((v,i)=>v*(i%2?h/base.height:w/base.width))
  let prev='',edge
  if(info.tone?.[2]){
    edge=board(ctx.canvas.width,ctx.canvas.height)
    edge.scale(q,q);edge.drawImage(base,0,0,w,h)
    edge.globalCompositeOperation='source-in';edge.fillStyle=info.tone[2];edge.fillRect(0,0,w,h)
    edge.globalCompositeOperation='destination-out';edge.drawImage(base,-.0031*w,.0016*w,w,h)
    if(info.rimFade){
     const [start,end]=info.rimFade
     const grad=edge.createLinearGradient(0,start*h,0,end*h)
     grad.addColorStop(0,'white');grad.addColorStop(1,'transparent')
     edge.globalCompositeOperation='destination-in';edge.fillStyle=grad;edge.fillRect(0,0,w,h)
    }
  }
  function pose(t,talk=0){
   let e=1
   for(let hit of [1.67,5.14,5.55,9.4,13.05,16.3]){
    const d=t-hit
    if(d>=-.09&&d<.16)e=Math.min(e,d<0?smooth(-d/.09):smooth(d/.16))
   }
   let k=Math.round(e*(r.open.length-1)),v=clamp(talk)*(.5-.24*Math.cos(t*22)-.13*Math.cos(t*31)-.13*Math.cos(t*11.4))
   const tiles=[r.open[k][1],r.open[k][0],r.brow,r.mouth[Math.round(v*(r.mouth.length-1))]]
   if(prev===tiles.join())return ctx.canvas
   ctx.save();ctx.imageSmoothingQuality='high';ctx.scale(q,q)
   if(prev){ctx.beginPath();ctx.rect(fx-3,fy-3,fw+6,fh+6);ctx.clip()}
   ctx.clearRect(0,0,w,h);ctx.drawImage(base,0,0,w,h)
   for(const i of tiles){const [dx,dy]=r.tiles[i];ctx.drawImage(art[i],fx+dx*fw/1024,fy+dy*fh/1024,art[i].width*fw/1024,art[i].height*fh/1024)}
   if(info.tone){
    const [s,a]=info.tone
    let g=ctx.createLinearGradient(0,h*.04,0,h*.985)
    const color=n=>s+Math.round(255*clamp(n)).toString(16).padStart(2,'0')
    g.addColorStop(0,color(a*.45));g.addColorStop(.5,color(a*.88));g.addColorStop(1,color(a*1.23))
    ctx.globalCompositeOperation='source-atop';ctx.fillStyle=g;ctx.fillRect(0,0,w,h)
    if(edge){ctx.globalAlpha=.56;ctx.drawImage(edge.canvas,0,0,w,h)}
   }
   ctx.restore();prev=tiles.join();return ctx.canvas
  }
  return pose
 }
 async function replay(pack,info){
  const [w,h]=info.canvas,[x,y,rw,rh]=info.rect
  const base=info.base?await decode(pack.images[info.base]):null
  if(base&&(base.width!==w||base.height!==h))throw Error('人物底层尺寸不符')
  const frames=new Map(),canvas=board(w,h)
  const names=[...new Set(info.frames)]
  if(rw*rh*names.length>165000000)throw Error('人物回放超出浏览器解码预算，请分镜或用较小的透明预览尺寸')
  for(let start=0;start<names.length;start+=16)await Promise.all(names.slice(start,start+16).map(async k=>{
   const a=await decode(pack.images[k])
   if(a.width!==rw||a.height!==rh)throw Error('人物表演尺寸不符')
   frames.set(k,a)
  }))
  if(base)canvas.drawImage(base,0,0)
  let prev
  const frame=t=>{
   const n=info.frames.length,k=Math.max(0,Math.floor(t*info.fps+.00001))
   const key=info.frames[info.loop?k%n:Math.min(n-1,k)]
   if(prev!==key){
    canvas.clearRect(x,y,rw,rh)
    if(base)canvas.drawImage(base,x,y,rw,rh,x,y,rw,rh)
    canvas.drawImage(frames.get(key),x,y)
    prev=key
   }
   frame.key=key
   return canvas.canvas
  }
  return frame
 }
 class Shot{
  constructor(p,pack){this.p=p;this.pack=pack;this.art=new Map();this.rigs=new Map()}
  async init(){
   await Promise.all(this.p.layers.map(async l=>{
    if(l.asset){const im=await decode(this.pack.images[l.asset]);this.art.set(l.id,im)}
    if(l.rig)this.rigs.set(l.id,await rigData(this.pack,l.rig))
    if(l.performance){
      const frame=await replay(this.pack,l.performance)
      if(l.lighting){
        const mask=l.lighting.mask?await decode(this.pack.images[l.lighting.mask]):null
        frame.light=window.SceneReceiver(this.p,l,mask)
      }
      this.rigs.set(l.id,frame)
    }
   }))
   if(this.p.comparison)this.reference=await decode(this.pack.images[this.p.comparison])
   if(this.p.ambience)this.ambient=window.SceneAmbience(this.p,this.art)
   return this
  }
  render(c,opt={}){
   const p=this.p,[W,H]=p.canvas,w=c.canvas.width,h=c.canvas.height
   const aspect=W/H,cropped=Number.isFinite(opt.frameX)&&w/h<aspect
   const vw=cropped?h*aspect:Math.min(w,h*aspect),vh=vw/aspect
   let {t=0,x=0,y=0,push=0,split=0,vis={},alpha={},travel={},solo='',hot='',talk=0,fx=true,showline=false,boardMode='off',clipTime=1}=opt
   const z=solo?0:smooth(split),a=TAU*t/p.duration
   this.ambient?.prepare(c)
   c.resetTransform();c.imageSmoothingQuality='high';c.globalAlpha=1;c.globalCompositeOperation='source-over';c.clearRect(0,0,w,h)
   if(boardMode!=='off'){
    c.fillStyle=boardMode==='light'?'#f5f4ef':boardMode==='ink'?'#152c3b':boardMode==='grid'?'#cfd8dc':'#182d3c'
    c.fillRect(0,0,w,h)
    if(boardMode==='grid'){const gap=Math.ceil(w/68);c.fillStyle='#e6eceb'
     for(let j=0;j<h/gap;j++)for(let i=j%2;i<w/gap;i+=2)c.fillRect(i*gap,j*gap,gap,gap)}
   }
   c.save()
   const center=cropped?clamp(.5+(opt.frameX-.5)*(1+push)/p.safe,w/(2*vw),1-w/(2*vw)):.5
   c.translate(w/2-vw*(center-.5),h/2);c.scale(vw/W,vh/H)
   const mag=solo?.976:((1+push)/p.safe)*(1-z)+.71*z
   if(z>0){
    c.save();c.globalAlpha=z*.33;c.lineWidth=2;c.strokeStyle='#a9d6de';c.setLineDash([14,15])
    for(let y of [-.29,.29]){c.beginPath();c.moveTo(-W*.45,y*H);c.lineTo(W*.45,y*H);c.stroke()}c.restore()
   }
   c.scale(mag,mag)
   const soloList=Array.isArray(solo)?solo:[solo]
   const visible=p.layers.filter(l=>(!opt.only||opt.only.has(l.id))&&(solo?soloList.includes(l.id):enable(l,p,vis)))
   const groups=Array.from(new Set(visible.map(l=>l.group)))
   for(let i=0;i<visible.length;i++){
    const l=visible[i];let m=this.art.get(l.id)
    let [ox,oy,sw,sh]=l.rect||[0,0,W,H]
    c.save()
    let intensity=solo?(alpha[l.id]??1):opacity(l,p,alpha)
    const env=fx&&!solo&&opt.environment!==false&&l.effect!=='actor'
    if(!env&&!solo&&this.ambient?.rain.has(l.id)){c.restore();continue}
    if(env&&!this.ambient&&l.effect==='signal')intensity*=1-(1-z)*.76*(1-Math.pow(Math.max(0,Math.cos(a*3)),6))
    const grp=groups.indexOf(l.group),dep=.70*(grp/Math.max(1,groups.length-1)-.5)+.30*(i/Math.max(1,visible.length-1)-.5)
    if(z>0){
     c.translate(W*.766*dep*z,H*.014*dep*z)
     c.transform(1-.446*z,.19*z,0,1-.07*z,0,0)
     if(hot&&hot!==l.id)intensity*=1-.69*z
    }
    c.translate(-W/2,-H/2)
    if(z>.01&&hot===l.id){c.save();c.globalAlpha=z*.68;c.strokeStyle='#fbe6ac';c.lineWidth=4;c.strokeRect(0,0,W,H);c.restore()}
    c.globalAlpha=clamp(intensity)
    const factor=solo?0:(1-.72*z)*amplitude(l,p,travel)
    const sx=factor*clamp(x,-1,1)
    const sy=factor*clamp(y,-1,1)*.34
    const [d,du=0,dv=0]=l.plane
    if(!l.pins)c.transform(1+sx*du/W,sy*du/W,sx*dv/H,1+sy*dv/H,sx*d,sy*d)
    const motion=fx&&!solo&&!this.ambient&&(env||l.effect==='actor')?1-z:0
    if(l.effect==='actor'&&l.performance&&(!solo||!m)){
      const pose=this.rigs.get(l.id)
      m=pose(opt.freezeActor?0:t);[ox,oy,sw,sh]=l.performance.dest
      const amount=clamp(opt.materialMix?.lighting??1)
      if(pose.light&&fx&&!solo&&opt.environment!==false&&amount){
        m=pose.light(m,t,amount,opt.materialMix,pose.key)
      }
    }else if(l.effect==='actor'&&this.rigs.has(l.id)&&!solo){
      m=this.rigs.get(l.id)(fx?t:0,fx?talk:0);[ox,oy,sw,sh]=l.rig.rect
      if(motion)c.translate(.0011*W*motion*Math.sin(2*a),.00155*H*motion*Math.sin(4*a))
    }
    if(motion){
     const [ax,ay,aw,ah]=l.effectRect||[ox,oy,sw,sh]
     const around=(u,v,rot)=>{c.translate(u,v);c.rotate(rot*motion);c.translate(-u,-v)}
     if(l.effect==='cloud')c.translate(W*.0018*Math.sin(a)*motion,0)
     if(l.effect==='reflection')c.translate(W*.0006*Math.sin(7*a)*motion,H*.00035*Math.cos(12*a)*motion)
     if(l.effect==='bloom')around(ax+.65*aw,ay+ah*.76,.0026*(Math.sin(4*a)+.32*Math.sin(9*a)))
     if(l.effect==='leaves')around(ax+aw*.5,ay+ah*.8,.0022*Math.sin(5*a))
     if(l.effect==='near')around(ax+aw*.5,ay+ah,.015*Math.sin(4*a)+.01*Math.sin(7*a))
     if(l.effect==='branch')around(ax+.16*aw,ay,.012*Math.sin(3*a)+.006*Math.sin(8*a))
     if(l.effect==='drape')around(ax+.44*aw,ay,.008*Math.sin(2*a)+.004*Math.sin(5*a))
    }
    if(motion>0&&(l.effect==='drizzle'||l.effect==='shower')){
     const close=l.effect==='shower'
     const dx=-frac(t/p.duration*(close?2:1))*W,dy=frac(t/p.duration*(close?19:10))*H
     c.save();c.beginPath();c.rect(0,0,W,H);c.clip()
     for(const u of [dx,dx+W])for(const v of [dy-H,dy])c.drawImage(m,ox+u,oy+v,sw,sh)
     c.restore()
    }else if(l.pins&&!solo){
     for(let j=1;j<l.pins.length;j++){
       const [x0,v0]=l.pins[j-1],[x1,v1]=l.pins[j],p0=Math.max(ox,x0),p1=Math.min(ox+sw,x1)
       if(p0>=p1)continue
       const slope=(v1-v0)/(x1-x0),bias=v0-slope*x0
       const p2=Math.min(ox+sw,p1+W/vw*.52)
       c.save();c.transform(1+sx*slope,sy*slope,0,1,sx*bias,sy*bias)
       opt.observeTransform?.(l.id,c.getTransform(),p0,p1)
       c.drawImage(m,(p0-ox)*m.width/sw,0,(p2-p0)*m.width/sw,m.height,p0,oy,p2-p0,sh);c.restore()
     }
    }else{
     opt.observeTransform?.(l.id,c.getTransform(),ox,ox+sw)
     if(!(env&&this.ambient?.(c,l.id,t,[ox,oy,sw,sh],1-z,opt.materialMix)))c.drawImage(m,ox,oy,sw,sh)
    }
    if(motion&&l.effect==='water'&&l.water){
     const [wx,wy,ww,wh]=l.water
     c.save();c.fillStyle='#fffdeb';c.globalCompositeOperation='screen'
     for(let j=1;j<84;j++){
      const r=noise(j),s=noise(j+93),delay=noise(j+355)
      const life=clamp(Math.sin(a*(6+j%9)+delay*TAU))**9
      if(life<.03)continue
      const px=(wx+ww*r)*W,py=(wy+wh*s)*H
      if(px<ox||px>ox+sw||py<oy||py>oy+sh)continue
      c.globalAlpha=clamp(intensity*life*motion*(.73-.24*r));const size=W*.0011*(.52+s)
      c.beginPath();c.ellipse(px,py,size*(.8+life),size*.29,0,0,TAU);c.fill()
      if(life>.89&&j%4===0){c.fillRect(px-size*.13,py-size*1.3,size*.25,2.6*size)}
     }
     c.restore()
    }
    if(motion&&l.effect==='ripples'&&l.water){
     const [wx,wy,ww,wh]=l.water
     c.save();c.strokeStyle='#daeef9'
     for(let j=0;j<39;j++){
      const p=noise(j+311),q=noise(j+912)
      const life=frac(a/TAU*(14+j%7)+noise(j+194))
      const X=(wx+ww*(.5+(p-.5)*(.6+q*.35)))*W,Y=(wy+wh*q)*H
      if(X<ox||X>ox+sw||Y<oy||Y>oy+sh)continue
      const r=W*.012*(.38+.62*q)*(.11+.89*life)
      c.globalAlpha=intensity*motion*.59*Math.sin(Math.PI*life)**2
      c.lineWidth=W*.00049*(1-.35*life)
      c.beginPath();c.ellipse(X,Y,r,r*(.10+.08*q),0,0,TAU);c.stroke()
     }
     c.restore()
    }
    if(motion&&l.effect==='dust'){
     c.save();c.fillStyle='#ffe8b9'
     for(let j=0;j<46;j++){
      let r=noise(j+4),v=noise(j+77),d=noise(j+16)
      c.globalAlpha=clamp((.17+.15*Math.sin(a*3+14*r))*motion*intensity);c.beginPath()
      c.arc((.31+.44*r+.012*Math.sin(a+9*d))*W,(.20+.59*v+.034*Math.cos(a*2+9*r))*H,1.5+2*d,0,TAU);c.fill()
     }c.restore()
    }
    c.restore()
   }
   c.restore()
   if(showline&&!solo&&z<.7&&p.line){
    const actor=visible.find(l=>l.effect==='actor')
    if(actor){c.save();c.globalAlpha=clamp(clipTime)*(1-z);let left=w*.072
     const G=c.createLinearGradient(0,.715*h,0,h);G.addColorStop(0,'rgba(4,17,32,0)');G.addColorStop(.76,'rgba(2,15,29,.65)');G.addColorStop(1,'rgba(2,15,29,.84)')
     c.fillStyle=G;c.fillRect(0,.71*h,w,h*.29);c.fillStyle='#c7e6df'
     c.font='600 '+(.029*h)+'px "Microsoft YaHei",sans-serif';c.fillText(actor.name,left,h*.825)
     c.fillStyle='#fff';c.font='500 '+(.042*h)+'px "Songti SC","Noto Serif CJK SC","SimSun",serif';c.fillText(p.line,left,h*.905,w*.84);c.restore()
    }
   }
   return visible.map(l=>l.id)
  }
 }
 return {Shot,cycle,enable,supports,dial,amplitude,opacity,depth,clamp,smooth,ramp,decode,board}
})()
