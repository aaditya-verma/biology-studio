/* Biology Studio — K5 map views (D-114): Mosaic (the Book map home), River (By week), Bloom (By layer + Explore), Metro (Explore)
   and the Constellation (Needs / Unlocks) in the concept panel and the card. Owner doc: build/design-plan.md §4.3 (+ §2 rows).
   Data: content/E/map.json only (chapter, layer, system, day, prereq/unlocks) + the learner's own progress (state.cards, state.deck) —
   no book text (RULES G). Phone + tablet portrait: one pane (view, then detail below); phone landscape, tablet landscape, desktop:
   view │ detail (CSS, by class — rotating keeps the address, so nothing is lost).
   Addresses: #map · #map&pick=E05 · #map&v=week[&wk=3] · #map&v=layer[&node=meso.cv] · #explore[&node=…] · #explore=metro[&line=cv].
   A pick / week / node / line / view change REPLACES the address (no history flood, like the day scrub); Map ↔ Explore is a step.
   EDIT: words in STR.mv; tile sizes + weeks in CONFIG.mapv; layer → lane in MV_LANE; Bloom patterns in mvPatDefs(). */
'use strict';
const MV={col:'mastery',cf:'all',focus:null};   // session only (A1): Colour by · Constellation filter · what to focus after a replace-render
const MV_LANE={ecto:'ecto',crest:'ecto',meso:'meso',endo:'endo'};   // EDIT: neural crest rides with its parent ectoderm (own pattern); the rest → Other layers
const MV_STATES=['due','mast','prog','none'];

/* ---------- concept state: due › mastered › in progress › not started (D-114 (2)) ---------- */
function mvDue(){const s=new Set();if(typeof lnDeckDue==='function')for(const x of lnDeckDue())s.add(x.id);return s;}
function mvState(id,due){if((due||mvDue()).has(id))return 'due';const s=typeof lnStatus==='function'?lnStatus(id):'none';return s==='und'||s==='exp'?'mast':s==='read'?'prog':'none';}
const mvLn=id=>typeof lnStatus==='function'?lnStatus(id):'none';
/* the L1 pie (shape, never colour alone — H5) + a dashed ring when due */
function mvDot(id,due,big){const st=mvState(id,due),ln=mvLn(id);
  return `<span class="mv-dot${big?' big':''}${st==='due'?' due':''}" aria-hidden="true">${typeof lnPie==='function'?lnPie(ln):''}</span>`;}
const mvName=(o,due)=>o.name+' — '+STR.mv.st[mvState(o.id,due)];
function mvCounts(L,due){const n={due:0,mast:0,prog:0,none:0};for(const o of L)n[mvState(o.id,due)]++;return n;}
function mvCountLine(n){return `<ul class="mv-key">${MV_STATES.map(s=>`<li><span class="mv-dot${s==='due'?' due':''}" aria-hidden="true">${typeof lnPie==='function'?lnPie({due:'read',mast:'und',prog:'read',none:'none'}[s]):''}</span>${esc(STR.mv.st[s])} <b>${n[s]}</b></li>`).join('')}</ul>`;}
const mvLayerOf=L=>{const c={};for(const o of L)if(o.layer!=='none')c[o.layer]=(c[o.layer]||0)+1;const k=Object.keys(c).sort((a,b)=>c[b]-c[a]);return k[0]||'none';};
const mvWeek=o=>{if(!o.day)return null;const a=o.day[0];return a>CONFIG.mapv.lastWeek*7?CONFIG.mapv.lastWeek+1:Math.max(1,Math.ceil(a/7));};
const mvHash=r=>'#'+hashOf(r);
/* a concept row with its state (River detail, Bloom leaves, Metro stops) */
function mvRow(o,due,extra){return `<div class="row" style="flex-wrap:nowrap"><button type="button" class="lrow c mv-row" data-ri data-go="concept=${esc(o.id)}" aria-label="${esc(mvName(o,due))}, ${esc(o.id)}">${mvDot(o.id,due)}${sw(o.layer)}<span class="nm">${esc(o.name)}<br><span class="xs mut">${esc(STR.mv.st[mvState(o.id,due)])} · ${esc(MAPD.M.vocab.layer[o.layer])}</span></span><span class="id">${esc(o.id)}</span></button>${extra||''}</div>`;}

/* ---------- the home: #map (no chapter) — header, then view │ detail ---------- */
function mvHome(v){const r=ROUTE,M=MAPD.M,view=r.v||'chapter';
  r.crumbs=[{label:STR.mapTitle,hash:'map'}];if(view!=='chapter')r.crumbs.push({label:STR.mv.views[view],hash:hashOf(r)});
  const nF=Object.values(BM.F).filter(Boolean).length;
  v.innerHTML=`<div class="bm bm-v" data-view="${esc(view)}">${dTreePane()}
    <div class="mv-head t-only"><div class="row mv-trow"><h1>${esc(STR.mapTitle)}</h1>${mvTabs('map')}</div>
     <div class="row mv-srow">${bmSearchBar()}${bmFiltBtn(nF)}</div>
     <div class="row ln-tools"><div class="seg" role="group" aria-label="${esc(STR.bmViewGroup)}">${['chapter','week','layer'].map(k=>`<button type="button" data-mvgo="${esc(hashOf({name:'map',v:k==='chapter'?null:k}))}" aria-current="${view===k}">${esc(STR.mv.views[k])}</button>`).join('')}</div></div></div>
    <div class="mv-body">${mvBody()}</div>
    ${bmFiltDialog()}</div>`;
  bmWire(v);mvAfter();dNeed(r.pick);
  dlog('map','view',view,r.pick||r.wk||r.node||'',MAPD.C.length+' concepts',mvDue().size+' due');}
function mvTabs(cur){return `<div class="seg mv-tabs" role="group" aria-label="${esc(STR.mv.tabsL)}"><button type="button" data-go="map" aria-current="${cur==='map'}">${esc(STR.mv.tabMap)}</button><button type="button" data-go="explore" aria-current="${cur==='explore'}">${esc(STR.mv.tabExplore)}</button></div>`;}
/* the part bmRefreshTree() repaints on search / filter (the header — and the search box with its focus — stay) */
function mvBody(){const r=ROUTE,view=r.v||'chapter';
  if(bmFiltered()){const L=MAPD.C.filter(bmPass),due=mvDue();deskSay(STR.shown(L.length,MAPD.C.length));
    return `<div class="mv-res"><section class="mv-resl dp" data-pane="canvas" data-few data-key="res ${esc(BM.q+JSON.stringify(BM.F))}" aria-label="${esc(STR.dk.searchShort)}">${bmFiltLine()}<p class="sm mut">${esc(STR.shown(L.length,MAPD.C.length))}</p><div class="mv-rows" data-rove="list">${L.length?L.slice(0,200).map(o=>mvRow(o,due)).join(''):`<p class="empty">—</p>`}</div></section>${dPane('inspector','book',STR.mv.detail,dBook(),'dk-insp')}</div>`;}
  if(view==='week')return mvRiver();
  if(view==='layer')return mvBloom('map');
  return mvMosaic();}
function mvSplit(view,det,lab){if(lab===STR.tree)lab=STR.mapTitle;   // the tree beside it is already called Chapters
  return `<div class="mv"><section class="mv-view dp" data-pane="canvas" data-key="${esc(ROUTE.name+(ROUTE.v||ROUTE.view||''))}" aria-label="${esc(lab)}">${dHomeHead()}${view}</section><section class="mv-det dp" data-pane="inspector" data-key="${esc(ROUTE.raw)}" aria-label="${esc(STR.mv.detail)}">${det}</section></div>`;}
/* after a replace-render: put focus back where the learner was (wide), or on the new detail (one pane) */
function mvAfter(){const f=MV.focus;if(!f)return;requestAnimationFrame(()=>{MV.focus=null;   // cleared a frame later: render() reads it after this screen draws (no jump to the h1)
  
  const onePane=['dev-p','dev-tp'].includes(DEV.cls),det=$v('.mv-det [data-mvfocus]');
  if(onePane&&det&&f.det){det.focus({preventScroll:true});det.scrollIntoView({block:'start',behavior:motionReduced()?'auto':'smooth'});return;}
  const el=f.sel&&$v(f.sel);if(el&&!el.disabled&&el.getClientRects().length){el.focus({preventScroll:true});return;}
  if(det)det.focus({preventScroll:true});});}   // G-A11y r1: the target is gone or disabled (a drilled row, the last week) → the detail heading, never <body> or the h1

/* ---------- Mosaic (D-114 (1)) ---------- */
function mvMosaic(){const M=MAPD.M,due=mvDue(),pick=ROUTE.pick&&M.chapters.find(c=>c.id===ROUTE.pick),T=CONFIG.mapv.tile;
  const tiles=M.chapters.map(c=>{const L=MAPD.C.filter(o=>o.ch===c.id),n=L.length,k=mvCounts(L,due),sz=n>=T.big?'t-22':n>=T.wide?'t-21':'t-11';
    let lv=0,line='',band='';
    if(MV.col==='mastery'){lv=n?Math.min(4,Math.ceil(k.mast/n*4)):0;line=STR.mv.tileMast(k.mast,n);}
    else if(MV.col==='due'){lv=Math.min(4,k.due);line=STR.mv.tileDue(k.due);}
    else{const l=mvLayerOf(L);band=`<span class="mv-band L-${esc(l)}" aria-hidden="true"></span>`;line=STR.mv.tileLayer(l==='none'?M.vocab.layer[l].toLowerCase():M.vocab.layer[l]);}
    const t=c.title.split(':')[0];
    return `<button type="button" class="mv-tile ${sz}${MV.col!=='layer'?' h'+lv:''}" data-mvgo="${esc(hashOf({name:'map',pick:c.id}))}" data-mvdet="1" data-ri aria-current="${!!pick&&pick.id===c.id}" aria-label="${esc(c.id+' '+t+', '+n+' '+STR.concepts+', '+line)}">${band}<span class="xs mono">${esc(c.id)} · ${n}<span class="d-only"> ${esc(STR.concepts)}</span></span><span class="t">${esc(t)}</span><span class="m sm">${esc(line)}</span><span class="d-only dk-tb">${dBar(k.mast,n)}</span>${sz!=='t-11'?`<span class="mv-mini" aria-hidden="true">${L.map(o=>`<i class="s-${mvState(o.id,due)}"></i>`).join('')}</span>`:''}</button>`;}).join('');
  const colSeg=`<div class="row mv-col t-only"><span class="sm mut" id="mvColL">${esc(STR.mv.colBy)}</span><div class="seg" role="group" aria-labelledby="mvColL">${['mastery','due','layer'].map(k=>`<button type="button" data-mvcol="${k}" aria-pressed="${MV.col===k}">${esc(STR.mv.col[k])}</button>`).join('')}</div></div>`;
  const view=`${colSeg}<div class="mv-mosaic" data-rove="pick">${tiles}</div>${MV.col!=='layer'?`<p class="xs mut">${esc(STR.mv.heatKey[MV.col])}</p>`:''}`;
  return mvSplit(view,`<div class="t-only">${pick?mvStrip(pick,due):mvHomeDet()}</div><div class="d-only">${pick?dChap(pick.id,true):dBook()}</div>`,STR.mv.views.chapter);}
function mvStrip(c,due){const L=MAPD.C.filter(o=>o.ch===c.id),k=mvCounts(L,due);
  return `<div class="card mv-strip"><h2 tabindex="-1" data-mvfocus>${esc(c.id)} ${esc(c.title)}</h2><p class="sm mut">${L.length} ${esc(STR.concepts)}</p>${mvCountLine(k)}
    <div class="mv-dots" role="list" aria-label="${esc(STR.mv.stripL)}">${L.map(o=>`<span role="listitem"><button type="button" class="mv-sd" data-go="concept=${esc(o.id)}" aria-label="${esc(mvName(o,due))}" title="${esc(mvName(o,due))}">${mvDot(o.id,due,true)}</button></span>`).join('')}</div>
    <div class="row"><span class="sp"></span><button type="button" class="btn pri" data-go="map=${esc(c.id)}">${esc(STR.mv.openCh)} ${icon('fwd',18)}</button></div></div>`;}
function mvHomeDet(){const C=MAPD.C,M=MAPD.M,done=C.filter(o=>o.x1).length,parts=new Set(M.chapters.map(c=>c.part)).size;
  return `<section class="card" aria-labelledby="bmProgT"><h2 id="bmProgT" class="sm mut">${esc(STR.bmProgT)}</h2>
     <div class="bm-bar" role="img" aria-label="${esc(STR.bmResearched(done,C.length))}"><span style="width:${C.length?done/C.length*100:0}%"></span></div>
     <p class="sm">${esc(STR.bmResearched(done,C.length))} · ${esc(STR.bmShape(M.chapters.length,parts))}</p><p class="xs mut">${esc(STR.mv.pickHint)}</p></section>
   ${bmUnlockSnap()}${bmCrosstabRows()}`;}

/* ---------- River = By week (D-114 (3)) ---------- */
function mvRiver(){const C=MAPD.C,due=mvDue(),W=CONFIG.mapv.lastWeek,weeks=[];for(let w=1;w<=W+1;w++)weeks.push(w);
  const by={};for(const o of C){const w=mvWeek(o);if(w)(by[w]??=[]).push(o);}
  const cur=weeks.find(w=>(by[w]||[]).some(o=>mvState(o.id,due)!=='mast'))||W+1,sel=ROUTE.wk&&by[ROUTE.wk]?ROUTE.wk:cur,noDay=C.filter(o=>!o.day).length;
  const cell=(L,lane)=>`<span class="mv-cell">${lane?`<span class="mv-lb L-${lane}" aria-hidden="true"></span>`:''}<b>${L.length}</b><span class="mv-mini" aria-hidden="true">${L.map(o=>`<i class="s-${mvState(o.id,due)}"></i>`).join('')}</span></span>`;
  const rows=weeks.filter(w=>by[w]).map(w=>{const L=by[w],k=mvCounts(L,due),span=w<=2,oth=L.filter(o=>!MV_LANE[o.layer]),when=w<cur?'past':w===cur?'now':'ahead';
    const lab=w>W?STR.mv.fetal:STR.mv.wk(w);
    return `<button type="button" class="mv-wk ${when}" data-mvgo="${esc(hashOf({name:'map',v:'week',wk:w}))}" data-mvdet="1" aria-current="${w===sel}" aria-label="${esc(lab+', '+STR.mv.when[when]+', '+L.length+' '+STR.concepts+', '+STR.mv.tileMast(k.mast,L.length)+(k.due?', '+STR.mv.tileDue(k.due):''))}">
      <span class="mv-wl"><b>${esc(lab)}</b><span class="xs">${esc(STR.mv.when[when])}</span></span>
      ${span?`<span class="mv-cells span">${cell(L)}</span>`:`<span class="mv-cells">${['ecto','meso','endo'].map(l=>cell(L.filter(o=>MV_LANE[o.layer]===l),l)).join('')}</span>${oth.length?`<span class="mv-oth xs"><span>${esc(STR.mv.other)}</span>${cell(oth)}</span>`:''}`}</button>`;}).join('');
  const head=`<ul class="mv-key mv-lanes" aria-label="${esc(STR.mv.lanesL)}">${['ecto','meso','endo'].map((l,i)=>`<li>${sw(l)} ${esc(STR.mv.lane[i])}${l==='ecto'?` <span class="mut">(+ ${sw('crest')} ${esc(STR.mv.crest)})</span>`:''}</li>`).join('')}<li>${esc(STR.mv.laneOrder)}</li></ul>`;
  const view=`<p class="sm mut">${esc(STR.mv.riverLead)}</p>${head}<div class="mv-river">${rows}</div><p class="xs mut">${esc(STR.mv.noDay(noDay))}</p>`;
  return mvSplit(view,mvWeekDet(sel,by[sel]||[],due,weeks.filter(w=>by[w])),STR.mv.views.week);}
function mvWeekDet(w,L,due,ws){const W=CONFIG.mapv.lastWeek,i=ws.indexOf(w),prev=ws[i-1],next=ws[i+1],k=mvCounts(L,due);
  const lab=w>W?STR.mv.fetal:STR.mv.wk(w),days=w>W?STR.mv.fetalDays(W*7+1):STR.mv.days((w-1)*7+(w===1?0:1),w*7);
  const nav=`<div class="row mv-wnav"><button type="button" class="btn" data-mvgo="${prev?esc(hashOf({name:'map',v:'week',wk:prev})):''}" data-mvsel="prev"${prev?'':' disabled'} aria-label="${esc(STR.mv.prevWk)}">${icon('back',18)} ${esc(STR.mv.prev)}</button><span class="sp"></span>
    <button type="button" class="btn" data-mvgo="${next?esc(hashOf({name:'map',v:'week',wk:next})):''}" data-mvsel="next"${next?'':' disabled'} aria-label="${esc(STR.mv.nextWk)}">${esc(STR.mv.next)} ${icon('fwd',18)}</button></div>`;
  const grp=[['ecto',o=>MV_LANE[o.layer]==='ecto'],['meso',o=>o.layer==='meso'],['endo',o=>o.layer==='endo'],['oth',o=>!MV_LANE[o.layer]]];
  return `<div class="card">${nav}<h2 tabindex="-1" data-mvfocus>${esc(lab)} <span class="sm mut">${esc(days)}</span></h2>${mvCountLine(k)}
    ${grp.map(([g,f])=>{const G=L.filter(f);return G.length?`<h3 class="sm">${g==='oth'?esc(STR.mv.other):sw(g)+' '+esc(MAPD.M.vocab.layer[g])} · ${G.length}</h3>${G.map(o=>mvRow(o,due)).join('')}`:'';}).join('')}</div>`;}

/* ---------- Bloom = germ layer → system → concept (D-114 (4), (6)) ---------- */
const MV_LAYERS=()=>Object.keys(MAPD.M.vocab.layer);
function mvBloomTree(node){const C=MAPD.C,V=MAPD.M.vocab,[l,s]=(node||'').split('.');
  const kids=(L,key,lab,swl)=>{const g={};for(const o of L)(g[key(o)]??=[]).push(o);return Object.keys(g).sort((a,b)=>g[b].length-g[a].length).map(k=>({k,lab:lab(k),L:g[k],layer:swl(k)}));};
  if(l&&V.layer[l]&&s&&V.system[s]&&C.some(o=>o.layer===l&&o.system===s)){const L=C.filter(o=>o.layer===l&&o.system===s);return {lvl:2,L,ring:L.map(o=>({k:o.id,lab:o.name,L:[o],layer:l,leaf:o}))};}
  if(l&&V.layer[l]&&C.some(o=>o.layer===l)){const L=C.filter(o=>o.layer===l);return {lvl:1,L,ring:kids(L,o=>o.system,k=>V.system[k],()=>l)};}
  return {lvl:0,L:C,ring:kids(C,o=>o.layer,k=>V.layer[k],k=>k)};}
/* the drawn width of a Bloom label line at fs units, bold, in the body font (canvas measureText; G-Art r1) — CW a character if there is no canvas; +4 % while the web font is still loading (the fallback face is narrower) */
let MVTC=null;function mvTextW(s,fs,CW){try{if(!MVTC)MVTC=document.createElement('canvas').getContext('2d');const f=getComputedStyle(document.documentElement).getPropertyValue('--font').trim()||'sans-serif',font=`700 ${fs}px ${f}`;MVTC.font=font;const w=MVTC.measureText(s).width;if(!w)return s.length*CW;return document.fonts&&!document.fonts.check(font,s)?w*1.04:w;}catch(e){return s.length*CW;}}
function mvBloom(from){const V=MAPD.M.vocab,T=mvBloomTree(ROUTE.node||''),node=T.lvl===2?ROUTE.node:T.lvl===1?(ROUTE.node||'').split('.')[0]:'',[l,s]=node.split('.'),due=mvDue(),base=from==='map'?{name:'map',v:'layer'}:{name:'explore'};
  const nh=n=>hashOf({...base,node:n||null});
  const crumbs=[{lab:STR.mv.all,n:''}];if(T.lvl>=1)crumbs.push({lab:V.layer[l],n:l});if(T.lvl>=2)crumbs.push({lab:V.system[s],n:node});
  const bc=`<nav class="mv-bc sm" aria-label="${esc(STR.mv.bloomPath)}">${crumbs.map((c,i)=>i<crumbs.length-1?`<button type="button" class="btn ghost sm" data-mvgo="${esc(nh(c.n))}" data-mvdet="1">${esc(c.lab)}</button><span aria-hidden="true">›</span>`:`<b aria-current="location">${esc(c.lab)}</b>`).join('')}</nav>`;
  /* the SVG: pointer-only and aria-hidden (thin arcs can't be 44 px targets) — the list beside it is the keyboard / screen-reader path */
  const R0=62,R1=166,R2=232,cx=240,cy=240,tot=T.L.length||1;let a=0,arcs='',outer='';
  const arc=(r0,r1,a0,a1)=>{const p=(r,t)=>[cx+r*Math.sin(t),cy-r*Math.cos(t)],big=a1-a0>Math.PI?1:0,[x0,y0]=p(r1,a0),[x1,y1]=p(r1,a1),[x2,y2]=p(r0,a1),[x3,y3]=p(r0,a0);
    if(a1-a0>=2*Math.PI-1e-6)return arc(r0,r1,a0,a0+Math.PI)+arc(r0,r1,a0+Math.PI,a1);   // a full ring = two half rings (one arc can't close on itself)
    return `M${x0.toFixed(1)} ${y0.toFixed(1)}A${r1} ${r1} 0 ${big} 1 ${x1.toFixed(1)} ${y1.toFixed(1)}L${x2.toFixed(1)} ${y2.toFixed(1)}A${r0} ${r0} 0 ${big} 0 ${x3.toFixed(1)} ${y3.toFixed(1)}Z`;};
  /* a label only where its box fits inside its wedge (each line's real width, mvTextW, + 2 the halo + 4 clear of the wedge line; 22 a line at 20 px — G-Art r1: a fixed width per character put bold labels on the edges): one line, else words wrapped to 2–3 lines; nothing fits whole → no label — the list carries every full name (owner T19: names were cut at the ring's width) */
  const inW=(r0,r1,a0,a1)=>(x,y)=>{const dx=x-cx,dy=y-cy,r=Math.hypot(dx,dy);let t=Math.atan2(dx,-dy);if(t<a0-1e-9)t+=2*Math.PI;return r>=r0&&r<=r1&&t>=a0&&t<=a1;};
  const wrap=(t,k)=>{const w=t.split(' ').reduce((a,s,i,A)=>(A[i-1]==='&'?a[a.length-1]+=' '+s:a.push(s),a),[]);   /* "& word" stays together: & starts a line, never ends one (G-Art r1) */
    if(k===1||w.length<k)return k===1?[t]:null;let best=null;
    const go=(i,acc)=>{if(acc.length===k-1){const L=[...acc,w.slice(i).join(' ')];const m=Math.max(...L.map(s=>s.length));if(!best||m<best.m)best={L,m};return;}for(let j=i+1;j<=w.length-(k-1-acc.length);j++)go(j,[...acc,w.slice(i,j).join(' ')]);};go(0,[]);return best&&best.L;};
  const lab=(r0,r1,a0,a1,t,sh)=>{const ok=inW(r0+2,r1-2,a0,a1);
    const fits=(L,[rr,m],CW,LH,fs)=>{const w=Math.max(...L.map(s=>mvTextW(s,fs,CW)))/2+6,h=L.length*LH/2,x=cx+rr*Math.sin(m),y=cy-rr*Math.cos(m);return [[-w,-h],[w,-h],[w,h],[-w,h],[0,-h],[0,h],[-w,0],[w,0]].every(([u,v])=>ok(x+u,y+v));};
    const out=(L,[rr,m],fs,LH)=>{const x=cx+rr*Math.sin(m),y=cy-rr*Math.cos(m),y0=y-(L.length-1)*LH/2;return L.map((s,i)=>`<text x="${x.toFixed(1)}" y="${(y0+i*LH).toFixed(1)}" class="mv-bt${fs<20?' s':''}">${esc(s)}</text>`).join('');};
    /* places to try: middle of the wedge first, then out from it (radius × angle) */
    const rs=[];for(const dr of [0,8,-8,16,-16,24])for(const f of [.5,.4,.6,.3,.7])rs.push([(r0+r1)/2+dr,a0+(a1-a0)*f]);
    /* EDIT: the full name at 20 then 18 units, then the short name (STR.mv.sysShort) — 18 units ≥ 12 px on a 360 px phone (Bloom drawn at ≈ 0.69); never cut with … */
    for(const tx of sh&&sh!==t?[t,sh]:[t])for(const [fs,CW,LH] of [[20,12,22],[18,10.8,20]])for(const k of [1,2,3]){const L=wrap(tx,k);if(!L)continue;for(const pl of rs)if(fits(L,pl,CW,LH,fs))return out(L,pl,fs,LH);}
    return '';};
  for(const g of T.ring){const a1=a+g.L.length/tot*2*Math.PI,lay=g.layer,leaf=g.leaf,go=leaf?`concept=${leaf.id}`:nh(T.lvl===0?g.k:l+'.'+g.k);
    const fill=leaf?`mv-s-${mvState(leaf.id,due)}`:`mv-p-${lay}`;
    arcs+=`<path d="${T.lvl===2?arc(R1+4,R2,a,a1):arc(R0,R1,a,a1)}" class="mv-arc ${fill}" ${leaf?'data-go':'data-mvgo'}="${esc(go)}"><title>${esc(g.lab)} · ${g.L.length}</title></path>`;
    if(T.lvl<2)arcs+=lab(R0,R1,a,a1,T.lvl===0?STR.mv.layerShort[g.k]||g.lab:g.lab,T.lvl===1?STR.mv.sysShort[g.k]:null);
    if(T.lvl<2){let b=a;const sub=T.lvl===0?Object.entries(g.L.reduce((m,o)=>(m[o.system]=(m[o.system]||0)+1,m),{})).sort((x,y)=>y[1]-x[1]).map(([k,n])=>({lab:V.system[k],n,k})):g.L.map(o=>({lab:o.name,n:1,o}));
      for(const u of sub){const b1=b+u.n/tot*2*Math.PI;outer+=`<path d="${arc(R1+4,R2,b,b1)}" class="mv-arc ${u.o?'mv-s-'+mvState(u.o.id,due):'mv-p-'+lay+' o2'}"${u.o?` data-go="concept=${esc(u.o.id)}"`:` data-mvgo="${esc(T.lvl===0?nh(g.k+'.'+u.k):'')}"`}><title>${esc(u.lab)} · ${u.n}</title></path>`;b=b1;}}
    a=a1;}
  if(T.lvl===2)arcs=`<path d="${arc(R0,R1,0,2*Math.PI)}" class="mv-arc full mv-p-${esc(l)}" data-mvgo="${esc(nh(l))}"><title>${esc(V.layer[l])}</title></path>`+arcs;   // G-Art r1: two rings at every level — the layer stays round the leaves
  const ctr=T.lvl===0?STR.mv.all:T.lvl===1?V.layer[l]:V.system[s],hub=T.lvl===0?STR.mv.allShort:T.lvl===1?(STR.mv.layerShort[l]||ctr):ctr;
  const svg=`<svg class="mv-bloom" viewBox="0 0 480 480" aria-hidden="true" focusable="false">${mvPatDefs()}${arcs}${outer}<circle cx="${cx}" cy="${cy}" r="${R0-4}" class="mv-bc0"${T.lvl?` data-mvgo="${esc(nh(T.lvl===2?l:''))}"`:''}/>${mvHub(hub,cx,cy)}<text x="${cx}" y="${cy+24}" class="mv-bt c n">${T.L.length}</text></svg>`;
  const list=T.ring.map(g=>g.leaf?mvRow(g.leaf,due):`<button type="button" class="lrow mv-row" data-mvgo="${esc(nh(T.lvl===0?g.k:l+'.'+g.k))}" data-mvdet="1">${sw(g.layer)}<span class="nm">${esc(g.lab)}<br><span class="xs mut">${esc(STR.mv.tileMast(mvCounts(g.L,due).mast,g.L.length))}</span></span><span class="id">${g.L.length}</span>${icon('fwd',18)}</button>`).join('');
  const lead=T.lvl===0?STR.mv.bloomLead:T.lvl===1?STR.mv.bloomL1:STR.mv.bloomL2;
  const key=T.lvl===2?`<ul class="mv-key" aria-label="${esc(STR.mv.ringKey)}">${[['s-mast','mast'],['s-prog','prog'],['due','due'],['none','none']].map(([c,s])=>`<li><svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><rect x="1" y="1" width="16" height="16" rx="3" class="mv-s-${s}"/></svg>${esc(STR.mv.st[s])}</li>`).join('')}</ul>`:'';
  const view=`${bc}<p class="sm mut">${esc(lead)}</p><div class="mv-bloomw">${svg}</div>${key}`;
  const det=`<div class="card"><h2 tabindex="-1" data-mvfocus>${esc(ctr)} <span class="sm mut">· ${T.L.length} ${esc(STR.concepts)}</span></h2>${mvCountLine(mvCounts(T.L,due))}${list||`<p class="empty">—</p>`}</div>`;
  return mvSplit(view,det,STR.mv.bloom);}
/* the hub's name on up to two lines (words kept whole; a long last word is cut with …) */
function mvHub(t,cx,cy){const w=t.split(' '),L=['',''];let i=0;for(const x of w){const n=(L[i]?L[i]+' ':'')+x;if(n.length<=11||!L[i])L[i]=n;else if(i===0){i=1;L[1]=x;}else{L[1]+=' '+x;}}
  const cut=s=>s.length>11?s.slice(0,10)+'…':s;return L[1]?`<text x="${cx}" y="${cy-20}" class="mv-bt c">${esc(cut(L[0]))}</text><text x="${cx}" y="${cy+2}" class="mv-bt c">${esc(cut(L[1]))}</text>`:`<text x="${cx}" y="${cy-8}" class="mv-bt c">${esc(cut(L[0]))}</text>`;}
/* EDIT: one SVG pattern per layer token — the same marks as the .L-* classes (B3: fill + pattern + label) */
function mvPatDefs(){const P=(id,fill,marks)=>`<pattern id="mvp-${id}" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" style="fill:${fill}"/>${marks}</pattern>`,ink='style="stroke:var(--pat-ink);stroke-width:1"';
  return `<defs>${P('ecto','var(--g-ecto)','<circle cx="4" cy="4" r="1.3" style="fill:var(--pat-ink-light)"/>')}${P('meso','var(--g-meso)',`<path d="M0 8L8 0" ${ink}/>`)}${P('endo','var(--g-endo)',`<path d="M0 4H8" ${ink}/>`)}
   ${P('crest','var(--g-crest)',`<path d="M0 8L8 0M0 0L8 8" ${ink}/>`)}${P('extra','var(--g-ctx)','<circle cx="2" cy="2" r=".9" style="fill:var(--pat-ink)"/><circle cx="6" cy="6" r=".9" style="fill:var(--pat-ink)"/>')}
   ${P('multi','var(--L3)','<circle cx="2" cy="2" r="1.5" style="fill:var(--g-ecto)"/><circle cx="6" cy="4" r="1.5" style="fill:var(--g-meso)"/><circle cx="2" cy="6.5" r="1.5" style="fill:var(--g-endo)"/>')}${P('none','var(--L3)','')}${P('epi','var(--g-epi)','<circle cx="4" cy="4" r="1.6" style="fill:none;stroke:var(--pat-ink)"/>')}${P('hypo','var(--g-hypo)',`<path d="M4 0V8" ${ink}/>`)}
   ${P('s-prog','var(--heat1)','<path d="M4 0V8" style="stroke:var(--ink);stroke-width:1.6"/>')}${P('s-mast','var(--heat3)','<circle cx="4" cy="4" r="1.6" style="fill:var(--heat-ink-hi)"/>')}</defs>`;}

/* ---------- Explore tab: #explore (Bloom) · #explore=metro (Metro) ---------- */
SCREENS.explore=function(v){
  if(!MAPD.M){v.innerHTML=MAPD.err?`<div class="card"><b>${esc(STR.loadFail)}</b><p class="mut">${esc(MAPD.err)}</p></div>`:`<p class="empty">…</p>`;
    ROUTE.crumbs=[{label:STR.mapTitle,hash:'map'},{label:STR.mv.tabExplore}];if(!MAPD.err)mapLoad().then(()=>{if(ROUTE.name==='explore')render();});return;}
  const r=ROUTE,view=r.view||'bloom';
  r.crumbs=[{label:STR.mapTitle,hash:'map'},{label:STR.mv.tabExplore,hash:'explore'}];if(view==='metro')r.crumbs.push({label:STR.mv.metro,hash:hashOf(r)});
  v.innerHTML=`<div class="bm bm-v" data-view="${esc(view)}">${dTreePane()}<div class="mv-head t-only"><div class="row mv-trow"><h1>${esc(STR.mv.tabExplore)}</h1>${editBtn('explore',view,'src/js/22-mapviews.js (+ CONFIG.mapv, STR.mv)')}${mvTabs('explore')}</div>
    <div class="row ln-tools"><div class="seg" role="group" aria-label="${esc(STR.mv.exploreL)}"><button type="button" data-mvgo="explore" aria-current="${view==='bloom'}">${esc(STR.mv.bloom)}</button><button type="button" data-mvgo="explore=metro" aria-current="${view==='metro'}">${esc(STR.mv.metro)}</button></div></div></div>
    <div class="mv-body">${view==='metro'?mvMetro():mvBloom('explore')}</div></div>`;
  mvAfter();dNeed();dlog('map','explore',view,r.node||r.line||'',MAPD.C.length+' concepts');};

/* ---------- Metro = one line per system (D-114 (6)) ---------- */
function mvLines(){const V=MAPD.M.vocab,byS={};for(const o of MAPD.C)(byS[o.system]??=[]).push(o);
  return Object.keys(V.system).filter(k=>byS[k]).map(k=>({k,lab:V.system[k],L:byS[k].slice().sort((a,b)=>(a.day?a.day[0]:1e9)-(b.day?b.day[0]:1e9)||a.id.localeCompare(b.id))}));}
function mvMetro(){const due=mvDue(),lines=mvLines(),sel=lines.find(x=>x.k===ROUTE.line)||(isDesk()?lines.find(x=>x.L.some(o=>mvState(o.id,due)!=='mast'))||lines[0]:null);   // desktop: the inspector is never empty (D-140 e) — the first line not yet mastered
  const lrow=x=>{const k=mvCounts(x.L,due),nx=x.L.find(o=>mvState(o.id,due)!=='mast');
    return `<button type="button" class="lrow mv-line" data-mvgo="${esc(hashOf({name:'explore',view:'metro',line:x.k}))}" data-mvdet="1" aria-current="${!!sel&&sel.k===x.k}"><span class="nm">${esc(x.lab)}<br><span class="xs mut">${esc(STR.mv.tileMast(k.mast,x.L.length))}${nx?' · '+esc(STR.mv.nextStop)+': '+esc(nx.name):' · '+esc(STR.mv.lineDone)}</span>
      <span class="bm-bar" aria-hidden="true"><span style="width:${k.mast/x.L.length*100}%"></span></span></span><span class="id">${x.L.length}</span></button>`;};
  const view=`<p class="sm mut">${esc(STR.mv.metroLead)}</p><div class="mv-lines">${lines.map(lrow).join('')}</div>`;
  return mvSplit(view,sel?mvRoute(sel,due,lines):`<div class="card"><p class="sm mut" tabindex="-1" data-mvfocus>${esc(STR.mv.pickLine)}</p></div>`,STR.mv.metro);}
function mvRoute(x,due,lines){const V=MAPD.M.vocab,nx=x.L.find(o=>mvState(o.id,due)!=='mast'),k=mvCounts(x.L,due);
  const stops=x.L.map(o=>{const tr=[...new Set(o.prereq.concat(o.unlocks).map(i=>MAPD.byId[i]).filter(c=>c&&c.system!==x.k).map(c=>c.system))];
    return `<li class="mv-stop${tr.length?' ix':''}${nx&&nx.id===o.id?' nx':''}"><span class="mv-node" aria-hidden="true">${mvDot(o.id,due)}</span>
      <div class="mv-sb">${nx&&nx.id===o.id?`<span class="mv-nxl xs">${esc(STR.mv.nextStop)}</span>`:''}<button type="button" class="lk mv-stopb" data-go="concept=${esc(o.id)}" aria-label="${esc(mvName(o,due))}${tr.length?', '+esc(STR.mv.change(tr.length)):''}${nx&&nx.id===o.id?', '+esc(STR.mv.nextStop):''}">${esc(o.name)}</button>
      <span class="xs mut">${esc(o.id)}${o.day?' · '+esc(STR.mv.dayS(o.day)):''} · ${esc(STR.mv.st[mvState(o.id,due)])}</span>
      ${tr.length?`<div class="mv-tr"><span class="xs mut"><span aria-hidden="true">⇄ </span>${esc(STR.mv.changeTo)}</span>${tr.map(s=>`<button type="button" class="lk mv-chip" data-mvgo="${esc(hashOf({name:'explore',view:'metro',line:s}))}" data-mvdet="1" aria-label="${esc(STR.mv.changeTo+' '+V.system[s])}">${esc(V.system[s])}</button>`).join('')}</div>`:''}</div></li>`;}).join('');
  return `<div class="card"><h2 tabindex="-1" data-mvfocus>${esc(x.lab)} <span class="sm mut">· ${esc(STR.mv.stops(x.L.length))}</span></h2>${mvCountLine(k)}<ol class="mv-route" aria-label="${esc(STR.mv.routeL(x.lab))}">${stops}</ol></div>`;}

/* ---------- Constellation = Needs / Unlocks (D-114 (5)); in the concept panel and the card ---------- */
function mvConst(o,onCard){if(!o||!MAPD.M)return '';const due=mvDue(),B=MAPD.byId,pre=o.prereq.filter(i=>B[i]).map(i=>B[i]),unl=o.unlocks.filter(i=>B[i]).map(i=>B[i]);
  const pp=[...new Set(pre.flatMap(p=>p.prereq))].filter(i=>B[i]&&i!==o.id),uu=[...new Set(unl.flatMap(u=>u.unlocks))].filter(i=>B[i]&&i!==o.id);
  const n=Math.max(1,pre.length,unl.length),cf=MV.cf,match=x=>cf==='all'||(cf==='prog'?['prog','due'].includes(mvState(x.id,due)):mvState(x.id,due)==='none');
  const goOf=x=>onCard&&typeof LN!=='undefined'&&LN.idx&&LN.idx.cards.some(c=>c.id===x.id&&(typeof lnVisible!=='function'||lnVisible(c)))?'card='+x.id:'concept='+x.id;
  const yOf=(i,m)=>(i+.5)/m*100,X={pp:4,p:22,c:50,u:78,uu:96};
  const star=(x,col,i,m,ctr)=>{const tag=ctr?'div':'button',off=!ctr&&!match(x),side=col==='p'?STR.needs:STR.unlocksT;   // G-A11y r1: the centre is not a control; a star says its side + whether the filter greys it
    return `<${tag}${ctr?' role="img"':' type="button"'} class="mv-star${ctr?' ctr':''}${off?' dim':''}" style="left:${X[col]}%;top:${yOf(i,m)}%" ${ctr?'':`data-go="${esc(goOf(x))}"`} aria-label="${esc(ctr?STR.mv.thisOne+': '+mvName(x,due):side+': '+mvName(x,due)+(off?', '+STR.mv.offFilter:''))}" title="${esc(x.id+' '+x.name)}"><span class="mv-orb L-${esc(x.layer)}">${mvDot(x.id,due)}</span><span class="mv-sl"><span class="mv-side xs mut" aria-hidden="true">${esc(ctr?STR.mv.thisOne:side)}</span>${esc(x.name)}</span></${tag}>`;};
  let lines='';const L=(x0,y0,x1,y1,c)=>`<line x1="${x0}" y1="${y0}" x2="${x1}" y2="${y1}" class="${c}"/>`;
  pre.forEach((p,i)=>{lines+=L(X.p,yOf(i,pre.length),X.c,50,'k1');p.prereq.forEach(q=>{const j=pp.indexOf(q);if(j>=0)lines+=L(X.pp,yOf(j,pp.length),X.p-13,yOf(i,pre.length),'k2');});});
  unl.forEach((u,i)=>{lines+=L(X.c,50,X.u,yOf(i,unl.length),'k1');u.unlocks.forEach(q=>{const j=uu.indexOf(q);if(j>=0)lines+=L(X.u+13,yOf(i,unl.length),X.uu,yOf(j,uu.length),'k2');});});
  const faint=(A,x)=>A.map((_,j)=>`<circle cx="${x}" cy="${yOf(j,A.length)}" r="1.1" class="k2d"/>`).join('');
  const filt=`<div class="seg mv-cf" role="group" aria-label="${esc(STR.mv.cfL)}">${['all','prog','none'].map(k=>`<button type="button" data-mvcf="${k}" aria-pressed="${cf===k}">${esc(STR.mv.cf[k])}</button>`).join('')}</div>`;
  return `<section class="mv-const" aria-labelledby="mvConT"><h2 id="mvConT" class="ln-h">${esc(STR.mv.constT)}</h2>${filt}
    <div class="mv-cols xs mut" aria-hidden="true"><span>${esc(STR.needs)} · ${pre.length}</span><span>${esc(STR.unlocksT)} · ${unl.length}</span></div>
    <div class="mv-sky" style="--rows:${n}" role="group" aria-label="${esc(STR.mv.constL(o.name,pre.length,unl.length))}"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" focusable="false">${lines}${faint(pp,X.pp)}${faint(uu,X.uu)}</svg>
     ${pre.map((x,i)=>star(x,'p',i,pre.length)).join('')}${star(o,'c',0,1,true)}${unl.map((x,i)=>star(x,'u',i,unl.length)).join('')}
     ${!pre.length?`<span class="mv-none xs mut" style="left:22%">${esc(STR.mv.noNeeds)}</span>`:''}${!unl.length?`<span class="mv-none xs mut" style="left:78%">${esc(STR.mv.noUnlocks)}</span>`:''}</div>
    <p class="xs mut mv-ckey">${esc(STR.mv.constKey(pp.length,uu.length))}</p></section>`;}
/* the card screen loads before map.json may have: fill the placeholder when it arrives */
function mvConstFill(id){const h=$('#mvConstH');if(!h)return;const paint=()=>{const x=$('#mvConstH');if(x&&MAPD.byId[id]&&ROUTE.id===id)x.innerHTML=mvConst(MAPD.byId[id],true);};
  if(MAPD.M)paint();else mapLoad().then(paint);}

/* ---------- events: one delegated listener (renders never stack listeners) ---------- */
document.addEventListener('click',e=>{
  const g=e.target.closest('[data-mvgo]');if(g&&g.closest('.bm-v,.mv-const,#cmd')){const h=g.dataset.mvgo;if(!h)return;e.preventDefault();e.stopPropagation();
    if(isDesk()&&g.matches('.mv-tile[aria-current="true"]')&&ROUTE.pick){go('map='+ROUTE.pick);return;}   // DL2: Enter or a second click on the picked tile opens the chapter
    const leave=!mapHome()||h.startsWith('explore')!==(ROUTE.name==='explore');   // Map ↔ Explore is a step; everything inside a view replaces the address
    const scope=g.closest('#cmd')?'#cmd ':g.closest('.mv-head')?'.mv-head ':'.mv-body ';   // G-A11y r2: a crumb and a header switch can share a hash — focus stays in the part you used
    MV.focus={sel:g.dataset.mvsel?`[data-mvsel="${g.dataset.mvsel}"]`:g.id?'#'+g.id:g.dataset.ck?`#cmd [data-ck="${g.dataset.ck}"]`:`${scope}[data-mvgo="${CSS.escape(h)}"]`,det:!!g.dataset.mvdet};
    go(h,{replace:!leave});return;}
  const c=e.target.closest('[data-mvcol]');if(c){MV.col=c.dataset.mvcol;MV.focus={sel:`[data-mvcol="${MV.col}"]`};dlog('map','colour by',MV.col);$$('#bmFiltSh [data-mvcol]').forEach(x=>x.setAttribute('aria-pressed',x.dataset.mvcol===MV.col));if(c.closest('dialog'))MV.focus=null;bmRefreshTree();mvAfter();return;}
  const f=e.target.closest('[data-mvcf]');if(f){MV.cf=f.dataset.mvcf;const s=f.closest('.mv-const'),id=ROUTE.id;
    const o=MAPD.byId[id];if(s&&o){s.outerHTML=mvConst(o,ROUTE.name==='card');const b=$(`[data-mvcf="${MV.cf}"]`);if(b)b.focus();}return;}
},true);
