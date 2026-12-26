/* Biology Studio — Book map: the K1 explorer ported into the app (master plan §5, §8a). Owner doc: build/design-plan.md §4.3.
   Data: content/E/map.json (tools/map/build_map.py). Three panes in the DOM — tree │ chapter or crosstab │ concept — and CSS shows
   one (phone), tree + detail (tablet) or all three (desktop) by device class; rotating keeps the route, so nothing is lost.
   Shows the X1 fields where present: `an` (NMC AN codes), `mark` (✔✔ ✔ ⚑ ✚ ≈), cited `cs` (else ≈ `cs_approx`).
   EDIT: crosstab dimensions in BM_DIMS; words in STR; concept rows live in tools/map/concepts.txt (✎ points there). */
'use strict';
const MAPD={M:null,C:[],byId:{},err:null,loading:null};
function mapLoad(){if(!MAPD.loading)MAPD.loading=fetch(CONFIG.mapUrl).then(r=>{if(!r.ok)throw new Error('HTTP '+r.status);return r.json();})
  .then(d=>{MAPD.M=d;MAPD.C=d.concepts;d.concepts.forEach(o=>MAPD.byId[o.id]=o);dlog('map','loaded',d.concepts.length,'concepts');})
  .catch(e=>{MAPD.err=e.message;dlog('map','load failed',e.message);});return MAPD.loading;}
const BM={F:{},q:''};   // filters + search, ephemeral (A1). The home's views (Mosaic, River, Bloom) live in src/js/22-mapviews.js (K5, D-114)
const range=(a,b)=>{const r=[];for(let i=a;i<=b;i++)r.push(i);return r;};
const pad2=n=>String(n).padStart(2,'0');
const pages=p=>p?(p[0]===p[1]?'p '+p[0]:'pp '+p[0]+'–'+p[1]):'';
function dayBin(d){if(!d)return 'No day';const x=d[0];return x<=7?'Wk 1':x<=14?'Wk 2':x<=21?'Wk 3':x<=28?'Wk 4':x<=56?'Wk 5–8':'Fetal';}
/* EDIT: crosstab dimensions */
const BM_DIMS={
  chapter:{label:'Chapter',vals:o=>[o.ch]}, recurs:{label:'Chapter it recurs in',vals:o=>Object.keys(o.recurs).filter(k=>o.recurs[k]>0||k===o.ch)},
  day:{label:'Day / week',vals:o=>[dayBin(o.day)]},
  cs:{label:'Carnegie stage',vals:o=>{const c=o.cs||o.cs_approx;return c?range(c[0],c[1]).map(n=>'CS'+pad2(n)):['No stage'];}},
  layer:{label:'Germ layer',vals:o=>[o.layer]}, system:{label:'System',vals:o=>[o.system]},
  tier:{label:'Tier',vals:o=>[o.tier]}, importance:{label:'Importance',vals:o=>[o.importance]},
  thread:{label:'Thread',vals:o=>o.threads.length?o.threads:['—']}, mark:{label:'Confidence',vals:o=>[o.mark||'≈']}
};
function bmOrder(dim){const V=MAPD.M.vocab;switch(dim){case 'chapter':case 'recurs':return MAPD.M.chapters.map(c=>c.id);case 'day':return V.daybins;
  case 'cs':return range(1,23).map(n=>'CS'+pad2(n)).concat(['No stage']);case 'layer':return Object.keys(V.layer);case 'system':return Object.keys(V.system);
  case 'tier':return ['A','B','C','D'];case 'importance':return V.importance;case 'thread':return Object.keys(V.threads).concat(['—']);case 'mark':return ['✔✔','✔','⚑','✚','≈'];}return [];}
function bmLab(dim,v){const V=MAPD.M.vocab;if(dim==='layer')return V.layer[v]||v;if(dim==='system')return V.system[v]||v;if(dim==='tier')return v+' · '+(V.tier[v]||'');
  if(dim==='thread')return v+(V.threads[v]?' · '+V.threads[v]:'');if(dim==='mark')return v+' · '+(STR.marks[v]||'');
  if(dim==='chapter'||dim==='recurs'){const c=MAPD.M.chapters.find(c=>c.id===v);return c?v+' '+c.title:v;}return v;}
const bmShort=(dim,v)=>['layer','system'].includes(dim)?bmLab(dim,v):v;
const sw=l=>`<span class="sw L-${esc(l)}" aria-hidden="true"></span>`;
const badges=o=>`<span class="badge b-${esc(o.importance)}">${esc(o.importance)}</span><span class="badge" title="${esc(MAPD.M.vocab.tier[o.tier])}">${esc(STR.tierShort(o.tier))}</span><span class="badge mark" title="${esc(STR.marks[o.mark||'≈'])}">${esc(o.mark||'≈')} ${esc(STR.markShort[o.mark||'≈'])}</span>`;
const cEdit=o=>editBtn('concept',o.id,'tools/map/concepts.txt (row under @ '+o.sec+')'+(o.x1?' + tools/map/research.txt':''));
function crow(o,cur,at){return `<div class="row" style="flex-wrap:nowrap"><button type="button" class="lrow c"${at||''} data-go="concept=${esc(o.id)}"${cur?' aria-current="true"':''}>${sw(o.layer)}<span class="nm">${esc(o.name)}<br><span class="xs mut">${esc(MAPD.M.vocab.layer[o.layer])} · ${esc(MAPD.M.vocab.system[o.system])}</span></span><span class="id">${esc(o.id)}</span></button>${cEdit(o)}</div>`;}
function bmPass(o){const F=BM.F;for(const k of ['tier','importance','layer','system','mark'])if(F[k]&&(o[k]||(k==='mark'?'≈':''))!==F[k])return false;
  if(F.thread&&!o.threads.includes(F.thread))return false;const q=BM.q.trim().toLowerCase();
  if(q){const t=(o.id+' '+o.name+' '+o.def_ours+' '+(o.misconception||'')+' '+(o.an||[]).join(' ')+' '+o.terms.map(t=>MAPD.M.terms[t]?.term).join(' ')).toLowerCase();if(!q.split(/\s+/).every(w=>t.includes(w)))return false;}
  return true;}
/* MBL 4: "Filtered: Tier A · Heart ✕" above the list while a filter or a search is on */
function bmFiltLine(){const F=BM.F,L=Object.keys(F).filter(k=>F[k]).map(k=>bmLab(k,F[k]));const q=BM.q.trim();if(q)L.push('“'+q+'”');if(!L.length)return '';
  return `<div class="bm-fl row"><span class="sm"><b>${esc(STR.gn.filtered)}</b> ${esc(L.join(' · '))}</span><button type="button" class="btn sm" data-act="clearf" aria-label="${esc(STR.clearFilters)}">✕ <span aria-hidden="true">${esc(STR.gn.clear)}</span></button></div>`;}
const bmFiltered=()=>Object.values(BM.F).some(Boolean)||!!BM.q.trim();

SCREENS.map=SCREENS.concept=SCREENS.x=function(v){
  if(!MAPD.M){v.innerHTML=MAPD.err?`<div class="card"><b>${esc(STR.loadFail)}</b><p class="mut">${esc(MAPD.err)}</p></div>`:`<p class="empty">…</p>`;
    ROUTE.crumbs=[{label:STR.mapTitle}];if(!MAPD.err)mapLoad().then(()=>{if(['map','concept','x'].includes(ROUTE.name))render();});return;}
  if(ROUTE.name==='map'&&!ROUTE.ch)return mvHome(v);   // K5 (D-114): the home is the Mosaic / River / Bloom (src/js/22-mapviews.js)
  const r=ROUTE,M=MAPD.M,o=r.name==='concept'?MAPD.byId[r.id]:null,ch=r.ch&&M.chapters.find(c=>c.id===r.ch);
  const focus=r.name==='concept'?'concept':(r.name==='x'||ch)?'mid':'tree';
  r.crumbs=[{label:STR.mapTitle,hash:'map'}];if(ch)r.crumbs.push({label:ch.id+' '+ch.title,hash:'map='+ch.id});
  if(r.name==='x')r.crumbs.push({label:STR.crosstab,hash:hashOf(r)});if(o)r.crumbs.push({label:o.name,hash:hashOf(r)});
  if(o)stTouch(o.id);
  v.innerHTML=`<div class="bm" data-focus="${focus}">${dTreePane()}<section class="p-tree t-only" aria-label="${esc(STR.tree)}"><div class="pane">${bmTree(ch)}</div></section>
    ${ch?`<section class="d-only dp dk-canvas" data-pane="canvas" data-key="${esc(ch.id)}" aria-label="${esc(ch.id+' '+ch.title)}">${dChapter(ch,o)}</section>`:''}
    <section class="p-mid${ch?' t-only':' dp'}"${ch?'':' data-pane="canvas" data-key="'+esc(r.raw)+'"'} aria-label="${esc(r.name==='x'?STR.crosstab:STR.chapterView)}"><div class="pane">${r.name==='x'?bmXt(r):ch?bmChapter(ch,o):''}</div></section>
    <section class="p-con dp" data-pane="inspector" data-key="${esc(r.raw)}" aria-label="${esc(STR.conceptPane)}"><div class="pane">${o?bmConcept(o):r.id?`<p class="empty">${esc(STR.noConcept(r.id))}</p>`:`<p class="empty t-only">${esc(STR.pickConcept)}</p><div class="d-only">${ch?dChap(ch.id):dBook()}</div>`}</div></section>
    ${bmFiltDialog()}</div>`;
  bmWire(v);dNeed(ch&&ch.id);bmTreeSee();
  if(focus==='concept'&&DEV.cls!=='dev-d')scrollTo(0,0);
  if(r.sec&&ch)requestAnimationFrame(()=>{const h=$v('#sec-'+CSS.escape(r.sec)+',[data-sec="'+r.sec+'"]');if(h)h.scrollIntoView({block:'start'});});   // SR1: a book cite lands on its section
};
/* the whole screen's Filters sheet (tier, importance, layer, system, thread, confidence — design-plan §4.3), U3 (D-087, P4).
   Rendered once as a sibling of the three panes (SCREENS.map), never rebuilt by a filter/search/view change, so it stays open across them. */
function bmFiltDialog(){const V=MAPD.M.vocab;
  const opts={tier:['A','B','C','D'],importance:V.importance,layer:Object.keys(V.layer),system:Object.keys(V.system),thread:Object.keys(V.threads),mark:['✔✔','✔','⚑','✚','≈']};
  return `<dialog id="bmFiltSh" class="sheet" aria-labelledby="bmFiltT"><div class="grip" aria-hidden="true"><span></span></div><h2 id="bmFiltT">${esc(STR.filters)}</h2>
   <div class="sheet-grid">${Object.entries(opts).map(([k,vs])=>`<label class="res-f" for="f-${k}"><span class="xs">${esc(BM_DIMS[k]?BM_DIMS[k].label:k)}</span><select id="f-${k}" data-f="${k}"><option value="">${esc(STR.all)}</option>${vs.map(x=>`<option value="${esc(x)}"${BM.F[k]===x?' selected':''}>${esc(bmLab(k,x))}</option>`).join('')}</select></label>`).join('')}</div>
   ${ROUTE.name==='map'&&!ROUTE.ch&&!ROUTE.v?`<div class="dx-only"><p class="xs" id="mvColF">${esc(STR.mv.colBy)}</p><div class="seg" role="group" aria-labelledby="mvColF">${['mastery','due','layer'].map(k=>`<button type="button" data-mvcol="${k}" aria-pressed="${MV.col===k}">${esc(STR.mv.col[k])}</button>`).join('')}</div></div>`:''}
   <div class="row"><button type="button" class="btn" data-act="clearf">${esc(STR.clearFilters)}</button><span class="sp"></span><button type="button" class="btn pri" data-act="filtclose">${esc(STR.close)}</button></div></dialog>`;}
function bmSearchBar(){return `<label class="sr" for="bmq">${esc(STR.searchLabel)}</label><input id="bmq" class="bm-search" type="search" placeholder="${esc(STR.searchPh)}" value="${esc(BM.q)}" autocomplete="off">`;}
function bmFiltBtn(nF){return `<button type="button" class="btn${nF?' pri':''}" data-act="filtopen" aria-haspopup="dialog">${esc(STR.filters)}${nF?' ('+nF+')':''}</button>`;}
/* U3 (D-087, P5): the "Unlocks most" snap row + the crosstab rows — now in the Mosaic's detail when nothing is picked (K5, D-114) */
function bmUnlockSnap(){const top=[...MAPD.C].sort((a,b)=>b.unlock_n-a.unlock_n).slice(0,10);
  return `<section class="card td-nextup"><h2>${esc(STR.unlocks)}</h2><div class="snap">${top.map(o=>`<button type="button" class="nu-card" data-go="concept=${esc(o.id)}">${sw(o.layer)}<span class="nm">${esc(o.name)}</span><span class="id">${esc(o.id)} · ${esc(STR.bmUnlock(o.unlock_n))}</span></button>`).join('')}</div></section>`;}
function bmCrosstabRows(){const pairs=[['layer','day'],['system','chapter'],['tier','chapter'],['mark','chapter'],['cs','layer']],shown=pairs.slice(0,2),rest=pairs.slice(2);
  const row=([x,y])=>`<button type="button" class="lrow" data-go="x=${x}&y=${y}"><span class="nm">${esc(BM_DIMS[x].label)} × ${esc(BM_DIMS[y].label)}</span>${icon('fwd',18)}</button>`;
  return `<section class="card"><h2 class="sm mut">${esc(STR.crosstab)}</h2>${shown.map(row).join('')}
    ${rest.length?`<details class="xt-more"><summary class="sm">${esc(STR.xtMore(rest.length))}</summary>${rest.map(row).join('')}</details>`:''}</section>`;}
function bmTree(cur){const L=MAPD.C.filter(bmPass),nF=Object.values(BM.F).filter(Boolean).length;
  if(bmFiltered())return bmSearchBar()+`<div class="row" style="margin:8px 0">${bmFiltBtn(nF)}<span class="sp"></span><p class="sm mut" aria-live="polite">${esc(STR.shown(L.length,MAPD.C.length))}</p></div>`+bmFiltLine()
    +(L.length?L.slice(0,200).map(x=>crow(x,ROUTE.id===x.id)).join(''):`<p class="empty">—</p>`);
  const M=MAPD.M;let part=-1,h=bmSearchBar()+`<div class="row" style="margin:8px 0">${bmFiltBtn(nF)}</div><div class="tree">`;
  for(const c of M.chapters){const n=L.filter(x=>x.ch===c.id).length;if(c.part!==part){part=c.part;h+=`<div class="partlbl">${esc(STR.parts[part]||'')}</div>`;}
    h+=`<div class="row bm-ch"><button type="button" class="lrow" data-go="map=${esc(c.id)}"${cur&&cur.id===c.id?' aria-current="true"':''}><span class="nm">${esc(c.title)}<br><span class="xs mut">${esc(c.id)} · ${n} ${esc(STR.concepts)}</span></span></button>${editBtn('chapter',c.id,'tools/map/concepts.txt (sections of '+c.id+')')}</div>`;}
  return h+'</div>';}
function bmChapter(ch,cur){const M=MAPD.M,V=M.vocab,secs=M.sections.filter(s=>s.ch===ch.id),L=MAPD.C.filter(o=>o.ch===ch.id);
  const done=L.filter(o=>o.x1).length,mix=Object.keys(V.layer).filter(l=>l!=='none'&&L.some(o=>o.layer===l));   // no swatch for "No layer" concepts — a pattern would carry no information
  let h=`<div class="row"><h1 style="flex:1;margin:0">${esc(ch.id)} ${esc(ch.title)}</h1>${editBtn('chapter',ch.id,'tools/map/concepts.txt (sections of '+ch.id+')')}</div>
    <p class="sm mut">${L.length} ${esc(STR.concepts)}${ch.pages?` · ${pages(ch.pages)} (${esc(STR.locator)})`:''}</p>
    <div class="bm-bar" role="img" aria-label="${esc(STR.bmResearched(done,L.length))}"><span style="width:${L.length?done/L.length*100:0}%"></span></div>
    <p class="xs mut">${esc(STR.bmResearched(done,L.length))}</p>
    ${mix.length?`<div class="bm-mix" role="img" aria-label="${esc(mix.map(l=>V.layer[l]+' '+L.filter(o=>o.layer===l).length).join(', '))}">${mix.map(l=>`<span class="L-${esc(l)}" style="width:${L.filter(o=>o.layer===l).length/L.length*100}%"></span>`).join('')}</div>
    <ul class="bm-mix-key">${mix.map(l=>`<li>${sw(l)} ${esc(V.layer[l])} <b>${L.filter(o=>o.layer===l).length}</b></li>`).join('')}</ul>`:''}`;
  for(const s of secs){const ss=L.filter(o=>o.sec===s.id),hit=ROUTE.sec===s.id;if(!ss.length&&!hit)continue;   // SR1: a book cite's section shows even with no concepts yet
    h+=`<h3 id="sec-${esc(s.id)}" class="bm-sec${hit?' hit':''}"${hit?' data-focus-first':''} style="margin-top:14px">${esc(s.id)} ${esc(s.title)} <span class="xs mut">${s.pages?'· '+pages(s.pages):''}${s.boxes&&s.boxes.length?' · '+s.boxes.map(b=>b==='clinical'?'CC':'MR').join(' '):''}</span></h3>${ss.length?ss.map(o=>crow(o,cur&&cur.id===o.id)).join(''):`<p class="xs mut">${esc(STR.src.secEmpty)}</p>`}`;}
  return h;}
function bmXt(r){const L=MAPD.C.filter(bmPass),xo=bmOrder(r.x),yo=bmOrder(r.y),m={};
  if(!BM_DIMS[r.x]||!BM_DIMS[r.y])return `<p class="empty">${esc(STR.badXt)}</p>`;
  for(const o of L)for(const a of BM_DIMS[r.x].vals(o))for(const b of BM_DIMS[r.y].vals(o))(m[a+'|'+b]??=[]).push(o.id);
  const xs=xo.filter(x=>yo.some(y=>m[x+'|'+y])),ys=yo.filter(y=>xs.some(x=>m[x+'|'+y])),mx=Math.max(1,...Object.values(m).map(a=>a.length));
  const sel=(id,c)=>`<select id="${id}" data-xt="${id}">${Object.keys(BM_DIMS).map(d=>`<option value="${d}"${d===c?' selected':''}>${esc(BM_DIMS[d].label)}</option>`).join('')}</select>`;
  let h=`<h1>${esc(STR.crosstab)}</h1><div class="row"><label class="sm">${esc(STR.rows)} ${sel('xtx',r.x)}</label><label class="sm">${esc(STR.cols)} ${sel('xty',r.y)}</label>
    <button type="button" class="btn" data-go="x=${esc(r.y)}&y=${esc(r.x)}">⇄ ${esc(STR.swap)}</button></div><p class="xs mut">${esc(STR.cellHint)}</p>
    <div class="xt-wrap"><table class="xt"><caption class="sr">${esc(BM_DIMS[r.x].label)} by ${esc(BM_DIMS[r.y].label)}</caption><thead><tr><th class="rh" scope="col">${esc(BM_DIMS[r.x].label)} ╲<br>${esc(BM_DIMS[r.y].label)}</th>${ys.map(y=>`<th scope="col" title="${esc(bmLab(r.y,y))}">${esc(bmShort(r.y,y))}</th>`).join('')}</tr></thead><tbody>`;
  for(const x of xs){h+=`<tr><th class="rh" scope="row" title="${esc(bmLab(r.x,x))}">${r.x==='layer'?sw(x)+' ':''}${esc(bmLab(r.x,x))}</th>`;
    for(const y of ys){const n=(m[x+'|'+y]||[]).length,lv=n?Math.min(4,1+Math.floor(3*n/mx)):0;
      h+=`<td><button type="button" class="h${lv}" data-go="x=${esc(r.x)}&y=${esc(r.y)}&cell=${encodeURIComponent(x+'|'+y)}" aria-label="${esc(bmLab(r.x,x))}, ${esc(bmLab(r.y,y))}: ${n}">${n||'·'}</button></td>`;}h+='</tr>';}
  h+='</tbody></table></div>';
  if(r.cell&&m[r.cell]){const[a,b]=r.cell.split('|');h+=`<div style="margin-top:12px"><b>${esc(bmLab(r.x,a))} × ${esc(bmLab(r.y,b))}</b> · ${m[r.cell].length}${m[r.cell].map(i=>crow(MAPD.byId[i])).join('')}</div>`;}
  return h;}
function bmConcept(o){const M=MAPD.M,V=M.vocab,sec=M.sections.find(s=>s.id===o.sec),ch=M.chapters.find(c=>c.id===o.ch);
  const lk=ids=>ids&&ids.length?`<div class="links">${ids.filter(i=>MAPD.byId[i]).map(i=>`<button type="button" class="lk" data-go="concept=${esc(i)}">${esc(i)} ${esc(MAPD.byId[i].name)}</button>`).join('')}</div>`:STR.none;
  const cs=o.cs?`CS${pad2(o.cs[0])}${o.cs[1]!==o.cs[0]?'–'+pad2(o.cs[1]):''} · ${STR.cited}`:o.cs_approx?`≈ CS${pad2(o.cs_approx[0])}${o.cs_approx[1]!==o.cs_approx[0]?'–'+pad2(o.cs_approx[1]):''} · ${STR.approx}`:STR.none;
  const mark=o.mark||'≈';
  return `<article class="cp" aria-labelledby="cpT"><div class="row"><span class="mono mut">${esc(o.id)}</span>${cEdit(o)}<span class="sp"></span><button type="button" class="btn ghost icon cp-x" data-act="closestack" aria-label="${esc(STR.closePanel)}" title="${esc(STR.closePanel)}">${icon('close',20)}</button></div>
   <h1 id="cpT" tabindex="-1">${esc(o.name)}</h1>
   <div class="meta">${badges(o)}<span class="badge">${sw(o.layer)} ${esc(V.layer[o.layer])}</span><span class="badge">${esc(V.system[o.system])}</span>${o.threads.map(t=>`<span class="badge" title="${esc(V.threads[t]||'')}">${esc(STR.threadShort(t,V.threads[t]))}</span>`).join('')}</div>
   <p class="def">${esc(o.def_ours)} ${mark==='≈'?`<span class="xs mut">(${esc(STR.approx)})</span>`:''}</p>
   ${o.misconception?`<div class="mis"><b>${esc(STR.mixup)}</b> “${esc(o.misconception)}” ${esc(STR.notRight)}</div>`:''}
   ${dActs(o.id)}${mvConst(o)}
   <dl><dt>${esc(STR.markT)}</dt><dd><b>${esc(mark)}</b> ${esc(STR.marks[mark]||'')}</dd>
   <dt>${esc(STR.where)}</dt><dd>${esc(o.ch)} ${esc(ch?.title)} › ${esc(o.sec)} ${esc(sec?.title)}${o.pages?` · ${pages(o.pages)} (${esc(STR.locator)})`:''}</dd>
   <dt>${esc(STR.day)}</dt><dd>${o.day?`day ${o.day[0]}${o.day[1]!==o.day[0]?'–'+o.day[1]:''}`:STR.none}</dd>
   <dt>${esc(STR.stage)}</dt><dd>${esc(cs)}</dd>
   <dt>${esc(STR.an)}</dt><dd>${o.an&&o.an.length?o.an.map(esc).join(' · '):STR.none}</dd>
   <dt>${esc(STR.needs)}</dt><dd>${lk(o.prereq)}</dd><dt>${esc(STR.unlocksT)}</dt><dd>${lk(o.unlocks)}${o.unlock_n?` <span class="xs mut">${esc(STR.inAll(o.unlock_n))}</span>`:''}</dd>
   <dt>${esc(STR.related)}</dt><dd>${lk(o.related)}</dd>
   <dt>${esc(STR.showsUp)}</dt><dd><div class="links">${Object.keys(o.recurs).filter(c=>o.recurs[c]>0).map(c=>`<button type="button" class="lk" data-go="map=${esc(c)}">${esc(c)}</button>`).join('')||STR.none}</div></dd>
   <dt>${esc(STR.terms)}</dt><dd>${o.terms.concat(o.terms_loose).map(t=>esc(M.terms[t]?.term)).filter(Boolean).join(' · ')||STR.none}</dd>
   <dt>${esc(STR.cardEp)}</dt><dd>${esc(STR.planned)}</dd>
   ${scenesFor(o.id).length?`<dt>${esc(STR.nav.scene)}</dt><dd><div class="links">${scenesFor(o.id).map(s=>`<button type="button" class="lk" data-go="scene=${esc(s.id)}">${esc(STR.vw.open)} · ${esc(s.title)}</button>`).join('')}</div></dd>`:''}</dl></article>`;}
/* MBL 6: tablet landscape shows the chapter list beside the chapter: scroll the list (never the page) to the open one */
function bmTreeSee(){if(DEV.cls!=='dev-tl')return;const p=$('.p-tree .pane'),c=p&&$('[aria-current="true"]',p);if(!c||!shown(c))return;
  const r=c.getBoundingClientRect(),q=p.getBoundingClientRect();if(r.top<q.top||r.bottom>q.bottom)p.scrollTop+=r.top-q.top-q.height/3;}
function bmWire(v){   // only the search box needs its own listener (it is re-created with the tree)
  const q=$('#bmq',v);if(q)q.addEventListener('input',()=>{BM.q=q.value;const pos=q.selectionStart;bmRefreshTree();const n=$('#bmq');if(n){n.focus();try{n.setSelectionRange(pos,pos);}catch(_){}}});
}
/* one delegated listener each, added once (renders never stack listeners). Filter/search/view changes repaint the tree (+ the
   crosstab table, if open) rather than calling render() — render() would rebuild #bmFiltSh too and close it mid-use (U3, D-087). */
document.addEventListener('change',e=>{if(!e.target.closest('.bm'))return;const f=e.target.dataset.f;if(f){BM.F[f]=e.target.value||undefined;bmRefreshTree();return;}
  const x=e.target.dataset.xt;if(x){const r={...ROUTE,cell:null};if(x==='xtx')r.x=e.target.value;else r.y=e.target.value;go(r);}});
document.addEventListener('click',e=>{
  if(e.target.closest('.bm [data-act=clearf]')){BM.F={};BM.q='';const q=$('#bmq');if(q)q.value='';$$('#bmFiltSh select[data-f]').forEach(s=>s.value='');bmRefreshTree();const f=$v('[data-act=filtopen]');if(f&&(!document.activeElement||document.activeElement===document.body))f.focus({preventScroll:true});return;}
  if(e.target.closest('.bm [data-act=filtopen],#cmd [data-act=filtopen]')){$('#bmFiltSh')?.showModal();return;}
  if(e.target.closest('.bm [data-act=filtclose]')){$('#bmFiltSh')?.close();return;}
  if(e.target.closest('.bm [data-act=closestack]'))closeStack('concept');});   // U2, D-084 (3): ✕ closes the whole concept stack
document.addEventListener('click',e=>{if(e.target.id!=='bmFiltSh')return;const r=e.target.getBoundingClientRect();   // only a tap on the backdrop (outside the sheet) closes it
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)e.target.close();});
function bmRefreshTree(){cmdPaint();const mb=$('.bm-v .mv-body');if(mb){mb.innerHTML=mvBody();const fb=$('.bm-v [data-act=filtopen]');if(fb)fb.outerHTML=bmFiltBtn(Object.values(BM.F).filter(Boolean).length);const dt=$('.dk-ptree');if(dt)dt.innerHTML=dTree();roveSync();return;}   // K5: the home repaints its view, never its header (the search box keeps focus)
  const t=$('.p-tree .pane');if(t){t.innerHTML=bmTree(ROUTE.ch&&MAPD.M.chapters.find(c=>c.id===ROUTE.ch));bmWire(t);}
  dMapRepaint();
  if(ROUTE.name==='x'){const m=$('.p-mid .pane');if(m)m.innerHTML=bmXt(ROUTE);}}
