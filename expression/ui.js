/* All artwork comes from the public R03 player. No external libraries, camera or microphone. */
;(() => {
'use strict'
const $=q=>document.querySelector(q)
const all=q=>[...document.querySelectorAll(q)]
const on=(id,fn)=>$('#'+id).addEventListener('click',fn)
const pressed=(button,v)=>button.setAttribute('aria-pressed',String(v))
const label=(node,s)=>node.setAttribute('aria-label',s)
const hint=(node,s)=>{label(node,s);node.title=s}
const text=(el,s)=>{if(el.textContent!==s) el.textContent=s}
const body=document.body
const motion=matchMedia('(prefers-reduced-motion: reduce)')
const face=$('#face'), ctx=face.getContext('2d')
const offline=$('#samples').dataset.mode==='inline'
const en=()=>document.documentElement.lang==='en'
const lang={zh:{
 title:'来栖 · 表情演示',alt:'来栖立绘',stage:'角色预览',panel:'表情控制',dock:'动作与视图',
 library:'预设',libraryTitle:'表情预设',back:'自由调节',mood:'神态',unison:'整体调',split:'分开调',styles:'整体神态',
 brow:'眉形',gaze:'眼神',lips:'唇形',eyes:'眼睛',sides:'角色左眼在画面右侧',eyeSet:'眼睛组合',open:'睁双眼',winkL:'闭左眼',winkR:'闭右眼',shut:'闭双眼',
 left:'左眼',right:'右眼',mouth:'嘴型',amount:'开合',close:'闭合',mid:'微张',wide:'张开',mouthSet:'嘴型预设',
 l:'左眼睁开程度',r:'右眼睁开程度',m:'嘴巴张开程度',sideL:'角色左眼在画面右侧',sideR:'角色右眼在画面左侧',
 closeL:'闭左眼',closeR:'闭右眼',openL:'睁左眼',openR:'睁右眼',openM:'张嘴',closeM:'闭嘴',
 save:'收藏组合',saved:'已收藏',favorites:'我的收藏',local:'仅存于本机',session:'仅当前页面',
 added:'已收藏，可在「预设」中切换',removed:'已取消收藏',empty:'点「收藏组合」把当前表情存到这里。',remove:'移除收藏',
 copy:'复制链接',copied:'已复制当前组合的链接',linkTitle:'组合链接',dismiss:'关闭',online:'复制在线版组合链接',
 reset:'复位',resetHint:'复位至微笑 (9)',auto:'自动演示',pause:'停止演示',blink:'眨眼',talk:'说话',noBlink:'双眼已闭，睁开一只即可眨眼',
 playBlink:'眨眼一次，闭合的眼睛保持不动 (B)',playTalk:'播放无声口型 (T)',stopBlink:'停止眨眼 (B)',stopTalk:'停止说话 (T)',
 view:'全图',face:'特写',fullHint:'查看全图 (F)',faceHint:'放大脸部 (F)',light:'切换浅色',dark:'切换深色',
 zen:'隐藏界面 (H)',show:'显示界面 (H)',language:'Switch to English',load:'正在载入表情…',retry:'重新载入',retryMotion:'精细动作未载入 · 点此重试',error:'载入失败，请重新载入',mix:'混合',other:'神态',
 names:['微笑','开口','闭眼微笑','闭眼欢笑','闭左眼','闭左眼开口','闭右眼','闭右眼开口','困倦','无奈'],
 moodNames:['微笑','困倦','无奈'],pair:['微笑','开口','微笑','欢笑','闭嘴','开口','闭嘴','开口','困倦','无奈'],
 detail:'眉形、眼神和唇形可分别取自三种神态',resetGroups:'以当前眼神统一眉形和唇形',edit:'调节',tutorial:'直接点角色的眼睛和嘴巴也能切换开合'
},en:{
 title:'Kurusu · Expressions',alt:'Kurusu',stage:'Character preview',panel:'Expression controls',dock:'Animation and view',
 library:'Presets',libraryTitle:'Presets',back:'Customize',mood:'Expression',unison:'Link styles',split:'Mix styles',styles:'Overall expression',
 brow:'Brows',gaze:'Eyes',lips:'Lips',eyes:'Eyes',sides:'Her left is on your right',eyeSet:'Eye positions',open:'Open',winkL:'Wink L',winkR:'Wink R',shut:'Closed',
 left:'Left',right:'Right',mouth:'Mouth',amount:'Open',close:'Closed',mid:'Parted',wide:'Open',mouthSet:'Mouth positions',
 l:'Left eye opening',r:'Right eye opening',m:'Mouth opening',sideL:'Her left eye is on screen right',sideR:'Her right eye is on screen left',
 closeL:'Close left eye',closeR:'Close right eye',openL:'Open left eye',openR:'Open right eye',openM:'Open mouth',closeM:'Close mouth',
 save:'Save pose',saved:'Saved',favorites:'Saved poses',local:'On this device',session:'This tab only',
 added:'Saved to Presets',removed:'Pose removed',empty:'Choose “Save pose” to keep it here.',remove:'Remove pose',
 copy:'Copy link',copied:'Pose link copied',linkTitle:'Pose link',dismiss:'Close',online:'Copy link to this pose online',
 reset:'Reset',resetHint:'Reset to Smile (9)',auto:'Auto play',pause:'Stop',blink:'Blink',talk:'Talk',noBlink:'Both eyes are shut. Open an eye to blink.',
 playBlink:'Blink open eyes only (B)',playTalk:'Play silent speech (T)',stopBlink:'Stop blink (B)',stopTalk:'Stop speech (T)',
 view:'Full',face:'Face',fullHint:'View full artwork (F)',faceHint:'Face close-up (F)',light:'Light background',dark:'Dark background',
 zen:'Hide controls (H)',show:'Show controls (H)',language:'切换中文',load:'Loading expressions…',retry:'Reload',retryMotion:'Missing motion samples · Retry',error:'Could not load the player. Please reload.',mix:'Mixed',other:'Style',
 names:['Smile','Open mouth','Eyes closed','Laugh','Wink L','Wink L + talk','Wink R','Wink R + talk','Sleepy','Resigned'],
 moodNames:['Smile','Sleepy','Resigned'],pair:['Smile','Open','Smile','Laugh','Closed','Open','Closed','Open','Sleepy','Resigned'],
 detail:'Pick a different style for brows, eyes and lips',resetGroups:'Match brows and lips to the selected eye style',edit:'Adjust',tutorial:'Try tapping her eyes and mouth to open or close them'
}}
const shapes={
 grid:'<rect x="3" y="3" width="7" height="7" rx="1.6"/><rect x="14" y="3" width="7" height="7" rx="1.6"/><rect x="3" y="14" width="7" height="7" rx="1.6"/><rect x="14" y="14" width="7" height="7" rx="1.6"/>',
 eye:'<path d="M2 12Q12-3 22 12Q12 27 2 12Z"/><circle cx="12" cy="12" r="3.5"/>',
 hide:'<path d="M3 3L21 21M9 5a11 11 0 0 1 13 7l-3 4M5 7l-3 5q5 10 15 6m-8-8a4 4 0 0 0 5 5"/>',
 blink:'<path d="M2 9q10 13 20 0M6 13l-2 3m8-1v4m6-6 2 3"/>',
 lips:'<path d="M2 12Q5 11 9 9q2 0 3 1 1-1 3-1 3 1 7 3Q12 24 2 12Zm1 0q9 2 18 0"/>',
 split:'<path d="M9 4H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h3m6 0h3a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2h-3M12 3v3m0 4v4m0 4v3"/>',
 adjust:'<path d="M3 6h6m4 0h8M3 12h10m4 0h4M3 18h3m4 0h11"/><circle cx="11" cy="6" r="2"/><circle cx="15" cy="12" r="2"/><circle cx="8" cy="18" r="2"/>',
 reset:'<path d="M3 4v6h6M3 10a9 9 0 1 1 1 7"/>',
 heart:'<path d="M12 21C9 18 2 14 2 8.5A5.5 5.5 0 0 1 12 5a5.5 5.5 0 0 1 10 3.5C22 14 15 18 12 21Z"/>',
 link:'<path d="M10 13.5a5 5 0 0 0 7 0l3.5-3.6a5 5 0 0 0-7-7L11 5.5M14 10.5a5 5 0 0 0-7 0l-3.5 3.6a5 5 0 0 0 7 7l2.5-2.6"/>',
 play:'<path d="M6 4q0-2 2-1l13 8q1 1 0 2L8 21q-2 1-2-1Z"/>',stop:'<rect x="5" y="5" width="14" height="14" rx="2"/>',
 sound:'<path d="M3 10v4m4.5-8v12M12 2v20m4.5-15v10m4.5-8v6"/>',
 expand:'<path d="M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5"/>',shrink:'<path d="M4 9h5V4m6 0v5h5m0 6h-5v5m-6 0v-5H4"/>',
 sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1"/>',
 moon:'<path d="M20.5 14A9 9 0 1 1 10 3.5 7.5 7.5 0 0 0 20.5 14Z"/>',x:'<path d="M6 6l12 12M6 18 18 6"/>'
}
const openEye='<ellipse cx="7.5" cy="8" rx="2.1" ry="4.4" fill="currentColor" stroke="none"/>'
const closedEye='<path d="M1.8 7q5.7 6.9 11.4 0" stroke-width="2"/>'
for(const [name,a,b] of [['open',1,1],['winkL',1,0],['winkR',0,1],['shut',0,0]]) {
  shapes[name]=(a?openEye:closedEye)+'<g transform="translate(18 0)">'+(b?openEye:closedEye)+'</g>'
}
const icon=(el,k)=>{
  if(el.dataset.drawn===k) return
  el.dataset.drawn=k
  const view=['open','winkL','winkR','shut'].includes(k)?'0 0 33 16':'0 0 24 24'
  el.innerHTML='<svg aria-hidden="true" viewBox="'+view+'">'+shapes[k]+'</svg>'
}
all('[data-icon]').forEach(el=>icon(el,el.dataset.icon))

let t=lang.zh,ready=false,p=Kurusu.pose(),split=false,showList=false,zen=false,full=false,light=false
let data,art=[],last=[],timer=0
const bookmarkKey='kurusu-r03-favorites-v1'
let saved=[],local=true
const lastOpen={l:100,r:100,m:100}
const auto={active:false,step:0,started:0}
let anim=0,blend=null,blink=null,talk=null,delay=0
const blinking=()=>blink!==null
const talking=()=>talk!==null
const active=()=>blinking()||talking()||blend||auto.active
const button=(title,action)=>{
  const b=document.createElement('button')
  b.type='button';b.textContent=title;b.addEventListener('click',action)
  return b
}
const groupLabels=['brow','eyes','lips']
function language(isEnglish) {
  t=isEnglish?lang.en:lang.zh
  document.documentElement.lang=isEnglish?'en':'zh-CN'
  document.title=t.title+' | Expression'
  all('[data-i18n]').forEach(el=>text(el,t[el.dataset.i18n]))
  for(const [sel,key] of [['#stage','stage'],['#panel','panel'],['#styles','styles'],['#looks','eyeSet'],['.lips','mouthSet'],['#dock','dock'],['#share button','dismiss'],['#share input','linkTitle']]) label($(sel),t[key])
  $('#base').alt=t.alt
  text($('#lang'),isEnglish?'中':'EN');$('#lang').lang=isEnglish?'zh-CN':'en'
  hint($('#lang'),t.language);hint($('#copy'),offline?t.online:t.copy);hint($('#reset'),t.resetHint)
  for(const k of ['l','r','m']) label($('#'+k),t[k])
  text($('#load-text'),t.load);text($('#retry'),t.retry)
  $('#feedback').classList.remove('show')
  makeButtons()
  if(ready) {renderFavorites();sync()}
}
function notify(s){
  clearTimeout(timer)
  text($('#feedback'),s);$('#feedback').classList.add('show')
  timer=setTimeout(()=>$('#feedback').classList.remove('show'),2100)
}
function drawTiles(target,ids) {
  // R03 uses a 1024 px expression window in a 4096 px design grid.
  // The transparent, static illustration is a separate 3072 px export.
  for(const j of [1,0,3,2]){
    const id=ids[j], [x,y]=data.tiles[id]
    target.drawImage(art[id],x,y)
  }
}
function paint(ids) {
  if(ids.every((v,j)=>v===last[j]))return
  ctx.clearRect(0,0,1024,1024)
  drawTiles(ctx,ids)
  last=ids
}
const mini=document.createElement('canvas')
mini.width=mini.height=1024
const miniCtx=mini.getContext('2d')
function portrait(target,state,eyesOnly) {
  // Use the same artwork and coordinates for UI swatches and the live view.
  const c=target.getContext('2d')
  miniCtx.clearRect(0,0,1024,1024)
  miniCtx.drawImage($('#base'),915,457.5,768,768,0,0,1024,1024)
  drawTiles(miniCtx,Kurusu.frame(data,state))
  c.save()
  c.translate(target.width/2,target.height/2)
  const s=target.width/(eyesOnly?1010:1240)
  c.scale(s,s)
  if(eyesOnly) c.rotate(-.482)
  c.imageSmoothingQuality='high'
  c.drawImage(mini,-554,eyesOnly?-495:-538)
  c.restore()
}
function makeButtons(){
  const styles=$('#styles'),individual=$('#individual'),grid=$('#grid')
  styles.replaceChildren();individual.replaceChildren();grid.replaceChildren()
  t.moodNames.forEach((name,i)=>{
    const b=button(name,()=>change({...p,...Kurusu.shape(i)},'style'))
    b.dataset.mood=i
    const canvas=document.createElement('canvas');canvas.width=240;canvas.height=137
    canvas.setAttribute('aria-hidden','true');b.prepend(canvas);styles.append(b)
    if(ready)portrait(canvas,Kurusu.pose(i),true)
  })
  groupLabels.forEach((region,j)=>{
    const row=document.createElement('div'),sp=document.createElement('span'),choices=document.createElement('div')
    row.className='region'
    const n=[t.brow,t.gaze,t.lips][j]
    sp.textContent=n;choices.className='choice';choices.setAttribute('role','group');label(choices,n)
    t.moodNames.forEach((name,i)=>{
      const b=button(name,()=>change({...p,[region]:i},region))
      b.dataset.region=region;b.dataset.mood=i;choices.append(b)
    })
    const select=document.createElement('select')
    select.dataset.pick=region;select.id='pick-'+region;label(select,n)
    t.moodNames.forEach((name,i)=>select.add(new Option(name,String(i))))
    select.addEventListener('change',()=>change({...p,[region]:+select.value},region))
    row.append(sp,choices,select);individual.append(row)
  })
  function cell(s,iconName) {
    const node=document.createElement('span')
    node.textContent=s
    if(iconName){
      node.className='row-head'
      if(iconName!=='other'){
        const i=document.createElement('i')
        i.dataset.icon=iconName;icon(i,iconName);node.prepend(i)
      }
    }
    grid.append(node)
  }
  function preset(i,parent) {
    const k=Kurusu.keys[i]
    const b=button(t.pair[i],()=>loadPose(Kurusu.presets[i]))
    const key=document.createElement('kbd');key.textContent=k;b.prepend(key)
    b.dataset.index=i;hint(b,t.names[i]+' ('+k+')')
    b.setAttribute('aria-keyshortcuts',k);parent.append(b)
  }
  cell(t.eyes);cell(t.closeM);cell(t.openM)
  ;['open','shut','winkL','winkR'].forEach((name,i)=>{cell(t[name],name);preset(i*2,grid);preset(i*2+1,grid)})
  cell(t.other,'other')
  const pair=document.createElement('div');pair.className='extras'
  preset(8,pair);preset(9,pair);grid.append(pair)
}
function readSaved(){
  try{
    const stored=JSON.parse(localStorage.getItem(bookmarkKey)||'[]')
    if(Array.isArray(stored)) saved=[...new Set(stored.filter(key=>typeof key==='string'&&Kurusu.encode(Kurusu.parse(key).p)===key))]
  }catch{local=false}
}
function toggleSaved(key=Kurusu.encode(p)) {
  const add=!saved.includes(key)
  saved=add?[key,...saved]:saved.filter(v=>v!==key)
  try{localStorage.setItem(bookmarkKey,JSON.stringify(saved))}catch{local=false}
  renderFavorites();sync()
  notify((add?t.added:t.removed)+(local?'':' · '+t.session))
}
function describe(state) {
  const k=Kurusu.presetIndex(state)
  if(k>=0)return t.names[k]
  const mood=Kurusu.uniform(state)?t.moodNames[state.eyes]:t.mix
  const eyes=state.l===100&&state.r===100?t.open:!state.r&&!state.l?t.shut:
    !state.l&&state.r===100?t.winkL:!state.r&&state.l===100?t.winkR:t.left+state.l+'% '+t.right+state.r+'%'
  return [mood,eyes,t.mouth+' '+state.m+'%'].join(' · ')
}
function renderFavorites(){
  const holder=$('#saved')
  holder.replaceChildren()
  text($('.saved-heading small'),local?t.local:t.session)
  if(!saved.length){const note=document.createElement('p');note.textContent=t.empty;holder.append(note)}
  saved.forEach(key=>{
    const state=Kurusu.parse(key).p,row=document.createElement('div'),name=describe(state)
    row.className='saved-row'
    const b=button('',()=>loadPose(state)),canvas=document.createElement('canvas'),caption=document.createElement('span')
    b.className='saved-item';b.dataset.pose=key;canvas.width=156;canvas.height=102;portrait(canvas,state,false)
    const props=[t.brow,t.gaze,t.lips].map((k,i)=>k+' '+t.moodNames[state[groupLabels[i]]]).join(' · ')
    caption.textContent=name;hint(b,name+' · '+props)
    b.append(canvas,caption)
    const remove=button('',()=>toggleSaved(key))
    remove.className='circle';hint(remove,t.remove+' · '+name)
    const i=document.createElement('i');i.dataset.icon='x';icon(i,'x');remove.append(i)
    row.append(b,remove);holder.append(row)
  })
}

function sync(){
  const index=Kurusu.presetIndex(p),token=Kurusu.encode(p)
  label($('#stage'),t.stage+' · '+describe(p))
  const mixed=split||!Kurusu.uniform(p)
  $('#editor').hidden=showList;$('#presets').hidden=!showList
  $('#library').setAttribute('aria-expanded',String(showList))
  text($('#library span'),showList?t.edit:t.library)
  icon($('#library i'),showList?'adjust':'grid')
  $('#styles').hidden=mixed;$('#individual').hidden=!mixed
  $('#split').setAttribute('aria-expanded',String(mixed))
  text($('#split span'),mixed?t.unison:t.split)
  hint($('#split'),mixed?t.resetGroups:t.detail)
  icon($('#split i'),mixed?'link':'split')
  all('#styles button').forEach(b=>pressed(b,Kurusu.uniform(p)&&Number(b.dataset.mood)===p.eyes))
  all('[data-pick]').forEach(el=>{el.value=String(p[el.dataset.pick])})
  all('[data-region]').forEach(b=>pressed(b,p[b.dataset.region]===Number(b.dataset.mood)))
  all('[data-index]').forEach(b=>pressed(b,Number(b.dataset.index)===index))
  all('[data-pose]').forEach(b=>pressed(b,b.dataset.pose===token))
  all('[data-lids]').forEach(b=>pressed(b,b.dataset.lids===p.l+','+p.r))
  all('[data-mouth]').forEach(b=>pressed(b,+b.dataset.mouth===p.m))
  for(const key of ['l','r','m']) {
    const amount=$('#'+key), name=$('#toggle-'+key),spot=$('#hit-'+key)
    const current=p[key],k=key.toUpperCase(),side=t['side'+k]
    const title=t[(current?'close':'open')+k]+(side?' · '+side:'')
    amount.value=String(current)
    amount.style.setProperty('--val',current+'%')
    amount.setAttribute('aria-valuetext',current+'%')
    text(amount.nextElementSibling,current+'%')
    hint(name,title);hint(spot,title)
    if(key!=='m') {
      icon(name.querySelector('i'),current?'eye':'blink')
      amount.title=t[key]+' · '+side
    }
  }
  pressed($('#save'),saved.includes(token))
  text($('#save span'),saved.includes(token)?t.saved:t.save)
  hint($('#save'),saved.includes(token)?t.remove:t.save)
  pressed($('#view'),full);text($('#view span'),full?t.face:t.view);hint($('#view'),full?t.faceHint:t.fullHint)
  icon($('#view i'),full?'shrink':'expand')
  pressed($('#theme'),light);hint($('#theme'),light?t.dark:t.light);icon($('#theme i'),light?'moon':'sun')
  pressed($('#zen'),zen);hint($('#zen'),zen?t.show:t.zen);icon($('#zen i'),zen?'hide':'eye')
  syncPlayback()
}
function syncPlayback(){
  const closed=!p.l&&!p.r
  $('#blink').disabled=closed
  pressed($('#auto'),auto.active);pressed($('#blink'),blinking());pressed($('#talk'),talking())
  icon($('#auto i'),auto.active?'stop':'play')
  text($('#auto span'),auto.active?t.pause:t.auto)
  hint($('#auto'),auto.active?t.pause:t.auto)
  hint($('#blink'),closed?t.noBlink:blinking()?t.stopBlink:t.playBlink)
  hint($('#talk'),talking()?t.stopTalk:t.playTalk)
}
function wake(){
  if(!anim && active() && !document.hidden)anim=requestAnimationFrame(tick)
}
function stop(){
  cancelAnimationFrame(anim);anim=0
  blink=talk=blend=null;auto.active=false;clearTimeout(delay)
}
function move(to,now,instant=false){
  const from=p
  p=to
  for(const k of ['l','r','m'])if(p[k])lastOpen[k]=p[k]
  if(!instant&&!motion.matches&&!Kurusu.same(p,from)&&!blinking()&&!talking()){
    const duration=from.eyes===p.eyes?170:315
    blend={from,start:now,duration}
  }else blend=null
  sync();renderAt(now);wake()
}
function renderAt(now) {
  if(blend){
    const t=(now-blend.start)/blend.duration
    if(t<1){paint(Kurusu.transition(data,blend.from,p,t));return}
    blend=null
  }
  paint(Kurusu.frame(data,Kurusu.during(p,blinking()?now-blink:null,talking()?now-talk:null)))
}
function tick(now){
  anim=0
  if(auto.active && now-auto.started>=1820){
    auto.step=(auto.step+1)%Kurusu.presets.length
    auto.started=now
    move(Kurusu.presets[auto.step],now)
  }
  let done=false
  if(blinking()&&now-blink>=Kurusu.blinks[p.eyes].at(-1)[0]){blink=null;done=true}
  if(talking()&&now-talk>=Kurusu.speech(p).at(-1)[0]){talk=null;done=true}
  if(done)syncPlayback()
  renderAt(now);wake()
}
function change(next,channel,instant=false){
  clearTimeout(delay);auto.active=false
  if(['l','r','eyes','style'].includes(channel))blink=null
  if(['m','lips','style'].includes(channel))talk=null
  move(next,performance.now(),instant)
}
function loadPose(next,instant=false) {
  stop()
  split=!Kurusu.uniform(next)
  for(const k of ['l','r','m'])lastOpen[k]=100
  move(next,performance.now(),instant)
}
function toggle(k){
  if(!ready)return
  change({...p,[k]:p[k]?0:lastOpen[k]},k)
}
function play(kind){
  if(!ready)return
  clearTimeout(delay)
  const now=performance.now()
  if(kind==='auto'){
    if(auto.active){stop();syncPlayback();renderAt(now);return}
    stop();const i=Kurusu.presetIndex(p)
    auto.step=i<0?0:i;auto.started=now;auto.active=true
    if(i<0)move(Kurusu.presets[0],now)
  }else{
    if(kind==='blink'&&!p.l&&!p.r){notify(t.noBlink);return}
    auto.active=false;blend=null
    if(kind==='blink')blink=blinking()?null:now
    if(kind==='talk')talk=talking()?null:now
  }
  syncPlayback();renderAt(now);wake()
}
function panel(open){
  showList=open;sync();$('#panel').scrollTop=0
}
function reset(){
  loadPose(Kurusu.presets[0],true)
  if(showList)panel(false)
  $('#panel').scrollTop=0
  $('#feedback').classList.remove('show')
}
function setZen(next){
  zen=next
  body.classList.toggle('zen',zen)
  for(const id of ['panel','dock','lang','library'])$('#'+id).inert=zen
  if(zen)$('#feedback').classList.remove('show')
  sync()
}
function setView(){
  const el=$('.art'),before=el.getBoundingClientRect()
  full=!full;body.classList.toggle('full',full)
  if(!motion.matches&&el.animate){
    for(const a of el.getAnimations())a.cancel()
    const after=el.getBoundingClientRect()
    // Art and every eye/mouth hit area move together.
    const origin=getComputedStyle(el).transformOrigin.split(' ').map(parseFloat)
    const ratio=before.width/after.width
    const dx=before.x-after.x+origin[0]*(ratio-1), dy=before.y-after.y+origin[1]*(ratio-1)
    el.animate([{transform:'translate('+dx+'px,'+dy+'px) '+getComputedStyle(el).transform+' scale('+ratio+')'},{transform:getComputedStyle(el).transform}],{duration:405,easing:'cubic-bezier(.22,1,.36,1)'})
  }
  sync()
}
function resolveRoute(){
  const {p:next,action}=Kurusu.parse(location.hash)
  loadPose(next,true)
  if(action&&!motion.matches)delay=setTimeout(()=>play(action),210)
}
function switchLanguage(){
  language(!en())
  const url=new URL(location.href)
  if(en())url.searchParams.set('lang','en');else url.searchParams.delete('lang')
  try{history.replaceState(null,'',url)}catch{/* file: URLs may disallow history changes */}
}
async function copyPose(){
  const url=new URL(offline?'https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/':location.href)
  url.search='';if(en())url.searchParams.set('lang','en')
  url.hash=Kurusu.encode(p)
  try{
    await navigator.clipboard.writeText(url.href)
    notify(t.copied)
  }catch{
    const box=$('#share input');box.value=url.href;$('#share').showModal();box.focus();box.select()
  }
}
on('retry',()=>location.reload())
on('lang',switchLanguage)
on('theme',()=>{light=!light;body.classList.toggle('light',light);$('meta[name=theme-color]').content=light?'#eff4f4':'#111419';sync()})
on('view',setView)
on('zen',()=>setZen(!zen))
on('library',()=>panel(!showList))
on('back',()=>panel(false))
on('split',()=>{
  split=!(split||!Kurusu.uniform(p))
  if(!split&&!Kurusu.uniform(p))change({...p,...Kurusu.shape(p.eyes)},'style')
  else sync()
})
on('reset',reset)
on('save',()=>toggleSaved())
on('copy',copyPose)
for(const key of ['blink','talk','auto'])on(key,()=>play(key))
for(const k of ['l','r','m']){
  on('toggle-'+k,()=>toggle(k))
  on('hit-'+k,()=>toggle(k))
  $('#'+k).addEventListener('input',e=>change({...p,[k]:+e.target.value},k,true))
}
all('[data-lids]').forEach(b=>b.addEventListener('click',()=>{
  const [l,r]=b.dataset.lids.split(',').map(Number)
  change({...p,l,r},'eyes')
}))
all('[data-mouth]').forEach(b=>b.addEventListener('click',()=>change({...p,m:+b.dataset.mouth},'m')))
$('#stage').addEventListener('dblclick',e=>{if(ready&&e.target===$('#stage'))setView()})
document.addEventListener('keydown',e=>{
  if(!ready||e.ctrlKey||e.metaKey||e.isComposing||e.altKey||e.repeat||$('#share').open)return
  const key=e.key.toUpperCase(),i=Kurusu.keys.indexOf(key)
  if(e.target.matches('select')||key===' '&&e.target.matches('button,input'))return
  if(i>=0&&key.length===1)loadPose(Kurusu.presets[i])
  else if(key==='9')reset()
  else if(key==='H')setZen(!zen)
  else if(key==='F')setView()
  else if(key==='P'){if(zen)setZen(false);panel(!showList)}
  else if(key==='T')play('talk')
  else if(key==='B')play('blink')
  else if(key===' ')play('auto')
  else if(key==='ESCAPE'){
    if(zen)setZen(false)
    else if(showList)panel(false)
    else{stop();syncPlayback();renderAt(performance.now())}
  }else return
  e.preventDefault()
})
window.addEventListener('hashchange',()=>{if(ready)resolveRoute()})
document.addEventListener('visibilitychange',()=>{
  if(document.hidden){cancelAnimationFrame(anim);anim=0}
  else if(ready)wake()
})
motion.addEventListener('change',()=>{if(ready&&motion.matches){stop();syncPlayback();renderAt(performance.now())}})

async function decode(src,img=new Image()){
  img.src=src
  await img.decode()
  return img
}
async function loadGroup(manifest,part) {
  const r=await fetch(part?manifest.motion:manifest.pack,{priority:part?'low':'high'})
  if(!r.ok)throw Error('Image pack could not be loaded')
  const bytes=await r.arrayBuffer()
  await Promise.all(manifest.tiles.map(async([x,y,at,length,group],id)=>{
    if(group!==part)return
    if(at+length>bytes.byteLength)throw Error('Incomplete image pack')
    const blob=new Blob([new Uint8Array(bytes,at,length)],{type:'image/webp'})
    const url=URL.createObjectURL(blob)
    try{art[id]=await decode(url)}finally{URL.revokeObjectURL(url)}
  }))
}
async function boot(){
  language(new URLSearchParams(location.search).get('lang')==='en')
  readSaved()
  const manifest=JSON.parse($('#samples').textContent)
  const base=decode(manifest.base,$('#base'))
  if(offline) {
    await Promise.all([base,...manifest.tiles.map(async([x,y,src],id)=>{art[id]=await decode(src)})])
    data=manifest
  }else{
    await Promise.all([base,loadGroup(manifest,0)])
    // The small pack is usable by itself. Fill the gaps when all 31 positions arrive.
    const lookups=manifest.lookups.map(row=>row.map(list=>list.map((v,i)=>list[Math.round(i/5)*5])))
    data={...manifest,lookups,tweens:{}}
  }
  ready=true
  all('#styles canvas').forEach((target,i)=>portrait(target,Kurusu.pose(i),true))
  renderFavorites()
  $('#dock').inert=$('#panel').inert=false
  $('#library').disabled=$('#zen').disabled=false
  resolveRoute()
  body.classList.remove('loading')
  if(offline){body.dataset.ready='true';return}
  async function loadMotion() {
    $('#limited').hidden=true
    body.dataset.ready='preview'
    try{
      await loadGroup(manifest,1)
      data=manifest
      renderAt(performance.now())
      if(saved.length){renderFavorites();sync()}
      body.dataset.ready='true'
    }catch(error){
      console.warn('Extra motion samples unavailable',error)
      body.dataset.ready='limited'
      $('#limited').hidden=false
    }
  }
  on('limited',loadMotion)
  await loadMotion()
}
boot().catch(error=>{
  console.error(error)
  text($('#load-text'),t.error);$('.loader').hidden=true;$('#retry').hidden=false
})
})()
