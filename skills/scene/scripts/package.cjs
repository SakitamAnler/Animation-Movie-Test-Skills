'use strict'
const {dep}=require('./deps.cjs')
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
const sharp=dep('sharp'), {createCanvas,loadImage,ImageData}=dep('@napi-rs/canvas')
const hash=x=>crypto.createHash('sha256').update(x).digest('hex')
const abs=(root,name)=>{
 const p=fs.realpathSync(path.resolve(root,name)), rel=path.relative(root,p)
 if(path.isAbsolute(rel)||rel.startsWith('..'+path.sep))throw Error('素材越界 '+name)
 return p
}
function atomic(out,data){
 let tmp=out+'.'+process.pid+'.tmp';fs.mkdirSync(path.dirname(out),{recursive:true});fs.writeFileSync(tmp,data);fs.renameSync(tmp,out)
}
function bbox(src,w,h){
 let x0=w,x1=-1,y0=h,y1=-1,visible=0,solid=0,soft=0
 for(let y=0;y<h;y++){
  for(let x=0,i=4*w*y+3;x<w;x++,i+=4){
   let a=src[i];if(!a)continue
   if(a>0)visible++
   if(a===255)solid++;else soft++
   if(x<x0)x0=x;if(y<y0)y0=y;if(x>x1)x1=x;if(y>y1)y1=y
  }
 }
 if(!visible)throw Error('全透明空层')
 return {x:x0,y:y0,w:x1+1-x0,h:y1+1-y0,visible,solid,soft}
}
function trim(src,w,b){
 if(!b.x&&!b.y&&b.w===w&&src.length===4*b.w*b.h)return src
 const a=Buffer.alloc(b.w*b.h*4)
 for(let j=0;j<b.h;j++){
  let i=4*((j+b.y)*w+b.x);src.copy(a,j*b.w*4,i,i+b.w*4)
 }
 return a
}
function pic(w,h,buf){return {width:w,height:h,data:new Uint8ClampedArray(buf.buffer,buf.byteOffset,buf.byteLength)}}
function board(width,height){return createCanvas(width,height).getContext('2d')}
function emitGroup(layers,name,color){
 const prev=layers.at(-1)
 if(prev&&prev.name===name)return prev
 let g={name,opened:false,blendMode:'normal',layerColor:color,children:[]};layers.push(g);return g
}
async function pack(mode,file){
 if(!['psd','pack','audit'].includes(mode))throw Error('用法 package.cjs pack|psd|audit project.json')
 let root=fs.realpathSync(path.dirname(file)),raw=fs.readFileSync(file),p=JSON.parse(raw.toString().replace(/^\uFEFF/,'')),[W,H]=p.canvas
 const out=name=>path.join(root,name), web=out('web'), sheets=out('checks'),save=(f,b)=>atomic(out(f),b)
 const info={project:hash(raw),layers:{},cover:'cover.webp'},report={size:[W,H],layers:[],warnings:[]}
 const art=board(W,H), children=[],palette=['blue','seafoam','green','yellow','orange','violet','red']
 const seen=new Set()
 if(mode==='psd'&&p.reference){
  const ref=await sharp(abs(root,p.reference)).ensureAlpha().raw().toBuffer()
  children.push({name:'原画对照 · 隐藏',hidden:true,opened:false,children:[
   {name:'原始构图',imageData:pic(W,H,ref),protected:{all:true},transparencyProtected:true}
  ]})
 }
 if(mode==='pack')fs.mkdirSync(web,{recursive:true})
 let gallery=board(1200,Math.ceil(p.layers.length/4)*205);gallery.fillStyle='#edf1f1';gallery.fillRect(0,0,gallery.canvas.width,gallery.canvas.height)
 for(let [i,l] of p.layers.entries()){
  if(!/^[A-Za-z0-9_-]{1,64}$/.test(l.id))throw Error('无效 id')
  const bytes=fs.readFileSync(abs(root,l.file)),digest=hash(bytes)
  if(seen.has(digest))throw Error('重复整层 '+l.id);seen.add(digest)
  const {data,info:im}=await sharp(bytes,{limitInputPixels:268435456}).toColourspace('srgb').ensureAlpha().raw().toBuffer({resolveWithObject:true})
  const [x,y,w,h]=l.rect||[0,0,W,H]
  if(w!==im.width||h!==im.height||im.channels!==4)throw Error(l.id+' 图层登记尺寸不匹配')
  const samples=require('./continuity.cjs').support(p,l,(left,top)=>(i,j)=>data[((top+j)*w+left+i)*4+3])
  if(samples.length)(report.support??=[]).push(...samples)
  let b
  try{b=bbox(data,w,h)}catch(e){throw Error(l.id+' '+e.message)}
  if(!i&&b.solid!==W*H)throw Error('底片有透明像素 '+(W*H-b.solid))
  if(i&&b.solid===W*H)throw Error('整幅不透明上层会挡住所有底片 '+l.id)
  if(i&&!b.soft)report.warnings.push([l.id,'边缘无半透明过渡，建议检查硬边'])
  let rect=[x+b.x,y+b.y,b.w,b.h],pixels=trim(data,w,b)
  report.layers.push({id:l.id,name:l.name,rect,solid:b.solid,soft:b.soft,coverage:+(b.visible/(W*H)).toFixed(5),sha256:digest})
  let layer=board(b.w,b.h)
  layer.putImageData(new ImageData(new Uint8ClampedArray(pixels.buffer,pixels.byteOffset,pixels.byteLength),b.w,b.h),0,0)
  if(l.visible!==false)art.drawImage(layer.canvas,rect[0],rect[1])
  if(mode==='psd'){
   let g=emitGroup(children,l.group,palette[children.length%palette.length])
   g.children.push({name:l.name,left:rect[0],top:rect[1],hidden:l.visible===false,imageData:pic(b.w,b.h,pixels),blendMode:'normal'})
  }
  if(mode==='pack'){
   const name=l.id+'.webp'
   const webp=await sharp(pixels,{raw:{width:b.w,height:b.h,channels:4}}).webp({quality:94,alphaQuality:100,effort:4,smartSubsample:true}).toBuffer()
   atomic(path.join(web,name),webp)
   const item=info.layers[l.id]={rect,file:name,hash:digest,previewHash:hash(webp)}
   // A small playback copy keeps a multi-location story within a laptop's texture budget.
   const scale=Math.min(1,2048/W,1536/H)
   if(scale<1){
    const b2=await sharp(pixels,{raw:{width:b.w,height:b.h,channels:4}})
     .resize(Math.max(1,Math.round(b.w*scale)),Math.max(1,Math.round(b.h*scale)),{fit:'fill'})
     .webp({quality:91,alphaQuality:100,effort:4,smartSubsample:true}).toBuffer()
    item.read='reader/'+name;item.readHash=hash(b2)
    atomic(path.join(web,item.read),b2)
   }
  }
  const gx=(i%4)*300,gy=Math.floor(i/4)*205
  gallery.fillStyle='#193544';gallery.fillRect(gx+6,gy+6,288,162)
  gallery.fillStyle='#dce4e8';gallery.fillRect(gx+150,gy+6,144,162)
  gallery.fillStyle='#203949';gallery.font='14px "Microsoft YaHei", "Noto Sans CJK SC", sans-serif'
  gallery.fillText(String(i+1).padStart(2,'0')+'  '+l.name,gx+12,gy+190,270)
  const ratio=Math.min(278/b.w,152/b.h);gallery.drawImage(layer.canvas,gx+150-b.w*ratio/2,gy+87-b.h*ratio/2,b.w*ratio,b.h*ratio)
 }
 const composite=art.getImageData(0,0,W,H)
 report.protectedRegions=await require('./continuity.cjs').protect(p,root,art)
 report.neutralRGBA=hash(composite.data)
 if(mode==='psd'){
  const ag=dep('ag-psd');ag.initializeCanvas(createCanvas,(w,h)=>new ImageData(w,h))
  let file=ag.writePsdBuffer({width:W,height:H,imageData:composite,children},{noBackground:true})
  const back=ag.readPsd(file,{useImageData:true,skipLayerImageData:true,skipCompositeImageData:true,skipThumbnail:true})
  let tree=back.children.map(g=>({name:g.name,visible:!g.hidden,layers:(g.children||[]).map(o=>({name:o.name,visible:!o.hidden,rect:[o.left,o.top,o.right-o.left,o.bottom-o.top]}))}))
  if(tree.length!==children.length||tree.some((g,i)=>g.name!==children[i].name||g.layers.length!==children[i].children.length||g.visible===!!children[i].hidden))throw Error('PSD 图组回读不一致')
  const actual=tree.filter(g=>g.visible).flatMap(g=>g.layers)
  for(const [i,l] of p.layers.entries()){
   let z=actual[i]
   if(!z||z.name!==l.name||z.visible!==(l.visible!==false)||z.rect.join()!==report.layers[i].rect.join())throw Error('PSD 图层回读失败 '+l.id)
  }
  save('scene.psd',file);save('checks/psd-tree.json',JSON.stringify(tree,null,2))
  console.log('PSD 回读通过',tree.length,'组',actual.length,'个工作层')
 }
 save('checks/plates.png',await gallery.canvas.encode('png'))
 save('checks/alpha.json',JSON.stringify(report,null,2))
 if(mode==='pack'){
  const raw={width:W,height:H,channels:4}
  const poster=await sharp(composite.data,{raw}).resize({width:840,withoutEnlargement:true}).webp({quality:90}).toBuffer()
  if(p.reference){
   const source=fs.readFileSync(abs(root,p.reference))
   const comparison=await sharp(source).resize({width:1920,withoutEnlargement:true}).webp({quality:91}).toBuffer()
   info.reference={file:'reference.webp',hash:hash(source),previewHash:hash(comparison)}
   atomic(path.join(web,info.reference.file),comparison)
  }
  atomic(path.join(web,info.cover),poster);atomic(path.join(web,'index.json'),JSON.stringify(info,null,2))
  save('neutral.png',await art.canvas.encode('png'))
 }
 console.log(p.title,'·',mode,'·',report.layers.length,'layers,',report.warnings.length,'warnings')
}
module.exports={pack,bbox,trim}
if(require.main===module)pack(process.argv[2],process.argv[3]).catch(e=>{console.error(e);process.exitCode=1})
