'use strict';
// Phone menu and local apps share the handset, its input map and the pin/zoom controls.
const phoneApps=(()=>{
  const tiles=[
    ['games','游戏库','#1c96d2','#0e4177'],['symbian','塞班','#6cbaec','#16489a'],['ngage','N-Gage','#91c75c','#226339'],
    ['music','音乐','#fb956c','#b02c51'],['qq','QQ','#61caff','#1161b9'],['calc','计算器','#98a3ad','#3b4857'],
    ['calendar','日历','#ffb86e','#d34d2d'],['watch','秒表','#6ec9c5','#186174'],['settings','设置','#c5b3ec','#594596']
  ];
  const icons=new Map();
  function iconFor([id,name,light,dark]){
    if(icons.has(id))return icons.get(id);
    const icon=plane(96,96),c=icon.getContext('2d');
    c.scale(2,2);
    const rect=(x,y,w,h,r,fill)=>{
      c.fillStyle=fill;c.beginPath();c.roundRect(x,y,w,h,r);c.fill()
    };
    const line=(p,w=2.3,col='#fff')=>{
      c.strokeStyle=col;c.lineWidth=w;c.lineCap='round';c.lineJoin='round';c.stroke(new Path2D(p))
    };
    const grad=c.createLinearGradient(0,0,0,48);
    grad.addColorStop(0,light);grad.addColorStop(1,dark);
    rect(1,1,46,46,12,dark);rect(1,1,46,44,12,grad);
    rect(3,2,42,20,11,'#ffffff19');
    if(id==='games'){
      rect(7,16,34,18,8,'#fff');line('M12 25h10M17 20v10',2.8,dark);
      rect(28,24,4,4,2,light);rect(33,20,4,4,2,dark)
    }else if(id==='music'){
      line('M18 32V16L34 12V28M18 20L34 16',3);
      rect(9,29,10,7,4,'white');rect(25,25,10,7,4,'white')
    }else if(id==='qq'){
      rect(8,11,32,23,9,'white');line('M16 33l-3 5 11-6',2.8);
      for(const x of [15,22,29])rect(x,21,4,4,2,dark)
    }else if(id==='calendar'){
      rect(9,12,30,26,4,'white');rect(9,12,30,7,3,'#974127');
      line('M16 10v6M32 10v6');label(c,String(new Date().getDate()),24,28,15,dark)
    }else if(id==='calc'){
      rect(11,8,26,32,4,'#f8ffff');rect(14,11,20,7,1,dark);
      for(let i=0;i<9;i++)rect(14+i%3*7,21+Math.floor(i/3)*6,5,4,1,i===8?'#f75e28':dark)
    }else if(id==='watch'){
      line('M20 9h8M24 9v4M34 16l3-3M24 19v7l6 3');
      c.beginPath();c.arc(24,26,12,0,Math.PI*2);c.stroke()
    }else if(id==='settings'){
      c.translate(24,24);for(let i=0;i<8;i++){rect(-2.5,-16,5,8,1,'white');c.rotate(Math.PI/4)}
      rect(-12,-12,24,24,12,'white');rect(-6,-6,12,12,6,dark)
    }else{
      label(c,id==='ngage'?'N':'S',24,24,29,'white');
      rect(15,39,18,1.5,1,'#ffffffa0')
    }
    icons.set(id,icon);return icon
  }
  let selected=0;
  function paint(c){
    c.save();
    c.imageSmoothingEnabled=true;
    c.drawImage(wallpapers[model],0,0,240,320);
    box(c,0,0,240,320,'#0a1424bc');box(c,0,0,240,34,'#06142f88');
    label(c,'应用程序',12,17,16,'#fff','left');
    label(c,(selected+1)+' / 9',227,17,13,'#cfe8ff','right');
    for(let i=0;i<tiles.length;i++){
      const x=42+i%3*78,y=40+Math.floor(i/3)*81;
      if(i===selected){
        c.beginPath();c.roundRect(x-35,y,70,78,8);
        c.fillStyle='#7bc7ff66';c.fill();c.strokeStyle='#b4e7ff';c.lineWidth=1;c.stroke()
      }
      c.drawImage(iconFor(tiles[i]),x-22,y+7,44,44);
      label(c,tiles[i][1],x,y+63,14,'white','center','Arial',i===selected)
    }
    soft(c,'打开','选择','返回',model);c.restore()
  }
  function onStandby(task){
    if(busy)return;
    if(!active)return task();
    modal('切换应用','当前程序将退出。请先在游戏中保存进度。',[['取消'],['退出并继续',async()=>{await leave();task()},'primary']])
  }
  function show(){onStandby(()=>{view='apps';draw()})}
  function qq(){
    const packages=state.games.filter(g=>/(?:qq|腾讯即时通信)/i.test(title(g)+' '+g.hint)&&['apk','sis','sisx','jar'].includes(g.kind));
    const note=el('div','qq-note','拾光不收集 QQ 账号或密码。请只在腾讯官方客户端中登录。');
    const link=el('a','external','前往腾讯官方下载页 ↗');
    link.target='_blank';link.rel='noopener noreferrer';link.href='https://im.qq.com/download/';
    const items=[['关闭'],['导入客户端',()=>$('#files').click()]];
    const body=[window.shiguangQQ?'可以打开已安装的 Windows QQ。':'未检测到标准安装目录中的 Windows QQ。',link];
    if(packages.length){
      body.push('库中的 QQ 相关安装包');
      for(const g of packages)body.push(btn(title(g)+' · '+platform[g.kind],()=>{closeDialog();play(g)},'sym-row'))
    }
    body.push('老客户端可通过对应引擎尝试启动，无法保证仍能连接腾讯服务。',note);
    if(window.shiguangQQ)items.push(['打开电脑 QQ',()=>window.chrome.webview.postMessage({type:'qq'}),'primary']);
    modal('QQ 客户端',body,items)
  }
  function open(id){
    if(id==='symbian'||id==='ngage')return symbian.open(null,id==='ngage');
    if(id==='qq')return qq();
    if(id==='settings')return settings();
    onStandby(()=>{
      if(id==='games'){view='games';position=0;draw();return}
      const canvas=plane(),game={id,kind:'tool',title:tiles.find(t=>t[0]===id)[1]};
      releaseAll();
      const local=id==='music'?musicPlayer(canvas,leave):phoneUtility(id,canvas,leave);
      active={game,live:true,local};screenBox.replaceChildren(canvas);gameView(true);renderGames()
    })
  }
  function key(k){
    if(k==='RS'||k==='0')return home();
    if(/^[1-9]$/.test(k)){selected=Number(k)-1;return open(tiles[selected][0])}
    if(['LS','OK','CALL'].includes(k))return open(tiles[selected][0]);
    selected=(selected+({U:-3,D:3,L:-1,R:1}[k]||0)+9)%9;draw()
  }
  function tap(x,y){
    if(y>=285)return key(x>160?'RS':'OK');
    if(y<38)return;
    const index=Math.min(2,Math.floor((y-38)/81))*3+Math.min(2,Math.floor(x/80));
    selected=index;draw();open(tiles[index][0])
  }
  for(const t of tiles.slice(1,5)){
    const b=btn('',()=>open(t[0]));b.dataset.app=t[0];b.append(iconFor(t),el('span','',t[1]));
    $('#shortcuts').append(b)
  }
  $('#allApps').onclick=show;
  return {show,open,key,tap,draw:paint}
})();
