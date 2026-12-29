// WebView2 hosts the library and the game in one document. Changing the OS
// window must never restart a cartridge or replace the active screen.
'use strict';
const phoneWindow=(()=>{
  const bridge=window.shiguangDesktop && window.chrome?.webview;
  if(!bridge)return null;
  const send=(type,fields={})=>bridge.postMessage({type,...fields});
  const root=document.documentElement;
  let floating=false,full=false,current=null,lastMode='',gesture;
  const pin=$('#pin'),badge=$('#pinNotice');
  const pinned=()=>state.prefs.pin===true;
  let badgeTimer;
  function paintPin(){
    pin.setAttribute('aria-pressed',String(pinned()));
    pin.title=(pinned()?'取消游戏置顶':'游戏时保持手机置顶')+'（P）'
  }
  function togglePin(){
    const on=!pinned();
    savePrefs({pin:on});
    if(!floating)return;
    send('pin',{pinned:on});
    badge.replaceChildren(pin.querySelector('svg').cloneNode(true),on?'已置顶':'已取消置顶');
    badge.hidden=false;
    clearTimeout(badgeTimer);
    badgeTimer=setTimeout(()=>badge.hidden=true,1200)
  }
  $('#desktopPrefs').hidden=false;
  pin.onclick=togglePin;
  const sync=()=>{
    if(current!==active){current=active;full=false}
    floating=!!active&&focusMode&&!zoom&&!full;
    root.classList.toggle('floating',floating);
    const mode=floating?model:full?'full':'window';
    if(mode===lastMode)return;
    finish();
    if(floating)send('phone',{...phoneOutline(model),pinned:pinned()});
    else {badge.hidden=true;send(mode)}
    lastMode=mode
  };
  function resize(scale,x=.5,y=.5){
    if(floating&&!gesture)send('zoom',{scale,x,y})
  }
  function wheel(delta,x,y){
    if(!floating||!delta||gesture)return;
    resize(Math.exp(-Math.max(-180,Math.min(180,delta))*.00088),x/innerWidth,y/innerHeight)
  }
  document.addEventListener('wheel',e=>{
    if(!floating||$('#modal').open)return;
    e.preventDefault();
    wheel(e.deltaY*(e.deltaMode?32:1),e.clientX,e.clientY)
  },{passive:false,capture:true});
  function point(e){
    return {x:Math.round(e.screenX*gesture.dpi),y:Math.round(e.screenY*gesture.dpi)}
  }
  const host=$('#host');
  host.addEventListener('pointerdown',e=>{
    if(!floating||gesture||!e.isPrimary||$('#modal').open)return;
    const body=e.target.closest('.k21-handset');
    if(!body||e.button!==0||e.target.closest('[data-key],[data-hardware],.lcd'))return;
    e.preventDefault();
    const resize=e.target.closest('.bottom-edge');
    body.setPointerCapture(e.pointerId);
    gesture={id:e.pointerId,body,dpi:devicePixelRatio};
    root.classList.add(resize?'sizing':'moving');
    send(resize?'resize':'drag',point(e))
  },true);
  host.addEventListener('pointermove',e=>{
    if(gesture?.id===e.pointerId)send('move',point(e))
  });
  function finish(e){
    if(!gesture||(e&&e.pointerId!==gesture.id))return;
    const {id,body}=gesture;
    gesture=null;
    if(body.hasPointerCapture(id))body.releasePointerCapture(id);
    root.classList.remove('moving','sizing');
    send('end')
  }
  for(const ev of ['pointerup','pointercancel','lostpointercapture'])window.addEventListener(ev,finish);
  window.addEventListener('blur',()=>finish());
  host.addEventListener('pointerup',e=>{
    if(floating&&e.button===2&&!gesture&&!$('#modal').open&&!e.target.closest('.lcd,[data-key],[data-hardware]'))toggleFocus()
  });
  // Double-click the earpiece strip without putting any buttons over the game.
  host.addEventListener('dblclick',e=>{
    if(!floating||e.button!==0||$('#modal').open||!e.target.closest('.k21-handset'))return;
    if(e.clientY<lcd.getBoundingClientRect().top)togglePin()
  });
  document.addEventListener('keydown',e=>{
    if(e.target.matches('input,textarea')||$('#modal').open||e.metaKey||e.altKey)return;
    if(e.code==='KeyP'&&!e.ctrlKey&&(floating||(!focusMode&&!full))){
      e.preventDefault();
      if(!e.repeat)togglePin();
      return
    }
    if(full&&e.code==='Escape'){
      e.preventDefault();e.stopImmediatePropagation();full=false;sync();return
    }
    if(!floating)return;
    const bigger=e.key==='+'||e.code==='Equal'||e.code==='NumpadAdd';
    const smaller=e.key==='-'||e.code==='Minus'||e.code==='NumpadSubtract';
    if(bigger||smaller){e.preventDefault();resize(bigger?1.1:1/1.1)}
    else if(e.ctrlKey&&e.key==='0'){e.preventDefault();send('center')}
  },true);
  bridge.addEventListener('message',async e=>{
    if(e.data!=='close')return;
    try{if(active)await leave();await pendingPrefs}finally{send('closed')}
  });
  // The edge is inside the metal rim, below all key hitboxes.
  function mount(){
    const body=host.querySelector('.k21-handset');
    body.append(el('div','bottom-edge'));
    const id=model;
    if(window.requestIdleCallback)requestIdleCallback(()=>phoneOutline(id),{timeout:500})
  }
  $('#focus').title='显示工具或返回桌面手机 H';
  const hint=el('div','window-hint');
  hint.append(el('span','','拖动机身 · 滚轮缩放'),el('kbd','','±'));
  $('.keys').append(hint);
  return {sync,mount,wheel,paintPin,fullscreen(){full=!full;sync()}}
})();
