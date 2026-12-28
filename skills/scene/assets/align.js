'use strict'
const by=id=>document.getElementById(id),all=selector=>Array.from(document.querySelectorAll(selector))
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n}
const set=(n,v)=>n.setAttribute('aria-pressed',String(v))
const bind=(n,handle)=>n.addEventListener('click',handle)
const sceneApp=window.sceneApp={ready:Promise.resolve()}
const data=JSON.parse(by('data').textContent),list=by('rows'),frame=by('viewer'),stack=by('stack')
const states=data.map(shot=>({amp:shot.amplitude,select:shot.plates.length-1,hidden:new Set(),width:0,dist:shot.plates.map(l=>l.distance)}))
const eye=off=>'<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M2 12C7 3 17 3 22 12C17 21 7 21 2 12Z"/><circle cx="12" cy="12" r="3"/>'+(off?'<path d="M3 3L21 21"/>':'')+'</svg>'
let index=0,M,S,V,items=[],serial=0,alone=false,raf=null,x=0,y=0
const limit=n=>Math.max(-1,Math.min(1,n))
// Studio 4.0.7, constant camera and scene.mouseParallaxScaleMode=auto.
// A far plate travels less in the SAME direction. Distance 1 is not stationary.
const rate=d=>1/d
function linked(a,b){
 if(a===b)return true
 // Legacy manifests did not include locks. Preserve their conservative coupling.
 if(!M.locks)return a.distance===b.distance
 return M.locks.some(keys=>keys.includes(a.key)&&keys.includes(b.key))
}
function move(){
 const k=S.amp/100
 const cover=1+2*k*Math.max(...S.dist.map(d=>Math.abs(rate(d))))
 items.forEach((r,i)=>{
  const frac=alone?0:k*rate(S.dist[i])
  r.image.style.transform='translate('+(-100*x*frac)+'%,'+(-100*y*frac)+'%) scale('+(alone?1:cover)+')'
 })
}
function stop(){
 if(raf!==null)cancelAnimationFrame(raf)
 raf=null;set(by('sweep'),false);by('sweep').textContent='巡看四角'
}
function sweep(){
 if(raf!==null){stop();return}
 if(alone){alone=false;refresh()}
 set(by('sweep'),true);by('sweep').textContent='停在这里'
 const t0=performance.now(),corners=[[x,y],[-1,-1],[1,-1],[1,1],[-1,1],[0,0]]
 function step(t){
  const progress=Math.min(5,Math.max(0,(t-t0)/1950)),i=Math.min(4,Math.floor(progress))
  const k=(1-Math.cos((progress-i)*Math.PI))*.5
  x=corners[i][0]*(1-k)+corners[i+1][0]*k
  y=corners[i][1]*(1-k)+corners[i+1][1]*k
  move()
  if(progress>=5)stop();else raf=requestAnimationFrame(step)
 }
 raf=requestAnimationFrame(step)
}
function refresh(){
 const live=new Map(),map=new Map(M.plates.map((v,i)=>[v.key,i]))
 function yes(k){
  if(!live.has(k))live.set(k,!S.hidden.has(k)&&M.plates[map.get(k)].requires.every(yes))
  return live.get(k)
 }
 let count=0
 items.forEach(({row,pick,toggle,label,image,q},i)=>{
  const visible=yes(q.key),personal=!S.hidden.has(q.key),selected=i===S.select
  const on=alone?selected:visible
  if(on)count++
  row.classList.toggle('active',selected)
  row.classList.toggle('off',!on)
  pick.setAttribute('aria-current',String(selected))
  set(toggle,visible)
  let status=''
  if(!visible&&personal){
   const parent=q.requires.find(k=>!yes(k));status='随'+M.plates[map.get(parent)].name+'关闭'
  }
  label.textContent=status||('距离 '+S.dist[i].toFixed(3))
  toggle.title=status?status+'，点击恢复承托层':(visible?'隐藏':'显示')+q.name
  toggle.setAttribute('aria-label',toggle.title)
  toggle.innerHTML=eye(!visible)
  image.style.visibility=on?'visible':'hidden'
 })
 by('count').textContent=count+' / '+items.length+' 张可见'
 set(by('solo'),alone);by('solo').textContent=alone?'返回合成':'单看选中层'
 const selected=M.plates[S.select],d=S.dist[S.select],partners=M.plates.filter(q=>q!==selected&&linked(q,selected))
 by('link').textContent='正在调节「'+selected.name+'」'+(partners.length?'，与'+partners.map(p=>p.name).join('、')+'保持同距。':'。')
 by('amp').max=Math.max(8,M.amplitude)
 by('liveAmp').textContent=String(S.amp)
 by('amp').value=S.amp;by('distance').max=Math.max(1.5,...M.plates.map(t=>t.distance));by('distance').value=d
 document.querySelector('output[for=amp]').textContent=(+S.amp.toFixed(2))+'%'
 document.querySelector('output[for=distance]').textContent=d.toFixed(3)
 if(S.amp*Math.max(...S.dist.map(n=>Math.abs(rate(n))))>6){
  by('link').textContent+=' 当前裁切明显，可减小幅度或增大最近一组的距离。'
 }
 all('#manifestList .depth').forEach((n,i)=>n.textContent='距离 '+S.dist[i].toFixed(3))
 move()
}
function show(k){
 S.hidden.delete(k)
 for(let parent of M.plates.find(l=>l.key===k).requires)show(parent)
}
function openShot(next,res){
 stop()
 index=next;M=data[index];S=states[index];V=M.versions[res??S.width]
 S.width=M.versions.indexOf(V);alone=false;x=0;y=0
 const active=++serial
 frame.style.aspectRatio=V.w+' / '+V.h
 by('loading').hidden=false;by('loading').textContent='正在打开底片'
 all('#shots button').forEach((b,k)=>set(b,k===index))
 stack.replaceChildren();list.replaceChildren();by('source').replaceChildren();by('manifestList').replaceChildren()
 M.versions.forEach((v,i)=>{
  const option=el('option',v.w+' × '+v.h);option.value=i;option.selected=v===V;by('source').append(option)
 })
 by('files').href=V.dir;by('plan').href=V.dir+'layout.json';by('manifest').href=V.dir+'manifest.json'
 const mem=Math.ceil(V.w*V.h*M.plates.length*4/1048576)
 by('memory').textContent='本景 '+M.plates.length+' 张，单份解码约 '+mem+' MiB'
 items=M.plates.map((q,i)=>{
  const row=el('div',undefined,'row'),pick=el('button',undefined,'pick'),toggle=el('button',undefined,'eye')
  const image=el('img'),thumb=el('img'),name=el('span',q.name),label=el('small')
  row.dataset.key=q.key;image.dataset.key=q.key
  thumb.src=image.src=V.dir+q.file;thumb.alt=image.alt='';thumb.draggable=false
  name.append(label);pick.append(thumb,name);row.append(pick,toggle);stack.append(image);list.prepend(row)
  bind(pick,()=>{S.select=i;refresh()})
  bind(toggle,()=>{
   alone=false;S.select=i
   if(toggle.getAttribute('aria-pressed')==='true')S.hidden.add(q.key);else show(q.key)
   refresh()
  })
  const entry=el('div',undefined,'entry'),a=el('a',String(i+1).padStart(2,'0')+'　'+q.name+' ↗')
  a.href=V.dir+q.file
  const relations=q.requires.map(k=>M.plates.find(v=>v.key===k).name)
  const text=el('span','来源 '+q.layers.join(' / ')+(relations.length?'　依附 '+relations.join('、'):''))
  entry.append(a,el('span',undefined,'depth'),text);by('manifestList').append(entry)
  return {row,pick,toggle,image,label,q}
 })
 refresh()
 sceneApp.ready=Promise.all(items.map(r=>r.image.decode())).then(()=>{
  if(active===serial){by('loading').hidden=true;sceneApp.scene=M.scene;sceneApp.width=V.w}
 }).catch(()=>{
  if(active===serial)by('loading').textContent='底片加载失败。请完整解压后再打开，并确认目录结构。'
 })
}
function exportPlan(){
 const plan={scene:M.scene,amplitude:S.amp,plates:M.plates.map((q,i)=>({name:q.name,key:q.key,distance:S.dist[i],layers:q.layers,...(q.keepSeparate?{keepSeparate:true}:{})}))}
 const blob=new Blob([JSON.stringify(plan,null,2)+'\n'],{type:'application/json'})
 const a=el('a');a.href=URL.createObjectURL(blob);a.download=M.scene+'-layout.json'
 document.body.append(a);a.click();a.remove()
 setTimeout(()=>URL.revokeObjectURL(a.href),3000)
}
by('amp').oninput=e=>{S.amp=Number(e.target.value);refresh()}
by('distance').oninput=e=>{
 const origin=M.plates[S.select]
 M.plates.forEach((q,i)=>{if(linked(q,origin))S.dist[i]=Number(e.target.value)})
 refresh()
}
by('source').onchange=e=>openShot(index,Number(e.target.value))
bind(by('solo'),()=>{stop();alone=!alone;refresh()})
bind(by('center'),()=>{stop();x=0;y=0;move()})
bind(by('sweep'),sweep)
bind(by('all'),()=>{stop();S.hidden.clear();x=0;y=0;alone=false;S.dist=M.plates.map(q=>q.distance);S.amp=M.amplitude;refresh()})
bind(by('download'),exportPlan)
function seek(e){
 if(e.type==='pointermove'&&(!frame.hasPointerCapture(e.pointerId)||!e.buttons))return
 stop()
 const b=frame.getBoundingClientRect()
 x=limit(((e.clientX-b.left)/b.width-.5)*2);y=limit(((e.clientY-b.top)/b.height-.5)*2)
 move()
}
frame.onpointerdown=e=>{frame.setPointerCapture(e.pointerId);seek(e)}
frame.onpointermove=seek
frame.onkeydown=e=>{
 if(!['ArrowUp','ArrowDown','ArrowLeft','ArrowRight',' '].includes(e.key))return
 e.preventDefault();stop()
 if(e.key===' '){x=0;y=0}
 if(e.key==='ArrowUp')y=limit(y-.25)
 if(e.key==='ArrowDown')y=limit(y+.25)
 if(e.key==='ArrowLeft')x=limit(x-.25)
 if(e.key==='ArrowRight')x=limit(x+.25)
 move()
}
data.forEach((m,i)=>{
 const b=el('button',m.title);b.dataset.scene=m.scene;by('shots').append(b)
 bind(b,()=>openShot(i))
})
openShot(0)
