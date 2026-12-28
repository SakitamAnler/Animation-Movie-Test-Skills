'use strict'
const {stage}=require('./browser.cjs')
const {parseArgs}=require('node:util')
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
async function main(){
 const {values:{browser:channel},positionals:[page,out]}=parseArgs({allowPositionals:true,options:{browser:{type:'string'}}})
 if(!page||!out)throw Error('node inspect-check.cjs 拆层对照.html qa-folder [--browser msedge]')
 fs.mkdirSync(out,{recursive:true})
 let summary={shots:[],layers:0,minimumAlpha:255}
 await stage(page,async p=>{
  const items=await p.locator('#places option').allTextContents()
  assert(items.length,'此页没有可对照的场景')
  for(let i=0;i<items.length;i++){
   if(i){await p.locator('#places').selectOption(String(i));await p.waitForFunction(n=>sceneApp.current===n,i,{timeout:90000})}
   const result=await p.evaluate(()=>{
    const app=sceneApp,q=JSON.parse(document.getElementById('pack').textContent).shots[app.current]
    const w=Math.min(768,q.canvas[0]),h=Math.max(1,Math.round(w*q.canvas[1]/q.canvas[0]))
    const test=document.createElement('canvas');test.width=w;test.height=h
    const c=test.getContext('2d',{willReadFrequently:true})
    const capture=id=>{
     c.clearRect(0,0,w,h)
     c.drawImage(document.getElementById(id),0,0,w,h)
     return c.getImageData(0,0,w,h).data
    }
    const layers=[]
    for(let [index,l] of app.layers.entries()){
     const r=app.select(l.id)
     if(!r.on.includes(l.id)||r.off.includes(l.id)||r.selected!==l.id)throw Error('单层撤开失败 '+l.id)
     const a=capture('before'),b=capture('after')
     let changed=0,peak=0,minimum=255,box=[w,h,-1,-1]
     for(let k=0;k<a.length;k+=4){
      if(index>0)minimum=Math.min(minimum,b[k+3])
      const delta=Math.max(Math.abs(a[k]-b[k]),Math.abs(a[k+1]-b[k+1]),Math.abs(a[k+2]-b[k+2]),Math.abs(a[k+3]-b[k+3]))
      if(delta>2){
       changed++
       const x=k/4%w,y=k/4/w|0
       box[0]=Math.min(box[0],x);box[1]=Math.min(box[1],y)
       box[2]=Math.max(box[2],x);box[3]=Math.max(box[3],y)
      }
      peak=Math.max(peak,delta)
     }
     let unoccluded=null
     if(!changed){
      document.getElementById('under').click()
      const front=capture('before'),under=capture('after')
      unoccluded=0
      for(let j=0;j<front.length;j+=4){
       if(Math.max(...[0,1,2,3].map(k=>Math.abs(front[j+k]-under[j+k])))>2)unoccluded++
      }
      document.getElementById('all').click()
     }
     layers.push({id:l.id,name:l.name,unoccluded,removed:r.on.filter(k=>!r.off.includes(k)),baseline:index===0,minimum:index?minimum:null,changed,peak,box:changed?box:null})
    }
    return {id:q.id,title:q.title,scan:[w,h],layers}
   })
   assert(/^[a-zA-Z0-9_-]+$/.test(result.id))
   for(const layer of result.layers){
    if(!layer.baseline)summary.minimumAlpha=Math.min(layer.minimum,summary.minimumAlpha)
    if(layer.changed===0)console.warn(layer.unoccluded?'移开前层后可见':'请检查细节是否过小',result.id,layer.name,layer.unoccluded)
   }
   await p.locator('#split').click()
   const box=await p.locator('#frame').boundingBox()
   await p.mouse.click(box.x+.65*box.width,box.y+.47*box.height)
   assert(await p.locator('#order button').count()>0,'点选未找到遮挡关系')
   await p.locator('#under').click()
   await p.locator('#split').click()
   const bar=p.locator('#divider')
   await bar.focus();await p.keyboard.press('Home')
   assert.equal(await bar.getAttribute('aria-valuenow'),'0')
   await p.keyboard.press('End')
   assert.equal(await bar.getAttribute('aria-valuenow'),'100')
   await p.locator('#split').click()
   await p.mouse.move(box.x+.5*box.width,box.y+.5*box.height)
   await p.mouse.down();await p.mouse.move(box.x+.27*box.width,box.y+.6*box.height,{steps:4});await p.mouse.up()
   assert(Math.abs(+await bar.getAttribute('aria-valuenow')-27)<2)
   await p.locator('#solo').click();assert(!(await bar.isVisible()))
   await p.locator('#board').click()
   await p.locator('[data-zoom="4"]').click()
   await p.locator('#all').click();assert(await bar.isVisible())
   await p.locator('[data-zoom="1"]').click()
   await p.locator('#search').fill(result.layers.at(-1).id)
   assert(await p.locator('#list button').count()>0)
   await p.locator('#search').fill('')
   assert.equal(await p.locator('#list button').count(),result.layers.length)
   const clipped=await p.locator('#list canvas').evaluateAll(els=>els.some(t=>{
    let b=t.getBoundingClientRect(),r=t.parentElement.getBoundingClientRect()
    return b.x<r.x||b.right>r.right||b.top<r.top-1||b.bottom>r.bottom+1
   }))
   assert(!clipped,'缩略图未在对应按钮内')
   console.log(result.title,result.layers.length,'层')
   summary.shots.push(result);summary.layers+=result.layers.length
  }
  await p.evaluate(()=>sceneApp.go(0))
  for(let [width,height] of [[1440,930],[900,740],[390,844],[320,692]]){
   await p.setViewportSize({width,height})
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'页面横向溢出 '+width)
   if(width!==900)await p.screenshot({path:path.join(out,'inspector-'+width+'.png'),fullPage:true})
  }
 },{channel})
 fs.writeFileSync(path.join(out,'inspect.json'),JSON.stringify(summary,null,2))
 assert(summary.minimumAlpha>=250,'撤开非底片后出现透明缺口')
 console.log('逐层图像对照',summary.layers,'个开关 · 保留底片时最低透明通道值',summary.minimumAlpha)
}
main().catch(e=>{console.error(e);process.exitCode=1})
