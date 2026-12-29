'use strict';
// All drawings are rendered at the game's logical resolution.
const plane=(w=240,h=320)=>Object.assign(document.createElement('canvas'),{width:w,height:h});
function box(c,x,y,w,h,col){c.fillStyle=col;c.fillRect(Math.floor(x),Math.floor(y),w,h)}
function label(c,str,x,y,size=16,col='#fff',align='center',font='Arial',bold=true){
  c.font=(bold?'bold ':'')+size+'px '+font+', "Microsoft YaHei", sans-serif';
  c.textAlign=align;c.textBaseline='middle';c.fillStyle=col;c.fillText(str,x,y)
}
function disc(c,x,y,r,color){
  for(let iy=-r;iy<=r;iy++){let d=Math.floor(Math.sqrt(r*r-iy*iy));box(c,x-d,y+iy,2*d+1,1,color)}
}
function random(seed){return ()=>{seed=(seed*1664525+1013904223)>>>0;return seed/4294967296}}
function scenery(model) {
  let surf=plane(120,160),c=surf.getContext('2d'),rand=random(109);
  const palettes={
    nokia:['#133675','#487cca','#e5b27e','#ff935f','#ff7557','#593978','#141d54','#ffc581','#ffdbc0'],
    samsung:['#112238','#165783','#08aeba','#ffe395','#52afbe','#1a4c80','#0c244e','#b9f0ca','#f9ffeb'],
    moto:['#180f43','#584399','#d96eaa','#fb8d72','#ad599e','#5a2a80','#211343','#ffc794','#ffb5cd']
  };
  const p=palettes[model],grad=c.createLinearGradient(0,0,0,160);
  p.slice(0,7).forEach((col,i)=>grad.addColorStop([0,.25,.44,.59,.6,.85,1][i],col));box(c,0,0,120,160,grad);
  for(let i=0;i<39;i++)box(c,rand()*120,rand()*52,1,1,'#fff9');
  disc(c,model==='samsung'?42:78,79,13,p[8]);disc(c,model==='samsung'?42:78,79,11,'#fff1b1');
  for(let j=0;j<17;j++){
    let x=Math.floor(rand()*142)-11,y=53+Math.floor(rand()*34),l=6+Math.floor(rand()*20);
    box(c,x,y,l,1,'#fff0ce88');box(c,x+3,y-1,Math.floor(l*.57),1,'#ffffff50')
  }
  for(let i=0;i<70;i++){
    let y=94+rand()*55;
    box(c,rand()*120,y,Math.floor(rand()*15)+1,1,'#ffddd43a');
    box(c,(model==='samsung'?42:78)+(rand()-.5)*(y-82),y,Math.ceil(rand()*10),1,'#ffe2ae66')
  }
  for(let k=0;k<3;k++)for(let x=0;x<120;x++){
    const y=84-9*Math.cos((x-9*k)/17)-3*Math.sin((x+k*19)/6.5)-rand()*1.5+k*11;
    const edge=k===0?94:102+12*k-Math.abs(x-64)*.20;
    if(y<edge)box(c,x,y,1,Math.ceil(edge-y),[p[5]+'af',p[5],p[6]][k])
  }
  if(model==='samsung'){
    for(let x=0;x<120;x+=4){
      let h=7+Math.floor(rand()*28);
      box(c,x,113-h,5,h,'#103054');
      for(let j=2;j<h;j+=3)if(rand()>.38)box(c,x+1,113-j,2,1,'#ffdd8f')
    }
    box(c,75,64,1,38,'#102a4a');box(c,74,75,3,30,'#102a4a')
  }else{
    for(let j=0;j<3;j++){
      let x=40+j*7,y=67+Math.sin(j*4)*3;
      for(let dx=-2;dx<=2;dx++)box(c,x+dx,y+(dx===0?1:0),1,1,p[6])
    }
  }
  for(let x=0;x<120;x++){
    const n=130+9*Math.sin(x/10)-.005*(x-66)**2;
    box(c,x,n,1,48,p[6]);
    if(rand()<.27){
      let h=4+Math.floor(rand()*13);box(c,x,n-h,1,h+3,p[6]);
      for(let i=1;i<h;i++){let d=Math.floor(i/4);box(c,x-d,n-h+i,1+2*d,1,p[6])}
    }
  }
  return surf
}
const wallpapers=Object.fromEntries(['nokia','samsung','moto'].map(m=>[m,scenery(m)]));

// Both N-series wallpapers are drawn once, at native size, including their thumbnail source.
function nShade(c,top,bottom,...colors){
  const g=c.createLinearGradient(0,top,0,bottom);
  colors.forEach((color,i)=>g.addColorStop(i/(colors.length-1),color));return g
}
function nGlow(c,x,y,r,color){
  const g=c.createRadialGradient(x,y,0,x,y,r);
  g.addColorStop(0,color);g.addColorStop(1,color.slice(0,7)+'00');
  c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r)
}
function polarLake(){
  const image=plane(),c=image.getContext('2d'),rand=random(1995);
  box(c,0,0,240,320,nShade(c,0,210,'#040d28','#0a2450','#134579','#437696','#ffb68a'));
  for(let i=0;i<228;i++){
    const x=rand()*240,y=rand()*157;
    box(c,x,y,1,1,i%3?'#cdedff80':'#eeffff');
    if(i%31===0){nGlow(c,x,y,5,'#88eaff88');box(c,x-2,y,5,1,'#e3f7ff8a');box(c,x,y-2,1,5,'#e3f7ff8a')}
  }
  // Parallel translucent curtains. The brighter lower edge follows each fold.
  c.globalCompositeOperation='lighter';
  for(let band=0;band<3;band++){
    for(let x=-25;x<245;x++){
      const u=x+band*58;
      const edge=108+band*16+23*Math.sin(u/52)+10*Math.sin(u/27)+2*Math.cos(u/9);
      const height=49+rand()*17+17*Math.sin(u*.09),glow=band===0?'#2dad9f':band===1?'#29e596':'#206faa';
      c.globalAlpha=(.26+.38*(1+Math.sin(u/19))*.5)*(.65+rand()*.35);
      c.strokeStyle=nShade(c,edge-height,edge+13,'#7542ef00','#6443f016',glow+'88',glow,glow+'00');
      c.lineWidth=1.6;c.beginPath();c.moveTo(x+height*.36,edge-height);c.lineTo(x,edge);c.lineTo(x-5,edge+13);c.stroke()
    }
  }
  c.globalCompositeOperation='source-over';c.globalAlpha=1;
  nGlow(c,172,139,39,'#edfbff66');
  disc(c,172,139,9,'#fbffff');
  const poly=(points,color)=>{
    c.fillStyle=color;c.beginPath();for(const [x,y] of points)c.lineTo(x,y);
    c.closePath();c.fill()
  };
  for(let i=0;i<17;i++)box(c,rand()*229,154+rand()*23,8+rand()*48,1,'#ffcebc57');
  const peaks=[[-8,139,70],[42,156,58],[88,170,40],[120,149,57],[156,171,39],[215,131,84],[258,149,61]];
  for(const [x,y,r] of peaks){
    const z=199-y;
    poly([[x-r,199],[x-r*.49,y+z*.52],[x-r*.35,y+z*.44],[x,y],[x+r*.6,y+z*.53],[x+r,199]],'#1d4270');
    poly([[x-r,199],[x-r*.35,y+z*.44],[x,y],[x+r*.09,y+z*.38],[x-r*.2,199]],'#416a94');
    poly([[x-r*.35,y+z*.44],[x,y],[x+r*.41,y+z*.36],[x+r*.13,y+z*.22],[x+r*.07,y+z*.26],[x,y+z*.1],[x-r*.15,y+z*.32],[x-r*.17,y+z*.26]],'#bce8f4')
  }
  for(let x=0;x<240;x++){
    const y=193-(.27+Math.cos(x/23)*.08)*Math.abs(115-x)-rand()*3+3*Math.sin(x/15);
    box(c,x,y,1,201-y,'#112749')
  }
  // Mirror rows from this canvas above the shoreline. Vary horizontal offset for wavelets.
  box(c,0,200,240,120,'#102645');c.globalAlpha=.68;
  for(let y=0;y<118;y++){
    const shift=Math.floor((rand()-.5)*(2+y*.17));
    c.drawImage(image,1,198-y,238,1,-10+shift,200+y,260,1)
  }
  c.globalAlpha=1;
  for(let i=0;i<154;i++){
    box(c,rand()*240,200+rand()*83,rand()*15+1,1,rand()>.5?'#07193965':'#96f2ff44')
  }
  for(let side of [-1,1]){
    for(let i=0;i<95;i++){
      const x=side<0?i:239-i,y=218+i*.73+8*Math.sin(i/12+side*2);
      box(c,x,y,1,110,'#031325');
      if(rand()>.22)continue;
      const h=Math.max(4,Math.floor((1-i/95)*rand()*64)+5);
      box(c,x,y-h,2,h+5,'#031325');
      for(let t=1;t<h;t++){
        const w=Math.floor(t*(.06+rand()*.14));
        box(c,x-w,y-h+t,2*w+1,1,'#031325')
      }
    }
  }
  box(c,0,251,240,69,nShade(c,251,320,'#020e2200','#020b1eec'));return image
}
function amberSilk(){
  const image=plane(),c=image.getContext('2d'),rand=random(1996);
  box(c,0,0,240,320,nShade(c,0,320,'#080a1e','#27122e','#561930','#190c29','#070719'));
  nGlow(c,23,164,120,'#e73a3b8f');nGlow(c,205,179,137,'#842ca7a3');
  c.globalCompositeOperation='lighter';
  const sweep=(y,a,b,end,count,colors)=>{
    for(let i=0;i<count;i++){
      const u=i/count,v=u*u;
      const gradient=c.createLinearGradient(0,0,240,0);
      for(let j=0;j<colors.length;j++)gradient.addColorStop(j/(colors.length-1),colors[j]);
      c.strokeStyle=gradient;c.lineWidth=(i===0||i===count-1)?1.18:.8;
      c.globalAlpha=i===0?.98:(.32*Math.exp(-u*7)+.026+.033*rand());
      c.beginPath();c.moveTo(-8,y+54*v);
      c.bezierCurveTo(79,a-77*u,172,b+114*u,248,end-65*v);c.stroke()
    }
  };
  sweep(128,54,256,204,48,['#6f2179','#a72d8f','#7b2fc1','#4789fc']);
  sweep(236,262,104,143,56,['#ed6a32','#ed3621','#fc965c','#f66989']);
  sweep(211,65,307,169,60,['#ffc872','#ec6437','#fc9e69','#dc5384']);
  sweep(130,225,256,110,47,['#d54568','#ffc6a8','#e65c44','#ff5ea9']);
  c.globalAlpha=1;
  for(let i=0;i<275;i++){
    const x=rand()*240,y=184+(rand()-rand())*121;
    if(i%6===0){
      const r=rand()*3.4+.7;
      nGlow(c,x,y,r*3,'#ff6b202e');c.beginPath();c.fillStyle='#ffb7612a';
      c.arc(x,y,r,0,2*Math.PI);c.fill()
    }
    box(c,x,y,1,1,i%4?'#ffe6c674':'#fff1dfe6')
  }
  for(const [x,y] of [[54,174],[170,161],[198,146],[126,211]]){
    nGlow(c,x,y,14,'#ffc25f90');nGlow(c,x,y,4,'#ffffcd');
    box(c,x-7,y,15,1,'#fff4d4b2');box(c,x,y-5,1,11,'#ffffe490')
  }
  c.globalCompositeOperation='source-over';return image
}
wallpapers.n95=polarLake();wallpapers.n96=amberSilk();
const nSeries={
  n95:{top:'#3578a7',base:'#0a335c',shine:'#8ff9f6',ink:'#061932'},
  n96:{top:'#8e4768',base:'#4d1837',shine:'#ffd39f',ink:'#1e0a23'}
};
function nDial(c,d){
  c.save();c.translate(59,54);
  const face=(r,color)=>{c.fillStyle=color;c.beginPath();c.arc(0,0,r,0,Math.PI*2);c.fill()};
  face(35,'#02091398');face(34,nShade(c,-33,33,'#fff','#647c91','#e2fffc'));
  face(31,'#0a2547');face(29,nShade(c,-28,29,'#3f7194','#103558','#041633'));
  for(let k=0;k<60;k++){
    c.fillStyle=k%5?'#addff6aa':'#fff';
    c.fillRect(k%5?-.45:-1,-27,k%5?.9:2,k%5?1.6:4.6);c.rotate(Math.PI/30)
  }
  function hand(angle,length,width,col){
    c.save();c.rotate(angle*Math.PI/180);c.beginPath();c.lineCap='round';c.strokeStyle=col;c.lineWidth=width;
    c.moveTo(0,3);c.lineTo(0,-length);c.stroke();c.restore()
  }
  hand(d.getHours()*30+d.getMinutes()/2,14,4,'#fff');
  hand(d.getMinutes()*6,21,2.6,'#b6fff6');face(3,'#76ecfd');face(1.4,'#032447');
  c.restore()
}
function nHome(c,m,d,two){
  const theme=nSeries[m],classic=m==='n95';
  const time=two(d.getHours())+':'+two(d.getMinutes());
  const date=(d.getMonth()+1)+'月'+d.getDate()+'日  周'+'日一二三四五六'[d.getDay()];
  c.save();
  box(c,0,0,240,108,nShade(c,0,108,theme.ink+'a8',theme.ink+'00'));
  // Segmented reception/power gauges tucked into the corners of the standby screen.
  for(let i=0;i<7;i++){
    box(c,7,9+i*5,9,3,'#ebfaff');box(c,224,9+i*5,9,3,i===0?'#f9ffff70':'#effffc')
  }
  box(c,11,46,1,9,'white');box(c,7,46,9,1,'white');
  for(let i=0;i<4;i++){box(c,7+i,47+i,1,1,'white');box(c,15-i,47+i,1,1,'white')}
  box(c,225,46,7,10,'white');box(c,227,45,3,1,'white');box(c,226,47,5,8,theme.ink);
  c.shadowColor='#020312b0';c.shadowBlur=2;c.shadowOffsetY=1;
  if(classic){
    nDial(c,d);label(c,'拾光',106,25,15,'#d4f6ff','left');
    label(c,time,106,51,29,'#fff','left');
    label(c,date,106,77,14,'#d6eeff','left','Arial',false)
  }else{
    label(c,'拾光',120,20,15,'#ffe8db');
    label(c,time,120,57,50,'#fff','center','Arial',false);
    label(c,date,120,94,16,'#ffdbbb')
  }
  c.restore();soft(c,'游戏','菜单','应用',m)
}
const soft=(c,left,mid,right,model)=>{
  const theme=nSeries[model];
  if(theme){
    box(c,0,287,240,33,nShade(c,287,320,theme.base+'e0',theme.ink+'fb'));
    box(c,0,287,240,1,theme.shine+'a0');box(c,0,288,240,15,'#ffffff0e');
    label(c,left,10,304,15,'white','left');label(c,mid,120,304,16,theme.shine);label(c,right,230,304,15,'white','right');
    return
  }
  box(c,0,287,240,33,model==='nokia'?'#061434bc':model==='moto'?'#2d1566d9':'#111f2cbd');
  box(c,0,287,240,1,'#ffffff42');
  label(c,left,10,304,15,'white','left');label(c,mid,120,304,16);label(c,right,230,304,15,'white','right')
};
function phoneHome(c,m){
  const d=new Date(),two=i=>String(i).padStart(2,'0');
  c.imageSmoothingEnabled=false;c.drawImage(wallpapers[m],0,0,240,320);
  if(nSeries[m])return nHome(c,m,d,two);
  box(c,0,0,240,26,'#04071733');
  for(let i=0;i<5;i++)box(c,9+4*i,18-3*i,3,3+3*i,'#fff');
  label(c,'拾光',37,14,13,'#fff','left');
  label(c,m==='moto'?'G':'E',182,14,13);
  box(c,197,8,28,13,'#fff');box(c,225,11,3,7,'#fff');box(c,199,10,24,9,'#27394b');
  for(let i=0;i<4;i++)box(c,200+6*i,11,5,7,'#a5f579');
  c.shadowColor='#09143680';c.shadowOffsetY=2;c.shadowBlur=3;
  const x=m==='samsung'?226:m==='moto'?120:14,align=m==='samsung'?'right':m==='moto'?'center':'left';
  label(c,two(d.getHours())+':'+two(d.getMinutes()),x,63,53,'#fff',align,'Arial',m!=='samsung');
  label(c,(d.getMonth()+1)+'月'+d.getDate()+'日  周'+'日一二三四五六'[d.getDay()],x+(m==='nokia'?2:0),100,16,'#fff',align);
  c.shadowOffsetY=0;c.shadowBlur=0;
  soft(c,'游戏','菜单','应用',m)
}
function phoneMenu(c,m,list,idx,heading='游戏库'){
  if(nSeries[m]){
    const theme=nSeries[m],begin=Math.max(0,Math.min(idx-2,list.length-5));
    c.save();c.drawImage(wallpapers[m],0,0,240,320);
    box(c,0,0,240,320,theme.ink+'d8');box(c,0,0,240,42,nShade(c,0,42,theme.top,theme.base));
    box(c,0,0,240,19,'#ffffff12');box(c,0,41,240,1,theme.shine+'8a');
    label(c,heading,12,21,18,'#fff','left');label(c,(idx+1)+'/'+list.length,226,21,14,'#fff','right');
    for(let i=begin;i<Math.min(list.length,begin+5);i++){
      const y=43+(i-begin)*48,item=list[i];
      if(i===idx){
        box(c,3,y+1,234,46,theme.shine);box(c,4,y+2,232,44,nShade(c,y,y+46,theme.top,theme.base));
        box(c,4,y+2,232,20,'#ffffff16');label(c,'›',223,y+23,23,theme.shine)
      }else box(c,10,y+47,219,1,'#ffffff28');
      c.drawImage(cover(item.art),10,y+8,32,32);
      c.save();c.beginPath();c.rect(50,y+1,161,46);c.clip();
      label(c,item.name||item.title,51,y+24,16,'#fff','left','Arial',i===idx);c.restore()
    }
    soft(c,'选择','打开','返回',m);c.restore();return
  }
  const main=m==='nokia'?'#224f99':m==='samsung'?'#007985':'#5e399e';
  box(c,0,0,240,320,'#f1f3f6');box(c,0,0,240,41,main);label(c,heading,12,20,18,'#fff','left');
  label(c,(idx+1)+'/'+list.length,226,20,14,'#fff','right');
  const begin=Math.max(0,Math.min(idx-2,list.length-5));
  for(let i=begin;i<Math.min(list.length,begin+5);i++){
    let y=43+(i-begin)*48,k=list[i],sel=idx===i;
    box(c,0,y,240,48,sel?main:'#f1f3f6');box(c,0,y+47,240,1,'#aabbce66');
    c.drawImage(cover(k.art),9,y+8,32,32);c.save();c.beginPath();c.rect(49,y,182,48);c.clip();
    label(c,k.name||k.title,50,y+24,16,sel?'#fff':'#223348','left');c.restore()
  }
  box(c,0,287,240,33,main);soft(c,'选择','打开','返回',m)
}
function ship(c,x,y,k=1){
  for(const [a,b,w,h,col] of [[-2,-9,4,17,'#ffde58'],[-4,-3,8,9,'#fff3c1'],[-8,1,16,7,'#e13b26'],[-7,0,3,4,'#f99828'],[4,0,3,4,'#f99828'],[-2,-3,4,5,'#45aedd'],[-2,8,4,4,'#ff9439'],[-1,9,2,5,'#fff099']]) box(c,x+a*k,y+b*k,w*k,h*k,col)
}
function cover(art) {
  const img=plane(32,32),c=img.getContext('2d'),rand=random(71);
  if(art==='pal'){
    box(c,0,0,32,32,'#123a40');
    disc(c,21,10,6,'#fce3a8');
    for(let i=0;i<14;i++){
      box(c,4+i,23-i,5,3,'#97d2ce');box(c,5+i,23-i,2,2,'#fffde2')
    }
    box(c,3,25,5,4,'#af5b38');box(c,4,19,2,5,'#ffbb52');
    box(c,5,22,6,2,'#ffce82');box(c,9,22,2,5,'#ffbb52')
  }else if(art==='orbit'){
    box(c,0,0,32,32,'#222453');
    for(let n=0;n<27;n++)box(c,rand()*32,rand()*32,1,1,'#fcd5ed');
    disc(c,29,2,9,'#a254b0');disc(c,30,1,7,'#ed7985');ship(c,15,14)
  }else if(art==='snake'){
    box(c,0,0,32,32,'#c1e78c');box(c,0,23,32,9,'#80c974');
    for(const [x,y] of [[3,19],[3,14],[8,14],[13,14],[13,19],[18,19],[23,19],[23,14]])box(c,x,y,5,5,'#145339');
    box(c,20,9,8,7,'#145339');box(c,21,10,2,2,'white');box(c,25,10,2,2,'white');
    box(c,7,7,5,5,'#d84a28');box(c,10,5,3,2,'#166039')
  }else if(art==='light'){
    box(c,0,0,32,32,'#163455');
    for(let i=0;i<9;i++){
      let x=5+i%3*8,y=5+Math.floor(i/3)*8;
      box(c,x,y,6,6,i%2?'#29819a':'#ffca40');box(c,x+1,y+1,4,2,i%2?'#37a4af':'#ffec89')
    }
  }else if(art==='java'||art==='jar'){
    box(c,0,0,32,32,'#ebcf96');box(c,0,25,32,7,'#bf7142');
    box(c,6,13,17,10,'#d9502b');box(c,8,14,13,10,'#fff6c7');box(c,23,14,4,7,'#c0592d');box(c,23,16,2,3,'#ebcf96');
    box(c,5,24,20,2,'#8b372e');
    for(let i=0;i<2;i++)for(let y=4;y<11;y++)box(c,11+i*6+Math.sin(y),y,2,1,'#fff')
  }else if(['sis','sisx','n-gage','zip'].includes(art)){
    const ng=art==='n-gage'||art==='zip';
    box(c,0,0,32,32,ng?'#122f44':'#19599c');box(c,0,0,32,14,'#ffffff1c');
    label(c,ng?'N':'S',16,15,23,ng?'#86ee75':'#fff');
    box(c,6,27,20,2,ng?'#86ee75':'#98ccff')
  }else if(art==='droid'||art==='apk'){
    box(c,0,0,32,32,'#163c38');disc(c,16,18,10,'#9add68');box(c,5,18,22,12,'#163c38');box(c,6,20,21,6,'#9add68');
    for(let x of [11,20])box(c,x,13,2,2,'#152f22');
    for(let i=0;i<5;i++)for(let s of [-1,1])box(c,15+(9-i)*s,5+i,2,2,'#9add68')
  }else{
    box(c,0,0,32,32,art==='mrp'?'#6c3668':'#5364b4');box(c,5,9,22,16,'#293473');box(c,5,7,22,15,'#ffead7');
    box(c,8,13,8,3,'#1e274e');box(c,11,10,2,9,'#1e274e');box(c,19,15,3,3,'#e65535');box(c,23,11,3,3,'#189580')
  }
  return img
}
class Arcade{
  constructor(kind,c,onScore,best){
    this.kind=kind;this.c=c;this.commit=onScore;this.best=best||0;this.keys=new Set();this.reset();
    this.loop=t=>{if(this.closed)return;let dt=Math.min(.06,(t-(this.last||t))/1000);this.last=t;
      if(!this.over&&!this.paused)this.update(dt);
      this.paint();this.timer=requestAnimationFrame(this.loop)};
    this.loop(performance.now())
  }
  reset(){
    Object.assign(this,{elapsed:0,score:0,x:120,spawn:0,rocks:[],over:false,paused:false,boost:0,cool:0,
      body:[105,104,103],dir:1,next:1,food:71,step:0});
    this.keys.clear()
  }
  key(k,down){
    if(!down){this.keys.delete(k);return}
    if(this.over){if(['OK','5','LS'].includes(k))this.reset();return}
    this.keys.add(k);
    if(k==='LS'||(this.kind==='snake'&&['OK','5'].includes(k)))this.paused=!this.paused;
    if(this.paused)return;
    if(this.kind==='snake'){
      const d={U:0,R:1,D:2,L:3,2:0,6:1,8:2,4:3}[k];
      if(d!==undefined&&(d+2)%4!==this.dir&&this.next===this.dir)this.next=d
    }else{
      if(['5','OK'].includes(k)&&!this.cool){this.boost=1.25;this.cool=5}
      if(['L','4'].includes(k))this.x=Math.max(16,this.x-9);
      if(['R','6'].includes(k))this.x=Math.min(224,this.x+9)
    }
  }
  end(){this.over=true;this.best=Math.max(this.best,this.score);this.commit(this.score)}
  update(dt){
    this.elapsed+=dt;
    if(this.kind==='snake'){
      this.step+=dt;
      if(this.step<Math.max(.095,.2-this.score*.00045))return;
      this.step=0;this.dir=this.next;
      let h=this.body[0],x=h%15+[0,1,0,-1][this.dir],y=Math.floor(h/15)+[-1,0,1,0][this.dir],b=y*15+x;
      if(x<0||x>=15||y<0||y>=16||this.body.slice(0,b===this.food?undefined:-1).includes(b)){this.end();return}
      this.body.unshift(b);
      if(b!==this.food)this.body.pop();
      else{this.score+=10;if(this.body.length===240){this.end();return}do{this.food=Math.floor(Math.random()*240)}while(this.body.includes(this.food))}
      return
    }
    const has=(k,n)=>+(this.keys.has(k)||this.keys.has(n));
    this.x=Math.min(224,Math.max(16,this.x+(has('R','6')-has('L','4'))*dt*176));
    this.boost=Math.max(0,this.boost-dt);this.cool=Math.max(0,this.cool-dt);this.spawn-=dt;
    if(this.spawn<=0){this.spawn=Math.max(.26,.75-this.elapsed/140);this.rocks.push({x:15+Math.random()*210,y:-15,r:8+Math.floor(Math.random()*8)})}
    for(let o of this.rocks){
      o.y+=dt*(92+Math.min(this.elapsed*3,165))*(this.boost?2:1);
      if(!this.boost&&Math.hypot(this.x-o.x,249-o.y)<o.r+9){this.end();return}
    }
    while(this.rocks[0]?.y>330){this.rocks.shift();this.score+=10}
  }
  paint(){
    let c=this.c,s=this.kind==='snake';
    box(c,0,0,240,320,s?'#142f2b':'#131537');
    if(s){
      box(c,7,39,226,241,'#bcda88');
      for(let i=0;i<240;i++)box(c,8+i%15*15,40+Math.floor(i/15)*15,14,14,'#c6df94');
      this.body.forEach((b,i)=>box(c,8+b%15*15,40+Math.floor(b/15)*15,14,14,i?'#235440':'#0d302b'));
      box(c,12+this.body[0]%15*15,44+Math.floor(this.body[0]/15)*15,4,4,'#e3eaaa');
      disc(c,15+this.food%15*15,47+Math.floor(this.food/15)*15,6,'#da4124')
    }else{
      for(let i=0;i<63;i++)box(c,(i*47+5)%240,36+(i*79+this.elapsed*(15+i%5*22))%248,1+i%2,2,'#bbbefa');
      for(let o of this.rocks){
        disc(c,Math.round(o.x),Math.round(o.y),o.r,'#98465b');
        disc(c,Math.round(o.x)-2,Math.round(o.y)-3,o.r-2,'#ff9561');
        box(c,o.x-6,o.y-5,5,5,'#c45949')
      }
      if(this.boost)disc(c,this.x,251,23,'#16abc9');
      ship(c,this.x,249,2);box(c,8,281,224*(1-this.cool/5),3,'#64e7cd')
    }
    box(c,0,0,240,34,s?'#142f2b':'#16193f');
    label(c,'得分 '+this.score,10,17,15,'#fff','left');label(c,'最佳 '+Math.max(this.best,this.score),229,17,14,'#f9c876','right');
    soft(c,'暂停',s?'方向键':'5 冲刺','退出');
    if(this.paused||this.over){box(c,16,110,208,85,'#0e142bf2');label(c,this.paused?'已暂停':'游戏结束',120,138,23);label(c,this.paused?'按左软键继续':'按确认键重玩',120,173,15,'#ffd485')}
  }
  close(){this.closed=true;cancelAnimationFrame(this.timer);this.commit(this.score)}
}
