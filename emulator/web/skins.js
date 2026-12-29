/* Original vector device shells. All geometry, lettering and touch targets are local.
   Each instance owns a fresh SVG ID namespace so a chooser can show the same model. */
(() => {
  'use strict';
  const KEYS = ['1','2','3','4','5','6','7','8','9','*','0','#'];
  const T9 = ['', 'abc','def','ghi','jkl','mno','pqrs','tuv','wxyz','+','',''];
  const NAMES = {LS:'左软键', RS:'右软键', CALL:'接听', END:'挂断', U:'上', D:'下', L:'左', R:'右', OK:'确认'};
  let serial = 0;
  const paint = v => v.startsWith('@') ? `url(#k-${v.slice(1)})` : v;
  const sty = (f,s,w) => `fill="${paint(f)}"${s?` stroke="${paint(s)}" stroke-width="${w}"`:''}`;
  const rect = (x,y,w,h,r,f,s,sw=1) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" ${sty(f,s,sw)}/>`;
  const circ = (x,y,r,f,s,sw=1) => `<circle cx="${x}" cy="${y}" r="${r}" ${sty(f,s,sw)}/>`;
  const oval = (x,y,a,b,f) => `<ellipse cx="${x}" cy="${y}" rx="${a}" ry="${b}" fill="${paint(f)}"/>`;
  const path = (d,f,s,sw=1) => `<path d="${d}" ${sty(f,s,sw)}/>`;
  const line = (d,c,w=1) => path(d,'none',c,w);
  const g = (transform,body,opacity=1) => `<g transform="${transform}" opacity="${opacity}">${body}</g>`;
  const trans = (x,y,body,op=1) => g(`translate(${x} ${y})`,body,op);
  const label = (x,y,t,fs,fill,weight=500,style='') =>
    `<text x="${x}" y="${y}" text-anchor="middle" font-size="${fs}" font-weight="${weight}" fill="${paint(fill)}" style="${style}">${t}</text>`;
  const stops = source => source.split(' ').map(item=>{
    const [pct,rgb,alpha] = item.split(':');
    return `<stop offset="${pct}%" stop-color="#${rgb}" stop-opacity="${alpha||1}"/>`;
  }).join('');
  const grad = (id,values,slope='x') => {
    const axis = {x:'x2="1" y2="0"',y:'x2="0" y2="1"',d:'x2="1" y2="1"',r:'x1="1" y1="0" x2="0" y2="1"'}[slope];
    return `<linearGradient id="k-${id}" ${axis}>${stops(values)}</linearGradient>`;
  };
  const defs = () => [
    grad('steel','0:444b50 1:bac5c9 3:ffffff 5:9ca6ad 8:ebeeef 19:c9cfd3 38:fcfcfb 58:c7cbd0 75:eff1f1 91:aeb4b9 96:e9eced 98:ffffff 100:767f87'),
    grad('edge','0:252a31 1:838b98 2:fbffff 3:a9afb7 4:474f55 9:b8bec2 19:edf0f2 32:838e99 52:f3f6fa 74:626b76 84:f2f3f3 94:70767c 97:262c37 98:ffffff 99:9cabb4 100:252b30'),
    grad('rim','0:69798b 5:ffffff 15:cbd2db 28:feffff 42:8896a0 50:f1f5f7 58:69727b 75:464e56 82:edf2f6 100:afb8bf','d'),
    grad('nickel','0:e8eef0 7:ffffff 12:cbd5dd 31:818890 49:eef1f3 58:ffffff 75:99a1aa 100:4e555d','y'),
    grad('black','0:585d66 4:363c42 12:17191e 37:101116 59:17191c 85:24272c 96:15181a 100:343538','d'),
    grad('glass','0:505663 9:252a31 24:0e1015 41:13161c 62:0a0b0d 82:15161a 100:050709','d'),
    grad('key','0:7c8590 4:404550 9:31353d 38:1b1e23 60:16181c 86:22252c 94:2c3037 98:101216 100:050507','y'),
    grad('glint','0:ffffff:.24 35:ffffff:.045 47:ffffff:.08 47.2:ffffff:0 100:ffffff:0','d'),
    grad('seam','0:252b31 8:44505e 45:949ba2 80:606a76 100:1c2025'),
    grad('darkrim','0:06090e 15:636e7b 40:252f3e 70:9aa4af 85:22252a 100:07080a','d'),
    grad('letter','0:ffffff 25:fcfdff 57:dde2e7 93:f4f9ff 100:b6bdc3','y'),
    grad('led','0:73fc95 50:42e969 100:36c24a','y'),
    grad('end','0:ff817d 39:ff473e 100:ec3030','y'),
    grad('recess','0:010615:.95 4:0c1626:.80 14:09152b:.40 42:062030:.20 87:3d92ce:.18 97:b9ecff:.54 100:eefaff:.87','y'),
    grad('n-press','0:192636 4:394952 8:808e9f 15:a8b9c8 48:bccbd5 68:c6d3df 94:cfdfeb 100:f5ffff','y'),
    grad('s-press','0:000000 9:000207 12:263039 20:111822 66:0b2030 93:1f384e 97:6793b3 100:11161c','y'),
    grad('m-press','0:253063:.91 7:4866a1:.73 21:7091c7:.69 48:83bceb:.53 84:91d4f7:.44 98:a0efff:.96 100:d3fdff','y'),
    '<pattern id="k-brush" width="320" height="14" patternUnits="userSpaceOnUse">'+
      [0,.8,2.6,3.1,4.5,5.9,6.5,7.8,8.9,10.2,11.7,12.6].map((v,i)=>
        `<path d="M0 ${v}h320" stroke="${i%2?'#fff':'#17212b'}" stroke-opacity="${i%3?.085:.14}" stroke-width=".55"/>`).join('')+'</pattern>',
    '<pattern id="k-holes" width="5" height="4" patternUnits="userSpaceOnUse">'+circ(1.5,2.25,1.14,'#515559')+circ(1.5,1.7,1.07,'#020405')+circ(4,0,1.04,'#030507')+circ(4,4,1.04,'#030507')+'</pattern>'
  ].join('');

  function speaker(cx,y,width,h){
    const x=cx-width/2;
    return rect(x-1,y,width+2,h+1,h/2,'#07080a','@seam',1.3)+
      rect(x+1,y+1.5,width-2,h-2,h/2,'@holes')+
      line(`M${x+4} ${y+h+1}h${width-8}`,'#8d98a7',.75);
  }
  function callGlyph(x,y,hang=false,size=1) {
    const handset='M-17 1q.5-3 6-5Q0-7.5 11-4q5.5 2 6 5l.3 3q0 1.3-1.7 1.1l-6.3-1q-1.2-.2-1.2-1.7V-.3Q0-3-8.1-.3v2.7q0 1.5-1.2 1.7l-6.3 1q-1.7.2-1.7-1.1Z';
    return g(`translate(${x} ${y}) rotate(${hang?0:-144}) scale(${size})`,
      path(handset,hang?'@end':'@led',hang?'#c0242a':'#319847',.55));
  }
  function cassette(x,y,color){
    return trans(x,y,circ(-4,0,3.2,'none',color,1.7)+circ(4,0,3.2,'none',color,1.7)+line('M-4 3.2h8',color,1.7));
  }
  function spaceMark(x,y,c){
    return trans(x,y,line('M-6 -3v4h12v-4',c,1.8));
  }
  // Fixed recess, moving cap and stationary hit target are independent. Nothing
  // in the input layer, the screen or a neighbouring key has to be translated.
  function cap(key,face,well,kind='number'){
    return `<g class="k21-cap k21-${kind}" data-cap="${key}"><g class="k21-pocket">${well}</g><g class="k21-face">${face}</g></g>`;
  }
  function arrows(cx,cy,r,fill,size=1,round=true){
    // Each sector's local up points away from the spindle. Compress the
    // engraved arrow and rim radially toward the centre on a press.
    const shade=round
      ? path('M-38.7-39A55 55 0 0 1 38.7-39L24.4-24.6A34.7 34.7 0 0 0-24.4-24.6Z','@recess')+
        line('M-37-37.3A52.6 52.6 0 0 1 37-37.3','#030815',2.3)
      : path('M-48-48Q-44-54-37-54H37Q44-54 48-48L31-31Q29-34 25-34H-25Q-29-34-31-31Z','@recess')+
        line('M-43-49Q-40-51-35-51H35Q40-51 43-49','#354054',2.2);
    return ['U','R','D','L'].map((key,i)=>g(`translate(${cx} ${cy}) rotate(${i*90})`,
      cap(key,g(`translate(0 ${-r}) scale(${size})`,path('M-5 2.3L0-1.9 5 2.3Z',fill)),shade,'rocker')
    )).join('');
  }
  function lens(x,y,r){
    return circ(x,y,r,'#161921','@darkrim',1.1)+circ(x,y,r*.62,'#080b12')+circ(x-r*.2,y-r*.22,r*.23,'#4f576b');
  }
  function well(x,y,w,h){
    return rect(x-6,y-6,w+12,h+12,5,'#111419','@seam',.9)+
      rect(x-3.6,y-3.6,w+7.2,h+7.2,3.3,'#020507','#010203',2)+
      rect(x-1,y-1,w+2,h+2,1.1,'#04111c','#404854',.55);
  }
  class Shell {
    constructor(width,height,lcd){ this.w=width;this.h=height;this.lcd=lcd;this.hits=[]; }
    hit(key,x,y,w,h,curve='4%',clip=''){
      const box=this.box(x,y,w,h);
      this.hits.push(`<button type="button" aria-label="${NAMES[key]||key}" data-key="${key}" class="k21-hit" style="${box};--curve:${curve};${clip?'clip-path:polygon('+clip+')':''}"></button>`);
    }
    hardware(action,name,x,y,w,h){
      this.hits.push(`<button type="button" aria-label="${name}" title="${name}" data-hardware="${action}" class="k21-hit" style="${this.box(x,y,w,h)};--curve:23%"></button>`);
    }
    box(x,y,w,h){
      return `left:${x/this.w*100}%;top:${y/this.h*100}%;width:${w/this.w*100}%;height:${h/this.h*100}%`;
    }
    pad(cx,cy,r,m,round=false) {
      if(round){
        // Four annular hit areas line up with the engraved arrows, including at diagonals.
        const wedge=(angle,radius,index)=>{
          const t=(angle*90-135+index*7.5)*Math.PI/180;
          return [Math.cos(t)*radius,Math.sin(t)*radius];
        };
        ['U','R','D','L'].forEach((key,angle)=>{
          const nodes=Array.from({length:13},(_,i)=>wedge(angle,r,i))
            .concat(Array.from({length:13},(_,i)=>wedge(angle,m,12-i)));
          const xs=nodes.map(pt=>pt[0]),ys=nodes.map(pt=>pt[1]);
          const x=Math.min(...xs),y=Math.min(...ys);
          const w=Math.max(...xs)-x,h=Math.max(...ys)-y;
          const clip=nodes.map(([u,v])=>((u-x)*100/w).toFixed(2)+'% '+((v-y)*100/h).toFixed(2)+'%').join(',');
          this.hit(key,cx+x,cy+y,w,h,'0',clip);
        });
        this.hit('OK',cx-m,cy-m,m*2,m*2,'50%');
        return;
      }
      const a=50*(1-m/r),b=100-a;
      const corner='6%';
      // The centers of all five bounding boxes are live. No invisible button spans the OK key.
      this.hit('U',cx-r,cy-r,2*r,r-m,corner,`0 0,100% 0,${b}% 100%,${a}% 100%`);
      this.hit('D',cx-r,cy+m,2*r,r-m,corner,`${a}% 0,${b}% 0,100% 100%,0 100%`);
      this.hit('L',cx-r,cy-r,r-m,2*r,corner,`0 0,100% ${a}%,100% ${b}%,0 100%`);
      this.hit('R',cx+m,cy-r,r-m,2*r,corner,`100% 0,100% 100%,0 ${b}%,0 ${a}%`);
      this.hit('OK',cx-m,cy-m,m*2,m*2,'12%');
    }
    render(id,drawing){
      const uid='ks'+(++serial)+'-';
      const art=(`<svg class="k21-case" aria-hidden="true" focusable="false" viewBox="0 0 ${this.w} ${this.h}" xmlns="http://www.w3.org/2000/svg" stroke="none" stroke-linejoin="round" stroke-linecap="round"><defs>${defs()}</defs>${drawing}</svg>`).replaceAll('id="k-','id="'+uid).replaceAll('url(#k-','url(#'+uid);
      return `<div class="k21-cradle"><div class="k21-handset" data-model="${id}" style="--fit-w:${this.w*100/this.h}cqh;--fit-h:${this.h*100/this.w}cqw">${art}<div class="lcd" style="${this.box(...this.lcd)}"></div>${this.hits.join('')}</div></div>`;
    }
  }


  // 6300. A continuous black upper pane sinks into two brushed steel side rails.
  function nokiaWord() {
    const shapes = [
      'M0 20V0h10l13 14V0h7v20H20L7 6v14Z',
      'M38 0h20q6 0 6 5v10q0 5-6 5H38q-5 0-5-5V5q0-5 5-5ZM42 5q-2 0-2 2v6q0 2 2 2h13q2 0 2-2V7q0-2-2-2Z',
      'M67 0h7v8L86 0h10L82 9.5 97 20H86l-12-9v9h-7Z',
      'M99 0h7v20h-7Z',
      'M108 20L119 0h10l11 20h-8l-1.8-3.6h-12.5L116 20ZM120 12h8l-4-8Z'
    ];
    return `<g transform="translate(106.7 46.5) scale(.905 .91)" fill-rule="evenodd">${shapes.map(s=>path(s,'@letter')).join('')}</g>`;
  }
  function nokiaNumbers(p) {
    const ink='#142133';
    let out=rect(17,562,306,205,9,'@steel','#525962',1.2)+rect(18,563,304,203,8,'@brush');
    const x0=18,y0=564,w=304/3,h=50.25;
    for(let row=0;row<4;row++){
      const y=y0+row*h;
      out+=rect(18.8,y,302.4,h-1,3,'@n-satin')+rect(18.8,y+1,302.4,h-3,2,'@brush');
      if(row)out+=line(`M19 ${y-.6}H321`,'#3d4854',1.5)+line(`M20 ${y+.65}H320`,'#fafdff',1);
    }
    KEYS.forEach((key,i)=>{
      const col=i%3,row=Math.floor(i/3),x=x0+col*w,y=y0+row*h,c=x+w/2,v=y+h/2;
      p.hit(key,x,y,w,h);
      if(col)out+=line(`M${x} ${y+.4}v${h-1}`,'#52606c',1.1)+line(`M${x+1} ${y+1}v${h-2}`,'#fff',1);
      const xx=c-(i===10?0:i===6||i===8?19:14);
      let stamp=label(xx,v+(i===9?15:10.8),key,i===9?42:31,ink,500);
      if(i===0)stamp+=cassette(c+11,v,ink);
      else if(i===10)stamp+=spaceMark(c+20,v+1,ink);
      else if(i===11)stamp+=trans(c+14,v,line('M-6 3l6-6 6 6m-9-2v4h6v-4',ink,1.4));
      else stamp+=label(c+14,v+5.6,T9[i],i===9?20:16,ink,500);
      if(i===4)for(const offset of [-40,40]){
        stamp+=rect(c+offset-1.1,v-5,2.2,10,1,'#b1bac3','#67717a',.7)+line(`M${c+offset-.45} ${v-4}v8`,'#fff',1.3);
      }
      out+=cap(key,stamp,rect(x+.7,y,w-1.4,h-1,2.8,'@n-press','#344558',1.3)+
        rect(x+1.7,y+4,w-3.4,h-6,2,'@brush')+line(`M${x+3} ${y+h-2}h${w-6}`,'#faffff',1.6));
    });
    return out;
  }
  function nokiaNav(p) {
    let out=rect(17.7,441.2,304.6,118.4,11,'#030407','#474e55',1);
    for(let i=0;i<2;i++){
      const x=i?226:20,center=x+47;
      out+=rect(x,443.5,94,55,8,'@key','#000',1)+rect(x,500.3,94,56,8,'@key','#000',1);
      out+=line(`M${x+4} 498.5h86`,'@seam',1);
      out+=cap(i?'RS':'LS',rect(center-16,469,32,3.1,1.4,'#fff'),
        rect(x,443.5,94,55,8,'@recess','#000',1.6),'soft');
      out+=cap(i?'END':'CALL',callGlyph(center,529,!!i,1.12),
        rect(x,500.3,94,56,8,'@recess','#000',1.6),'soft');
      p.hit(i?'RS':'LS',x,443,94,56,'8%');
      p.hit(i?'END':'CALL',x,499,94,58,'8%');
    }
    out+=rect(112.5,442,115,116,19,'#000','#2e3034',1)+
      rect(115,444,110,112,17,'@rim','#0a0e11',1.4)+
      rect(117,446,106,108,15,'@n-nav','#eef2f3',.9)+
      rect(119,448,102,104,13,'none','#70777b',.8)+
      rect(137,466,66,68,8.8,'@rim','#7b848d',1)+
      rect(139,468,62,64,8,'#020509','#4d5359',.8)+
      cap('OK',rect(141.5,470.5,57,59,5.5,'@n-ok','#30333a',1.1)+
        rect(142,471,56,58,5,'@glint'),rect(139,468,62,64,8,'@recess'),'center')+
      arrows(170,500,43.5,'#595f68',.9,false);
    p.pad(170,500,56,31);
    return out;
  }
  function nokia() {
    const p=new Shell(340,800,[41,85,258,344]);
    const face='M49 10H291Q323 10 323 42V541Q323 561 304 561H36Q17 561 17 541V42Q17 10 49 10Z';
    return p.render('nokia',[
      '<defs>',
      grad('n-satin','0:ffffff:.88 4:ffffff:.28 24:ffffff:.15 61:8191a0:.05 87:263748:.11 95:0d1c2f:.21 100:ffffff:.48','y'),
      grad('n-nav','0:9da3a9 9:f8fafb 19:dfdfdc 35:b9c0c6 46:e6e9ed 54:fafbfc 75:9da2a5 85:ecf0f6 100:909ba6','d'),
      grad('n-ok','0:303139 27:191a1f 50:101115 91:222226 100:303036','y'),
      '</defs>',
      rect(7,8,326,788,36,'#292d30','#363b41',1.3),
      rect(3.6,47,5,134,2,'@nickel','#40464e',.9),
      rect(331,190,7,92,2,'@nickel','#3b4148',1),
      rect(331,284,7,89,2,'@nickel','#3b4148',1),
      rect(5.5,3,329,793,36,'@edge','#1c2026',1.2),
      rect(9,5.7,322,787,34,'@steel','#ebf1f5',.9),
      rect(10.8,6.8,318.4,783.7,32,'@brush','#676c75',.72),
      rect(13,7.8,314,782,32,'none','#f3f4f4',1.1),
      rect(14.6,9.4,310.8,778.5,30,'none','#7c888f',.95),
      path(face,'@glass','#101216',1.6),
      path('M26 142V44Q26 17 51 17H290Q317 17 317 44V113','none','#676c75',1),
      path(face,'@glint'),
      line('M17.8 61V437M322 61V437','#343840',1.3),
      speaker(170,22,79,8.1),
      nokiaWord(),
      well(...p.lcd),
      nokiaNav(p),
      nokiaNumbers(p),
      line('M29 767Q170 768 311 767','#697786',1.2),
      line('M29 769Q170 770 311 769','#fff',1.1),
      circ(170,778,3.2,'#0f161c','#f1f5f7',.8),
      circ(170,777.4,2.3,'#07090c')
    ].join(''));
  }


  // D900. The top slider sits above a narrower leather-black back shell.
  function samsungNumbers(p) {
    let out=rect(16.5,590,287,206,9,'#000206','#363c47',1.3);
    for(let row=0;row<4;row++){
      const y=590+row*51;
      out+=rect(20,y+1,280,49.8,5,'@s-key','#07080a',1)+
        line(`M27 ${y+2}H293`,'#717682',.9)+
        path(`M21 ${y+31}Q160 ${y+23} 299 ${y+31}v11q0 6-7 6H28q-7 0-7-6Z`,'@s-shine');
    }
    for(let i=0;i<12;i++){
      const x=20+i%3*280/3,y=591+Math.floor(i/3)*51,c=x+140/3,t=y+25;
      const key=KEYS[i], pale='#e0f2ff';
      p.hit(key,9.6+x*.94,11+y*.99,280/3*.94,51*.99);
      if(i%3)out+=line(`M${x} ${y}v49`,'#02050a',2)+line(`M${x+1.3} ${y+2}v45`,'#3d424b',.8);
      let stamp=label(c-14,t+(i===9?15:10.3),key,i===9?37:29,'#edf7ff',600);
      if(i===0)stamp+=cassette(c+14,t,'#c0dcff');
      else if(i===11)stamp+=trans(c+15,t,path('M-6-5h4l5-5v20l-5-5h-4Z',pale)+line('M6-4q3 4 0 8M-10-2v4',pale,1.25));
      else if(i===9)stamp+=trans(c+13,t,rect(-4,-1,9,7,1,'none',pale,1.4)+line('M-2-1v-3q0-5 5-4 2 .6 2 3',pale,1.6));
      else stamp+=label(c+15,t+5,i===10?'+':T9[i].toUpperCase(),i===10?20:13.5,pale,600);
      if(i===4)stamp+=rect(c-9,t+16,18,2.9,1.4,'#7a8a98','#050509',.75);
      out+=cap(key,stamp,rect(x+.6,y,280/3-1.2,49.5,4,'@s-press','#010204',1.3)+
        line(`M${x+5} ${y+47}h${280/3-10}`,'#95cced',1.4));
    }
    return out;
  }
  function samsungNav(p){
    let out=path('M16 456H304V532Q304 566 278 567L180 575H140L42 567Q16 566 16 532Z','@s-face','#030406',1.3);
    for(let side=0;side<2;side++){
      const mirror=side?'translate(320 0) scale(-1 1)':'';
      out+=g(mirror,
        path('M23 461H125Q99 477 99 511H22Z','@s-soft','#060a10',1.8)+
        path('M22 514H99Q100 553 133 567L46 561Q23 559 22 531Z','@s-soft','#07090d',1.6)+
        line('M24 462L112 462M24 514H96','#979eae',.8)+
        line('M25 512H100','#737d88',1.2)+
        cap(side?'RS':'LS',line('M46 486h6m6 0h6m6 0h6','#f4fcff',3),
          path('M23 461H125Q99 477 99 511H22Z','@recess','#010207',2),'soft')
      );
      let receiver=callGlyph(side?258:62,538,!!side,1.02);
      if(side)receiver+=trans(258,533.6,line('M-4.2-6a5.7 5.7 0 1 0 8.4 0M0-8v5','#ff6565',1.6));
      out+=cap(side?'END':'CALL',receiver,
        g(mirror,path('M22 514H99Q100 553 133 567L46 561Q23 559 22 531Z','@recess','#010207',2)),'soft');
      p.hit(side?'RS':'LS',side?221:20,457,79,56,'4%');
      p.hit(side?'END':'CALL',side?221:20,513,79,51,'9%');
    }
    const x=160,y=513;
    out+=circ(x,y,63,'#000103','#6c7179',.85)+
      circ(x,y,61,'@rim','#333a43',1)+
      circ(x,y,58.6,'@darkrim','#d7dce1',.7)+
      circ(x,y,56.6,'@s-ring','#030508',1.6)+
      circ(x,y,53,'none','#656b73',1)+
      circ(x,y,35.8,'#030409','#0b0d0e',2)+
      circ(x,y,34.2,'@rim','#b9bec2',.9);
    // Internet / confirm symbol etched into the centre cap.
    const select=circ(x,y,31.6,'@s-select','#12171f',1.7)+
      path('M132 509A28.5 28.5 0 0 1 188 509Q159 514 132 509Z','@s-shine')+
      trans(x,y,g('skewX(-14)',circ(.35,-11.5,3.6,'#cbdffc')+path('M-3-5Q3-8 4-4L2 9Q2 12 8 8L8 11Q-3 19-4 12L-2-1Q-2-3-7 0L-7-3Z','#e2f1ff'))+
        line('M-15-1C-40 22 12 18 19 0Q22-8 11-8','#9ad7ff',1.8));
    out+=cap('OK',select,circ(x,y,34,'@s-press'),'center')+arrows(x,y,44.8,'#cacfd8',.89);
    p.pad(x,y,61,31,true);
    return out;
  }
  function samsung(){
    const p=new Shell(320,826,[31,77,258,344]);
    const upper='M50 4H270Q311 4 313 44L315 476V533Q315 573 271 580Q160 598 49 580Q5 573 5 533V476L7 44Q9 4 50 4Z';
    const face='M49 13H271Q303 13 304 48L307 532Q307 565 272 571Q160 588 48 571Q13 565 13 532L16 48Q17 13 49 13Z';
    return p.render('samsung',[
      '<defs>',
      grad('s-frame','0:252b33 1:646c77 2:c6ccd4 3:383f4b 4:16191e 16:3c4350 49:11151a 86:323743 96:22262e 98:98a1ae 99:535a67 100:0c0d0e'),
      grad('s-face','0:414754 21:20242d 44:090a0f 78:12151b 100:07070b','d'),
      grad('s-soft','0:626671 4:3d4049 47:191b22 51:11131a 76:1a1c21 98:30353e 100:0b0c10','y'),
      grad('s-ring','0:050608 17:666c73 33:333841 48:1d2025 58:121418 68:15181f 85:434851 100:07080b','r'),
      grad('s-select','0:687384 23:32404f 46:10151c 66:080d16 92:1e2732 100:454c57','y'),
      grad('s-key','0:3e444d 11:222832 34:1b1d25 79:0c0e14 92:15171d 97:292d34 100:070709','y'),
      grad('s-shine','0:ffffff:.17 55:ffffff:.03 100:ffffff:0','y'),
      grad('s-shadow','0:000000:.92 46:000000:.4 100:000000:0','y'),
      '</defs>',
      '<g class="k21-slider">',
      rect(12,332,296,489,36,'@s-frame','#08090d',1.5),
      rect(15,419,290,399,35,'none','#545963',.9),
      rect(19,429,282,386,31,'#15181f','#090b0e',2),
      rect(19,568,282,246,29,'@s-frame'),
      line('M19 556V771Q19 804 43 811M301 556V771Q301 804 277 811','#a9b1bd',1.2),
      line('M22 558V769M298 558V769','#080d14',2.3),
      g('translate(9.6 11) scale(.94 .99)',samsungNumbers(p)),
      rect(126,804,68,5.3,2.5,'#0a0b0f','#464952',.7),
      rect(130,805,60,3.2,1.6,'@holes'),
      '</g>',
      '<g class="k21-lip-shadow">'+rect(13,569,294,53,4,'@s-shadow')+'</g>',
      rect(1.8,181,7.5,123,3,'@s-frame','#1b1d22',1)+line('M2 241H9','#c4c7ce',1.2),
      rect(311,338,7,62,2.6,'@s-frame','#16171f',1),
      trans(0,4,path(upper,'#07080c','#010306',1.9)),
      path(upper,'@s-frame','#11151c',1.5),
      path(face,'@glass','#8994a3',1.3),
      path('M16 401V47Q16 14 51 14H269Q304 14 304 47V401Z','@s-face'),
      path('M17 328V49Q17 16 49 16H269Q302 16 302 48L303 150Q173 294 17 325Z','@s-shine'),
      line('M8.5 309L10.5 49Q11 7 53 7H270Q309 7 309 43L311 309','#a9b1bd',.88),
      speaker(160,19,77,7.9),
      lens(268,36.5,4.6),
      g('translate(160 58.6) scale(1.16 1)',label(0,0,'SAMSUNG',21.3,'@letter',900,'font-family:Arial Black,Arial,sans-serif;letter-spacing:.26px')),
      well(...p.lcd),
      // Slider thumb ledge, above the moving navigation cluster.
      rect(43,437.2,234,10.4,5.2,'#090b0f','#000',1.2),
      rect(45,438.4,230,7.7,3.8,'@nickel','#464b53',.7),
      line('M49 440H271','#eef2f7',1.1),
      line('M48 445H272','#292c32',.96),
      samsungNav(p),
      line('M20 560Q29 575 64 579Q160 595 256 579Q294 574 300 560','#777e8c',1.7),
      line('M33 573Q53 581 87 584L139 589M287 573Q267 581 233 584L181 589','#e8ebf0',.84)
    ].join(''));
  }


  // RAZR V3i. A single continuous plate, the blue lines are the illuminated grooves.
  function trench(d){
    return line(d,'#556192',3.9)+line(d,'#a9f6ff',2.45)+line(d,'#cefbff',.8);
  }
  // The RAZR plate flexes inside each etched channel; follow its scalloped edge.
  function platePress(d) {
    return path(d,'@m-press','#425d8b',1.25)+line(d,'#a5efff',.6);
  }
  function motoNumbers(p) {
    const blue='#283668';
    let out='';
    for(let row=0;row<=4;row++){
      const y=637+row*47.5;
      const groove=`M26 ${y-4}Q36 ${y+3} 57 ${y+3}Q88 ${y+4} 114 ${y-6}C128 ${y-12} 137 ${y+4} 172 ${y+4}C207 ${y+4} 216 ${y-12} 230 ${y-6}Q256 ${y+4} 287 ${y+3}Q308 ${y+3} 318 ${y-4}`;
      if(row)out+=trench(groove);
      if(row===4)break;
      // Small asymmetric arcs between the T9 columns.
      for(const mirror of ['', 'translate(344 0) scale(-1 1)']){
        out+=g(mirror,trench(`M121 ${y-6}C133 ${y+7} 103 ${y+24} 117 ${y+40}`));
      }
      for(let col=0;col<3;col++){
        const i=row*3+col,x=26+col*292/3,c=x+146/3,t=y+22;
        p.hit(KEYS[i],x,y-3,292/3,47.5,'21%');
        const stamp=(x,y,text,size,weight=500)=>label(x+.55,y+.9,text,size,'#ecfcff',weight)+label(x,y,text,size,blue,weight);
        let legend=stamp(c-16,t+(i===9?16:10.5),KEYS[i],i===9?40:29);
        if(i===0)legend+=cassette(c+13,t,blue);
        else if(i===11)legend+=spaceMark(c+14,t,blue);
        else legend+=stamp(c+14,t+5.5,i===10?'+':T9[i].toUpperCase(),i>8?18:13.2,600);
        if(i===4){
          for(const s of [-1,1])legend+=oval(c+s*37,t+1.5,2.3,4.3,'#edfaff')+oval(c+s*37,t,2.3,4.3,'@m-disc');
        }
        const edge=col===1
          ? 'M126-3C142 0 151 6 172 6S202 0 218-3C217 10 236 28 224 38C210 40 203 49 172 49S134 40 120 38C108 28 127 10 126-3Z'
          : 'M27 0Q39 6 58 6Q85 7 118-4C128 8 101 24 113 39Q67 56 31 44Q27 43 27 38Z';
        out+=cap(KEYS[i],legend,
          g(col===2?`translate(344 ${y}) scale(-1 1)`:`translate(0 ${y})`,platePress(edge)));
      }
    }
    return out;
  }
  function motoPad(p){
    const x=172,y=566;
    let out=trench('M26 503Q54 518 86 516C114 515 119 493 172 501C225 493 230 515 258 516Q290 518 318 503')+
      trench('M26 628Q75 613 116 629Q122 632 141 618Q172 638 203 618Q222 632 228 629Q269 613 318 628');
    for(const mirror of ['', 'translate(344 0) scale(-1 1)']){
      out+=g(mirror,
        trench('M27 561C51 572 64 540 84 556L109 575')+
        trench('M99 514Q78 511 78 529Q78 545 112 546')+
        trench('M105 624Q82 620 82 600Q82 588 105 574')
      );
    }
    for(let i=0;i<2;i++){
      const mirror=i?'translate(344 0) scale(-1 1)':'';
      const icon=i
        ? trans(249,530,rect(-8,-5,16,11,1,'none','#33436b',1.4)+line('M-8-4L0 1 8-4','#33436b',1.4))
        : trans(95,530,line('M-7 4V-6L0-8 7-6V4M0-8V3M-7 4L0 3 7 4','#33436b',1.7));
      out+=cap(i?'RS':'LS',g(mirror,path('M34 532Q51 528 66 535L67 538Q49 533 34 536Z','#293764'))+icon,
        g(mirror,platePress('M27 508Q62 526 109 516L105 568L85 553C62 537 53 567 27 558Z')),'soft');
      out+=cap(i?'END':'CALL',callGlyph(i?288:56,593,!!i,1.14),
        g(mirror,platePress('M27 565C51 576 64 544 83 559L101 573Q67 599 91 621Q63 615 27 625Z')),'soft');
      p.hit(i?'RS':'LS',i?234:25,506,85,57,'24%');
      p.hit(i?'END':'CALL',i?234:25,563,85,64,'27%');
    }
    out+=circ(x,y,64,'#4d5582','#b0eaff',2.7)+
      circ(x,y,61,'@m-disc','#2b3050',1.4)+
      circ(x,y,58,'@rim','#f7fdff',1.1)+
      circ(x,y,56,'@m-disc','#262b43',.9)+
      circ(x,y,53.5,'@m-dial','#d6dff3',.8)+
      circ(x,y,33,'@m-edge','#242f5e',1.4)+
      circ(x,y,30,'#3a4880','#a6bce8',.85)+
      arrows(x,y,43.7,'#223369',1.15);
    for(let a=0;a<360;a+=90)out+=g(`translate(172 566) rotate(${a})`,line('M-25-25L-36-36','#5a6889',1.25)+line('M-24-25L-35-36','#e1edff',.8));
    // Centre button carries a subtle recessed selection dot.
    out+=cap('OK',circ(x,y,28,'@m-ok','#252c55',1.7)+circ(x,y,24,'none','#7586b4',1)+
      circ(x,y,6,'#aabbdf','#171f40',.8)+circ(x,y-1,4.7,'@m-disc'),
      circ(x,y,30,'@recess'),'center');
    p.pad(x,y,62,30,true);
    return out;
  }
  function motoHinge(){
    const lip='M13 443C52 436 74 439 120 443L224 443Q276 438 331 443V482Q285 483 231 487Q169 500 113 487Q63 483 13 482Z';
    let out=path(lip,'@m-bar','#151932',1.4)+
      rect(8,441,328,42,15,'@m-bar','#20233f',1.6)+
      rect(24,440,296,44,8,'@m-bar','#13182d',1.3)+
      rect(58,443.5,228,36,5,'@m-bar','#53608d',1);
    for(const x of [20,282]){
      out+=rect(x,440,42,47,8,'@m-bar','#282c50',1.2)+
        rect(x+5,442,32,43,5,'none','#b1b9dc',.74)+
        line(`M${x+4} 451H${x+38}`,'#f5faff',1.4);
    }
    out+=circ(172,464,21.7,'@rim','#212743',1.35)+circ(172,464,19,'#273357','#f3faff',.6)+
      trans(172,464,path('M-14 10L-7-11 0 3 7-11 14 10Q8-4 0 8Q-8-4-14 10Z','@letter'));
    return out;
  }
  function moto() {
    const p=new Shell(344,910,[36,66,272,340]);
    const flip='M14 438L7 88Q6 35 39 18Q70 3 172 3Q274 3 305 18Q338 35 337 88L330 438L290 457H54Z';
    const black='M21 408L17 85Q16 44 47 30Q83 14 172 14Q261 14 297 30Q328 44 327 85L323 408Q321 440 284 443L60 443Q23 440 21 408Z';
    const shell='M13 480Q9 457 27 457L317 457Q335 457 331 480L337 806Q342 881 292 894Q263 906 172 906Q81 906 52 894Q2 881 7 806Z';
    const plate='M25 501Q30 489 58 490L286 490Q314 489 319 501L322 807Q321 828 306 835L261 850H83L38 835Q23 828 22 807Z';
    const chin='M14 815Q38 840 93 837Q125 836 172 844Q219 836 251 837Q306 840 330 815Q337 875 288 888Q247 901 172 901Q97 901 56 888Q7 875 14 815Z';
    let ears='';
    for(let i=0;i<13;i++){
      const x=130+i*7;
      ears+=rect(x,30+Math.abs(i-6)*.66,3.5,10-Math.abs(i-6)*.4,1.7,'#060819','#797e9f',.74);
    }
    return p.render('moto',[
      '<defs>',
      grad('m-frame','0:121934 1:51608f 2:9aabcf 3:c5cce4 4:6677a2 9:414a72 49:6977a6 78:5e689b 94:34406c 97:c6d1ef 99:535f89 100:161d3c'),
      grad('m-edge','0:1d2344 4:727b9d 10:c6cef0 19:f1f3fd 37:8992be 55:cad2e5 82:7d85a5 92:eef3ff 100:3f4272','d'),
      grad('m-face','0:586192 12:343b61 19:151932 41:141829 66:242843 90:171c39 100:393c62','d'),
      grad('m-plate','0:6c7eae 2:afbad7 6:d3dbf3 23:acb9e1 33:c8d0e9 47:ebf1ff 56:d0d7ec 73:9baad3 87:bfc8e6 94:d6def0 100:737fa5'),
      grad('m-disc','0:f8ffff 13:b9c7e5 21:8792b3 39:edf6ff 60:bac7e5 82:64769d 95:bac6de 100:ffffff','d'),
      grad('m-dial','0:ffffff 17:c2ceef 33:8e9fbd 48:e0e6f0 63:737e99 78:b8c5df 100:eeeeff','r'),
      grad('m-ok','0:25356e 27:697dac 55:334070 72:1b244d 100:7180ac','d'),
      grad('m-bar','0:0e1630 6:596387 15:879bc4 24:d4dbfb 30:ecf3ff 39:a6b0d6 55:556398 70:3d4c7b 84:1b2241 93:667197 100:222d54','y'),
      grad('m-chin','0:111835 2:8b99c4 6:485484 17:6676ab 32:4a5988 49:46557d 78:384472 90:2c375a 94:a0acd0 100:172046','y'),
      '</defs>',
      '<g class="k21-fold">',
      path(shell,'@m-frame','#161c39',1.6),
      path('M18 494L13 811Q12 872 53 888Q80 901 172 900Q264 901 291 888Q332 872 331 811L326 494','none','#a0afcf',1.2),
      rect(5,540,7,88,2.2,'@m-bar','#243058',.9),
      rect(332,537,7,53,2.2,'@m-bar','#243058',.9),
      path(plate,'@m-plate','#253360',2),
      path(plate,'@brush','#dfe5fb',.9),
      motoPad(p),motoNumbers(p),
      path(chin,'@m-chin','#1c2648',1.7),
      line('M22 829Q47 853 98 846Q172 859 246 846Q297 853 322 829','#93a7d2',1.3),
      rect(148,868,48,5.5,2.75,'#1c2747','#8e9bc1',.9),
      rect(150,869,44,3.4,1.7,'@holes'),
      '</g>',
      path(flip,'@m-frame','#171c37',1.5),
      line('M12 117L12 82Q12 36 42 22Q74 8 172 8Q270 8 302 22Q332 36 332 82V117','#dae1f4',1.55),
      path(black,'@m-face','#b2bbd5',1.45),
      path(black,'@glint'),
      lens(49,44,5.3),lens(295,44,5.3),
      ears,
      well(...p.lcd),
      g('translate(172 433) scale(1.03 1) skewX(-9)',label(0,0,'MOTOROLA',17.2,'@letter',800,'letter-spacing:.72px')),
      motoHinge()
    ].join(''));
  }

  // Chromium flattens CSS 3D transforms inside an SVG. Temporarily give the RAZR
  // deck its own projection plane, on the original hinge and behind the upper shell.
  function openPhone(deck){
    const art=deck.parentNode, anchor=deck.nextSibling;
    let moving=deck;
    if(deck.classList.contains('k21-fold')){
      moving=document.createElementNS(art.namespaceURI,'svg');
      moving.setAttribute('aria-hidden','true');
      moving.setAttribute('viewBox','0 456 344 454');
      moving.classList.add('k21-case','k21-flap');
      art.before(moving);
      moving.append(deck);
    }
    const finish=()=>{
      moving.classList.remove('k21-opening');
      if(moving!==deck){art.insertBefore(deck,anchor);moving.remove()}
    };
    moving.addEventListener('animationend',finish,{once:true});
    moving.addEventListener('animationcancel',finish,{once:true});
    moving.classList.add('k21-opening');
  }

  // The Nseries sliders use the same keypad grid, in satin silver on the
  // N95 and a flush, smoked panel with raised row dividers on the N96.
  function seriesDigits(p,silver){
    const x0=p.w/2-168, y0=silver?700:720, h=silver?49:50;
    const ink=silver?'#14202d':'#f9fdff', legend=silver?'#243142':'#e1edf6';
    let out=rect(x0-1,y0-1,338,4*h+2,silver?7:11,silver?'#424751':'#04050a','@seam',1.2);
    for(let row=0;row<4;row++){
      const y=y0+row*h;
      if(silver){
        out+=rect(x0,y,336,h-1,4,'@95-key','#313840',.8)+
          line(`M${x0+3} ${y+1.3}h330`,'#fff',1.1);
      } else {
        out+=rect(x0,y,336,h-1,6,'@96-key');
        if(row)out+=rect(x0+5,y-2,326,3,1.5,'@nickel','#010105',.7);
      }
    }
    KEYS.forEach((key,i)=>{
      const col=i%3,x=x0+col*112,y=y0+Math.floor(i/3)*h,c=x+56,v=y+h/2;
      p.hit(key,x,y,112,h);
      if(col && silver)out+=line(`M${x-.6} ${y+.8}v46`,'#626772',1.3)+line(`M${x+.8} ${y+1.2}v45.5`,'white',1.25);
      const wide=i===6||i===8;
      let stamp=label(c-(wide?22:14),v+(i===9?16:10.5),key,i===9?42:30,ink,500);
      if(i===0)stamp+=cassette(c+13,v,legend);
      else if(i===10){
        stamp+=spaceMark(c+13,v+2,legend);
        if(!silver)stamp+=trans(c+27,v,line('M-3-6h6v12h-6zm-3 3v6m12 0v-6','#64c9ff',1.3));
      }
      else if(i===11)stamp+=trans(c+13,v,line('M-7 1l7-7 7 7h-4v5h-6V1Z',legend,1.65));
      else stamp+=label(c+15,v+6,T9[i],i===9?21:17,legend,500);
      if(i===4)for(const dx of [-46,46]){
        stamp+=rect(c+dx-1.5,v-6,3,12,1.5,silver?'@nickel':'@seam',silver?'#848994':'#03070a',1)+
          line(`M${c+dx-.4} ${v-4}v7`,'#e1ecf4',1);
      }
      out+=cap(key,stamp,rect(x+.6,y+.25,110.8,h-1,4,silver?'@n-press':'@s-press','#132030',1.2)+
        line(`M${x+6} ${y+h-2}h100`,'#b9edff',1.2));
    });
    return out;
  }
  // The two leaves and the central loop of the Symbian menu emblem.
  function symbian(x,y,ink){
    return trans(x,y,path('M-1-4Q-4-14-12-11Q-13-2-3-1ZM4 1Q14 3 12 11Q3 13 1 4Z',ink)+
      path('M-5-5Q1-12 6-8Q12-3 4 5Q-3 12-8 7Q-12 3-5-5ZM-2-2Q-7 3-5 5Q-3 7 2 2Q7-3 4-5Q2-7-2-2Z',ink));
  }
  function seriesPad(p,silver){
    const x=p.w/2,y=silver?612:626,r=silver?67:60,m=silver?42:37;
    const turn=silver?17:23;
    const square=(d,curve,fill,stroke,sw)=>rect(-d,-d,2*d,2*d,curve,fill,stroke,sw);
    p.pad(x,y,r,m);
    return trans(x,y,
      square(r+2,turn+2,'#111318',silver?'#57545a':'#4b4d55',1.3)+
      square(r,turn,'@rim','#0d1218',1)+
      square(r-2,turn-2,silver?'@95-mirror':'@96-nav','#f4ffff',1.4)+
      square(r-5,turn-5,'none',silver?'#818187':'#4a545e',1.1)+
      square(m+2,turn-6,'@nickel',silver?'#383e45':'#616977',1)+
      square(m,turn-7,'#0b0f15','#333d4b',1.3)+
      cap('OK',square(m-2,turn-8,silver?'@95-ok':'@96-ok',silver?'white':'#464852',1.1)+
        square(m-4,turn-9,silver?'@brush':'@glint'),square(m,turn-7,'@recess'),'center')+
      g(`scale(${r/55})`,arrows(0,0,43.6,silver?'#45474e':'#dae1e9',.9,false))
    );
  }

  // N95. Fan-shaped key clusters flank a large polished square rocker.
  function n95Nav(p){
    const soft='M18 538H147L82 610H18Z', lower='M18 612H82L145 681H38Q18 680 18 656Z';
    const wedge='M83 610L144 540H158L123 578V645L148 679H138Z';
    let out=rect(17,537,358,146,20,'@95-wing','#77797f',1.3);
    for(const right of [false,true]){
      const flip=content=>right?g('translate(392 0) scale(-1 1)',content):content;
      const key=right?'RS':'LS',dial=right?'END':'CALL';
      const x=right?265:16;
      p.hit(key,x,535,111,76,'7%');
      p.hit(dial,x,611,111,72,'9%');
      out+=flip(path(soft,'@95-wing','#383947',1.2)+path(lower,'@95-wing','#383947',1.2)+
        line('M20 540H142M20 613H80','#fff',1)+
        path('M19 539H116L66 610L114 680H38Q19 679 19 657Z','@95-flare')+
        line('M105 539L59 611L96 679','#7d8189',1.2)+
        line('M107 539L61 611L98 679','#f1f5fa',1.4)+
        path(wedge,'@rim','#313c45',1.1)+
        line('M87 610L126 564M88 613L127 659','#fff',1.2));
      const mark=right?trans(284,611,line('M-7-7H5V5H-7ZM-3-11H9V1M-11-3V9H1','#232a32',2)):symbian(108,611,'#272a31');
      const utility=right?label(287,664,'C',19,'#303138',600):
        trans(105,657,path('M-8 8l1-5 12-12 4 4L-3 7Z','#373a40')+line('M3-6l4 4','#f9fbff',1.2));
      out+=cap(key,flip(rect(38,565,36,4,1.7,'#181d23')),flip(path(soft,'@recess','#394050',1.3)),'soft')+
        cap(dial,callGlyph(right?338:54,647,right,1.04),flip(path(lower,'@recess','#394050',1.3)),'soft')+
        cap(right?'PLAYER':'MENU',mark,'','soft')+utility;
    }
    p.hardware('MENU','应用菜单',84,579,41,60);
    p.hardware('PLAYER','音乐播放器',267,579,41,60);
    return out+seriesPad(p,true);
  }
  function n95(){
    const p=new Shell(392,920,[40,101,312,416]);
    const cover='M46 4H346Q383 4 385 43V654Q384 690 351 691H41Q8 690 7 654V43Q9 4 46 4Z';
    const window='M33 44H359Q369 44 369 55V534H23V55Q23 44 33 44Z';
    return p.render('n95',[
      '<defs>',
      grad('95-plum','0:302535 2:6d536a 4:46344a 10:281f31 57:413343 94:312438 96:67546b 99:392f40 100:161319'),
      grad('95-body','0:61646b 1:d3d1d4 3:fbfcfd 5:e7e6e8 26:c7c8ce 59:e7e6e5 89:cdced4 96:c2c0c2 99:f7f7f9 100:797c7e'),
      grad('95-mirror','0:5f686e 11:ffffff 22:8c9095 33:e2e8ec 44:ffffff 65:666a71 73:989ea4 83:f8fbfd 96:c1c3c6 100:565b60','d'),
      grad('95-ok','0:e0e3e6 35:b6b6b9 78:e2e4e4 98:ffffff 100:96989b','r'),
      grad('95-wing','0:ffffff 7:dcdde1 52:c7c8cc 93:dadcdf 99:b1b4b7 100:7d8188','y'),
      grad('95-flare','0:ffffff:.32 31:ffffff:.04 72:4b4f58:.06 98:45454e:.26 100:ffffff:.5'),
      grad('95-key','0:ffffff 9:e6e9ed 31:ccccd3 74:ebebee 89:d2d1d6 94:c0c1c4 100:707078','y'),
      grad('95-shadow','0:05061a:.94 100:040616:0','y'),
      '</defs>',
      '<g class="k21-slider">',
      rect(12,422,368,494,31,'@95-plum','#16121c',1.6),
      rect(18,438,356,474,25,'none','#b8a8ba',1.2),
      rect(21,446,350,461,21,'@edge','#160d22',1.2),
      rect(24,451,344,452,16,'@95-body','#17141d',1),
      seriesDigits(p,true),
      rect(179,903,34,4,2,'#120f19','#807d89',.7),
      '</g>',
      '<g class="k21-lip-shadow">'+rect(14,680,364,37,17,'@95-shadow')+'</g>',
      rect(382,118,8,120,3,'@nickel','#33323d',1.2),
      line('M384 178h6','#41454f',1.5),
      rect(382,445,8,36,2,'@95-body','#39363f',1.1),
      rect(382,506,8,66,3,'@nickel','#322e38',1.2),
      rect(2,386,9,72,2,'@95-plum','#25232a',1.2),
      trans(0,4,path(cover,'@95-plum','#1b161e',1.9)),
      path(cover,'@edge','#24252a',1.6),
      rect(10,7,372,680,34,'@95-body','#edf2f4',1.1),
      rect(14,11,364,673,30,'none','#96989f',1),
      rect(15.8,12.8,360.4,668.5,29,'none','#fcfcfc',1.25),
      rect(150,19,92,14,5,'@nickel','#a3a5a7',.8),
      speaker(196,21,83,8.8),
      path(window,'@glass','#353c48',1.9),
      path(window,'@glint'),
      line('M26 183V56Q26 47 35 47H356Q366 47 366 56V154','#7c8088',1),
      g('translate(41 63) scale(.83) translate(-106.7 -46.5)',nokiaWord()),
      label(261,78,'N95',19,'@letter',600,'letter-spacing:.3px'),
      lens(306,70,5.5),circ(340,70,13,'#07090d','@seam',.95),lens(340,70,8),
      well(...p.lcd),
      n95Nav(p)
    ].join(''));
  }

  // The N96's four media engravings live outside the raised navigation ring.
  function n96Nav(p){
    let out=rect(25,541,338,158,43,'@96-control','#020406',1.1)+
      path('M28 590Q28 544 69 544H318Q357 544 359 581Q183 606 28 590Z','@96-sheen');
    for(const right of [false,true]){
      const x=right?266:24,c=right?323:65;
      const key=right?'RS':'LS',dial=right?'END':'CALL';
      p.hit(key,x,541,98,96,'15%');
      p.hit(dial,x,638,98,62,'20%');
      out+=cap(key,rect(c-18,563,36,3.6,1.8,'@letter'),
        rect(x+4,544,88,50,16,'@recess'),'soft')+
        (right?label(c,624,'C',23,'#edf5ff',500):cap('MENU',symbian(c,615,'#e8edf4'),'','soft'))+
        cap(dial,callGlyph(c,666,right,1.13),rect(x+4,639,88,53,20,'@recess'),'soft');
    }
    p.hardware('MENU','应用菜单',30,597,70,40);
    p.hardware('PLAYER','音乐 · 播放或暂停',151,540,86,25);
    p.hardware('STOP','停止播放',151,687,86,17);
    p.hardware('PREV','上一首',101,589,31,77);
    p.hardware('NEXT','下一首',256,589,31,77);
    const icon='#cdd8e7';
    out+=trans(194,626,
      rect(-91,-85,182,163,52,'#030407','#30323a',1.2)+
      rect(-89,-83,178,159,50,'@96-media','#07080c',1.4)+
      rect(-87,-81,174,155,49,'none','@darkrim',1.1)+
      cap('PLAYER',path('M-6-77L2-72 -6-67ZM4-77H6V-67H4ZM8-77H10V-67H8Z',icon),'','soft')+
      cap('STOP',rect(-4.4,64,8.8,8.8,1,icon),'','soft')+
      [1,-1].map(dir=>g(`scale(${dir} 1)`,cap(dir>0?'NEXT':'PREV',path('M68-5L75 0 68 5ZM75-5L82 0 75 5ZM82-5H84V5H82Z',icon),'','soft'))).join('')+
      line('M-78-58L-53-41M78-58L53-41M-78 58L-53 41M78 58L53 41','#05060a',2));
    return out+seriesPad(p,false);
  }
  function n96(){
    const p=new Shell(388,948,[32,96,324,432]);
    const pane='M67 14H321Q371 14 371 67V644Q371 700 316 700H72Q17 700 17 644V67Q17 14 67 14Z';
    return p.render('n96',[
      '<defs>',
      grad('96-rail','0:06080e 1:333943 2:767e87 3:252a2e 6:393d43 11:17191d 75:0c0d11 96:393c42 97:101216 99:676d74 100:121720'),
      grad('96-key','0:161819 3:464a4f 9:24272b 40:17191d 43:131417 47:080a0d 83:0d0e11 98:171a1f 100:080b10','y'),
      grad('96-control','0:171a21 30:101214 54:08090c 89:111416 100:181b1e','y'),
      grad('96-sheen','0:ffffff:.11 56:ffffff:.045 100:ffffff:0','d'),
      grad('96-media','0:34383b 17:171a1e 35:1d2227 46:090a0c 81:0e1013 99:202427','d'),
      grad('96-nav','0:4a5156 10:9ba1a6 18:545c61 23:272c30 43:12161d 58:050709 89:353c43 97:525d62 100:14191e','r'),
      grad('96-ok','0:3a3d42 11:212629 32:141619 63:050608 91:121519 100:1d1f23','y'),
      grad('96-shadow','0:000106:.95 100:000207:0','y'),
      '</defs>',
      '<g class="k21-slider">',
      rect(13,460,362,484,46,'@96-rail','#111214',1.8),
      rect(17,477,354,463,42,'@edge','#23262a',1),
      rect(19,481,350,456,40,'#0a0b0f','#d9dcdf',.9),
      rect(22,487,344,447,38,'@96-rail','#35383e',1),
      seriesDigits(p,false),
      rect(168,926,52,4.5,2.2,'#050507','#343942',.75),
      rect(170,927,48,2.4,1.2,'@holes'),
      '</g>',
      '<g class="k21-lip-shadow">'+rect(17,695,354,41,18,'@96-shadow')+'</g>',
      rect(377,130,9,114,3,'@nickel','#161c23',1.2),
      line('M379 187h7','#30353e',1.5),
      rect(377,496,8,57,3,'@96-rail','#252833',1.1),
      rect(377,570,9,63,3,'@nickel','#181b20',1.2),
      rect(2,262,9,108,3,'@96-rail','#25262c',1),
      rect(7,4,374,711,61,'@96-rail','#020205',1.8),
      rect(8.5,5,371,706,59,'@edge','#101317',1.2),
      rect(11,7,366,702,58,'@96-rail','#e4e8eb',1.3),
      rect(13,10,362,697,56,'#08090d','#34373d',1.1),
      path(pane,'@glass','@darkrim',1),
      path(pane,'@glint'),
      line('M19 187V68Q19 16 68 16H318Q368 16 368 68V126','#767c86',1.1),
      speaker(194,31,90,7.5),
      g('translate(33 60) scale(.85) translate(-106.7 -46.5)',nokiaWord()),
      lens(50,39,5),lens(74,38,3.7),
      label(275,75,'N96',19,'@letter',500,'letter-spacing:.15px'),
      circ(336,61,14,'#040505','@darkrim',1.2),lens(336,61,9),
      well(...p.lcd),
      n96Nav(p)
    ].join(''));
  }

  const models={nokia,n95,n96,samsung,moto};
  window.mountPhone=function mountPhone(host,id){
    if(!Object.prototype.hasOwnProperty.call(models,id))throw new RangeError('Unknown handset: '+id);
    host.innerHTML=models[id]();
    // A model chooser can itself be a button. Never nest live controls inside it.
    if(host.closest('.tiny,button,[inert]'))host.querySelectorAll('.k21-hit').forEach(button=>button.remove());
    else if(!host.closest('.zoom') && matchMedia('(prefers-reduced-motion: no-preference)').matches){
      const deck=host.querySelector('.k21-slider,.k21-fold');
      if(deck)openPhone(deck);
    }
    return host.querySelector('.lcd');
  };
})();


