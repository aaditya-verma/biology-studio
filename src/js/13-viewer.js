/* Biology Studio — 3D viewer screen: #scene (list) · #scene=<id>&day=<d> · #day=<d>. Owner docs: build/design-plan.md §2 (3D viewer row), §4.2, §7;
   docs/scene-spec.md (format). The three.js side is src/js/14-scene3d.mjs, loaded only when a scene opens (first load stays light, H8).
   Layouts by class (C13; FVC, D-168): every class = the stage with a floating dock on it (layer chips above; day slider, Play, Settings, fold handle).
   Settings opens the sheet: portrait = over the lower half (grip, drag, dismiss; the stage takes the rest) · landscape + desktop = a side panel in the visual's own column.
   Modes: explore (3D tab) · try (a card's Try it) · check (a drill: chips only for the layers its question uses, never a name that answers it; they sit in the row under the picture, so nothing covers a pin).
   Always on the stage (B2, H4): day/stage/size stamp, scale bar, axis gizmo, disclaimers. Rotating keeps day, camera, cut and tab (one engine, one canvas).
   V2 drills (card-spec §2a, D-054): scViewer(…,{inline:true, drill}) = the same stage in drill mode — labels off, no day row, stamp masked for
   `day`, numbered pins for `label`, turn buttons; SC.drill holds it (set by 18-learn.js). Context loss: a message + Restart 3D (V1 note).
   V3 trace (D-075): SC.drill.trace = the tracer id → the engine draws the marked cell; the drill keeps a day row (◀ slider ▶ Play) over the path's
   days (SC.drill.d0…d1, steps = its key days; reduced motion = key to key); the cell keeps its label; its disclaimer goes first in the notes (B2).
   LEC1a (docs/scene-spec.md §8b "In a lecture file"): SC.lec = the lecture's saved view on screen (set by 29-lecture.js, memory only, never in the address). lvNow() = it, lvLock() = day, Play, cut,
   layers and labels are held until the reveal, lvMask() = the stamp hides the day until then. Its zoom is a ceiling (scFit0), its label list only takes labels away (scOverlay).
   EDIT: words in STR.vw; settings in CONFIG.viewer; scene data in content/<book>/scenes/. */
'use strict';
if(new URLSearchParams(location.search).has('still'))document.documentElement.classList.add('still');   // tools/stills: the stage alone
const SC={idx:null,idxP:null,err:null,files:{},loaded:{},viewing:null,eng:null,engP:null,engErr:null,canvas:null,ro:null,st:{},tab:'layers',labels:true,
  playing:0,lbl:[],blocked:[],ptr:new Map(),hover:null,meas:null,ready:false,drill:null,pinFocus:-1};

/* LEC1a: the saved lecture view this stage shows, or null. Everything below asks these four; the view itself is opened, revealed and closed in 29-lecture.js */
const lvNow=()=>{const L=SC.lec;return L&&!SC.drill&&ROUTE.name==='scene'&&ROUTE.id===L.scene?L:null;},lvLock=()=>{const L=lvNow();return !!(L&&L.lock&&!L.rev);},lvMask=()=>{const L=lvNow();return !!(L&&L.mask&&!L.rev);},
  lvMute=()=>{const L=lvNow();return !!L&&(lvLock()||!L.labels.length);};   // no name by hover or tap either: a view without labels names nothing

/* ---------- data ---------- */
function scIndexLoad(){if(!SC.idxP)SC.idxP=fetch(CONFIG.viewer.scenesUrl+'index.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw new Error(r.status);return r.json();})
  .then(j=>{SC.idx=j;dlog('viewer','index',j.scenes.length);return j;}).catch(e=>{SC.err=e.message;});return SC.idxP;}
/* V5b (D-125 e): a segment-mode scene gets its organ from segments.json (patterns + legend names) before the engine sees it */
function scSegs(){if(!SC.segP)SC.segP=fetch(CONFIG.viewer.segmentsUrl,{cache:'no-cache'}).then(r=>r.ok?r.json():{organs:[]}).catch(()=>({organs:[]}));return SC.segP;}
function scFile(id){if(!SC.files[id])SC.files[id]=fetch(CONFIG.viewer.scenesUrl+encodeURIComponent(id)+'.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw new Error(STR.vw.noScene(id));return r.json();})
  .then(S=>S.mode==='segment'?scSegs().then(j=>{S._organ=(j.organs||[]).find(o=>o.id===S.organ)||null;return S;}):S).then(S=>(SC.loaded[id]=S));SC.files[id].catch(()=>{delete SC.files[id];});return SC.files[id];}
const scenesFor=cid=>SC.idx?SC.idx.scenes.filter(s=>s.cards.includes(cid)):[];
function scEngine(){if(!SC.engP)SC.engP=import(new URL(CONFIG.viewer.engine+'?v='+APP.v,document.baseURI).href);return SC.engP;}
const motionReduced=()=>{const m=state&&state.settings.motion||'system';return m==='reduce'||(m==='system'&&matchMedia('(prefers-reduced-motion: reduce)').matches);};
const fmtDay=d=>Math.abs(d-Math.round(d))<0.05?String(Math.round(d)):d.toFixed(1);

/* ---------- screens ---------- */
SCREENS.scene=function(v){
  if(!ROUTE.id){scStop();return scList(v);}
  const id=ROUTE.id,meta=SC.idx&&SC.idx.scenes.find(s=>s.id===id),S=SC.loaded[id];
  ROUTE.crumbs=[{label:STR.nav.scene,hash:'scene'},{label:S?S.title:meta?meta.title:id}];
  if(!S){v.innerHTML=`<p class="mut" role="status">${esc(STR.vw.loading)}</p>`;
    scFile(id).then(()=>{if(ROUTE.name==='scene'&&ROUTE.id===id)render();})
      .catch(e=>{if(ROUTE.name==='scene'&&ROUTE.id===id){view().innerHTML=`<div class="card"><h1>${esc(STR.vw.title)}</h1><p>${esc(e.message)}</p><button type="button" class="btn" data-go="scene">${esc(STR.vw.all)}</button></div>`;}});return;}
  if(SC.viewing&&SC.viewing!==id)scStop();SC.viewing=id;lvMount(S);
  v.innerHTML=`<div class="vw-dk">${dPane('scenes','scenes',STR.dk.scenes,dScenes(),'dl-only vw-sc')}${lvNow()?lvFrame():'<div id="vwHost"></div>'}</div>`;   // DL2 (D-140): scenes │ stage │ controls from 1920 px
  scViewer($('#vwHost'),S);gnTip();
};
SCREENS.day=function(){scIndexLoad().then(()=>{const d=+ROUTE.day,s=SC.idx&&SC.idx.scenes.find(x=>d>=x.days[0]&&d<=x.days[1]);
  go(s?{name:'scene',id:s.id,day:d}:{name:'scene'},{replace:true});});view().innerHTML=`<p class="mut" role="status">${esc(STR.vw.loading)}</p>`;ROUTE.crumbs=[{label:STR.nav.scene}];};

function scList(v){
  ROUTE.crumbs=[{label:STR.nav.scene}];
  if(!SC.idx){v.innerHTML=`<h1>${esc(STR.vw.listTitle)}</h1><p class="mut" role="status">${esc(SC.err?STR.vw.loadFail+' ('+SC.err+')':STR.vw.loading)}</p>`;if(!SC.err)scIndexLoad().then(()=>{if(ROUTE.name==='scene'&&!ROUTE.id)render();});return;}
  /* U3 (D-087, P3): compact rows — title one line, "Days N–M · k cards" mono line, chevron; the whole row opens the scene.
     Card ids moved into the scene's own About section (13-viewer.js ~line 101) — no longer repeated here. */
  v.innerHTML=`<h1>${esc(STR.vw.listTitle)}</h1><p class="mut" style="max-width:var(--measure)">${esc(STR.vw.listLead)}</p>
  <div class="vw-list" data-pane="scenes" data-rove="list">${SC.idx.scenes.map(s=>`<div class="row"><button type="button" class="lrow ln-rowc" data-ri data-go="scene=${esc(s.id)}">
    <span class="ln-rt"><span class="nm">${esc(s.title)}</span><span class="d-only sm mut">${esc(s.summary||'')}</span><span class="id">${esc(STR.vw.daysRange(s.days))} · ${esc(STR.vw.cardsN(s.cards.length))}</span></span>${icon('fwd',18)}</button>${editBtn('scene',s.id,CONFIG.viewer.scenesUrl+s.id+'.json')}</div>`).join('')}</div>${lvList()}`;
}

/* ---------- the viewer ---------- */
/* o.inline (L1 card · Try it): the same stage (stamp, scale, gizmo, labels, disclaimers — B2, H4) with a compact panel
   (title, day row, Open full 3D) inside the card; one engine + canvas still (SC.inline = the card's scene id). */
/* GAN: a whole view in the address (05-router.js camParse/camStr). scCamSt = the scene state it stands for; scCamNow = the view on screen; both pure on their inputs (91-tests).
   It is set once when its link opens (or the page reloads): turning the phone or coming Back keeps what the reader did since */
function scCamSt(S,c){const on=Object.fromEntries(S.layers.map(l=>[l.id,l.on!==false])),has=i=>Object.hasOwn(on,i);(c.hide||[]).filter(has).forEach(i=>{on[i]=false;});(c.show||[]).filter(has).forEach(i=>{on[i]=true;});
  const know=new Set((S.labels||[]).map(l=>camSlug(l.text))),ask=c.labels&&c.labels.map(camSlug),lbl=ask&&(ask.length?ask.filter(x=>know.has(x)):ask);   // unknown label texts are ignored
  return {lbl:lbl&&(lbl.length||!ask.length)?lbl:undefined,az:c.az??S.camera.azimuth_deg,el:c.el??S.camera.elevation_deg,zoom:c.zoom,zoomed:c.zoom!=null,tgt:c.at,cut:{...S.cut,...(c.cut||{})},layersOn:on,opac:Object.fromEntries(Object.entries(c.see||{}).filter(([i])=>has(i))),focus:null};}
function scCamNow(S,s,zoomed){const D=Object.fromEntries(S.layers.map(l=>[l.id,l])),off=i=>s.layersOn[i]===false,c={az:s.az,el:s.el};
  if(!scLofty(S)&&s.cut&&s.cut.axis){c.cut={on:!!s.cut.on,axis:s.cut.axis,at:s.cut.at||0};if(s.cut.slab_mm&&s.cut.axis==='x')c.cut.slab_mm=s.cut.slab_mm;}
  c.hide=S.layers.filter(l=>!l.drill&&off(l.id)).map(l=>l.id);c.show=S.layers.filter(l=>l.on===false&&!off(l.id)).map(l=>l.id);c.see=Object.fromEntries(Object.entries(s.opac||{}).filter(([i])=>D[i]));
  if(zoomed){c.zoom=s.zoom;if(s.tgt&&s.tgt.some(x=>Math.abs(x)>1e-3))c.at=s.tgt.slice();}return c;}
/* a link's angle, cut and layers belong to its own page: a card's Try it or a day-only address starts from the scene's own view (G-Eng); Back gives the reader's view of the link back */
function scCamAway(S,st){if(!st.cam)return;SC.camKeep={id:S.id,st:{...st}};for(const k of ['cam','camFit','az','el','zoom','zoomed','tgt','cut','layersOn','opac','focus','lbl'])delete st[k];SC.cur=null;}
function scCamOpen(S,st){const c=ROUTE.name==='scene'&&ROUTE.id===S.id?ROUTE.cam:null,k=c?camStr(c):'',go=HIST.fresh,K=SC.camKeep;if(ROUTE.name==='scene')HIST.fresh=false;if(!c){scCamAway(S,st);return;}if(st.cam===k&&!go)return;
  if(!go&&K&&K.id===S.id&&K.st.cam===k){Object.assign(st,K.st,{day:st.day});SC.cur=null;return;}
  if(st.cam&&st.cam!==k)SC.camKeep={id:S.id,st:{...st}};Object.assign(st,scCamSt(S,c),{cam:k,camFit:true});SC.cur=null;dlog('viewer','saved view',k);}
const scCamHash=()=>{const S=scCur();if(!S||!SC.eng)return '';const st=SC.st[S.id];return hashOf({name:'scene',id:S.id,day:st.day,cam:{...scCamNow(S,SC.eng.state(),!!st.zoomed),...(st.lbl?{labels:st.lbl}:{})}});};
function scViewer(v,S,o={}){
  const st=SC.st[S.id]||(SC.st[S.id]={});if(!o.inline&&!o.drill){if(!lvNow())scCamOpen(S,st);}else scCamAway(S,st);
  if(ROUTE.day!=null&&isFinite(+ROUTE.day))st.day=+ROUTE.day;
  if(st.day==null)st.day=S.start_day??S.days[0].day;
  const K=S.days,d0=K[0].day,d1=K[K.length-1].day,lay=S.layers;
  const tok=t=>['epi','hypo','ecto','meso','endo','crest','ctx'].includes(t)||/^s-[a-z]+-[a-z-]+$/.test(t)?'L-'+t:t==='accent'?'L-acc':'L-none';   // V5b: segment swatches L-s-<organ>-<seg>
  const swc=l=>tok(l.token)+scShade(l)+(l.ring&&S.layers.some(o=>o!==l&&o.token===l.token)?' sw-rim':'');   // V5b part 2: shade + pattern on the swatch too
  const on=id=>scOn(S,st,id);
  const lofty=scLofty(S);if(lofty&&st.cut&&st.cut.on)st.cut={...st.cut,on:false};   // V5a part 2: a loft scene already is a cross-section — the scene cut does nothing there (spec §6), so no cut controls
  const pairCut=S.cut.pair>0;const cut=st.cut||S.cut,dbg=dbgOn('viewer'),tr=scTr(),disc=scDiscs(S),R0=tr?tr.d0:d0,R1=tr?tr.d1:d1;   // V3: a trace drill scrubs its path's days
  SC.mode=o.drill?'check':o.inline?'try':'explore';SC.chips=scChips(S,o.drill||null);{const k=o.drill?o.drill.key||o.drill.type:null;if(SC.seemK!==k){SC.seemK=k;SC.seem=false;}}if(SC.mode!=='try')SC.openTry=false;   // FVC: a card's sheet starts closed again after a question
  const full=!o.inline&&!o.drill,tight=o.inline&&!o.drill&&(DEV.cls==='dev-pl'||((DEV.cls==='dev-tl'||DEV.cls==='dev-d')&&innerHeight<=CONFIG.look.low));   // tight: a card on a short wide screen — Open full 3D joins the dock, so the picture gets the foot's height
  const fullB=`<button type="button" class="btn sm" data-go="scene=${esc(S.id)}&day=${esc(fmtDay(st.day))}" id="vwFull" title="${esc(STR.ln.openFull)}">${icon('scene',18)} <span class="vf-t">${esc(STR.ln.openFull)}</span></button>`;
  const facts=S.facts.map(f=>`<li><span>${esc(f.text)}</span> <span class="xs mut">[${esc(f.cite)}]</span> <b class="mark" role="img" aria-label="${esc(STR.gn.markSay[f.mark]||'')}" title="${esc(STR.marks[f.mark]||'')}">${esc(f.mark)}</b></li>`).join('');
  const sheetHead=`<div class="vw-gripr" aria-hidden="true"><div class="vw-grip" id="vwGrip"><span></span></div></div><div class="vw-head row"><h2 class="vw-st">${esc(STR.vw.sheet)}</h2><span class="sp"></span>${full?editBtn('scene',S.id,CONFIG.viewer.scenesUrl+S.id+'.json'):''}<button type="button" class="btn icon vw-shs" data-vw="ssize" data-fk="vw-shs" aria-label="${esc(STR.vw.sheetSize(false))}" title="${esc(STR.vw.sheetSize(false))}">${icon('back',20)}</button><button type="button" class="btn icon vw-shx" data-vw="sheetx" data-fk="vw-shx" aria-label="${esc(STR.vw.sheetHide)}" title="${esc(STR.vw.sheetHide)}">${icon('close',20)}</button></div>`;
  const sheetBody=`<div class="vw-sb" id="vwSheetB">
    <div class="seg vw-tabs" role="tablist" data-rove="pick" aria-label="${esc(STR.vw.sections)}">${['layers','cut','view','about'].concat(dbg?['debug']:[]).map(t=>`<button type="button" data-vw="tab" data-t="${t}" data-ri role="tab" id="vwT-${t}" aria-controls="vwP-${t}" aria-selected="${SC.tab===t}">${esc(lofty&&t==='cut'?STR.vw.tabsLoftCut:STR.vw.tabs[t])}</button>`).join('')}</div>
    <div class="vw-sec" data-sec="layers" data-cue role="tabpanel" id="vwP-layers" aria-labelledby="vwT-layers"><h2 class="vw-h">${esc(STR.vw.heads.layers)}</h2>${scLegend(S)}
      <div class="vw-lay"><div class="vw-ops"><div class="vw-lh"><button type="button" class="btn sm vw-lrst" data-vw="lreset" data-fk="lay-lreset">${esc(STR.vw.layReset)}</button><span aria-hidden="true">${esc(STR.vw.see)}</span><span aria-hidden="true">${esc(STR.vw.show)}</span></div>
        ${lay.filter(scTissueRow).map(l=>`<div class="vw-lr" data-lr="${esc(l.id)}"><button type="button" class="vw-ln" data-vw="focus" data-l="${esc(l.id)}" data-fk="lay-focus-${esc(l.id)}" aria-pressed="false" aria-label="${esc(STR.vw.focusL(l.label))}"><span class="sw ${swc(l)}" aria-hidden="true"></span><span class="nm">${scShy(esc(l.label))}</span></button>
          ${['see','show'].map(k=>`<button type="button" class="tgl-b" data-vw="${k}" data-l="${esc(l.id)}" data-fk="lay-${k}-${esc(l.id)}" role="switch" aria-checked="false" aria-label="${esc(STR.vw[k+'L'](l.label))}"><i class="tgl" aria-hidden="true"></i></button>`).join('')}</div>`).join('')}
        <p class="xs mut vw-hint" id="vwLayHint">${esc(STR.vw.layHint)}</p></div>
      ${lay.some(l=>!l.drill&&!scTissue(l))?`<div class="vw-gds"><h3 class="vw-sub">${esc(STR.vw.guides)}</h3>${lay.filter(l=>!l.drill&&!scTissue(l)).map(l=>scSwRow('layer',l.label,on(l.id),` data-l="${esc(l.id)}"`,`<span class="sw ${swc(l)}" aria-hidden="true"></span>`)).join('')}</div>`:''}</div></div>
    <div class="vw-sec" data-sec="cut" data-cue role="tabpanel" id="vwP-cut" aria-labelledby="vwT-cut"><h2 class="vw-h">${esc(lofty?STR.vw.headsLoftCut:STR.vw.heads.cut)}</h2>
      <div class="vw-srs">${scSwRow('labels',STR.vw.labels,SC.labels)}${lofty?'':scSwRow('cut',STR.vw.cut,!!cut.on,pairCut?' aria-describedby="vwCutNote"':'')}</div>${S.parts.some(p=>p.kind==='form')?'':lofty?`<p class="sm mut vw-hint" id="vwCutNote">${esc(S.parts.some(p=>p.kind==='sac')?STR.vw.cutSac:STR.vw.cutLoft)}</p>`:pairCut?`<p class="sm mut vw-hint" id="vwCutNote">${esc(STR.vw.cutPair(S.cut.pair))}</p>`:`
      <div class="seg" role="group" aria-label="${esc(STR.vw.cutAxis)}">${['x','y'].map(a=>`<button type="button" data-vw="axis" data-a="${a}" aria-current="${cut.axis===a}">${esc(STR.vw.cutAxes[a])}</button>`).join('')}</div>
      <label class="vw-range wide"><span class="sm">${esc(STR.vw.cutAt)}</span><input type="range" id="vwCut" min="-0.9" max="0.9" step="0.05" value="${cut.at}" aria-valuetext="${esc(STR.vw.cutText(cut.axis,cut.at))}" ${cut.on?'':'disabled'}></label>`}</div>
    <div class="vw-sec" data-sec="view" data-cue role="tabpanel" id="vwP-view" aria-labelledby="vwT-view"><h2 class="vw-h">${esc(STR.vw.heads.view)}</h2><div class="vw-tg">${Object.keys(STR.vw.views).filter(k=>!(lofty&&k==='cut')).map(k=>`<button type="button" class="vw-t" data-vw="view" data-v="${k}"><span>${esc((S.orient&&!(k==='side'&&S.parts.some(p=>p.kind==='form'))&&STR.vw.viewsO[k])||STR.vw.views[k])}</span></button>`).join('')}
      <button type="button" class="vw-t" data-vw="zin" aria-label="${esc(STR.vw.zoomIn)}"><span>＋ ${esc(STR.vw.zoom)}</span></button><button type="button" class="vw-t" data-vw="zout" aria-label="${esc(STR.vw.zoomOut)}"><span>－ ${esc(STR.vw.zoom)}</span></button></div>
      <div class="row vw-days" role="group" aria-label="${esc(STR.vw.dayGroup)}">${[['dprev','back',STR.vw.dayPrev],['dnext','fwd',STR.vw.dayNext]].map(([a,ic,t])=>`<button type="button" class="vw-t" data-vw="${a}">${icon(ic,18)}<span>${esc(t)}</span></button>`).join('')}</div>
      ${o.inline?'':`<div class="row"><button type="button" class="btn sm" data-vw="camcopy" data-fk="vw-camcopy">${esc(STR.vw.camCopy)}</button></div>`}
      <p class="xs mut vw-hint">${esc(DEV.input==='in-mouse'?(lofty?STR.vw.hintMouseLoft:STR.vw.hintMouse):STR.vw.hintTouch)}</p></div>
    <div class="vw-sec" data-sec="about" data-cue role="tabpanel"${scSheetCls()?' tabindex="0"':''} id="vwP-about" aria-labelledby="vwT-about"><h2 class="vw-h">${esc(STR.vw.heads.about)}</h2><p class="sm">${esc(S.summary)}</p><ul class="vw-facts sm">${facts}</ul>
      ${S.terms&&S.terms.length?`<h3 class="sm">${esc(STR.vw.termsT)}</h3><dl class="vw-terms sm">${S.terms.map(t=>`<dt>${esc(t.term)}</dt><dd>${esc(t.text)}</dd>`).join('')}</dl>`:''}
      <h3 class="sm">${esc(STR.vw.discT)}</h3><ul class="vw-facts xs mut">${S.disclaimers.map(d=>`<li>${esc(d)}</li>`).join('')}</ul>
      <p class="xs mut">${esc(STR.vw.cardsT)} ${S.cards.map(c=>`<button type="button" class="lk" data-go="concept=${esc(c)}">${esc(c)}</button>`).join(' ')}</p>
      <p class="xs mut">${esc(STR.vw.marksKey)}</p><p class="xs mut"><span class="mono">${esc(S.id)} · v${S.version}</span></p><p class="xs mut" id="vwTech"></p></div>
    ${dbg?`<div class="vw-sec" data-sec="debug" data-cue role="tabpanel" id="vwP-debug" aria-labelledby="vwT-debug"><h2 class="vw-h">${esc(STR.vw.heads.debug)}</h2><p class="xs mut">${esc(STR.vw.measHint)}</p>
      <div class="row"><button type="button" class="btn" data-vw="measure" id="vwMeas">${esc(STR.vw.measure)}</button><button type="button" class="btn" data-vw="dbgbox">${esc(STR.vw.boxes)}</button><button type="button" class="btn" data-vw="lose">${esc(STR.vw.lose)}</button></div>
      <textarea id="vwMeasOut" readonly aria-label="${esc(STR.vw.measOut)}" rows="8"></textarea><div class="row"><button type="button" class="btn" data-vw="mcopy">${esc(STR.copy)}</button><span class="sm mut" id="vwMeasMsg" role="status"></span></div></div>`:''}</div>`;
  const dayRow=`<div class="vw-day" role="group" aria-label="${esc(STR.vw.dayGroup)}">${tr?`<span class="vw-dl xs" aria-hidden="true">${esc(STR.vw.day)}</span>`:''}
      <button type="button" class="btn icon" data-vw="dprev" aria-label="${esc(tr?STR.vw.trPrev:STR.vw.dayPrev)}" title="${esc(tr?STR.vw.trPrev:STR.vw.dayPrev)} ( [ )">${icon('back',20)}</button>
      <div class="vw-range"><label class="vw-rl"><span class="sr">${esc(STR.vw.day)}</span><input type="range" id="vwDay" min="${R0}" max="${R1}" step="0.1" value="${lvMask()?R0:st.day}"></label>
      ${tr||lvMask()?'':`<div class="vw-keys" aria-hidden="true">${K.map(k=>{const q=(k.day-d0)/((d1-d0)||1);return `<span data-d="${k.day}" style="--p:${q.toFixed(4)}">${esc(STR.vw.dayShort(k.day))}</span>`;}).join('')}</div>`}</div>
      <button type="button" class="btn icon" data-vw="dnext" aria-label="${esc(tr?STR.vw.trNext:STR.vw.dayNext)}" title="${esc(tr?STR.vw.trNext:STR.vw.dayNext)} ( ] )">${icon('fwd',20)}</button>
      <button type="button" class="btn icon" data-vw="play" id="vwPlay" aria-label="${esc(STR.vw.play)}" title="${esc(STR.vw.play)} (Space)">${icon('play',20)}</button>
    </div>`;
  $$('.vw-keys').forEach(k=>k._ro&&k._ro.disconnect());   // G-Eng: old day rows' observers go with them
  v.innerHTML=`<div class="vw${o.inline?' inl':''}${tight?' vw-tight':''}${o.drill?' drill dt-'+esc(o.drill.type):''}${!o.drill&&scOpen()?' open':''}${!o.drill&&scDockFolded()?' ctl-fold':''}" id="vw" data-id="${esc(S.id)}" data-tab="${esc(SC.tab)}">
  ${o.inline||o.drill?'':`<h1 id="cpT" class="sr" tabindex="-1">${esc(S.title)}</h1>`}<section class="vw-stage stage-dark" id="vwStage" tabindex="0"${o.inline||o.drill?'':' data-pane="stage"'} aria-label="${esc(STR.vw.stageLabel(typeof hwOn==='function'&&hwOn()?'':S.title))}" aria-describedby="${o.drill?'lnQ ':''}vwLblList">
    <div class="vw-cv" id="vwCv"></div>
    <svg class="vw-lead" id="vwLead" aria-hidden="true"></svg><div class="vw-lbls" id="vwLbls" aria-hidden="true"></div>
    <div class="vw-stamp" id="vwStamp" role="status" aria-live="polite"></div>
    <div class="vw-disc" id="vwDisc"><button type="button" class="vw-dbtn" data-vw="disc" aria-expanded="${!!SC.discOpen}" aria-controls="vwDiscL">ⓘ <span class="d-long">${esc(STR.vw.discLine(disc))}</span><span class="d-short">${esc(STR.vw.discShort(disc))}</span></button>
      <ul id="vwDiscL">${disc.map(d=>`<li>${esc(d)}</li>`).join('')}</ul></div>
    <canvas class="vw-giz" id="vwGiz" width="88" height="88" role="img" aria-label="${esc(scOrient(S)?STR.vw.gizmoO(scOrient(S)):STR.vw.gizmo)}"${S.orient==='none'?' hidden':''}></canvas>
    <div class="vw-scale" id="vwScale" aria-hidden="true"><i></i><span></span></div>
    ${o.drill?'':`<button type="button" class="vw-reset hidden" id="vwReset" data-vw="view" data-v="reset" aria-label="${esc(STR.vw.resetChip)}" title="${esc(STR.vw.resetT)}"><span aria-hidden="true">⟲</span><span class="rt" aria-hidden="true"> ${esc(STR.vw.resetChip)}</span></button>`}<p class="sr" id="vwLive" aria-live="polite"></p>
    <p class="vw-msg" id="vwMsg" role="status">${esc(STR.vw.loading3d)}</p>
    <div class="vw-lost hidden" id="vwLost" role="alert"><p>${esc(STR.vw.lost)}</p><button type="button" class="btn" data-vw="relaunch">${esc(STR.vw.relaunch)}</button></div>
    ${o.drill?'':`<div class="vw-ctl" id="vwCtl" role="group" aria-label="${esc(STR.vw.dock)}">${scChipRow(S,swc)}
      <div class="vw-bar">${dayRow}${tight?fullB:''}${gnDockBtn()}<button type="button" class="btn icon vw-set" data-vw="sheet" data-fk="vw-set" aria-expanded="${scOpen()}" aria-controls="vwSheet" aria-label="${esc(STR.vw.sheet)}" title="${esc(STR.vw.sheet)}">${icon('settings',20)}</button></div>
      <button type="button" class="vw-dfold" data-vw="dfold" data-fk="vw-dfold" aria-label="${esc(STR.vw.dockFold(scDockFolded()))}" title="${esc(STR.vw.dockFold(scDockFolded()))}">${icon('back',20)}</button></div>`}
  </section>
  <section class="vw-panel${full?' vw-sheet':''}"${full?' id="vwSheet"':''} aria-label="${esc(full?STR.vw.sheet:STR.vw.controls)}"${full?' data-pane="controls"':''} data-cue>
    ${o.drill?`<div class="vw-head row"><h3 class="vw-it">${esc(STR.vw.drillT)}</h3><span class="sp"></span>${editBtn('scene',S.id,CONFIG.viewer.scenesUrl+S.id+'.json')}</div>
      <div class="vw-one vw-chips"><div class="vw-turn row" role="group" aria-label="${esc(STR.vw.turnGroup)}">${tr?`<span class="vw-dl xs" aria-hidden="true">${esc(STR.vw.turnShort)}</span>`:''}${[['l','back'],['r','fwd'],['u','up'],['d','up']].map(([d,ic])=>`<button type="button" class="btn icon${d==='d'?' ln-dn':''}" data-vw="turn" data-d="${d}" aria-label="${esc(STR.vw.turn[d])}" title="${esc(STR.vw.turn[d])}">${icon(ic,20)}</button>`).join('')}
      <button type="button" class="btn sm" data-vw="dreset" aria-label="${esc(STR.vw.dReset)}" title="${esc(STR.vw.dReset)}"><span class="dr-i" aria-hidden="true">⟲</span><span class="dr-t">${esc(STR.vw.dReset)}</span></button></div>${scChipRow(S,swc)}</div>`   /* .vw-one: turn buttons and chips; one sideways row on a phone, so the picture keeps its height (D-168) */
    :o.inline?`<div class="vw-head row"><h3 class="vw-it" title="${esc(S.id)} · v${S.version}">${esc(S.title)}</h3><span class="sp"></span>${editBtn('scene',S.id,CONFIG.viewer.scenesUrl+S.id+'.json')}</div>`
    :sheetHead}
    ${tr?dayRow:''}
    ${o.drill?'':o.inline?`<div class="row vw-inl-act">${tight?'':fullB}<span class="xs mut">${esc(DEV.input==='in-mouse'?STR.vw.hintMouse:STR.vw.hintTouch)}</span></div>`:sheetBody}
    <p class="sr" id="vwLblList"></p>
  </section>${o.inline&&!o.drill?`<section class="vw-sheet" id="vwSheet" aria-label="${esc(STR.vw.sheet)}">${sheetHead}${sheetBody}</section>`:''}</div>`;
  scLaySync(S);if(lvNow()){lvFit();lvSync();}scDockFit();scMount(S,st);
}

/* ---------- FVC (D-168): the floating dock, its layer chips and the settings sheet ---------- */
/* pure (91-tests): the chips of this screen → [{id, text, guide, pin}]. drill = SC.drill or null.
   Explore + Try it: every layer, guides last. A Check: only the layers its question uses, and never a word or a gap that answers it:
   label = one numbered chip per pin (the names come once it is answered), and none when two pins share a layer (which pins go together would tell);
   trace = none (hiding a layer would tell where the marked cell is); day + turn = the layers it opens with, without a day in the name. */
function scChips(S,d){const L=S.layers.filter(l=>!l.drill),row=l=>({id:l.id,text:l.label,guide:!scTissue(l)});
  if(!d)return L.filter(scTissue).concat(L.filter(l=>!scTissue(l))).map(row);
  if(d.type==='trace')return [];
  if(d.type==='label'){const at=(d.pins||[]).map(p=>(S.labels.find(l=>(l.at||l.layer)===p.at)||{}).layer);
    if(!at.length||at.some(x=>!x||!L.some(l=>l.id===x))||new Set(at).size<at.length)return [];
    return at.map((id,i)=>({id,pin:d.pins[i].n,text:d.labels?L.find(l=>l.id===id).label:STR.vw.chipPin(d.pins[i].n)}));}
  const on=(d.home||{}).layersOn||{};return L.filter(l=>scTissue(l)&&on[l.id]!==false).map(l=>({...row(l),text:l.label.replace(/\s*\((?:day|week)s?\b[^)]*\)/i,'')}));}
function scChipRow(S,swc){return SC.chips.length?`<div class="vw-chips" role="group" aria-label="${esc(STR.vw.chips)}" data-rove="list">${SC.drill?`<button type="button" class="vw-chip vw-seem" data-ri data-vw="seem" data-fk="chip-seem" aria-pressed="${!!SC.seem}" title="${esc(STR.vw.chipModeHint)}"><span aria-hidden="true">◐</span>${esc(STR.vw.chipMode)}</button>`:''}${SC.chips.map(c=>{const l=S.layers.find(x=>x.id===c.id);
    return `<button type="button" class="vw-chip" data-ri data-vw="chip" data-l="${esc(c.id)}"${c.guide?' data-guide':''} data-fk="chip-${esc(c.id)}" aria-pressed="true"${c.guide?'':` aria-describedby="vwChipH" aria-keyshortcuts="S" title="${esc(STR.vw.chipHint)}"`}>${c.pin?`<i class="vw-cn" aria-hidden="true">${c.pin}</i>`:`<i class="sw ${swc(l)}" aria-hidden="true"></i>`}<span class="nm${c.pin&&!SC.drill.labels?' sr':''}">${esc(c.text)}</span><span class="sr vw-cs"></span></button>`;}).join('')}</div><span class="sr" id="vwChipH">${esc(STR.vw.chipHint)}</span>`:'';}
/* the sheet: open or closed, kept for the session (3D tab); a laptop opens with it, every other screen starts with the scene alone */
function scOpen(){const h=document.documentElement.classList;if(SC.mode==='explore'&&lvNow())return !!SC.lec.sheet&&!lvLock();return SC.mode==='try'?!!SC.openTry:SC.open==null?DEV.cls==='dev-d'&&!h.contains('big-text')&&!h.contains('d-wrap'):SC.open;}
function scDockFolded(){if(SC.dockFold==null)try{SC.dockFold=localStorage.getItem(CONFIG.keys.vwDock)==='1';}catch(_){SC.dockFold=false;}return SC.dockFold;}   // per device, never in state (A1); read once, so it also works where storage is blocked (G-Eng)
function scDockFold(on){SC.dockFold=on;try{localStorage.setItem(CONFIG.keys.vwDock,on?'1':'0');}catch(_){}
  const vw=$('#vw'),b=vw&&vw.querySelector('[data-vw=dfold]');if(!b)return;vw.classList.toggle('ctl-fold',on);const t=STR.vw.dockFold(on);b.setAttribute('aria-label',t);b.title=t;scDockFit();scRefit();}
/* where the dock leaves room: --ctl-b lifts the scale bar above it; ctl-w = free corners beside it, so the compass and the bar stay down there */
/* the day slider keeps its size (CONFIG.viewer.dock.slider): when the bar is too short the step buttons go first, then Parts and links. The bar's width comes from its column, so this never loops */
function scBarFit(){const b=$('#vwCtl .vw-bar'),d=$('#vwDay');if(!b||!d)return;const f=document.activeElement,had=b.contains(f);b.classList.remove('slim1','slim2');const no=()=>d.getClientRects().length&&d.offsetWidth<CONFIG.viewer.dock.slider;if(no())b.classList.add('slim1');if(no()&&b.querySelector('#vwFull'))b.classList.add('slim2');   // Parts and links goes only where Open full 3D is beside it: that view has the button (G-A11y)
  if(had&&!f.getClientRects().length)b.querySelector('.vw-set')?.focus({preventScroll:true});
  if(SC.barOn!==b){SC.barOn=b;if(SC.barRo)SC.barRo.disconnect();SC.barRo=new ResizeObserver(scBarFit);SC.barRo.observe(b);}}
function scDockFit(){const st=$('#vwStage'),c=$('#vwCtl');if(!st||!c)return;scBarFit();const W=st.clientWidth,w=c.offsetWidth,h=c.offsetHeight,D=CONFIG.viewer.dock,sc=$('#vwScale'),wide=(W-w)/2>=Math.max(D.corner,!sc?0:sc.classList.contains('illus')?sc.offsetWidth+20:D.bar),big=W>=D.wide;
  st.classList.toggle('ctl-w',big&&(wide||c.offsetWidth<60));const v=wide?'0px':h+D.gap+'px';if(st.style.getPropertyValue('--ctl-b')!==v)st.style.setProperty('--ctl-b',v);
  if(dbgOn('dock')){DBG.dock=`dock ${SC.mode} · ${SC.chips.length} chips · ${w}×${h} on ${W}×${st.clientHeight}${scDockFolded()?' · folded':''} · sheet ${scOpen()?'open':'closed'} · visual ${typeof lookSeen==='function'?Math.round(100*lookSeen(st)):'?'} % on screen`;}}
/* the free room changed (dock folded, sheet moved): frame the model again unless the learner moved it. Two frames: the canvas takes its new size in between */
function scRefit(){const S0=scCur(),had=!!(S0&&SC.fit&&$('#vwStage')&&SC.fit[scFitKey(S0)]);const go=late=>{const S=scCur(),st=$('#vwStage');if(!S||!SC.eng||!SC.ready||!st)return;if(late&&!had&&SC.fit&&scFitOk(S))delete SC.fit[scFitKey(S)];const r=st.getBoundingClientRect();if(r.width&&r.height)SC.eng.resize(r.width,r.height);if(scFitOk(S))scFit(S);if(SC.eng.atHome&&!SC.eng.atHome())vzKeep();scGizFit();scOverlay();};go(false);requestAnimationFrame(()=>requestAnimationFrame(()=>go(true)));}   // a size seen for the first time is measured again once its notes, chips and compass have settled
/* press and hold a chip = see-through; the same by right-click, the menu key or S (keyboard). Settings has full switches for every state. */
function scChipSee(b){const S=scCur();if(!S||!SC.eng||SC.meas||lvLock()||b.hasAttribute('data-guide'))return;const id=b.dataset.l;scLayDo(S,'see',id);const lv=scLv(S,SC.st[S.id],id);vzSay(STR.vw.chipSay(scChipName(S,id),lv==='see'));dlog('dock','hold',id,lv);}
const scChipName=(S,id)=>{const c=SC.chips.find(x=>x.id===id);return c?c.text:(S.layers.find(l=>l.id===id)||{}).label||id;};   // in a Check the chip's own words, never the layer's name
document.addEventListener('pointerdown',e=>{SC.held=null;const b=e.target.closest&&e.target.closest('[data-vw=chip]');clearTimeout(SC.holdT);SC.press=null;if(!b||e.button||e.ctrlKey)return;
  SC.press={b,x:e.clientX,y:e.clientY};SC.holdT=setTimeout(()=>{SC.press=null;SC.held=b;scChipSee(b);},CONFIG.viewer.dock.holdMs);});
document.addEventListener('pointermove',e=>{const p=SC.press;if(p&&Math.hypot(e.clientX-p.x,e.clientY-p.y)>CONFIG.viewer.dock.slip){clearTimeout(SC.holdT);SC.press=null;}},{passive:true});
['pointerup','pointercancel'].forEach(t=>document.addEventListener(t,()=>{clearTimeout(SC.holdT);SC.press=null;if(SC.held)setTimeout(()=>{SC.held=null;},400);}));
document.addEventListener('contextmenu',e=>{const b=e.target.closest&&e.target.closest('[data-vw=chip]');if(!b)return;e.preventDefault();if(!SC.press&&!SC.held)scChipSee(b);});   // touch: the hold timer does it (Android also sends this event)
document.addEventListener('wheel',e=>{const t=e.target,c=t.closest&&(t.closest('.vw-one')||t.closest('.vw-chips'));if(!c||c.scrollWidth<=c.clientWidth||Math.abs(e.deltaX)>Math.abs(e.deltaY))return;const x=c.scrollLeft;c.scrollLeft+=e.deltaY;if(c.scrollLeft!==x)e.preventDefault();},{passive:false});   // a mouse has no sideways swipe; at the row's end the page scrolls on

/* V3: the open trace drill (or null), the notes with a drawn tracer's disclaimer first (B2: the cell is drawn larger), the day steps */
const scTr=()=>SC.drill&&SC.drill.type==='trace'?SC.drill:null;
/* V6 (D-154; replaces V4's 3-step pill, D-113 (2)): a tissue layer = one row, name + two switches. Show off = Hidden; See-through off = Solid. See-through = the
   scene's own value, or CONFIG.viewer.seeThrough for a layer the scene draws solid; Solid = the scene's value if it is solid, else 1. Labels behind a layer hide
   only at Solid (the engine's occlusion cut, SC_SOLID). Kept per scene for the session (V4.q3) in SC.st[id].opac + layersOn (+ focus); drills + stills start from the scene's values. */
const SC_SOLID=0.6,scTissue=l=>['epi','hypo','ecto','meso','endo','crest','ctx'].includes(l.token)||/^s-/.test(l.token||'');   // V5b: segment tokens are tissue too
/* V5b part 2 (scene-spec §3 `orient`, §5 `shade` / `pattern`): the two named ends of a scene that shows no embryo; the swatch classes of a shaded layer */
const scOrient=S=>S&&S.orient&&typeof S.orient==='object'?S.orient:null;
const scShade=l=>(l&&l.shade?' sh-'+l.shade:'')+(l&&l.pattern?' pt-'+l.pattern:'');
/* V5b (D-125 e): segment mode's legend line — the organ's segments this scene uses, each a swatch (colour + pattern) + its name (B3: never colour alone) */
function scLegend(S){if(S.mode!=='segment'||!S._organ)return '';const used=new Set(S.layers.map(l=>l.token)),segs=(S._organ.segments||[]).filter(g=>used.has(g.token));
  return segs.length?`<div class="xs mut vw-legend" id="vwLegend"><span id="vwLegendH">${esc(STR.vw.legend)}</span> <ul aria-labelledby="vwLegendH">${segs.map(g=>`<li class="vw-lg"><span class="sw L-${esc(g.token)}" aria-hidden="true"></span>${esc(g.name)}</li>`).join('')}</ul></div>`:'';}   // G-A11y: one list item per colour, so a screen reader keeps the names apart
const scOp0=(S,id)=>{const L=S.layers.find(l=>l.id===id);return L&&L.opacity!=null?+L.opacity:1;};
const scOpNow=(S,st,id)=>st.opac&&st.opac[id]!=null?st.opac[id]:scOp0(S,id);
const scOpVal=(S,id,k)=>{const o=scOp0(S,id);return k==='see'?(o<SC_SOLID?o:CONFIG.viewer.seeThrough):(o>=SC_SOLID?o:1);};
const scOn=(S,st,id)=>st.layersOn?st.layersOn[id]!==false:(S.layers.find(l=>l.id===id)||{}).on!==false;
const scLv=(S,st,id)=>!scOn(S,st,id)?'hide':scOpNow(S,st,id)<SC_SOLID?'see':'solid';
const scShy=s=>s.replace(/([a-z]{7,})(blast|thelium)/gi,'$1&shy;$2');   // big text in a thin strip: Cytotropho-blast, never Cytotrophob/last (G-Art); EDIT: word ends that may break
const scTissueRow=l=>!l.drill&&scTissue(l);
/* a row that is one switch (Labels, Cut, a guide): the whole row is the button. EDIT: the switch itself = .tgl in app.css (--tgl-* tokens) */
const scSwRow=(act,label,on,attr='',lead='')=>`<button type="button" class="tgl-row" data-vw="${act}"${attr} data-fk="lay-${act}${/data-l="([^"]*)"/.test(attr)?'-'+RegExp.$1:''}" role="switch" aria-checked="${!!on}">${lead}<span class="nm">${esc(label)}</span><i class="tgl" aria-hidden="true"></i></button>`;
/* the next layer state after a tap (pure, appTests): st = {layersOn, opac, focus} -> {on, opac, focus}. Guides are never in it, except in a reset. */
function scLayNext(S,st,act,id){
  const T=S.layers.filter(scTissueRow),opac={...(st.opac||{})};
  if(act==='lreset')return {on:Object.fromEntries(S.layers.filter(l=>!l.drill).map(l=>[l.id,l.on!==false])),opac:{},focus:null};   // the scene's own start values, not "all Solid"
  if(act==='show')return {on:{[id]:!scOn(S,st,id)},opac,focus:null};   // opac stays while hidden, so Show brings back the last state
  if(act==='see')return {on:{[id]:true},opac:{...opac,[id]:scOpVal(S,id,scLv(S,st,id)==='see'?'solid':'see')},focus:null};
  if(st.focus&&st.focus.id===id)return {on:st.focus.on,opac:st.focus.opac,focus:null};   // the same name again = back
  const keep=st.focus||{on:Object.fromEntries(T.map(l=>[l.id,scOn(S,st,l.id)])),opac};   // from one focus to the next: "back" is still the view before the first
  return {on:Object.fromEntries(T.map(l=>[l.id,true])),opac:{...opac,...Object.fromEntries(T.map(l=>[l.id,scOpVal(S,l.id,l.id===id?'solid':'see')]))},focus:{id,on:keep.on,opac:keep.opac}};}
function scLayDo(S,act,id){const E=SC.eng,st=SC.st[S.id],was=st.focus,hid=!!id&&!scOn(S,st,id),n=scLayNext(S,st,act,id),s=E.state();
  if(act==='show')E.setLayer(id,n.on[id]);else E.setScene(S,{...s,layersOn:{...s.layersOn,...n.on},opac:n.opac});   // one rebuild for the whole list; camera, day and cut stay
  st.focus=n.focus;scSave();scLaySync(S);scOverlay();
  const nm=x=>scChipName(S,x);if(act==='lreset')vzSay(STR.vw.layResetDone);else if(act==='focus')vzSay(n.focus?STR.vw.focusOn(nm(id)):STR.vw.focusOff);
  else{const m=[was?STR.vw.focusEnd:'',act==='see'&&hid?STR.vw.seeShown(nm(id)):''].filter(Boolean).join('. ');if(m)vzSay(m);}   // only what the switch itself does not say (G-A11y)
  dlog('viewer','layers',act,id||'',scLayDbg(S),was&&!n.focus?'(focus off)':'');}
const scLayDbg=S=>{const st=SC.st[S.id]||{};return S.layers.filter(scTissueRow).map(l=>l.id+':'+scLv(S,st,l.id)).join(' ')+(st.focus?' · focus '+st.focus.id:'');};   // ?debug=viewer
/* the rows always show the saved state (changed in place, so keyboard focus stays) */
function scLaySync(S){const st=SC.st[S.id]||{},f=st.focus&&st.focus.id;
  $$('#vw [data-lr]').forEach(r=>{const id=r.dataset.lr,lv=scLv(S,st,id),set=(k,a,v)=>r.querySelector(`[data-vw=${k}]`).setAttribute(a,v);
    r.classList.toggle('off',lv==='hide');set('focus','aria-pressed',f===id);set('see','aria-checked',lv==='see');set('show','aria-checked',lv!=='hide');});
  $$('#vw [data-vw=layer]').forEach(b=>b.setAttribute('aria-checked',scOn(S,st,b.dataset.l)));
  $$('#vw [data-vw=chip]').forEach(b=>{const lv=b.hasAttribute('data-guide')?(scOn(S,st,b.dataset.l)?'solid':'hide'):scLv(S,st,b.dataset.l),x=b.querySelector('.vw-cs'),t=lv==='see'?STR.vw.chipSee:'';b.setAttribute('aria-pressed',lv!=='hide');b.classList.toggle('see',lv==='see');if(x.textContent!==t)x.textContent=t;});
  const h=$('#vwLayHint'),l=f&&S.layers.find(x=>x.id===f),x=l?STR.vw.focusHint(l.label):STR.vw.layHint;if(h&&h.textContent!==x){h.style.minHeight=h.offsetHeight+'px';h.textContent=x;}}   // keeps its height: Guides below never jump (G-Eng)
/* V4 (V4.q1): phone + tablet portrait — the settings are a sheet over the lower half; closed, the stage takes the screen's height */
const scSheetCls=()=>DEV.cls==='dev-p'||DEV.cls==='dev-tp';
/* LAT (RULES C13 "Look and act together"): the free screen between the header and the floating bar / Back dock (shared with the pinned drill, 18-learn.js) */
function lookArea(){const h=$('header.top'),hr=h&&getComputedStyle(h).position!=='static'&&h.getBoundingClientRect(),top=hr?Math.max(0,hr.top+hr.height):0;let bot=innerHeight;
  for(const el of $$('.nav,.dock')){const r=el.getBoundingClientRect(),cs=getComputedStyle(el);const t=innerHeight-(parseFloat(cs.bottom)||0)-r.height;if(cs.position==='fixed'&&cs.display!=='none'&&r.height&&t>innerHeight/2)bot=Math.min(bot,t);}return {top,bot};}
/* the viewer = one screen on phone + tablet portrait: the stage takes what the sheet leaves; the sheet (title, day row, tabs) is at most CONFIG.look.sheet of it and scrolls inside.
   vw-all: the rows above the tab's content leave it too little room (big text, a tiny window) → the whole sheet scrolls. */
function scFoldH(){const vw=$('#vw'),pn=$('#vwSheet');if(!vw||!pn)return;const set=(k,v)=>{if(v==null)vw.style.removeProperty(k);else if(vw.style.getPropertyValue(k)!==v)vw.style.setProperty(k,v);},K=CONFIG.look,inl=vw.classList.contains('inl'),open=scOpen();
  {const side=inl&&open&&!scSheetCls()&&innerHeight<=K.low&&!document.documentElement.classList.contains('d-stack');vw.classList.toggle('sh-side',side);
    if(side){const r=$('#vwStage').getBoundingClientRect(),l=Math.round(r.right+8),t=Math.round(Math.max(r.top,lookArea().top+4));set('--sheet-l',l+'px');set('--sheet-t',t+'px');set('--sheet-w',Math.min(K.sheetSide,document.documentElement.clientWidth-l-10)+'px');vw.classList.remove('vw-all');scDockFit();return;}set('--sheet-t',null);}   // a card on a short wide screen: the sheet stands beside the picture, over the text, so neither is squeezed
  if(!scSheetCls()){['--try-h','--vw-h','--sheet-max','--sheet-h','--sheet-b','--sheet-l','--sheet-w'].forEach(k=>set(k,null));vw.classList.remove('vw-all');scDockFit();$$('#vw [data-cue]').forEach(cueOne);cueSoon();return;}
  if(!inl&&typeof barShow==='function')barShow(true);   // one screen, nothing to scroll: the bar is always there (G-Eng 6)
  const a=lookArea();let box;
  const size=b=>{set('--sheet-max',Math.round(b*K.sheetMax)+'px');set('--sheet-h',Math.round(SC.sheetH==null?b*K.sheet:Math.min(b*K.sheetMax,SC.sheetH))+'px');if(inl)set('--try-h',Math.round(b-parseFloat(vw.style.getPropertyValue('--sheet-h'))-4)+'px');};
  if(inl){box=a.bot-a.top;set('--sheet-b',Math.round(innerHeight-a.bot)+'px');{const r=vw.getBoundingClientRect();set('--sheet-l',Math.round(r.left)+'px');set('--sheet-w',Math.round(r.width)+'px');}size(box);}   // Try it: a fixed sheet over the lower half of the free screen; the stage sits at the top of it
  else{const top=vw.getBoundingClientRect().top+window.scrollY;box=Math.max(K.minBox,Math.floor(a.bot-8-top));set('--vw-h',box+'px');size(box);
    const over=document.documentElement.scrollHeight-innerHeight;if(box>K.minBox&&over>0&&over<120){box=Math.max(K.minBox,box-over);set('--vw-h',box+'px');size(box);}}   // one screen: no page scroll left over
  vw.classList.remove('vw-all');const sb=$('#vwSheetB');if(open&&sb){const tb=sb.querySelector('.vw-tabs'),chrome=sb.offsetTop+(tb?tb.offsetHeight+18:0);vw.classList.toggle('vw-all',pn.offsetHeight-chrome<K.sheetBody*parseFloat(getComputedStyle(document.documentElement).fontSize)/16);}
  {const z=pn.querySelector('[data-vw=ssize]'),big=SC.sheetH!=null&&SC.sheetH>=box*K.sheetMax-1;if(z&&(z.dataset.big==='1')!==big){z.dataset.big=big?'1':'0';z.title=STR.vw.sheetSize(big);z.setAttribute('aria-label',STR.vw.sheetSize(big));}}
  scDockFit();dlog('look','viewer box',box,'sheet',open?vw.style.getPropertyValue('--sheet-h'):'closed',vw.classList.contains('vw-all')?'(whole sheet scrolls)':'');$$('#vw [data-cue]').forEach(cueOne);cueSoon();}   // the sheet's height just changed: its More cue is worked out again
function scSheet(open){const vw=$('#vw');if(SC.mode==='try')SC.openTry=open;else if(lvNow())SC.lec.sheet=open;else SC.open=open;if(!vw||!$('#vwSheet'))return;const sh=$('#vwSheet');
  if(!open&&sh.contains(document.activeElement)){const b=vw.querySelector('[data-vw=sheet]');scSheetSync();(b&&b.getClientRects().length?b:$('#vwStage')).focus({preventScroll:true});}   // a closed sheet never keeps focus (2.4.3)
  SC.sheetH=null;scSheetSync();scFoldH();if(open&&SC.mode==='try'&&scSheetCls())$('#vwStage').scrollIntoView({block:'start',behavior:'instant'});scRefit();cueSoon();setTimeout(vwKeysFit,0);dlog('dock','sheet',open?'open':'closed',SC.mode);}
/* TBF (D-113 (1), T17): the page always shows the saved state — class + button — so a turn (or any re-measure) can never bring a closed sheet back */
function scSheetSync(){const vw=$('#vw'),b=$('#vw [data-vw=sheet]');if(!vw||!b)return;const f=scOpen();vw.classList.toggle('open',f);{const ab=$('#vwP-about');if(ab){if(scSheetCls())ab.tabIndex=0;else ab.removeAttribute('tabindex');}}
  if(b.getAttribute('aria-expanded')!==String(f))b.setAttribute('aria-expanded',f);}   // one name (Settings); aria-expanded carries the state (G-A11y)
/* a hidden sheet never keeps focus: it goes to the sheet button (G-A11y, 2.4.3 — e.g. folded, rotated to landscape, focus in a pill, rotated back) */
/* the compass gives way on a short stage (big text, a small phone with the sheet open): 88 px, then 60 px, then away, whenever it would cover the stamp or the notes button (G-A11y 2) */
function scGizFit(){const g=$('#vwGiz'),st=$('#vwStage');if(!g||g.hidden||!st||SC.drill)return;
  const hits=()=>{const r=g.getBoundingClientRect();return ['#vwStamp','#vwDisc','#vwCtl .vw-bar','#vwCtl .vw-chips'].some(s=>{const e=$(s),q=e&&e.getBoundingClientRect();return q&&q.width&&r.left<q.right&&r.right>q.left&&r.top<q.bottom&&r.bottom>q.top;});};
  g.classList.remove('s','off');if(hits()){g.classList.add('s');if(hits())g.classList.add('off');}}
function scSheetFocus(){const sb=$('#vwSheet'),bt=$('#vw [data-vw=sheet]');if(!scOpen()&&sb&&bt&&sb.contains(document.activeElement)&&!document.activeElement.getClientRects().length)bt.focus({preventScroll:true});}
function scDiscs(S){const t=scTr(),p=t&&S.parts.find(x=>x.kind==='tracer'&&x.id===t.trace),D=p&&p.disclaimer?[p.disclaimer,...S.disclaimers]:S.disclaimers;return SC.drill&&SC.drill.mask||lvMask()?D.filter(x=>!/\bdays? \d/i.test(x)):D;}   // while the day is the question, a note that names a day waits until it is answered
/* one engine + one canvas for the whole session; a re-render moves the canvas into the new stage (rotate keeps everything) */
function scMount(S,st){
  const stage=$('#vwStage'),host=$('#vwCv');SC.ready=false;window.VW_READY=false;
  if(!SC.canvas){SC.canvas=document.createElement('canvas');SC.canvas.className='vw-canvas';SC.canvas.setAttribute('aria-hidden','true');scPointer(SC.canvas);}
  host.appendChild(SC.canvas);scDay(st.day,true);setTimeout(vwKeysFit,0);scFoldH();requestAnimationFrame(scFoldH);
  scEngine().then(mod=>{
    if(!$('#vwStage'))return;
    SC.mod=mod;   // stamp works even without WebGL (G-Eng)
    if(!SC.eng){const e=mod.createViewer(SC.canvas,()=>$('#vwStage'),{dprCap:CONFIG.viewer.dprCap,still:document.documentElement.classList.contains('still'),
        onLost:()=>{dlog('viewer','context lost');clearTimeout(SC.lostT);SC.lostT=setTimeout(()=>{if(SC.eng&&SC.eng.lost())$('#vwLost')?.classList.remove('hidden');},CONFIG.viewer.lostMs);},   // Android may restore on its own: wait a moment
        onRestored:()=>{dlog('viewer','context restored');clearTimeout(SC.lostT);$('#vwLost')?.classList.add('hidden');scOverlay();}});
      if(!e.ok){SC.engErr=e.err||'WebGL';setTimeout(()=>{if(typeof hwNoGl==='function')hwNoGl();},0);throw new Error(SC.engErr);}SC.eng=e;}
    const E=SC.eng;E.onFrame(scOverlay);E.setPan(SC.drill?0:scStart(S).pan);E.setShift(SC.drill?(SC.drill.shift??(SC.drill.type==='label'?CONFIG.viewer.drillShift:0)):scShift0(S));   // drills: the subject sits below the stamp + notes plate (G-Art); phone: the scene's start framing (L1F)
    const trace=scTr()?scTr().trace:null;   // V3: the marked cell only in its trace drill (never Try it)
    if(SC.cur!==S.id){E.setScene(S,{day:st.day,layersOn:st.layersOn,opac:st.opac,cut:st.cut,az:st.az,el:st.el,zoom:st.zoom??scStart(S).zoom,tgt:st.tgt,trace});SC.cur=S.id;}else{E.setTokens();if((E.state().trace||null)!==trace){E.setTrace(trace);dlog('viewer','trace',trace||'off');}if(Math.abs(E.state().day-st.day)>1e-6)E.setDay(st.day);}
    if(dbgOn('viewer')&&S.debug!==true)E.setDebug(!!SC.dbgBoxes);
    SC.dragging=false;gnRoom();if(SC.ro)SC.ro.disconnect();SC.ro=new ResizeObserver(()=>{const r=host.getBoundingClientRect();E.resize(r.width,r.height);scDockFit();scGizFit();if(SC.dragging)return;if(SC.ready&&scFitOk(S))scFit(S);if(SC.ready&&r.width&&r.height&&E.atHome&&!E.atHome())vzKeep();if(SC.ready&&r.width&&r.height){E.sync();scOverlay();}});SC.ro.observe(host);   // CPA: the labels move in the same step as the model (the next drawn frame can be late on a slow device: labels stood on the model and the scale bar) · rotate / resize: a new stage size refits (G-Eng r1 #1); a moved view is clamped again (VPZ G-Eng #1)
    const r=host.getBoundingClientRect();E.resize(r.width,r.height);
    const opened=SC.mountNav!==HIST.seq;SC.mountNav=HIST.seq;   // V5LF: the first mount after a route change is an open; a re-render (theme, OS dark mode, settings, measure) is not
    if(opened&&SC.fit)Object.keys(SC.fit).forEach(k=>{if(k.startsWith(S.id)&&Math.abs(SC.fit[k].day-E.state().day)>1e-6)delete SC.fit[k];});   // LAT: the stage settles a frame after the open (the sheet is measured), so another day's framing must not come back at that size
    if(scFitOk(S))scFit(S,opened);   // U3b: a fresh start view frames the model (≥ 50 % of the stage's width or height, every class); stills keep the scene's own camera (C11 compares geometry, not framing)
    $('#vwMsg').classList.add('hidden');const tech=$('#vwTech');if(tech)tech.textContent=STR.vw.tech(mod.REVISION,E.gpu());   // the inline viewer (L1) has no About tab
    scLabelsDom(S);SC.ready=true;if(document.fonts&&document.fonts.status!=='loaded')document.fonts.ready.then(()=>{if(SC.ready)scOverlay();});   // L1F (G-Art): labels measured before the web font loads would grow afterwards — place them again
    scDay(SC.st[S.id].day,true);scGizFit();cueSoon();setTimeout(vwKeysFit,0);requestAnimationFrame(()=>requestAnimationFrame(()=>{if(SC.drill&&SC.drill.frame)scFrameDrill();else if(!SC.drill&&SC.st[S.id].cam&&SC.st[S.id].zoomed)vzKeep();else if(opened&&scFitOk(S)&&SC.eng&&(!SC.eng.atHome||SC.eng.atHome())){scDockFit();scGizFit();if(SC.fit)delete SC.fit[scFitKey(S)];scFit(S);}   /* FVC (G-Art): the stamp was still empty at the first measure; the model ran off a phone's sides */scOverlay();requestAnimationFrame(()=>{scOverlay();window.VW_READY=true;});}));
  }).catch(e=>{console.error(e);scDay(SC.st[S.id].day,true);const m=$('#vwMsg');if(m){m.textContent=STR.vw.noGL+' ('+e.message+')';m.classList.remove('hidden');}});
}
/* U3b: start framing on every class. At the scene's start view the model (engine outline) spans at least CONFIG.viewer.fit.min of the stage's
   width or height: zoom in (never out) about the stage centre, keeping the model inside the stage, below the stamp + notes line as drawn and
   F.bottom px off the bottom edge (the gizmo + scale bar sit in the corners). Kept per scene + class + stage size in SC.fit; the learner's own zoom always wins (st.zoom); Reset view returns to it. */
/* the learner's own zoom (pinch, wheel, ＋/− buttons and keys) sets st.zoomed — only that stops the fit; a tap, orbit or layer toggle does not (G-Eng r1 #1). Reset view clears it.
   The fit is measured at the day first shown and kept while the day scrubs (a zoom jump on every day would move the model under the learner's finger).
   V5LF: an open at another day (a link or address to day 28 after day 20 was framed) measures again at that day — `fresh` = the first scMount after an
   route change (HIST.seq, counted in routeChanged: links, replace-go, Back/Forward); the kept fit remembers its day. A re-render after a scrub
   (theme, dark mode, settings) keeps the zoom. Cold load: no fit yet, so it measures anyway.
   A rotate or a new text size is a new stage size → a new key, measured at the day shown (as before V5LF). */
const scFitOk=S=>!SC.drill&&!(SC.st[S.id]&&SC.st[S.id].zoomed)&&!document.documentElement.classList.contains('still');
const scZoomed=()=>{const S=scCur();if(S&&SC.st[S.id])SC.st[S.id].zoomed=true;};
const scInl=()=>{const v=$('#vw');return !!v&&v.classList.contains('inl')&&!v.classList.contains('drill');};
const scCamF=S=>{const s=SC.st[S.id];return !SC.drill&&s&&s.cam&&s.camFit?s:null;};   // GAN: a saved view without a zoom is fitted at its own angle and cut, until Reset view
/* a cut that moves the model off the middle (not a somite-pair cut, which stays centred): it is fitted with that cut (G-Eng r5) */
const scCutOff=S=>{const c=SC.eng&&!SC.drill&&SC.eng.state().cut;return c&&c.on&&!scPairOn(S)&&!(S.cut.on&&S.cut.axis===c.axis&&S.cut.at===c.at)?c:null;};   // a cut the scene itself starts with keeps the scene's own framing
const scFitKey=S=>{const st=$('#vwStage'),cf=scCamF(S),co=scCutOff(S);return S.id+(cf?cf.cam:co?'+c'+co.axis+co.at+','+(co.slab_mm||0):'')+(scPairOn(S)?'+cut':'')+(scInl()?'+try':'')+(scDockFolded()?'+fold':'')+'|'+DEV.cls+'|'+(st?Math.round(st.clientWidth)+'x'+Math.round(st.clientHeight):'')+'|'+getComputedStyle(document.documentElement).fontSize;};   // + text size: the notes plate wraps more at 200 %   // per stage size: the full viewer and a card's Try it differ, rotate refits
const scFitOf=S=>(SC.fit&&SC.fit[scFitKey(S)])||(scCutOff(S)&&SC.fitNow&&SC.fitNow.id===S.id?SC.fitNow:null);   // a cut just made by hand: the framing on screen is still the start one, so no Reset chip
function scZoom0(S){const f=scFitOf(S);return f?f.zoom:scStart(S).zoom;}
function scShift0(S){const f=scFitOf(S);return f?f.shift:scStart(S).shift;}
function scFit(S,fresh){const E=SC.eng;const t0=E&&E.setTarget?E.state().tgt:null;if(t0)E.setTarget(null);try{scFit0(S,fresh);}finally{if(t0)E.setTarget(t0);}}   // VPZ: the start framing is measured about the scene origin, whatever the learner moved
function scFit0(S,fresh){const E=SC.eng,stage=$('#vwStage');if(!E||!E.outline||!stage)return;const key=scFitKey(S),F=CONFIG.viewer.fit,fit=SC.fit||(SC.fit={});{const ks=Object.keys(fit);if(ks.length>40)delete fit[ks[0]];}
  if(fit[key]&&!(fresh&&Math.abs(fit[key].day-E.state().day)>1e-6)){E.setShift(fit[key].shift);E.view(null,null,fit[key].zoom);SC.fitNow={id:S.id,...fit[key]};if(SC.lec&&fit[key].endAt)SC.lec.endAt=fit[key].endAt;return;}
  {const r=stage.getBoundingClientRect(),q=E.size&&E.size();if(q&&r.width&&r.height&&(Math.abs(q[0]-r.width)>0.5||Math.abs(q[1]-r.height)>0.5)){dlog('viewer','late size',q.join('x'),'→',r.width+'x'+r.height);E.resize(r.width,r.height);}}   // a header or dock that wrapped just now: the canvas takes the new size before it is measured, else the framing of the old size is kept under the new key (CI: 1180x820 at 150 %)
  const W=stage.clientWidth,H=stage.clientHeight,cf=scCamF(S),lv=cf?lvNow():null,pc=lv?lv.cam:cf&&ROUTE.cam&&ROUTE.cam.az!=null?ROUTE.cam:null,c=pc?{azimuth_deg:pc.az,elevation_deg:pc.el}:scHome(S),ss=scStart(S),was=E.state(),z0=ss.zoom,s0=ss.shift,box=()=>{const P=E.outline();if(!P||P.length<3)return null;const xs=P.map(p=>p.x),ys=P.map(p=>p.y);return {l:Math.min(...xs),r:Math.max(...xs),t:Math.min(...ys),b:Math.max(...ys)};};
  E.view(c.azimuth_deg,c.elevation_deg,z0);E.setShift(s0);   // measure at the scene's own start view, whatever the learner turned it to
  const b=box();if(!b||!W||!H){E.view(was.az,was.el,was.zoom);E.setShift(scShift0(S));return;}const fw=(b.r-b.l)/W,fh=(b.b-b.t)/H,goal=F.min*1.1;   // aim at 55 %: the audit's 50 % is a floor, not a target (sub-pixel borders)
  const sr=stage.getBoundingClientRect(),cor=['#vwGiz','#vwScale','#vwCtl .vw-bar','#vwCtl .vw-chips'].map(s=>$(s)).filter(el=>el&&el.offsetParent!==null).map(el=>el.getBoundingClientRect()).map(r=>({t:r.top-sr.top,b:r.bottom-sr.top})),low=r=>(r.t+r.b)/2>H/2,bot=Math.min(H-F.bottom,...cor.filter(low).map(r=>r.t-6));let top=Math.max(F.top,...cor.filter(r=>!low(r)).map(r=>r.b+6),...['#vwStamp','#vwDisc'].map(s=>$(s)).filter(el=>el&&el.offsetParent!==null).map(el=>el.getBoundingClientRect().bottom-sr.top+6));   // G-Art r1: the corner gizmo + scale bar bound the band too (the orientation cue is never under the model)   // the free band: below the stamp + notes line as drawn (gizmo + scale bar sit in the bottom corners)
  if(S.parts.some(p=>p.kind==='form')){const sp=$('#vwStamp'),dc=$('#vwDisc');if(sp&&dc&&dc.offsetParent!==null){const cs=getComputedStyle(sp),px=k=>parseFloat(cs[k])||0;top=Math.max(top,px('top')+px('paddingTop')+px('paddingBottom')+(S.days.some(q=>q.clock==='LMP')?2:1)*(px('lineHeight')||px('fontSize')*1.4)+6+dc.offsetHeight+6);}}   // V5e: on open the stamp is still empty, and birth adds a second line: the notes plate's lowest place counts, so it never covers the head
  const m=Math.max(fw,fh),kIn=Math.max(1,Math.min(goal/m,F.maxW/fw,F.maxH/fh,(W-16)/(b.r-b.l))),k=Math.max(Math.min(kIn,(bot-top)/(b.b-b.t)),cf?0:F.min*1.02/m);   // a saved view shows all of its model, even under the 50 % floor (200 % text on a phone)
  const kL=lv?Math.min(lv.zoom/z0,(W-16)/(b.r-b.l),Math.max(40,bot-top)/(b.b-b.t)):0;   // LEC1a: a lecture's zoom is a ceiling; lvFill below finds the largest zoom up to it that shows the whole model
  let z=Math.min(F.maxZoom,z0*(lv?kL:k));   // zoom in to ~55 %, never past the free band; zoom OUT only to fit the band (a 4-line notes plate at 200 % text, G-A11y r1 #2), never below the 50 % floor
  if(cf||scCutOff(S))z=Math.min(z,z0*(W/2-8)/Math.max(1,Math.abs(b.l-W/2),Math.abs(b.r-W/2)));   // the zoom is about the stage's middle: what lies far to one side must still fit
  E.view(null,null,z);const b2=box();let sh=s0;   // then move the model to the middle of the free band (orthographic: shift moves everything by shift × H)
  if(b2){const mid=(b2.t+b2.b)/2,want=(b2.b-b2.t)<=bot-top?(top+bot)/2:S.parts.some(p=>p.kind==='form')?Math.min(top,H-8-(b2.b-b2.t))+(b2.b-b2.t)/2:mid;   /* V5e: a tall body starts right under the notes line and may run down beside the gizmo: the head stays in view */sh=Math.max(-0.45,Math.min(0.45,s0+(want-mid)/H));E.setShift(sh);}
  if(lv){const q=lvFill(stage,z,sh);if(q){z=q.zoom;sh=q.shift;E.setShift(sh);E.view(null,null,z);}}
  if(scInl()){const q=scFill(stage,z,sh);if(q){z=q.zoom;sh=q.shift;E.setShift(sh);E.view(null,null,z);}}
  fit[key]={zoom:z,shift:sh,day:E.state().day,...(lv?{endAt:lv.endAt}:{})};SC.fitNow={id:S.id,...fit[key]};E.view(was.az,was.el,z);
  dlog('viewer','start framing',key,'zoom',z0.toFixed(2),'→',z.toFixed(2),'shift',s0.toFixed(2),'→',sh.toFixed(2),'model',Math.round(fw*100)+'%×'+Math.round(fh*100)+'%');}
/* LAT (owner T24): Try it fills its panel. The corner notes (stamp, notes line, gizmo, scale bar) are boxes, not full-width bands, so the model may grow between them:
   the largest zoom whose outline clears every box and stays inside CONFIG.viewer.fill, nearest the middle. A model wider than its panel comes back inside it. Zoom scales about the stage's middle + shift (orthographic). */
function scFill(stage,z,sh){const P=SC.eng.outline(),g=CONFIG.viewer.fill.gap,sr=stage.getBoundingClientRect();if(!P||P.length<3)return null;
  const B=['#vwStamp','#vwDisc','#vwGiz','#vwScale','#vwCtl .vw-bar','#vwCtl .vw-chips'].map(s=>$(s)).filter(el=>el&&el.offsetParent!==null).map(el=>{const r=el.getBoundingClientRect();return {l:r.left-sr.left-g,r:r.right-sr.left+g,t:r.top-sr.top-g,b:r.bottom-sr.top+g};});
  return fillZoom(P,B,stage.clientWidth,stage.clientHeight,z,sh);}
/* pure (91-tests.js): outline P + note boxes B on a W × H stage at zoom z, shift sh → {zoom, shift} or null = keep */
function fillZoom(P,B,W,H,z,sh){const C=CONFIG.viewer.fill,g=C.gap,y0=(0.5+sh)*H,Q=P.map(p=>({x:p.x-W/2,y:p.y-y0}));
  const hit=(k,dy)=>{const M=Q.map(q=>({x:W/2+q.x*k,y:dy+q.y*k}));return B.some(b=>{const box=[{x:b.l,y:b.t},{x:b.r,y:b.t},{x:b.r,y:b.b},{x:b.l,y:b.b}],ax=[{x:1,y:0},{x:0,y:1}];M.forEach((p,i)=>{const q=M[(i+1)%M.length];ax.push({x:p.y-q.y,y:q.x-p.x});});
    return ax.every(a=>{const pr=s=>{const v=s.map(p=>p.x*a.x+p.y*a.y);return [Math.min(...v),Math.max(...v)];},[m0,m1]=pr(M),[b0,b1]=pr(box);return m1>b0&&b1>m0;});});};   // separating axes: both shapes are convex
  const hx=Math.max(...Q.map(q=>Math.abs(q.x))),over=hx*2>W-16,t=Math.min(...Q.map(q=>q.y)),b=Math.max(...Q.map(q=>q.y)),kMax=Math.min(CONFIG.viewer.fit.maxZoom/z,(over?CONFIG.viewer.fit.maxW:C.w)*W/2/hx,C.h*H/(b-t));
  for(let k=kMax;k>(over?0.6:1);k*=0.97){const mid=H/2-(t+b)/2*k,room=(H-(b-t)*k)/2-g;for(let d=0;d<=room;d+=4)for(const dy of d?[mid+d,mid-d]:[mid]){const s=dy/H-0.5;if(Math.abs(s)<=0.45&&!hit(k,dy))return {zoom:z*k,shift:s};}}
  return null;}
/* U3b: true while the stage shows the scene's own start view (no drill, camera angles + zoom untouched) — the layout audit's frame-small check */
function scAtStart(){const S=scCur(),E=SC.eng;if(!S||!E||SC.drill)return false;const s=E.state();
  const h=scHome(S);return Math.abs(s.az-h.azimuth_deg)<0.5&&Math.abs(s.el-h.elevation_deg)<0.5&&Math.abs(s.zoom-scZoom0(S))<1e-3&&(!E.atHome||E.atHome());}
/* L1F: start framing. Phone portrait uses the scene's camera.phone {zoom, shift} (scene-spec §3) while the learner has not zoomed; other classes 1 / 0 */
function scStart(S){const p=DEV.cls==='dev-p'&&S.camera&&S.camera.phone,c=(v,a,b)=>Math.max(a,Math.min(b,+v||0));return p?{zoom:c(p.zoom||1,1,4),shift:c(p.shift,0,0.3),pan:c(p.pan,-0.3,0.3)}:{zoom:1,shift:0,pan:0};}
/* L1F (T8): a drill on a scene with a ruler opens with the embryo + the whole ruler clear of the stamp, notes plate, gizmo and scale bar
   (scene-spec §8a): zoom out if needed, then move the subject into the free band. Only while the view is still the drill's start view;
   the result becomes the drill's Start view (SC.frames keeps it per drill, so a re-render or rotate reuses it once the learner has turned). */
function scFrameDrill(){const E=SC.eng,d=SC.drill,stage=$('#vwStage');if(!E||!d||!stage)return;const memo=(SC.frames||(SC.frames={}))[d.key],st=E.state(),h=d.home;
  const atHome=Math.abs(st.az-h.az)<0.5&&Math.abs(st.el-h.el)<0.5&&Math.abs(st.zoom-(memo?memo.zoom:d.zoom0))<1e-3&&(!E.atHome||E.atHome());
  if(!atHome){if(memo){d.shift=memo.shift;d.home={...h,zoom:memo.zoom};E.setShift(memo.shift);}return;}
  E.setShift(0);E.view(null,null,d.zoom0);let b=E.screenBox();
  if(d.trace&&b){const d0=st.day,P=[];for(const k of d.steps){E.setDay(k);const a=E.anchors(false)['tracer-'+d.trace];if(a)P.push(a.s);}E.setDay(d0);   // V3 (G-Art): frame the cell's whole path (every key day) + room around it, so its layers read
    const m=Math.max(CONFIG.viewer.frame.trace,0.14*Math.min(b.W,b.H));   /* margin from the short side (phone landscape is ~190 px tall) */if(P.length)b={...b,l:Math.min(...P.map(q=>q.x))-m,r:Math.max(...P.map(q=>q.x))+m,t:Math.min(...P.map(q=>q.y))-m,b:Math.max(...P.map(q=>q.y))+m};
    {const cx=b.W/2,hw=Math.max(cx-b.l,b.r-cx);b={...b,l:cx-hw,r:cx+hw};}}   // V5a part 2 (G-Art MUST): drills don't pan, so zoom keeps the stage centre — fit the path's far side about it (a loft cell rides out at the plate's edge)
  if(!b||!b.W||!b.H)return;const all=b,S0=scCur(),pc=!!(S0&&S0.cut&&S0.cut.pair>0),slice=pc&&st.cut.on,plc=!!(d.pins&&slice&&DEV.cls==='dev-pl'),cvp=!!(d.pins&&S0&&(DEV.cls==='dev-p'||DEV.cls==='dev-pl')&&(scFold(S0)||scWide(S0)));   /* V5c (G-Art): a pair-cut scene (scene-spec §3): slice = its section, else the whole back; plc = a slice's label drill in phone landscape: the corner boxes leave the bands, with room kept for the answered labels (frame.slicePl). V5d (G-Art): cvp = a curved slice's label drill on a phone: corner boxes leave the bands, and the room round the pins stays about frame.pin px on screen (curvedP > 1 trims it) instead of growing with the zoom, so the small stage zooms in as the big ones do. V5e part 2: the diaphragm slice and the whole bodies too */
  if(d.pins){const A=E.anchors(false),P=d.pins.map(p=>A[p.at]).filter(Boolean).map(a=>a.s),m=CONFIG.viewer.frame.pin;   // label drills: frame the pinned structures (+ room for their pins), not the whole cut face
    if(P.length)b={...b,l:Math.min(pc&&!slice?b.l:1e9,...P.map(q=>q.x-m)),r:Math.max(pc&&!slice?b.r:-1e9,...P.map(q=>q.x+m)),t:Math.min(...P.map(q=>q.y))-m+CONFIG.viewer.frame.padTop,b:Math.max(...P.map(q=>q.y))+m-CONFIG.viewer.frame.pad};if(P.length){const cx=b.W/2,hw=Math.max(cx-b.l,b.r-cx);b={...b,l:cx-hw,r:cx+hw};}}
  const sr=stage.getBoundingClientRect(),rel=el=>{if(!el||el.offsetParent===null)return null;const a=el.getBoundingClientRect();return {t:a.top-sr.top-6,b:a.bottom-sr.top+6};};
  const ov=(d.trace||plc||cvp?['#vwStamp','#vwDisc']:['#vwStamp','#vwDisc','#vwGiz','#vwScale']).map(x=>rel($(x))).filter(Boolean),H=b.H,W=b.W;   // V3 (G-Art): a trace frames by the full-width bands only — the gizmo and scale bar are corner boxes (phone landscape had a 40 px band); layout-check checks the cell stays clear of them
  const up=r=>(r.t+r.b)/2<H/2,top=Math.max(8,...ov.filter(up).map(r=>r.b)),bot=Math.min(H-8,...ov.filter(r=>!up(r)).map(r=>r.t));   // an overlay belongs to the band its middle is in
  const padT=d.trace?CONFIG.viewer.frame.pad:CONFIG.viewer.frame.padTop,padO=CONFIG.viewer.frame.pad,bw=b.r-b.l+2*padO,bh=b.b-b.t+padT+padO;
  let k=Math.min(d.trace?CONFIG.viewer.frame.traceMaxIn:CONFIG.viewer.frame.maxIn,(W-16)/bw,Math.max(40,bot-top)/bh)*(plc?CONFIG.viewer.frame.slicePl:1);
  if(cvp){const m=CONFIG.viewer.frame.pin;k=Math.max(k,Math.min(CONFIG.viewer.frame.maxIn,(W-16-2*m)/Math.max(1,bw-2*m),Math.max(40,bot-top-2*m)/Math.max(1,bh-2*m))*CONFIG.viewer.frame[DEV.cls==='dev-pl'?'curvedPl':'curvedP']);k=Math.min(CONFIG.viewer.frame.maxIn,k);}
  const wide=!!(d.pins&&S0&&scWide(S0));if(wide){const m=CONFIG.viewer.frame.pad/2;k=Math.min(k,(W/2-m)/Math.max(1,W/2-all.l,all.r-W/2),(H-2*m)/Math.max(1,all.b-all.t));}   // V5e part 2 (RULES C13): the whole body or slice stays on the stage, never cut off by the zoom to the pins
  const hh=wide?(all.b-all.t)*k/2+CONFIG.viewer.frame.pad/2:0,mid=wide?Math.min(H-hh,Math.max(hh,(top+bot)/2)):(top+bot)/2;   // centred in the free band, but never past the stage's edge
  const z=Math.max(0.35,b.zoom*k),y0=(0.5+b.shift)*H,cy=wide?(all.t+all.b)/2:(b.t-padT+b.b+padO)/2,cy2=y0+(cy-y0)*(z/b.zoom);
  const sh=Math.max(-0.45,Math.min(0.45,b.shift+(mid-cy2)/H));
  d.shift=sh;d.home={...h,zoom:z};SC.frames[d.key]={zoom:z,shift:sh};{const ks=Object.keys(SC.frames);if(ks.length>20)delete SC.frames[ks[0]];}   // keep the last 20 (G-Eng nit)
  E.setShift(sh);E.view(null,null,z);scSave();
  dlog('viewer','drill framed',d.key,'zoom',z.toFixed(2),'shift',sh.toFixed(2),'free',Math.round(top)+'–'+Math.round(bot));}
function scSave(){const S=scCur();if(!S||!SC.eng)return;if(SC.eng.atHome&&!SC.eng.atHome()&&!SC.ptr.size)vzKeep();const {trace,...st}=SC.eng.state();Object.assign(SC.st[S.id],st);}   // V3: the marked cell is the drill's, never saved into the scene's view (Try it)
const scPage=()=>ROUTE.name==='card'||ROUTE.name==='pack';   // pages that hold the viewer inline: a card, a pack's homework question (28-homework.js)
function scCur(){const id=ROUTE.name==='scene'?ROUTE.id:scPage()?SC.inline:null;return id?SC.loaded[id]||null:null;}

/* day: stamp, slider, address (replaceState: scrubbing never floods history) */
function scDay(d,quiet){const S=scCur();if(!S)return;const K=S.days,tr=scTr();d=Math.max(tr?tr.d0:K[0].day,Math.min(tr?tr.d1:K[K.length-1].day,Math.round(d*10)/10));   // a trace keeps its path's days (V3)
  SC.st[S.id].day=d;gnPillSoon();const sl=$('#vwDay');if(sl&&+sl.value!==d&&!lvMask())sl.value=d;
  const p=(SC.mod||{}).stampOf?SC.mod.stampOf(S,d):null,stp=$('#vwStamp');
  if((SC.drill&&SC.drill.mask||lvMask())&&stp){const m=STR.vw.masked,i=m.indexOf(' · '),html=lvMask()&&i>0?`<b>${esc(m.slice(0,i))}<span class="st-r">${esc(m.slice(i))}</span></b>`:`<b>${esc(m)}</b>`;if(stp.innerHTML!==html)stp.innerHTML=html;}   // day drill: the day is the question (D-054); scale bar stays
  else if(p&&stp){const dl=p.week?STR.vw.weekLong(p.day):STR.vw.dayLong(p.day),parts=[dl,p.stage||(p.blend?STR.vw.blend:''),p.size].filter(Boolean);   // V5a (D-125 b): a fetal key has no stage — Week n · CRL ≈ …
    const html=`<b>${esc(parts[0])}</b><span class="st-r"> · ${parts.slice(1).map(esc).join(' · ')}${p.mark==='≈'?' <span class="xs">'+esc(STR.approx)+'</span>':''}${p.lmp?'<br><span class="xs">'+esc(STR.vw.lmpLine(p.lmp))+'</span>':''}</span>`;
    if(stp.innerHTML!==html)stp.innerHTML=html;   // write only on change: the live region speaks once per real change (G-A11y)
    if(sl)sl.setAttribute('aria-valuetext',parts.join(', ')+(p.lmp?', '+STR.vw.lmpLine(p.lmp):''));}
  else if(stp&&!p){stp.textContent=STR.vw.dayLong(Math.round(d));}
  let kc=false;$$('.vw-keys span').forEach(b=>{const o=Math.abs(+b.dataset.d-d)<0.05;if(o!==b.classList.contains('on')){b.classList.toggle('on',o);kc=true;}});if(kc)vwKeysFit();   // re-fit only when the current label changes (Play calls this every frame)
  const fl=$('#vwFull');if(fl)fl.dataset.go='scene='+S.id+'&day='+fmtDay(d);   // Try it › Open full 3D keeps the day
  if(!quiet&&SC.eng)SC.eng.setDay(d);
  if(tr&&!quiet)dlog('viewer','trace',tr.trace,'day',d);   // V3 (I5)
  const now=parseHash(location.hash);if(now.name!=='scene'||now.id!==S.id)return;   // the user has moved on (Back, nav): never rewrite their entry (G-Eng)
  if(lvNow()){const h='#scene='+S.id;ROUTE.raw=h.slice(1);if(location.hash!==h)history.replaceState(history.state,'',h);return;}   // LEC1a: a lecture view never travels in an address (a link must not freeze a viewer, and the day may be the question)
  ROUTE.day=d;const h='#scene='+S.id+'&day='+fmtDay(d)+camStr(ROUTE.cam)+(ROUTE.pk?'&pk='+ROUTE.pk:'');ROUTE.raw=h.slice(1);if(location.hash!==h)history.replaceState(history.state,'',h);
  if(state){state.last.route=h.slice(1).replace(/&pk=[^&]*/,'');clearTimeout(SC.saveT);SC.saveT=setTimeout(stSave,800);}
}

/* ---------- overlay: labels on structures (D8), stamp, scale bar, gizmo ---------- */
function scLabelsDom(S){
  const box=$('#vwLbls');if(!box)return;const items=[],lv=lvNow();
  const tok=id=>{const l=S.layers.find(x=>x.id===id);return l?l.token:'guide';};
  const cls=t=>['epi','hypo','ecto','meso','endo','crest','ctx'].includes(t)?'L-'+t:/^s-/.test(t)?'L-'+t:t==='accent'?'L-acc':'L-none';   // V5b part 2: segment swatches on labels too
  S.labels.forEach((l,i)=>items.push({k:'l'+i,at:l.at||l.layer,layer:l.layer,text:l.text,days:l.days,pri:lv?1:l.priority||5,sw:S.parts.some(p=>p.kind==='mark'&&p.on===l.at||p.kind==='loft'&&p.outlines.some(o=>o.id===l.at&&o.rim_mm))?'sw-ring':tok(l.layer)==='guide'?'':cls(tok(l.layer))+scShade(S.layers.find(x=>x.id===l.layer))}));
  S.parts.filter(p=>p.kind==='axes').forEach(p=>Object.keys(STR.vw.axes).forEach(a=>items.push({k:'axis-'+a,at:'axis-'+a,layer:p.layer,text:STR.vw.axes[a],axis:true,pri:3})));
  S.parts.filter(p=>p.kind==='planes').forEach(p=>p.planes.forEach(pl=>items.push({k:'plane-'+pl.id,at:'plane-'+pl.id,layer:pl.layer,text:(S.layers.find(x=>x.id===pl.layer)||{}).label||pl.id,pri:4})));
  const pins=SC.drill&&SC.drill.pins||[];
  box.innerHTML=items.map(it=>`<span class="vw-lb${it.axis?' ax':''}" data-k="${it.k}">${it.sw?`<i class="sw ${it.sw}"></i>`:''}${esc(it.text)}</span>`).join('')+'<span class="vw-lb hov hidden" data-k="hover"></span>'
    +pins.map((p,i)=>`<span class="vw-pin hidden" data-pin="${i}">${p.n}</span>`).join('')+(lv&&lv.ends?['head','tail'].map(k=>`<span class="vw-lb vw-end" data-end="${k}">${esc(STR.lv.ends[k])}</span>`).join(''):'');
  SC.lbl=items;$$('.vw-lb',box).forEach(el=>{const it=items.find(x=>x.k===el.dataset.k);if(it){it.el=el;}});SC.hoverEl=$('.vw-lb.hov',box);
}
/* pin spots: offsets on a 10 px grid covering the whole stage, nearest first (a slight preference for above: the pin reads before the layer under it) */
function scPinGrid(W,H,min){const k=Math.round(W)+'x'+Math.round(H)+':'+min,c=SC.pinGrids||(SC.pinGrids={});if(c[k])return c[k];if(Object.keys(c).length>6)SC.pinGrids={};const g=[];
  for(let dx=-W;dx<=W;dx+=10)for(let dy=-H;dy<=H;dy+=10){const d=Math.hypot(dx,dy);if(d>=min)g.push([dx,dy,d+(dy>0?4:0)]);}g.sort((p,q)=>p[2]-q[2]);SC.pinGrids[k]=g;return g;}
/* U3b (T13b note, D-087 "left for U3"): labels sit OFF the model. The engine's outline() is the model's convex hull on screen;
   polyRectArea (90-layout-audit.js) = how much of a box lies on it, scRayOut = how far a ray from p along u runs before it leaves the hull.
   stageModel(st) hands the same outline to the layout audit's label-on-model + frame-small checks. */
function stageModel(st){if(!st||st.id!=='vwStage'||!SC.eng||!SC.eng.outline||!SC.ready)return null;return {hull:SC.eng.outline(),lblHull:SC.eng.outline(true),start:scAtStart()};}
function scRayOut(poly,p,u){let t=0;for(let i=0;i<poly.length;i++){const a=poly[i],b=poly[(i+1)%poly.length],ex=b.x-a.x,ey=b.y-a.y,d=u.x*ey-u.y*ex;if(Math.abs(d)<1e-9)continue;
  const s=((a.x-p.x)*ey-(a.y-p.y)*ex)/d,q=((a.x-p.x)*u.y-(a.y-p.y)*u.x)/d;if(s>=0&&q>=0&&q<=1)t=Math.max(t,s);}return t;}
function scOverlay(){
  const S=scCur(),E=SC.eng,stage=$('#vwStage');if(!S||!E||!stage||!SC.ready)return;
  const sp=$('#vwStamp');if(sp)stage.style.setProperty('--stamp-h',sp.offsetHeight+'px');   // the notes plate sits under the stamp's real height (a wrapped stamp never covers it — CI fonts, V2)
  const W=stage.clientWidth,H=stage.clientHeight,A=E.anchors(!SC.drill||SC.drill.labels),st=E.state(),day=st.day;   // occlusion raycasts only when labels can show (G-Eng)
  const rel=el=>{if(!el||el.offsetParent===null)return null;const a=el.getBoundingClientRect(),b=stage.getBoundingClientRect();return {l:a.left-b.left-4,t:a.top-b.top-4,r:a.right-b.left+4,b:a.bottom-b.top+4};};
  {const rb=$('#vwReset');if(rb){const hide=!!SC.drill||(!E.atHome||E.atHome())&&Math.abs(st.zoom-scZoom0(S))<1e-3&&(!lvNow()||lvHome(st));if(hide&&document.activeElement===rb)$('#vwStage').focus({preventScroll:true});rb.classList.toggle('hidden',hide);}}   // VPZ: Reset view shows once the view is moved or zoomed
  /* scale bar — before the labels, which keep clear of it (V5c: a cut changes the bar's length at once): a round length ~ 60–130 px (B2) */
  const dp=$('#vwDisc'),dr=dp&&dp.offsetParent!==null?dp.getBoundingClientRect():null,sr0=stage.getBoundingClientRect(),room=dr&&dr.bottom>sr0.bottom-60?Math.max(30,sr0.right-dr.right-40):130;   // L1F: a notes plate at the bottom leaves the bar this much room
  const ppm=E.pxPerMm(),nice=CONFIG.viewer.scaleSteps.filter(m=>m*ppm<=Math.min(lvNow()?lvScaleMax(W,H):130,room)).pop()||CONFIG.viewer.scaleSteps[0],sb=$('#vwScale');
  if(sb){sb.querySelector('i').style.width=Math.round(nice*ppm)+'px';const il=!!(E.illustrative&&E.illustrative());sb.classList.toggle('illus',il);sb.querySelector('span').textContent=il?STR.vw.illus:STR.vw.mm(nice);}   // V5b part 2 (Q9): no cited size → no number
  gnTipFit();const blocked=['#gnTip','#vwStamp','#vwDisc','#vwGiz','#vwScale','#vwReset','#lvWhy','#vwCtl .vw-bar','#vwCtl .vw-chips','#vwCtl .vw-dfold'].map(s=>rel($(s))).filter(Boolean),placed=[],lines=[],seen=[];
  /* V5a part 2 (owner phone test): when the page scrolls, the sticky header covers the stage's top — that band is an obstacle, and a structure
     under it gets no label (no label clipped by the header). EDIT: the header selector */
  const hdr=$('header.top'),cov=hdr&&hdr.getClientRects().length?Math.max(0,Math.min(H,hdr.getBoundingClientRect().bottom-stage.getBoundingClientRect().top)):0;
  if(cov>0)blocked.push({l:-1e4,t:-1e4,r:1e4,b:cov+4});SC.cov=cov;
  const ov=(r,o)=>r.l<o.r&&r.r>o.l&&r.t<o.b&&r.b>o.t,hit=r=>blocked.some(o=>ov(r,o))||placed.some(o=>ov(r,o));
  const only=SC.drill?null:(SC.st[S.id]||{}).lbl;   // LEC1a: a shared view can list its labels (labels= in the address) until the reader uses the Labels switch
  const lblOn=SC.drill?SC.drill.labels:SC.labels&&!(SC.runOff&&scPage()),segs=[];   // L1F (G-Learn): no Try it labels while a Check run is open — they would answer it
  /* leader lines never cross each other or another label (V1 note: phone landscape at 125 %) */
  const cross=(a,b,c,d)=>{const o=(p,q,r)=>Math.sign((q.x-p.x)*(r.y-p.y)-(q.y-p.y)*(r.x-p.x));return o(a,b,c)!==o(a,b,d)&&o(c,d,a)!==o(c,d,b);};
  const segHitsRect=(a,b,r)=>{const P=[{x:r.l,y:r.t},{x:r.r,y:r.t},{x:r.r,y:r.b},{x:r.l,y:r.b}];return [0,1,2,3].some(i=>cross(a,b,P[i],P[(i+1)%4]));};
  /* L1F: the axis arrows are obstacles — a label never sits on one (T7 phone note: "Primitive streak" on the cranial arrow) */
  const o0=A['axis-o'],arrows=[],inR=(p,r)=>p.x>r.l&&p.x<r.r&&p.y>r.t&&p.y<r.b;
  if(o0&&st.layersOn[o0.layer]!==false)for(const k of Object.keys(STR.vw.axes)){const t=A['axis-'+k];if(t)arrows.push([o0.s,{x:o0.s.x+(t.s.x-o0.s.x)/o0.len,y:o0.s.y+(t.s.y-o0.s.y)/o0.len}]);}
  const onArrow=r=>arrows.some(([p,q])=>segHitsRect(p,q,r)||inR(p,r)||inR(q,r));
  const lv=lvNow();if(lv&&lv.ends)lvEnds(E,W,H,cov,hit,placed,seen);   // LEC1a: Head end and Tail end beside the two ends, before the labels
  /* drill pins first: each in the first free spot around its structure — never under the stamp, notes plate, gizmo, scale bar or another pin (T8).
     Once a label drill is answered, each pin carries its structure's label right beside it: pin + label are placed as one box, before any other label. */
  const pinAt={},PZ=22,late=[],PP=(SC.drill&&SC.drill.pins||[]).map(p=>A[p.at]&&A[p.at].s);   /* V5b part 2: no pin or label box covers another pinned structure (its pin could then find no free spot) */
  SC.lbl.forEach(it=>{it.done=null;if(it.el)delete it.el.dataset.pinno;});
  let far=false;const foldS=scFold(S),pinPass=alone=>(SC.drill&&SC.drill.pins||[]).forEach((p,i)=>{const el=$(`.vw-pin[data-pin="${i}"]`),a=A[p.at];if(!el)return;
    if(!a){el.classList.add('hidden');return;}el.classList.remove('hidden');el.classList.toggle('on',SC.pinFocus===i);
    const lab=lblOn&&SC.lbl.find(it=>it.at===p.at&&it.el&&(!it.days||(day>=it.days[0]-1e-6&&day<=it.days[1]+1e-6)));
    if(lab)lab.el.classList.remove('hidden');const lw=lab?lab.el.offsetWidth+4:0,lh=lab?lab.el.offsetHeight:0,BW=PZ+lw,BH=Math.max(PZ,lh);
    const x=a.s.x,y=a.s.y,o=CONFIG.viewer.pinOffset;
    /* nearest free spot: pin centres on a 10 px grid around the structure (never on it), nearest first; the label goes right of the pin, or left of it */
    const grid=scPinGrid(W,H,o+PZ/2);   // nearest first, over the whole stage (cached per stage size — G-Eng)
    const free=(bw,bh)=>{let first=null;for(const[dx,dy]of grid){if(bw>PZ&&Math.hypot(dx,dy)>CONFIG.viewer.pinFar)break;   /* V5b part 2 (G-Art): a pin + label box stays near its dot; farther off, the pin stays beside the dot and the label goes alone, numbered */
      const cx=x+dx,cy=y+dy;for(const side of bw>PZ?['r','l']:['r']){const l=side==='r'?cx-PZ/2:cx-bw+PZ/2,t=cy-bh/2,r={l,t,r:l+bw,b:t+bh,side};
        if(r.l<4||r.t<Math.max(4,cov+4)||r.r>W-4||r.b>H-4)continue;if(!first)first=r;if(hit(r)||onArrow(r))continue;if(PP.some((s,j)=>s&&j!==i&&inR(s,{l:l-3,t:t-3,r:r.r+3,b:r.b+3})))continue;const c={x:cx,y:cy};
        if(segs.some(([q0,q1])=>cross({x,y},c,q0,q1))||placed.some(q=>segHitsRect({x,y},c,q)))continue;
        if(bw>PZ&&inR({x,y},{l:(side==='r'?cx+PZ/2:l)-4,t:t-4,r:(side==='r'?r.r:cx-PZ/2)+4,b:r.b+4}))continue;   // V5d part 2 (G-Art): an answered label stands off its own dot (LAT: every scene, G-Art 3); LAT: no such spot beside the pin → the label goes alone, numbered (below)
        return {r,first};}}return {r:null,first};};
    let f=alone?{r:null}:free(BW,BH),both=!!(lab&&f.r);if(lab&&!f.r||alone)f=free(PZ,PZ);   // no room for pin + label: the pin alone (its label then goes with the others)
    const bw=both?BW:PZ,bh=both?BH:PZ,ok=f.r||f.first||{l:Math.max(4,Math.min(W-bw-4,x+o)),t:Math.max(cov+4,Math.min(H-bh-4,y-o-bh)),side:'r'};ok.r=ok.l+bw;ok.b=ok.t+bh;if(!f.r&&!alone&&lblOn)far=true;   // V5d (LAT: every scene): no free spot for a pin once labels are in → pins first, then the labels. A pin always shows (it is the question)
    if(dbgOn('viewer')&&!f.r)dlog('viewer','pin',i+1,'had no free spot');
    const pl=ok.side==='l'?ok.r-PZ:ok.l,pt=ok.t+(bh-PZ)/2;placed.push({l:ok.l-3,t:ok.t-3,r:ok.r+3,b:ok.b+3});pinAt[p.at]={l:pl,t:pt,r:pl+PZ,b:pt+PZ};const c={x:pl+PZ/2,y:pt+PZ/2};segs.push([{x,y},c]);if(Math.hypot(c.x-x,c.y-y)>CONFIG.viewer.pinFar)far=true;
    el.style.transform=`translate(${Math.round(pl)}px,${Math.round(pt)}px)`;lines.push(`<line x1="${x.toFixed(1)}" y1="${y.toFixed(1)}" x2="${c.x.toFixed(1)}" y2="${c.y.toFixed(1)}"/><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3"/>`);
    if(both){lab.el.style.transform=`translate(${Math.round(ok.side==='l'?ok.l:ok.l+PZ+4)}px,${Math.round(ok.t+(bh-lh)/2)}px)`;lab.done=SC.drill.key;seen.push(lab.text);}
    else if(lab)late.push({lab,n:i+1,c});});
  pinPass(false);
  if(far&&lblOn){SC.lbl.forEach(it=>{it.done=null;});for(const q of [placed,lines,seen,segs,late])q.length=0;pinPass(true);}   // V5b part 2 (G-Art, phone landscape): labels crowded a pin away from its dot → every pin first, as before the answer, then the labels, numbered
  /* last resort (tight stages, 125 % text): a pinned label with no room beside its pin goes to the nearest free spot, carrying the pin's number */
  for(const {lab,n,c} of late){lab.el.dataset.pinno=n;const w=lab.el.offsetWidth,h=lab.el.offsetHeight;let r=null;
    for(const shy of [true,false]){if(r)break;for(const[dx,dy]of scPinGrid(W,H,0)){const q={l:c.x+dx-w/2,t:c.y+dy-h/2};q.r=q.l+w;q.b=q.t+h;if(shy&&PP.some(s=>s&&inR(s,{l:q.l-3,t:q.t-3,r:q.r+3,b:q.b+3})))continue;if(q.l<4||q.t<4||q.r>W-4||q.b>H-4||hit(q)||onArrow(q)||segs.some(([p0,p1])=>segHitsRect(p0,p1,q)))continue;r=q;break;}}
    if(!r){delete lab.el.dataset.pinno;continue;}   // still no room: the Check feedback names it (Pin n: …)
    placed.push({l:r.l-3,t:r.t-3,r:r.r+3,b:r.b+3});lab.el.style.transform=`translate(${Math.round(r.l)}px,${Math.round(r.t)}px)`;lab.done=SC.drill.key;seen.push(lab.text);}
  const pinned=it=>lblOn&&SC.drill&&pinAt[it.at];
  /* U3b: off the model — every scene label (not axis labels, not a drill's pinned labels or guides) is placed outside the model's outline, joined by its leader */
  const hold=!SC.drill&&(SC.ptr.size>0||!!SC.playing);   // G-Eng r2: while a finger drags or Play runs, no outline + outward search (phone budget): each label keeps its last spot beside its structure; full placement on release / stop
  const HL=!SC.drill&&!hold&&E.outline?E.outline(true):null,HC=HL&&HL.length>2?HL.reduce((s,p)=>({x:s.x+p.x/HL.length,y:s.y+p.y/HL.length}),{x:0,y:0}):null;
  const onModel=r=>!!HL&&polyRectArea(HL,{l:r.l-3,t:r.t-3,r:r.r+3,b:r.b+3})>0;
  const outward=(x,y,w,h)=>{let u={x:x-HC.x,y:y-HC.y};const n=Math.hypot(u.x,u.y);u=n<1?{x:0,y:-1}:{x:u.x/n,y:u.y/n};const out=[];
    for(const gap of CONFIG.viewer.lblGaps)for(const deg of [0,25,-25,50,-50,80,-80,115,-115,180]){const c=Math.cos(deg*Math.PI/180),s=Math.sin(deg*Math.PI/180),v={x:u.x*c-u.y*s,y:u.x*s+u.y*c};
      const t=scRayOut(HL,{x,y},v)+gap,px=x+v.x*t,py=y+v.y*t;out.push([px-w/2+v.x*w/2,py-h/2+v.y*h/2]);}return out;};
  const items=SC.lbl.slice().sort((a,b)=>(pinned(b)?1:0)-(pinned(a)?1:0)||(a.pri||5)-(b.pri||5)||((A[a.at]&&A[b.at])?A[a.at].s.y-A[b.at].s.y:0));   // pinned structures first (answered label drill), then subject first: small screens drop context labels (G-Art)
  let left=W<CONFIG.viewer.lblPhone.w?SC.drill?0:CONFIG.viewer.lblPhone.max:1e9;   // V5b part 2: a narrow stage shows the few most important labels; the rest wait for a tap or zoom; an answered label drill there shows only its pinned labels
  /* V5d: last spots for a subject on a small phone: rows flush with the stage's bottom and with the scale bar's top, nearest first (the 10 px grid can miss a gap one label high) */
  const edges=(x,y,w,h)=>{const sc=rel($('#vwScale')),out=[];for(const t of [H-5-h,sc?sc.t-1-h:H-5-h])for(let l=4;l<=W-4-w;l+=8)out.push([l,t]);return out.sort((a,b)=>Math.hypot(a[0]+w/2-x,a[1]-y)-Math.hypot(b[0]+w/2-x,b[1]-y));};
  /* V5d: `over` = the last resort: a subject may then stand on the model (never on another subject's dot), marked data-over for the layout audit. dots = where each label due today points: a leader keeps 7 px off the others' (whose dot is it?) */
  const fold=scFold(S)||scWide(S);const over=new Set();const dots=!fold||SC.drill?[]:items.filter(i=>!i.axis&&A[i.at]&&!A[i.at].hid&&st.layersOn[i.layer]!==false&&(!i.days||(day>=i.days[0]-1e-6&&day<=i.days[1]+1e-6))).map(i=>({at:i.at,pri:i.pri||5,x:A[i.at].s.x,y:A[i.at].s.y}));
  const offSeg=(q,a,b)=>{const dx=b.x-a.x,dy=b.y-a.y,t=Math.max(0,Math.min(1,((q.x-a.x)*dx+(q.y-a.y)*dy)/((dx*dx+dy*dy)||1)));return Math.hypot(q.x-a.x-t*dx,q.y-a.y-t*dy);};
  /* V5d: when a subject (priority 1) finds no spot because another subject took it, place again with it first — at most twice, then up to four times with `over`; the attempt that shows most subjects stays */
  const mark0=[placed,lines,seen,segs].map(q=>q.length),left0=left,place=()=>{const lost=[];for(const it of items){const el=it.el;if(!el)continue;if(SC.drill&&it.done===SC.drill.key)continue;const a=A[it.at],pr=pinned(it);
    const guideLbl=(SC.drill||SC.runOff)&&(it.at==='ruler'||(!!a&&!!a.tracer));   // the ruler keeps its length label in a drill (G-Art: "1 mm" must read); the marked cell keeps "Marked cell" (V3, B3)
    const off=a&&(a.s.x<2||a.s.y<Math.max(2,cov+2)||a.s.x>W-2||a.s.y>H-2);   // a structure off the stage gets no label (G-Art: no leader running off the edge)
    const inDays=!it.days||(day>=it.days[0]-1e-6&&day<=it.days[1]+1e-6);
    const show=pr?inDays:(!lv||it.axis||lv.labels.includes(it.text))&&(lv||it.axis||!only||only.includes(camSlug(it.text)))&&(lblOn||guideLbl)&&(left>0||it.axis||guideLbl||(!SC.drill&&(it.pri||5)===1))&&a&&!a.hid&&!off&&st.layersOn[it.layer]!==false&&inDays;   // a pinned structure's label shows beside its pin (its pin already points at it)
    if(!show){el.classList.add('hidden');continue;}el.classList.remove('hidden');delete el.dataset.over;
    const w=el.offsetWidth,h=el.offsetHeight,x=a?a.s.x:0,y=a?a.s.y:0,g=it.axis?6:16;
    const cand=pr?[[pr.r+4,pr.t+(PZ-h)/2],[pr.l-4-w,pr.t+(PZ-h)/2],[pr.l+PZ/2-w/2,pr.b+4],[pr.l+PZ/2-w/2,pr.t-h-4],[pr.r+4,pr.b+2],[pr.l-4-w,pr.b+2],[pr.r+4,pr.t-h-2],[pr.l-4-w,pr.t-h-2]]
      :it.axis?[[x-w/2,y-h/2],[x+g,y-h/2],[x-w-g,y-h/2],[x-w/2,y-h-g],[x-w/2,y+g]]:[1,2.2,3.6].flatMap(k=>{const G=g*k;return [[x+G,y-h-G],[x-w-G,y-h-G],[x+G,y+G],[x-w-G,y+G],[x+G,y-h/2],[x-w-G,y-h/2],[x-w/2,y-h-2*G],[x-w/2,y+2*G]];});   // a second, farther ring (L1F: arrows and pins take near spots)
    if(!it.axis&&!pr){const cl=v=>Math.max(4,Math.min(W-4-w,v));if(HC&&a)cand.unshift(...outward(x,y,w,h));if(hold&&it.off)cand.unshift([x+it.off.x,y+it.off.y]);cand.push(...cand.map(([cx,cy])=>[cl(cx),cy]).filter(([cx],j)=>cx!==cand[j][0]));}   // L1F: a long label slides in from the stage edge instead of being dropped (phone 360 px); U3b: outward spots first
    const lead=r=>{const ex=Math.max(r.l,Math.min(x,r.r)),ey=y<r.t?r.t:y>r.b?r.b:(r.t+r.b)/2;return [{x,y},{x:ex,y:ey}];};
    const tryAt=(list,withLead)=>(fold?tryIn(list,withLead,true):null)||(!fold||withLead||over.has(it)?tryIn(list,withLead,false):null);   // V5d: on a folding slice, first a spot whose leader stays off the stamp and the notes plate
    const tryIn=(list,withLead,clear)=>{for(const[cx,cy]of list){const r={l:cx,t:cy,r:cx+w,b:cy+h};if(r.l<4||r.t<4||r.r>W-4||r.b>H-4)continue;if(hit(r))continue;
        if(!it.axis&&onArrow(r))continue;
        if(!it.axis&&!pr&&onModel(r)&&!(over.has(it)&&!dots.some(d=>(clear||d.pri===1)&&inR(d,{l:r.l-5,t:r.t-5,r:r.r+5,b:r.b+5}))))continue;   // U3b: never on the model (no room → the label waits for hover / tap, like any dropped label)
        if(withLead){const [a1,b1]=lead(r);if(segs.some(([p,q])=>cross(a1,b1,p,q))||placed.some(o=>segHitsRect(a1,b1,o)))continue;if(fold&&(dots.some(d=>d.pri===1&&d.at!==it.at&&offSeg(d,a1,b1)<5)||(it.pri||5)>1&&Math.hypot(b1.x-a1.x,b1.y-a1.y)>W*0.42))continue;   // G-Art: no leader through a subject's dot; an optional label drops rather than draw a line across the body (EDIT: 0.42 of the stage width)
          if(clear&&(blocked.some(o=>segHitsRect(a1,b1,o))||dots.some(d=>d.at!==it.at&&offSeg(d,a1,b1)<7)))continue;}
        if(!it.axis&&segs.some(([p,q])=>segHitsRect(p,q,r)))continue;
        return r;}return null;};
    let ok=pr?tryAt(cand,false):tryAt(cand,!it.axis),led=!pr&&!it.axis;
    if(!ok&&pr&&a&&!off){const c2=[[x+g,y-h-g],[x-w-g,y-h-g],[x+g,y+g],[x-w-g,y+g],[x+g,y-h/2],[x-w-g,y-h/2]];ok=tryAt(c2,true);led=!!ok;}   // no room beside the pin: by its structure, with a leader
    if(!ok&&!pr&&!it.axis&&!hold&&a&&(it.pri||5)===1)ok=tryAt(scPinGrid(W,H,0).filter((_,j)=>j<600||fold&&j<3000&&j%3===0).map(([dx,dy])=>[x+dx-w/2,y+dy-h/2]).concat(fold?edges(x,y,w,h):[]),true);   // G-Art r1: the subject (priority 1) always gets a spot when one exists anywhere on the stage, joined by a longer leader; the 600 nearest grid spots (~130 px around it), then every third one out to 3000 (V5d: a subject deep inside a wide model on a phone), bound the cost (G-Eng r5)
    if(!ok){el.classList.add('hidden');if(!pr&&!it.axis&&(it.pri||5)===1)lost.push(it);continue;}
    if(over.has(it)&&onModel(ok))el.dataset.over='1';
    placed.push({l:ok.l-3,t:ok.t-3,r:ok.r+3,b:ok.b+3});el.style.transform=`translate(${Math.round(ok.l)}px,${Math.round(ok.t)}px)`;seen.push(it.text);if(!it.axis&&!pr&&!guideLbl)left--;if(!hold)it.off={x:ok.l-x,y:ok.t-y};
    if(led){const [p0,p1]=lead(ok),ex=p1.x,ey=p1.y;segs.push([p0,p1]);const cell=!!(a&&a.tracer),dl=Math.hypot(ex-x,ey-y)||1,sx=cell?x+(ex-x)*Math.min(1,CONFIG.viewer.frame.cellGap/dl):x,sy=cell?y+(ey-y)*Math.min(1,CONFIG.viewer.frame.cellGap/dl):y;   // V3: the leader stops at the marked cell's ring (no dot on it — G-Art)
      const ln=`x1="${sx.toFixed(1)}" y1="${sy.toFixed(1)}" x2="${ex.toFixed(1)}" y2="${ey.toFixed(1)}"`;lines.push(`<line class="hl" ${ln}/><line ${ln}/>`+(cell?'':`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3"/>`));}}return lost;};
  const redo=order=>{[placed,lines,seen,segs].forEach((q,i)=>{q.length=mark0[i];});left=left0;items.splice(0,items.length,...order);return place();};
  let lost=place();if(fold&&lost.length&&!hold&&!SC.drill&&!SC.scrub){   /* G-Eng: folding slices only (other scenes keep their placement and speed), and never while the day slider moves */let best={n:lost.length,o:items.slice(),l:lost},n=lost.length;
    for(let k=0;k<2&&lost.length;k++){lost=redo([...lost,...items.filter(i=>!lost.includes(i))]);n=lost.length;if(n<best.n)best={n,o:items.slice(),l:lost};}
    if(best.n){best.l.forEach(i=>over.add(i));let L=redo(best.o),b2={n:L.length,o:best.o.slice(),v:[...over]};   // only the labels that found no free spot may use the last resort
      for(let k=0;k<3&&L.length;k++){L.forEach(i=>over.add(i));const c=items.slice();L=redo([...L,...c.filter(i=>!L.includes(i))]);if(L.length<b2.n)b2={n:L.length,o:items.slice(),v:[...over]};}
      if(L.length>b2.n){over.clear();b2.v.forEach(i=>over.add(i));redo(b2.o);}}
    else if(n>best.n)redo(best.o);}
  const svg=$('#vwLead');if(svg){svg.setAttribute('viewBox',`0 0 ${W} ${H}`);svg.innerHTML=lines.join('');}
  const ll=$('#vwLblList');if(ll){const lofty=scLofty(scCur()),t=(S.parts.some(p=>p.kind==='form')&&SC.mod?STR.vw.viewBody(st.el,st.az-(SC.mod.keyState(S,day).params.turn||0),scOrient(S)):S.orient?STR.vw.viewTextO(st.el,scOrient(S),scOffCut(S,st.az)):scSliceSay(S)+STR.vw.viewText(st.az,st.el,lofty?null:st.cut,scFold(S)))+(S.parts.some(p=>p.kind==='somites')&&SC.mod&&!lvMask()?' '+STR.vw.pairs(Math.floor(SC.mod.pairCount(S,day)+1e-6)):'')+(SC.drill?'':(st.cut.on&&st.cut.slab_mm>0&&!lofty?' '+STR.vw.thinSay:'')+STR.vw.hiddenSay(scCur().layers.filter(l=>l.on!==false&&st.layersOn[l.id]===false).map(l=>l.label)))+' '+STR.vw.labelsShown(seen);if(ll.textContent!==t)ll.textContent=t;}
  scGizmo(E.axisDirs(),S.orient);
  if(dbgOn('dock'))scDockFit();if(dbgOn('viewer')){const i=E.info(),tc=scTr()&&A['tracer-'+scTr().trace];DBG.viewer=`viewer ${S.id} · tris ${i.triangles} · calls ${i.calls} · ${i.px} @${i.dpr} · three r${SC.mod.REVISION}`+' · '+scLayDbg(S)+(tc?` · trace ${scTr().trace} d${fmtDay(day)} in ${tc.in}`:'');}   // V3: the marked cell's layer (I5)
}
function scGizmo(D,O){
  const c=$('#vwGiz');if(!c||O==='none')return;const S=88,dpr=Math.min(devicePixelRatio||1,2)*Math.max(1,(c.clientWidth||S)/S);if(c.width!==Math.round(S*dpr)){c.width=c.height=Math.round(S*dpr);}
  const g=c.getContext('2d'),cs=getComputedStyle($('#vwStage')),ink=cs.getPropertyValue('--ink').trim(),mut=cs.getPropertyValue('--muted').trim();
  g.setTransform(dpr,0,0,dpr,0,0);g.clearRect(0,0,S,S);g.fillStyle='rgba(20,22,26,.72)';g.beginPath();g.arc(44,44,43,0,7);g.fill();
  const R=O?16:27,ax=(O?[['dorsal',O.up.split(' ')[0],O.down.split(' ')[0]]]:[['cranial','Cr','Cd'],['dorsal','D','V'],['left','L','R']]).map(([k,p,n])=>({k,p,n,v:D[k]})).sort((a,b)=>a.v.z-b.v.z);
  g.lineCap='round';g.font='700 12px '+getComputedStyle(document.body).fontFamily;g.textAlign='center';g.textBaseline='middle';
  const marks=[],ends=[];
  for(const a of ax){const x=a.v.x*R,y=a.v.y*R,len=Math.hypot(a.v.x,a.v.y);
    if(len<0.45){ends.push(a);continue;}   // points at or away from the viewer: drawn as a ring (dot = toward you, cross = away) — no stacked letters (G-Art)
    g.strokeStyle=mut;g.lineWidth=2;g.beginPath();g.moveTo(44,44);g.lineTo(44-x,44-y);g.stroke();
    g.strokeStyle=ink;g.lineWidth=2.6;g.beginPath();g.moveTo(44,44);g.lineTo(44+x,44+y);g.stroke();
    marks.push({s:a.p,X:x,Y:y,col:ink,z:a.v.z},{s:a.n,X:-x,Y:-y,col:mut,z:-a.v.z});}
  const put=[];marks.sort((p,q)=>q.z-p.z).forEach(m=>{let ang=Math.atan2(m.Y,m.X),r=R*1.36,px,py,tries=0;
    do{px=44+Math.cos(ang)*r;py=44+Math.sin(ang)*r;ang+=0.42;tries++;}while(tries<14&&put.some(o=>Math.hypot(o[0]-px,o[1]-py)<16));
    put.push([px,py]);g.fillStyle=m.col;g.fillText(m.s,px,py);});
  for(const a of ends){const toward=a.v.z>0;
    g.strokeStyle=ink;g.lineWidth=1.6;g.beginPath();g.arc(44,44,7,0,7);g.stroke();
    if(toward){g.fillStyle=ink;g.beginPath();g.arc(44,44,2.2,0,7);g.fill();}else{g.beginPath();g.moveTo(39.5,39.5);g.lineTo(48.5,48.5);g.moveTo(48.5,39.5);g.lineTo(39.5,48.5);g.stroke();}
    g.fillStyle=ink;g.fillText(a.p,44+14,44+13);}
}

/* ---------- input: touch + mouse + keys (§2 rule 5) ---------- */
function scPointer(cv){
  /* VPZ (D-136, VPZ.q2): 1 finger / left-drag turns · right-, middle- or Shift+drag moves (pan) · two fingers pinch AND move together */
  cv.addEventListener('pointerdown',e=>{const st=$('#vwStage');if(st&&document.activeElement!==st)st.focus({preventScroll:true});cv.setPointerCapture(e.pointerId);
    SC.ptr.set(e.pointerId,{x:e.clientX,y:e.clientY,x0:e.clientX,y0:e.clientY,pan:e.pointerType==='mouse'&&(e.button===1||e.button===2||e.shiftKey)});if(e.button===1)e.preventDefault();if(SC.ptr.size>1)for(const q of SC.ptr.values())q.far=true;clearTimeout(SC.tapT);if(e.pointerType!=='mouse'&&SC.hoverEl)SC.hoverEl.classList.add('hidden');scStop();});   // middle button: no autoscroll
  cv.addEventListener('contextmenu',e=>e.preventDefault());   // right-drag moves the view
  cv.addEventListener('mousedown',e=>{if(e.button===1)e.preventDefault();});cv.addEventListener('auxclick',e=>{if(e.button===1)e.preventDefault();});   // Windows: no middle-button autoscroll (G-Eng nit)
  cv.addEventListener('pointermove',e=>{const p=SC.ptr.get(e.pointerId),E=SC.eng;if(!E)return;
    if(!p){if(e.pointerType==='mouse')scHover(e);return;}
    if(SC.ptr.size>1||Math.hypot(e.clientX-p.x0,e.clientY-p.y0)>6)for(const q of SC.ptr.values())q.far=true;   // a turn, move or pinch is not a tap
    if(SC.ptr.size===1){if(p.pan){if(p.go||(p.go=Math.hypot(e.clientX-p.x0,e.clientY-p.y0)>3))vzPan(e.clientX-p.x,e.clientY-p.y);}else E.orbitBy(-(e.clientX-p.x)*0.45,(e.clientY-p.y)*0.45);}
    else if(SC.ptr.size===2){const o=[...SC.ptr.entries()].find(([k])=>k!==e.pointerId)[1],d0=Math.hypot(p.x-o.x,p.y-o.y),d1=Math.hypot(e.clientX-o.x,e.clientY-o.y),r=cv.getBoundingClientRect();
      const dr=SC.drift||(SC.drift=[0,0]);dr[0]+=(e.clientX-p.x)/2;dr[1]+=(e.clientY-p.y)/2;vzPan((e.clientX-p.x)/2,(e.clientY-p.y)/2,Math.hypot(dr[0],dr[1])<8);if(d0>10)vzZoomAt(d1/d0,(e.clientX+o.x)/2-r.left,(e.clientY+o.y)/2-r.top);}   // the midpoint moves half as far as one finger; the zoom keeps the point between the fingers
    p.x=e.clientX;p.y=e.clientY;});
  const up=e=>{const t0=SC.ptr.get(e.pointerId),tap=e.type==='pointerup'&&e.pointerType!=='mouse'&&SC.ptr.size===1&&t0&&!t0.far;SC.ptr.delete(e.pointerId);
    if(tap){scHover(e);SC.tapT=setTimeout(()=>{if(SC.hoverEl)SC.hoverEl.classList.add('hidden');},CONFIG.viewer.tapMs);}   // V5b part 2: a tap names the structure, as hover does with a mouse (a phone shows few labels)
    SC.drift=null;scSave();if(!SC.ptr.size){scOverlay();if(SC.moved){SC.moved=false;vzSay(STR.vw.moved);}}};cv.addEventListener('pointerup',up);cv.addEventListener('pointercancel',up);   // G-Eng r2: the drag hold ends — labels placed off the model again
  cv.addEventListener('pointerleave',e=>{if(e.pointerType==='mouse'&&SC.hoverEl)SC.hoverEl.classList.add('hidden');});
  cv.addEventListener('wheel',e=>{if(!SC.eng)return;e.preventDefault();const r=cv.getBoundingClientRect();vzZoomAt(Math.exp(-e.deltaY*0.0015),e.clientX-r.left,e.clientY-r.top);clearTimeout(SC.wt);SC.wt=setTimeout(scSave,200);},{passive:false});   // VPZ: zooms about the cursor
  cv.addEventListener('dblclick',e=>{const E=SC.eng;if(!E)return;clearTimeout(SC.tapT);if(SC.hoverEl)SC.hoverEl.classList.add('hidden');if(SC.drill&&SC.drill.home){scDrillHome();return;}   // in a drill: back to its start view (G-Eng)
    const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;if(E.pick(x,y)){vzZoomAt(CONFIG.viewer.pan.dbl,x,y);vzPan(r.width/2-x,r.height/2-y);SC.moved=false;scSave();return;}scView('reset');});   // VPZ: on the model ×2 there, and that point comes to the centre (G-A11y #4: a one-pointer way to move — no drag); on empty stage: Reset view
}
function scDrillHome(){const h=SC.drill&&SC.drill.home,E=SC.eng;if(!h||!E)return;if(E.setTarget)E.setTarget(null);const S=scCur(),st=S&&SC.st[S.id];if(S&&SC.chips.length){const s=E.state();E.setScene(S,{...s,layersOn:{...h.layersOn},opac:{}});st.focus=null;}E.view(h.az,h.el,h.zoom);scSave();if(S)scLaySync(S);}   // FVC: Start view also brings back every layer the chips hid
/* VPZ (D-136): pan + zoom-to-point. Pure math (appTests): fr = the engine's frustum {l,r,t,b,W,H} in camera-plane units about its target. */
function vzPivot(fr,z0,z1,sx,sy){const k=1-z0/z1;return [(fr.l+sx/fr.W*(fr.r-fr.l))*k,(fr.t-sy/fr.H*(fr.t-fr.b))*k];}   // the target move that keeps the point under (sx, sy) still while the zoom goes z0 → z1
function vzPx(fr,dx,dy){const u=(fr.r-fr.l)/fr.W;return [-dx*u,dy*u];}   // a drag of (dx, dy) px: the model follows the finger
function vzClamp(b,W,H,f){const ax=(l,r,S)=>{const need=f*Math.min(r-l,S),ov=Math.min(r,S)-Math.max(l,0);return ov>=need-0.5?0:((l+r)/2<S/2?1:-1)*(need-ov);};return b?[ax(b.l,b.r,W),ax(b.t,b.b,H)]:[0,0];}   // px to move the model so ≥ f of its screen box stays on the stage
function vzPan(dx,dy,quiet){const E=SC.eng;if(!E||!E.frustum||(!dx&&!dy))return;const [du,dv]=vzPx(E.frustum(),dx,dy);E.moveTarget(du,dv);vzKeep();if(!quiet)SC.moved=true;scZoomed();}   // quiet: a pinch's midpoint jitter (G-A11y #5: no "View moved" after a pure zoom)   // st.zoomed: a moved view is the learner's own — no refit (draft §3.7)
function vzZoomAt(f,sx,sy){const E=SC.eng;if(!E||!E.frustum){if(E)E.zoomBy(f);scZoomed();return;}const z0=E.state().zoom,[lo,hi]=E.zoomLimits,z1=Math.max(lo,Math.min(hi,z0*f));scZoomed();if(Math.abs(z1-z0)<1e-9)return;
  const fr=E.frustum();if(sx==null){sx=fr.W/2;sy=fr.H/2;}const [du,dv]=vzPivot(fr,z0,z1,sx,sy);E.moveTarget(du,dv);E.zoomBy(z1/z0);vzKeep();
  dlog('viewer','zoom',z0.toFixed(2),'→',z1.toFixed(2),'pivot',Math.round(sx)+','+Math.round(sy),'target',E.state().tgt.map(v=>v.toFixed(3)).join(' '));}
function vzKeep(){const E=SC.eng,b=E.screenBox&&E.screenBox();if(!b)return;const [cx,cy]=vzClamp(b,b.W,b.H,CONFIG.viewer.pan.minIn);if(!cx&&!cy)return;const [du,dv]=vzPx(E.frustum(),cx,cy);E.moveTarget(du,dv);dlog('viewer','clamp hit',Math.round(cx),Math.round(cy),'target',E.state().tgt.map(v=>v.toFixed(3)).join(' '));}
function vzSay(s){const l=$('#vwLive');if(!l)return;l.textContent='';setTimeout(()=>{l.textContent=s;},30);}
/* degrees the camera has turned away from the cut face (a loft has one at each end, a curved loft one on each side (V5d), a sac one at −y) */
const scFold=S=>S.parts.some(p=>p.kind==='loft'&&(p.path||{}).kind==='curved');   // V5d: a folding midline slice
const scWide=S=>S.parts.some(p=>p.kind==='form')||!S.orient&&S.parts.some(p=>p.kind==='loft')&&S.days.every(k=>k.drawn==='illustrative');   // V5e: a whole body, or a body slice drawn at one size, fills a phone's stage, so its subjects get the same wider search for a spot
const scSliceSay=S=>scFold(S)?STR.vw.midSlice+' ':scWide(S)&&!S.parts.some(p=>p.kind==='form')?STR.vw.crossSlice+' ':'';   // said before the view: which way the slice runs (V5e: across the body)
function scOffCut(S,az){const d=t=>Math.abs(((az-t+540)%360+360)%360-180);if(scFold(S))return Math.min(d(-90),d(90));return S.parts.some(p=>p.kind==='loft')?Math.min(d(0),d(180)):d(-90);}
function scHover(e){const E=SC.eng,el=SC.hoverEl,S=scCur();if(!E||!el||!S||SC.drill||lvMute()||(SC.runOff&&scPage()))return;   // hover names a structure: never in a drill (it would answer it)
  const r=SC.canvas.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top,id=E.pick(x,y);
  if(!id){el.classList.add('hidden');return;}const l=S.layers.find(q=>q.id===id);el.textContent=l?l.label:id;el.classList.remove('hidden');
  el.style.transform=`translate(${Math.round(Math.min(x+14,r.width-el.offsetWidth-6))}px,${Math.round(Math.max(6,y-el.offsetHeight-10))}px)`;}
/* V5c: where Reset view goes — a scene with a fixed pair cut (scene-spec §3 `cut.pair`) faces its section while the cut is on */
const SC_FACE=[180,20];
function scPairOn(S){const E=SC.eng;return !!(S&&S.cut&&S.cut.pair>0&&E&&E.state().cut.on);}
function scHome(S){return scPairOn(S)?{azimuth_deg:SC_FACE[0],elevation_deg:SC_FACE[1]}:S.camera;}
function scView(k,say){const S=scCur(),E=SC.eng;if(!S||!E)return;if(k==='reset'&&lvNow()){lvReset();return;}const c=scHome(S),V={three:[c.azimuth_deg,c.elevation_deg],top:[-90,89],side:[S.orient&&S.parts.some(p=>p.kind==='loft')?0:-90,0],cut:null,reset:[c.azimuth_deg,c.elevation_deg]}[k];
  let t=V;if(k==='cut'){const cu=E.state().cut;t=cu.axis==='x'?[180,20]:[-90,20];}
  if(k==='reset'&&!SC.drill&&(E.state().cut.slab_mm||0)!==(S.cut.slab_mm||0))E.setCut({slab_mm:S.cut.slab_mm});   // a link's thin cut goes back to the scene's own thickness
  if(k==='reset'&&SC.st[S.id]){clearTimeout(SC.kt);SC.st[S.id].zoomed=false;SC.st[S.id].camFit=false;if(scFitOk(S))scFit(S);if(!SC.drill)E.setShift(scShift0(S));vzSay(say||STR.vw.resetDone);if(document.activeElement===$('#vwReset'))$('#vwStage').focus({preventScroll:true});}   // G-A11y #1: the chip hides — focus stays in the viewer   // Reset view: back to the start framing for this stage size (+ VPZ: the target goes home)
  const z=k==='reset'?scZoom0(S):null,s0=E.state(),g0=k==='reset'&&s0.tgt&&E.setTarget?s0.tgt:null;if(motionReduced()){if(g0)E.setTarget(null);E.view(t[0],t[1],z);scSave();return;}
  const a0=s0.az,e0=s0.el,da=((t[0]-a0+540)%360)-180,de=t[1]-e0,z0=s0.zoom,T0=performance.now(),dur=CONFIG.viewer.tweenMs;
  const step=n=>{const u=Math.min(1,(n-T0)/dur),k2=u*u*(3-2*u);if(g0)E.setTarget(u<1?g0.map(v=>v*(1-k2)):null);E.view(a0+da*k2,e0+de*k2,z!=null?z0+(z-z0)*k2:null);if(u<1)requestAnimationFrame(step);else scSave();};requestAnimationFrame(step);}
function scPlay(){const S=scCur();if(!S)return;if(SC.playing){scStop();return;}const tr=scTr(),K=tr?tr.steps.map(day=>({day})):S.days,d1=K[K.length-1].day;let d=SC.st[S.id].day;if(d>=d1-0.05)d=K[0].day;   // V3: a trace plays its path (reduced motion: path key to key)
  const b=$('#vwPlay');if(b){b.innerHTML=icon('pause',20);b.setAttribute('aria-label',STR.vw.pause);}const stp=$('#vwStamp');if(stp)stp.setAttribute('aria-live','off');
  if(motionReduced()){scDay(K.find(k=>k.day>=d-0.01).day);SC.playing=setInterval(()=>{if(scCur()!==S){scStop();return;}const cur=SC.st[S.id].day,n=K.find(k=>k.day>cur+0.01);if(!n){scStop();return;}scDay(n.day);},CONFIG.viewer.stepMs);return;}
  let t0=performance.now(),dd=d;scDay(dd);const tick=n=>{if(!SC.playing)return;if(scCur()!==S){scStop();return;}dd=scPlayAt(K,d,Math.max(0,n-t0)/1000);if(dd>=d1){scDay(d1);scStop();return;}scDay(dd);SC.playing=requestAnimationFrame(tick);};SC.playing=requestAnimationFrame(tick);}
/* V5e: the day `sec` seconds of Play after day d: secPerDay, but at most stepMaxSec from one key day to the next */
function scPlayAt(K,d,sec){const C=CONFIG.viewer;for(let i=1;i<K.length;i++){const a=K[i-1].day,b=K[i].day;if(d>=b-1e-9)continue;const r=Math.min(C.secPerDay,C.stepMaxSec/(b-a)),need=(b-d)*r;if(sec<need)return d+sec/r;sec-=need;d=b;}return K[K.length-1].day;}
/* ◀ ▶ and [ ]: a whole day — in a trace drill, the previous / next key of the path (V3) */
function scStep(d,dir){const tr=scTr();if(!tr)return dir>0?Math.floor(d+1+1e-6):Math.ceil(d-1-1e-6);const k=dir>0?tr.steps.find(x=>x>d+0.01):tr.steps.slice().reverse().find(x=>x<d-0.01);return k??d;}
function scStop(){if(!SC.playing)return;cancelAnimationFrame(SC.playing);clearInterval(SC.playing);SC.playing=0;requestAnimationFrame(()=>scOverlay());const b=$('#vwPlay');if(b){b.innerHTML=icon('play',20);b.setAttribute('aria-label',STR.vw.play);}
  const stp=$('#vwStamp');if(stp){stp.setAttribute('aria-live','polite');const t=stp.innerHTML;stp.innerHTML='';requestAnimationFrame(()=>{stp.innerHTML=t;});}}   // one announcement when Play stops

/* drag the sheet's grip (pointer only — ✕, Settings and Esc do the same by tap, keyboard and screen reader): the sheet follows the finger up to CONFIG.look.sheetMax;
   let go under CONFIG.look.sheetClose of the free height, or tap the grip = closed. The stage above always takes the rest */
document.addEventListener('pointerdown',e=>{const g=e.target.closest('#vwGrip');if(!g||!scSheetCls())return;const y0=e.clientY;let done=false;try{g.setPointerCapture(e.pointerId);}catch(_){}
  const vw=$('#vw'),pn=$('#vwSheet'),h0=pn.offsetHeight,max=parseFloat(vw.style.getPropertyValue('--sheet-max'))||h0,box=max/CONFIG.look.sheetMax;
  const mv=ev=>{const dy=ev.clientY-y0;if(!done&&Math.abs(dy)<8)return;done=SC.dragging=true;SC.sheetH=Math.max(60,Math.min(max,h0-dy));vw.style.setProperty('--sheet-h',SC.sheetH+'px');if(vw.classList.contains('inl'))vw.style.setProperty('--try-h',Math.round(box-SC.sheetH-4)+'px');},
    up=ev=>{g.removeEventListener('pointermove',mv);g.removeEventListener('pointerup',up);g.removeEventListener('pointercancel',up);SC.dragging=false;
      if(!done){if(ev.type==='pointerup')scSheet(false);return;}if(SC.sheetH<box*CONFIG.look.sheetClose)scSheet(false);else{scFoldH();scRefit();cueSoon();}};   // one refit when the finger lifts, not one per move (G-Eng 4)
  g.addEventListener('pointermove',mv);g.addEventListener('pointerup',up);g.addEventListener('pointercancel',up);});
/* Try it, portrait: the sheet belongs to the picture — scroll the picture away and it closes, so it never sits over the text alone */
document.addEventListener('focusin',e=>{if(SC.mode==='try'&&SC.openTry&&$('#vwSheet')&&!e.target.closest('#vw'))scSheet(false);});   // focus never goes under it (2.4.11)
addEventListener('scroll',()=>{if(SC.mode!=='try'||!SC.openTry||SC.tryRaf)return;SC.tryRaf=setTimeout(()=>{SC.tryRaf=0;if(!$('#vw'))return;if(!scSheetCls()){if($('#vw').classList.contains('sh-side'))scFoldH();return;}const r=$('#vwStage')&&$('#vwStage').getBoundingClientRect(),a=lookArea();if(r&&SC.openTry&&(r.bottom<a.top+r.height*.4||r.top>a.top+(a.bot-a.top)*.5))scSheet(false);},80);},{passive:true});
/* Esc closes the sheet first, from anywhere in the viewer; the next Esc is the app's. On the day slider it never drops the focus. */
document.addEventListener('keydown',e=>{if(e.key!=='Escape'||$('dialog[open]')||SC.drill||!scOpen()||!$('#vwSheet'))return;const t=e.target.closest&&e.target.closest('#vw');if(!t)return;e.preventDefault();e.stopImmediatePropagation();const b=$('#vw [data-vw=sheet]');scSheet(false);if(b&&b.getClientRects().length)b.focus({preventScroll:true});},true);
window.addEventListener('resize',()=>{clearTimeout(SC.opT);SC.opT=setTimeout(()=>{scSheetSync();scFoldH();scSheetFocus();},120);});   // debounced (G-Eng r2): no refit during a phone's URL-bar animation
document.addEventListener('click',e=>{
  const b=e.target.closest('[data-vw]');if(!b||!b.closest('#vw'))return;const S=scCur(),E=SC.eng,a=b.dataset.vw;if(!S)return;const st=SC.st[S.id];
  if(a==='relaunch'){try{SC.eng&&SC.eng.dispose();}catch(_){}SC.eng=null;if(SC.canvas)SC.canvas.remove();SC.canvas=null;SC.cur=null;render();return;}
  if(a==='disc'){const o=b.getAttribute('aria-expanded')!=='true';b.setAttribute('aria-expanded',o);SC.discOpen=o;scOverlay();return;}
  if(a==='tab'){SC.tab=b.dataset.t;$('#vw').dataset.tab=SC.tab;$$('.vw-tabs [data-t]').forEach(x=>x.setAttribute('aria-selected',x===b));roveSync();cueSoon();return;}
  if(a==='dprev'||a==='dnext'){scStop();scDay(scStep(st.day,a==='dnext'?1:-1));return;}
  if(a==='play'){scPlay();return;}
  if(a==='sheet'){scSheet(b.getAttribute('aria-expanded')!=='true');return;}
  if(a==='sheetx'){scSheet(false);return;}
  if(a==='ssize'){SC.sheetH=b.dataset.big==='1'?null:1e4;scFoldH();scRefit();return;}   // the same as dragging the grip (2.5.7)
  if(a==='dfold'){scDockFold(!scDockFolded());return;}
  if(!E)return;
  if(SC.meas&&['see','show','focus','lreset','layer','chip','cut','axis'].includes(a))return;   // V6 (G-Eng): while Measure runs (?debug), the engine holds another scene
  if(a==='see'||a==='show'||a==='focus'||a==='lreset'){scLayDo(S,a,b.dataset.l);return;}   // V6
  if(a==='chip'&&SC.held===b){SC.held=null;return;}   // the tap that ends a hold
  if(a==='seem'){SC.seem=!SC.seem;b.setAttribute('aria-pressed',SC.seem);return;}   // a Check has no settings sheet: while this is on, a tap on a layer = see-through (2.5.7, G-A11y)
  if(a==='chip'&&SC.seem&&SC.drill){scChipSee(b);return;}
  if(a==='chip'&&!b.hasAttribute('data-guide')){scLayDo(S,'show',b.dataset.l);return;}
  if(a==='layer'||a==='chip'){E.setLayer(b.dataset.l,!scOn(S,st,b.dataset.l));scSave();scLaySync(S);return;}
  if(a==='labels'){SC.labels=!SC.labels;if(SC.st[S.id])delete SC.st[S.id].lbl;b.setAttribute('aria-checked',SC.labels);scOverlay();return;}
  if(a==='cut'){const on=b.getAttribute('aria-checked')!=='true';b.setAttribute('aria-checked',on);E.setCut({on});const cs=$('#vwCut');if(cs)cs.disabled=!on;if(S.cut.pair>0){scSave();scView('reset',on?STR.vw.cutPair(S.cut.pair):STR.vw.cutOff);return;}scSave();return;}
  if(a==='axis'){E.setCut({axis:b.dataset.a});const cs=$('#vwCut');if(cs)cs.setAttribute('aria-valuetext',STR.vw.cutText(b.dataset.a,+cs.value));$$('[data-vw=axis]').forEach(x=>x.setAttribute('aria-current',x===b));scSave();return;}
  if(a==='view'){scView(b.dataset.v);return;} if(a==='zin'){vzZoomAt(1.25);scSave();return;} if(a==='zout'){vzZoomAt(0.8);scSave();return;}   // VPZ: about the stage centre
  if(a==='turn'){const d=b.dataset.d,T=CONFIG.viewer.turn;E.orbitBy(d==='l'?-T.az:d==='r'?T.az:0,d==='u'?T.el:d==='d'?-T.el:0);scSave();return;}
  if(a==='dreset'){scDrillHome();return;}
  if(a==='lose'){const okL=E.loseContext(800);$('#vwMeasMsg').textContent=okL?STR.vw.loseOk:STR.vw.loseNo;return;}
  if(a==='measure'){scMeasure();return;} if(a==='dbgbox'){SC.dbgBoxes=!SC.dbgBoxes;E.setDebug(SC.dbgBoxes);return;}
  if(a==='camcopy'){sdCopy(location.origin+location.pathname+'#'+scCamHash(),STR.vw.camCopied);return;}
  if(a==='mcopy'){const t=$('#vwMeasOut');navigator.clipboard.writeText(t.value).then(()=>{$('#vwMeasMsg').textContent=STR.copied;},()=>{t.select();$('#vwMeasMsg').textContent=STR.copyFail;});}
});
document.addEventListener('input',e=>{if(e.target.id==='vwDay'){scStop();clearTimeout(SC.scrub);SC.scrub=setTimeout(()=>{SC.scrub=0;if(SC.eng&&scCur())scOverlay();},150);scDay(+e.target.value);}   /* V5d: the full label search waits until the slider rests (EDIT: 150 ms) */
  
  else if(e.target.id==='vwCut'&&SC.eng){SC.eng.setCut({at:+e.target.value});e.target.setAttribute('aria-valuetext',STR.vw.cutText(SC.eng.state().cut.axis,+e.target.value));scSave();}});
document.addEventListener('keydown',e=>{
  if(!scCur()||!SC.eng||$('dialog[open]'))return;if(e.ctrlKey||e.metaKey||e.altKey)return;   // browser shortcuts stay the browser's (G-Eng)
  if(!e.target.closest||!e.target.closest('#vw')||e.target.matches('input:not([type=range]),textarea,select'))return;   // keys only while focus is in the viewer (WCAG 2.1.4)
  const k=e.key,S=scCur(),st=S&&SC.st[S.id],onStage=e.target.id==='vwStage';if(!st)return;
  if(lvLock()&&['[',']',' ','l','L','c','C','s','S'].includes(k)){if(!e.target.matches('button')||k!==' '){e.preventDefault();vzSay(STR.lv.locked);}return;}   // LEC1a: held until the reveal; turn and zoom stay free
  {const cb=e.target.closest('[data-vw=chip]');if(cb&&(k==='s'||k==='S')){e.preventDefault();scChipSee(cb);return;}}   // FVC: hold = S on the keyboard
  if(SC.runOff&&scPage()&&!SC.drill&&['l','L','c','C'].includes(k))return;
  if(SC.drill&&(scTr()?['l','L','c','C','0']:['[',']',' ','l','L','c','C','0']).includes(k))return;   // a drill keeps its day, cut and labels (the answer must not be one key away); a trace scrubs its day (V3)
  if(k==='['){e.preventDefault();scStop();scDay(scStep(st.day,-1));}else if(k===']'){e.preventDefault();scStop();scDay(scStep(st.day,1));}
  else if(k===' '&&!e.target.matches('button')){e.preventDefault();scPlay();}
  else if(onStage&&k.startsWith('Arrow')&&e.shiftKey){e.preventDefault();const P=CONFIG.viewer.pan.keyPx;vzPan(k==='ArrowLeft'?-P:k==='ArrowRight'?P:0,k==='ArrowUp'?-P:k==='ArrowDown'?P:0);scSave();clearTimeout(SC.kt);SC.kt=setTimeout(()=>{SC.moved=false;vzSay(STR.vw.moved);},CONFIG.viewer.pan.sayMs);}   // VPZ: Shift+arrows move the model that way
  else if(onStage&&k.startsWith('Arrow')){e.preventDefault();SC.eng.orbitBy(k==='ArrowLeft'?-10:k==='ArrowRight'?10:0,k==='ArrowUp'?8:k==='ArrowDown'?-8:0);scSave();}
  else if(k==='+'||k==='='){vzZoomAt(1.25);scSave();}else if(k==='-'){vzZoomAt(0.8);scSave();}else if(k==='0'){scView('reset');}
  else if(k==='l'||k==='L'){$('[data-vw=labels]')?.click();}else if(k==='c'||k==='C'){$('[data-vw=cut]')?.click();}
});

/* leaving a scene (Back, nav, a link) stops Play + Measure before the router reads the new address (listener added before routerStart) */
function scLeave(){const r=parseHash(location.hash);if(r.name==='scene'&&r.id===SC.viewing||(r.name==='card'||r.name==='pack')&&r.raw===ROUTE.raw)return;   // GAN: a sheet that opens or closes over a card leaves its 3D running
  if(!(SC.lec&&r.name==='scene'&&r.id===SC.lec.scene))lvClose();if(r.name!=='card')SC.inline=null;SC.openTry=false;scStop();if(SC.meas)SC.meas=2;if(SC.ro){SC.ro.disconnect();SC.ro=null;}}
addEventListener('hashchange',scLeave);addEventListener('popstate',scLeave);

/* ---------- ?debug=viewer › Measure fps (owner's phone → pipeline reference §2, H8, C4) ---------- */
async function scMeasure(){
  const E=SC.eng,S0=scCur(),out=$('#vwMeasOut'),btn=$('#vwMeas');if(!E||!SC.idx||SC.meas)return;SC.meas=1;btn.disabled=true;
  const keep=E.state(),lines=[],wait=ms=>new Promise(r=>setTimeout(r,ms)),C=CONFIG.viewer.measure,cp=$('[data-vw=mcopy]'),msg=$('#vwMeasMsg');
  const total=SC.idx.scenes.length+C.stress.length;let n=0;if(cp)cp.disabled=true;   // Copy only once the run is done
  const stat=ft=>{const s=ft.slice(C.warmFrames).sort((a,b)=>a-b);if(!s.length)return {avg:0,p5:0,n:0};const avg=1000*s.length/s.reduce((a,b)=>a+b,0),p95=s[Math.floor(s.length*0.95)];return {avg:+avg.toFixed(1),p5:+(1000/p95).toFixed(1),n:s.length};};
  const left=()=>SC.meas===2||scCur()!==S0;
  const phase=async(name)=>{if(left())throw new Error('left');n++;if(msg)msg.textContent=STR.vw.measStep(n,total);out.value=lines.concat(STR.vw.measuring(name)).join('\n');E.continuous(true,C.orbitDegPerS);await wait(C.phaseMs);const r=stat(E.frameTimes()),i=E.info();E.continuous(false);
    lines.push(`${name}: ${r.avg} fps avg · ${r.p5} fps (5th pct) · ${i.triangles} tris · ${i.calls} calls`);out.value=lines.join('\n');return r;};
  lines.push(`Biology Studio v${APP.v} · ${new Date().toISOString().slice(0,16)} · ${DEV.cls} ${DEV.input} · screen ${screen.width}×${screen.height} @${devicePixelRatio} · canvas ${E.info().px} (dpr cap ${CONFIG.viewer.dprCap})`,
    `GPU ${E.gpu()} · three r${SC.mod.REVISION}`,navigator.userAgent);
  let aborted=false;
  try{for(const s of SC.idx.scenes){const S=await scFile(s.id);E.setScene(S,{day:(S.days[0].day+S.days[S.days.length-1].day)/2});await wait(300);await phase(s.id);}
    E.setScene(S0,keep);for(const n of C.stress){E.setStress(n);await wait(300);await phase(S0.id+' + '+Math.round(n/1000)+'k stress');}}
  catch(e){aborted=true;lines.push(STR.vw.measStopped(e&&e.message||String(e)));out.value=lines.join('\n');console.error('[viewer] measure',e);}   // never stop silently
  finally{E.continuous(false);E.setStress(0);SC.meas=0;if(cp)cp.disabled=false;if(msg)msg.textContent=aborted?'':STR.vw.measReady;
    if(!aborted&&scCur()===S0){E.setScene(S0,keep);btn.disabled=false;lines.push(STR.vw.measDone);out.value=lines.join('\n');scOverlay();}
    else{SC.cur=null;if(scCur())render();}}   // moved on mid-run: the next mount rebuilds its own scene (G-Eng)
}
/* D-087: day labels never touch — big text or a narrow slider hides the ones that would (the current day and the ends first) */
/* V5a part 2 (G-Eng): one test for 'a loft scene with no disc or notochord' — it already is a cross-section, so no cut (a saved cut is switched off) */
function scLofty(S){const P=(S&&S.parts)||[];return P.some(p=>p.kind==='loft'||p.kind==='sac'||p.kind==='form')&&!P.some(p=>p.kind==='disc'||p.kind==='notochord');}   // V5e: a whole body (form) is never cut   // V5b: a sac scene is already cut open — no cut either
/* with the tabs hidden (tablet landscape, bigger text) every section shows: they are regions then, not tab panels */
function vwRoles(){const t=$('.vw-tabs'),on=t&&t.getClientRects().length;$$('.vw-sec').forEach(s=>{const r=on?'tabpanel':'region';if(s.getAttribute('role')!==r)s.setAttribute('role',r);});}
addEventListener('resize',()=>requestAnimationFrame(vwRoles));
function vwKeysFit(){vwRoles();$$('.vw-keys').forEach(k=>{if(!k._ro&&typeof ResizeObserver==='function'){let w=k.offsetWidth;k._ro=new ResizeObserver(()=>{if(k.offsetWidth&&k.offsetWidth!==w){w=k.offsetWidth;requestAnimationFrame(vwKeysFit);}});k._ro.observe(k);}   // V5a part 2: re-fit when the slider's width changes (sheet opens, panel reflows) - set before the hidden-row return (G-A11y)
  const sp=[...k.children];if(!sp.length||!k.getClientRects().length||!k.offsetWidth)return;sp.forEach(x=>x.classList.remove('kh'));
  const r=x=>x.getBoundingClientRect(),keep=[];const pri=sp.slice().sort((a,b)=>(b.classList.contains('on')-a.classList.contains('on'))||((b===sp[0]||b===sp[sp.length-1])-(a===sp[0]||a===sp[sp.length-1])));
  const G=CONFIG.viewer.keyGap||12;pri.forEach(x=>{const q=r(x);if(keep.some(o=>q.left<o.right+G&&q.right>o.left-G))x.classList.add('kh');else keep.push(q);});});}   // EDIT: CONFIG.viewer.keyGap
addEventListener('resize',()=>setTimeout(vwKeysFit,120));
let vwScrollRaf=0;addEventListener('scroll',()=>{if(vwScrollRaf||!SC.ready||!$('#vwStage'))return;vwScrollRaf=setTimeout(()=>{vwScrollRaf=0;const st=$('#vwStage'),h=$('header.top');if(!st||!h)return;
  const c=Math.min(st.clientHeight,Math.max(0,h.getBoundingClientRect().bottom-st.getBoundingClientRect().top));if(Math.abs(c-(SC.cov||0))>=1)scOverlay();},40);},{passive:true});   // a timer, not rAF: rAF stalls in a background tab and lagged one scroll behind   // V5a part 2: labels move out from under the header as the page scrolls
try{document.fonts&&document.fonts.ready.then(()=>vwKeysFit());}catch(_){}
if(typeof onDevice==='function')onDevice(()=>setTimeout(()=>{vwKeysFit();scSheetSync();scFoldH();scSheetFocus();},120));   // V4 (G-Eng): a class change (rotation) re-measures the folded stage
