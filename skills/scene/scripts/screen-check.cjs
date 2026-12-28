'use strict'
// Validate exported screen pages, including repeated seeks, toggles and real
// material motion. The witness rectangles are in the specified output pixels.
const {stage}=require('./browser.cjs'),fs=require('node:fs'),path=require('node:path')
const assert=require('node:assert/strict')
async function run(){
 const [file,out,config]=process.argv.slice(2)
 assert(file&&out&&/\.json$/i.test(out)&&!fs.existsSync(out),'用法 screen-check.cjs screen.html 新报告.json [检查区域.json]')
 const spec=config?JSON.parse(fs.readFileSync(config,'utf8').replace(/^\uFEFF/,'')):{}
 const report=await stage(file,async p=>{
  const report=await p.evaluate(spec=>{
   const A=sceneApp
   if(!A.screen)throw Error('请提供 --screen 放映页')
   A.suspend()
   const P=A.shot.p, W=spec.width||1280,H=Math.round(W*P.canvas[1]/P.canvas[0])
   if(!Number.isInteger(W)||W<128||W>4096||H<1||W*H>16777216)throw Error('检查画幅异常')
   const c=document.createElement('canvas');c.width=W;c.height=H
   const ctx=c.getContext('2d',{willReadFrequently:true})
   const frame=(t,opt)=>{A.renderAt(ctx,t,opt);return ctx.getImageData(0,0,W,H).data}
   const diff=(left,right,box=[0,0,W,H])=>{
    const [x,y,w,h]=box
    if(!box.every(Number.isInteger)||x<0||y<0||w*h<1||x+w>W||y+h>H||w<=0||h<=0)throw Error('采样越界 '+box)
    let peak=0,changed=0,total=0
    for(let j=y;j<y+h;j++)for(let i=x;i<x+w;i++){
     const k=(j*W+i)*4
     const delta=Math.max(Math.abs(left[k]-right[k]),Math.abs(left[k+1]-right[k+1]),Math.abs(left[k+2]-right[k+2]),Math.abs(left[k+3]-right[k+3]))
     peak=Math.max(peak,delta);changed+=Number(delta>0);total+=delta
    }
    return {peak,changed,mean:+(total/(w*h)).toFixed(5)}
   }
   const keys=(spec.phases||[0,.18,.31,.56,.84])
   if(!Array.isArray(keys)||new Set(keys).size<2||keys.length>24||!keys.every(k=>Number.isFinite(k)&&k>=0&&k<1))throw Error('需要不同的循环内采样时刻')
   const subject=P.layers.find(l=>l.performance),hasActor=!!subject, air=!!P.ambience
   const lit=!!subject?.lighting
   const errors=[], env={actor:false},dry={air:false,actor:false}
   let minimum=255,envDelta=0,actorDelta=0,fixedDelta=0
   const base=frame(0,dry),sky=frame(0,env),people=frame(0,{air:false})
   const areas=(spec.areas||[]).map(v=>({...v,peak:0,changed:0}))
   for(const phase of keys){
    const t=phase*P.duration,a=frame(t,env),b=frame(t,dry),c=frame(t,{air:false}),d=frame(t,{gain:{lighting:0}})
    envDelta=Math.max(envDelta,diff(a,sky).changed)
    actorDelta=Math.max(actorDelta,diff(c,people).changed)
    fixedDelta=Math.max(fixedDelta,diff(b,base).peak)
    for(const zone of areas){
     let stats
     if(zone.test==='protected')stats=diff(c,d,zone.rect)
     else if(zone.test==='environment')stats=diff(a,sky,zone.rect)
     else if(zone.test==='performance')stats=diff(c,people,zone.rect)
     else if(zone.test==='track')continue
     else throw Error('未知区域类型 '+zone.test)
     zone.peak=Math.max(zone.peak,stats.peak);zone.changed=Math.max(zone.changed,stats.changed)
    }
   }
   for(const x of [-1,0,1])for(const y of [-1,0,1]){
    const pic=frame(.46*P.duration,{x,y,actor:false})
    for(let i=3;i<pic.length;i+=4)minimum=Math.min(minimum,pic[i])
   }
   const seam=diff(frame(0),frame(P.duration)),repeat=diff(frame(0,env),sky)
   if(air){
    const first=P.ambience.passes[0]
    frame(.33*P.duration,{only:new Set([first.target])})
    if(diff(frame(0,env),sky).peak)errors.push('单独查看图层后残留了上一帧内容')
   }
   const gain=Object.fromEntries((P.ambience?.passes||[]).map(q=>[q.type,0]))
   if(lit)gain.lighting=0
   for(const zone of areas.filter(z=>z.test==='track')){
    if(!Object.hasOwn(gain,zone.track))throw Error('没有此轨道 '+zone.track)
    const only={...env,gain:{...gain,[zone.track]:1}}
    const start=frame(0,only)
    for(const k of keys){
     const stats=diff(frame(k*P.duration,only),start,zone.rect)
     zone.peak=Math.max(zone.peak,stats.peak);zone.changed=Math.max(zone.changed,stats.changed)
    }
   }
   let receiver
   if(lit){
    const only=new Set([subject.id]),idx=P.layers.indexOf(subject)
    const foreground=new Set(P.layers.slice(idx+1).map(v=>v.id))
    const through=new Set(P.layers.slice(0,idx+1).map(v=>v.id))
    const isolate={only,freezeActor:true},first=frame(0,isolate)
    const measured={alphaPeak:0,lightLeak:0,frontLeak:0,rearLeak:0,affected:0,occluded:0,partial:0,temporal:0,driverPeak:0,bypass:0,checks:0}
    // Read fully opaque material. Unpremultiplication of transparent edge
    // pixels can magnify a one-code-value difference into 255.
    const inner=(a,b)=>{
      let peak=0
      for(let j=0;j<a.length;j+=4)if(a[j+3]===255&&b[j+3]===255)
       peak=Math.max(peak,Math.abs(a[j]-b[j]),Math.abs(a[j+1]-b[j+1]),Math.abs(a[j+2]-b[j+2]))
      return peak
    }
    const driver=subject.lighting.driver
    for(const phase of keys){
      const t=phase*P.duration
      const fixed=frame(t,isolate)
      measured.temporal=Math.max(measured.temporal,inner(fixed,first))
      if(driver)measured.driverPeak=Math.max(measured.driverPeak,inner(fixed,frame(t,{...isolate,gain:{[driver.type]:0}})))
    }
    for(const [i,phase] of [...keys,...keys.slice(0,2)].entries()){
      const t=phase*P.duration
      const at=i<keys.length?{}:{x:i===keys.length?-1:1,y:i===keys.length?1:-1}
      const a=frame(t,{...at,only}),b=frame(t,{...at,only,gain:{lighting:0}})
      const rawOnly=frame(t,{...at,only,air:false})
      measured.bypass=Math.max(measured.bypass,diff(rawOnly,b).peak)
      const on=frame(t,at),off=frame(t,{...at,gain:{lighting:0}})
      const rear=frame(t,{...at,only:through}),front=foreground.size?frame(t,{...at,only:foreground}):null
      let occluded=0,partial=0,affected=0
      for(let j=0;j<a.length;j+=4){
        const mat=a[j+3],cover=front?.[j+3]??0
        measured.alphaPeak=Math.max(measured.alphaPeak,Math.abs(mat-b[j+3]))
        if(mat>0&&mat<255)partial++
        if(mat>0&&cover>0)occluded++
        if(a[j]!==b[j]||a[j+1]!==b[j+1]||a[j+2]!==b[j+2])affected++
        for(let q=j;q<j+3;q++){
          if(!mat)measured.lightLeak=Math.max(measured.lightLeak,Math.abs(on[q]-off[q]))
          if(cover===255)measured.frontLeak=Math.max(measured.frontLeak,Math.abs(on[q]-front[q]))
          if(mat===255)measured.rearLeak=Math.max(measured.rearLeak,Math.abs(rear[q]-a[q]))
        }
      }
      measured.checks++
      measured.occluded=Math.max(measured.occluded,occluded)
      measured.partial=Math.max(measured.partial,partial)
      measured.affected=Math.max(measured.affected,affected)
    }
    if(measured.alphaPeak||measured.bypass)errors.push('人物受光改变透明边缘或关闭后未恢复回放')
    if(measured.lightLeak>1||measured.frontLeak>1||measured.rearLeak>1)errors.push('人物受光越界或遮挡顺序异常')
    if(subject.lighting.tone[1]&&!measured.affected)errors.push('受光配置打开但人物没有色差')
    if(driver?.strength&&(!measured.driverPeak||!measured.temporal))errors.push('冻结人物后未观察到连续受光变化')
    if(spec.requireOverlap&&!measured.occluded)errors.push('未采样到前景与人物交叠')
    receiver={...measured,occlusion:subject.occlusion??{},driver:driver?.target,driverType:driver?.type}
   }else if(spec.requireLighting||spec.requireOverlap)errors.push('指定检查受光或遮挡但没有可用的受光配置')
   const zero=diff(frame(0,{gain}),people)
   if(zero.peak)errors.push('把环境调到零后未恢复原画')
   if((!hasActor||subject.performance.loop)&&seam.peak>0)errors.push('首尾不同')
   if(minimum<255)errors.push('移动露底')
   if(fixedDelta||repeat.peak)errors.push('同一时刻或关特效后重放不一致')
   if(air&&!envDelta)errors.push('环境开着，取样未见环境变化')
   if(hasActor&&!actorDelta)errors.push('人物回放在采样时刻没有变化')
   for(const z of areas)if(z.test==='protected'?z.peak>(z.tolerance||0):z.changed<(z.minimum||1))errors.push('复核 '+z.name)
   let showcase
   if(A.sampleDeck){
     const t=.37*P.duration, at={x:.51,y:-.38},src=frame(t,at)
     const cards=A.sampleDeck(t,W,at)
     const test=Scenery.board(W,H)
     for(const cell of cards)test.drawImage(cell,0,0)
     const delta=diff(src,test.getImageData(0,0,W,H).data)
     // Stacking premultiplied 8-bit plates can introduce rounding error.
     if(delta.peak>cards.length+1||delta.mean>.55)errors.push('分组重合与原镜头不符')
     showcase={groups:cards.length,reassembled:delta}
   }
   return {id:P.id,size:[W,H],phase:keys,minimum,envDelta,actorDelta,fixedDelta,seam,repeat,zero,areas,showcase,receiver,errors}
  },spec)
  for(const id of ['actor','air','depth','separate']){
   const btn=p.locator('#'+id)
   if(!await btn.isVisible())continue
   const was=await btn.getAttribute('aria-pressed')
   await btn.click();assert.notEqual(await btn.getAttribute('aria-pressed'),was)
   await btn.click();assert.equal(await btn.getAttribute('aria-pressed'),was)
  }
  if(report.showcase){
   const click=id=>p.locator('#'+id).click()
   await click('separate')
   await p.locator('#spread').fill('42')
   assert.equal(await p.evaluate(()=>sceneApp.gallery.u),.42)
   const items=p.locator('#picks button')
   assert.equal(await items.count(),report.showcase.groups+2)
   for(let n=1;n<await items.count();n++){
     await items.nth(n).click()
     assert.equal(await p.evaluate(()=>sceneApp.gallery.selection),n-1)
   }
   await p.keyboard.press('Escape')
   assert.equal(await p.evaluate(()=>sceneApp.gallery.selection),-1)
   await p.keyboard.press('Escape')
   assert(await p.locator('#table').isHidden())
   await click('enter');assert(await p.evaluate(()=>sceneApp.gallery.full))
   await p.keyboard.press('Escape');assert(!await p.evaluate(()=>sceneApp.gallery.full))
  }
  await p.locator('#lang').click()
  assert.equal(await p.locator('html').getAttribute('lang'),'en')
  await p.locator('#lang').click()
  if(!await p.locator('#mix').isVisible())await p.locator('#adjust').click()
  const sliders=await p.locator('#ranges input').all()
  for(const s of sliders){
   if(await s.isDisabled()&&await s.getAttribute('id')==='gain-lighting')await p.locator('#actor').click()
   await s.fill('37')
   const key=(await s.getAttribute('id')).slice(5)
   assert.equal(await p.evaluate(key=>window.sceneApp.state.gain[key],key),.37)
  }
  await p.locator('#reset').click()
  for(const s of sliders)assert.equal(await s.inputValue(),'100')
  await p.locator('#close').click();await p.locator('#hide').click()
  assert(await p.locator('#bringBack').isVisible())
  await p.keyboard.press('Escape');assert(await p.locator('#bringBack').isHidden())
  report.controls=sliders.length
  for(const [width,height] of [[1440,900],[390,844],[320,670],[750,360]]){
   await p.setViewportSize({width,height})
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'窄屏横向溢出')
   assert(await p.evaluate(()=>[...document.querySelectorAll('footer button:not([hidden]),nav button:not([hidden])')].every(b=>{
     const r=b.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth+1&&r.bottom<=innerHeight+1&&r.top>=0
   })),'操作栏超出视口')
  }
  return report
 })
 fs.mkdirSync(path.dirname(out),{recursive:true})
 fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n',{flag:'wx'})
 assert.equal(report.errors.length,0,report.errors.join('，'))
 console.log(report.id,report.size.join('×'),'环境变化像素',report.envDelta,'人物变化像素',report.actorDelta,'最低 alpha',report.minimum)
}
run().catch(e=>{console.error(e.message);process.exitCode=1})
