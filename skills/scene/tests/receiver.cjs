'use strict'
// Exercise WebGL with known straight-alpha colours and a transparent patch.
// The geometry and motion tests use the portable demo, never a private actor.
const {stage}=require('../scripts/browser.cjs')
const assert=require('node:assert/strict')
const path=require('node:path')

async function materials(page){
 await page.addScriptTag({path:path.join(__dirname,'../assets/receiver.js')})
 const data=await page.evaluate(async()=>{
   sceneApp.suspend()
   function tile(){
     const c=document.createElement('canvas')
     c.width=96;c.height=32
     return c.getContext('2d',{willReadFrequently:true})
   }
   const a=tile(),m=tile(),dst=tile()
   a.fillStyle='#c0a080';a.fillRect(0,0,96,32)
   a.clearRect(75,8,5,16)
   a.clearRect(84,8,8,16);a.fillStyle='rgba(192,160,128,.5)';a.fillRect(84,8,8,16)
   // Black, 50% red, 50% alpha white, green, fully lit, soft protected.
   for(const [x,c] of ['black','#800000','rgba(255,255,255,.5)','lime','white','white','white','white'].entries()){
     m.fillStyle=c;m.fillRect(x*12,0,12,32)
   }
   const mask=new Image();mask.src=m.canvas.toDataURL();await mask.decode()
   const layer={
     performance:{canvas:[96,32],rect:[72,0,24,32]},
     lighting:{tone:['#163051',.7],protect:[[66/96,.5,.045,.3,1]]}
   }
   const paint=window.SceneReceiver({},layer,mask),get=x=>Array.from(dst.getImageData(x,16,1,1).data)
   function take(gain,key){
     dst.clearRect(0,0,96,32)
     dst.drawImage(paint(a.canvas,0,gain,{},key),0,0)
     return [6,18,30,42,54,66,77,87].map(get)
   }
   const raw=take(0,0),on=take(1,0)
   a.fillStyle='#c0a080';a.fillRect(75,8,5,16)
   a.clearRect(84,8,8,16)
   const next=take(1,1)
   return {raw,on,next}
 })
 const {raw,on,next}=data
 assert.deepEqual(raw[0],[192,160,128,255])
 for(const i of [0,3,5,6])assert.deepEqual(on[i],raw[i],'unlit or protected pixel '+i)
 const dark=i=>raw[i][0]-on[i][0]
 assert(dark(1)>10&&dark(2)>10&&dark(4)>dark(2)*1.5)
 for(const i of on.keys())assert.equal(on[i][3],raw[i][3],'the actor alpha changed')
 assert(on[7][3]>=126&&on[7][3]<=129)
 assert.equal(next[6][3],255);assert.equal(next[7][3],0)
 assert.deepEqual(next.slice(0,6),on.slice(0,6),'pixels outside the moving patch changed')
}

async function motion(page){
 // A stepped browser clock keeps the test independent of the host GPU speed.
 const base=new Date('2026-01-01T00:00:00.000Z')
 await page.clock.install({time:base})
 await page.clock.pauseAt(new Date(base.getTime()+5000))
 await page.reload({waitUntil:'domcontentloaded'})
 await page.evaluate(()=>sceneApp.ready)
 const tap=id=>page.evaluate(id=>document.getElementById(id).click(),id)
 const yaw=()=>page.evaluate(()=>sceneApp.gallery.yaw)
 const advance=async ms=>{await page.clock.runFor(ms);return yaw()}
 await tap('face');await advance(1450)
 assert(Math.abs(await yaw())<.1)
 await tap('flip')
 const a=await advance(110),b=await advance(400),c=await advance(400),d=await advance(280)
 assert(a>=0&&a<14&&b>70&&b<125&&c>159&&c<=180&&d===180,JSON.stringify([a,b,c,d]))
 await tap('flip');const moving=await advance(348)
 assert(moving>5&&moving<177)
 await tap('flip')
 assert.equal(await yaw(),moving,'a second click reset the angle')
 assert(Math.abs((await advance(16))-moving)<7,'interruption jumped')
 assert(Math.abs((await advance(1620))-180)<.1)
 await page.emulateMedia({reducedMotion:'reduce'})
 await page.reload({waitUntil:'domcontentloaded'})
 await page.evaluate(()=>sceneApp.ready)
 await tap('flip');assert.equal(await yaw(),180)
 await tap('flip');assert.equal(await yaw(),0)
}

stage(process.argv[2],async page=>{await materials(page);await motion(page)},
      {viewport:{width:820,height:540}}).catch(e=>{console.error(e.stack);process.exitCode=1})
