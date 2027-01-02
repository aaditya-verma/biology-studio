/* Biology Studio — debug flags, tagged logs and the overlay (RULES I5). Owner doc: build/design-plan.md §7.
   Flags: ?test=1 (testing mode: ✎ edit hooks, debug box — one line under the top bar, tap to unfold, nothing saved) · ?debug=1 (all areas) or ?debug=map,viewer,studio,tracker,learn,review,board,layout,look,store,router,device,test (nav, GAN: place kept and given back, sheets, taps; structures: id, links and state of the tapped shape) (lecture, LEC1a, with test=1: the 3D tab lists each lecture's saved views; the box shows view, slide, labels, lock, mask, zoom asked and used) (packs, CPA: format version, link length, items kept and dropped, the reason a link did not open — never the note or a name) (look, LAT: share of the visual on screen at each press; board, CB1: stop id, type, state, fact shown, answers) (learn: card id, status, level, deck size + due) (review: source live/fixture/cache, issues, last check + HTTP status, rate left, cache age + a Debug section on #review) (guide, H2b: chapter, done/paused/skipped, doing, time in the tour, practice state, username check + HTTP status, the Say hello issue's number + a Debug section on #guide: saved guide state, Reset the guide, Jump to chapter) (player, L3: cut, version, fake clock or video, pace, host, idea id, next stop + pause_at, Δ between the stop and the frame it was seen on, rVFC or rAF, rung, buffered s) (tracker: load time, issues, lock age + a Debug section on #progress/#step; viewer: fps, triangles, draw calls + Measure fps; studio: loads, card-check counts, gate decisions, exports + overlay line).
   Flags also survive in sessionStorage (Settings › Testing mode). Off by default; never on in published output. */
'use strict';
const FLAGS=(()=>{
  const q=new URLSearchParams(location.search);let saved={};
  try{saved=JSON.parse(sessionStorage.getItem('biostudio.flags'))||{};}catch(_){}
  const test=q.has('test')?q.get('test')!=='0':!!saved.test;
  const dq=q.get('debug')??saved.debug??'';
  const debug=new Set(dq===''||dq==='0'?[]:dq==='1'?['all']:dq.split(',').map(s=>s.trim()).filter(Boolean));
  if(test&&!debug.size&&dq!=='0')debug.add('test');   // ?test=1&debug=0 = testing mode without the overlay (clean screenshots)
  return {test,debug,boxes:q.has('boxes'),fixture:test&&q.get('fixture')||''};   // H2: ?test=1&fixture=review — demo reviewer issues (CONFIG.review.fixture) · H2b: ?test=1&fixture=guide[&ch=n] — a fresh guided tour at chapter n   // ?test=1&fixture=drills: a card's demo copy from tools/layout-check/fixtures/ (V2 — every drill type)
})();
const dbgOn=area=>FLAGS.debug.has('all')||FLAGS.debug.has(area);
function dlog(area,...a){if(dbgOn(area))console.log('['+area+']',...a);}
function setFlags(o){Object.assign(FLAGS,o);try{sessionStorage.setItem('biostudio.flags',JSON.stringify({test:FLAGS.test,debug:[...FLAGS.debug].join(',')}));}catch(_){}}

/* overlay: version, route + ids, fps, state size, device class, viewport, dpr, pointer */
const DBG={el:null,fps:0,frames:0,t0:0,timer:0,extra:'',viewer:'',studio:'',tracker:'',learn:'',review:'',guide:'',lessons:'',player:'',watch:'',board:'',look:'',packs:'',lecture:'',ladder:''};
function dbgStart(){
  if(!FLAGS.debug.size)return;
  if(!DBG.el){DBG.el=document.createElement('div');DBG.el.id='dbg';
    /* SFB (owner T24): the box is a strip inside the top bar with its own room (--dbg-h, app.css), so it never covers the page: one line, or unfolded
       (the page moves down). Tap anywhere on it, or its button with the keyboard; the choice is kept on this device (localStorage, never in state — A1) */
    DBG.el.innerHTML='<button type="button" id="dbgB" aria-controls="dbgT"></button><pre id="dbgT" aria-hidden="true"></pre>';
    ($('header.top')||document.body).appendChild(DBG.el);document.documentElement.classList.add('dbg-on');
    let open=false;try{open=localStorage.getItem(CONFIG.keys.dbgOpen)==='1';}catch(_){}
    dbgFold(open);DBG.el.addEventListener('click',()=>dbgFold(!DBG.open,true));}
  if(FLAGS.boxes)document.documentElement.classList.add('dbg-boxes');
  const tick=t=>{DBG.frames++;if(!DBG.t0)DBG.t0=t;if(t-DBG.t0>=1000){DBG.fps=Math.round(DBG.frames*1000/(t-DBG.t0));DBG.frames=0;DBG.t0=t;}if(DBG.el)requestAnimationFrame(tick);};
  requestAnimationFrame(tick);
  clearInterval(DBG.timer);DBG.timer=setInterval(dbgPaint,500);dbgPaint();
  if(dbgOn('layout'))addEventListener('pointermove',e=>{DBG.ladder=dbgLadderAt(e.clientX,e.clientY);},{passive:true});   // U2: ladder level under the pointer
}
function dbgFold(open,user){DBG.open=open;document.documentElement.classList.toggle('dbg-open',open);
  const b=$('#dbgB');b.textContent=open?'▴':'▾';b.setAttribute('aria-expanded',open);b.setAttribute('aria-label',STR.dbgBox);b.title=STR.dbgBox;
  const x=$('#dbgT');if(open){x.removeAttribute('aria-hidden');x.tabIndex=0;x.setAttribute('role','region');x.setAttribute('aria-label',STR.dbgBox);}else{x.setAttribute('aria-hidden','true');['tabindex','role','aria-label'].forEach(a=>x.removeAttribute(a));}   // unfolded it scrolls, so it can be read and reached (never a live region)
  if(!user)return;try{localStorage.setItem(CONFIG.keys.dbgOpen,open?'1':'0');}catch(_){}dbgPaint();dispatchEvent(new Event('resize'));}   // the page has another height now: pinned pictures refit
/* U2 (design-plan §7): which ladder level (L0–L4) paints the surface under a point — the nearest ancestor with an opaque background;
   'stage' inside the 3D island (.stage-dark). EDIT: nothing — the levels are read live from :root, so a token change shows here. */
function dbgLadderAt(x,y){
  let el=document.elementFromPoint(x,y);if(!el)return '';
  if(el.closest('.stage-dark'))return 'stage (#14161A island)';
  const cs=getComputedStyle(document.documentElement),probe=document.createElement('i');document.body.appendChild(probe);
  const rgb=v=>{probe.style.color=v;return getComputedStyle(probe).color;};
  const lv={};['L0','L1','L2','L3','L4'].forEach(k=>{lv[rgb(cs.getPropertyValue('--'+k).trim())]=k;});
  let out='';for(;el&&el!==document.documentElement;el=el.parentElement){const b=getComputedStyle(el).backgroundColor;
    if(b&&b!=='transparent'&&!/,\s*0\)$/.test(b)){out=(lv[b]||'off-ladder '+b)+' · '+el.tagName.toLowerCase()+(el.id?'#'+el.id:'')+(el.classList[0]?'.'+el.classList[0]:'');break;}}
  probe.remove();return out||((lv[rgb(getComputedStyle(document.body).backgroundColor)]||'page')+' · body');
}
const dbgHash=()=>{const h=location.hash.slice(1);return (typeof pkRedact==='function'?pkRedact(h):h)||'—';};   // CPA: a pack link holds the sender's words — never shown
function dbgPaint(){
  if(!DBG.el)return;
  const d=typeof DEV!=='undefined'?DEV:{};let size='—';
  try{size=typeof state!=='undefined'?(JSON.stringify(state).length/1024).toFixed(1)+' KB':'—';}catch(_){}
  const r=typeof ROUTE!=='undefined'?ROUTE:{};
  if(!DBG.open){$('#dbgT').textContent='v'+APP.v+' · '+DBG.fps+' fps · #'+(dbgHash());return;}
  $('#dbgT').textContent=[appVerLine(),
    'route  #'+(dbgHash()),
    'ids    '+(r.id||r.ch||'—'),
    'fps    '+DBG.fps+' · state '+size+(typeof STORE!=='undefined'?' · rev '+STORE.rev+' · '+STORE.mode:''),
    'device '+(typeof devLine==='function'&&d.cls?devLine():'?')+' · '+(d.input||'?')+' @'+devicePixelRatio+(dbgOn('device')?' · held '+(d.held||0):''),   // RBL: class changes while loading
    'flags  '+(FLAGS.test?'test ':'')+[...FLAGS.debug].join(','),
    dbgOn('viewer')&&typeof ROUTE!=='undefined'&&ROUTE.name==='scene'?DBG.viewer:'',
    dbgOn('studio')&&typeof ROUTE!=='undefined'&&(ROUTE.name==='studio'||ROUTE.name==='calib')?DBG.studio:'',
    dbgOn('tracker')&&typeof ROUTE!=='undefined'&&(ROUTE.name==='progress'||ROUTE.name==='step')?DBG.tracker:'',
    dbgOn('learn')&&typeof ROUTE!=='undefined'&&['card','cards','deck'].includes(ROUTE.name)?DBG.learn:'',
    dbgOn('lessons')&&typeof ROUTE!=='undefined'&&['lessons','lesson','mix','card'].includes(ROUTE.name)?DBG.lessons:'',
    dbgOn('review')&&typeof ROUTE!=='undefined'&&['review','rcard','rtour','updates'].includes(ROUTE.name)?DBG.review:'',
    dbgOn('guide')&&typeof ROUTE!=='undefined'&&['guide','rpractice','review','rcard','updates'].includes(ROUTE.name)?DBG.guide:'',
    dbgOn('player')&&typeof ROUTE!=='undefined'&&ROUTE.name==='ep'?DBG.player:'',
    dbgOn('player')&&typeof ROUTE!=='undefined'&&['today','cards'].includes(ROUTE.name)?DBG.watch:'',
    dbgOn('look')?DBG.look:'',
    dbgOn('packs')?DBG.packs:'',
    dbgOn('lecture')?DBG.lecture:'',
    dbgOn('board')&&typeof ROUTE!=='undefined'&&ROUTE.name==='board'?DBG.board:'',
    dbgOn('layout')&&d.cls==='dev-d'&&typeof deskLine==='function'?deskLine():'',   // DL2 (D-140): tier · window · text · pane widths · % used
    dbgOn('layout')&&DBG.ladder?'ladder '+DBG.ladder:'',
    DBG.extra].filter(Boolean).join('\n');
}
function dbgNote(s){DBG.extra=s;dbgPaint();}
