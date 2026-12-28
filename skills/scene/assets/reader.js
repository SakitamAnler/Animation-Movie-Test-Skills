'use strict'
;(()=>{
 const S=window.Scenery,$=id=>document.getElementById(id)
 const pack=JSON.parse($('data').textContent)
 $('data').remove()
 const {shots,story:{cover,kicker,ending,cues}}=pack
 const root=$('root'),canvas=$('image'),ctx=canvas.getContext('2d',{alpha:false})
 const low=matchMedia('(prefers-reduced-motion:reduce)').matches
 const map=new Map(shots.map(p=>[p.id,p])),byName=new Map(cues.map((q,i)=>[q.id,i]))
 const pool=new Map(),trail=[]
 let now=null,from=null,transition=0,fadeTime=0,age=0,journey=0
 let cursor=null,px=0,py=0,weight=0,gesture=null,noTap=false
 let writing=[],shown=-1,full=false,locked=false,auto=false,clean=false,paused=false
 let prior=performance.now()
 const setAuto=on=>{$('auto').setAttribute('aria-pressed',String(auto=on))}
 const setClean=on=>root.classList.toggle('clean',clean=!!on)
 const frameSize=()=>{
  let [w,h]=shots[0].canvas
  root.style.setProperty('--ratio',w/h)
  const width=Math.min(w,1920,Math.max(Math.min(w,960),Math.round($('scene').clientWidth*Math.min(1.6,devicePixelRatio))))
  if(canvas.width!==width||canvas.height!==Math.round(width*h/w)){
   canvas.width=width;canvas.height=Math.round(width*h/w)
   if(now)draw(0)
  }
 }
 frameSize()
 new ResizeObserver(frameSize).observe($('scene'))
 document.title=pack.title
 function load(id){
  if(!pool.has(id))pool.set(id,new S.Shot(map.get(id),pack).init())
  const res=pool.get(id)
  pool.delete(id);pool.set(id,res)
  if(pool.size>3)pool.delete(pool.keys().next().value)
  return res
 }
 function nextOf(i){
  const cue=cues[i]
  return cue.next===undefined?i+1:cue.next===null?cues.length:byName.get(cue.next)
 }
 const time=p=>p.time||''
 function failed(e){$('notice').textContent='无法打开场景 · '+e.message;$('notice').hidden=false;console.error(e)}
 function change(mode,index=0,keep=false){
  if(locked)return Promise.resolve()
  const cue=mode==='read'?cues[index]:null
  const id=cue?cue.scene:mode==='tour'?shots[index].id:mode==='end'?now.scene:cover
  const wait=setTimeout(()=>{$('notice').textContent='正在打开场景…';$('notice').hidden=false},450)
  locked=true
  return load(id).then(shot=>{
   clearTimeout(wait);$('notice').hidden=true
   const p=shot.p,actor=p.layers.find(l=>l.effect==='actor')
   const vis=Object.create(null)
   if(actor)vis[actor.id]=!!cue?.actor
   for(const k of cue?.hide||[])vis[k]=false
   for(const k of cue?.show||[])vis[k]=true
   const shared=now?.scene===id||!!(p.track&&p.track===now?.shot.p.track&&now.shot.p.duration===p.duration)
   from=now
   transition=!now||low?0:now.scene===id?.38:shared?1.03:.76
   if(!shared)journey=0
   if(mode==='read'&&!keep)trail.push(index)
   if(mode!=='read')setAuto(false)
   if(mode==='cover')trail.length=0
   fadeTime=age=0;now={scene:id,shot,mode,index,cue,vis,actor,t:journey}
   root.className=mode;setClean(false)
   const eye=cue?.actor?(actor?.rig?.eye?.[0]??p.actor?.[0]):null
   const place=cue?.optionsSide||(eye==null?'center':eye<.5?'right':'left')
   root.dataset.options=place
   root.classList.toggle('above',cue?.captionPosition==='top')
   root.classList.toggle('actorRight',eye>.5)
   $('auto').disabled=!!cue?.choices
   const isEnd=mode==='end'
   $('titlePanel').hidden=mode!=='cover'&&!isEnd
   $('title').textContent=isEnd?(ending||'未完待续'):pack.title
   $('title').classList.toggle('long',$('title').textContent.length>6)
   $('kicker').textContent=isEnd?pack.title:kicker||''
   $('kicker').hidden=!$('kicker').textContent
   $('begin').firstChild.textContent=isEnd?'再读一次 ':'开始阅读 '
   $('dialogue').hidden=!cue
   $('landscapes').hidden=mode!=='tour'
   $('place').textContent=p.title
   $('when').textContent=time(p)
   $('step').textContent=(index+1).toString().padStart(2,'0')+' / '+shots.length.toString().padStart(2,'0')
   $('speaker').textContent=cue?.speaker||''
   $('speaker').hidden=!cue?.speaker
   $('marker').textContent=[p.time,p.title].filter(Boolean).join('　·　')
   $('history').disabled=trail.length<2
   $('options').replaceChildren();$('options').hidden=true
   if(cue?.choices){
    setAuto(false)
    cue.choices.forEach((item,j)=>{
     const b=document.createElement('button'),n=document.createElement('small')
     n.textContent='0'+(j+1)
     b.append(n,document.createTextNode(item.text))
     b.onclick=()=>choose(j)
     $('options').append(b)
    })
   }
   writing=Array.from(cue?.text||'');shown=-1;full=low
   $('line').setAttribute('aria-label',cue?.text||'')
   $('line').textContent=''
   $('advance').hidden=true
   if(document.activeElement?.closest('button'))document.activeElement.blur()
   draw(0)
   const next=cue&&!cue.choices?cues[nextOf(index)]?.scene:null
   if(next&&next!==id)load(next).catch(()=>pool.delete(next))
  }).catch(e=>{clearTimeout(wait);failed(e);throw e}).finally(()=>{locked=false})
 }
 function choose(j){
  const v=now.cue?.choices?.[j]
  if(v&&full&&!locked)return change('read',byName.get(v.goto))
 }
 function skip(){
  if(locked||!now)return
  if(clean){setClean(false);return}
  if(now.mode==='cover'||now.mode==='end'){trail.length=0;return change('read',0)}
  if(now.mode==='tour')return move(1)
  if(!full){full=true;draw(0);return}
  if(now.cue?.choices)return
  const i=nextOf(now.index)
  return i<cues.length?change('read',i):change('end')
 }
 function back(){
  if(locked||trail.length<=1)return
  setAuto(false);trail.pop()
  return change('read',trail.at(-1),true)
 }
 function move(d){return change('tour',(now.index+shots.length+d)%shots.length)}
 function render(state,active){
  const p=state.shot.p,t=state.t%p.duration,walk=2*Math.PI*t/p.duration
  let [x,y,z]=state.cue?.camera||[0,0,0]
  const breathing=low?0:1
  const X=(x+.41*Math.sin(walk)*breathing)*(1-weight)+weight*px
  const Y=(y+.18*Math.sin(walk*2)*breathing)*(1-weight)+weight*py
  const push=z+.012*(1-Math.cos(walk))*breathing
  const talk=active&&state.cue?.actor&&state.cue?.speaker===state.actor?.name&&!full&&!clean?S.ramp(.16,.4,age):0
  return {x:X,y:Y,t,push,vis:state.vis,talk,boardMode:'ink',fx:!low}
 }
 let temp
 function draw(dt){
  if(!now)return
  const damp=(a,b,k)=>Math.abs(a-b)<.0002?b:a+(b-a)*(1-Math.exp(-k*dt))
  if(cursor){px=damp(px,cursor[0],9);py=damp(py,cursor[1],9)}
  weight=damp(weight,+!!cursor,cursor?8:3.5)
  journey+=dt;now.t=journey
  if(!clean)age+=dt
  if(now.cue){
   const n=full?writing.length:Math.min(writing.length,Math.floor(Math.max(0,age-Math.min(.53,transition*.67))*14.5))
   if(n!==shown){
    $('line').textContent=writing.slice(0,n).join('')
    shown=n;full=n===writing.length
    $('advance').hidden=!full||!!now.cue.choices
    $('options').hidden=!full||!now.cue.choices
   }
  }
  fadeTime+=dt
  if(from&&fadeTime<transition){
   const w=canvas.width,h=canvas.height
   if(!temp||temp.canvas.width!==w||temp.canvas.height!==h)temp=S.board(w,h)
   from.t+=dt;from.shot.render(ctx,render(from,false))
   now.shot.render(temp,render(now,true))
   ctx.save();ctx.globalAlpha=S.ramp(0,transition,fadeTime);ctx.drawImage(temp.canvas,0,0);ctx.restore()
  }else{from=null;now.shot.render(ctx,render(now,true))}
  if(auto&&now.cue&&full&&!clean&&!now.cue.choices&&age>=Math.max(now.cue.seconds||5,writing.length/14.5+1.9))skip()
 }
 function tick(ms){
  const dt=Math.min(.1,(ms-prior)/1000)
  prior=ms
  if(!paused&&!document.hidden&&!locked&&now){
   if(!low||cursor||weight||auto||now.cue&&!full||from){draw(dt)}
  }
  requestAnimationFrame(tick)
 }
 const ready=change('cover')
 ready.then(()=>requestAnimationFrame(tick))


 function point(e){
  if(!now||locked)return
  let r=canvas.getBoundingClientRect()
  cursor=[S.clamp(2*(e.clientX-r.x)/r.width-1,-1,1),S.clamp(2*(e.clientY-r.y)/r.height-1,-1,1)]
 }
 canvas.onpointermove=e=>{
  if(e.pointerType==='mouse'||e.buttons)point(e)
  if(gesture&&Math.hypot(e.clientX-gesture[0],e.clientY-gesture[1])>9)noTap=true
 }
 canvas.onpointerdown=e=>{
  if(!e.isPrimary||e.button!==0)return
  gesture=[e.clientX,e.clientY];noTap=false
  canvas.setPointerCapture(e.pointerId);point(e)
 }
 canvas.onpointerleave=()=>{cursor=null}
 canvas.onpointercancel=()=>{cursor=gesture=null;noTap=false}
 canvas.onpointerup=e=>{gesture=null;if(e.pointerType!=='mouse')cursor=null}
 canvas.onclick=()=>{if(!noTap)skip();noTap=false}
 function hide(){if(now&&['read','tour'].includes(now.mode))setClean(!clean)}
 root.oncontextmenu=e=>{e.preventDefault();hide()}
 $('dialogue').onclick=skip
 $('begin').onclick=skip
 $('explore').onclick=()=>change('tour',0)
 $('next').onclick=()=>move(1)
 $('back').onclick=()=>move(-1)
 $('home').onclick=()=>change('cover')
 $('history').onclick=back
 $('auto').onclick=()=>{if(!now.cue?.choices)setAuto(!auto)}
 $('clean').onclick=hide
 $('full').onclick=async()=>{
  try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}
  catch{$('notice').textContent='设备未允许全屏';$('notice').hidden=false;setTimeout(()=>$('notice').hidden=true,2200)}
 }
 window.addEventListener('keydown',e=>{
  if(locked||!now||e.ctrlKey||e.altKey||e.metaKey||e.repeat)return
  if(e.key==='Escape'){
   if(clean)setClean(false)
   else if(now.mode!=='cover')change('cover')
   return
  }
  if(e.key.toLowerCase()==='h'){hide();return}
  if(e.target.closest('button')&&(e.key==='Enter'||e.code==='Space'))return
  if(e.key==='ArrowLeft'||e.key==='Backspace'){
   e.preventDefault()
   if(now.mode==='tour')move(-1)
   else if(now.mode==='read')back()
  }else if(['Enter','ArrowRight'].includes(e.key)||e.code==='Space'){
   e.preventDefault();skip()
  }else if(['1','2','3'].includes(e.key)&&now.cue?.choices&&!clean){e.preventDefault();choose(+e.key-1)}
 })
 window.sceneApp={
  ready,shots,getShot:i=>load(shots[i].id),suspend(value=true){paused=value},
  get mode(){return now?.mode},get id(){return now?.cue?.id||now?.scene},get actor(){return !!now?.cue?.actor},
  get full(){return full},get clean(){return clean},get locked(){return locked},get list(){return trail.slice()},
  get cues(){return cues},get story(){return pack.story},
  async frameAt(i,t){
   paused=true
   if(i!==now.index||now.mode!=='read')await change('read',i,true)
   cursor=null;px=py=weight=0
   age=journey=t;full=low;shown=-1
   from=null;draw(0)
  }
 }
})()
