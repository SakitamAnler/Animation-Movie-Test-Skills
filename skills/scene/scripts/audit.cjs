'use strict'
// Browser regression pass, performed on the shipped file without a web server.
const {stage}=require('./browser.cjs')
const assert=require('node:assert/strict')
const {parseArgs}=require('node:util')
const fs=require('node:fs'),path=require('node:path')
async function main(){
 const {values,positionals:[file,folder]}=parseArgs({allowPositionals:true,options:{browser:{type:'string'}}})
 if(!file||!folder)throw Error('node audit.cjs index.html qa-folder [--browser msedge]')
 const check={shots:[],studies:0,viewports:[],tested:{}}
 fs.mkdirSync(folder,{recursive:true})
 const store=(f,b)=>fs.writeFileSync(path.join(folder,f),b)
 const capture=async(p,f)=>store(f+'.png',Buffer.from(await p.evaluate(()=>document.querySelector('#image').toDataURL().split(',')[1]),'base64'))
 const state=(p)=>p.evaluate(()=>sceneApp.draw())
 await stage(file,async p=>{
  await p.evaluate(()=>sceneApp.pause(true))
  const ids=await p.evaluate(()=>sceneApp.shots.map(s=>s.id))
  for(let i=0;i<ids.length;i++){
   const id=ids[i]
   if(!/^[a-zA-Z0-9_-]+$/.test(id))throw Error("无效的镜头名")
   if(i){await p.locator('#timeline .thumb').nth(i).click();await p.waitForFunction(j=>sceneApp.current===j,i)}
   // Scan corners and entire viewport with NO artificial backdrop to catch holes.
   const result=await p.evaluate(async()=>{
    const A=sceneApp,S=Scenery,shot=A.shot,q=shot.p
    const w=1280,h=Math.round(w*q.canvas[1]/q.canvas[0]),canvas=document.createElement('canvas')
    canvas.width=w;canvas.height=h
    const c=canvas.getContext('2d',{willReadFrequently:true})
    const stats={id:q.id,layers:q.layers.length,groups:new Set(q.layers.map(l=>l.group)).size,
      views:0,holes:0,disabledLinks:0,profile:[],mismatch:[],travel:0}
    const off=Object.fromEntries((q.peel||[]).map(id=>[id,false]))
    for(const vis of (q.peel?.length?[{},off]:[{}])){
     for(const x of [-1,0,1])for(const y of [-1,0,1]){
      shot.render(c,{vis,x,y,t:q.duration*stats.views/9,boardMode:'off'})
      const pix=c.getImageData(0,0,w,h).data
      let n=0
      for(let k=3;k<pix.length;k+=4)if(pix[k]<250)n++
      stats.holes+=n;stats.views++
      if(n)stats.mismatch.push([stats.views,x,y,n])
     }
    }
    const first=shot.render(c,{x:-1,t:0,fx:false})
    const left=c.getImageData(0,0,w,h).data
    shot.render(c,{x:1,t:0,fx:false})
    const right=c.getImageData(0,0,w,h).data
    let amount=0
    for(let k=0;k<left.length;k+=4)amount+=Math.abs(left[k+1]-right[k+1])
    stats.travel=+(amount/(w*h)).toFixed(4)
    for(const l of q.layers){
     for(const parent of [l.parent,...(l.requires||[])].filter(Boolean)){
      const test=shot.render(c,{vis:{[parent]:false,[l.id]:true}})
      if(test.includes(l.id))throw Error('父层隐藏失败 '+l.id)
      if(l.parent===parent){
       for(const v of [0,.41,1]){
        const travel={[S.dial(q.layers.find(m=>m.id===parent),q).id]:v}
        if(Math.abs(S.amplitude(l,q,travel)-v)>1e-6)throw Error('承托层视差未联动 '+l.id)
       }
      }
      if(S.opacity(l,q,{[parent]:0})!==0)throw Error('承托层淡出未联动 '+l.id)
      stats.disabledLinks++
     }
     const solo=shot.render(c,{solo:l.id,fx:false})
     if(solo.length!==1||solo[0]!==l.id)throw Error('单层检查失败 '+l.id)
    }
    stats.supportRestored=0
    for(const l of q.layers){
     for(const k of l.requires||[]){
      const host=q.layers.find(m=>m.id===k)
      if(host.group===l.group||!first.includes(l.id))continue
      const eye=id=>document.querySelector('#tree [data-layer="'+id+'"] .eye')
      const group=[...document.querySelectorAll('#tree [data-group]')].find(m=>m.dataset.group===l.group)
      eye(k).click()
      if(!q.layers.some(m=>m.group===l.group&&S.enable(m,q,A.state.vis))){eye(k).click();continue}
      group.querySelector('.eye').click()
      group.querySelector('.eye').click()
      if(S.enable(host,q,A.state.vis)||S.enable(l,q,A.state.vis))throw Error('切组意外开启外部承托层 '+k)
      eye(k).click()
      if(!S.enable(l,q,A.state.vis))throw Error('遮挡后切组未还原 '+l.id)
      stats.supportRestored++
     }
    }
    stats.profile=first
    return stats
   })
   console.log(id,result.views+' 个视角，透明像素 '+result.holes+'，显隐关系 '+result.disabledLinks)
   check.shots.push(result)
   assert.equal(result.holes,0,JSON.stringify(result.mismatch))
   assert.equal(await p.locator('#tree .leaf').count(),result.layers)
   assert.equal(await p.locator('#tree .group').count(),result.groups)
   result.probes=[]
   const cases=await p.evaluate(()=>sceneApp.shot.p.probes||[])
   for(const test of cases){
    const probe=await p.evaluate(({hide,keep=[],absent=[]})=>{
     const shot=sceneApp.shot,w=1280,h=Math.round(w*shot.p.canvas[1]/shot.p.canvas[0])
     const c=Scenery.board(w,h)
     const vis=Object.fromEntries(hide.map(k=>[k,false]))
     let minimum=255,views=0
     for(let x of [-1,1,0])for(let y of [-1,1,0]){
      const live=shot.render(c,{vis,x,y,boardMode:'off',fx:false})
      if(keep.some(k=>!live.includes(k))||[...hide,...absent].some(k=>live.includes(k)))throw Error('关联状态与预期不符 '+hide)
      const a=c.getImageData(0,0,w,h).data
      for(let j=3;j<a.length;j+=4)minimum=Math.min(minimum,a[j])
      views++
     }
     return {minimum,views,png:c.canvas.toDataURL().split(',')[1]}
    },test)
    if(!/^[a-zA-Z0-9_-]+$/.test(id+test.id))throw Error('不支持的截图文件名')
    store(id+'-check-'+test.id+'.png',Buffer.from(probe.png,'base64'))
    delete probe.png;assert(probe.minimum>=250,'指定关层场景露底')
    result.probes.push({...test,...probe})
   }
   const before=await state(p)
   if(await p.locator('#compare').isVisible()){
    await p.locator('#compare').click()
    await p.locator('#divide').focus()
    await p.keyboard.press('Home')
    const left=await p.evaluate(()=>{sceneApp.draw();return [sceneApp.state.divider,document.getElementById('image').toDataURL('image/jpeg',.62).length]})
    await p.keyboard.press('End')
    const right=await p.evaluate(()=>{sceneApp.draw();return [sceneApp.state.divider,document.getElementById('image').toDataURL('image/jpeg',.62).length]})
    assert.equal(left[0],0);assert.equal(right[0],1)
    result.reference={reconstructed:left[1],original:right[1]}
    await p.locator('#divide').evaluate(e=>{e.value='500';e.dispatchEvent(new Event('input'))})
    await p.locator('#frame').screenshot({path:path.join(folder,id+'-reference.png')})
    await p.keyboard.press('Escape')
    assert.equal(await p.evaluate(()=>sceneApp.state.compare),false)
    assert.deepEqual(await state(p),before,'原画退出后应恢复初始图层')
   }
   if(await p.locator('#under').isVisible()){
    await p.locator('#under').click()
    const after=await state(p)
    assert(after.length<before.length,'看补全没有实际移走可见图层')
    await capture(p,id+'-under')
    result.peeled=before.filter(v=>!after.includes(v))
    await p.locator('#under').click()
    assert.deepEqual(await state(p),before,'还原没有恢复原状态')
   }
   if(await p.locator('#caption').isVisible()){
    await p.locator('#caption').click()
    assert(await p.evaluate(()=>sceneApp.state.line&&sceneApp.draw().some(k=>sceneApp.shot.p.layers.find(l=>k===l.id).effect==='actor')))
    await capture(p,id+'-dialogue')
    await p.locator('#person').click()
    assert.equal(await p.evaluate(()=>sceneApp.state.line),false)
    await p.locator('#reset').click()
   }
   const eye=p.locator('.leaf:visible .eye').first(),button=p.locator('.leaf:visible .entry').first()
   const prior=await eye.getAttribute('aria-pressed')
   await eye.click();assert.notEqual(await eye.getAttribute('aria-pressed'),prior)
   await eye.click();assert.equal(await eye.getAttribute('aria-pressed'),prior)
   const fold=p.locator('.group .entry').first()
   await fold.click();assert.equal(await fold.getAttribute('aria-expanded'),'false')
   await fold.click();assert.equal(await fold.getAttribute('aria-expanded'),'true')
   const group=p.locator('.group .eye').first()
   await group.click();await group.click()
   await button.dblclick();assert.equal((await state(p)).length,1)
   await p.locator('#back').click();assert.equal(await p.evaluate(()=>sceneApp.state.background),1)
   await p.locator('#only').click();assert.equal(await p.evaluate(()=>sceneApp.state.solo),'')
   for(const [id,key] of [['depth','travel'],['opacity','alpha']]){
    await p.locator('#'+id).focus();await p.keyboard.press('Home')
    assert.equal(await p.evaluate(k=>{const a=sceneApp,s=a.state,l=a.shot.p.layers.find(v=>v.id===s.selected)
     return s[k][k==='travel'?Scenery.dial(l,a.shot.p).id:l.id]},key),0)
    await p.keyboard.press('End')
   }
   await p.locator('#reset').click()
   assert.deepEqual(await state(p),before)
   await p.locator('[data-mode=split]').click()
   await p.waitForFunction(()=>document.querySelector('[data-mode=split]').getAttribute('aria-pressed')==='true')
   await p.waitForTimeout(1050)
   await capture(p,id+'-split')
   await p.locator('[data-mode=shot]').click()
   await p.waitForTimeout(880)
  }
  check.tested.groups=check.tested.visibility=check.tested.solo=check.tested.sliders=true
  const area=p.locator('#image'),box=await area.boundingBox()
  await area.focus();await p.keyboard.press('Space')
  assert.equal(await p.evaluate(()=>sceneApp.animated),true)
  await p.keyboard.press('Space')
  assert.equal(await p.evaluate(()=>sceneApp.animated),false)
  await p.keyboard.press('ArrowRight');await p.waitForFunction(()=>sceneApp.current===0)
  const stamp=()=>p.evaluate(()=>{const c=document.querySelector('#image');return c.toDataURL('image/jpeg',.65).slice(-3000)})
  const from=await stamp()
  await p.mouse.move(box.x+.1*box.width,box.y+.5*box.height)
  await p.waitForTimeout(380);const to=await stamp()
  if(check.shots[0].travel>0)assert.notEqual(from,to,'指针未产生变化')
  if(await p.evaluate(()=>{const [a,b]=sceneApp.shots;return a.track&&a.track===b?.track&&a.duration===b.duration})){
   const alignment=await p.evaluate(async()=>{
    const A=sceneApp
    A.suspend()
    const t=A.state.t=A.shot.p.duration*.21
    const pose=()=>{
     const shot=A.shot,render=shot.render
     let get
     shot.render=function(c,o){get=[o.x,o.y,o.t];return render.call(shot,c,o)}
     try{A.draw()}finally{delete shot.render}
     return get
    }
    const before=pose()
    await A.go(1)
    const after=pose()
    await A.go(0)
    A.suspend(false)
    return {before,after,t}
   })
   assert.deepEqual(alignment.before,alignment.after,'同机位切换丢失指针或时刻')
   check.tested.alignment=alignment
   check.tested.manualRestore=await p.evaluate(async()=>{
    const A=sceneApp
    const m=A.shot.p.layers.find(l=>l.visible!==false&&A.shots[1].layers.some(r=>r.id===l.id&&r.group===l.group))
    if(!m)return 'no common layer'
    const group=[...document.querySelectorAll('#tree [data-group]')].find(e=>e.dataset.group===m.group)
    group.querySelector('.eye').click()
    document.querySelector('#tree [data-layer="'+m.id+'"] .eye').click()
    if(!A.draw().includes(m.id))throw Error('手动重开失败')
    await A.go(1)
    if(!A.draw().includes(m.id))throw Error('手动重开的图层在切换天气后消失 '+m.id)
    document.querySelector('#reset').click()
    await A.go(0)
    document.querySelector('#reset').click()
    return m.id
   })
  }
  await p.mouse.move(0,0)
  check.tested.pointer=check.tested.keyboard=true
  if(await p.locator('#artTab').isVisible()){
   await p.locator('#artTab').click()
   check.studies=await p.locator('#studyList button').count()
   await p.locator('#studyList button').last().click()
   await p.waitForFunction(()=>document.querySelector('#studyArt').naturalWidth>0)
   await p.locator('#dismiss').click();await p.locator('#shotsTab').click()
  }
  await p.locator('#film').click()
  await p.waitForFunction(()=>sceneApp.filming);await p.keyboard.press('Escape')
  await p.waitForFunction(()=>!sceneApp.filming)
  check.tested.film=true
  await p.locator('#reset').click()
  await p.waitForFunction(()=>document.getElementById('toast').hidden)
  for(const [width,height] of [[1440,960],[980,720],[390,844],[320,690]]){
   await p.setViewportSize({width,height});await p.waitForTimeout(160)
   check.viewports.push([width,height])
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'页面在 '+width+' 溢出')
   if(width!==980)store('screen-'+width+'.png',await p.screenshot({fullPage:true}))
  }
 },{channel:values.browser})
 await stage(file,async p=>{
  assert.equal(await p.evaluate(()=>sceneApp.animated),false)
  await p.locator('[data-mode=split]').tap()
  await p.locator('#only').tap()
  assert.equal((await state(p)).length,1)
  await p.locator('#only').tap()
  await p.locator('#reset').tap()
  const box=await p.locator('#image').boundingBox()
  const session=await p.context().newCDPSession(p)
  const touch=async(type,x)=>session.send('Input.dispatchTouchEvent',{type,touchPoints:x?[{x:box.x+box.width*x,y:box.y+.5*box.height}]:[]})
  await touch('touchStart',.15);await touch('touchMove',.82);await touch('touchEnd')
  check.tested.reducedMotion=check.tested.touch=true
 },{channel:values.browser,touch:true,viewport:{width:390,height:844},reducedMotion:'reduce'})
 store('browser.json',JSON.stringify(check,null,2))
 console.log('通过，已保存 '+path.join(folder,'browser.json'))
}
main().catch(e=>{console.error(e);process.exitCode=1})
