'use strict';
const devicePicker=(()=>{
  const button=$('#modelPicker'),popup=$('#modelPopup'),input=$('#modelQuery');
  const list=$('#modelOptions'),root=$('#models'),catalog=new Map();
  let cursor,rows=[];
  const fold=s=>s.normalize('NFKC').toLowerCase().replace(/×/g,'x').replace(/[\s·_-]/g,'');
  const detail=m=>m.style+' · '+m.width+' × '+m.height;
  // Render expensive SVG thumbnails only when their rows approach the viewport.
  // Copy the wallpaper into a separate canvas so opening the list never moves it.
  function thumbnail(node,id){
    const slot=mountPhone(node,id),wall=wallpapers[id];
    const copy=plane(wall.width,wall.height);
    copy.getContext('2d').drawImage(wall,0,0);
    slot.append(copy)
  }
  const visible=new IntersectionObserver(entries=>{
    for(const {target,isIntersecting} of entries){
      if(!isIntersecting||!target.isConnected||target.childElementCount)continue;
      visible.unobserve(target);
      thumbnail(target,target.closest('[data-device]').dataset.device)
    }
  },{root:list,rootMargin:'70px'});
  function display(id){
    const m=catalog.get(id);
    button.querySelector('b').textContent=m.name;
    button.querySelector('em').textContent=detail(m);
    button.setAttribute('aria-label','选择机型，当前为 '+m.name);
    thumbnail(button.querySelector('.tiny'),id);
    for(const row of list.querySelectorAll('[data-device]')){
      row.setAttribute('aria-selected',String(row.dataset.device===id))
    }
  }
  function move(row){
    cursor?.classList.remove('pointed');
    cursor=row;
    if(!row){input.removeAttribute('aria-activedescendant');return}
    row.classList.add('pointed');
    input.setAttribute('aria-activedescendant',row.id);
    const r=row.getBoundingClientRect(),box=list.getBoundingClientRect();
    if(r.top<box.top)list.scrollTop+=r.top-box.top;
    else if(r.bottom>box.bottom)list.scrollTop+=r.bottom-box.bottom
  }
  function filterModels(){
    const terms=input.value.trim().split(/\s+/).map(fold);
    rows=[];
    for(const group of list.children){
      let matches=0;
      for(const row of group.querySelectorAll('[data-device]')){
        row.hidden=!terms.every(t=>row.dataset.match.includes(t));
        if(!row.hidden){rows.push(row);matches++}
      }
      group.hidden=!matches
    }
    $('#modelEmpty').hidden=!!rows.length;
    list.hidden=!rows.length;
    list.scrollTop=0;
    move((!input.value&&rows.find(row=>row.dataset.device===model))||rows[0])
  }
  function place(){
    if(popup.hidden)return;
    const r=button.getBoundingClientRect();
    const above=r.top-18,below=innerHeight-r.bottom-18;
    const up=below<285&&above>below;
    popup.classList.toggle('opens-up',up);
    popup.style.maxHeight=Math.max(144,Math.min(484,up?above:below))+'px'
  }
  function open(){
    if(busy||!popup.hidden)return;
    releaseAll();
    popup.hidden=false;
    for(const el of [button,input])el.setAttribute('aria-expanded','true');
    input.value='';place();filterModels();input.focus({preventScroll:true})
  }
  function close(restoreFocus=false){
    if(popup.hidden)return;
    popup.hidden=true;
    for(const el of [button,input])el.setAttribute('aria-expanded','false');
    move(null);
    if(restoreFocus)button.focus({preventScroll:true})
  }
  function choose(row,keyboard){
    if(!row)return;
    close(keyboard);
    selectPhone(row.dataset.device)
  }
  function init(devices){
    const brands=new Map();
    for(const m of devices){
      catalog.set(m.id,m);
      if(!brands.has(m.brand)){
        const group=el('div','model-group');
        group.setAttribute('role','group');
        group.setAttribute('aria-label',m.brand);
        group.append(el('div','group-title',m.brand));
        brands.set(m.brand,group);
        list.append(group)
      }
      const row=el('div','model-row'),mini=el('span','tiny'),info=el('span','model-copy');
      row.id='model-'+m.id;
      row.dataset.device=m.id;
      const shortName=m.name.replace(/^\S+\s+/,'');
      row.dataset.match=[m.brand+shortName,m.name,m.style,m.aliases||'',m.id,m.width+'x'+m.height].map(fold).join(' ');
      row.setAttribute('role','option');
      info.append(el('b','',m.name),el('em','',detail(m)));
      row.append(mini,info);
      row.insertAdjacentHTML('beforeend',svg('check'));
      brands.get(m.brand).append(row);
      visible.observe(mini)
    }
    $('#modelCount').textContent=catalog.size+' 款';
    $('.model-search').insertAdjacentHTML('afterbegin',svg('searchBtn'))
  }
  button.onclick=()=>popup.hidden?open():close();
  button.onkeydown=e=>{
    if(e.key==='ArrowDown'||e.key==='ArrowUp'){
      e.preventDefault();e.stopPropagation();open()
    }
  };
  input.oninput=filterModels;
  input.addEventListener('keydown',e=>{
    if(e.isComposing)return;
    if(e.key==='Escape'){e.preventDefault();close(true)}
    else if(e.key==='Enter'){e.preventDefault();choose(cursor,true)}
    else if((e.key==='ArrowDown'||e.key==='ArrowUp')&&rows.length){
      e.preventDefault();
      move(rows[(rows.indexOf(cursor)+(e.key==='ArrowUp'?-1:1)+rows.length)%rows.length])
    }
  });
  list.addEventListener('click',e=>choose(e.target.closest('[data-device]'),false));
  list.addEventListener('mousedown',e=>{if(e.target.closest('[data-device]'))e.preventDefault()});
  for(const event of ['pointerdown','focusin']){
    document.addEventListener(event,e=>{if(!root.contains(e.target))close()},true)
  }
  window.addEventListener('blur',()=>close());
  window.addEventListener('resize',place);
  window.addEventListener('scroll',place,{passive:true});
  window.visualViewport?.addEventListener('resize',place);
  return {init,display,close,get:id=>catalog.get(id)}
})();
