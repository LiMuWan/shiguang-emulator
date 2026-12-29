'use strict';
// Keep presentation timing separate from game timing. The emulator always receives
// the actual up/down edges. A short tap should still be visible for a few frames.
const keyFeedback=(()=>{
  const keys=new Map(),clips=new Map();
  const quietMotion=matchMedia('(prefers-reduced-motion: reduce)');
  const profiles={
    nokia:  {spring: .84,body: .56,decay: .0052,travel: .0031},
    n95:    {spring: .75,body: .72,decay: .0058,travel: .0036},
    n96:    {spring: .89,body: .47,decay: .0047,travel: .0027},
    samsung:{spring: .61,body: .82,decay: .0065,travel: .0042},
    moto:   {spring: .95,body: .35,decay: .0042,travel: .0022}
  };
  let context;
  // Two short, damped noise impulses: the cap moving and the dome bottoming out.
  // Each handset has its own plastic/metal balance. No assets or network access.
  function clip(model,up,kind){
    const id=model+':'+up+':'+kind;
    if(clips.has(id))return clips.get(id);
    const p=profiles[model],rate=context.sampleRate;
    const buf=context.createBuffer(1,Math.ceil(rate*.045),rate);
    const samples=buf.getChannelData(0);
    const travel=p.travel*(up?.58:1)*(kind==='center'?1.18:1);
    const decay=p.decay*(up?.62:1)*(kind==='pad'?.76:1);
    let low=0,smooth=0,old=0;
    for(let i=0;i<samples.length;i++){
      const t=i/rate,noise=Math.random()*2-1;
      low+=(noise-low)*.14;
      smooth+=(noise-smooth)*.57;
      const snap=(smooth-old)*p.spring;
      old=smooth;
      const bottom=t<travel?0:Math.exp(-(t-travel)/decay);
      const attack=Math.exp(-t/.0016);
      samples[i]=((.27*attack+.18*bottom)*snap+low*p.body*(.19*attack+.56*bottom))*(up?.45:1);
    }
    clips.set(id,buf);
    return buf
  }
  function click(model,k,up){
    try{
      context??=new AudioContext({latencyHint:'interactive'});
      if(context.state==='suspended')context.resume().catch(()=>{});
      const kind=k==='OK'?'center':['U','D','L','R'].includes(k)?'pad':'key';
      const source=context.createBufferSource();
      source.buffer=clip(model,up,kind);
      source.playbackRate.value=.97+Math.random()*.06;
      source.connect(context.destination);source.start()
    }catch{/* Visual feedback and gameplay must work with audio disabled. */}
  }
  function reset(key){
    const entry=keys.get(key);
    if(!entry)return;
    clearTimeout(entry.timer);
    entry.button.classList.remove('held');
    keys.delete(key)
  }
  function change(key,down,model,audible,touch){
    const now=performance.now();
    const current=keys.get(key);
    if(down){
      const button=document.querySelector('#host [data-key="'+key+'"], #host [data-hardware="'+key+'"]');
      if(!button)return;
      if(current)clearTimeout(current.timer);
      keys.set(key,{button,at:now,timer:0});
      button.classList.add('held');
      if(touch&&!quietMotion.matches&&typeof navigator.vibrate==='function'){
        try{navigator.vibrate(key==='OK'?15:9)}catch{}
      }
    }else if(current){
      const remaining=64-(now-current.at);
      if(remaining<=0)reset(key);
      else current.timer=setTimeout(()=>reset(key),remaining)
    }
    if(audible)click(model,key,!down)
  }
  return {
    change,
    sample:model=>click(model,'OK',false),
    clear(){for(const key of keys.keys())reset(key)}
  }
})();
