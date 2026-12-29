// Opaque-origin sandbox. The guest receives a copy of just its own cartridge and save data.
const canvas=document.querySelector('canvas'), dialog=document.querySelector('aside'), edit=document.querySelector('textarea');
const ok=document.querySelector('#accept'),cancel=document.querySelector('#cancel');
const keys={U:12,D:13,L:14,R:15,CALL:16,LS:17,RS:18,OK:20,'*':10,'#':11};
let port, live=false,lastSave='{}',editPtr=0,problem=false;
var Module;
function emit(type,data={}){if(port)port.postMessage({type,...data})}
function fail(){if(!problem){problem=true;emit('error')}}
function runtimeException(err){
  if(err?.name==='ExitStatus'&&live){save();live=false;emit('exit')}
  else fail()
}
window.addEventListener('error',event=>{
  if(event.error?.name==='ExitStatus')event.preventDefault();
  runtimeException(event.error)
});
window.onunhandledrejection=event=>runtimeException(event.reason);
function msg(text) {
  let t=String(text);
  if(/mem_invalid|start_dsm.*: 0x[fF]{4,}|dealevent is nil|start\.mr.*(fail|error)/i.test(t))fail();
  if(/mr_exit|_exit:|exit_mr|mr_stop:/.test(t) && live){save();emit('exit')}
}
function unicode(ptr){
  if(!ptr)return '';
  let s='',bytes=Module.HEAPU8;
  for(let i=ptr;i<Math.min(ptr+8192,bytes.length-1);i+=2){
    const k=bytes[i]*256+bytes[i+1];if(!k)break;s+=String.fromCharCode(k)
  }
  return s;
}
function showDialog(title,text,style,input=false,limit=240){
  dialog.hidden=false;dialog.querySelector('b').textContent=unicode(title);
  edit.value=unicode(text);edit.readOnly=!input;edit.maxLength=Math.min(4096,Math.max(1,limit));
  ok.hidden=style===2;cancel.hidden=style===0;
  if(input)edit.focus();
  return 1;
}
function release(){dialog.hidden=true;edit.blur();emit('focus');return 0}
function answer(n){release();Module._c_event(6,n,0)}
ok.onclick=()=>answer(0);cancel.onclick=()=>answer(1);
function js_dialogCreate(t,x,k){return showDialog(t,x,k)}
function js_dialogRelease(){return release()}
function js_dialogRefresh(h,t,x,k){showDialog(t,x,k);return 0}
function js_textCreate(t,x,k){return showDialog(t,x,k)}
function js_textRelease(){return release()}
function js_textRefresh(h,t,x){return js_dialogRefresh(h,t,x,0)}
function js_editCreate(t,x,k,n){return showDialog(t,x,1,true,n)}
function js_editRelease(){return release()}
function js_editGetText(){
  if(editPtr)Module._my_freeExt(editPtr);
  const s=edit.value.slice(0,edit.maxLength);
  editPtr=Module._my_mallocExt((s.length+1)*2);
  if(editPtr)for(let i=0;i<=s.length;i++){
    const v=s.charCodeAt(i)||0;
    Module.HEAPU8[editPtr+2*i]=v>>8;Module.HEAPU8[editPtr+2*i+1]=v&255
  }
  return editPtr;
}
function js_playSound(){return 0}
function js_stopSound(){return 0}
function js_startShake(){return 0}
function js_stopShake(){return 0}
function setTitle(){}
function save(){
  if(!live)return;
  let n=0,count=0,files=Object.create(null);
  function walk(path,depth){
    if(depth>6)return;
    for(const key of FS.readdir(path)){
      if(key=='.'||key=='..'||key.includes('..')||key.includes('\\'))continue;
      const p=path+'/'+key;
      if(p==='/mythroad/dsm_gm.mrp'||p==='/mythroad/system/gb12.uc2'||p==='/mythroad/system/gb16.uc2')continue;
      let status=FS.lstat(p);
      if(FS.isDir(status.mode))walk(p,depth+1);
      else if(FS.isFile(status.mode)){
        if(++count>256||(n+=status.size)>3*1024*1024)throw Error('limit');
        const buf=FS.readFile(p);
        let raw='';for(let pos=0;pos<buf.length;pos+=16384)raw+=String.fromCharCode(...buf.subarray(pos,pos+16384));
        files[p.slice('/mythroad/'.length)]=btoa(raw);
      }
    }
  }
  try{
    walk('/mythroad',0);
    let json=JSON.stringify(files);
    if(lastSave!==json){lastSave=json;emit('save',{files})}
  }catch{emit('overflow')}
}
function input(ev){
  let data=ev.data;
  if(data.type==='close'){save();emit('closed');return}
  if(!live||problem)return;
  if(data.type==='key'){
    const {down,key}=data;
    if(!dialog.hidden){
      if(down&&['OK','LS','RS'].includes(key)) answer(+(key==='RS'||ok.hidden));return;
    }
    let k=keys[key]??Number(key);
    if(Number.isInteger(k))Module._c_event(down?0:1,k,0);
  }
}
window.addEventListener('message',e=>{
  if(e.source!==parent||port||!e.ports[0])return;
  port=e.ports[0];port.onmessage=ev=>{try{input(ev)}catch(err){runtimeException(err)}};
  const {runtime,game,saves}=e.data;
  Module={canvas,noExitRuntime:true,wasmBinary:runtime[1],print:msg,printErr:msg,onAbort:fail,
    preRun:[()=>{
      for(const dir of ['/mythroad','/mythroad/plugins','/mythroad/plugins/ose','/mythroad/system']) FS.mkdir(dir);
      ['/cfunction.ext','/mythroad/system/gb12.uc2','/mythroad/system/gb16.uc2','/mythroad/dsm_gm.mrp']
        .forEach((p,i)=>FS.writeFile(p,new Uint8Array(i===3?game:runtime[i+2])));
      for(const [file,encoded] of Object.entries(saves)){
        if(!file||file.startsWith('/')||file.includes('..')||file.includes('\\')||file.includes('\0'))continue;
        const target='/mythroad/'+file;
        if(FS.analyzePath(target).exists)continue;
        const parts=file.split('/');parts.pop();let dir='/mythroad';
        for(const part of parts){dir+='/'+part;if(!FS.analyzePath(dir).exists)FS.mkdir(dir)}
        FS.writeFile(target,Uint8Array.from(atob(encoded),c=>c.charCodeAt(0)))
      }
    }],
    onRuntimeInitialized(){setTimeout(()=>{if(!problem){live=true;emit('ready');setInterval(save,2500)}},100)}
  };
  const script=document.createElement('script');
  const url=URL.createObjectURL(new Blob([runtime[0]],{type:'text/javascript'}));
  script.src=url;script.onerror=fail;script.onload=()=>URL.revokeObjectURL(url);
  document.body.append(script)
},{once:true});
document.addEventListener('keydown',e=>{if(e.key==='Escape')emit('exit')});
canvas.addEventListener('wheel',e=>{
  e.preventDefault();
  emit('wheel',{delta:e.deltaY*(e.deltaMode?32:1),x:e.clientX,y:e.clientY})
},{passive:false});
canvas.addEventListener('pointerdown',e=>{e.preventDefault();canvas.setPointerCapture(e.pointerId);mouse(e,2)});
canvas.addEventListener('pointermove',e=>{if(e.buttons)mouse(e,12)});
canvas.addEventListener('pointerup',e=>mouse(e,3));
function mouse(e,k){
  if(!live)return;
  const r=canvas.getBoundingClientRect(),s=Math.min(r.width/240,r.height/320);
  const x=Math.floor((e.clientX-r.left-r.width/2)/s+120),y=Math.floor((e.clientY-r.top-r.height/2)/s+160);
  if(x>=0&&x<240&&y>=0&&y<320)Module._c_event(k,x,y)
}
