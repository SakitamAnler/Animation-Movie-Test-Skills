'use strict'
// Export authored layer regions and horizontal travel. These are inspection
// aids, not metric depth or a substitute for paint behind an occluder.
const {stage}=require('./browser.cjs')
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {parseArgs}=require('node:util')
async function main(){
 const {values,positionals:[dir,...files]}=parseArgs({allowPositionals:true,options:{browser:{type:'string'}}})
 if(!dir||!files.length)throw Error('node scripts/maps.cjs 新目录 一张或多张单景原尺寸对照页.html')
 const target=path.resolve(dir)
 assert(!fs.existsSync(target),'请指定新目录，避免覆盖旧报告')
 fs.mkdirSync(target,{recursive:true})
 const all=[]
 for(const f of files)await stage(f,async p=>{
  const report=await p.evaluate(()=>{
   const a=sceneApp
   if(!a.setChannel)throw Error('请生成 --inspect 对照页')
   const book=JSON.parse(document.getElementById('pack').textContent)
   if(book.shots.length!==1)throw Error('每个 HTML 只放一景，可同时传入多份 HTML')
   const shot=book.shots[0],[w,h]=shot.canvas
   if(w*h>33554432)throw Error('超过单次导出上限')
   const contacts=[]
   const layers=a.layers.map(l=>{
    if(!book.images[l.asset].startsWith('data:image/png;'))throw Error('需要原位 PNG，请去掉 --optimized')
    if(l.contacts?.length){
     const host=a.layers.find(v=>v.id===l.parent)
     for(const [x,y] of l.contacts){
      const self=Scenery.depth(l,x,y,w,h),parent=Scenery.depth(host,x,y,w,h)
      contacts.push({id:l.id,host:host.id,x,y,self,parent,difference:Math.abs(self-parent)})
     }
    }
    return {id:l.id,name:l.name,region:a.region(l),plane:l.plane,pins:l.pins,visible:Scenery.enable(l,shot,{})}
   })
   // Select an initially visible item so the left composite keeps the default state.
   a.select(a.layers.find(v=>Scenery.enable(v,shot,{})).id)
   return {id:shot.id,title:shot.title,canvas:[w,h],limit:a.limit,contacts,layers}
  })
  const {id,canvas,contacts}=report
  assert(/^[a-zA-Z0-9_-]+$/.test(id)&&!all.some(q=>q.id===id),'镜头标识重复或不合法')
  for(const mode of ['regions','motion']){
   const str=await p.evaluate(mode=>{
    sceneApp.setChannel(mode)
    const canvas=document.getElementById('before')
    return canvas.toDataURL('image/png').split(',')[1]
   },mode)
   const png=Buffer.from(str,'base64')
   assert.deepEqual([png.readUInt32BE(16),png.readUInt32BE(20)],canvas)
   fs.writeFileSync(path.join(target,id+'-'+mode+'.png'),png)
  }
  report.maxDifference=Math.max(0,...contacts.map(q=>q.difference))
  all.push(report)
  console.log(id,canvas.join('×'),contacts.length,'个接点，单向最大差',report.maxDifference.toFixed(4),'px')
 },{channel:values.browser})
 const output={units:'原画像素。相机从中心移到右边时的水平位移，不含裁切、缩放或独立动画。',notes:'分区图按原画层的 alpha 覆盖。位移由蓝到黄从 0 到各镜头的 limit，反向为紫。数值取自 plane 和 pins。',shots:all}
 fs.writeFileSync(path.join(target,'maps.json'),JSON.stringify(output,null,2)+'\n')
}
main().catch(e=>{console.error(e);process.exitCode=1})
