'use strict'
// Runs in the reader tab. One route is chosen at export, never on another service.
module.exports=async function setupStory({width,route,portrait=false}){
 const A=window.sceneApp,S=window.Scenery
 if(!A.story)throw Error('story 需要 --story 生成的试读页')
 A.suspend()
 const {cover,kicker,ending,cues}=A.story,shots=A.shots
 const [W,H]=shots[0].canvas,h=Math.max(2,2*Math.round(width*(portrait?16/9:H/W)/2)),ratio=width/h
 if(!portrait&&(ratio<1.25||ratio>2.4))throw Error('带字幕的试读短片采用横画幅')
 const path=[],index=Object.fromEntries(cues.map((c,i)=>[c.id,i]))
 const order=route?route.split(',').map(Number):[]
 let t=0,k=0,pick=0
 function add(q,seconds){
  const n=shots.findIndex(p=>p.id===q.scene)
  if(n===-1)throw Error('镜头不存在')
  const last=path.at(-1),p=shots[n],actor=p.layers.find(l=>l.effect==='actor')
  const vis=Object.create(null)
  for(const id of q.hide||[])vis[id]=false
  for(const id of q.show||[])vis[id]=true
  if(actor)vis[actor.id]=!!q.actor
  const target=q.camera||[0,0,0]
  const same=last&&(last.n===n||p.track&&p.track===shots[last.n].track)
  const start=same?last.target:target
  path.push({cue:q,n,start,target,t,seconds,actor,vis})
  t+=seconds
 }
 add({scene:cover,title:true},4.1)
 while(k<cues.length){
  const u=cues[k]
  add(u,Math.max(u.seconds||5,Array.from(u.text).length/14+1.7))
  if(u.choices){
   const answer=(order[pick++]??1)-1
   if(!u.choices[answer])throw Error('这个段落没有所选的分支 '+u.id)
   k=index[u.choices[answer].goto]
  }else k=u.next===undefined?k+1:u.next===null?cues.length:index[u.next]
 }
 if(order.length>pick)throw Error('分支序号多于选项段数')
 const tail=path.at(-1)
 add({scene:tail.cue.scene,end:true,camera:tail.target},3.75)
 const duration=t
 const board=S.board(width,h),mix=S.board(width,h)
 const serif='"Noto Serif SC","Source Han Serif SC","STSong","SimSun",serif'
 const fade=(start,end,x)=>S.ramp(start,end,x)
 function tint(c,left,right,from,to,power=1){
  const g=c.createLinearGradient(...from,...to)
  g.addColorStop(0,left);g.addColorStop(1,right)
  c.save();c.globalAlpha*=power;c.fillStyle=g;c.fillRect(0,0,width,h);c.restore()
 }
 async function render(c,q,clock,delta){
  const shot=await A.getShot(q.n),p=shot.p,phase=clock%p.duration
  const f=fade(-.58,1.85,delta),a=phase*2*Math.PI/p.duration
  const [x,y,z]=q.target.map((v,j)=>q.start[j]*(1-f)+v*f)
  const actor=q.actor,say=q.cue.actor&&actor?.name===q.cue.speaker
  const talk=say?fade(.19,.46,delta)*(1-fade(Math.max(1.32,Array.from(q.cue.text).length/10.6),Math.max(1.55,Array.from(q.cue.text).length/10.6+.27),delta)):0
  let frameX
  if(portrait){
   const focus=q.cue.actor?(actor?.rig?.eye?.[0]??p.actor?.[0]??.5):p.focus?.[0]??.5
   const [start,end]=q.cue.portrait||[focus,focus]
   frameX=start+fade(-.5,q.seconds,delta)*(end-start)
  }
  shot.render(c,{frameX,vis:q.vis,x:x+.32*Math.sin(a),y:y+.18*Math.sin(a*2),push:z+.011*(1-Math.cos(a)),t:phase,talk,boardMode:'ink'})
 }
 function title(c,q,time){
  const end=q.cue.end
  const v=fade(.1,1,time)*(1-fade(q.seconds-.86,q.seconds-.07,time))
  c.save();c.globalAlpha=v
  tint(c,'rgba(4,19,31,.77)','rgba(4,19,31,0)',[0,h],[0,h*.27])
  tint(c,'rgba(6,33,48,.33)','rgba(5,29,48,0)',[0,h],[width*.7,h])
  const x=width*.088,y=h*((portrait?.71:.736)+.023*(1-fade(0,2.45,time)))
  const scale=portrait?width/930:h/1080
  c.save();c.translate(x,y);c.scale(scale,scale)
  c.shadowColor='#031f3299';c.shadowBlur=h*.018
  c.strokeStyle=c.fillStyle='#ffe0a0';c.lineWidth=2.4
  c.beginPath();c.moveTo(6,-152);c.quadraticCurveTo(26,-166,58,-152);c.bezierCurveTo(90,-137,102,-166,141,-152);c.moveTo(24,-143);c.quadraticCurveTo(35,-149,56,-143);c.stroke()
  c.beginPath();c.arc(134,-168,7.6,0,Math.PI*2);c.fill()
  c.font='500 130px '+serif;c.letterSpacing='16px';c.fillStyle='#fffef4'
  c.fillText(end?ending||'终':document.title,0,0,portrait?770:ratio*870)
  c.font='500 26px '+serif;c.letterSpacing='7px';c.fillStyle='#fff2cf'
  c.fillText(end?document.title:kicker||'',8,67,portrait?760:ratio*860)
  c.restore();c.restore()
 }
 function dialogue(c,q,s){
  const u=q.cue,g=fade(.09,.39,s)*(1-fade(q.seconds-.97,q.seconds-.68,s))
  if(g<.001)return
  c.save();c.globalAlpha=g
  const top=u.captionPosition==='top'
  tint(c,'rgba(3,17,32,.88)','rgba(5,20,39,0)',[0,top?0:h],[0,h*(top?.37:.66)])
  const x=(portrait?.084:.092)*width,y=top?.157*h:(portrait?.807:.865)*h,copy=Array.from(u.text)
  const size=portrait?Math.min(width*.049,width*.78/(Math.ceil(copy.length/3)*1.08)):Math.min(h*.036,width*.0198,width*.795/(Math.ceil(copy.length/2)*1.08))
  c.font='500 '+size+'px '+serif;c.letterSpacing=size*.045+'px'
  const limit=.817*width
  const rows=[]
  let rest=copy
  while(rest.length){
   const total=c.measureText(rest.join('')).width
   if(total<=limit){rows.push(rest.join(''));break}
   const lines=Math.ceil(total/limit),mid=total/lines
   let best=1,score=Infinity
   for(let i=1;i<rest.length;i++){
    const w=c.measureText(rest.slice(0,i).join('')).width
    if(w>limit)break
    if(c.measureText(rest.slice(i).join('')).width>limit*(lines-1))continue
    const splitCost=/[，。！？、：…；”」）]/.test(rest[i])||/[“「（]/.test(rest[i-1])?50:0
    const cost=Math.abs(w-mid)/size+splitCost-(/[，。！？、：…；”」）]/.test(rest[i-1])?5:0)
    if(cost<score){score=cost;best=i}
   }
   rows.push(rest.slice(0,best).join(''));rest=rest.slice(best)
  }
  const count=Math.min(copy.length,Math.floor(Math.max(0,s-.18)*17.2))
  c.shadowColor='#041629ee';c.shadowBlur=h*.007;c.shadowOffsetY=1
  if(u.speaker){
   c.fillStyle='#ffe2a0';c.font='600 '+h*(portrait?.021:.028)+'px '+serif
   c.fillText(u.speaker,x,y-(portrait?.041:.053)*h)
   const line=x+c.measureText(u.speaker).width+h*.017
   c.fillRect(line,y-(portrait?.05:.064)*h,h*.044,Math.max(1,h*.0014))
  }
  c.fillStyle='#fffef4';c.font='500 '+size+'px '+serif
  let done=0
  for(let i=0;i<rows.length&&done<count;i++){
   const row=Array.from(rows[i])
   c.fillText(row.slice(0,count-done).join(''),x,y+size*1.62*i,limit)
   done+=row.length
  }
  c.restore()
 }
 window.frameAt=async clock=>{
  const i=path.findLastIndex(c=>c.t<=clock)
  const q=path[i],delta=clock-q.t,next=path[i+1]
  await render(board,q,clock,delta)
  if(next&&delta>q.seconds-.66){
   const k=fade(q.seconds-.66,q.seconds,delta)
   await render(mix,next,clock,clock-next.t)
   board.save();board.globalAlpha=k;board.drawImage(mix.canvas,0,0);board.restore()
  }
  if(q.cue.title||q.cue.end)title(board,q,delta)
  else dialogue(board,q,delta)
  const dim=1-fade(0,.65,clock)+fade(duration-.96,duration-.02,clock)
  if(dim>0){board.save();board.globalAlpha=dim;board.fillStyle='#091925';board.fillRect(0,0,width,h);board.restore()}
  return board.canvas.toDataURL('image/jpeg',.979).split(',')[1]
 }
 return {duration,w:width,h,route:path.map(e=>e.cue.id).filter(Boolean)}
}
