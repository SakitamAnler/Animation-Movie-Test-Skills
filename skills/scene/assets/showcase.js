'use strict'
// Optional reversible showcase. Each sheet uses the same projection and render
// code as the finished shot. Freeze *one* instant before spreading the stack.
;window.installShowcase=({A,$,album,view,ratio,visual,reduced,resize,refresh,adjust,unfold,zh,time,point})=>{
 const spec=album.showcase,box=$('box'),S=window.Scenery,{state}=A,clamp=S.clamp
 const insert=(el,markup,where='beforeend')=>el.insertAdjacentHTML(where,markup)
 const icon=(path)=>'<svg viewBox="0 0 24 24"><path d="'+path+'"/></svg>'
 const btn=(id,cn,en,path)=>'<button id="'+id+'">'+icon(path)+'<span data-en="'+en+'">'+cn+'</span></button>'
 const mark=(id,on)=>$(id).setAttribute('aria-pressed',String(on))
 const label=(id,cn,en)=>{
   const span=$(id).querySelector('span')
   span.textContent=zh()?cn:en;span.dataset.zh=cn;span.dataset.en=en
   $(id).setAttribute('aria-label',span.textContent)
 }
 const reverse=new Image()
 reverse.id='reverse';reverse.draggable=false;reverse.src=album.images[spec.back]
 box.append(reverse)
 const ready=reverse.decode().then(()=>{
   if(Math.abs(reverse.naturalWidth/reverse.naturalHeight/ratio-1)>=.005)throw Error('背面比例须与正面相同')
 })
 insert(box,'<i id="rim" aria-hidden="true"></i>')
 insert(box,'<div id="floor" aria-hidden="true"></div>','beforebegin')
 insert($('play'),btn('orbit','巡航','Orbit','M20 7c-2-3-7-3-12-1S0 12 3 15s9 3 14 0 6-6 3-8ZM14 6l6 1-1-5M11 10h2v2h-2z')+
   btn('flip','翻面','Flip','M7 8v8l10 3V5ZM4 5c-3 3-3 11 0 14m16 0c3-3 3-11 0-14M4 14v5H1M20 10V5h3')+
   btn('face','回正','Centre','M3 10V4h6M15 4h6v6M3 14v6h6m6 0h6v-6M9 12h6m-3-3v6')+'<i class="break"></i>','beforebegin')
 insert($('full'),btn('enter','入景','Enter','M10 3H4v18h16V9m-3-6h5v5m0-5L12 13'),'beforebegin')
 insert(view,`<div class="guide"><span id="side" aria-live="polite"></span><span id="gesture"></span></div>
  <section id="table" hidden>
   <canvas id="sheets" tabindex="0"></canvas>
   <div id="rack">
    <div id="caption" aria-live="polite"></div>
    <div id="spacing"><span data-en="Stack">合拢</span><input type="range" id="spread" min="0" max="100" step="1" value="100"><span data-en="Spread">展开</span></div>
    <div id="picks"></div>
   </div>
  </section>`)
 const sheets=spec.sheets.map(g=>({...g,only:new Set(g.layers)}))
 const n=sheets.length,desk=$('sheets'),pad=desk.getContext('2d')
 const create=(w,h)=>Object.assign(document.createElement('canvas'),{width:w,height:h})
 const front=album.shots[0]
 const state3=A.gallery={u:1,selection:-1,orbit:!reduced,full:false,yaw:reduced?0:-9,pitch:reduced?0:3,back:false}
 let aim=state3.yaw,tip=state3.pitch,drag=null,phase=-.82,overX=0,overY=0,latest='',anim=0
 let vx=0,vy=0,turn=null
 // Exact critical damping. Drag tracks the pointer directly. When released
 // the spring inherits the velocity measured over the last 85 milliseconds.
 const damp=(x,v,goal,dt,rate)=>{
   const d=x-goal,h=v+rate*d,k=Math.exp(-rate*dt)
   return [goal+(d+h*dt)*k,(v-rate*h*dt)*k]
 }
 // Integrated velocity with a short acceleration and a longer braking tail.
 const sweep=(t,r=.25,f=.43)=>{
   if(t<=0||t>=1)return clamp(t)
   const area=1-r*.5-f*.6
   if(t<r){const u=t/r;return r*(u**3-.5*u**4)/area}
   if(t<1-f)return (t-r*.5)/area
   const v=(1-t)/f
   return 1-f*v**4*(1-.6*v)/area
 }
 function turnTo(goal){
   const delta=goal-state3.yaw
   aim=goal
   if(reduced||Math.abs(delta)<.05){state3.yaw=goal;state3.pitch=tip;vx=vy=0;turn=null;return}
   if(Math.abs(delta)<38){turn=null;return}
   const duration=.49+.60*Math.min(1,Math.abs(delta)/180)
   turn={start:state3.yaw,delta,duration,t:0,speed:clamp(vx,-260,260)}
 }
 const managed=()=>!state3.full&&!state.separate
 // Keep the tilted near corners inside the viewport without changing the
 // pointer mapping or relaying out the canvas at each intermediate angle.
 let frameW=0,frameH=0
 function fit(y,pitch){
   if(!frameW||!frameH)return 1
   const a=Math.abs(Math.sin(y)),b=Math.abs(Math.cos(y))
   const c=Math.abs(Math.sin(pitch)),d=Math.abs(Math.cos(pitch))
   const depth=innerWidth<=600&&innerHeight>=innerWidth?920:Math.max(innerWidth*1.15,1200)
   const near=(frameW*a*d+frameH*c)/(2*depth)
   const vertical=(frameH*d+frameW*a*c)/(innerHeight*.939)+near
   const horizontal=frameW*b/(innerWidth*.975)+near
   const k=Math.max(vertical,horizontal)
   return 1/(1+Math.max(0,k-1))
 }
 new ResizeObserver(entries=>{
   const r=entries[0].contentRect
   frameW=r.width;frameH=r.height;latest='';pose()
 }).observe(box)
 function orbit(on){
   state3.orbit=on;mark('orbit',on)
   if(on){
     turn=null;aim=state3.yaw
     phase=Math.asin(clamp((state3.yaw-Math.round(state3.yaw/180)*180)/12,-1,1))
   }
 }
 function reset(){
   drag=null;orbit(false)
   tip=0;overX=overY=0
   turnTo(Math.round(state3.yaw/360)*360)
   point(0,0);pose()
 }
 function flip(){
   orbit(false);tip=0
   // Pressing Flip a second time reverses the same path, even mid-turn.
   const face=Math.round(aim/180)
   turnTo((face+(face%2?-1:1))*180)
   pose()
 }
 function enter(){
   adjust(false)
   if(state.separate)unfold(false)
   state3.full=!state3.full
   view.classList.toggle('card',!state3.full)
   view.classList.toggle('inside',state3.full)
   if(state3.full){point(0,0);overX=overY=0}
   translate();resize()
 }
 function pose(){
   if(!managed())return
   const {yaw:y,pitch:x}=state3,rad=y*Math.PI/180,sign=Math.cos(rad)
   const now=sign<0
   if(state3.back!==now){state3.back=now;updateSide()}
   const p=x.toFixed(2)+','+y.toFixed(2)
   if(latest===p)return
   latest=p
   const z=fit(rad,x*Math.PI/180).toFixed(5)
   box.style.setProperty('--turn','scale3d('+z+','+z+','+z+') rotateX('+x.toFixed(3)+'deg) rotateY('+y.toFixed(3)+'deg)')
   box.style.setProperty('--shine',Math.round(50+93*Math.sin(rad))+'%')
   $('floor').style.setProperty('--length',.2+.8*Math.abs(sign))
   box.classList.toggle('flipped',now)
 }
 function tick(dt,running){
   if(!managed())return
   if(!drag&&state3.orbit&&running){
     phase+=dt*.56
     aim=Math.round(aim/180)*180+12*Math.sin(phase);tip=4.5*Math.sin(phase*2+.7)
   }
   if(!drag){
     if(reduced&&!state3.orbit){
       state3.yaw=aim;state3.pitch=tip;vx=vy=0
     }else{
       if(turn){
         const p=turn,old=state3.yaw
         p.t=Math.min(1,p.t+dt/p.duration)
         const t=p.t
         state3.yaw=p.start+p.delta*sweep(t)+p.speed*p.duration*t*(1-t)**5
         if(dt>0)vx=(state3.yaw-old)/dt
         if(t===1){turn=null;state3.yaw=aim;vx=0}
       }else [state3.yaw,vx]=damp(state3.yaw,vx,aim,dt,state3.orbit?11:9)
       ;[state3.pitch,vy]=damp(state3.pitch,vy,tip,dt,11)
     }
   }
   const a=Math.sin(state3.yaw*Math.PI/180)
   point(clamp(-a*2.5+overX,-1,1),clamp(state3.pitch*.108+overY,-1,1))
   pose()
 }
 function touch(e){
   if(!managed()||e.button!==0||!e.isPrimary)return
   const {yaw,pitch}=state3
   if(drag)return
   drag={x:e.clientX,y:e.clientY,yaw,pitch,id:e.pointerId,active:false,trail:[[e.timeStamp,yaw,pitch]]}
   box.setPointerCapture(e.pointerId)
 }
 function move(e){
   if(!managed())return
   if(drag&&drag.id===e.pointerId){
     const dx=e.clientX-drag.x,dy=e.clientY-drag.y
     if(!drag.active&&Math.abs(dx)+Math.abs(dy)<4)return
     drag.active=true;orbit(false);turn=null
     aim=drag.yaw+dx*235/Math.min(980,box.clientWidth)
     tip=clamp(drag.pitch-dy*67/box.clientHeight,-50,50)
     state3.yaw=aim;state3.pitch=tip;overX=overY=0;pose()
     const log=drag.trail
     log.push([e.timeStamp,aim,tip])
     while(log.length>2&&e.timeStamp-log[0][0]>85)log.shift()
   }else{
     const r=box.getBoundingClientRect()
     overX=clamp((r.left+r.width/2-e.clientX)/r.width*1.35,-.7,.7)
     overY=clamp((r.top+r.height/2-e.clientY)/r.height*1.35,-.7,.7)
   }
 }
 function release(e){
   if(!drag||e.pointerId!==drag.id)return
   if(drag.active){
     const start=drag.trail[0],dt=e.timeStamp-start[0]
     const coast=e.type==='pointerup'&&dt>=5&&e.timeStamp-drag.trail.at(-1)[0]<79&&!reduced
     vx=coast?clamp((aim-start[1])*1000/dt,-340,340):0
     vy=coast?clamp((tip-start[2])*1000/dt,-90,90):0
     const destination=aim+vx*.14,base=180*Math.round(destination/180)
     aim=base+clamp(destination-base,-30,30)
     tip=clamp(tip+vy*.1,-20,20)
     if(reduced){state3.yaw=aim;state3.pitch=tip;pose()}
   }else if(!view.classList.contains('clean'))adjust(false)
   else $('bringBack').click()
   drag=null
 }
 box.onpointerdown=touch;box.onpointermove=move;box.onpointerleave=()=>{overX=overY=0}
 box.onpointerup=box.onpointercancel=box.onlostpointercapture=release
 // Pointer capture retargets doubleclick from the face to the frame.
 box.addEventListener('dblclick',e=>{if(e.target!==visual&&managed())reset()})
 $('orbit').onclick=()=>orbit(!state3.orbit)
 $('flip').onclick=flip;$('face').onclick=reset;$('enter').onclick=enter
 const picks=[]
 for(let i=-1;i<=n;i++){
   const b=document.createElement('button'),s=document.createElement('span')
   if(i!==-1){
     const num=document.createElement('small');num.textContent=i===n?'↺':String(i+1).padStart(2,'0')
     b.append(num)
   }
   s.textContent=i===-1?'全部':i===n?'背面':sheets[i].label
   s.dataset.en=i===-1?'All':i===n?'Reverse':sheets[i].en
   b.append(s);b.onclick=()=>select(i);$('picks').append(b);picks.push(b)
 }
 const spread=$('spread')
 function updateSide(){
   const back=state3.back&&managed()
   $('side').textContent=back?(zh()?'背面':'Reverse'):''
   $('clock').textContent=back?spec.backTime:front.time||''
   $('title').textContent=back?(zh()?spec.backLabel:spec.backEn):document.title
   for(const id of ['air','actor','depth','adjust'])$(id).disabled=back
   if(back)adjust(false)
   mark('flip',back)
 }
 function caption(){
   const i=state3.selection
   $('caption').textContent=i<0?(zh()?'拖动调节间距，点选查看单组。':'Drag to spread. Select a group to inspect.'):
    i===n?(zh()?spec.backLabel:spec.backEn):(zh()?sheets[i].label+' · '+sheets[i].layers.length+' 层':sheets[i].en+' · '+sheets[i].layers.length+' layer'+(sheets[i].layers.length>1?'s':''))
   spread.disabled=i!==-1
   for(let j=0;j<picks.length;j++)picks[j].setAttribute('aria-pressed',String(j===i+1))
 }
 function translate(){
   label('enter',state3.full?'回卡面':'入景',state3.full?'Card':'Enter')
   for(const id of ['orbit','flip','face'])$(id).setAttribute('aria-label',$(id).textContent)
   reverse.alt=zh()?spec.backLabel:spec.backEn
   $('gesture').textContent=matchMedia('(pointer:coarse)').matches?(zh()?'拖动旋转 · 轻点翻面按钮':'Drag to turn · Tap Flip'):(zh()?'拖动 360° · F 翻面 · 双击回正':'Drag 360° · F to flip · Double-click to centre')
   if(managed())visual.setAttribute('aria-label',zh()?'拖动旋转，F 翻面，Home 回正，L 拆解':'Drag to turn. F flips, Home centres, L separates.')
   else visual.setAttribute('aria-label',zh()?'移动指针调整视点，空格暂停':'Move to look around. Space pauses.')
   spread.setAttribute('aria-label',zh()?'图层间距':'Layer spacing')
   desk.setAttribute('aria-label',zh()?'图层拆解，左右键调整间距':'Layer breakdown. Adjust with left and right arrows.')
   updateSide();caption()
 }

 let cells=[],hot=[]
 // Reuse the sampled planes for the entire interaction, including a slow drag.
 function sample(t,width=1280,extra={}){
   const h=Math.round(width/ratio)
   cells=sheets.map((s,i)=>{
     const c=cells[i]?.width===width?cells[i]:create(width,h)
     A.renderAt(c.getContext('2d'),t,{...extra,only:s.only})
     return c
   })
   return cells
 }
 // The README animation calls this same painter on a smaller surface.
 function paint(ctx,u=1,i=-1,options={}){
   const W=ctx.canvas.width,H=ctx.canvas.height,lab=options.labels!==false
   const tight=W/H<1.15,solo=i>=0,grid=!solo&&tight
   const count=grid?Math.ceil(n/2):1
   const w0=Math.min(W*.928,H*ratio*.936),h0=w0/ratio
   const h1=grid?Math.min(H*.877/count,W*.44/ratio):Math.min(H*(lab ? .675 : .72),W/(n*.49+.28))
   const w1=grid?h1*ratio:Math.min(W*.946/(1+(n-1)*(options.gap??.72)),h1*ratio*.735)
   const dx=grid?W*.49:Math.min((W*.946-w1)/(n-1),w1*(options.gap??.72))
   const dy=grid?0:Math.min(h1*.18,H*.122)
   const skew=grid?-.03:.24,fade=solo?0:u
   const w=w0+(w1-w0)*fade,h=h0+(h1-h0)*fade
   const start=solo?i:0,end=solo?i+1:n
   ctx.save();ctx.resetTransform();ctx.clearRect(0,0,W,H)
   if(options.background){
     const g=ctx.createLinearGradient(0,0,W,H);g.addColorStop(0,'#d9e9e5');g.addColorStop(.43,'#f7f7f1');g.addColorStop(1,'#d3e5ee')
     ctx.fillStyle=g;ctx.fillRect(0,0,W,H)
   }
   hot=[]
   for(let j=start;j<end;j++){
     const last=grid&&n%2&&j===n-1
     const k=grid?(last?0:j%2-.5):j-(n-1)/2
     const x=W/2+k*dx*fade
     const y=H/2+fade*(grid?(Math.floor(j/2)-(count-1)/2)*H/count-H*.014:((j/(n-1)-.5)*dy-(lab?H*.045:0)))
     const r=Math.max(2,Math.min(w,h)*.032)
     const s=skew*fade,b=grid?0:-.036*fade
     const stroke=Math.max(1,h*.0034)
     ctx.save();ctx.transform(1,s,b,1,x,y)
     const rect=()=>{ctx.beginPath();ctx.roundRect(-w/2,-h/2,w,h,r)}
     rect()
     const glass=solo?1:fade
     // Interior remains transparent. Keep the cast shadow outside the sheet.
     if(glass>0){
       ctx.save();ctx.globalAlpha=glass
       ctx.beginPath();ctx.rect(-w,-h,2*w,2*h);ctx.roundRect(-w/2,-h/2,w,h,r)
       ctx.clip('evenodd')
       ctx.shadowColor='rgba(30,60,74,0.34)';ctx.shadowOffsetX=-h*.017;ctx.shadowOffsetY=h*.026;ctx.shadowBlur=h*.048
       ctx.fillStyle='#b6d0d5';rect();ctx.fill()
       ctx.restore();ctx.save();ctx.globalAlpha=glass
       const base=ctx.createLinearGradient(-w/2,-h/2,w/2,h/2)
       base.addColorStop(0,'#ffffff8f');base.addColorStop(.34,'#ebf5f738');base.addColorStop(.67,'#ecf4f558');base.addColorStop(1,'#effaff80')
       rect();ctx.fillStyle=base;ctx.fill()
       ctx.restore()
     }
     ctx.save();rect();ctx.clip()
     ctx.drawImage(j===n?reverse:cells[j],-w/2,-h/2,w,h)
     ctx.restore()
     if(glass>.001){
       ctx.save();ctx.globalAlpha=glass
       ctx.strokeStyle='#28485b66';ctx.lineWidth=stroke;rect();ctx.stroke()
       ctx.lineWidth=stroke*.82;ctx.strokeStyle='#ffffffcf';ctx.beginPath()
       ctx.roundRect(-w/2+stroke,-h/2+stroke,w-stroke*2,h-stroke*2,Math.max(0,r-stroke));ctx.stroke()
       ctx.restore()
     }
     ctx.restore()
     if(lab&&!solo&&u>.56){
       ctx.save();ctx.globalAlpha=clamp((u-.56)/.44)
       ctx.textBaseline='middle';ctx.textAlign='center';ctx.fillStyle='#274457'
       const font=Math.min(Math.round(H*(grid?.024:.033)),Math.round(w*.115))
       ctx.font='600 '+font+'px ui-monospace,Consolas,monospace'
       ctx.fillText(String(j+1).padStart(2,'0'),x+b*h/2,y+h/2+font*1.72)
       ctx.restore()
     }
     hot.push({j,x,y,w,h,s,b})
   }
   ctx.restore()
 }
 function draw(){
   if(!state.separate||!cells.length)return
   spread.value=String(Math.round(state3.u*100));spread.style.setProperty('--p',spread.value+'%')
   paint(pad,state3.u,state3.selection)
 }
 function size(){
   if(!state.separate)return
   const dpr=Math.min(2,devicePixelRatio||1,2400/Math.max(1,desk.clientWidth))
   desk.width=Math.max(1,Math.round(desk.clientWidth*dpr))
   desk.height=Math.max(1,Math.round(desk.clientHeight*dpr))
   draw()
 }
 function select(i){
   cancelAnimationFrame(anim)
   state3.selection=i;caption();draw()
 }
 function split(on){
   cancelAnimationFrame(anim)
   view.classList.toggle('spread',on);$('table').hidden=!on
   if(on){
     sample(time(),Math.min(1840,Math.max(1060,Math.round(innerWidth*devicePixelRatio))),{air:true,actor:true})
     state3.selection=-1;state3.u=reduced?1:0;caption();size()
     const start=performance.now()
     if(!reduced){
       const step=now=>{
        state3.u=sweep((now-start)/1280,.19,.56)
        draw()
        if(now-start<1280)anim=requestAnimationFrame(step)
       }
       anim=requestAnimationFrame(step)
     }
   }else{
     cells=[];pose();resize()
   }
   translate()
 }
 function setSpread(u){
   cancelAnimationFrame(anim);state3.u=clamp(u)
   state3.selection=-1;caption();draw()
 }
 spread.oninput=()=>setSpread(Number(spread.value)/100)
 let pick=null
 desk.onpointerdown=e=>{
   if(e.button!==0||!e.isPrimary)return
   desk.setPointerCapture(e.pointerId)
   pick={x:e.clientX,y:e.clientY,u:state3.u,id:e.pointerId}
 }
 desk.onpointermove=e=>{
   if(!pick||pick.id!==e.pointerId)return
   const delta=e.clientX-pick.x
   if(Math.abs(delta)>4||pick.moved){
     pick.moved=true;setSpread(pick.u+delta/(desk.clientWidth*.58))
   }
 }
 desk.onpointerup=e=>{
   if(!pick||pick.id!==e.pointerId)return
   const tapped=!pick.moved;pick=null
   if(!tapped)return
   if(state3.selection>=0)return select(-1)
   const r=desk.getBoundingClientRect()
   const x=(e.clientX-r.left)*desk.width/r.width,y=(e.clientY-r.top)*desk.height/r.height
   const hit=hot.slice().reverse().find(q=>Math.abs(x-q.x-q.b*(y-q.y))<=q.w/2&&Math.abs(y-q.y-q.s*(x-q.x))<=q.h/2)
   if(hit)select(hit.j)
 }
 desk.onpointercancel=desk.onlostpointercapture=()=>{pick=null}
 function key(e){
   if(e.ctrlKey||e.metaKey||e.altKey||e.repeat&&e.code==='KeyF')return false
   if(state.separate){
     if(e.key==='Escape'&&state3.selection!==-1){select(-1);return true}
     if(e.target===desk&&(e.key==='ArrowLeft'||e.key==='ArrowRight')){e.preventDefault();setSpread(state3.u+(e.key==='ArrowLeft'?-.05:.05));return true}
     return e.code==='Space'&&e.target.tagName!=='BUTTON'
   }
   if(e.key==='Escape'&&state3.full&&$('mix').hidden&&!view.classList.contains('clean')&&!document.fullscreenElement){enter();return true}
   if(!managed()||e.target.tagName==='INPUT')return false
   if(e.code==='KeyF'){flip();return true}
   if(e.target!==visual)return false
   if(e.key==='Home'){reset();return true}
   if(!e.key.startsWith('Arrow'))return false
   e.preventDefault();orbit(false)
   if(turn){aim=state3.yaw;turn=null}
   aim+=({ArrowLeft:-10,ArrowRight:10}[e.key]||0)
   tip=clamp(tip+({ArrowUp:-5,ArrowDown:5}[e.key]||0),-50,50)
   return true
 }
 view.classList.add('card','exhibit')
 new ResizeObserver(size).observe(desk)
 orbit(!reduced);pose()
 A.sampleDeck=sample;A.paintDeck=paint
 return {ready,resize:size,card:managed,tick,key,reset,split,translate}
}
