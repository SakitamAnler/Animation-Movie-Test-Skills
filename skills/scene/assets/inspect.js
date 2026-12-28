'use strict'
;(()=>{
 const $=id=>document.getElementById(id),S=Scenery,pack=JSON.parse($('pack').textContent)
 const frame=$('frame'),panel=document.querySelector('main'),bar=$('divider')
 const first=$('before').getContext('2d'),last=$('after').getContext('2d')
 const temp=document.createElement('canvas');temp.width=temp.height=1
 const sample=temp.getContext('2d',{willReadFrequently:true})
 let covered=null,shot,selected,layers,images,pin=null,zoom=1,cx=.5,cy=.5,mode='all',pos=.5,ticket=0,bg=0,drag
 const build=(name,txt)=>{const el=document.createElement(name);el.textContent=txt;return el}
 const pressed=(e,b)=>e.setAttribute('aria-pressed',String(!!b))
 const rect=l=>l.rect||[0,0,...shot.canvas]
 const W=()=>shot.canvas[0],H=()=>shot.canvas[1]
 const get=k=>layers.find(l=>l.id===k)
 const xy=(x,y)=>[(x-.5)/zoom+cx,(y-.5)/zoom+cy]
 const fit=()=>{let pad=.5/zoom;cx=S.clamp(cx,pad,1-pad);cy=S.clamp(cy,pad,1-pad)}
 let channel='art',shown=false,anchors=[],joint=-1,limit=1
 const atlas=new Map(),originalHelp=$('help').textContent
 const colors=[[0,22,38,68],[.07,40,85,136],[.2,34,150,157],[.42,129,205,171],[.7,244,184,96],[1,255,241,187]]
 const named={sky:'#314669',dusk:'#314669',range:'#6d85ae',cloud:'#a0d4ea',sea:'#078895',water:'#078895',
  reflection:'#6cc4d7',island:'#50bc98',foam:'#abdbba',town:'#ffbc66',cape:'#b986b4',beacon:'#f58387',
  asphalt:'#968dda',lane:'#968dda',drive:'#968dda',rail:'#ff9a60',post:'#d34f58',stone:'#815ca5',roof:'#7055a2',
  house:'#d27ea0',shade:'#659d78',leaves:'#54bd91',cluster:'#6e79a3',close:'#efbd4f',kurusu:'#ff8a8f'}
 Object.assign(named,{violet:'#c25cb5',hedge:'#9dc776','distant-rail':'#ffd26a',range:'#3e6399',
  villageLight:'#ffe597',beam:'#fff39e',lamp:'#f19e54',pools:'#52bbce',leaves:'#43ac80',mist:'#a298c7',
  wall:'#514b96',shell:'#8cb888',frame:'#473d7a',curtain:'#dc8475',keys:'#a371b5',vase:'#68d3b4',desk:'#d7a36b',letter:'#5cb4d1',fork:'#aa4d6a',
  tree:'#bfa966',ivy:'#c06685',green:'#3b9c64',flower:'#5275af',postshade:'#e79987',roofshade:'#536da3',bench:'#4774a7'})
 function region(l){
  // Keep the same id the same color when a weather variant adds extra layers.
  let h=43
  for(const c of l.id)h=(h*31+c.charCodeAt(0))%360
  return Object.hasOwn(named,l.id)?named[l.id]:'hsl('+h+',60%,60%)'
 }
 const value=(l,x,y)=>S.depth(l,x,y,W(),H())
 function ink(d){
  if(d<-.05)return '#ab68df'
  const u=S.clamp(d/limit)
  let i=1;while(i<colors.length-1&&u>colors[i][0])i++
  const a=colors[i-1],b=colors[i],q=(u-a[0])/(b[0]-a[0])
  return 'rgb('+[1,2,3].map(k=>Math.round(a[k]+(b[k]-a[k])*q)).join(',')+')'
 }
 function swatch(color){
  const t=build('span','');t.className='swatch';t.style.backgroundColor=color;t.setAttribute('aria-hidden','true');return t
 }
 function shadeStyle(c,l){
  if(channel==='regions')return region(l)
  const stops=[-limit,-.05,0,...colors.slice(1).map(a=>a[0]*limit)]
  if(l.pins){
   // Interpolate in screen x at the same column boundaries used by the stage.
   const g=c.createLinearGradient(0,0,W(),0)
   const points=new Set([0,W(),...l.pins.map(k=>S.clamp(k[0],0,W()))])
   for(let i=1;i<l.pins.length;i++){
    const [a,x]=l.pins[i-1],[b,y]=l.pins[i]
    for(const z of stops){const k=(z-x)/(y-x);if(k>0&&k<1)points.add(S.clamp(a+k*(b-a),0,W()))}
   }
   for(const x of [...points].sort((a,b)=>a-b))g.addColorStop(x/W(),ink(value(l,x,0)))
   return g
  }
  const [d,u=0,v=0]=l.plane,dx=u/W(),dy=v/H(),norm=dx*dx+dy*dy
  if(norm<1e-20)return ink(d)
  // The gradient is the affine plane d + u*x/W + v*y/H, in artwork pixels.
  const at=q=>[(q-d)*dx/norm,(q-d)*dy/norm]
  const g=c.createLinearGradient(...at(-limit),...at(limit))
  for(const q of stops)g.addColorStop(S.clamp(.5+q/(2*limit)),ink(q))
  return g
 }
 function texture(l){
  if(channel==='art')return images.get(l.id)
  if(atlas.has(l.id))return atlas.get(l.id)
  const image=images.get(l.id)
  const [x,y,w,h]=rect(l)
  const q=S.board(image.naturalWidth,image.naturalHeight)
  q.drawImage(image,0,0)
  q.globalCompositeOperation='source-in'
  q.scale(q.canvas.width/w,q.canvas.height/h);q.translate(-x,-y)
  q.fillStyle=shadeStyle(q,l)
  q.fillRect(x-1,y-1,w+2,h+2)
  atlas.set(l.id,q.canvas)
  return q.canvas
 }
 function initMap(){
  const tip=layers.flatMap(l=>[value(l,0,0),value(l,W(),0),value(l,0,H()),value(l,W(),H()),...(l.pins||[]).map(p=>p[1])])
  const max=Math.max(1,...tip.map(n=>Math.abs(n))),step=max>=50?10:max>=20?5:1
  limit=step*Math.ceil(max/step)
  anchors=layers.flatMap(l=>l.parent?(l.contacts||[]).map(([x,y])=>({l,parent:get(l.parent),x,y})):[])
  shown=false;joint=-1
  $('extent').textContent=limit+' px'
  $('points').hidden=!anchors.length
  $('points').textContent='接触点 · '+anchors.length
  atlas.clear();refreshMap()
 }
 function refreshMap(){
  for(const b of document.querySelectorAll('[data-map]'))pressed(b,b.dataset.map===channel)
  $('gradient').hidden=channel!=='motion'
  $('help').textContent=channel==='regions'?'颜色对应实际画层，半透明处会混色。点画面查看这个坐标从前到后的叠放顺序。':channel==='motion'?'从中心移到右端的水平位移，按原画像素计。蓝色移动小，亮黄移动大，紫色反向。点画面可看各层数值。':originalHelp
 }
 function contactUI(){
  const board=$('targets')
  $('anchor').hidden=board.hidden=!shown
  pressed($('points'),shown)
  if(!shown)return
  board.replaceChildren()
  for(let [idx,z]of anchors.entries()){
   const x=(z.x/W()-cx)*zoom+.5,y=(z.y/H()-cy)*zoom+.5
   if(x<0||y<0||x>1||y>1)continue
   const dot=build('b','')
   if(idx===joint)dot.className='now'
   dot.style.left=x*100+'%';dot.style.top=y*100+'%';board.append(dot)
  }
  const j=anchors[joint],a=value(j.l,j.x,j.y),b=value(j.parent,j.x,j.y)
  $('joint').textContent=(joint+1)+' / '+anchors.length+'　'+j.l.name+' '+a.toFixed(2)+' px　·　'+j.parent.name+' '+b.toFixed(2)+' px　·　相差 '+Math.abs(a-b).toFixed(3)+' px'
 }
 function showPoint(i){
  if(!anchors.length)return
  joint=(i+anchors.length)%anchors.length;shown=true;mode='all';pos=1
  const a=anchors[joint]
  if(zoom>1){cx=a.x/W();cy=a.y/H();fit()}
  selected=a.l;mark([a.x/W(),a.y/H()]);select(selected.id,true)
 }
 function setChannel(key){
  if(!['art','regions','motion'].includes(key)||key===channel)return
  channel=key;atlas.clear();refreshMap()
  const scroll=$('list').scrollTop
  buildList();$('list').scrollTop=scroll
  if(pin)mark(pin)
  paint()
 }
 function select(id,scroll=false){
  if(shown&&anchors[joint]?.l.id!==id)shown=false
  selected=get(id);if(!selected)return
  if(mode==='solo')mark(null)
  if(scroll&&$('search').value){$('search').value='';buildList()}
  if(zoom>1&&scroll&&!pin){
   let [x,y,w,h]=rect(selected);cx=(x+.5*w)/W();cy=(y+.5*h)/H();fit()
  }
  let row
  for(const e of document.querySelectorAll('#list button,#order button')){
   pressed(e,e.dataset.key===id)
   if(e.dataset.key===id&&e.closest('#list'))row=e
  }
  if(scroll&&row){
   const list=$('list'),r=row.getBoundingClientRect(),s=list.getBoundingClientRect()
   if(r.top<s.top+40||r.bottom>s.bottom)list.scrollTop+=r.top-s.top-s.height*.42
  }
  $('headline').textContent=selected.name
  $('where').textContent=shot.title+'　/　'+selected.group
  return paint()
 }
 function mark(point){
  pin=point
  const order=$('order')
  order.replaceChildren()
  if(!pin){$('pos').textContent=W()+' × '+H();order.textContent='在画面上点一下，先显示最靠近镜头的图层。';return []}
  const x=S.clamp(Math.floor(pin[0]*W()),0,W()-1),y=S.clamp(Math.floor(pin[1]*H()),0,H()-1)
  $('pos').textContent='X '+x+'　Y '+y+'　/　'+W()+' × '+H()
  let hits=[]
  for(let l of [...layers].reverse()){
   if(l.visible===false&&l.id!==selected?.id)continue
   const [ox,oy,w,h]=rect(l)
   if(x<ox||y<oy||x>=ox+w||y>=oy+h)continue
   let im=images.get(l.id)
   sample.clearRect(0,0,1,1)
   sample.drawImage(im,Math.floor((x-ox)*im.width/w),Math.floor((y-oy)*im.height/h),1,1,0,0,1,1)
   const a=sample.getImageData(0,0,1,1).data[3]
   if(a<1)continue
   hits.push([l,a])
   if(order.childElementCount)order.append(build('i','›'))
   const px=value(l,x,y)
   let btn=build('button',l.name+(channel==='motion'?'　'+px.toFixed(2)+' px':''))
   if(channel!=='art')btn.prepend(swatch(channel==='regions'?region(l):ink(px)))
   btn.dataset.key=l.id;btn.title='此处不透明度 '+(100*a/255).toFixed(1)+'%'
   btn.onclick=()=>{shown=false;select(l.id,true)}
   pressed(btn,l===selected);order.append(btn)
  }
  return hits
 }
 function boundary(r){
  pos=S.clamp(r)
  const solo=mode==='solo'
  first.canvas.style.clipPath=solo?'none':'inset(0 '+(100-100*pos)+'% 0 0)'
  // Isolate each half so the other side cannot leak through transparent areas.
  last.canvas.style.clipPath='inset(0 0 0 '+pos*100+'%)'
  bar.style.left=(100*pos)+'%';bar.setAttribute('aria-valuenow',String(Math.round(100*pos)))
  bar.hidden=$('wipe').hidden=last.canvas.hidden=solo
  $('leftTag').textContent=solo?'单层':'开启'
  $('leftTag').hidden=!solo&&pos<.18;$('rightTag').hidden=solo||pos>.82
  pressed($('full'),pos===1);pressed($('empty'),pos===0);pressed($('split'),pos===.5)
 }
 function paint(){
  const l=selected
  if(!l||!images)return
  const front=mode==='all'?layers:mode==='under'?layers.slice(0,layers.indexOf(l)+1):[l]
  const vis=Object.create(null);vis[l.id]=true
  const queue=[l],done=new Set()
  while(queue.length){
   let it=queue.pop()
   if(done.has(it))continue
   done.add(it)
   for(let key of S.supports(it)){vis[key]=true;queue.push(get(key))}
  }
  const show=layers.filter(t=>S.enable(t,shot,vis))
  vis[l.id]=false
  const hide=layers.filter(t=>S.enable(t,shot,vis))
  for(let [c,live]of [[first,show],[last,hide]]){
   c.resetTransform();c.clearRect(0,0,c.canvas.width,c.canvas.height)
   if(mode==='solo'&&c===last)continue
   c.translate(c.canvas.width/2,c.canvas.height/2)
   c.scale(zoom*c.canvas.width/W(),zoom*c.canvas.height/H());c.translate(-cx*W(),-cy*H())
   c.imageSmoothingQuality='high'
   for(let t of front)if(live.includes(t))c.drawImage(texture(t),...rect(t))
  }
  const x=pin?(pin[0]-cx)*zoom+.5:-1,y=pin?(pin[1]-cy)*zoom+.5:-1
  $('pin').hidden=!(x>=0&&x<=1&&y>=0&&y<=1)
  $('pin').style.left=x*100+'%';$('pin').style.top=y*100+'%'
  if(channel==='art'&&mode==='all'&&zoom===1&&covered?.layer!==l){
   const tiny=document.createElement('canvas');tiny.width=384;tiny.height=Math.max(1,Math.round(384*H()/W()))
   const t=tiny.getContext('2d',{willReadFrequently:true})
   const read=c=>{t.clearRect(0,0,tiny.width,tiny.height);t.drawImage(c.canvas,0,0,tiny.width,tiny.height);return t.getImageData(0,0,tiny.width,tiny.height).data}
   const a=read(first),b=read(last)
   covered={layer:l,likely:!a.some((v,i)=>Math.abs(v-b[i])>2)}
  }
  const info=$('info');info.replaceChildren()
  const line=(key,text)=>{const p=build('p','');p.append(build('b',key),text);info.append(p)}
  const affected=show.filter(t=>t!==l&&!hide.includes(t)).map(t=>t.name)
  const dep=S.supports(l).map(id=>get(id).name)
  line('依赖',dep.join('、')||'独立')
  line('随它关闭',affected.join('、')||'无')
  if(l===layers[0])line('底片','关闭后会露出透明衬底。')
  else if(mode==='all'&&covered?.layer===l&&covered.likely)line('提示','此层可能被挡住，点「移开前层」查看。')
  else if(l.visible===false)line('初始状态','默认隐藏，对照时左侧临时开启。')
  else if(mode==='under')line('前方已移开',String(layers.length-layers.indexOf(l)-1)+' 层')
  else line('来源',l.id+'　·　'+l.group)
  for(let key of ['all','under','solo'])pressed($(key),key===mode)
  boundary(pos);contactUI()
  return {selected:l.id,on:show.map(m=>m.id),off:hide.map(m=>m.id)}
 }
 function buildList(){
  const list=$('list');list.replaceChildren()
  const filter=$('search').value.trim().toLowerCase()
  let group='',n=0
  for(const l of [...layers].reverse()){
   if(filter&&![l.name,l.id,l.group].join(' ').toLowerCase().includes(filter))continue
   if(group!==l.group){group=l.group;list.append(build('p',group))}
   let e=build('button','');e.dataset.key=l.id
   let c=build('canvas','');c.className='mini';c.width=150;c.height=Math.round(150*H()/W())
   let b=c.getContext('2d')
   b.scale(c.width/W(),c.height/H());b.drawImage(images.get(l.id),...rect(l))
   e.append(c,build('span',l.name))
   if(channel==='regions')e.append(swatch(region(l)))
   e.onclick=()=>{shown=false;mark(null);let [x,,w]=rect(l);pos=S.clamp((x+w/2)/W(),.134,.866);if(zoom>1){zoom=1;cx=cy=.5;zoomButtons()}select(l.id);if(innerWidth<951)frame.scrollIntoView({block:'center'})}
   pressed(e,l===selected);list.append(e);n++
  }
  if(!n)list.append(build('p','未找到匹配图层'))
  $('total').textContent=n+' 层'
 }
 function startLayer(q){
  // Prefer an object with a clearly legible removal at the initial section.
  const dim=186,n=Math.max(24,Math.round(dim*H()/W()))
  const canvas=document.createElement('canvas');canvas.width=dim;canvas.height=n
  const c=canvas.getContext('2d',{willReadFrequently:true})
  function tiny(off){
   c.resetTransform();c.clearRect(0,0,dim,n);c.scale(dim/W(),n/H())
   const visible=off?{[off]:false}:{}
   for(const l of layers)if(S.enable(l,q,visible))c.drawImage(images.get(l.id),...rect(l))
   return c.getImageData(0,0,dim,n).data
  }
  const all=tiny(),candidates=(q.peel?.length?q.peel:layers.slice(1).map(l=>l.id)).slice(0,40)
  let best,score=0
  for(const key of candidates){
   const data=tiny(key)
   let val=0,center=0
   for(let j=0;j<data.length;j+=4){
    const delta=Math.abs(data[j]-all[j])+Math.abs(data[j+1]-all[j+1])+Math.abs(data[j+2]-all[j+2])
    const mid=1-Math.abs((j/4%dim)/dim-.5)*1.75
    const v=Math.min(delta,120)*Math.pow(mid,1.7)
    val+=v;center+=v*(j/4%dim+.5)/dim
   }
   if(val>score){score=val;best=get(key);pos=S.clamp(center/score,.19,.81)}
  }
  return best||layers.at(-1)
 }
 async function go(i,initial){
  const q=pack.shots[i],seq=++ticket
  if(!q)throw Error('场景不存在')
  panel.hidden=false;$('status').hidden=false;$('status').textContent='正在读取 '+q.title+' …'
  panel.inert=true
  const result=await new S.Shot(q,pack).init()
  if(seq!==ticket)return
  shot=q;images=result.art;layers=q.layers;initMap()
  $('places').value=i;$('search').value=''
  for(const c of [first,last]){
   c.canvas.width=W();c.canvas.height=H()
  }
  frame.style.aspectRatio=W()+' / '+H()
  mode='all';pos=.5;zoom=1;cx=cy=.5;fit();zoomButtons()
  panel.inert=false;$('status').hidden=true
  selected=get(initial)||startLayer(q)
  if(get(initial)){let [x,,w]=rect(selected);pos=S.clamp((x+w/2)/W(),.14,.86)}
  buildList();mark(null);select(selected.id,true)
 }
 function zoomButtons(){
  for(let btn of document.querySelectorAll('[data-zoom]'))pressed(btn,Number(btn.dataset.zoom)===zoom)
  frame.style.touchAction=zoom>1?'none':'pan-y'
  frame.style.cursor=zoom>1?'grab':'crosshair'
 }
 function range(e){
  let r=frame.getBoundingClientRect()
  return [S.clamp((e.clientX-r.left)/r.width,0,.999999),S.clamp((e.clientY-r.top)/r.height,0,.999999)]
 }
 frame.addEventListener('pointerdown',e=>{
  if(!e.isPrimary||e.button!==0)return
  frame.setPointerCapture(e.pointerId)
  drag={x:e.clientX,y:e.clientY,div:bar.contains(e.target),cx,cy}
 })
 frame.addEventListener('pointermove',e=>{
  if(!drag||!e.isPrimary)return
  let dx=e.clientX-drag.x,dy=e.clientY-drag.y
  if(Math.hypot(dx,dy)>4)drag.moved=true
  if(drag.div){boundary(range(e)[0]);return}
  if(!drag.moved||zoom===1)return
  cx=drag.cx-dx/frame.clientWidth/zoom;cy=drag.cy-dy/frame.clientHeight/zoom
  fit();paint()
 })
 frame.addEventListener('pointercancel',()=>{drag=null})
 frame.addEventListener('pointerup',e=>{
  if(!drag||!e.isPrimary)return
  const d=drag;drag=null
  if(!d.div&&!d.moved){
   shown=false;const hits=mark(xy(...range(e)))
   const top=hits.find(([l,a])=>a>=48)||hits[0]
   if(top){if(mode==='solo')mode='all';pos=S.clamp(range(e)[0],.12,.88);select(top[0].id,true)}
   else paint()
  }
 })
 bar.addEventListener('keydown',e=>{
  const keys={ArrowLeft:pos-.05,ArrowRight:pos+.05,Home:0,End:1}
  if(Object.hasOwn(keys,e.key)){boundary(keys[e.key]);e.preventDefault()}
 })
 for(const key of ['all','under','solo'])$(key).onclick=()=>{mode=key;shown=false;paint()}
 for(const b of document.querySelectorAll('[data-map]'))b.onclick=()=>setChannel(b.dataset.map)
 $('points').onclick=()=>{
  if(shown){shown=false;mark(null);paint();return}
  showPoint(Math.max(0,anchors.findIndex(j=>j.l===selected)))
 }
 $('nextPoint').onclick=()=>showPoint(joint+1)
 for(const b of document.querySelectorAll('[data-zoom]'))b.onclick=()=>{
  zoom=Number(b.dataset.zoom)
  if(pin)[cx,cy]=pin
  fit();zoomButtons();paint()
 }
 $('full').onclick=()=>boundary(1);$('split').onclick=()=>boundary(.5);$('empty').onclick=()=>boundary(0)
 $('board').onclick=()=>{bg=(bg+1)%3;frame.className=['grid','dark','paper'][bg];$('board').textContent='衬底 · '+['方格','深色','浅色'][bg]}
 $('search').oninput=buildList
 function error(e){$('status').textContent=e.message;$('status').hidden=false;panel.hidden=true;throw e}
 document.title=pack.title+' · 逐层对照'
 document.querySelector('h1').textContent=pack.title
 pack.shots.forEach((q,i)=>$('places').add(new Option(q.title,i)))
 $('places').onchange=e=>go(+e.target.value).catch(error)
 const [start,target,view]=location.hash.slice(1).split('/')
 if(['regions','motion'].includes(view))channel=view
 const initial=Math.max(0,pack.shots.findIndex(q=>q.id===start))
 window.sceneApp={go,select,paint,setChannel,get channel(){return channel},get limit(){return limit},region,get current(){return pack.shots.indexOf(shot)},get layers(){return layers},get selected(){return selected},ready:go(initial,target).catch(error)}
})()
