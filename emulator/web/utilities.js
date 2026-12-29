'use strict';

// Small, local phone tools. The host owns the screen, physical keys and navigation.
window.phoneUtility=function phoneUtility(id,canvas,exit){
  const c=canvas.getContext('2d'),white='#fff',pad=n=>String(n).padStart(2,'0');
  const themes={
    calc:['计算器','#4082ac','#164769','#09273e','#9ee7ff'],
    calendar:['日历','#329281','#075755','#0a3b43','#b7ffdc'],
    watch:['秒表','#397396','#173d60','#09233e','#89f5e1']
  };
  const [title,light,blue,navy,accent]=themes[id];
  let closed=false,refresh=0,repeat=0,repeating='',highlight='',unhighlight=0;
  const previousLabel=canvas.getAttribute('aria-label');
  function gradient(y,h,...colors){
    const g=c.createLinearGradient(0,y,0,y+h);
    colors.forEach((color,i)=>g.addColorStop(i/(colors.length-1),color));return g
  }
  function rect(x,y,w,h,color,r=0){
    c.fillStyle=color;
    if(!r)c.fillRect(x,y,w,h);
    else{c.beginPath();c.roundRect(x,y,w,h,r);c.fill()}
  }
  function line(x,y,a,b,color,width=1){
    c.lineWidth=width;c.strokeStyle=color;c.beginPath();c.moveTo(x,y);c.lineTo(a,b);c.stroke()
  }
  function disk(x,y,r,color){
    c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,2*Math.PI);c.fill()
  }
  function label(text,x,y,size,color=white,align='center',bold=false,font='Arial',max=220){
    c.textAlign=align;c.textBaseline='middle';c.fillStyle=color;
    c.font=(bold?'bold ':'')+size+'px '+font+', "Microsoft YaHei", sans-serif';
    c.fillText(String(text),x,y,max)
  }
  function icon(){
    if(id==='calc'){
      rect(10,6,16,20,navy,3);rect(11,6,14,19,'#e5f2f6',2);rect(13,9,10,4,'#3b6d79');
      for(let x=0;x<3;x++)for(let y=0;y<2;y++)rect(13+x*4,15+y*4,3,3,x===2?'#e87d45':blue)
    }else if(id==='calendar'){
      rect(9,8,18,17,white,2);rect(9,8,18,5,'#ff8b5c',1);
      for(const x of [12,22])rect(x,6,2,5,white,1);
      label(new Date().getDate(),18,19,10,navy,'center',true)
    }else{
      rect(15,5,6,3,white,1);line(23,11,26,8,white,2);
      disk(18,17,8.5,white);disk(18,17,6.7,blue);
      line(18,17,18,12,white,1.6);line(18,17,22,17,'#ffbc72',1.6)
    }
  }
  function header(){
    rect(0,0,240,31,gradient(0,31,light,blue));rect(0,1,240,14,'#ffffff11');
    rect(0,30,240,1,accent+'a0');icon();
    label(title,36,16,16,white,'left',true);
    const d=new Date();
    label(pad(d.getHours())+':'+pad(d.getMinutes()),229,16,14,white,'right',true)
  }
  function footer(left,center){
    rect(0,286,240,34,gradient(286,34,blue,navy));rect(0,286,240,1,light);
    rect(0,287,240,15,'#ffffff0e');
    label(left,11,303,15,white,'left',true);label(center,120,303,16,accent,'center',true);
    label('返回',229,303,15,white,'right',true)
  }
  function calculator(){
    const ops={U:'+',D:'−',L:'÷',R:'×'};
    const rows=[['7','8','9','L'],['4','5','6','R'],['1','2','3','D'],['*','0','#','U']];
    const arrows={U:'↑',D:'↓',L:'←',R:'→'};
    let input='0',left=0,operator='',history='',fresh=true,result=false,fail='';
    function reset(){
      input='0';left=0;operator='';history='';fresh=true;result=false;fail=''
    }
    // Four-function pocket-calculator order. No expression parser or code evaluation.
    function compute(){
      const right=Number(input);
      history=String(left)+' '+ops[operator]+' '+input+' =';
      let out;
      switch(operator){
        case 'U':out=left+right;break;
        case 'D':out=left-right;break;
        case 'R':out=left*right;break;
        case 'L':if(!right){fail='不能除以零';return}out=left/right;break
      }
      if(!Number.isFinite(out)){fail='结果超出范围';return}
      input=String(Number(out.toPrecision(12)));operator='';fresh=true;result=true
    }
    function hit(k){
      if(k==='LS'){reset();return}
      if(fail)reset();
      if(/^[0-9]$/.test(k)||k==='*'){
        if(fresh){input='0';fresh=false;result=false}
        if(k==='*'){if(!input.includes('.'))input+='.'}
        else if(input.replace('.','').length<12)input=(input==='0'?'':input)+k;
        if(!operator)history='';
        return
      }
      if(k==='#'){
        if(result){reset();return}
        if(fresh&&operator){operator='';history='';result=true;return}
        input=input.slice(0,-1)||'0';return
      }
      if(ops[k]){
        if(operator&&!fresh)compute();
        if(fail)return;
        left=Number(input);operator=k;fresh=true;result=false;
        history=input+' '+ops[k]
      }else if((k==='OK'||k==='CALL')&&operator)compute()
    }
    function draw(){
      rect(0,31,240,255,gradient(31,255,'#adc1d5','#526f8c'));
      rect(7,37,226,74,'#32546a',5);rect(9,39,222,70,gradient(39,70,'#c1d7c9','#e8f1de'),4);
      label(history||'* 小数点   # 退格',220,54,13,'#416456','right',false,'Consolas',198);
      label(fail||input,221,84,fail?23:input.length>10?25:34,fail?'#a53924':'#142f2a','right',true,'Consolas',202);
      rows.forEach((row,r)=>row.forEach((k,col)=>{
        const x=7+col*57,y=117+r*41,oper=!!ops[k],held=highlight===k||k===operator;
        rect(x,y+2,55,37,'#334b65',5);
        const colors=held?['#ffdb87','#ee933e']:oper?['#4683aa','#1c506f']:['#fbfdff','#c3d0db'];
        rect(x,y,55,36,gradient(y,36,...colors),5);rect(x+3,y+1,49,1,'#ffffff72');
        const ink=oper&&!held?white:'#18344b';
        if(oper||k==='#'||k==='*'){
          const legend=oper?arrows[k]:k,mark=oper?ops[k]:k==='#'?'⌫':'.';
          label(legend,x+11,y+17,oper?15:13,ink);
          label(mark,x+33,y+18,k==='#'?19:23,ink,'center',true)
        }else label(k,x+27.5,y+18,21,ink,'center',true)
      }));
      footer('清空','等于')
    }
    function touch(x,y){
      if(x<7||x>233||y<117||y>=281)return;
      return rows[Math.floor((y-117)/41)][Math.floor((x-7)/57)]
    }
    return {draw,hit,touch,repeat:['#'],help:'方向上加、下减、左除、右乘，星号输入小数点，井号退格，确认键计算。'}
  }
  function calendar(){
    // Noon keeps date arithmetic away from local daylight-saving clock changes at midnight.
    const date=(y,m,d)=>new Date(y,m,d,12);
    let selected=new Date(),yearView=false;
    const weekdays='日一二三四五六';
    const same=(a,b)=>a.toDateString()===b.toDateString();
    const monthStart=()=>date(selected.getFullYear(),selected.getMonth(),1);
    function month(delta){
      const start=date(selected.getFullYear(),selected.getMonth()+delta,1);
      const y=start.getFullYear(),m=start.getMonth();
      if(y<1000||y>9999)return;
      selected=date(y,m,Math.min(selected.getDate(),date(y,m+1,0).getDate()))
    }
    function dayAt(i){
      const start=monthStart();
      start.setDate(1-(start.getDay()+6)%7+i);return start
    }
    function chooseDay(d){if(d.getFullYear()>=1000&&d.getFullYear()<=9999)selected=d}
    function hit(k){
      if(k==='LS'||k==='0'){selected=new Date();yearView=false}
      else if(k==='OK'||k==='5')yearView=!yearView;
      else if(k==='*'||k==='#')month((k==='*'?-1:1)*(yearView?12:1));
      else{
        const step=({L:-1,R:1,U:yearView?-3:-7,D:yearView?3:7})[k];
        if(!step)return;
        if(yearView)month(step);
        else chooseDay(date(selected.getFullYear(),selected.getMonth(),selected.getDate()+step))
      }
    }
    function draw(){
      const today=new Date(),y=selected.getFullYear(),m=selected.getMonth();
      rect(0,31,240,255,'#f4faf8');rect(0,31,240,40,gradient(31,40,'#e5f7f1','#c0e1dc'));
      label(yearView?y+'年':y+'年 '+(m+1)+'月',120,51,20,navy,'center',true);
      for(const x of [22,218]){
        const dir=x===22?-1:1;
        line(x-3*dir,45,x+3*dir,51,blue,2.5);line(x+3*dir,51,x-3*dir,57,blue,2.5)
      }
      if(yearView){
        for(let i=0;i<12;i++){
          const x=7+i%3*76,b=78+Math.floor(i/3)*41,on=i===m;
          const current=today.getFullYear()===y&&i===today.getMonth();
          rect(x,b,73,38,on?gradient(b,38,light,blue):'#daeae5',4);
          label((i+1)+'月',x+36,b+19,16,on?white:navy,'center',on);
          if(current)rect(x+29,b+31,15,2,on?accent:light,1)
        }
      }else{
        rect(0,71,240,23,blue);
        for(let col=0;col<7;col++)label('一二三四五六日'[col],21+33*col,83,13,col>4?'#ffdfac':white);
        for(let i=0;i<42;i++){
          const x=5+i%7*33,b=96+Math.floor(i/7)*24,d=dayAt(i),on=same(d,selected);
          if(on)rect(x,b,32,23,gradient(b,23,light,blue),3);
          if(same(d,today))rect(x+9,b+20,14,2,on?accent:light,1);
          const color=on?white:d.getMonth()!==m?'#9bafad':i%7>4?'#c04b2c':navy;
          label(d.getDate(),x+16,b+11.5,15,color,'center',on)
        }
      }
      rect(0,244,240,42,'#dceee8');rect(0,244,240,1,'#b9d8d4');
      label(y+' 年 '+(m+1)+' 月 '+selected.getDate()+' 日  星期'+weekdays[selected.getDay()],120,256,14,navy,'center',true);
      label(yearView?'* 上一年      # 下一年':'* 上个月      # 下个月',120,275,12,blue);
      footer('今天',yearView?'看日期':'选月份')
    }
    function touch(x,y){
      if(y>=31&&y<71)return x<56?'*':x>184?'#':'OK';
      if(y>=244)return x<120?'*':'#';
      if(yearView&&x>=7&&x<234&&y>=78&&y<242){
        const i=Math.floor((y-78)/41)*3+Math.floor((x-7)/76);
        month(i-selected.getMonth());yearView=false
      }else if(!yearView&&x>=5&&x<236&&y>=96&&y<240){
        chooseDay(dayAt(Math.floor((y-96)/24)*7+Math.floor((x-5)/33)))
      }
    }
    return {draw,hit,touch,repeat:['U','D','L','R','*','#'],help:'左右移动一天，上下移动一周，星号和井号翻月，确认键选择月份，左软键回到今天。'}
  }
  function watch(){
    let start=null,bank=0,laps=[],offset=0;
    const running=()=>start!==null;
    const elapsed=()=>bank+(running()?performance.now()-start:0);
    function display(ms){
      const ticks=Math.floor(ms/10),hours=Math.floor(ticks/360000);
      return (hours?pad(hours)+':':'')+pad(Math.floor(ticks/6000)%60)+':'+pad(Math.floor(ticks/100)%60)+'.'+pad(ticks%100)
    }
    function hit(k){
      if(k==='OK'||k==='5'||k==='CALL'){
        if(running()){bank=elapsed();start=null}else start=performance.now()
      }else if(k==='LS'||k==='0'){
        if(running()){
          const time=elapsed();
          laps.unshift({time,split:time-(laps[0]?.time||0)});offset=0
        }else{bank=0;laps=[];offset=0}
      }else if(k==='U'||k==='D')offset=Math.max(0,Math.min(laps.length-3,offset+(k==='U'?-1:1)))
    }
    function draw(){
      const now=elapsed(),run=running(),action=run?'暂停':bank?'继续':'开始';
      rect(0,31,240,255,gradient(31,255,'#103959','#0b253e','#081c31'));
      c.save();c.translate(120,95);
      disk(0,1,57,'#051325');disk(0,0,56,gradient(-56,112,'#f7fcff','#70839e','#b2cbd5'));
      disk(0,0,53,'#061e34');disk(0,0,50,gradient(-50,100,'#244f68','#071c31'));
      for(let n=0;n<60;n++){
        line(0,-48,0,n%5?-45:-41,n%5?'#8ba6bd':white,n%5?1:2);
        if(n%15===0){c.save();c.translate(0,-33);c.rotate(-n*Math.PI/30);label(pad(n),0,0,11,white,'center',true);c.restore()}
        c.rotate(Math.PI/30)
      }
      label(run?'计时中':bank?'已暂停':'就绪',0,15,11,accent);
      c.rotate((now%60000)/60000*2*Math.PI);line(0,9,0,-40,'#ff9360',2.3);
      disk(0,0,4,'#fff0cb');disk(0,0,2,'#c15a37');c.restore();
      label(display(now),120,174,33,white,'center',true,'Consolas',222);
      rect(0,195,240,1,'#36617b');
      if(!laps.length){
        label(run?'按左软键记录分段':'按确认键或 5 '+action,120,225,15,accent,'center',true);
        label('点表盘可'+action+'计时',120,252,13,'#a3c2da')
      }else{
        label('段',23,207,12,'#abcada');label('分段时间',88,207,12,'#abcada');label('累计时间',180,207,12,'#abcada');
        laps.slice(offset,offset+3).forEach(({time,split},i)=>{
          const y=228+i*22,ink=offset+i===0?accent:white;
          label(pad(laps.length-offset-i),23,y,14,ink,'center',true,'Consolas',32);
          label(display(split),88,y,15,ink,'center',true,'Consolas',84);
          label(display(time),180,y,15,ink,'center',true,'Consolas',84)
        });
        if(offset>0)label('▲',231,215,10,accent);
        if(offset+3<laps.length)label('▼',231,273,10,accent)
      }
      footer(run?'分段':'归零',action)
    }
    function touch(x,y){
      if(y>=31&&y<195)return 'OK';
      if(y>=195)return laps.length>3?(y<241?'U':'D'):running()?'LS':'OK'
    }
    return {draw,hit,touch,running,repeat:['U','D'],help:'确认键或 5 开始和暂停，左软键在计时中分段，暂停后归零，上下键翻阅分段。'}
  }
  const tool=({calc:calculator,calendar,watch})[id]();
  canvas.setAttribute('aria-label',title+'。'+tool.help+'右软键返回。');
  function paint(){
    clearTimeout(refresh);
    if(closed)return;
    c.save();header();tool.draw();c.restore();
    refresh=setTimeout(paint,tool.running?.()?32:60005-Date.now()%60000)
  }
  function hit(k){
    if(closed)return;
    if(k==='RS'){exit();return}
    if(k)tool.hit(k);
    if(id==='calc'){
      highlight=k;clearTimeout(unhighlight);unhighlight=setTimeout(()=>{highlight='';paint()},105)
    }
    paint()
  }
  function stopRepeat(){clearTimeout(repeat);repeating=''}
  function key(k,down){
    if(closed)return;
    if(!down){if(k===repeating)stopRepeat();return}
    stopRepeat();hit(k);
    if(!tool.repeat.includes(k))return;
    repeating=k;
    repeat=setTimeout(function tick(){
      if(closed||repeating!==k)return;
      hit(k);repeat=setTimeout(tick,125)
    },425)
  }
  function pointer(e){
    if(closed||!e.isPrimary||e.button!==0)return;
    const r=canvas.getBoundingClientRect(),s=Math.min(r.width/240,r.height/320);
    const x=(e.clientX-r.left-r.width/2)/s+120,y=(e.clientY-r.top-r.height/2)/s+160;
    if(x<0||x>=240||y<31||y>=320)return;
    e.preventDefault();stopRepeat();
    hit(y>=286?(x<80?'LS':x<160?'OK':'RS'):tool.touch(x,y))
  }
  function close(){
    if(closed)return;
    closed=true;clearTimeout(refresh);clearTimeout(unhighlight);stopRepeat();
    canvas.removeEventListener('pointerdown',pointer);window.removeEventListener('blur',stopRepeat);
    if(previousLabel===null)canvas.removeAttribute('aria-label');else canvas.setAttribute('aria-label',previousLabel)
  }
  canvas.addEventListener('pointerdown',pointer);window.addEventListener('blur',stopRepeat);
  paint();return {key,close}
};
