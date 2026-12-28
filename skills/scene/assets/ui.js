'use strict'
;(()=>{
const S=window.Scenery,$=id=>document.getElementById(id)
const pack=JSON.parse($('data').textContent)
$('data').remove()
const shots=pack.shots, cache=new Map(), states=new Map()
const pad=n=>String(n).padStart(2,'0'),pressed=(b,k)=>b.setAttribute('aria-pressed',String(!!k))
const label=(b,s)=>{b.title=s;b.setAttribute('aria-label',s)}
const canvas=$('image'),ctx=canvas.getContext('2d'), frame=$('frame')
const shapes={
 play:'M6 4L20 12L6 20Z',pause:'M7 5V19M17 5V19',
 stack:'M2 8L12 3L22 8L12 13ZM2 12L12 17L22 12M2 16L12 21L22 16',
 preview:'M3 4H21V20H3ZM3 16L8 11L14 17L18 13L21 16M14 9a1 1 0 1 0 2 0a1 1 0 1 0-2 0',
 person:'M12 3a4 4 0 1 0 0 8a4 4 0 1 0 0-8M4 21C4 11 20 11 20 21',
 text:'M5 4H19Q22 4 22 7V15Q22 18 19 18H10L5 21V18Q2 18 2 15V7Q2 4 5 4ZM7 9H17M7 13H13',
 full:'M4 10V4H10M14 4H20V10M4 14V20H10M14 20H20V14',
 close:'M5 5L19 19M5 19L19 5',
 reset:'M3 4V10H9M3 10A9 9 0 1 1 5 18',
 folder:'M2 7V5Q2 4 4 4H9L12 7H20Q22 7 22 9V18Q22 20 20 20H4Q2 20 2 18V7ZM2 9H22',
 down:'M5 9L12 16L19 9',
 focus:'M2 8V3H7M17 3H22V8M2 16V21H7M17 21H22V16M8 12a4 4 0 1 0 8 0a4 4 0 1 0-8 0',
 eye:'M1.5 12Q12-3.5 22.5 12Q12 27.5 1.5 12ZM9 12a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
 off:'M3 3L21 21M5 7Q2 10 1.5 12Q7 20 15 19M9 5Q17 4 22.5 12L19 16M9 10Q7 16 14 15',
 part:'M1.5 12Q12-3.5 22.5 12Q12 27.5 1.5 12ZM9 12H15'
}
function icon(k){return '<svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="'+(k==='pause'?3:1.8)+'" stroke-linecap="round" stroke-linejoin="round" fill="'+(k==='play'?'currentColor':'none')+'" aria-hidden="true"><path d="'+shapes[k]+'"/></svg>'}
function el(tag,css='',str=''){
 const n=document.createElement(tag);n.className=css;n.textContent=str;return n
}
const ico=k=>{let i=el('i',k);i.innerHTML=icon(k);return i}
document.querySelectorAll('[data-icon]').forEach(n=>n.innerHTML=icon(n.dataset.icon))
document.title=$('albumName').textContent=pack.title
const reduced=matchMedia('(prefers-reduced-motion:reduce)').matches
let current=-1,ticket=0,shot,st,animating=!reduced,dirty=true,rows=[],folders=[],entries=[],generation=0
let look=null,px=0,py=0,weight=0,split=0,mode='shot',lastTime=0,editing=false
let filming=false,cinemaTime=0,filmReady=false,suspended=false,toastID
const setDirty=()=>{dirty=true}
function notify(msg){$('toast').textContent=msg;$('toast').hidden=false;clearTimeout(toastID);toastID=setTimeout(()=>$('toast').hidden=true,2100)}
function getShot(i){
 if(!cache.has(i))cache.set(i,new S.Shot(shots[i],pack).init())
 return cache.get(i)
}
function resize(){
 if(shot){
  const [W,H]=shot.p.canvas
  const w=Math.max(Math.min(W,960),Math.min(W,1920,Math.round(frame.clientWidth*Math.max(1.34,devicePixelRatio))))
  if(canvas.width!==w||canvas.height!==Math.round(w*H/W)){
   canvas.width=w;canvas.height=Math.round(w*H/W)
  }
 }
 if(!filming&&!$('workspace').hidden)$('inspector').style.height=document.querySelector('.gallery').offsetHeight+'px'
 setDirty()
}
new ResizeObserver(resize).observe(document.querySelector('.gallery'))
new ResizeObserver(resize).observe(frame)
const active=(l)=>S.enable(l,shot.p,st.vis)
const get=id=>shot.p.layers.find(l=>l.id===id)
const person=()=>shot.p.layers.find(l=>l.effect==='actor')
function show(l,on){
 st.vis[l.id]=on
 if(!on)return
 const queue=[l],seen=new Set()
 while(queue.length){
  const item=queue.pop()
  if(seen.has(item.id))continue
  seen.add(item.id)
  // A restored child or its support supersedes an earlier whole-group mute.
  st.stash.delete(item.group)
  for(const key of S.supports(item)){st.vis[key]=true;queue.push(get(key))}
 }
}
// The cutaway only changes this shot. Toggling it back restores the exact selection.
function under(on){
 if(on&&!st.saved&&shot.p.peel?.length){
  st.saved={vis:st.vis,line:st.line,solo:st.solo,stash:st.stash}
  st.stash=new Map();st.vis=Object.create(null);st.line=false;st.solo=''
  for(const k of shot.p.peel)st.vis[k]=false
  if(person())st.vis[person().id]=false
 }else if(!on&&st.saved){Object.assign(st,st.saved);delete st.saved}
}
$('under').onclick=()=>{
 const on=!st.saved
 if(on)setMode('shot')
 under(on);refresh()
}
function toggle(l){
 st.solo='';show(l,!active(l));if(l.effect==='actor')st.line=st.line&&active(l)
 refresh()
}
function choose(id,solo=false){
 if(solo)st.compare=false
 if(solo)st.solo=st.solo===id?'':id
 else if(st.solo)st.solo=id
 st.selected=id;refresh()
}
function setMode(k){
 if(st?.saved)under(false)
 mode=k
 if(st){st.solo='';if(k==='split')st.compare=false}
 for(const b of document.querySelectorAll('[data-mode]'))pressed(b,b.dataset.mode===k)
 $('help').textContent=k==='shot'?'移动指针或拖动画面查看视差。点击眼睛切换显隐，双击图层可单独查看。':'悬停图层，查看它在景深中的位置。点「单看」可以检查透明边缘。'
 if(reduced)split=k==='shot'?0:1
 refresh()
}
function eye(b,count,total,name){
 const k=count===0?'off':count===total?'eye':'part'
 if(k!==b.dataset.state){b.dataset.state=k;b.replaceChildren(ico(k))}
 b.classList.toggle('off',!count)
 label(b,(count?'隐藏':'显示')+name+(k==='part'?'（部分可见）':''))
 b.setAttribute('aria-pressed',k==='part'?'mixed':String(!!count))
}
function updateProgress(el){el.style.setProperty('--val',100*(el.value-el.min)/(el.max-el.min)+'%')}
function refresh(){
 if(!shot)return
 let n=0
 for(let r of rows){
  let on=active(r.l)
  eye(r.eye,+on,1,r.l.name)
  r.node.classList.toggle('muted',!on);r.node.hidden=st.closed.has(r.l.group)
  r.node.setAttribute('aria-current',String(st.selected===r.l.id))
  if(on)n++
 }
 for(let f of folders){
  eye(f.eye,f.layers.filter(active).length,f.layers.length,f.name)
  f.node.classList.toggle('closed',st.closed.has(f.name))
  f.btn.setAttribute('aria-expanded',String(!st.closed.has(f.name)))
 }
 $('count').textContent=n+' / '+rows.length
 $('compare').hidden=!shot.reference
 const comparing=!!(st.compare&&shot.reference)
 pressed($('compare'),comparing)
 $('refEye').innerHTML=icon(comparing?'eye':'off')
 $('wipe').hidden=!comparing
 $('clock').disabled=$('animate').disabled=comparing
 if(comparing){
  $('divide').value=Math.round(st.divider*1000)
  $('rule').style.left=st.divider*100+'%'
  $('help').textContent='固定机位对照中。拖动分界线或用左右方向键比较，按 Esc 退出。'
 }else if(mode==='shot')$('help').textContent='移动指针或拖动画面查看视差。点击眼睛切换显隐，双击图层可单独查看。'
 $('expand').textContent=st.closed.size?'全部展开':'全部折叠'
 $('under').hidden=!shot.p.peel?.length
 pressed($('under'),st.saved)
 $('under').textContent=st.saved?'还原':'看补全'
 label($('under'),st.saved?'还原移开的图层':'移开前景，查看被遮挡的区域')
 pressed(document.querySelector('[data-mode=shot]'),!st.saved&&mode==='shot')
 const sel=get(st.selected),a=person()
 $('person').hidden=!a;$('caption').hidden=!a||!shot.p.line
 pressed($('person'),a&&active(a));pressed($('caption'),a&&active(a)&&st.line)
 label($('person'),a&&active(a)?'隐藏人物':'显示人物')
 label($('caption'),st.line?'关闭对白':'显示人物和对白')
 $('selected').textContent=sel.name
 $('selected').title=sel.group+' · '+sel.name
 pressed($('only'),st.solo);$('soloTag').hidden=!st.solo
 if(st.solo)$('soloTag').replaceChildren(document.createTextNode('退出单看 · '+sel.name),ico('close'))
 for(let [id,type] of [['opacity','alpha'],['depth','travel']]){
  let slider=$(id)
  const target=type==='travel'?S.dial(sel,shot.p):sel
  slider.value=Math.round((st[type][target.id]??1)*100);updateProgress(slider)
  if(type==='travel'){
   const linked=target!==sel||!!target.motionGroup
   slider.parentElement.firstElementChild.textContent=linked?'联动幅度':'视差幅度'
   slider.parentElement.title=target.motionGroup?'同步移动 · '+shot.p.layers.filter(q=>q.motionGroup===target.motionGroup).map(q=>q.name).join('、'):linked?'与「'+target.name+'」共用视差幅度，保持接点对齐':'附着的子层按此比例一起移动'
  }
  $(id+'Val').textContent=slider.value+'%'
 }
 const board=['grid','ink','light'][st.background]
 document.querySelector('.swatch').style.background=board==='grid'?'':board==='ink'?'#152c3b':'#f5f4ef'
 setDirty()
}
function buildLayers(){
 const frag=new DocumentFragment()
 rows=[];folders=[]
 let group
 for(const l of shot.p.layers.slice().reverse()){
  if(l.group!==group?.name){
   const node=el('div','group'),btn=el('button','entry'),eye=el('button','eye')
   const layers=shot.p.layers.filter(k=>k.group===l.group)
   btn.append(ico('down'),ico('folder'),el('span','',l.group),el('small','',layers.length))
   node.append(btn,eye);node.dataset.group=l.group;frag.append(node)
   group={node,name:l.group,layers,btn,eye};folders.push(group)
   btn.onclick=()=>{if(!st.closed.delete(l.group))st.closed.add(l.group);refresh()}
   eye.onclick=()=>{
    st.solo='';let on=!layers.some(active)
    if(!on){
     st.stash.set(l.group,layers.map(m=>[m.id,st.vis[m.id]]))
     for(const m of layers)st.vis[m.id]=false
    }else if(st.stash.has(l.group)){
     // A parent in a different group might already be hidden. Restore intent, not the computed mask.
     for(const [id,value] of st.stash.get(l.group)){
      if(value===undefined)delete st.vis[id]
      else st.vis[id]=value
     }
     st.stash.delete(l.group)
    }else for(const m of layers)show(m,true)
    if(!on&&layers.includes(person()))st.line=false
    refresh()
   }
  }
  const node=el('div','leaf'),btn=el('button','entry'),eye=el('button','eye')
  const th=S.board(144,90),[W,H]=shot.p.canvas,[x,y,w,h]=l.rect||[0,0,W,H]
  const s=Math.min(144/w,90/h)
  th.imageSmoothingQuality='high'
  th.drawImage(shot.art.get(l.id),(144-s*w)/2,(90-s*h)/2,w*s,h*s)
  btn.append(th.canvas,el('span','',l.name));node.append(btn,eye);node.dataset.layer=l.id
  const parents=S.supports(l)
  btn.title=l.name+(parents.length?' · 依托「'+parents.map(k=>get(k).name).join('」与「')+'」':'')
  btn.onclick=e=>{if(e.detail<2)choose(l.id)}
  btn.ondblclick=()=>choose(l.id,true)
  btn.onkeydown=e=>{if(e.key==='Enter'&&e.shiftKey){e.preventDefault();choose(l.id,true)}}
  node.onpointerenter=()=>{st.hot=l.id;setDirty()};node.onpointerleave=()=>{st.hot='';setDirty()}
  eye.onclick=()=>toggle(l)
  frag.append(node);rows.push({node,btn,eye,l})
 }
 if(shot.reference)$('proof').src=shot.reference.src
 else $('proof').removeAttribute('src')
 $('tree').replaceChildren(frag);$('tree').scrollTop=0
 refresh()
}
function defaults(p){
 const names=[...new Set(p.layers.map(l=>l.group).reverse())]
 return {t:0,compare:false,divider:.5,vis:Object.create(null),alpha:Object.create(null),travel:Object.create(null),solo:'',hot:'',line:false,background:0,selected:p.layers.at(-1).id,closed:new Set(names.slice(3)),stash:new Map()}
}
async function go(i){
 i=(i+shots.length)%shots.length
 const req=++ticket
 $('loading').hidden=false
 let next=await getShot(i)
 if(ticket!==req)return
 const sync=i!==current&&shot?.p.track&&next.p.track===shot.p.track&&shot.p.duration===next.p.duration
 const previous=sync?{state:st,shot}:null
 current=i;shot=next
 if(!states.has(i))states.set(i,defaults(shot.p))
 st=states.get(i);st.hot='';st.compare=false
 if(previous){
  const from=previous.state
  st.t=from.t
  // Match the same physical camera, including a paused cursor and the optional actor.
  under(false)
  const ids=new Set(previous.shot.p.layers.map(l=>l.id))
  for(const l of next.p.layers){
   if(!ids.has(l.id))continue
   for(const k of ['alpha','travel','vis']){
    const map=k==='vis'&&from.saved?from.saved.vis:from[k]
    if(Object.hasOwn(map,l.id))st[k][l.id]=map[l.id]
    else delete st[k][l.id]
   }
  }
  st.line=(from.saved||from).line&&!!person()&&!!shot.p.line
  st.solo=from.solo&&get(from.solo)?from.solo:''
  if(get(from.selected))st.selected=from.selected
  st.background=from.background
  const prior=(from.saved||from).stash
  st.stash=new Map()
  for(const [group,choices] of prior){
   const members=shot.p.layers.filter(l=>l.group===group)
   if(!members.length)continue
   st.stash.set(group,members.map(l=>choices.find(([key])=>key===l.id)||[l.id,st.vis[l.id]]))
   for(const m of members)st.vis[m.id]=false
  }
  if(from.saved&&mode==='shot')under(true)
 }else{look=null;weight=0}
 if(mode==='split')under(false)
 const p=shot.p
 frame.style.setProperty('--aspect',p.canvas.join('/'))
 $('title').textContent=p.title;$('title').title=p.caption||p.title
 $('number').textContent=p.time||pad(i+1)+' / '+pad(shots.length)
 $('clock').max=1000*p.duration
 entries.forEach((b,j)=>pressed(b,i===j))
 buildLayers();resize();draw();$('loading').hidden=true
}
function pause(on){
 animating=!on
 $('animate').replaceChildren(ico(on?'play':'pause'));label($('animate'),on?'播放镜头':'暂停镜头')
 setDirty()
}
function draw(){
 if(!shot)return
 const a=S.cycle(shot.p,st.t),actor=person()
 const talk=st.t%6.1
 const opts={...a,...st,x:a.x*(1-weight)+px*weight,y:a.y*(1-weight)+py*weight,split,boardMode:split>.01&&!st.solo?'ink':['grid','ink','light'][st.background],
 talk:st.line?S.ramp(.2,.43,talk)*(1-S.ramp(3.5,3.8,talk)):0,showline:st.line,fx:!reduced||animating}
 if(st.compare)Object.assign(opts,{t:0,fx:false,x:0,y:0,push:0,split:0,talk:0,showline:false})
 const list=shot.render(ctx,opts)
 if(st.compare&&shot.reference){
  const ref=shot.reference,{width:w,height:h}=canvas,s=shot.p.safe
  const dw=w/s,dh=h/s
  ctx.save()
  ctx.resetTransform()
  ctx.beginPath();ctx.rect(0,0,w*st.divider,h);ctx.clip()
  ctx.drawImage(ref,(w-dw)/2,(h-dh)/2,dw,dh)
  ctx.restore()
 }
 $('clock').value=st.t*1000;updateProgress($('clock'))
 $('elapsed').textContent=pad(Math.floor(st.t/60))+':'+pad(Math.floor(st.t%60))
 dirty=false
 return list
}
$('compare').onclick=()=>{
 if(!shot?.reference)return
 if(!st.compare&&mode!=='shot')setMode('shot')
 st.solo='';st.compare=!st.compare
 if(st.compare){look=null;weight=0;split=0}
 refresh();draw()
 if(st.compare)$('divide').focus({preventScroll:true})
}
$('divide').oninput=e=>{
 st.divider=+e.target.value/1000
 $('rule').style.left=st.divider*100+'%'
 draw()
}
function point(e){
 if(!shot||filming||st.solo||st.compare)return
 const r=canvas.getBoundingClientRect()
 look=[(e.clientX-r.left)/r.width*2-1,(e.clientY-r.top)/r.height*2-1]
}
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);point(e)}
canvas.onpointermove=e=>{if(e.pointerType==='mouse'||e.buttons)point(e)}
canvas.onpointerleave=()=>look=null
canvas.onpointerup=canvas.onpointercancel=e=>{if(e.pointerType!=='mouse')look=null}
$('clock').oninput=e=>{pause(true);st.t=+e.target.value/1000;look=null;weight=0;draw()}
$('animate').onclick=()=>pause(animating)
$('expand').onclick=()=>{st.closed=st.closed.size?new Set():new Set(folders.map(f=>f.name));refresh()}
$('only').onclick=()=>choose(st.selected,true)
$('soloTag').onclick=()=>choose(st.selected,true)
$('back').onclick=()=>{st.background=(st.background+1)%3;notify(['透明网格','深色衬底','浅色衬底'][st.background]);refresh()}
$('reset').onclick=()=>{
 states.delete(current);split=weight=0;mode='shot'
 go(current).then(()=>{setMode('shot');notify('镜头已复位')})
}
$('person').onclick=()=>toggle(person())
$('caption').onclick=()=>{st.solo='';st.line=!st.line;if(st.line)show(person(),true);refresh()}
for(let [id,key] of [['opacity','alpha'],['depth','travel']])$(id).oninput=e=>{const target=key==='travel'?S.dial(get(st.selected),shot.p).id:st.selected;st[key][target]=e.target.value/100;refresh()}
for(let b of document.querySelectorAll('[data-mode]'))b.onclick=()=>setMode(b.dataset.mode)
$('full').onclick=async()=>{
 try{if(document.fullscreenElement)await document.exitFullscreen();else await frame.requestFullscreen()}
 catch(e){notify('浏览器未允许全屏，请使用浏览器的全屏功能')}
}
const timeline=$('timeline')
timeline.hidden=shots.length===1
timeline.style.setProperty('--shots',Math.min(4,shots.length))
for(const [i,p] of shots.entries()){
 const b=el('button','thumb'),title=el('span')
 if(p.cover){
  const im=el('img');im.alt='';im.src=pack.images[p.cover];b.append(im)
 }else b.append(el('div','sample'))
 title.append(el('em','',pad(i+1)),document.createTextNode(p.title));b.append(title)
 b.title=p.caption||p.title;b.onclick=()=>go(i).catch(failed)
 entries.push(b);timeline.append(b)
}
function studies(to){
 $('studies').hidden=!to;$('workspace').hidden=to
 pressed($('artTab'),to);pressed($('shotsTab'),!to)
 if(to&&!$('studyList').childElementCount){
  for(let s of pack.studies){
   const b=el('button','study'),im=el('img'),detail=el('span','detail')
   im.src=pack.images[s.asset];im.alt=s.title;im.loading='lazy'
   detail.append(el('strong','',s.title),el('p','',s.note))
   b.append(im,detail)
   b.onclick=()=>{
    $('studyArt').src=im.src;$('studyArt').alt=s.title
    $('studyTitle').textContent=s.title;$('studyDesc').textContent=s.note;$('lightbox').showModal()
   }
   $('studyList').append(b)
  }
 }
 if(!to)resize()
}
$('artTab').hidden=!pack.studies.length
if(!pack.studies.length)$('shotsTab').parentElement.hidden=true
$('artTab').onclick=()=>studies(true)
$('return').onclick=$('shotsTab').onclick=()=>studies(false)
$('dismiss').onclick=()=>$('lightbox').close()
$('lightbox').onclick=e=>{if(e.target===$('lightbox'))$('lightbox').close()}
// Film frames are deterministic. The same function feeds offline playback and H.264 export.
let players=[],other=null
const lengths=shots.map((s,i)=>s.screenTime||(!i?9:i===shots.length-1?6:5))
const duration=lengths.reduce((a,b)=>a+b,0)
async function prepareFilm(){
 if(filmReady)return
 players=await Promise.all(shots.map((_,i)=>getShot(i)));filmReady=true
}
function moviePose(i,t){
 const p=shots[i],end=lengths[i],last=i===shots.length-1
 const a=p.layers.find(l=>l.effect==='actor')
 let m=S.smooth(t/(end-(last?.9:.22))),x=(i%2?-1:1)*(m*1.61-.805)
 const k=i===0?S.ramp(2.57,3.38,t)*(1-S.ramp(end-1.02,end-.32,t)):0
 const text=k*S.ramp(3.85,4.2,t)
 const talk=S.ramp(3.97,4.27,t)*(1-S.ramp(6.56,6.95,t))
 const opt={x,y:-.21+.44*m,t, push:i===0?.057*S.smooth(t/5.2):last?.04*(1-m):.045*m,boardMode:'ink',talk,showline:!!text,clipTime:text}
 if(a)Object.assign(opt,{vis:{[a.id]:k>0},alpha:{[a.id]:k}})
 return opt
}
function movie(context,t){
 t=S.clamp(t,0,duration)
 const aligned=players.length>1&&players[0].p.track&&players.every(o=>o.p.track===players[0].p.track&&o.p.duration===players[0].p.duration)
 const dissolve=aligned?1.4:.54,clock=t
 const pose=(index,time)=>aligned?{...S.cycle(players[0].p,clock),boardMode:'ink'}:moviePose(index,time)
 let i=0
 while(i<players.length-1&&t>=lengths[i]){t-=lengths[i];i++}
 const end=lengths[i],w=context.canvas.width,h=context.canvas.height
 players[i].render(context,pose(i,t))
 if(i<players.length-1&&t>end-dissolve){
  if(!other||other.canvas.width!==w||other.canvas.height!==h)other=S.board(w,h)
  const k=S.ramp(end-dissolve,end,t)
  players[i+1].render(other,pose(i+1,0))
  context.save();context.globalAlpha=k;context.drawImage(other.canvas,0,0);context.restore()
 }
 const fade=!i&&t<.5?1-S.ramp(0,.5,t):i===players.length-1?S.ramp(end-.75,end,t):0
 if(fade){context.save();context.globalAlpha=fade;context.fillStyle='#081524';context.fillRect(0,0,w,h);context.restore()}
}
async function cinema(start){
 const id=++generation
 if(start){
  studies(false);$('loading').hidden=false;$('film').disabled=true
  try{await prepareFilm()}finally{$('loading').hidden=true;$('film').disabled=false}
  if(id!==generation)return
  look=null;cinemaTime=0
  if(shot){frame.style.setProperty('--aspect',shots[0].canvas.join('/'))}
 }
 filming=start;$('exitFilm').hidden=!start;document.body.classList.toggle('screening',start)
 if(start)$('exitFilm').focus({preventScroll:true})
 else{
  if(document.fullscreenElement)await document.exitFullscreen()
  frame.style.setProperty('--aspect',shot.p.canvas.join('/'))
  $('film').focus({preventScroll:true})
 }
 resize()
 if(!start)draw()
}
$('film').onclick=()=>cinema(true).catch(failed)
$('exitFilm').onclick=()=>cinema(false)
window.addEventListener('keydown',e=>{
 if(!shot||$('lightbox').open||!$('studies').hidden||e.altKey||e.metaKey||e.ctrlKey)return
 if(e.key==='Escape'){
  if(filming)cinema(false)
  else if(st.compare){$('compare').click();$('compare').focus({preventScroll:true})}
  else if(st.solo)choose(st.selected,true)
  else if(mode!=='shot'||st.saved)setMode('shot')
  return
 }
 if(filming||st.compare||e.target.matches('input,select,textarea'))return
 if(e.code==='Space'&&!e.target.closest('button')){e.preventDefault();pause(animating)}
 if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();go(current+(e.key==='ArrowLeft'?-1:1))}
})
function tick(now){
 const dt=Math.min(.083,(now-lastTime)*.001)
 lastTime=now
 if(!suspended&&shot&&!document.hidden&&$('studies').hidden){
  if(filming){
   cinemaTime+=dt
   movie(ctx,cinemaTime)
   if(cinemaTime>=duration)cinema(false)
  }else{
   if(animating&&!st.solo&&!st.compare){st.t=(st.t+dt)%shot.p.duration;dirty=true}
   const to=mode==='split'?1:0
   if(to!==split){split=S.clamp(split+(to?1:-1)*dt*1.29);dirty=true}
   const approach=(x,y,k=8)=>Math.abs(y-x)<.0005?y:x+(y-x)*(1-Math.exp(-dt*k))
   if(look){px=approach(px,look[0]);py=approach(py,look[1])}
   if(look||weight){weight=approach(weight,+!!look,look?8:3.5);dirty=true}
   if(dirty)draw()
  }
 }
 requestAnimationFrame(tick)
}
function failed(e){$('loading').textContent='打开失败 · '+e.message;$('loading').hidden=false;console.error(e)}
const ready=go(0)
pause(!animating)
ready.then(()=>requestAnimationFrame(tick)).catch(failed)
window.sceneApp={
 ready,go,draw,shots,prepareFilm,duration,movie,moviePose,getShot,cinema,setMode,pause,resize,
 suspend(on=true){suspended=on},get current(){return current},get state(){return st},get shot(){return shot},
 get filming(){return filming},get animated(){return animating},
 renderAt(t,params={},destination=ctx){return shot.render(destination,{...S.cycle(shot.p,t),...params})}
}
})()
