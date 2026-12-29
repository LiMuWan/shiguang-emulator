'use strict';
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const isOpen=a=>a===active&&!a.stopping;
function ready(a){
  if(!isOpen(a)||a.live)return;
  a.live=true;clearTimeout(a.watchdog);a.message.remove();
  if(a.game.kind!=='symapp')change(a.game,'played').catch(report)
}
async function problem(a,e){
  if(!isOpen(a))return;
  await leave();
  if(e.message?.includes('程序已退出'))toast(e.message);
  else modal('无法运行「'+title(a.game)+'」',e.message||String(e),[['关闭']])
}
async function play(g){
  if(!g||busy||active?.game.id===g.id)return;
  if(g.kind==='tool')return phoneApps.open(g.id);
  if(isSymbian(g)){
    if(active)return modal('切换应用','当前程序将退出，请先保存进度。',[['取消'],['退出并继续',async()=>{await leave();play(g)},'primary']]);
    if(g.symUid&&g.symState==='installed')return symbian.replay(g);
    return symbian.open(g)
  }
  if(g.kind==='apk')return android(g).catch(report);
  if(!['arcade','pal'].includes(g.kind)&&!state[g.kind])return prepare(g.kind,()=>play(g));
  if(g.kind==='jar'&&!g.builtin&&!g.last){
    return modal('打开本地 Java ME 游戏','「'+title(g)+'」将运行在独立 Java 进程中。仅打开你信任的程序。',[['取消'],['启动游戏',()=>start(g),'primary']])
  }
  return start(g)
}
async function start(g,target){
  if(busy)return;
  if(active)await leave();
  if(active||busy)return;
  releaseAll();busy=true;
  const a={game:g,events:[],saving:Promise.resolve(),message:el('div','screenMessage','正在启动 '+platform[g.kind]+'…')};
  active=a;screenBox.replaceChildren(a.message);gameView(true);renderGames();
  try{
    Object.assign(a,await request('/start',{id:g.id,model,install:g.kind==='apk',target}));
    busy=false;
    if(!isOpen(a))return;
    if(g.kind==='arcade'){
      const c=plane();screenBox.prepend(c);
      let best=g.score||0;
      a.arcade=new Arcade(g.id,c.getContext('2d'),score=>{
        if(score>best){best=score;change(g,'score',score).catch(report)}
      },best);
      c.onpointerdown=e=>{
        e.preventDefault();c.setPointerCapture(e.pointerId);
        const r=c.getBoundingClientRect(),dx=(e.clientX-r.left)/r.width-.5,dy=(e.clientY-r.top)/r.height-.5;
        let k=dy>.39?(dx<0?'LS':'RS'):a.arcade.over||Math.hypot(dx,dy)<.13?'OK':
          g.id==='snake'&&Math.abs(dy)>Math.abs(dx)?(dy>0?'D':'U'):dx<0?'L':'R';
        press('touch'+e.pointerId,k,e.pointerType==='touch')
      };
      c.onlostpointercapture=c.onpointercancel=c.onpointerup=e=>lift('touch'+e.pointerId);
      ready(a)
    }else if(g.kind==='mrp')await startMRP(a);
    else await stream(a)
  }catch(e){if(active===a){busy=false;await problem(a,e)}}
}
async function leave(){
  if(busy)return;
  releaseAll();
  const a=active;
  if(!a){home();return}
  busy=true;a.stopping=true;clearTimeout(a.watchdog);
  try{
    a.lastFrame?.close();if(a.local)a.local.close();
    if(a.arcade)a.arcade.close();
    if(a.port){
      const done=new Promise(r=>a.finish=r);
      a.port.postMessage({type:'close'});
      await Promise.race([done,wait(400)]);
      a.port.close();await a.saving
    }
    if(a.sid)await request('/stop',{sid:a.sid})
  }catch(e){report(e)}
  finally{active=null;busy=false;home();gameView(false);renderGames()}
}
async function startMRP(a){
  const assets=['vmrp.js','vmrp.wasm','fs/cfunction.ext','fs/mythroad/system/gb12.uc2','fs/mythroad/system/gb16.uc2'];
  const [runtime,game,saves]=await Promise.all([
    Promise.all(assets.map(name=>getRaw('/engine/'+name))),
    getRaw('/cartridge?sid='+a.sid),request('/restore?sid='+a.sid,null)
  ]);
  if(!isOpen(a))return;
  const guest=el('iframe'),channel=new MessageChannel();
  a.port=channel.port1;
  const failure=()=>problem(a,Error('MRP 引擎未能运行此游戏。请检查文件版本、浏览器及游戏所需插件。'));
  a.watchdog=setTimeout(failure,15000);
  a.port.onmessage=({data:m})=>{
    if(m.type==='closed'){a.finish?.();return}
    if(m.type==='save'){
      a.saving=a.saving.then(()=>request('/save',{id:a.game.id,files:m.files})).catch(()=>toast('存档写入失败'));return
    }
    if(!isOpen(a))return;
    if(m.type==='ready')ready(a);
    if(m.type==='focus')window.focus();
    if(m.type==='wheel'&&phoneWindow){
      const rect=guest.getBoundingClientRect();
      phoneWindow.wheel(m.delta,rect.left+m.x,rect.top+m.y)
    }
    if(m.type==='overflow'&&!a.warned){a.warned=true;toast('该游戏超出存档限制')}
    if(m.type==='exit')leave();
    if(m.type==='error')failure()
  };
  guest.title=title(a.game);guest.setAttribute('sandbox','allow-scripts');
  guest.addEventListener('load',()=>{
    if(isOpen(a))guest.contentWindow.postMessage({runtime,game,saves},'*',[channel.port2,game,...runtime])
  },{once:true});
  guest.src='/player.html';screenBox.prepend(guest)
}
function sendInput(a,event){
  if(!a.live||!isOpen(a))return;
  const prev=a.events.at(-1);
  if(event.down&&'x' in event&&prev?.down&&'x' in prev&&a.events.length>1)a.events.pop();
  a.events.push(event);
  if(!a.sending)dispatchBatch(a)
}
async function dispatchBatch(a){
  a.sending=true;
  try{
    while(isOpen(a)&&a.events.length)await request('/input',{sid:a.sid,events:a.events.splice(0,64)})
  }catch(e){if(isOpen(a))problem(a,e)}
  finally{a.sending=false}
}
function screenPosition(img){
  const r=img.getBoundingClientRect(),w=img.naturalWidth??img.width,h=img.naturalHeight??img.height;
  if(!w||!h)return;
  const s=Math.min(r.width/w,r.height/h);
  return e=>[(e.clientX-r.left-r.width/2)/(s*w)+.5,(e.clientY-r.top-r.height/2)/(s*h)+.5]
}
function coords(a,[u,v]){
  for(let n=0;n<(a.turn||0);n++)[u,v]=[v,1-u];
  return {x:Math.min(a.w-1,Math.max(0,Math.floor(u*a.w))),y:Math.min(a.h-1,Math.max(0,Math.floor(v*a.h)))}
}
function mappedTap(a,point){
  if(a.touching)return;
  const pos=coords(a,point);
  sendInput(a,{...pos,down:true});sendInput(a,{...pos,down:false})
}
function mapDialog(g){
  let a=active;if(!a?.live||a.game.id!==g.id)return;
  const key=el('select','resolution'),diagram=el('div','diagram'),picture=el('img'),dot=el('i');
  key.setAttribute('aria-label','需要映射的按键');
  let draft={...g.keys};
  for(const k of ['OK','U','D','L','R','LS','RS','CALL',...'0123456789*#']){
    const names={OK:'确定',U:'上',D:'下',L:'左',R:'右',LS:'左软键',RS:'右软键',CALL:'拨号'};
    key.add(new Option(names[k]||k,k))
  }
  function mark(){
    const p=draft[key.value];dot.hidden=!p;
    if(p){dot.style.left=p[0]*100+'%';dot.style.top=p[1]*100+'%'}
  }
  key.onchange=mark;picture.draggable=false;
  const img=$('#stream');
  const still=plane(img.width,img.height);
  if(!still.width||!still.height){toast('等待游戏画面显示后重试');return}
  still.getContext('2d').drawImage(img,0,0);
  picture.src=still.toDataURL();
  picture.onclick=e=>{draft[key.value]=screenPosition(picture)(e);mark()};
  diagram.append(picture,dot);mark();
  const clear=btn('还原本键',()=>{delete draft[key.value];mark()},'clearKey');
  modal('安卓触屏映射',['选择一个按键，点击截图中的目标位置。可连续设置多个键，每次按下会模拟一次点按。',key,diagram,clear],
    [['取消'],['清空全部',()=>change(g,'keys',{})],['保存映射',()=>change(g,'keys',draft),'primary']])
}
function touchPoints(a,img){
  let finger=null,map;
  const touch=(e,down,cancel=false)=>{
    if(e.pointerId!==finger)return;
    if(!down){finger=null;a.touching=false}
    sendInput(a,{...coords(a,map(e)),down,cancel})
  };
  img.onpointerdown=e=>{
    e.preventDefault();if(finger!==null)return;
    map=screenPosition(img);
    if(!map||map(e).some(n=>n<0||n>1))return;
    finger=e.pointerId;a.touching=true;img.setPointerCapture(finger);touch(e,true)
  };
  img.onpointermove=e=>touch(e,true);
  img.onpointerup=e=>touch(e,false);
  img.onpointercancel=img.onlostpointercapture=e=>touch(e,false,true)
}
async function stream(a){
  const img=plane(1,1),display=img.getContext('2d',{alpha:false});
  img.id='stream';img.setAttribute('aria-label',title(a.game));
  screenBox.prepend(img);touchPoints(a,img);
  while(isOpen(a)){
    const t=performance.now();
    if(document.hidden){await wait(300);continue}
    const res=await request('/frame?sid='+a.sid+'&seen='+(a.seen||0),null,true);
    if(res.status===204){await wait(18);continue}
    if(res.headers.get('Content-Type').includes('json')){
      a.message.textContent=(await res.json()).wait||'正在载入…';await wait(100);continue
    }
    const b=await res.blob();
    if(!isOpen(a))return;
    const frame=await createImageBitmap(b);
    if(!isOpen(a)){frame.close();return}
    a.seen=res.headers.get('X-Frame');
    if(a.kind==='symbian'||a.kind==='pal'){
      a.lastFrame?.close();a.lastFrame=frame;
      a.paint=()=>{
        const t=a.turn||0;
        const w=t%2?frame.height:frame.width,h=t%2?frame.width:frame.height;
        if(img.width!==w||img.height!==h){img.width=w;img.height=h}
        display.save();display.translate(w/2,h/2);display.rotate(t*Math.PI/2);
        display.drawImage(frame,-frame.width/2,-frame.height/2);display.restore()
      };
      a.paint()
    }else{
      if(img.width!==frame.width||img.height!==frame.height){img.width=frame.width;img.height=frame.height}
      display.drawImage(frame,0,0);frame.close()
    }
    ready(a);await wait(Math.max(1,(a.kind==='apk'?44:33)-(performance.now()-t)))
  }
}
async function importGames(files){
  let good=0,old=0,errors=[],selected;
  for(const file of files){
    try{
      if(/\.jad$/i.test(file.name))throw Error('JAD 是描述文件，请直接选择 JAR');
      if(!/\.(mrp|jar|apk|sisx?|n-gage|zip)$/i.test(file.name))throw Error('支持 MRP、JAR、APK、SIS、SISX、.n-gage 和卡带 ZIP');
      const limit=/\.n-gage$/i.test(file.name)?512:/\.(apk|sisx?|zip)$/i.test(file.name)?256:32;
      if(file.size>limit*1024**2)throw Error('文件超过 '+limit+' MB');
      toast('正在检查 '+file.name);
      state=await request('/import?name='+encodeURIComponent(file.name),file);
      selected=state.selected;if(state.duplicate)old++;else good++
    }catch(e){errors.push(file.name+'　'+e.message)}
  }
  if(selected){
    if(view==='treasure'&&byId(selected)?.kind==='jar')treasure.select(selected);
    filter='all';favorite=false;position=0;$('#search').value='';renderGames();draw();
    $('.entry[data-id="'+selected+'"]')?.scrollIntoView({block:'nearest'})
  }
  const summary='已加入 '+good+' 款'+(old?'，库中已有 '+old+' 款':'');
  if(errors.length){$('#toast').hidden=true;modal('导入结果',summary+'\n\n'+errors.join('\n'),[['关闭']])}
  else toast(summary+(selected&&isSymbian(byId(selected))?' · 点选文件以打开塞班管理器':' · 选择游戏即可启动'))
}
function setupUI(){
  for(const id of ['full','gear','home','reset','zoom','focus','searchBtn','dismiss'])$('#'+id).innerHTML=svg(id);
  $('#add').insertAdjacentHTML('afterbegin',svg('add'));
  $('#home').onclick=()=>leave();
  $('#reset').onclick=async()=>{
    if(busy)return;
    const g=active?.game;if(!g){home();toast('已返回待机画面');return}
    await leave();if(g.kind==='symapp'||isSymbian(g))return symbian.replay(g);
    play(g)
  };
  $('#dismiss').onclick=closeDialog;
  $('#full').onclick=fullscreen;$('#sound').onclick=audioToggle;$('#gear').onclick=settings;
  $('#zoom').onclick=toggleZoom;$('#focus').onclick=toggleFocus;
  $('#searchBtn').onclick=()=>{
    let b=$('.search');b.hidden=!b.hidden;
    if(b.hidden){$('#search').value='';renderGames()}else $('#search').focus()
  };
  $('#search').oninput=renderGames;
  $('#search').onkeydown=e=>{if(e.key==='Escape')$('#searchBtn').click()};
  $('#favorites').onclick=()=>{favorite=!favorite;renderGames()};
  $('#add').onclick=()=>$('#files').click();
  $('#files').onchange=$('#jarFiles').onchange=e=>{
    const files=[...e.target.files];e.target.value='';
    if(e.target.id==='jarFiles'&&files.some(f=>!/[.]jar$/i.test(f.name)))return toast('百宝箱仅导入 JAR 文件');
    if(files.length)importGames(files)
  };
  window.ondragover=e=>{e.preventDefault();if(e.dataTransfer.types.includes('Files'))$('#drop').hidden=false};
  window.ondragleave=e=>{if(!e.relatedTarget)$('#drop').hidden=true};
  window.ondrop=e=>{e.preventDefault();$('#drop').hidden=true;if(e.dataTransfer.files.length)importGames([...e.dataTransfer.files])};
  document.addEventListener('click',e=>{if(e.detail&&document.activeElement?.matches('button'))document.activeElement.blur()});
  window.addEventListener('pagehide',()=>{
    if(active?.sid)fetch('/stop',{method:'POST',headers:{'X-Play':token},body:JSON.stringify({sid:active.sid}),keepalive:true}).catch(()=>{})
  })
}
async function init(){
  setupUI();state=await request('/state');
  devicePicker.init(state.devices);
  fitPhone(devicePicker.get(state.prefs.model)?.id||'nokia');renderGames();
  setInterval(()=>{if(!active&&view==='home')draw()},5000);
  setInterval(()=>request('/ping').catch(()=>toast('服务已断开，请重新启动模拟器')),15000)
}
init().catch(e=>modal('未能启动',e.message,[['重试',()=>location.reload()]]));
