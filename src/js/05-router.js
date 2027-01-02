/* Biology Studio — addresses + history (master plan §8). Owner doc: build/design-plan.md §3.
   Every place has an address: #today · #map · #map=E05 · #concept=E05.02.01 · #x=layer&y=day · #settings · #colours
   · #scene · #scene=sc-E00.01.04&day=16 · #day=16 (V1) · #studio · #studio=E05.01.01[&gate=G-Learn] · #calib (S1, testing mode)
   · #progress · #progress=board · #progress=plan (W2) · #progress=inputs · #progress=desk (W6) · #step=C1 (W1 progress map) · #cards · #card=E05.01.01 · #deck (L1 learning core; later: #ep=…&t=)
   · #lessons · #lesson=E05 · #card=E05.01.01&lesson=E05&step=check · #mix · #mix=go · #deck=go (L2 lessons, Today plans, Mixed review — docs/lesson-spec.md)
   · #board=E06[&stop=5][&mode=test] (CB1 chapter board, docs/board-spec.md; opens the chapter page until the board is live)
   · #res · #res=book|research|curriculum|tools|marks · #res=research&id=R05f · #map=E05&sec=E05.02 (SR1 Resources + book cites, D-098)
   · #review · #review=news · #review=mine · #rcard=E06.02.01 · #rtour · #rtour=2 · #updates · #updates=2 (H2 Reviewer mode) · #guide · #guide=4 · #rpractice (H2b guided tour + its practice card) · #ep=S1E01[&cut=lesson|general|short][&idea=S1E01.L.i03|i03][&t=95] (L3 player; testing only &at=panel|check opens the idea panel / a Check, layout-check). Back/Forward = the browser's history; Up = the parent address.
   #packs · #packs=find|arrange|share&p=<id> (make a class pack) · #pack=<code>[&v=guide|&at=2] (open one) · #card|#scene|#ep…&pk=<key>.<n> = an item inside a pack (CPA, docs/pack-spec.md)
   Android Back stays in the app: the first history entry is a base #today; Back at home asks once, a second press within 2 s leaves.
   U2 (D-084): one in-app history — history.state.n counts the app's steps (1 = the first page above the base); Back shows whenever n > 1
   (canBack), on root tabs and in panels too; closeStack(name) leaves a run of panel steps (concept → linked concept …) in one go.
   Session only (A1): n lives in the browser's history entries, the step names in memory. */
'use strict';
let ROUTE={name:'today',raw:'today'};
const HIST={n:1,names:{},pos:{},busy:false,push:false};   // busy: a Back/close is in flight (double taps ignored); push: the next unmarked entry is a new step   // n of the current entry; names[n] = route name at that step (this session)
const canBack=()=>HIST.n>1;
/* GAN (MBL 1): exact Back. Each step keeps its scroll place while you are away (memory only, A1); the browser's own guess is off, because pages draw late.
   posRestore holds the place while the page draws (a card's 3D picture arrives late, above it), then stops: when the page has settled, after CONFIG.nav2.restoreMs (restoreMaxMs while
   the picture is still on its way), or when the reader scrolls: a touch, the wheel or a scroll key. Esc or a sheet closing does not stop it (gnSync starts it again). */
function posKeep(){const k=HIST.pos[HIST.n];if(posStop&&k&&k.raw===ROUTE.raw)return;   // still on the way back to this place: it is the one to keep
  HIST.pos[HIST.n]={raw:ROUTE.raw,y:Math.round(scrollY)};}
let posStop=null;
function posRestore(){if(posStop)posStop();const k=HIST.pos[HIST.n];if(!k||k.raw!==ROUTE.raw)return false;
  const t0=performance.now(),seq=HIST.seq,ev=['wheel','touchstart','pointerdown','keydown'],root=document.documentElement,C=CONFIG.nav2,late=()=>{const h=ROUTE.name==='card'&&$('#lnVw');return !!h&&!h.firstChild;};let on=true,ok=0,tall=0;root.classList.add('pos-hold');   // the browser's own scroll anchoring would move the page away from the kept place when the picture is drawn
  posStop=()=>{on=false;posStop=null;root.classList.remove('pos-hold');ev.forEach(e=>removeEventListener(e,stop,true));};const stop=e=>{if(e&&e.type==='keydown'&&!/^(Arrow|Page|Home|End| |Tab)/.test(e.key))return;if(posStop)posStop();};ev.forEach(e=>addEventListener(e,stop,{capture:true,passive:true}));
  (function step(){if(!on)return;if(HIST.seq!==seq||performance.now()-t0>(late()?C.restoreMaxMs:C.restoreMs)){if(HIST.seq===seq&&tall!==root.scrollHeight&&Math.abs(scrollY-k.y)>1)scrollTo({top:k.y,behavior:'instant'});stop();return;}   // time is up: once more to the place (a slow device may draw one frame in that time)
    const h=root.scrollHeight,off=Math.abs(scrollY-k.y)>1;if(off&&tall===h){stop();return;}   // it was at the place and the page is as tall as then: the reader moved it another way (screen reader, find in page, a button) — never pull it back (G-Eng)
    if(off){scrollTo({top:k.y,behavior:'instant'});ok=0;}tall=Math.abs(scrollY-k.y)>1?0:h;if(off);else if(late())ok=0;else if(++ok>C.settleFrames){stop();return;}
    requestAnimationFrame(step);})();
  dlog('nav','back to',pkRedact(k.raw),'y',k.y);return true;}
/* GAN (owner, 26 Dec 2026, for Lecture Studio): a whole 3D view in a scene address — docs/scene-spec.md "Saved view". Pure (91-tests). cam = {az, el, cut:{on,axis,at,slab_mm?}, hide:[layer], show:[layer], see:{layer:opacity}, zoom?, at?:[x,y,z], labels?:[slug]} (LEC1a: [] = no labels; a lecture's lock never stands here);
   a part that is missing or broken is left out, and the scene's own start is used for it. EDIT: limits here = the engine's (14-scene3d.mjs view, setOpacity) and card-check's slab_mm */
const camN=(s,a,b)=>{const n=s==null||String(s).trim()===''?NaN:+s;return isFinite(n)&&n>=a&&n<=b?n:null;},camR=(n,d)=>String(+(+n).toFixed(d)),camId=s=>/^[a-z][a-z0-9-]{0,39}$/i.test(s);
function camParse(p){const c={},az=camN(p.get('az'),-3600,3600),el=camN(p.get('el'),-89,89),z=camN(p.get('zoom'),0.35,10);
  if(az!=null&&el!=null){c.az=camAz(az);c.el=el;}
  const k=(p.get('cut')||'').split(','),on=k[0]!=='off',q=on?k:k.slice(1),at=camN(q[1],-0.9,0.9),mm=camN(q[2],0.002,0.5);
  if((q[0]==='x'||q[0]==='y')&&at!=null){c.cut={on,axis:q[0],at};if(mm!=null&&q[0]==='x')c.cut.slab_mm=mm;}else if(!on)c.cut={on:false};
  for(const w of ['hide','show']){const l=(p.get(w)||'').split(',').filter(camId);if(l.length)c[w]=l;}
  const see={};(p.get('see')||'').split(',').forEach(s=>{const [i,o]=s.split(':'),v=camN(o,0.05,1);if(camId(i)&&v!=null)see[i]=v;});if(Object.keys(see).length)c.see=see;
  if(z!=null)c.zoom=z;const t=(p.get('at')||'').split(',').map(x=>camN(x,-50,50));if(t.length===3&&t.every(x=>x!=null))c.at=t;
  const lb=p.get('labels');if(lb==='none')c.labels=[];else if(lb){const l=lb.split(',').filter(s=>/^[a-z0-9][a-z0-9-]{0,39}$/i.test(s));if(l.length)c.labels=l;}
  return Object.keys(c).length?c:null;}
const camSlug=t=>String(t).toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'').slice(0,40);   // a label's text in an address
const camAz=a=>{const m=((a%360)+360)%360;return m>180?m-360:m;};
function camStr(c){if(!c)return '';const k=c.cut,L=l=>l&&l.length?l.join(','):'';
  return (c.az!=null&&c.el!=null?`&az=${camR(camAz(c.az),1)}&el=${camR(c.el,1)}`:'')
    +(k?`&cut=${k.on?'':'off'}${k.axis?`${k.on?'':','}${k.axis},${camR(k.at||0,2)}${k.slab_mm?','+camR(k.slab_mm,3):''}`:''}`:'')
    +(L(c.hide)?'&hide='+L(c.hide):'')+(L(c.show)?'&show='+L(c.show):'')+(c.see&&Object.keys(c.see).length?'&see='+Object.entries(c.see).map(([i,o])=>i+':'+camR(o,2)).join(','):'')
    +(c.zoom!=null?'&zoom='+camR(c.zoom,2):'')+(c.at?'&at='+c.at.map(x=>camR(x,3)).join(','):'')+(c.labels?'&labels='+(c.labels.map(camSlug).join(',')||'none'):'');}
function parseHash(h){h=(h||'').replace(/^#/,'');if(!h)return {name:CONFIG.home,raw:''};
  let p;try{p=new URLSearchParams(h.replace(/^([a-z]+)$/,'$1='));}catch(_){return {name:CONFIG.home,raw:h,unknown:true};}   // URLSearchParams decodes; a bad escape never throws past here
  const name=[...p.keys()][0]||CONFIG.home,r={name,raw:h};
  if(!CONFIG.routes.includes(name))return {name:CONFIG.home,raw:h,unknown:true};
  if(name==='map'&&!p.get('map')){const v=p.get('v');if(v==='week'||v==='layer')r.v=v;const pk=p.get('pick');if(!r.v&&pk&&/^E\d\d$/.test(pk))r.pick=pk;   // K5 (D-114): Mosaic pick · River week · Bloom node
    const wk=+p.get('wk');if(r.v==='week'&&wk>=1&&wk<=CONFIG.mapv.lastWeek+1)r.wk=Math.floor(wk);const nd=p.get('node');if(r.v==='layer'&&nd&&/^[a-z]+(\.[a-z]+)?$/.test(nd))r.node=nd;}
  if(name==='explore'){r.view=p.get('explore')==='metro'?'metro':'bloom';const nd=p.get('node'),ln=p.get('line');if(r.view==='bloom'&&nd&&/^[a-z]+(\.[a-z]+)?$/.test(nd))r.node=nd;if(r.view==='metro'&&ln&&/^[a-z]+$/.test(ln))r.line=ln;}
  if(name==='map'&&p.get('map')){r.ch=p.get('map');const sc=p.get('sec');if(sc&&/^E\d\d\.\d\d$/.test(sc)&&sc.startsWith(r.ch+'.'))r.sec=sc;}   // SR1: #map=E05&sec=E05.02 opens the chapter at that section (book cites)
  if(name==='concept'){r.id=p.get('concept');r.ch=(r.id||'').slice(0,3);}
  if(name==='scene'){r.id=p.get('scene')||null;const d=p.get('day');if(r.id&&d!=null&&d!==''&&isFinite(+d))r.day=+d;if(r.id){const c=camParse(p);if(c)r.cam=c;}}
  if(name==='day'){const d=p.get('day');r.day=isFinite(+d)?+d:null;}
  if(name==='studio'){r.id=p.get('studio')||null;const g=p.get('gate');if(r.id&&g&&Object.hasOwn(CARD_RULES.gates,g))r.gate=g;}
  if(name==='progress'){const v=p.get('progress');r.view=['board','plan','inputs','desk'].includes(v)?v:'map';const fx=p.get('desk');if(r.view==='desk'&&FLAGS.test&&CONFIG.tracker.deskFxs.includes(fx))r.fx=fx;}   // W6: &desk=<demo snapshot> in testing mode only
  if(name==='step')r.id=p.get('step')||null;
  if(name==='card'){r.id=p.get('card')||null;if(!r.id||!/^E\d\d\.\d\d\.\d\d$/.test(r.id))return {name:'cards',raw:h};
    const ls=p.get('lesson'),sk=p.get('step');if(ls&&CONFIG.learn.lessons.includes(ls)){r.lesson=ls;if(['read','check','scene','drill','remember'].includes(sk))r.step=sk;}   // L1 reader; a bad id → the card list · L2: opened from a lesson
    const fv=p.get('facts');if(CONFIG.learn.srcViews.includes(fv))r.facts=fv;}   // SR2 (D-115): &facts=research opens the card in that view for this visit (links, layout-check); not saved as the setting, nor in last.route
  if(name==='lesson'){r.ch=p.get('lesson');if(!r.ch||!/^E\d\d$/.test(r.ch))return {name:'lessons',raw:h};}
  if(name==='board'){r.ch=p.get('board')||null;if(!bdSeen(r.ch))return /^E\d\d$/.test(r.ch||'')?{name:'map',raw:h,ch:r.ch}:{name:'map',raw:h};   // CB1: no board for this reader yet → the chapter page, as before (C1)
    const st=+p.get('stop');if(Number.isInteger(st)&&st>0)r.stop=st;if(p.get('mode')==='test')r.mode='test';}
  if(name==='mix')r.view=p.get('mix')==='go'?'go':'run';
  if(name==='deck')r.view=p.get('deck')==='go'?'go':'all';
  if(name==='review'){const v=p.get('review');r.view=['news','mine'].includes(v)?v:'todo';}   // H2 Reviewer mode
  if(name==='rcard'){r.id=p.get('rcard')||null;if(!r.id||!/^E\d\d\.\d\d\.\d\d$/.test(r.id))return {name:'review',raw:h,view:'todo'};}
  if(name==='rtour'){const s=+p.get('rtour');r.step=s>=1&&s<=3?Math.floor(s):1;}
  if(name==='updates'){const n=+p.get('updates');r.page=n>=1?Math.floor(n):1;}
  if(name==='guide'){const n=+p.get('guide');r.ch=Number.isInteger(n)&&n>=1&&n<=STR.rv.guide.length?n:0;}   // H2b: #guide = where she left off · #guide=4 = chapter 4
  if(name==='ep'){r.id=p.get('ep');if(!r.id||!/^S\d+E\d\d$/.test(r.id))return {name:'lessons',raw:h};const c=p.get('cut');if(CONFIG.player.cuts.includes(c))r.cut=c;   // L3 player (D-127)
    const i=p.get('idea');if(i&&/^(S\d+E\d\d\.[A-Z]\.)?i\d\d$/.test(i))r.idea=i;const tq=p.get('t');if(tq!=null&&tq!==''&&isFinite(+tq)&&+tq>=0)r.t=+(+tq).toFixed(1);const at=p.get('at');if(FLAGS.test&&(at==='panel'||at==='check'||at==='end'))r.at=at;}
  if(name==='res'){const v=p.get('res');r.view=RES_TABS.includes(v)?v:'book';const i=p.get('id');if(i&&/^R\d\d[a-z]{0,2}$/.test(i)){r.id=i;if(!v)r.view='research';}}   // SR1 Resources (#res=research&id=R05f)
  if(name==='pack'||name==='packs'){if(!pkLive())return {name:CONFIG.home,raw:h,unknown:true};   // CPA
    if(name==='pack'){r.code=p.get('pack')||'';if(p.get('v')==='guide')r.v='guide';const at=+p.get('at');if(!r.v&&Number.isInteger(at)&&at>=1&&at<=CONFIG.packs.items)r.at=at;}
    else{const w=p.get('packs'),id=p.get('p');r.view=['find','arrange','share'].includes(w)&&/^p[a-z0-9]{1,12}$/.test(id||'')?w:'home';if(r.view!=='home')r.p=id;}}
  if(['card','scene','ep'].includes(name)&&r.id&&pkParsePk(p.get('pk')))r.pk=p.get('pk');   // CPA: an item inside a pack
  if(name==='x'){r.x=p.get('x')||CONFIG.xt.x;r.y=p.get('y')||CONFIG.xt.y;if(p.get('cell'))r.cell=p.get('cell');}
  return r;}
const hashOf=r=>hashOf0(r)+(r.pk?'&pk='+r.pk:'');
function hashOf0(r){switch(r.name){case 'pack':return 'pack='+r.code+(r.v?'&v='+r.v:'')+(r.at?'&at='+r.at:'');case 'packs':return r.view&&r.view!=='home'?'packs='+r.view+'&p='+r.p:'packs';
  case 'map':return r.ch?'map='+r.ch+(r.sec?'&sec='+r.sec:''):r.v==='week'?'map&v=week'+(r.wk?'&wk='+r.wk:''):r.v==='layer'?'map&v=layer'+(r.node?'&node='+r.node:''):r.pick?'map&pick='+r.pick:'map';
  case 'explore':return r.view==='metro'?'explore=metro'+(r.line?'&line='+r.line:''):'explore'+(r.node?'&node='+r.node:'');
  case 'res':return 'res='+(r.view||'book')+(r.id?'&id='+r.id:'');case 'concept':return 'concept='+r.id;
  case 'scene':return r.id?'scene='+r.id+(r.day!=null?'&day='+(Math.abs(r.day-Math.round(r.day))<0.05?Math.round(r.day):(+r.day).toFixed(1)):'')+camStr(r.cam):'scene';
  case 'day':return 'day='+r.day;
  case 'studio':return r.id?'studio='+r.id+(r.gate&&r.gate!=='G-Sci'?'&gate='+r.gate:''):'studio';
  case 'card':return 'card='+r.id+(r.lesson?'&lesson='+r.lesson+(r.step?'&step='+r.step:''):'')+(r.facts?'&facts='+r.facts:'');
  case 'board':return 'board='+r.ch+(r.stop?'&stop='+r.stop:'')+(r.mode==='test'?'&mode=test':'');
  case 'lesson':return 'lesson='+r.ch;case 'mix':return r.view==='go'?'mix=go':'mix';case 'deck':return r.view==='go'?'deck=go':'deck';
  case 'review':return r.view&&r.view!=='todo'?'review='+r.view:'review';case 'rcard':return 'rcard='+r.id;
  case 'rtour':return r.step&&r.step>1?'rtour='+r.step:'rtour';case 'updates':return r.page&&r.page>1?'updates='+r.page:'updates';
  case 'guide':return r.ch?'guide='+r.ch:'guide';
  case 'ep':return 'ep='+r.id+(r.cut?'&cut='+r.cut:'')+(r.idea?'&idea='+r.idea:'')+(r.t!=null?'&t='+r.t:'')+(r.at?'&at='+r.at:'');
  case 'progress':return r.view&&r.view!=='map'?'progress='+r.view+(r.fx?'&desk='+r.fx:''):'progress';case 'step':return r.id?'step='+r.id:'progress';
  case 'x':return 'x='+r.x+'&y='+r.y+(r.cell?'&cell='+encodeURIComponent(r.cell):'');default:return r.name;}}
function upOf(r){if(PK.cur&&(r.pk||r.name==='pack'))return r.pk||r.v||r.at?{name:'pack',code:PK.cur.code}:pkLocked()?null:{name:CONFIG.home};   // CPA: Up inside a pack = the pack
  switch(r.name){case 'packs':return r.view==='home'?{name:CONFIG.home}:{name:'packs'};case 'res':return r.view!=='book'||r.id?{name:'res',view:'book'}:{name:'today'};   // SR1 (G-Eng r1)
  case 'concept':return {name:'map',ch:r.ch};case 'map':return r.ch||r.v||r.pick?{name:'map'}:{name:'today'};case 'explore':return r.view==='metro'||r.node?{name:'explore'}:{name:'map'};
  case 'x':return {name:'map'};case 'scene':return r.id?{name:'scene'}:{name:'today'};case 'day':return {name:'scene'};case 'colours':return {name:'settings'};
  case 'studio':return r.id?{name:'studio'}:{name:'today'};case 'calib':return {name:'studio'};case 'step':return {name:'progress'};case 'card':return r.lesson?{name:'lesson',ch:r.lesson}:{name:'cards'};case 'deck':return {name:'today'};
  case 'board':return {name:'map',ch:r.ch};
  case 'lesson':return {name:'lessons'};case 'ep':return {name:'lessons'};case 'lessons':case 'mix':return {name:'today'};
  case 'rcard':case 'rtour':case 'updates':case 'guide':case 'rpractice':return {name:'review'};default:return r.name===CONFIG.home?null:{name:CONFIG.home};}}
function go(r,opts={}){const h='#'+(typeof r==='string'?r:hashOf(r));if(!pkAllows(h)){pkBlock();return;}   // CPA: exploring off
  HIST.push=!opts.replace;
  if(opts.replace){history.replaceState(history.state,'',h);routeChanged();}
  else if(location.hash===h)routeChanged();else location.hash=h;}   // a hash change = one history entry
function goBack(){if(HIST.busy)return;if(canBack()){HIST.busy=true;setTimeout(()=>{HIST.busy=false;},700);history.back();}else{const u=upOf(ROUTE);if(u)go(u);}}   // U2/U3: Back never leaves the app — with no step behind, it goes Up (the only back-like control, D-087)
function closeStack(name){if(HIST.busy)return;   // D-084 (3): ✕ closes the whole panel stack — back past every consecutive step of this route name
  let k=0;while(HIST.n-k>1&&HIST.names[HIST.n-k]===name)k++;
  if(k&&HIST.names[HIST.n-k]!==undefined&&HIST.names[HIST.n-k]!==name){HIST.busy=true;setTimeout(()=>{HIST.busy=false;},700);history.go(-k);}else{const u=upOf(ROUTE);if(u)go(u,{replace:true});}}
const LEAVE={armed:0};
function routerStart(){
  try{history.scrollRestoration='manual';}catch(_){}
  const target=location.hash||'#'+CONFIG.home;
  if(!(history.state&&history.state.bs)){history.replaceState({bs:'base',n:0},'','#'+CONFIG.home);history.pushState({bs:'app',n:1},'',target);}
  addEventListener('popstate',e=>{
    if(e.state&&e.state.bs==='base'){          // Back pressed at the first page
      if(Date.now()-LEAVE.armed<CONFIG.leaveWindowMs){history.back();return;}
      LEAVE.armed=Date.now();toast(STR.leaveHint);history.pushState({bs:'app',n:1},'','#'+(PK.cur?pkHome(PK.cur):CONFIG.home));routeChanged();return;}   // CPA: a pack opened from a link stays the first page
    /* a step between two entries with the same address fires no hashchange: re-read the step here (G-Eng round 2) */
    setTimeout(()=>{const st=history.state;if(st&&st.n!=null&&st.n!==HIST.n)routeChanged();HIST.busy=false;},0);
  });
  addEventListener('hashchange',routeChanged);
  routeChanged();
}
function routeChanged(){posKeep();const prev=ROUTE,n0=HIST.n;ROUTE=parseHash(location.hash);pkEnter(ROUTE,prev);HIST.seq=(HIST.seq|0)+1;   // V5LF: counts every route change (hashchange, replace-go, popstate step) — a render() alone does not
  const st0=history.state||{bs:'app'},fresh=HIST.push||!history.state;HIST.push=false;HIST.busy=false;HIST.fresh=fresh;   // an unmarked entry reached by Back (pre-v18 history) counts down, a new one up
  if(st0.n==null)history.replaceState(Object.assign({},st0,{n:st0.bs==='base'?0:fresh?HIST.n+1:Math.max(1,HIST.n-1)}),'',location.hash||'#'+CONFIG.home);   // every entry is marked: reloads never add a second base; a new step = n + 1
  HIST.n=Math.max(1,history.state.n|0);HIST.names[HIST.n]=ROUTE.name;
  dlog('router',pkRedact(prev.raw),'→',pkRedact(ROUTE.raw));
  if(state&&!['settings','colours','studio','calib','progress','step','pack','packs'].includes(ROUTE.name)){state.last.route=hashOf({...ROUTE,facts:null,pk:null});stSave();}   // G-Eng SR2: a one-visit view is never kept
  /* GAN: a step that only opens or closes a sheet over the same page never redraws the page under it */
  const back=HIST.n<n0,sh=typeof gnSync==='function';
  if(sh&&prev&&prev.raw===ROUTE.raw&&HIST.n!==n0&&gnSync(history.state)){lvStay();return;}
  if(!back)for(const k of Object.keys(HIST.pos))if(+k>=HIST.n)delete HIST.pos[k];   // a new step drops the places ahead of it
  if(sh&&GN.open)gnHide(true);   // a jump out of a sheet: it closes first, so the new page takes the focus
  render(prev||{});if(back)posRestore();if(sh)gnSync(history.state);}
