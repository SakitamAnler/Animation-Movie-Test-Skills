'use strict'
const {dep}=require('./deps.cjs')
const path=require('node:path'),fs=require('node:fs'),{pathToFileURL}=require('node:url')
async function stage(file,run,{channel,viewport={width:1366,height:900},reducedMotion='no-preference',touch=false}={}){
 const browser=dep('playwright-core').chromium
 const opts={headless:true,args:['--disable-background-networking','--disable-extensions','--no-first-run','--disable-component-update','--disable-features=msEdgeSidebarV2']}
 const engine=channel||process.env.SCENE_BROWSER||(process.platform==='win32'?'msedge':'chrome')
 if(path.isAbsolute(engine))opts.executablePath=engine
 else if(engine!=='chromium')opts.channel=engine
 const b=await browser.launch(opts)
 try{
  const problems=[]
  const p=await b.newPage({viewport,reducedMotion,hasTouch:touch})
  p.on('pageerror',e=>problems.push(e.message))
  p.on('console',m=>{if(m.type()==='error')problems.push(m.text().slice(0,200))})
  await p.route(/^https?:/,r=>{problems.push('意外的联网请求');r.abort()})
  await p.goto(pathToFileURL(fs.realpathSync(file)).href,{waitUntil:'domcontentloaded',timeout:90000})
  await p.evaluate(async()=>{await window.sceneApp.ready;await document.fonts.ready})
  const result=await run(p,b)
  if(problems.length)throw Error(problems.slice(0,5).join('\n'))
  return result
 }finally{await b.close()}
}
module.exports={stage}
