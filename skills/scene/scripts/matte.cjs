'use strict'
/* Refine only the translucent boundary. Interior pigment, even a white petal,
   must not be replaced by the key colour. Input is straight RGBA. */
const sat=x=>Math.max(0,Math.min(1,x))
const smooth=x=>{x=sat(x);return x*x*(3-2*x)}
function decontaminate(input,w,h,{shrink=.42,reach=3,amount=.83}={}){
 if(input.length!==4*w*h||!Number.isInteger(reach)||reach<1||reach>6)throw Error('Invalid RGBA buffer or edge radius')
 const s=new Uint8ClampedArray(input), n=w*4
 for(let y=1;y<h-1;y++){
  for(let x=1,i=y*n+4;x<w-1;x++,i+=4){
   let a=s[i+3]
   if(!a)continue
   const lo=Math.min(a,s[i-1],s[i+7],s[i-n+3],s[i+n+3]),hi=Math.max(a,s[i-1],s[i+7],s[i-n+3],s[i+n+3])
   if(lo===255)continue
   const soft=(hi-lo)/255
   const thin=sat((a-lo)/215)
   const opacity=sat((a-lo)/255)
   input[i+3]=a-shrink*(a-lo)*(hi<182?.25:1)
   const coverage=sat((255-lo)/255)
   let total=0,red=0,green=0,blue=0
   for(let v=Math.max(-reach,-y);v<=Math.min(reach,h-y-1);v++)for(let u=Math.max(-reach,-x);u<=Math.min(reach,w-x-1);u++){
    if(!u&&!v)continue
    const j=i+v*n+u*4
    if(s[j+3]<212)continue
    const value=Math.min(s[j],s[j+1],s[j+2]),strength=sat((239-value)/172)
    const weight=strength*strength/(u*u+v*v)
    total+=weight;red+=s[j]*weight;green+=s[j+1]*weight;blue+=s[j+2]*weight
   }
   if(total<1e-6)continue
   let correction=(s[i]+s[i+1]+s[i+2]-(red+green+blue)/total)/3
   const mix=amount*coverage*smooth((correction+2)/38)
   input[i]=s[i]*(1-mix)+red/total*mix
   input[i+1]=s[i+1]*(1-mix)+green/total*mix
   input[i+2]=s[i+2]*(1-mix)+blue/total*mix
  }
 }
 return input
}
module.exports={decontaminate}
