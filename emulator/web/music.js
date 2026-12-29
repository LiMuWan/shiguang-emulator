'use strict';

// The playlist and the one active object URL live only for the lifetime of this screen.
window.musicPlayer=function musicPlayer(canvas,exit){
  const ctx=canvas.getContext('2d'),tau=2*Math.PI;
  const input=document.createElement('input');
  input.hidden=true;input.type='file';input.multiple=true;input.id='tracks';
  input.accept='audio/*,.mp3,.wav,.ogg,.opus,.m4a,.aac,.flac,.weba';
  input.setAttribute('aria-label','选择本地音频，可多选');
  document.body.append(input);
  canvas.setAttribute('aria-label','音乐播放器。左软键选择本地音频，确认播放或暂停，左右换曲，上下调音量，1 和 3 快退及快进，右软键返回。');
  let list=[],index=0,volume=6,audio=null,url=null,closed=false,loading=false,error='';
  let angle=0,last=0,frame=0,captionTime=0,seekPointer=null,repeat=0,repeating='';
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const clamp=(n,min,max)=>Math.min(max,Math.max(min,n));
  const pad=n=>String(n).padStart(2,'0');
  function duration(){return Number.isFinite(audio?.duration)?audio.duration:0}
  function playing(){return !!audio&&!audio.paused&&!audio.ended&&!error}
  function time(s){
    if(!Number.isFinite(s))return '--:--';
    s=Math.floor(s);const hours=Math.floor(s/3600);
    return (hours?hours+':':'')+pad(Math.floor(s/60)%60)+':'+pad(s%60)
  }
  function release(){
    const old=audio;audio=null;
    if(old){old.pause();old.removeAttribute('src');old.load()}
    if(url){URL.revokeObjectURL(url);url=null}
  }
  function play(){
    const current=audio;
    if(!current)return;
    current.play().catch(e=>{
      if(audio!==current||closed||e.name==='AbortError')return;
      loading=false;
      if(e.name!=='NotAllowedError')error='无法播放，请换一首';
      requestPaint()
    })
  }
  function select(i,autoplay=true){
    if(!list.length||closed)return;
    release();index=(i+list.length)%list.length;angle=0;captionTime=performance.now();
    const current=audio=new Audio();
    current.preload='auto';current.volume=volume/10;error='';loading=true;
    for(const event of ['loadedmetadata','durationchange','timeupdate','canplay','pause','play','playing','waiting','error','ended']){
      current.addEventListener(event,()=>{
        if(closed||audio!==current)return;
        if(event==='error'){error='无法读取音频，请换一首';loading=false}
        else if(event==='waiting')loading=true;
        else if(event==='canplay'||event==='playing'||event==='pause')loading=false;
        else if(event==='ended'&&index+1<list.length){select(index+1);return}
        requestPaint()
      })
    }
    current.src=url=URL.createObjectURL(list[index]);
    if(autoplay)play();
    requestPaint()
  }
  input.onchange=()=>{
    if(closed||!input.files.length)return;
    list=Array.from(input.files);input.value='';select(0)
  };
  function choose(){if(!closed)input.click()}
  function seek(t){
    const end=duration();
    if(end&&!error)audio.currentTime=clamp(t,0,end);
    requestPaint()
  }
  function adjust(n){
    volume=clamp(volume+n,0,10);
    if(audio)audio.volume=volume/10;
    requestPaint()
  }
  function action(k){
    if(closed)return;
    switch(k){
      case 'RS':exit();break;
      case 'LS':choose();break
      case 'STOP':if(audio){audio.pause();seek(0)}break;
      case '5':case 'OK':
        if(!audio||error)choose();
        else if(playing())audio.pause();
        else {if(audio.ended)seek(0);play()}
        break;
      case 'L':case 'R':select(index+(k==='L'?-1:1));break;
      case 'U':case 'D':adjust(k==='U'?1:-1);break;
      case '1':case '3':if(audio)seek(audio.currentTime+(k==='1'?-5:5));break
    }
  }
  function stopRepeat(){clearTimeout(repeat);repeating=''}
  function key(k,down){
    if(!down){if(repeating===k)stopRepeat();return}
    if(closed)return;
    stopRepeat();action(k);
    if(!['U','D','1','3'].includes(k))return;
    repeating=k;
    repeat=setTimeout(function tick(){
      if(closed||repeating!==k)return;
      action(k);repeat=setTimeout(tick,200)
    },430)
  }
  function position(e){
    const r=canvas.getBoundingClientRect(),s=Math.min(r.width/240,r.height/320);
    return [(e.clientX-r.left-r.width/2)/s+120,(e.clientY-r.top-r.height/2)/s+160]
  }
  function pointer(e){
    if(closed||e.button!==0||!e.isPrimary)return;
    e.preventDefault();
    const [x,y]=position(e);
    if(x<0||x>240||y<0||y>320)return;
    if(y>=285)action(x<82?'LS':x>158?'RS':'OK');
    else if(y>=230)action(x<46?'1':x<92?'L':x<148?'OK':x<194?'R':'3');
    else if(y>=194){
      if(!duration())return;
      seekPointer=e.pointerId;canvas.setPointerCapture(seekPointer);seek((x-17)/206*duration())
    }else if(x<47&&y>=29&&y<=148)adjust(y<88?1:-1);
    else if(y<29||y>=148)choose();
    else action('OK')
  }
  function drag(e){if(e.pointerId===seekPointer)seek((position(e)[0]-17)/206*duration())}
  function endDrag(e){if(e.pointerId===seekPointer)seekPointer=null}
  canvas.addEventListener('pointerdown',pointer);
  canvas.addEventListener('pointermove',drag);
  for(const event of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(event,endDrag);
  window.addEventListener('blur',stopRepeat);

  const mint='#8af2d8',paper='#f5faf6',muted='#acc5ca',dark='#082436';
  function shade(c,y0,y1,...colors){
    const g=c.createLinearGradient(0,y0,0,y1);
    colors.forEach((v,i)=>g.addColorStop(i/(colors.length-1),v));return g
  }
  function circle(c,x,y,r,fill,stroke,width=1){
    c.beginPath();c.arc(x,y,r,0,tau);
    if(fill){c.fillStyle=fill;c.fill()}
    if(stroke){c.strokeStyle=stroke;c.lineWidth=width;c.stroke()}
  }
  function line(c,x,y,u,v,color,width=1){
    c.beginPath();c.moveTo(x,y);c.lineTo(u,v);c.lineWidth=width;c.strokeStyle=color;c.stroke()
  }
  function text(str,x,y,size,color=paper,align='center',bold=false){
    ctx.textAlign=align;ctx.textBaseline='middle';ctx.fillStyle=color;
    ctx.font=(bold?'bold ':'')+size+'px "Segoe UI","Microsoft YaHei",sans-serif';
    ctx.fillText(str,x,y)
  }
  function note(c,x,y,color){
    line(c,x-4,y+4,x-4,y-5,color,1.8);line(c,x+4,y+2,x+4,y-7,color,1.8);
    line(c,x-4.8,y-4.5,x+4.8,y-6.5,color,3.1);
    circle(c,x-6,y+4,2.8,color);circle(c,x+2,y+2,2.8,color)
  }
  function triangle(x,y,dir,size,color){
    ctx.beginPath();ctx.moveTo(x-dir*size*.58,y-size);ctx.lineTo(x+dir*size*.87,y);
    ctx.lineTo(x-dir*size*.58,y+size);ctx.closePath();ctx.fillStyle=color;ctx.fill()
  }
  // The record and its grooves are static artwork. Rotate only the printed centre label.
  const deck=document.createElement('canvas');deck.width=240;deck.height=320;
  {
    const c=deck.getContext('2d');
    c.fillStyle=shade(c,0,320,'#0d3045','#143a4c','#0a2538','#081d32','#07192a');c.fillRect(0,0,240,320);
    const glow=c.createRadialGradient(120,87,30,120,87,127);
    glow.addColorStop(0,'#5fe7c499');glow.addColorStop(1,'#1b748300');c.fillStyle=glow;c.fillRect(0,0,240,186);
    for(let y=32;y<152;y+=4)for(let x=0;x<240;x+=4){c.fillStyle='#b2ffff15';c.fillRect(x,y,1,1)}
    c.fillStyle=shade(c,0,28,'#1b465e','#0e3247');c.fillRect(0,0,240,28);
    line(c,0,27.5,240,27.5,'#73cad83d');note(c,19,14,mint);
    c.shadowColor='#020614c9';c.shadowOffsetY=4;c.shadowBlur=8;
    circle(c,120,90,55,'#090e18',shade(c,33,145,'#adcfcd','#394d64','#8195ab'),2);
    c.shadowBlur=0;c.shadowOffsetY=0;c.shadowColor='transparent';
    const vinyl=c.createConicGradient(-.42,120,90);
    ['#0b131f','#101c2d','#4c5f70','#151a2d','#070f18','#151720','#091420','#1a263a','#485269','#151d2f','#0b131f']
      .forEach((v,i)=>vinyl.addColorStop(i/10,v));
    circle(c,120,90,52,vinyl);
    for(let r=24;r<51;r+=1.9)circle(c,120,90,r,null,r%5<1.5?'#a6d4ec44':'#00020d66',.82);
    circle(c,120,90,21,'#040a11','#95bccc50');
    circle(c,120,90,19,'#ff8366');circle(c,120,90,4,'#141b26','#fff7d7',1);
    circle(c,198,52,9,'#0b2233','#7797a5',1.5);circle(c,198,52,5,'#91a3ad');
    for(const [x,dir] of [[68,-1],[172,1]]){
      circle(c,x,256,17,'#15394c','#416776');
      line(c,x+dir*6,250,x+dir*6,262,paper,2)
    }
    circle(c,120,256,23,shade(c,232,280,'#b3fbe5','#5cd5bc'),'#e1fff1',1.1);
    c.fillStyle=shade(c,287,320,'#214152','#122e43','#0c2336');c.fillRect(0,287,240,33);
    line(c,0,287.5,240,287.5,'#48707f')
  }
  function requestPaint(){
    if(!closed&&!frame)frame=requestAnimationFrame(paint)
  }
  function paint(now){
    frame=0;if(closed)return;
    const run=playing(),end=duration(),elapsed=audio?.currentTime||0;
    if(run&&!reduced.matches)angle+=Math.min(100,now-last)*.0015;
    last=now;
    ctx.save();ctx.drawImage(deck,0,0);
    text('音乐播放器',34,14,14,paper,'left',true);
    text(list.length?(index+1)+' / '+list.length:'本地',227,14,13,mint,'right');
    ctx.save();ctx.translate(120,90);ctx.rotate(angle);
    ctx.strokeStyle='#ffdb9a';ctx.lineWidth=4;ctx.beginPath();ctx.arc(0,0,15,.5,3.4);ctx.stroke();
    ctx.strokeStyle='#8e3450';ctx.beginPath();ctx.arc(0,0,15,3.4,5.55);ctx.stroke();
    circle(ctx,10,1,2.2,'#fff4d6');ctx.restore();
    ctx.save();ctx.translate(198,52);ctx.rotate(run?.45:.03);
    ctx.lineCap='round';
    line(ctx,0,0,0,50,'#15273b',6);line(ctx,0,0,0,50,'#cbd2d0',3);
    line(ctx,0,50,-9,63,'#cbd2d0',3);line(ctx,-6,60,-13,70,'#ebaf78',6);
    circle(ctx,0,0,3,'#223849');ctx.restore();
    text('+',25,49,18,mint,'center',true);text('−',25,132,18,mint,'center',true);
    for(let i=0;i<10;i++){
      ctx.fillStyle=i<volume?mint:'#ffffff29';ctx.fillRect(18,109-i*5,14,3)
    }
    const file=list[index],name=file?(file.name.replace(/\.[^.]+$/,'')||file.name):'选择本地音乐';
    ctx.save();ctx.beginPath();ctx.rect(12,149,216,25);ctx.clip();
    ctx.font='bold 17px "Segoe UI","Microsoft YaHei",sans-serif';
    const w=ctx.measureText(name).width;
    if(w>216&&!reduced.matches){
      const travel=w-216,period=travel/24+3,t=(now-captionTime)/1000%period;
      text(name,12-clamp((t-1.5)*24,0,travel),162,17,paper,'left',true);
      requestPaint()
    }else text(name,w>216?12:120,162,17,paper,w>216?'left':'center',true);
    ctx.restore();
    const status=!file?'按左软键选曲，可多选':error||(loading?'正在读取…':audio.ended?'播放完毕':run?'正在播放':'已暂停');
    text(status,120,184,13,error?'#ffa08a':mint);
    const x=17+(end?clamp(elapsed/end,0,1)*206:0);
    ctx.lineCap='round';line(ctx,17,204,223,204,'#406173',4);
    if(end)line(ctx,17,204,x,204,mint,4);
    circle(ctx,x,204,4.5,end?paper:'#84a5b6');
    text(time(elapsed),16,220,12,muted,'left');text(end?time(end):'--:--',224,220,12,muted,'right');
    triangle(68,256,-1,6.2,paper);triangle(172,256,1,6.2,paper);
    if(run){line(ctx,116,249,116,263,dark,4.5);line(ctx,124,249,124,263,dark,4.5)}
    else triangle(120,256,1,10,dark);
    text('−5s',25,256,13,muted);text('+5s',215,256,13,muted);
    text('选曲',12,304,15,paper,'left',true);text(run?'暂停':!file||error?'打开':'播放',120,304,16,mint,'center',true);
    text('返回',228,304,15,paper,'right',true);
    ctx.restore();
    if(run&&!reduced.matches)requestPaint()
  }
  function close(){
    if(closed)return;
    closed=true;stopRepeat();cancelAnimationFrame(frame);release();list=[];
    input.onchange=null;input.remove();window.removeEventListener('blur',stopRepeat);
    canvas.removeEventListener('pointerdown',pointer);canvas.removeEventListener('pointermove',drag);
    for(const event of ['pointerup','pointercancel','lostpointercapture'])canvas.removeEventListener(event,endDrag)
  }
  requestPaint();
  return {key,close}
};
