/* Biology Studio — desktop shell (DL2, D-140): command bar (one search, page switches), labelled sidebar / rail, keys (Ctrl K, /, F6, arrows),
   pane helpers and the ?debug=layout line. Desktop (dev-d) only — phones and tablets never show or run any of it.
   Owner doc: build/design-plan.md §2 (Shell row) + §3; spec: claude/drafts/desktop-layout-draft.md.
   How it works: a screen draws its touch parts (.t-only) and its desktop panes (.d-only, [data-pane]) at once; CSS shows one set, so a class change
   never re-renders (C13). The tier (d-s · d-m · d-l) is a class on <html> set by 03-device.js deskApply().
   [data-rove] = a list or grid the arrow keys walk ([data-ri] = its items); data-rove="pick" also selects the item the arrows land on.
   EDIT: words in STR.dk; sizes in CONFIG.desk; looks in src/css/app.css §DL2. */
'use strict';
const isDesk=()=>DEV.cls==='dev-d';
const shown=el=>!!(el&&el.getClientRects().length);
const $v=(s,r)=>$$(s,r).find(shown)||null;   // the first match that is on screen (touch and desktop parts can share a selector)
const mapHome=()=>ROUTE.name==='explore'||(ROUTE.name==='map'&&!ROUTE.ch);
const DK_MAP=['map','concept','x','explore'];

/* ---------- command bar: what each screen puts on the right ---------- */
function cmdHtml(){const r=ROUTE,K=STR.dk;
  const seg=(lab,items,cls,st='current')=>`<div class="seg${cls?' '+cls:''}" role="group" aria-label="${esc(lab)}">${items.map(([attr,on,t])=>`<button type="button" ${attr} aria-${st}="${on}">${esc(t)}</button>`).join('')}</div>`;
  if(DK_MAP.includes(r.name)&&MAPD.M){const ex=r.name==='explore',view=ex?null:r.name==='map'&&!r.ch?r.v||'chapter':r.name==='x'?null:'chapter',nF=Object.values(BM.F).filter(Boolean).length;
    return `<button type="button" class="btn ds-only" data-dk="tree" aria-haspopup="dialog">${icon('menu',18)} ${esc(K.contents)}</button>`
      +seg(STR.mv.tabsL,[['data-mvgo="map"',!ex,STR.mv.tabMap],['data-mvgo="explore"',ex,STR.mv.tabExplore]])
      +(ex?seg(STR.mv.exploreL,[['data-mvgo="explore"',r.view!=='metro',STR.mv.bloom],['data-mvgo="explore=metro"',r.view==='metro',STR.mv.metro]])
        :seg(STR.bmViewGroup,['chapter','week','layer'].map(k=>[`data-mvgo="${esc(hashOf({name:'map',v:k==='chapter'?null:k}))}" data-ck="${k}"`,view===k,STR.mv.views[k]])))
      +(view==='chapter'&&r.name==='map'&&!r.ch?seg(STR.mv.colBy,['mastery','due','layer'].map(k=>[`data-mvcol="${k}"`,MV.col===k,STR.mv.col[k]]),'cmd-col','pressed'):'')
      +(ex||r.name==='x'?'':bmFiltBtn(nF));}
  if(r.name==='cards'&&LN.idx){const F=LN.filt,n=(F.st?1:0)+(F.ch?1:0)+(F.tier?1:0)+(F.has3d?1:0);
    return seg(STR.ln.viewGroup,[['data-ln="view" data-v="chapter"',LN.view==='chapter',STR.ln.viewChapter],['data-ln="view" data-v="status"',LN.view==='status',STR.ln.viewStatus]])
      +`<button type="button" class="btn${n?' pri':''}" data-ln="filtopen" aria-haspopup="dialog">${esc(STR.ln.filtBtn(n))}</button>`;}
  if(['lessons','lesson'].includes(r.name))return `<button type="button" class="btn" data-go="mix">${esc(STR.ls.mixT)}</button>`;
  if(r.name==='scene'&&r.id)return `<button type="button" class="btn dl-hide" data-dk="scenes" aria-haspopup="dialog">${icon('menu',18)} ${esc(K.scenes)}</button>`;
  return '';}
/* repainted in place: the control with focus keeps it (found again by its own data-* attributes) */
function cmdPaint(){const c=$('#cmd');if(!c||typeof BM==='undefined')return;   // MBL 9: a resize while the scripts still load; the first page paints it
  view().classList.toggle('fill',CONFIG.desk.fill.includes(ROUTE.name));document.documentElement.dataset.screen=ROUTE.name+(mapHome()?'-home':'');const ae=document.activeElement,h=cmdHtml();
  const at=ae&&c.contains(ae)?[...ae.attributes].filter(a=>a.name.startsWith('data-')).map(a=>`[${a.name}="${CSS.escape(a.value)}"]`).join(''):null;
  if(c.dataset.h!==h){c.innerHTML=h;c.dataset.h=h;}
  if(at&&!c.contains(document.activeElement)){const b=c.querySelector(at);if(b)b.focus({preventScroll:true});}
  const q=$('#cmdq');if(q){if(isDesk()&&!DK_MAP.includes(ROUTE.name)&&BM.q&&document.activeElement!==q)BM.q='';   // the search belongs to the map: leaving the map clears it
    if(q.value!==BM.q)q.value=BM.q;const t=$('#bmq');if(t&&t.value!==BM.q&&document.activeElement!==t)t.value=BM.q;}
  roveSync();}

/* one permanent status line for screen readers (search count, card preview): text set after a pause, never rebuilt while typing */
let sayT=0;function deskSay(t){let p=$('#dkSay');if(!p){p=document.createElement('p');p.id='dkSay';p.className='sr';p.setAttribute('role','status');document.body.appendChild(p);}
  clearTimeout(sayT);sayT=setTimeout(()=>{if(p.textContent!==t)p.textContent=t;},600);}

/* ---------- one search (Ctrl K · /): types anywhere, results in the map's canvas ---------- */
function cmdSearchWire(){const q=$('#cmdq');if(!q)return;deskSay('');
  if(isDesk()&&q.value)BM.q=BM.early=q.value;   // SFB: typed while the app was still loading (nothing listened yet): keep it, never wipe it at the first draw
  q.placeholder=STR.dk.searchShort;q.setAttribute('aria-label',STR.searchLabel);$('#cmdqi').innerHTML=icon('search',18);
  const ph=()=>{q.placeholder=DEV.tier==='d-l'?STR.searchLabel:STR.dk.searchShort;};onTier(ph);ph();
  q.addEventListener('input',()=>{BM.q=q.value;
    if(ROUTE.name==='map'&&!ROUTE.ch)bmRefreshTree();else if(BM.q.trim())go('map');});   // render() leaves focus in the search box (06-shell.js)
  q.addEventListener('keydown',e=>{if((e.key==='Enter'||e.key==='ArrowDown')&&BM.q.trim()){const b=$v('#view .mv-body .mv-row');if(b){e.preventDefault();b.focus();}}});}
/* SFB: right after the first draw: words typed before the app listened open their results, as typing does */
function cmdSearchLate(){if(BM.early){BM.q=BM.early;BM.early='';}   // the first draw clears it when the box has lost focus
  if(isDesk()&&BM.q.trim()&&!(ROUTE.name==='map'&&!ROUTE.ch))go('map');}
function cmdSearchGo(){if(pkLocked()){pkBlock();return;}   // CPA
  const q=$('#cmdq');if(q){q.focus();q.select();}}

/* ---------- sidebar: collapsed or labelled, remembered on this device (localStorage, never in state — A1) ---------- */
function sideFoldSet(on){try{localStorage.setItem(CONFIG.keys.sideFold,on?'1':'0');}catch(_){}
  deskApply();sideFoldSync();dispatchEvent(new Event('resize'));}
function sideFoldSync(){const on=sideFolded(),b=$('#sbfold');if(b){const t=on?STR.dk.expand:STR.dk.collapse;b.setAttribute('aria-label',t);b.title=t;b.classList.toggle('on',on);}
  const s=$('[data-act=sidefold]');if(s)s.setAttribute('aria-checked',on);}

/* ---------- arrows inside a list or grid (roving tabindex) ---------- */
const roveItems=c=>$$('[data-ri]',c).filter(shown);
function roveSync(){const on=isDesk();$$('[data-rove]').forEach(c=>{
    if(!on||!shown(c)){$$('[data-ri][tabindex]',c).forEach(b=>b.removeAttribute('tabindex'));return;}
    const I=roveItems(c),cur=I.find(b=>b===document.activeElement)||I.find(b=>b.getAttribute('aria-current')==='true'||b.getAttribute('aria-selected')==='true')||I[0];I.forEach(b=>{b.tabIndex=b===cur?0:-1;});});}
function roveNext(I,el,key){const i=I.indexOf(el);if(key==='Home')return I[0];if(key==='End')return I[I.length-1];
  if(key==='ArrowRight')return I[i+1];if(key==='ArrowLeft')return I[i-1];
  const r=el.getBoundingClientRect(),cx=(r.left+r.right)/2,dn=key==='ArrowDown';let best=null,bs=1e9;   // the nearest item in the next row up or down
  for(const b of I){if(b===el)continue;const q=b.getBoundingClientRect(),dy=dn?q.top-r.bottom:r.top-q.bottom;if(dy<-2)continue;const s=dy*4+Math.abs((q.left+q.right)/2-cx);if(s<bs){bs=s;best=b;}}
  return best||I[i+(dn?1:-1)];}
function roveKey(e){if(!['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','Home','End'].includes(e.key)||e.ctrlKey||e.metaKey||e.altKey||e.shiftKey)return false;
  const el=e.target.closest&&e.target.closest('[data-ri]'),c=el&&el.closest('[data-rove]');if(!c)return false;
  const n=roveNext(roveItems(c),el,e.key);e.preventDefault();if(!n)return true;
  $$('[data-ri]',c).forEach(b=>{b.tabIndex=b===n?0:-1;});n.focus();n.scrollIntoView({block:'nearest',inline:'nearest'});
  if(c.dataset.rove==='pick')n.click();   // selection follows focus; Enter on the selected item opens it
  return true;}

/* ---------- a redraw keeps each pane's scroll (same data-pane + data-key) ---------- */
const PANE_POS=new Map(),PANE_BACK=['tree','canvas','list','chapters','lessons','path','scenes'];   // lists keep their place for the whole visit (Back from a card returns to the row you left); the inspector starts at its title
const paneKeep=()=>{const L=$$('#view .dp').filter(shown).map(p=>[p.dataset.pane+'|'+p.dataset.key,p.scrollTop,p.dataset.pane]);L.forEach(x=>{if(PANE_BACK.includes(x[2]))PANE_POS.set(x[0],x[1]);});return L;};
function paneRestore(K){if(!isDesk())return;for(const p of $$('#view .dp').filter(shown)){const id=p.dataset.pane+'|'+p.dataset.key,k=K.find(x=>x[0]===id),y=k?k[1]:PANE_POS.get(id);if(y)p.scrollTop=y;
    const c=['tree','canvas','scenes','lessons'].includes(p.dataset.pane)&&$v('[data-ri][aria-current="true"],.mv-line[aria-current="true"]',p);   // the chosen row is always in sight
    if(c){const r=c.getBoundingClientRect(),q=p.getBoundingClientRect();if(r.top<q.top||r.bottom>q.bottom)p.scrollTop+=r.top-q.top-q.height/3;}}}

/* ---------- F6: command bar → nav → panes (tree → canvas → inspector) ---------- */
function paneList(){const P=$$('#view [data-pane]').filter(shown);return [$('header.top'),$('#nav')].concat(P.length?P:[view()]).filter(shown);}
function paneFocus(p){if(p.matches('.vw-stage')){p.focus();return;}   // the stage itself: its arrow keys turn the model
  const t=p.matches('header')?$('#cmdq'):$v('[aria-current="page"],[data-ri][tabindex="0"]',p)||$v('button:not([disabled]),a[href],input,select,summary,[tabindex="0"]',p);
  if(t){t.focus();return;}p.setAttribute('tabindex','0');p.focus();}
function paneCycle(back){const P=paneList(),i=P.findIndex(p=>p.contains(document.activeElement));paneFocus(P[i<0?(back?P.length-1:0):(i+(back?-1:1)+P.length)%P.length]);}

/* keys on every desktop screen; returns true when it used the key (06-shell.js keydown calls it first) */
function deskKey(e){if(!isDesk()||e.defaultPrevented)return false;
  if((e.ctrlKey||e.metaKey)&&!e.altKey&&!e.shiftKey&&e.key.toLowerCase()==='k'){e.preventDefault();if(!$('dialog[open]'))cmdSearchGo();return true;}
  if($('dialog[open]')&&e.key==='F6')return false;
  if(e.key==='F6'&&!e.ctrlKey&&!e.altKey){e.preventDefault();paneCycle(e.shiftKey);return true;}
  if(e.target.matches('input,textarea,select'))return false;
  return roveKey(e);}

/* ---------- drawers: the pane a narrower tier leaves out (Contents ☰ = the tree · Scenes ☰) ---------- */
function drawerOpen(kind){let d=$('#dkDraw');if(!d){d=document.createElement('dialog');d.id='dkDraw';d.className='dk-draw';d.setAttribute('aria-labelledby','dkDrawT');document.body.appendChild(d);
    d.addEventListener('click',e=>{if(e.target===d){const r=d.getBoundingClientRect();if(e.clientX>r.right||e.clientX<r.left||e.clientY<r.top||e.clientY>r.bottom)d.close();return;}
      if(e.target.closest('[data-go],[data-dk=close]'))d.close();});}
  d.innerHTML=`<div class="row"><h2 id="dkDrawT">${esc(kind==='tree'?STR.tree:STR.dk.scenes)}</h2><span class="sp"></span><button type="button" class="btn" data-dk="close">${esc(STR.close)}</button></div>${kind==='tree'?dTree():dScenes()}`;
  d.showModal();roveSync();const c=$v('[aria-current="true"]',d)||$v('[data-ri]',d);if(c){c.focus();c.scrollIntoView({block:'nearest'});}}
document.addEventListener('click',e=>{const b=e.target.closest('[data-dk]');if(!b)return;const k=b.dataset.dk;
  if(k==='tree'||k==='scenes'){drawerOpen(k);return;}
  if(k==='fold'){sideFoldSet(!sideFolded());return;}});
document.addEventListener('click',e=>{if(e.target.closest('[data-act=sidefold]'))sideFoldSet(!sideFolded());});
onDevice(()=>{const d=$('#dkDraw');if(d&&d.open&&!isDesk())d.close();cmdPaint();});
onTier(t=>{const d=$('#dkDraw');if(d&&d.open&&t!=='d-s')d.close();roveSync();});

/* ---------- numbers for ?debug=layout and the layout audit ---------- */
function deskMeasure(){const W=innerWidth,nav=shown($('#nav'))?$('#nav').getBoundingClientRect().width:0;
  const P=$$('#view [data-pane]').filter(shown).filter(p=>!p.parentElement.closest('[data-pane]')).map(p=>{const r=p.getBoundingClientRect();return {el:p,name:p.dataset.pane,l:r.left,r:r.right,w:Math.round(r.width)};}).sort((a,b)=>a.l-b.l);
  let used=nav,end=-1e9;for(const p of P){const a=Math.max(p.l,end);if(p.r>a){used+=p.r-a;end=p.r;}}   // side by side counts once
  return {tier:DEV.tier,W,H:innerHeight,text:Math.round(parseFloat(getComputedStyle(document.documentElement).fontSize)/16*100),nav:Math.round(nav),panes:P,used:used/W};}
function deskLine(){const m=deskMeasure();return `layout ${m.tier} · ${m.W}×${m.H} · text ${m.text} %\npanes  nav ${m.nav}${m.panes.map(p=>' │ '+p.name+' '+p.w).join('')} px · used ${Math.round(m.used*100)} %`;}
