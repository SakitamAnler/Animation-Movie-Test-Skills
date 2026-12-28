'use strict'
// Render real source textures into a transparent canvas at design resolution.
// Test group toggles at camera extremes without depending on the CSS background.
const {stage}=require('./browser.cjs')
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {parseArgs}=require('node:util')
async function run(){
 const {values,positionals:[folder,...files]}=parseArgs({allowPositionals:true,options:{browser:{type:'string'}}})
 if(!files.length||!folder)throw Error('node scripts/native-check.cjs 新目录 一个或多个母版.html [--browser msedge]')
 for(const file of files)assert(fs.statSync(file).isFile(),'找不到母版')
 const dest=path.resolve(folder)
 assert(!fs.existsSync(dest),'请使用新的报告目录')
 fs.mkdirSync(dest,{recursive:true})
 const summary={views:0,alphaMinimum:255,shots:[]},names=new Set()
 function write(f,b){fs.writeFileSync(path.join(dest,f),b)}
 for(const file of files){
  await stage(file,async p=>{
   const info=await p.evaluate(()=>{
    const A=window.sceneApp;A.pause(true)
    if(A.shots.length!==1)throw Error('请逐景生成 --master，避免同时占用多景内存')
    const P=A.shot.p,[w,h]=P.canvas
    if(w*h>33554432)throw Error('超过单次原尺寸校验上限')
    for(const l of P.layers){
     const tex=A.shot.art.get(l.id)
     if(tex.naturalWidth!==w||tex.naturalHeight!==h||l.rect)throw Error('图层 '+l.id+' 不是原尺寸母版，请使用 --master')
    }
    const configurations=[{id:'main'}]
    if(P.peel?.length)configurations.push({id:'peel',hide:P.peel})
    const people=P.layers.filter(l=>l.effect==='actor').map(l=>l.id)
    if(people.length)configurations.push({id:'actor',show:people})
    configurations.push(...(P.probes||[]))
    const c=document.createElement('canvas');c.width=w;c.height=h
    window.testSurface=c.getContext('2d',{alpha:true,willReadFrequently:true})
    return {id:P.id,w,h,count:P.layers.length,configurations,safe:P.safe}
   })
   const {id,configurations,w,h,count}=info
   assert(/^[A-Za-z0-9_-]+$/.test(id)&&!names.has(id),'镜头名称无效或重复')
   names.add(id)
   const shot={id,w,h,layers:count,cases:[]}
   // Inspect canvas transforms at draw time. Different gains catch independent dials.
   shot.joins=await p.evaluate(()=>{
    const s=sceneApp.shot,c=window.testSurface,j=s.p.joins||[]
    if(!j.length)return []
    const travel=Object.fromEntries(s.p.layers.map((l,i)=>[l.id,.35+.65*(i+1)/s.p.layers.length]))
    const result=j.map(q=>({id:q.id,samples:0,worst:0}))
    for(const [x,y,mix] of [[-1,-1,false],[1,1,false],[1,-1,true],[-1,1,true]]){
     const records=new Map()
     const observeTransform=(id,m,a,b)=>{
      if(!records.has(id))records.set(id,[])
      records.get(id).push({a,b,m})
     }
     const vis=Object.fromEntries(s.p.layers.map(l=>[l.id,true]))
     s.render(c,{x,y,t:s.p.duration*.213,vis,travel:mix?travel:{},observeTransform})
     j.forEach((q,i)=>{
      for(const [u,v] of q.points){
       const points=q.layers.map(k=>{
        const slot=records.get(k)?.find(z=>z.a<=u&&z.b>=u)
        if(!slot)throw Error(q.id+' 图层 '+k+' 没有覆盖登记横坐标 '+u)
        return slot.m.transformPoint(new DOMPoint(u,v))
       })
       for(const a of points)for(const b of points){
        const d=Math.hypot(a.x-b.x,a.y-b.y)
        if(!Number.isFinite(d))throw Error('非有限坐标 '+q.id)
        result[i].worst=Math.max(result[i].worst,d)
       }
       result[i].samples++
      }
     })
    }
    return result
   })
   for(const join of shot.joins)assert(join.samples&&join.worst<=1.5/info.safe,'接缝随镜头或控制杆分离 '+join.id+' '+join.worst.toFixed(3)+'px')
   for(let [i,config] of configurations.entries()){
    const result=await p.evaluate(config=>{
     const shot=sceneApp.shot,c=window.testSurface,w=c.canvas.width,h=c.canvas.height
     const vis=Object.fromEntries([...(config.hide||[]).map(k=>[k,false]),...(config.show||[]).map(k=>[k,true])])
     const preview=Scenery.board(Math.min(1056,w),Math.round(h*Math.min(1056,w)/w))
     const points=[]
     let thumb
     for(const x of [-1,0,1])for(const y of [-1,0,1]){
      const t=shot.p.duration*(points.length+5)% (shot.p.duration*9)/9
      const display=shot.render(c,{vis,x,y,t,boardMode:'off',talk:config.show?.length ? .6 : 0})
      for(const k of [...(config.show||[]),...(config.keep||[])])if(!display.includes(k))throw Error('缺少保留物件 '+k)
      for(const k of [...(config.hide||[]),...(config.absent||[])])if(display.includes(k))throw Error('出现错误残留 '+k)
      const rgba=c.getImageData(0,0,w,h).data
      let minimum=255,pixels=0,first=null
      for(let k=3;k<rgba.length;k+=4)if(rgba[k]<255){
       minimum=Math.min(minimum,rgba[k]);pixels++
       if(!first){let n=(k-3)/4;first=[n%w,Math.floor(n/w)]}
      }
      points.push({x,y,t:+t.toFixed(3),minimum,pixels,first})
      if(!x&&!y){
       preview.imageSmoothingEnabled=true;preview.imageSmoothingQuality='high'
       preview.drawImage(c.canvas,0,0,preview.canvas.width,preview.canvas.height)
       thumb=preview.canvas.toDataURL('image/png').split(',')[1]
      }
     }
     return {points,thumb}
    },config)
    const target=id+'-'+String(i).padStart(2,'0')+'.png'
    write(target,Buffer.from(result.thumb,'base64'))
    const minimum=Math.min(...result.points.map(q=>q.minimum))
    summary.alphaMinimum=Math.min(summary.alphaMinimum,minimum)
    summary.views+=result.points.length
    shot.cases.push({...config,file:target,minimum,points:result.points})
   }
   summary.shots.push(shot)
   write('native.json',JSON.stringify(summary,null,2)+'\n')
   console.log(id,w+'×'+h,shot.cases.length*9,'视角，最小 alpha',Math.min(...shot.cases.map(s=>s.minimum)))
  },{channel:values.browser})
 }
 assert.equal(summary.alphaMinimum,255,'原尺寸画布有非完全不透明的像素。参见 native.json 的 first 坐标')
}
run().catch(e=>{console.error(e);process.exitCode=1})
