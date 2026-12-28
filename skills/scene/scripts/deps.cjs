'use strict'
const fs=require('node:fs'),path=require('node:path'),os=require('node:os')
const cache=process.env.SCENE_CACHE||path.join(os.homedir(),'.cache','gal-scene')
function dep(name){
 let roots=[process.env.SCENE_NODE_MODULES,process.cwd(),path.join(cache,'runtime')]
 if(name==='playwright-core')roots.unshift(process.env.SCENE_BROWSER_MODULES)
 for(const f of ['modules.txt',...(name==='playwright-core'?['browser.txt']:[])]){
  if(fs.existsSync(path.join(cache,f)))roots.push(fs.readFileSync(path.join(cache,f),'utf8').trim())
 }
 for(let dir of roots.filter(Boolean)){
  if(path.basename(dir)==='node_modules')dir=path.dirname(dir)
  try{return require(require.resolve(name,{paths:[dir]}))}catch(e){if(e.code!=='MODULE_NOT_FOUND')throw e}
 }
 try{return require(name)}catch(e){throw Error('需要 '+name+'。请检查 install.py 或指定 SCENE_NODE_MODULES。\n'+e.message)}
}
module.exports={dep,cache}
