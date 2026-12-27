/* The four sample tracks are character-left eye, character-right eye, mouth, brows.
   A pose stores three independent source expressions and three openings in percent. */
const Kurusu = (() => {
  'use strict'
  const keys = '12345678AS'
  const moods = '1AS'
  const clamp = n => Math.min(100, Math.max(0, Math.round(n)))
  const shape = mood => ({brow:mood, eyes:mood, lips:mood})
  const pose = (mood=0,l=100,r=100,m=0) => ({...shape(mood),l,r,m})
  const uniform = p => p.eyes===p.brow && p.eyes===p.lips
  const presets = [pose(),pose(0,100,100,100),pose(0,0,0),pose(0,0,0,100),
    pose(0,0),pose(0,0,100,100),pose(0,100,0),pose(0,100,0,100),pose(1),pose(2)]
  const same = (a,b) => ['brow','eyes','lips','l','r','m'].every(k=>a[k]===b[k])
  const presetIndex = p => presets.findIndex(v=>same(v,p))
  const encode = p => {
    const k=presetIndex(p)
    if(k>=0) return '#'+keys[k]
    const code=uniform(p)?moods[p.eyes]:[p.brow,p.eyes,p.lips].map(v=>moods[v]).join('')
    return '#'+[code,p.l,p.r,p.m].join('-')
  }
  const parse = hash => {
    const parts=hash.replace(/^#/,'').toUpperCase().split('-')
    const action=['BLINK','TALK','AUTO'].includes(parts.at(-1))?parts.pop().toLowerCase():''
    const code=parts[0]
    if(parts.length===1 && code.length===1 && keys.includes(code)) return {p:presets[keys.indexOf(code)],action}
    if(parts.length===4 && /^(?:[1AS]|[1AS]{3})$/.test(code) &&
       parts.slice(1).every(n=>/^(?:\d{1,2}|100)$/.test(n))) {
      const [brow,eyes,lips]=[...(code.length===1?code.repeat(3):code)].map(v=>moods.indexOf(v))
      return {p:{brow,eyes,lips,l:+parts[1],r:+parts[2],m:+parts[3]}, action}
    }
    return {p:presets[0],action:''}
  }
  function frame(d,p) {
    // Eye samples are spaced non-linearly in R03. Keep all three channels independent.
    const lid = v => Math.round(d.N*(v/100)**(1/1.3))
    return [d.lookups[p.eyes][0][lid(p.l)],d.lookups[p.eyes][1][lid(p.r)],
      d.lookups[p.lips][2][Math.round(d.N*p.m/100)],d.exact[[0,8,9][p.brow]][3]]
  }
  const ease = t => t*t*(3-2*t)
  function sequence(points,ms) {
    let i=0
    while(i<points.length-2 && ms>=points[i+1][0]) i++
    const [a,lo]=points[i], [b,hi]=points[i+1]
    return lo+(hi-lo)*ease(Math.min(1,Math.max(0,(ms-a)/(b-a))))
  }
  // A blink scales the current opening. Zero stays zero. Speech never writes to lids.
  const blinks = [
    [[0,1],[135,1],[262,0],[343,0],[564,1],[936,1],[1056,0],[1134,0],[1360,1]],
    [[0,1],[120,1],[770,0],[1070,0],[2160,1]],
    [[0,1],[210,1],[454,0],[632,0],[1110,1]]
  ]
  function speech(p) {
    const m=p.m
    return [
      [[0,m],[145,63],[278,13],[460,98],[610,41],[790,2],[997,2],[1192,51],[1350,88],[1540,24],[1760,65],[2050,m]],
      [[0,m],[155,m],[510,49],[765,23],[1045,7],[1235,m],[1460,m],[1750,36],[1910,15],[2240,57],[2510,24],[2880,m]],
      [[0,m],[185,47],[365,24],[582,73],[856,12],[1130,4],[1360,38],[1500,21],[1840,57],[2290,m]]
    ][p.lips]
  }
  function during(p,blink,speak) {
    const k=blink==null?1:sequence(blinks[p.eyes],blink)
    return {...p,l:p.l*k,r:p.r*k,m:speak==null?p.m:sequence(speech(p),speak)}
  }
  function transition(d,from,to,t) {
    if(t<=0) return frame(d,from)
    if(t>=1) return frame(d,to)
    const s=ease(t), i=presetIndex(from), j=presetIndex(to)
    const tween=d.tweens[i+'-'+j]
    if(tween) {
      const k=Math.round(s*(tween.length+1))-1
      return k<0?d.exact[i]:k>=tween.length?d.exact[j]:tween[k]
    }
    const p={...(s<.5?from:to)}
    for(const key of ['l','r','m']) p[key]=from[key]+(to[key]-from[key])*s
    return frame(d,p)
  }
  return {keys,presets,pose,shape,uniform,clamp,same,presetIndex,encode,parse,frame,blinks,speech,during,transition}
})()
if(typeof module!=='undefined' && module.exports) module.exports=Kurusu
