'use strict';
// The state on the EKA2L1 profile is authoritative. A filename never means an app is installed.
const symbian=(()=>{
  let pending=false;
  async function perform(body,caption,done,retry){
    if(pending){toast('塞班管理器正在处理，请稍候');return}
    pending=true;
    const spinner=el('div','sym-wait',caption);
    const boot=body.action==='launch'||body.action==='card';
    if(boot&&active){toast('请先退出正在运行的应用');pending=false;return}
    modal('塞班管理器',spinner,boot?[['取消']]:[['在后台继续']]);
    const visible=()=>spinner.isConnected&&$('#modal').open;
    try{
      const r=await request('/symbian',body);
      if(r.games){state.games=r.games;renderGames();draw()}
      if(visible())done(r);
      else if(r.sid)await request('/stop',{sid:r.sid});
      else toast(r.message||'塞班操作已完成，请重新打开管理器')
    }catch(e){
      if(visible())modal('操作未完成',e.message,[['关闭'],['返回管理器',retry,'primary']]);
      else toast(e.message)
    }finally{pending=false}
  }
  function handset(r,game,appName){
    closeDialog();releaseAll();
    const g=game?byId(game.id):{kind:'symapp',title:appName||'塞班应用',id:'sys-'+r.uid,uid:r.uid};
    const a={...r,game:g,events:[],saving:Promise.resolve(),turn:r.uid?.toLowerCase()==='0xf01f9b4d'?3:0,
      message:el('div','screenMessage','正在载入 '+title(g)+'…')};
    active=a;
    screenBox.replaceChildren(a.message);gameView(true);renderGames();
    stream(a).catch(e=>problem(a,e))
  }
  function open(g=null,ng=false,restart=false){
    if(g)ng=['n-gage','zip'].includes(g.kind);
    const refresh=()=>open(g?byId(g.id):null,ng);
    const run=(action,extras,caption,callback)=>perform({action,...extras},caption,callback,refresh);
    const launch=(uid,name)=>run('launch',{uid,id:g?.id},'正在核对设备中的应用并启动…',r=>handset(r,g,name));
    if(restart){if(g.kind==='symapp'){const app=g;g=null;return launch(app.uid,app.title)}
      if(g.kind==='zip')return submit();if(g.symUid)return launch(g.symUid)}
    const pick=()=>run('apps',{},'正在读取当前设备的应用列表…',r=>{
      const rows=el('div','sym-apps');
      const sorted=r.apps.filter(app=>app.name!==app.uid||app.uid==='0x20003B78');
      sorted.sort((a,b)=>Number(/^(FreeDink|0x20003B78)$/.test(b.name))-Number(/^(FreeDink|0x20003B78)$/.test(a.name)));
      for(const app of sorted){
        if(app.uid==='0x20003B78')app.name='N-Gage 2.0';
        const b=btn('',()=>launch(app.uid,app.name),'sym-row');
        b.append(el('span','',app.name),el('code','',app.uid));rows.append(b)
      }
      const help=g?'选择与「'+title(g)+'」对应的入口，将记住本次关联。':'点选应用，在手机屏幕中启动。系统组件可能没有可操作的界面。';
      modal('已装应用 · '+sorted.length,[r.apps.length?help:'尚未找到可启动的应用。',rows],[['返回',refresh]])
    });
    function submit(){
      const card=g.kind==='zip',stage=g.kind==='n-gage';
      const msg=card?'正在挂载卡带…':stage?'正在传入游戏包…':'正在安装到虚拟设备，请勿同时打开 EKA2L1…';
      run(card?'card':'install',{id:g.id,confirm:true},msg,r=>{
        if(card)return handset(r,g);
        const current=byId(g.id),actions=[['返回',refresh]];
        if(!card){
          if(current?.symUid)actions.push([stage?'打开 Games':'启动应用',()=>launch(current.symUid),'primary']);
          else actions.push(['查看已装应用',pick,'primary'])
        }
        modal(card?'已请求挂载':stage?'已传入设备':'设备安装结果',r.message,actions)
      })
    }
    function show(s){
      const status=el('div','sym-status');
      const system=!s.installed?'需安装引擎':s.running?'引擎运行中':s.ready?s.device:'缺少设备固件';
      status.classList.toggle('ok',s.ready&&!s.running);
      status.append(el('b','',system),el('span','',s.installed?'EKA2L1 · 已安装':'Windows x64'));
      const content=[status,el('p','sym-note',s.message)];
      const actions=[['关闭'],['刷新',refresh]];
      if(g)content.push(el('div','sym-file',title(g)+'\n'+g.hint));
      if(!s.ready){
        content.push(el('p','sym-note','S60 第三版可导入匹配的 ROM + RPKG 或包含 VPL 的完整固件。选 N95、N96 只切换拾光的手机外观。'));
        const guide=el('a','external','查看官方设备安装指南 ↗');
        guide.target='_blank';guide.rel='noopener noreferrer';guide.href='https://eka2l1.github.io/quickstart/basic/installdevice/';
        content.push(guide)
      }
      if(ng)content.push(el('p','sym-note','一代卡带 ZIP 需要 N-Gage 或 QD 系统，根目录应有 System/Apps。二代 .n-gage 需要兼容的 S60 设备与 Games 客户端，传入后请在客户端内完成安装。'));
      if(!g){
        content.push(btn(ng?'导入卡带 ZIP / .n-gage / 平台 SIS':'导入 SIS / SISX / N-Gage',()=>{closeDialog();$('#files').click()},'sym-row'));
      }
      if(s.installed&&!s.running){
        if(s.ready&&g){
          const action=g.kind==='zip'?'只读挂载并启动':g.kind==='n-gage'?'传入设备':g.symState==='installed'?'重新安装':'安装到设备';
          actions.push([action,submit,g.symUid?'':'primary']);
          if(g.symUid)actions.push([g.kind==='n-gage'?'打开 Games':'启动应用',()=>launch(g.symUid),'primary']);
          content.push(el('p','sym-note','仅处理可信文件。安装会修改虚拟设备的内容。'))
        }
        if(s.ready&&ng&&!g)content.push(btn('在手机中启动 N-Gage 2.0 ›',()=>launch('0x20003B78','N-Gage 2.0'),'sym-row'));
        if(s.ready&&g?.kind!=='zip'){
          content.push(btn(g?'选择已装应用并关联 ›':'查看已装应用 ›',pick,'sym-row'))
        }
        const launchEngine=()=>run('open',{},'正在打开 EKA2L1…',r=>modal('EKA2L1',r.message+'\n完成操作后关闭引擎窗口，再回到这里刷新。',[['关闭'],['刷新',refresh,'primary']]));
        if(!s.ready)actions.push(['打开 EKA2L1',launchEngine,'primary'])
      }else if(!s.installed){
        actions.push(['下载并校验引擎',()=>run('prepare',{},'正在下载官方 Windows x64 引擎并验证文件，可能需要几分钟。',show),'primary'])
      }
      content.push(el('div','qq-note','游戏在当前手机屏幕内运行。按 R 旋转画面，按 Esc 退出。'));
      modal(ng?'N-Gage 游戏':'塞班管理器',content,actions)
    }
    return run('status',{},'正在检测本机设备…',show)
  }
  return {open,replay:g=>open(g,false,true)}
})();
