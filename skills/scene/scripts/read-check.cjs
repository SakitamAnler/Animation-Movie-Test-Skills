'use strict'
const {stage}=require('./browser.cjs'),{parseArgs}=require('node:util')
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
async function main(){
 const {values,positionals:[file,out]}=parseArgs({allowPositionals:true,options:{browser:{type:'string'}}})
 if(!file||!out)throw Error('node read-check.cjs story.html review-folder')
 fs.mkdirSync(out,{recursive:true})
 const report={cues:0,options:[],shots:[],viewports:[],problems:[]}
 const save=async(p,name)=>p.screenshot({path:path.join(out,name+'.png')})
 const channel=values.browser
 const stable=p=>p.waitForFunction(()=>!sceneApp.locked)
 const select=async(p,btn)=>{await p.locator(btn).click({timeout:4000});await stable(p)}
 await stage(file,async p=>{
  assert.equal(await p.evaluate(()=>sceneApp.mode),'cover')
  await save(p,'title')
  await select(p,'#explore')
  const shots=await p.evaluate(()=>sceneApp.shots.map(s=>s.id))
  for(let i=0;i<shots.length;i++){
   assert.equal(await p.evaluate(()=>sceneApp.id),shots[i])
   report.shots.push(shots[i])
   await select(p,'#next')
  }
  assert.equal(await p.evaluate(()=>sceneApp.id),shots[0])
  await select(p,'#home')
  await select(p,'#begin')
  if(await p.locator('#auto').isEnabled())await select(p,'#auto')
  assert.equal(await p.locator('#auto').getAttribute('aria-pressed'),await p.evaluate(()=>sceneApp.cues[0].choices?'false':'true'))
  if(await p.locator('#auto').isEnabled())await select(p,'#auto')
  await p.keyboard.press('h')
  assert(await p.evaluate(()=>sceneApp.clean))
  await p.locator('#image').click()
  assert(!await p.evaluate(()=>sceneApp.clean))
  const cues=await p.evaluate(()=>sceneApp.cues)
  report.cues=cues.length
  const go=async i=>p.evaluate(async n=>sceneApp.frameAt(n,20),i)
  for(let i=0;i<cues.length;i++){
   const q=cues[i]
   await go(i)
   assert.equal(await p.evaluate(()=>sceneApp.id),q.id)
   assert.equal(await p.locator('#line').textContent(),q.text)
   await save(p,'page-'+String(i+1).padStart(2,'0'))
   if(q.choices){
    for(const [j,opt] of q.choices.entries()){
     await go(i)
     await select(p,'#options button:nth-child('+(j+1)+')')
     assert.equal(await p.evaluate(()=>sceneApp.id),opt.goto)
     report.options.push([q.id,j+1,opt.goto])
    }
   }
  }
  for(const [width,height] of [[1366,768],[1024,768],[844,390],[768,1024],[390,844],[320,640]]){
   await p.setViewportSize({width,height})
   await p.waitForTimeout(120)
   report.viewports.push([width,height])
   for(let i=0;i<cues.length;i++){
    const q=cues[i]
    await go(i)
    const issues=await p.evaluate(()=>{
     const rect=id=>document.getElementById(id).getBoundingClientRect(),has=id=>!document.getElementById(id).hidden
     const items=['dialogue','tools','line','marker',...(has('options')?['options']:[])],problems=[]
     const inside=(id)=>{const r=rect(id);return r.left>=-1&&r.top>=-1&&r.right<=innerWidth+1&&r.bottom<=innerHeight+1}
     for(const id of items)if(!inside(id))problems.push('超出视口 '+id)
     if(has('options')){
      const a=rect('options'),b=rect('dialogue')
      if(a.top<b.bottom&&a.bottom>b.top)problems.push('选项压到对白')
      if(a.height+1<document.getElementById('options').scrollHeight)problems.push('选项需滚动')
     }
     return problems
    })
    if(issues.length)report.problems.push({width,height,cue:q.id,issues})
    if(width===390&&(i===0||q.choices))await save(p,'narrow-'+i)
   }
  }
 },{viewport:{width:1440,height:810},channel})
 await stage(file,async p=>{
  await p.locator('#begin').tap();await stable(p)
  const cues=await p.evaluate(()=>sceneApp.cues)
  assert.equal(await p.locator('#line').textContent(),cues[0].text)
  const walk=[]
  for(let i=0;i<=cues.length;i++){
   if(await p.evaluate(()=>sceneApp.mode)==='end')break
   const id=await p.evaluate(()=>sceneApp.id)
   walk.push(id)
   const cue=cues.find(q=>q.id===id)
   if(cue.choices)await p.locator('#options button').first().tap()
   else await p.locator('#image').tap()
   await stable(p)
   if(i===0&&await p.evaluate(()=>sceneApp.mode)==='read'){
    const back=await p.evaluate(()=>sceneApp.id)
    await p.locator('#history').tap()
    await stable(p)
    assert.equal(await p.evaluate(()=>sceneApp.id),id)
    if(cue.choices)await p.locator('#options button').first().tap()
    else await p.keyboard.press('Enter')
    await stable(p)
    assert.equal(await p.evaluate(()=>sceneApp.id),back)
   }
  }
  assert.equal(await p.evaluate(()=>sceneApp.mode),'end')
  report.touchRoute=walk
  await p.locator('#begin').tap();await stable(p)
  assert.equal(await p.evaluate(()=>sceneApp.id),cues[0].id)
 },{channel,touch:true,viewport:{width:390,height:844},reducedMotion:'reduce'})
 fs.writeFileSync(path.join(out,'reading.json'),JSON.stringify(report,null,2))
 assert.deepEqual(report.problems,[],'发现试读布局问题 '+JSON.stringify(report.problems))
 console.log('试读通过',report.cues,'段',report.shots.length,'个场景',report.options.length,'个选项',report.viewports.length,'种视口')
}
main().catch(e=>{console.error(e.message);process.exitCode=1})
