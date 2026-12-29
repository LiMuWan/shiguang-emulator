'use strict';
// A local Java library view. Leave active unset so play() owns all prompts and sessions.
const treasure=(()=>{
  const rows=5,top=64,height=38;
  let selected=null,details=false;
  function select(id){selected=id;details=false}
  function open(){view='treasure';details=false;draw()}
  function entries(){
    const list=state.games.filter(g=>g.kind==='jar');
    const index=Math.max(0,list.findIndex(g=>g.id===selected));
    if(list[index]?.id!==selected)select(list[index]?.id);
    return {list,index,item:list[index],first:Math.max(0,Math.min(index-2,list.length-rows))}
  }
  function pick(){$('#jarFiles').click()}
  function key(k){
    const {list,index,item}=entries();
    if(k==='RS'||k==='0'){
      if(!details)return phoneApps.show();
      details=false
    }else if(k==='LS'){
      if(!details)return pick();
      return play(item)
    }else if(['OK','CALL','5'].includes(k)){
      if(!item)return pick();
      if(details)return play(item);
      details=true
    }else if(!details&&item){
      let next=index;
      if(k==='U'||k==='2')next=(index+list.length-1)%list.length;
      if(k==='D'||k==='8')next=(index+1)%list.length;
      if(k==='L'||k==='4')next=Math.max(0,index-rows);
      if(k==='R'||k==='6')next=Math.min(list.length-1,index+rows);
      select(list[next].id)
    }
    draw()
  }
  function tap(x,y){
    if(y>=287)return key(x<80?'LS':x<160?'OK':'RS');
    const {list,first}=entries();
    if(y>=top+rows*height&&!details&&list.length>rows)return key(x<120?'L':'R');
    if(details||!list.length){
      if(y>=198&&y<240)return key('OK');
      return
    }
    if(y<top||y>=top+rows*height)return;
    const item=list[first+Math.floor((y-top)/height)];
    if(item){select(item.id);details=true;draw()}
  }
  function paint(c){
    const {list,index,item,first}=entries();
    const ink='#153848',pale='#e5f4f9',muted='#426576';
    c.save();
    function text(value,x,y,size,color=ink,align='left',bold=false,width=218){
      c.font=(bold?'bold ':'')+size+'px Arial,"Microsoft YaHei",sans-serif';
      c.textAlign=align;c.textBaseline='middle';c.fillStyle=color;
      let str=String(value);
      if(c.measureText(str).width>width){
        const chars=Array.from(str);
        while(chars.length&&c.measureText(chars.join('')+'…').width>width)chars.pop();
        str=chars.join('')+'…'
      }
      c.fillText(str,x,y)
    }
    box(c,0,0,240,320,'#fff');
    box(c,0,0,240,37,nShade(c,0,37,'#2674a3','#12466b'));
    box(c,0,36,240,2,'#ffb851');
    text('百宝箱',11,19,18,'white','left',true);
    text('拾光仿制 · 离线版',229,19,13,'#fff2c4','right');
    box(c,0,38,240,26,pale);
    text(details?'本地应用详情':'本地 Java 游戏与应用',10,51,13,muted);
    text(list.length?(index+1)+' / '+list.length:'0',230,51,13,muted,'right');
    if(!details&&item){
      list.slice(first,first+rows).forEach((g,i)=>{
        const y=top+i*height,chosen=first+i===index;
        if(chosen)box(c,0,y,240,height,nShade(c,y,y+height,'#2787b7','#16678f'));
        else box(c,9,y+height-1,222,1,'#d9e9ef');
        text(String(first+i+1),30,y+19,12,chosen?'#fff4bd':muted,'right');
        text(title(g),40,y+19,15,chosen?'white':ink,'left',chosen,178);
        if(chosen)text('›',230,y+18,21,'#fff4bd','right')
      });
      if(list.length>rows){
        text('‹ 上一页',10,270,13,muted);text('下一页 ›',230,270,13,muted,'right')
      }else text('只显示本机 JAR 文件',120,270,13,muted,'center')
    }else{
      text(item?title(item):'尚未导入 Java 应用',120,92,17,ink,'center',true);
      if(item){
        text(item.builtin?'来源　拾光内置':'来源　本机导入',11,125,14);
        text(item.hint||'Java ME',11,149,13,muted);
        text('屏幕　'+(item.size&&item.size!=='auto'?item.size:'跟随机型'),11,176,14)
      }else text('选择本机的 .jar 文件即可添加',120,148,14,muted,'center');
      box(c,32,198,176,42,nShade(c,198,240,'#2687af','#115d85'));
      text(item?'启动应用':'导入 JAR',120,219,16,'white','center',true);
      text('不连接梦网，不提供订购',120,266,13,muted,'center')
    }
    box(c,0,287,240,33,'#123047');
    soft(c,details?'启动':'导入',details?'确定':item?'详情':'选择','返回',model);
    c.restore()
  }
  return {open,select,key,tap,paint}
})();
