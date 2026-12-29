'use strict';
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const token=$('[name=play]').content;
const ico={
  sound:'<path d="M3 9h4l5-4v14l-5-4H3zM16 8q4 4 0 8M19 5q7 7 0 14"/>',
  mute:'<path d="M3 9h4l5-4v14l-5-4H3zM16 9l6 6m0-6-6 6"/>',
  gear:'<path d="M9 4l1-2h4l1 2 2 1 2-.2 2.4 4L20 11v2l1.4 2.2-2.4 4-2-.2-2 1-1 2h-4l-1-2-2-1-2 .2-2.4-4L4 13v-2L2.6 8.8l2.4-4L7 5z"/><circle cx="12" cy="12" r="3.3"/>',
  full:'<path d="M3 9V3h6m6 0h6v6m0 6v6h-6M9 21H3v-6"/>',
  home:'<path d="M3 10l9-7 9 7v10H14v-7h-4v7H3z"/>',
  reset:'<path d="M3 11a9 9 0 1 1 3 8M3 4v7h7"/>',
  zoom:'<circle cx="10.5" cy="10.5" r="7.5"/><path d="M16 16l5 5M7.5 10.5h6M10.5 7.5v6"/>',
  focus:'<rect x="2.5" y="4.5" width="19" height="15" rx="2"/><path d="M8 5v14M16 5v14"/>',
  searchBtn:'<circle cx="10.5" cy="10.5" r="7.5"/><path d="M16 16l5 5"/>',
  favorites:'<path d="M12 20.5S2 14.3 2 8.7C2 3 9 1.2 12 6.2 15 1.2 22 3 22 8.7 22 14.3 12 20.5 12 20.5Z"/>',
  fav:'<path fill="currentColor" d="M12 20.5S2 14.3 2 8.7C2 3 9 1.2 12 6.2 15 1.2 22 3 22 8.7 22 14.3 12 20.5 12 20.5Z"/>',
  play:'<path fill="currentColor" d="M6 3l14 9-14 9z"/>',
  add:'<path d="M3 12h18M12 3v18"/>',dismiss:'<path d="M5 5l14 14M19 5L5 19"/>',
  check:'<path d="M4 12l5 5L20 6"/>',more:'<path stroke-width="3.7" d="M12 5h.01M12 12h.01M12 19h.01"/>'
};
function svg(id){return '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+ico[id]+'</svg>'}
function el(tag,cls='',text=''){const node=document.createElement(tag);node.className=cls;node.textContent=text;return node}
function btn(text,action,cls=''){let b=el('button',cls,text);b.onclick=action;return b}
function icon(id,label,action,cls=''){let b=btn('',action,cls);b.title=label;b.setAttribute('aria-label',label);b.innerHTML=svg(id);return b}
const byId=id=>state.games.find(g=>g.id===id);
const title=g=>g.name||g.title;
const platform={pal:'SDLPAL · 中文兼容版',mrp:'MRP',jar:'Java ME',apk:'Android',arcade:'内置游戏',sis:'Symbian · SIS',sisx:'Symbian · SISX','n-gage':'N-Gage 2.0',zip:'N-Gage 一代',tool:'手机应用'};
const isSymbian=g=>['sis','sisx','n-gage','zip'].includes(g.kind);
const screenBox=el('div');screenBox.id='screen';
const desktop=plane(),ctx=desktop.getContext('2d');
let state={games:[],prefs:{}},model='nokia',filter='all',favorite=false,view='home',position=0,lcd;
let active=null,busy=false,zoom=false,focusMode=false,notice;
function toast(t){clearTimeout(notice);$('#toast').hidden=false;$('#toast').textContent=t;notice=setTimeout(()=>$('#toast').hidden=true,3000)}
async function request(path,body={},binary=false){
  const args={headers:{'X-Play':token}};
  if(body!==null){args.method='POST';args.body=body instanceof File?body:JSON.stringify(body)}
  const res=await fetch(path,args);
  if(!res.ok){let problem=await res.json().catch(()=>({}));throw Error(problem.error||'本地服务连接失败，请重新打开模拟器')}
  return binary?res:res.json()
}
const getRaw=async path=>(await request(path,null,true)).arrayBuffer();
const report=e=>toast(e.message||String(e));
function modal(title,content,actions=[]){
  releaseAll();
  const dlg=$('#modal');$('#caption').textContent=title;
  $('#content').replaceChildren(...(Array.isArray(content)?content:[content]));
  $('#actions').replaceChildren(...actions.map(([t,f,cl])=>btn(t,()=>{dlg.close();if(f)Promise.resolve().then(f).catch(report)},cl)));
  if(!dlg.open)dlg.showModal()
}
function closeDialog(){$('#modal').close()}
// Keep a rapid series of toggles in order even if a game is updating its history.
let pendingPrefs=Promise.resolve();
function savePrefs(patch){
  Object.assign(state.prefs,patch);appearance();
  pendingPrefs=pendingPrefs.then(()=>request('/preferences',patch)).catch(report)
}
function soundEnabled(){return state.prefs.sound!==false}
function appearance(){
  phoneWindow?.paintPin();
  const sound=$('#sound');
  sound.innerHTML=svg(soundEnabled()?'sound':'mute');
  sound.classList.toggle('on',soundEnabled());
  sound.setAttribute('aria-pressed',String(soundEnabled()));
  sound.title=(soundEnabled()?'关闭':'开启')+'按键音 M';
  screenBox.classList.toggle('pixel',state.prefs.pixel!==false)
}
function audioToggle(){
  savePrefs({sound:!soundEnabled()});
  if(soundEnabled())keyFeedback.sample(model)
}
function immersion(){
  document.body.classList.toggle('playing',!!active);
  document.body.classList.toggle('focus',focusMode);
  document.body.classList.toggle('zoom',zoom);
  $('#zoom').classList.toggle('on',zoom);$('#focus').classList.toggle('on',focusMode);
  const dest=zoom?$('#zoomHost'):lcd;
  if(screenBox.parentNode!==dest){
    if(screenBox.isConnected&&dest.moveBefore)dest.moveBefore(screenBox,null);
    else dest.append(screenBox)
  }
  const spec=devicePicker.get(model),ratio=spec.width/spec.height;
  screenBox.style.setProperty('--size',ratio);
  screenBox.style.setProperty('--ratio',ratio*100+'cqh');
  phoneWindow?.sync()
}
function gameView(playing){
  devicePicker.close();
  // Enter with a complete phone even if the launcher was previously zoomed.
  zoom=false;focusMode=playing;
  clearTimeout(notice);$('#toast').hidden=true;
  if(playing)document.activeElement?.blur();
  immersion();
  if(playing)window.scrollTo(0,0)
}
function fitPhone(id){
  keyFeedback.clear();
  model=id;lcd=mountPhone($('#host'),id);phoneWindow?.mount();immersion();appearance();
  devicePicker.display(id);
  if(!active)draw()
}
function selectPhone(id){
  if(id===model||busy)return;
  releaseAll();
  if(active?.game.kind==='mrp'){
    const g=active.game;
    return modal('切换机型','MRP 游戏需要重新加载。未在游戏内保存的进度可能丢失。',[['取消'],['换机并重开',async()=>{await leave();fitPhone(id);savePrefs({model:id});play(g)},'primary']])
  }
  fitPhone(id);savePrefs({model:id});
  if(active?.game.kind==='jar')toast('继续使用当前游戏分辨率，重启后按新机型适配')
}
function games(){
  const q=$('#search').value.trim().toLowerCase();
  return state.games.filter(g=>(filter==='all'||filter===g.kind||filter==='symbian'&&isSymbian(g))&&(!favorite||g.favorite)&&(title(g)+' '+platform[g.kind]).toLowerCase().includes(q))
}
function change(g,action,value){
  return request('/change',{id:g.id,action,value}).then(resp=>{state.games=resp.games;renderGames();draw()})
}
function menu(g){
  const name=el('input');name.type='text';name.value=title(g);name.maxLength=48;name.setAttribute('aria-label','游戏名');
  const items=[['保存名称',()=>change(g,'rename',name.value)], [g.favorite?'取消收藏':'加入收藏',()=>change(g,'favorite')]];
  if(g.kind==='jar')items.push(['屏幕尺寸',()=>chooseSize(g)]);
  if(g.kind==='apk'&&active?.game.id===g.id&&active.live)items.push(['触屏映射',()=>mapDialog(g)]);
  if(!g.builtin)items.push(['移出库',()=>modal('移出游戏库','将删除「'+title(g)+'」的导入副本，保留原文件、存档及已装到虚拟机的应用。',[['取消'],['确认移除',()=>change(g,'delete'),'danger']]),'danger']);
  items.push([isSymbian(g)?'管理安装包':'开始游戏',()=>isSymbian(g)?symbian.open(g):play(g),'primary']);
  modal('游戏详情',[name,'\n'+platform[g.kind]+'  ·  '+(g.kind==='pal'?'本机安装':g.builtin?'随附示例':'本地导入')+'\n'+g.hint+(g.last?'\n上次打开　'+new Date(g.last).toLocaleString('zh-CN'):'')+(g.score?'\n最佳成绩　'+g.score:'')],items)
}
function chooseSize(g){
  const select=el('select','resolution');
  select.setAttribute('aria-label','游戏屏幕尺寸');
  for(const size of ['auto','128x128','128x160','176x208','176x220','208x208','240x320','320x240','360x640','480x640']){
    select.add(new Option(size==='auto'?'跟随机型':size.replace('x',' × '),size))
  }
  select.value=g.size||'auto';
  modal('Java 游戏屏幕',['为「'+title(g)+'」选择游戏原始分辨率。重启游戏后生效，画面将等比缩放。',select],
    [['取消'],['保存尺寸',async()=>{await change(g,'size',select.value);toast('已保存，下次启动生效')},'primary']])
}
function renderGames(){
  $('#favorites').classList.toggle('on',favorite);
  $('#favorites').innerHTML=svg(favorite?'fav':'favorites');
  $('#filters').replaceChildren(...[['all','全部'],['mrp','MRP'],['jar','Java'],['apk','安卓'],['symbian','塞班']].map(([id,t])=>btn(t,()=>{filter=id;renderGames()},id===filter?'active':'')));
  let list=games(),slot=$('#games');
  $('#amount').textContent=list.length;slot.replaceChildren();
  if(!list.length)slot.append(el('div','empty',favorite?'在游戏右侧的更多菜单中收藏':'没有匹配的游戏'));
  for(const g of list){
    const curr=active?.game.id===g.id,row=el('div','entry'+(curr?' current':'')),start=()=>play(g);
    row.dataset.id=g.id;
    const open=btn('',start,'row'),art=cover(g.art),meta=el('span','label'),small=el('em','',platform[g.kind]+(curr?' · 运行中':''));
    if(isSymbian(g))small.append(' · '+(g.symState==='installed'?'曾安装':g.symState==='staged'?'已传入':g.kind==='zip'?'卡带':'安装包'));
    art.className='art';if(g.favorite)small.insertAdjacentHTML('beforeend',svg('fav'));
    meta.append(el('b','',title(g)),small);open.append(art,meta);
    row.append(open,icon(curr?'home':'play',curr?'退出游戏':'运行 '+title(g),curr?leave:start,'play'),icon('more','管理 '+title(g),()=>menu(g),'more'));
    slot.append(row)
  }
}
async function prepare(kind,after){
  const info=kind==='jar'?'首次准备将下载缺少的 Java 17 和 MicroEmulator 组件，最多约 45 MB。已有校验通过的离线包会优先使用。':'将从 vmrp 项目主页下载约 6 MB 的 WebAssembly 引擎、必要字体和运行组件。';
  modal('准备 '+platform[kind]+' 环境',info+'仅写入本机用户缓存，下载后校验文件。',[['取消'],['准备环境',async()=>{
    toast('正在准备运行环境，请稍候…');
    try{state=await request('/prepare',{kind});toast('运行环境已就绪');if(after)after()}
    catch(e){modal('准备未完成',e.message+'\n请检查网络或按说明离线准备。',[['关闭']])}
  },'primary']])
}
async function android(g){
  toast('正在查找安卓虚拟设备…');
  let a=await request('/android'); clearTimeout(notice);$('#toast').hidden=true;
  if(!a.ready){
    const items=[['关闭'],['重新检测',()=>android(g)]];
    for(const name of a.avds||[])items.push(['启动 '+name,async()=>{await request('/boot',{name});modal('虚拟机正在开机','等安卓桌面出现后再重新检测。此入口使用临时实例，需长期存档时请从 Android Studio 手动打开。',[['关闭'],['重新检测',()=>android(g),'primary']])},'primary']);
    const how=el('a','','查看 Android 官方虚拟设备设置指南');
    how.href='https://developer.android.com/studio/run/managing-avds?hl=zh-cn';how.target='_blank';how.rel='noreferrer noopener';
    modal('安卓运行环境',[a.message+'\n\n在 Android Studio 的 Device Manager 中建立专用的游戏设备，启动一台并解锁。建议选 Android 13、低分辨率手机。只连接本机 AVD，不会安装到真实手机。\n\n',how],items);return
  }
  if(!g)return modal('安卓运行环境','已识别本机虚拟设备 '+a.running.join('、')+'。',[['知道了']]);
  modal('安装到安卓虚拟设备','将尝试在 '+a.running.join('、')+' 安装并运行「'+title(g)+'」。画面会显示虚拟机上的通知。请仅运行可信的 APK。',[['取消'],['安装并启动',()=>start(g,a.target),'primary']])
}
function settings(){
  const rows=[];
  function option(name,info,act,f){
    const row=el('div','setting'),description=el('div','',name);description.append(el('small','',info));
    row.append(description,btn(act,()=>{closeDialog();Promise.resolve().then(f).catch(report)}));rows.push(row)
  }
  option('按键音','按下和松开音效，按 M 切换',soundEnabled()?'关闭':'开启',()=>{audioToggle();settings()});
  option('像素显示','桌面、内置与 Java 游戏',state.prefs.pixel!==false?'改为平滑':'改为锐利',()=>{savePrefs({pixel:state.prefs.pixel===false});settings()});
  for(const kind of ['mrp','jar'])option(platform[kind],state[kind]?'本机引擎已安装':'需准备本地运行环境',state[kind]?'查看':'准备',()=>state[kind]?modal(platform[kind],kind==='jar'?'MicroEmulator · MIDP 游戏支持取决于所用 API。仅运行信任的 JAR。':'vmrp · 240 × 320。游戏专用插件、付费接口和旧网络服务不随附。',[['返回',settings]]):prepare(kind,settings));
  option('Android','需要 Android Studio AVD','检测',()=>android());
  option('Symbian','SIS、SISX 与 N-Gage','管理',()=>symbian.open());
  const guide=phoneWindow?'拖动机身移动，滚轮、加减键或拖动底边等比缩放。Ctrl + 0 居中并恢复大小。按 P 开关置顶，仅对桌面手机生效。按 H 或右击外壳打开工具，再按 H 回到手机。':'游戏打开后只显示手机。按 H 或双击机身外的空白处显示或隐藏工具。';
  option('操作说明',phoneWindow?'桌面拖动与缩放、快捷键、存档':'快捷键与存档位置','查看',()=>modal('按键与游戏库',guide+'Esc 或红色挂机键退出游戏，返回游戏库。\n\n方向键 / WASD 移动，Enter / 空格确认，Q、E 对应左右软键，C 是绿键。数字键、* 与 # 可直接输入。按 M 切换按键音，Z 放大屏幕，F 全屏。\n\n游戏库位于 %LOCALAPPDATA%\\ShiguangPlay。模拟器不含官方系统或商用游戏。Java 与 MRP 的音频、插件和联网兼容性有限。',[['返回',settings]]));
  modal('模拟器设置',rows,[['完成',null,'primary']])
}
function draw(){
  if(active)return;
  screenBox.replaceChildren(desktop);
  if(view==='apps')return phoneApps.draw(ctx);
  if(view==='treasure')return treasure.paint(ctx);
  position=Math.min(position,state.games.length-1);
  if(view==='home')phoneHome(ctx,model);
  else phoneMenu(ctx,model,state.games,position)
}
function home(){
  view='home';draw()
}
function desktopKey(k){
  if(view==='home'){
    if(k==='RS'||k==='0'){phoneApps.show();return}
    if(k==='CALL'||k==='OK'||k==='LS'||['U','D','L','R'].includes(k)){view='games';position=0;draw();return}
  }
  if(view==='apps')return phoneApps.key(k);
  if(view==='treasure')return treasure.key(k);
  if(k==='RS')return home();
  if(k==='U'||k==='L')position=(position+state.games.length-1)%state.games.length;
  if(k==='D'||k==='R')position=(position+1)%state.games.length;
  if(['LS','OK','CALL'].includes(k))play(state.games[position]);
  if(/^[1-9]$/.test(k)&&state.games[Number(k)-1])play(state.games[Number(k)-1]);
  draw()
}
const held=new Map();
function edge(k,down,touch=false,silent=false){
  keyFeedback.change(k,down,model,!silent&&soundEnabled(),touch);
  if(busy)return;
  if(k==='END'){if(down)leave();return}
  if(['MENU','PLAYER','STOP','PREV','NEXT'].includes(k)){
    if(k==='MENU'){
      if(down){if(active)toggleFocus();else if(view==='apps')home();else phoneApps.show()}
    }else if(active?.game.id==='music')active.local.key(({PLAYER:'OK',STOP:'STOP',PREV:'L',NEXT:'R'})[k],down);
    else if(k==='PLAYER'&&down&&!active)phoneApps.open('music');
    return
  }
  if(active){
    if(active.local){active.local.key(k,down);return}
    if((active.kind==='symbian'||active.kind==='pal')&&active.turn&&['U','R','D','L'].includes(k)){
      const dirs=['U','R','D','L'];
      k=dirs[(dirs.indexOf(k)+4-active.turn)%4]
    }
    if(active.arcade&&k==='RS'){if(down)leave();return}
    if(active.arcade)active.arcade.key(k,down);
    else if(active.port)active.port.postMessage({type:'key',key:k,down});
    else if(active.game.kind==='apk'&&byId(active.game.id)?.keys?.[k]){
      if(down)mappedTap(active,byId(active.game.id).keys[k])
    }
    else if(active.game.kind!=='mrp')sendInput(active,{key:k,down})
  }else if(down)desktopKey(k)
}
function press(source,k,touch=false){
  if(!k||held.has(source)||$('#modal').open)return;
  let first=![...held.values()].includes(k);held.set(source,k);
  if(first)edge(k,true,touch)
}
function lift(source,silent=false){
  let k=held.get(source);if(!k)return;
  held.delete(source);if(![...held.values()].includes(k))edge(k,false,false,silent)
}
function releaseAll(){for(const k of [...held.keys()])lift(k,true)}
function cancelInput(){releaseAll();keyFeedback.clear()}
function keyFor(e){
  if(/^[0-9*#]$/.test(e.key))return e.key;
  return {ArrowLeft:'L',ArrowRight:'R',ArrowUp:'U',ArrowDown:'D',KeyW:'U',KeyS:'D',KeyA:'L',KeyD:'R',Enter:'OK',NumpadEnter:'OK',Space:'OK',KeyQ:'LS',KeyE:'RS',Backspace:'RS',Escape:'END',End:'END',KeyC:'CALL',NumpadMultiply:'*',NumpadDivide:'#'}[e.code]
}
function toggleZoom(){
  if(active?.port&&!Element.prototype.moveBefore)return toast('浏览器版本较低，请在启动前切换缩放');
  zoom=!zoom;immersion()
}
function toggleFocus(){
  focusMode=!focusMode;
  if(focusMode&&active)document.activeElement?.blur();
  immersion()
}
function fullscreen(){
  if(phoneWindow)return phoneWindow.fullscreen();
  (document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()).catch(report)
}
window.addEventListener('keydown',e=>{
  if(e.target.matches('input,textarea')||$('#modal').open||e.ctrlKey||e.metaKey||e.altKey)return;
  if((e.key==='Enter'||e.code==='Space')&&e.target.matches('button:focus-visible')&&!e.target.closest('#host'))return;
  if(e.code==='KeyR'&&['symbian','pal'].includes(active?.kind)){
    e.preventDefault();if(!e.repeat){releaseAll();active.turn=((active.turn||0)+1)%4;active.paint?.()}return
  }
  const k=keyFor(e);
  if(k){e.preventDefault();if(!e.repeat)press('key'+e.code,k)}
  else if(!e.repeat)({KeyZ:toggleZoom,KeyH:toggleFocus,KeyF:fullscreen,KeyM:audioToggle})[e.code]?.()
});
window.addEventListener('keyup',e=>lift('key'+e.code));
window.addEventListener('blur',cancelInput);
document.addEventListener('visibilitychange',()=>{if(document.hidden){cancelInput();if(active?.arcade)active.arcade.paused=true}});
$('#host').addEventListener('pointerdown',e=>{
  let b=e.target.closest('[data-key],[data-hardware]');if(!b||e.button!==0)return;
  e.preventDefault();b.setPointerCapture(e.pointerId);press('ptr'+e.pointerId,b.dataset.key||b.dataset.hardware,e.pointerType==='touch')
});
for(const ev of ['pointerup','pointercancel','lostpointercapture'])window.addEventListener(ev,e=>lift('ptr'+e.pointerId,ev!=='pointerup'));
// A tool-free play surface still needs a way back for mouse-only and touch users.
let lastBackgroundTap=null;
document.addEventListener('pointerdown',e=>{
  const last=lastBackgroundTap;
  lastBackgroundTap=null;
  if(!active||!e.isPrimary||e.button!==0||$('#modal').open||
     !e.target.closest('.stage')||e.target.closest('.k21-handset,#screen,#controls'))return;
  if(last&&last.id===active.sid&&e.timeStamp-last.time<390&&Math.hypot(e.clientX-last.x,e.clientY-last.y)<24){
    e.preventDefault();toggleFocus()
  }else lastBackgroundTap={id:active.sid,time:e.timeStamp,x:e.clientX,y:e.clientY}
});
desktop.onpointerdown=e=>{
  e.preventDefault();const r=desktop.getBoundingClientRect(),x=(e.clientX-r.left)*240/r.width,y=(e.clientY-r.top)*320/r.height;
  if(view==='apps')return phoneApps.tap(x,y);
  if(view==='treasure')return treasure.tap(x,y);
  if(y>281)desktopKey(x<80?'LS':x<160?'OK':'RS');
  else if(view==='home')desktopKey('OK');
  else if(y>=43){
    const idx=Math.max(0,Math.min(position-2,state.games.length-5))+Math.floor((y-43)/48);
    if(idx<state.games.length){position=idx;play(state.games[idx])}
  }
}
