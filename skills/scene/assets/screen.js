'use strict'
;(()=>{
 const $=id=>document.getElementById(id)
 const album=JSON.parse($('data').textContent),p=album.shots[0],duration=p.duration
 const S=window.Scenery,visual=$('image'),c=visual.getContext('2d')
 const actor=p.layers.find(l=>l.effect==='actor')
 const loop=actor?.performance?.loop!==false
 const fps=actor?.performance?.fps||p.ambience?.fps||30
 const receives=!!(actor?.performance&&actor.lighting)
 const state={air:!!p.ambience||receives,actor:!!actor&&!p.screenEmpty,depth:p.layers.some(l=>l.plane.some(x=>x!==0)||l.pins)}
 const shot=new S.Shot(p,album),seek=$('seek'), reduced=matchMedia('(prefers-reduced-motion: reduce)').matches
 let last=0,t=0,x=0,y=0,dx=0,dy=0,prev=0,auto=!reduced,ready=false,raf,hover
 const A=window.sceneApp={screen:true,shots:[p],getShot:async()=>shot,state,shot,duration,suspend(){
   cancelAnimationFrame(raf);auto=false;last=0
 }}
 const view=$('view'),mix=$('mix'),ratio=p.canvas[0]/p.canvas[1]
 const types=[...new Set((p.ambience?.passes||[]).map(e=>e.type))]
 const names={wind:['风','Wind'],water:['海面','Water'],light:['光斑','Light'],shade:['树影','Shade'],dust:['浮尘','Dust'],ripple:['涟漪','Ripples'],depth:['视差幅度','Parallax'],rain:['雨势','Rain'],splash:['雨点','Impacts']}
 names.cloud=['云影','Clouds']
 names.lighting=['人物受光','Relight']
 if(receives)types.push('lighting')
 const toggles=['actor','depth','air'],initial={...state},sliders=new Map()
 let zh=true,framing,split=0,splitRaf,gallery
 state.separate=false
 $('separate').hidden=p.layers.length<2
 state.gain={}
 $('clock').textContent=p.time||''
 $('tag').textContent=p.sceneNo||'01'
 view.style.setProperty('--ratio',ratio)
 view.classList.toggle('portrait',ratio>1.4)
 $('actor').hidden=!state.actor
 $('air').hidden=!state.air;$('depth').hidden=!state.depth
 const coupled={...(types.includes('rain')?{splash:'rain'}:{}),...(types.includes('cloud')?{shade:'cloud'}:{})}
 for(const type of [...types.filter(t=>!coupled[t]),...(state.depth?['depth']:[])]){
   const label=document.createElement('label'),title=document.createElement('span')
   const input=document.createElement('input'),amount=document.createElement('output')
   title.textContent=names[type][0];title.dataset.en=names[type][1]
   Object.assign(input,{type:'range',id:'gain-'+type,max:'100',min:'0',value:'100',step:'1'})
   label.htmlFor=input.id;amount.setAttribute('for',input.id)
   label.append(title,input,amount);$('ranges').append(label)
   const update=()=>{
     state.gain[type]=input.value/100
     for(const [k,parent] of Object.entries(coupled))if(parent===type&&types.includes(k))state.gain[k]=state.gain[type]
     amount.value=input.value+'%';input.style.setProperty('--p',amount.value)
   }
   sliders.set(type,{input,update});input.oninput=()=>{update();refresh()};update()
 }
 function translate(){
   document.documentElement.lang=zh?'zh-CN':'en'
   document.querySelectorAll('[data-en]').forEach(n=>{
     n.dataset.zh??=n.textContent;n.textContent=zh?n.dataset.zh:n.dataset.en
   })
   $('lang').textContent=zh?'EN':'中'
   const name=zh?(actor?.name||'人物'):(actor?.id==='kurusu'?'Kurusu':'Character')
   $('actorName').textContent=name
   const place=zh?p.title:({platform:'Before the last train',rain:'A passing shower',bend:'Hydrangea bend'}[p.id]||p.title)
   document.title=$('title').textContent=(initial.actor?name+' · ':'')+place
   const access={hide:['隐藏界面','Hide controls'],bringBack:['显示界面','Show controls'],lang:['English','中文'],
     theme:['切换明暗','Switch theme'],close:['关闭调节','Close'],image:['移动指针调整视点，空格暂停','Move to look around. Space pauses.'],mix:['环境调节','Environment']}
   for(const [id,pair] of Object.entries(access))$(id).setAttribute('aria-label',pair[zh?0:1])
   for(const id of ['air','depth','actor','adjust','full','separate'])$(id).setAttribute('aria-label',$(id).textContent)
   document.querySelector('nav').setAttribute('aria-label',zh?'工具':'Tools')
   gallery?.translate()
   mark()
 }
 function paint(ctx,time,config={}){
  const person=config.actor??state.actor,env=config.air??state.air
  const vis=actor?{[actor.id]:person}:{}
  const z=config.split??0
  return shot.render(ctx,{t:time,environment:env,vis,x:config.x||0,y:config.y||0,fx:true,
    split:z,boardMode:z>0?'ink':'off',
    frameX:config.frameX,only:config.only,push:config.push??0,materialMix:config.gain??state.gain,freezeActor:!!config.freezeActor})
 }
 A.renderAt=paint
 function refresh(){
   if(!ready||state.separate&&gallery)return
   const k=state.gain.depth??1
   if(split>0&&framing!=null){
     const layer=S.clamp(split*1.5)
     // Blend to a full-width view before spreading the planes on a narrow screen.
     const bh=Math.round(visual.height*(1-layer)+visual.width/ratio*layer)
     const proof=A.proof??=document.createElement('canvas')
     if(proof.width!==visual.width||proof.height!==bh){proof.width=visual.width;proof.height=bh}
     paint(proof.getContext('2d'),t,{x:x*k,y:y*k,frameX:framing*(1-layer)+.5*layer,split})
     c.fillStyle='#182d3c';c.fillRect(0,0,visual.width,visual.height)
     c.drawImage(proof,0,Math.round((visual.height-bh)/2))
   }else paint(c,t,{x:x*k,y:y*k,frameX:framing,split})
   seek.value=String(Math.round(1000*t/duration));seek.style.setProperty('--p',100*t/duration+'%')
   const fmt=v=>Math.floor(v/60)+':'+String(Math.floor(v%60)).padStart(2,'0')
   $('elapsed').textContent=fmt(t)+' / '+fmt(duration)
 }
 function resize(){
   const cap=Math.min(p.canvas[0],1920),h=visual.clientHeight||1,w=visual.clientWidth||1
   const width=Math.min(cap,Math.max(960,Math.round(h*ratio*(devicePixelRatio||1))))
   framing=w/h<ratio-.02?(p.id==='platform'?(initial.actor ? .46 : .648):p.id==='rain'?(initial.actor ? .618 : .445):p.focus?.[0]??.5):undefined
   visual.width=Math.max(1,Math.round(width*(framing===undefined?1:w/h/ratio)))
   visual.height=Math.max(1,Math.round(width/ratio))
   gallery?.resize()
   refresh()
 }
 function mark(){
   const caption=auto?(zh?'暂停':'Pause'):(zh?'播放':'Play')
   $('play').setAttribute('aria-label',caption);$('playLabel').textContent=caption
   $('mark').setAttribute('d',auto?'M5 4h5v16H5zM14 4h5v16h-5z':'M6 3l14 9-14 9z')
 }
 function tick(now){
   const dt=last?Math.min(.12,(now-last)*.001):0
   last=now
   gallery?.tick(dt,auto)
   if(gallery&&state.separate){raf=requestAnimationFrame(tick);return}
   if(auto){
    t+=dt
    if(t>=duration){if(loop)t%=duration;else{auto=false;t=duration;mark()}}
   }
   const k=1-Math.exp(-dt*8)
   const move=Math.abs(x-dx)+Math.abs(y-dy)>.0003
   x+=(dx-x)*k;y+=(dy-y)*k
   const cadence=1000/(move&&!A.gallery?.orbit?Math.max(fps,60):fps)-1.3
   if(((auto||move)&&now-prev>=cadence)||(!loop&&t===duration&&prev!==-1)){
    prev=(!loop&&t===duration)?-1:now
    refresh()
   }
   raf=requestAnimationFrame(tick)
 }
 function play(){
   if(!auto&&t>=duration)t=0
   auto=!auto;last=0;mark()
 }
 function center(){dx=0;dy=0}
 function sync(){
   for(const k of toggles)$(k).setAttribute('aria-pressed',String(state[k]))
   for(const [type,{input}] of sliders)input.disabled=type==='depth'?!state.depth:(!state.air||type==='lighting'&&!state.actor)
 }
 for(const k of toggles){
   const button=$(k)
   button.onclick=()=>{state[k]=!state[k];if(k==='depth'&&!state.depth){center();x=0;y=0}sync();refresh()}
 }
 function adjust(visible){
   $('adjust').setAttribute('aria-expanded',String(visible));mix.hidden=!visible;view.classList.toggle('adjusting',visible)
 }
 function unfold(on){
   cancelAnimationFrame(splitRaf);state.separate=on
   const label=$('separate').querySelector('span')
   label.dataset.zh=on?'合拢':'拆解';label.dataset.en=on?'Assemble':'Layers'
   label.textContent=zh?label.dataset.zh:label.dataset.en
   $('separate').setAttribute('aria-label',label.textContent)
   $('separate').setAttribute('aria-pressed',String(on))
   if(gallery){gallery.split(on);return}
   const goal=on?1:0,from=split,begin=performance.now(),ms=reduced?0:850*Math.abs(goal-from)
   const frame=now=>{
     const q=ms?S.clamp((now-begin)/ms):1
     split=from+(goal-from)*(.5-.5*Math.cos(Math.PI*q))
     if(q<1)splitRaf=requestAnimationFrame(frame)
     else split=goal
     refresh()
   }
   frame(begin)
 }
 $('separate').onclick=()=>{adjust(false);unfold(!state.separate)}
 $('adjust').onclick=()=>adjust(mix.hidden)
 $('close').onclick=()=>{adjust(false);$('adjust').focus()}
 $('lang').onclick=()=>{zh=!zh;translate()}
 $('theme').onclick=()=>document.documentElement.classList.toggle('light')
 $('reset').onclick=()=>{
   for(const {input,update} of sliders.values()){input.value=100;update()}
   Object.assign(state,initial);center();x=0;y=0;t=0;sync();unfold(false);gallery?.reset();refresh()
 }
 function clean(v){
   view.classList.toggle('clean',v);adjust(false);$('bringBack').hidden=!v
   for(const n of document.querySelectorAll('header,footer,nav,.guide'))n.inert=v
   if(v)visual.focus();else $('hide').focus()
   resize()
 }
 $('hide').onclick=()=>clean(true);$('bringBack').onclick=()=>clean(false)
 visual.onclick=()=>{if(view.classList.contains('clean'))clean(false);else adjust(false)}
 if(album.showcase)gallery=window.installShowcase({A,$,album,view,ratio,visual,reduced,resize,refresh,adjust,unfold,
   zh:()=>zh,time:()=>t,point:(u,v)=>{dx=state.depth?u:0;dy=state.depth?v:0}})
 sync();translate()
 if(!gallery&&ratio>1.4&&matchMedia('(max-width:600px) and (min-height:744px) and (orientation:portrait)').matches)adjust(true)
 $('play').onclick=play
 seek.oninput=()=>{auto=false;t=Number(seek.value)*duration/1000;mark();refresh()}
 visual.onpointermove=e=>{
   if(!state.depth||!ready||gallery?.card())return
   const r=visual.getBoundingClientRect()
   const w=Math.min(r.width,r.height*p.canvas[0]/p.canvas[1]),h=w*p.canvas[1]/p.canvas[0]
   dx=S.clamp((r.left+r.width/2-e.clientX)*2/w,-1,1)
   dy=S.clamp((r.top+r.height/2-e.clientY)*2/h,-1,1)
 }
 visual.onpointerleave=center;visual.onpointercancel=center
 window.onkeydown=e=>{
   if(gallery?.key(e))return
   if(e.key==='Escape'){
     if(!mix.hidden)$('close').click()
     else if(view.classList.contains('clean'))clean(false)
     else if(state.separate)unfold(false)
   }
   if(e.code==='KeyL'&&!e.metaKey&&!e.ctrlKey&&!e.altKey&&!$('separate').hidden&&!e.repeat)$('separate').click()
   if(e.code==='Space'&&!/BUTTON|INPUT/.test(e.target.tagName)){e.preventDefault();play()}
   if(e.target===visual&&state.depth&&['ArrowLeft','ArrowRight','ArrowDown','ArrowUp'].includes(e.key)){
    e.preventDefault()
    dx=S.clamp(dx+({'ArrowLeft':.25,'ArrowRight':-.25}[e.key]||0),-1,1)
    dy=S.clamp(dy+({'ArrowUp':.25,'ArrowDown':-.25}[e.key]||0),-1,1)
   }
   if(e.key==='Home'&&e.target===visual)center()
 }
 $('full').hidden=!document.fullscreenEnabled
 $('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():$('view').requestFullscreen?.()
 visual.ondblclick=()=>gallery?.card()?gallery.reset():$('full').click()
 const wake=()=>{
   $('view').classList.remove('idle');clearTimeout(hover)
   hover=setTimeout(()=>{if(document.fullscreenElement&&auto&&mix.hidden&&!document.querySelector('footer:hover,nav:hover'))view.classList.add('idle')},2400)
 }
 window.addEventListener('pointermove',wake);window.addEventListener('keydown',wake)
 document.addEventListener('fullscreenchange',()=>{wake();resize()});window.addEventListener('resize',resize)
 new ResizeObserver(resize).observe($('box'))
 document.addEventListener('visibilitychange',()=>{last=0})
 A.ready=Promise.all([shot.init(),gallery?.ready]).then(()=>{
   ready=true;mark();resize();$('loading').hidden=true;raf=requestAnimationFrame(tick)
 }).catch(e=>{$('loading').textContent=e.message;throw e})
})()
