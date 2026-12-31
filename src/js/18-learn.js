/* Biology Studio — learning core (L1): card list #cards · card reader #card=<id> · Remember deck #deck · Today's review queue.
   Owner docs: docs/card-spec.md §7 (how the reader uses a card), build/design-plan.md §2 (Card row) + §4.8, master plan §9; RULES B4, A1, C13, H1, H5.
   Statuses (B4): Read (card open CONFIG.learn.readMs) → Understood (its Check passed: every question right in one run) → Can explain (self-check after Understood).
   Remember deck: each card's remember[] prompts join on Read; spacing CONFIG.learn.deckDays (1 · 3 · 7 days). Saved in IndexedDB `biostudio` (state.cards, state.deck — add-only, A1).
   Try it = the card's scene in the V1 viewer, inline (13-viewer.js scViewer(…,{inline:true})); a card with no scene yet shows "Coming soon" (D-058). Watch it = "Coming soon" until a play file links the card (L3, 23-player.js plWatchHtml: a primer part or an idea's check_by opens that idea).
   Layout per class (C13): phone = 3D on top, text below · phone landscape = 3D │ text · tablet portrait = 3D on top, text at reading width ·
   tablet landscape = 3D │ text · desktop = 3D │ text │ card rail. Partial repaints (check, level, explain) keep the 3D, scroll and focus.
   V2 drills (card-spec §2a, D-054): a Check question may be a 3D drill driven by the card's scene — rotate · day · label use the live inline
   viewer (in the Check on phone/tablet portrait; in the sticky 3D column beside it on the two-pane classes), frames · folded use stills of the
   same engine. Try it gets its own view back when the drill ends. Every drill has a text alternative (alt, frame/item texts, rotate in words).
   L1F (D-053, D-056): while a Check run is open the card text folds away (class ck-on on #lnCard; *Read again* ends the run unscored);
   Sources = the sections + registry sources a card cites (sources.json names); More only when it has facts; Remember says *Due tomorrow*.
   L2 (D-070): a card opened from a lesson (#card=<id>&lesson=<ch>) shows the lesson bar in its head + a short one at the end (20-lessons.js lsBarPaint);
   #deck=go (Today · On the go) caps the session at CONFIG.today.goPrompts. lnTodayHtml = the Cards box only (the plans are lsTodayHtml).
   EDIT: words in STR.ln (STR.ln.dr for drills); settings in CONFIG.learn; card data in content/<book>/cards/ (never in code). */
'use strict';
const LN={idx:null,err:null,ck:{},ex:{},open:{},gone:new Set(),readT:0,deck:null,keep:null,drillKey:null,snap:{},
  view:'chapter',filt:{st:'',ch:'',tier:'',has3d:false}};   // gone = cards that failed to load (kept apart so the reader retries, G-Eng); view/filt: U3 #cards switch + Filters sheet, nothing saved (A1)
const DAY=864e5;
const lnDay0=t=>{const d=new Date(t);d.setHours(0,0,0,0);return d.getTime();};
const lnAddDays=(t,n)=>{const d=new Date(lnDay0(t));d.setDate(d.getDate()+n);return d.getTime();};
const lnDayLabel=t=>{const d0=lnDay0(Date.now());return t<=d0?STR.ln.todayW:t<=d0+DAY+36e5?STR.ln.tomorrow:STR.ln.day(t);};

/* ---------- data ---------- */
const lnVisible=m=>m&&m.status!=='retired'&&(CONFIG.learn.show.includes(m.status)||FLAGS.test);
function lnLoad(){return cdIndex().then(j=>{LN.idx=j;return j;}).catch(e=>{LN.err=e.message;throw e;});}
const lnList=()=>LN.idx?LN.idx.cards.filter(lnVisible):[];
async function lnCard(id){const c=await cdCard(id);LN.open[id]=c;LN.gone.delete(id);return c;}
const lnShuffle=a=>{const r=a.slice();for(let i=r.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[r[i],r[j]]=[r[j],r[i]];}return r;};

/* ---------- statuses (B4) ---------- */
const lnRec=id=>state.cards[id]||(state.cards[id]={checks:0,best:0,t:0});
function lnStatus(id){const c=state.cards[id];return !c?'none':c.exp?'exp':c.und?'und':c.read?'read':'none';}
function lnSet(id,k){const c=lnRec(id);if(c[k])return false;c[k]=Date.now();c.t=c[k];dlog('learn',id,k);stSave();return true;}
/* a ring that fills by step (0 · ⅓ · ⅔ · full) + the word: shape and text, never colour alone (H5); SVG, so no font can drop it */
const lnPie=s=>{const f={none:0,read:1/3,und:2/3,exp:1}[s],a=f*2*Math.PI,x=(7+6*Math.sin(a)).toFixed(2),y=(7-6*Math.cos(a)).toFixed(2);
  return `<svg class="ln-pie" viewBox="0 0 14 14" width="14" height="14" aria-hidden="true"><circle cx="7" cy="7" r="6" fill="none" stroke="currentColor" stroke-width="1.6"/>${f>=1?'<circle cx="7" cy="7" r="6" fill="currentColor"/>':f>0?`<path d="M7 7V1A6 6 0 ${f>.5?1:0} 1 ${x} ${y}z" fill="currentColor"/>`:''}</svg>`;};
const lnChip=id=>{const s=lnStatus(id);return `<span class="ln-st st-${s}" title="${esc(STR.ln.stHelp[s])}">${lnPie(s)} ${esc(STR.ln.st[s])}</span>`;};

/* ---------- Remember deck ---------- */
function lnDeckAdd(card){const now=Date.now();let n=0;
  for(const r of card.remember||[]){const k=card.id+'#'+r.id;if(!state.deck[k]){state.deck[k]={step:0,due:lnAddDays(now,CONFIG.learn.deckDays[0]),n:0,lapses:0,t:now};n++;}}
  if(n){dlog('learn','deck +',n,card.id);stSave();}return n;}
/* the live deck: prompts of cards a learner can see; once a card is loaded, only the prompts it still has (one filter for Today, Cards and #deck — G-Eng) */
const lnDeckLive=x=>{const m=LN.idx&&LN.idx.cards.find(c=>c.id===x.id);if(LN.idx&&!lnVisible(m))return false;const c=LN.open[x.id];return !c||(c.remember||[]).some(r=>r.id===x.r);};
const lnDeckAll=()=>Object.entries(state.deck).map(([k,v])=>({k,id:k.split('#')[0],r:k.split('#')[1],...v})).filter(lnDeckLive);
const lnDeckDue=()=>{const now=Date.now();return lnDeckAll().filter(x=>x.due<=now).sort((a,b)=>a.due-b.due||a.k.localeCompare(b.k));};
const lnNextDue=()=>{const a=lnDeckAll().sort((a,b)=>a.due-b.due);return a.length?a[0].due:null;};
/* got → next step (1 → 3 → 7 → 7 days); not yet → back to step 0 (+1 day) */
function lnDeckGrade(k,ok){const d=state.deck[k];if(!d)return;const D=CONFIG.learn.deckDays,now=Date.now();
  if(ok){d.step=(d.step||0)+1;d.due=lnAddDays(now,D[Math.min(d.step,D.length-1)]);}else{d.step=0;d.due=lnAddDays(now,D[0]);d.lapses=(d.lapses||0)+1;}
  d.n=(d.n||0)+1;d.t=now;dlog('learn','deck',k,ok?'got':'not yet','→',new Date(d.due).toDateString());stSave();}

/* ---------- text helpers ---------- */
const lnLevels=card=>{const L=CONFIG.learn.levels.filter(l=>card.body[l]);for(const l of Object.keys(card.body))if(!L.includes(l))L.push(l);return L;};
const lnLevel=card=>{const L=lnLevels(card),l=state.settings.level;return L.includes(l)?l:L[0];};
const lnFact=(card,id)=>card.facts.find(f=>f.id===id);
/* a sentence keeps its refs as one small inline link-button that opens the facts behind it (cite + mark). Inline in the sentence, so the
   44 px target rule's inline exception applies (WCAG 2.5.8; layout-audit skips inline <a>); Enter and Space both open it. */
function lnRich(card,text,key){let n=0;
  return esc(text).replace(/\s*\[(f\d+(?:\s*,\s*f\d+)*)\]([.,;:!?]?)/g,(m,ids,pu)=>{const k=key+'-'+(n++),list=ids.split(',').map(s=>s.trim());
    return `<a href="#" role="button" class="ln-ref" data-ln="ref" data-k="${k}" aria-expanded="false" aria-controls="lnR-${k}" aria-label="${esc(STR.ln.factsFor(list.map(x=>x.slice(1))))}">${list.map(x=>x.slice(1)).join(',')}</a><span class="ln-refbox hidden" id="lnR-${k}" role="note">${list.map(x=>{const f=lnFact(card,x);return f?`<span>${esc(f.text)} <span class="xs mut">[${lnCite(card,f.cite,f.mark)}]</span> ${lnMark(card,f.mark)}</span>`:'';}).join('')}</span>`.replace(/^/,pu);});}   // punctuation first: the ref and its box follow the sentence (G-A11y)
const lnPlain=t=>stripRefs(t);
/* SR2 (D-115): Book · Research — how a concept card's facts read. Book (default): book sections only, facts beyond the book folded under More.
   Research: every source chip, ✚ facts named "beyond the book", More open. Saved on the device (state.settings.src); #card=…&facts=… for one visit.
   Guide cards (ⓘ, app facts) have no switch and read as Book. No fact is ever removed, and the Check is the same in both. */
const lnSV=card=>card&&card.kind==='guide'?'book':ROUTE.facts||(CONFIG.learn.srcViews.includes(state.settings.src)?state.settings.src:CONFIG.learn.srcView);
const lnCite=(card,c,mark)=>appCite(c)!=null?esc(c):citeHtml(c,mark,{book:lnSV(card)==='book'});
const lnLvHelp=l=>(STR.ln.lvHelp&&STR.ln.lvHelp[l])||STR.ln.levelHelp;
const lnSVSeg=sv=>`<div class="seg ln-sv" role="group" aria-label="${esc(STR.ln.srcV)}" aria-describedby="lnSvH">${CONFIG.learn.srcViews.map(k=>`<button type="button" data-ln="srcv" data-v="${k}" aria-current="${k===sv}">${esc(STR.ln.srcVs[k])}</button>`).join('')}</div>`;
/* switch the view in place: the card's text parts redraw; the 3D, the Check, scroll and focus stay (like the Level switch) */
function lnSVPaint(card){const sv=lnSV(card),set=(s,h)=>{const e=$(s);if(e)e.innerHTML=h;},c=$('#lnCard');
  if(c){c.classList.toggle('src-book',sv==='book');c.classList.toggle('src-research',sv==='research');}
  $$('.ln-sv [data-v]').forEach(x=>x.setAttribute('aria-current',x.dataset.v===sv));set('#lnSvH',esc(STR.ln.srcVHelp[sv]));
  set('#lnBody',lnBodyHtml(card,lnLevel(card)));if(card.adult)set('#lnAdultP',lnRich(card,card.adult,'adult'));if(card.clinical)set('#lnClinP',lnRich(card,card.clinical,'clin'));
  if(card.misconceptions.length)set('#lnMis',lnMisHtml(card));const mo=$('#lnMore');if(mo)mo.outerHTML=lnMoreHtml(card);set('#lnSrc',lnSrcHtml(card));
  if(LN.ex[card.id]&&LN.ex[card.id].shown)lnPaint('expl');}
const lnMark=(card,m)=>!m?'':`<b class="mark" role="img" aria-label="${esc(STR.gn.markSay[m]||'')}" title="${esc(STR.marks[m]||'')}"${m==='✚'&&lnSV(card)==='research'?' aria-hidden="true"':''}>${esc(m)}</b>${m==='✚'&&lnSV(card)==='research'?` <span class="xs src-beyond">${esc(STR.ln.beyond)}</span>`:''}`;
const lnFactLi=(card,full)=>f=>`<li><span>${esc(f.text)}</span> <span class="xs mut">[${full&&appCite(f.cite)==null?citeHtml(f.cite,f.mark):lnCite(card,f.cite,f.mark)}]</span> ${lnMark(card,f.mark)}${f.decision?` <span class="xs mut">${esc(f.decision)}</span>`:''}</li>`;

/* ---------- #cards ---------- */
/* U3 (D-087, P3/P4/P5): compact rows (icon left, title + mono id stacked, chevron) · By chapter/By status switch + a Filters sheet
   (status, chapter, tier, has 3D — tier/has-3D read MAPD/SC.idx, never the full card, so #cards never preloads every card) ·
   a slim 4-segment progress bar (no chip pills) · a "Due + continue" snap row above the list. LN.view/LN.filt: ephemeral (A1). */
const lnHas3d=id=>SC.idx?scenesFor(id).length>0:null;   // null = scene index not loaded yet (has-3D filter/badge skip it till then)
function lnCardsFiltered(L){const f=LN.filt;
  return L.filter(c=>{if(f.st&&lnStatus(c.id)!==f.st)return false;if(f.ch&&c.id.slice(0,3)!==f.ch)return false;
    if(f.tier){const m=MAPD.byId&&MAPD.byId[c.id];if(!m||m.tier!==f.tier)return false;}
    if(f.has3d&&!lnHas3d(c.id))return false;return true;});}
const lnRowC=c=>{const s=lnStatus(c.id);return `<button type="button" class="lrow ln-row ln-rowc" data-ri data-go="card=${esc(c.id)}">
  <span class="ln-ic" aria-hidden="true">${lnPie(s)}</span><span class="sr">${esc(STR.ln.st[s])}</span>
  <span class="ln-rt"><span class="nm">${esc(c.title)}</span><span class="id">${esc(c.id)}</span></span>${icon('fwd',18)}</button>`;};
/* the list + progress + snap row + switch (everything but the dialog) — repainted alone so an open Filters sheet survives a filter/view change */
function lnCardsBodyHtml(){
  const L=lnList(),cnt={none:0,read:0,und:0,exp:0};L.forEach(c=>cnt[lnStatus(c.id)]++);
  const F=LN.filt,view=LN.view,FL=lnCardsFiltered(L);
  const groups={};
  if(view==='status'){for(const s of['none','read','und','exp'])groups[s]=FL.filter(c=>lnStatus(c.id)===s);}
  else for(const c of FL){const g=c.id.slice(0,3);(groups[g]||(groups[g]=[])).push(c);}
  const order=view==='status'?['none','read','und','exp'].filter(s=>groups[s].length)
    :CONFIG.learn.groups.filter(g=>groups[g]).concat(Object.keys(groups).filter(g=>!CONFIG.learn.groups.includes(g)).sort());
  const due=lnDeckDue(),dueIds=[...new Set(due.map(x=>x.id))],all=lnDeckAll().length;
  const cur=state.last.card&&L.find(c=>c.id===state.last.card&&lnStatus(c.id)!=='exp');
  const nuIds=[...(cur?[cur.id]:[]),...dueIds.filter(id=>!cur||id!==cur.id)].slice(0,8);
  const nuCard=id=>{const c=L.find(x=>x.id===id);if(!c)return'';const m=MAPD.byId&&MAPD.byId[id],nm=(cur&&id===cur.id?STR.ln.today.cont+': ':'')+c.title;
    return `<button type="button" class="nu-card" data-go="card=${esc(id)}"><span class="sw L-${esc(m?m.layer:'none')}" aria-hidden="true"></span><span class="nm">${esc(nm)}</span><span class="id">${esc(id)}</span></button>`;};
  const activeF=(F.st?1:0)+(F.ch?1:0)+(F.tier?1:0)+(F.has3d?1:0);
  return `<div class="t-only"><p class="mut ln-lead">${esc(STR.ln.cardsLead)}</p>
  <section class="card ln-sum" aria-labelledby="lnSumT"><h2 id="lnSumT">${esc(STR.ln.progressT)}</h2>
    <div class="ln-bar" role="img" aria-label="${esc(['none','read','und','exp'].map(s=>cnt[s]+' '+STR.ln.st[s]).join(', '))}">${['none','read','und','exp'].map(s=>cnt[s]?`<span class="b-${s}" style="width:${cnt[s]/L.length*100}%"></span>`:'').join('')}</div>
    <ul class="ln-bar-key">${['none','read','und','exp'].map(s=>`<li><span class="ln-ic" aria-hidden="true">${lnPie(s)}</span><span class="sm">${esc(STR.ln.st[s])}</span> <b>${cnt[s]}</b></li>`).join('')}</ul>
    <h3 class="sm">${esc(STR.ln.deckT)}</h3><p class="sm">${esc(all?(due.length?STR.ln.due(due.length):STR.ln.dueNone):STR.ln.deckEmpty)}</p>
    ${all?`<button type="button" class="btn${due.length?' pri':''}" data-go="deck">${esc(due.length?STR.ln.deckStart(due.length):STR.ln.deckT)}</button>`:''}</section>
  <section class="card td-nextup"><h2>${esc(STR.ln.dueContT)}</h2>
    ${nuIds.length?`<div class="snap">${nuIds.map(nuCard).join('')}</div>`:`<p class="mut sm">${esc(STR.ln.dueContNone)}</p>`}</section>
  <div class="row ln-tools">
    <div class="seg" role="group" aria-label="${esc(STR.ln.viewGroup)}"><button type="button" data-ln="view" data-v="chapter" aria-current="${view==='chapter'}">${esc(STR.ln.viewChapter)}</button><button type="button" data-ln="view" data-v="status" aria-current="${view==='status'}">${esc(STR.ln.viewStatus)}</button></div>
    <span class="sp"></span><button type="button" class="btn${activeF?' pri':''}" data-ln="filtopen" aria-haspopup="dialog">${esc(STR.ln.filtBtn(activeF))}</button>
  </div></div>
  <div class="ln-list" data-rove="pick">${FL.length?order.map(g=>{const label=view==='status'?STR.ln.st[g]:(STR.ln.groups[g]||STR.ln.groupOf(g));
      return `<section class="card ln-grp" aria-labelledby="lnG-${esc(g)}"><h2 id="lnG-${esc(g)}">${esc(label)}</h2>${view==='chapter'?plEntryHost('learn',g):''}${groups[g].map(lnRowC).join('')}</section>`;}).join('')
    :`<section class="card"><p class="mut">${esc(STR.ln.filtNone)}</p><button type="button" class="btn" data-ln="filtclear">${esc(STR.ln.filtClear)}</button></section>`}
  </div>${editBtn('screen','cards','src/js/18-learn.js + content/strings.js')}`;}
function lnCardsRepaint(){const h=$('#lnCardsBody');if(h)h.innerHTML=lnCardsBodyHtml();cmdPaint();dPrevPaint();}
/* the dialog is built once per real render (not on every filter tweak) and reset from LN.filt whenever it's reopened */
function lnFiltShHtml(){const F=LN.filt,L=lnList(),chOpts=CONFIG.learn.groups.filter(g=>L.some(c=>c.id.slice(0,3)===g)),tiers=MAPD.M?Object.keys(MAPD.M.vocab.tier):[];
  return `<dialog id="lnFiltSh" class="sheet" aria-labelledby="lnFiltT"><div class="grip" aria-hidden="true"><span></span></div><h2 id="lnFiltT">${esc(STR.ln.filtT)}</h2>
    <div class="sheet-grid">
      <label class="res-f" for="lnfSt"><span class="xs">${esc(STR.ln.filtStatus)}</span><select id="lnfSt" data-filt="st"><option value="">${esc(STR.ln.filtAny)}</option>${['none','read','und','exp'].map(s=>`<option value="${s}"${F.st===s?' selected':''}>${esc(STR.ln.st[s])}</option>`).join('')}</select></label>
      <label class="res-f" for="lnfCh"><span class="xs">${esc(STR.ln.filtChapter)}</span><select id="lnfCh" data-filt="ch"><option value="">${esc(STR.ln.filtAny)}</option>${chOpts.map(g=>`<option value="${esc(g)}"${F.ch===g?' selected':''}>${esc(STR.ln.groups[g]||STR.ln.groupOf(g))}</option>`).join('')}</select></label>
      <label class="res-f" for="lnfTier"><span class="xs">${esc(STR.ln.filtTier)}</span><select id="lnfTier" data-filt="tier" ${tiers.length?'':'disabled'}><option value="">${esc(STR.ln.filtAny)}</option>${tiers.map(t=>`<option value="${esc(t)}"${F.tier===t?' selected':''}>${esc(MAPD.M?MAPD.M.vocab.tier[t]:t)}</option>`).join('')}</select></label>
      <label class="row" for="lnfHas3d"><input id="lnfHas3d" type="checkbox" data-filt="has3d" ${F.has3d?'checked':''} ${SC.idx?'':'disabled'}><span class="xs">${esc(STR.ln.filtHas3d)}</span></label>
    </div>
    <div class="row"><button type="button" class="btn" data-ln="filtclear">${esc(STR.ln.filtClear)}</button><span class="sp"></span><button type="button" class="btn pri" data-ln="filtclose">${esc(STR.ln.filtClose)}</button></div>
  </dialog>`;}
SCREENS.cards=function(v){
  ROUTE.crumbs=[{label:STR.ln.cardsT}];
  if(!LN.idx){v.innerHTML=`<h1>${esc(STR.ln.cardsT)}</h1><p class="mut" role="status">${esc(LN.err?STR.ln.loadFail+' ('+LN.err+')':STR.ln.loading)}</p>`;
    if(!LN.err)lnLoad().then(()=>{if(ROUTE.name==='cards')render();},()=>{if(ROUTE.name==='cards')render();});return;}
  if(!MAPD.M&&!MAPD.err)mapLoad().then(()=>{if(ROUTE.name==='cards')render();});   // tier filter
  if(!SC.idx&&!SC.err)scIndexLoad().then(()=>{if(ROUTE.name==='cards')render();});   // has-3D filter + snap-row swatches
  v.innerHTML=`<div class="ln-dkp">${dPane('chapters','chapters',STR.dk.byChapter,dLnSide(),'dm-only')}<div class="dp ln-lp" role="region" aria-label="${esc(STR.ln.cardsT)}" data-pane="list" data-key="list"><h1>${esc(STR.ln.cardsT)}</h1>${dLnLine()}<div id="lnCardsBody">${lnCardsBodyHtml()}</div></div>${dPane('preview','preview',STR.dk.preview,'','dk-insp','dkPrev')}</div>${lnFiltShHtml()}`;
  dPrevPaint();
  plEntryLoad();   // WEN: the Watch row in an episode's chapter (23-player.js)
  window.LN_READY='cards';   // tools/layout-check waits for this
};

/* ---------- #card=<id> ---------- */
SCREENS.card=function(v){
  const id=ROUTE.id;
  ROUTE.crumbs=ROUTE.lesson?[{label:STR.ls.pathT,hash:'lessons'},{label:STR.ls.chShort(ROUTE.lesson),hash:'lesson='+ROUTE.lesson},{label:(LN.open[id]&&LN.open[id].title)||id}]:[{label:STR.ln.cardsT,hash:'cards'},{label:(LN.open[id]&&LN.open[id].title)||id}];
  const meta=LN.idx&&LN.idx.cards.find(c=>c.id===id),card=LN.open[id];LN.gone.delete(id);
  if(!LN.idx||!card){v.innerHTML=`<p class="mut" role="status">${esc(STR.ln.loading)}</p>`;
    Promise.all([LN.idx?null:lnLoad(),lnCard(id),scIndexLoad(),cdSources().catch(()=>null)]).then(()=>{if(ROUTE.name==='card'&&ROUTE.id===id)render();})
      .catch(e=>{if(ROUTE.name==='card'&&ROUTE.id===id)v.innerHTML=`<div class="card"><h1>${esc(STR.ln.cardsT)}</h1><p>${esc(STR.ln.noCard(id))} <span class="xs mut">${esc(e.message)}</span></p><button type="button" class="btn" data-go="cards">${esc(STR.ln.cardsT)}</button></div>`;});return;}
  if(!lnVisible(meta)){v.innerHTML=`<div class="card"><h1>${esc(card.title)}</h1><p>${esc(STR.ln.notYet)}</p><button type="button" class="btn" data-go="cards">${esc(STR.ln.cardsT)}</button></div>`;return;}
  state.last.card=id;
  /* Read after readMs on the card (B4); the deck takes its prompts then */
  clearTimeout(LN.readT);if(!state.cards[id]||!state.cards[id].read)LN.readT=setTimeout(()=>{if(ROUTE.name==='card'&&ROUTE.id===id){lnSet(id,'read');lnDeckAdd(card);lnPaint('status');lnPaint('remember');}},CONFIG.learn.readMs);
  const lv=lnLevel(card),L=lnLevels(card),sc=card.scene&&card.scene.id,list=lnList(),i=list.findIndex(c=>c.id===id),prev=list[i-1],next=list[i+1];
  const grp=list.filter(c=>c.id.slice(0,3)===id.slice(0,3));
  const run=lnRun(id);SC.runOff=run;   // L1F: Try it labels off while a run is open
  const sv=lnSV(card),svOn=card.kind!=='guide';
  v.innerHTML=`<div class="ln-card${run?' ck-on':''}${sc?'':' no-3d'} src-${sv}" id="lnCard" data-id="${esc(id)}">
  <header class="ln-head"><div class="row"><span class="mono mut">${esc(id)} · ${esc(STR.tierShort(card.tier))}${card.kind==='guide'?' · ⓘ':''}</span><span class="sp"></span><span id="lnStatus">${lnChip(id)}</span>${editBtn('card',id,CONFIG.cards.dir+id+'.json')}</div>
      <h1 id="cpT" tabindex="-1">${esc(card.title)}</h1>
      ${L.length>1||svOn?`<div class="row ln-segs">${L.length>1?`<div class="seg ln-lv" role="group" aria-label="${esc(STR.ln.level)}" aria-describedby="lnLvH">${L.map(l=>`<button type="button" data-ln="level" data-l="${esc(l)}" aria-current="${l===lv}">${esc(STR.ln.levels[l]||l)}</button>`).join('')}</div>`:''}${svOn?lnSVSeg(sv):''}</div><p class="xs mut ln-segh">${L.length>1?`<span id="lnLvH">${esc(lnLvHelp(lv))}</span>`:''}${L.length>1&&svOn?' · ':''}${svOn?`<span id="lnSvH" aria-live="polite">${esc(STR.ln.srcVHelp[sv])}</span>`:''}</p>`:''}
    <section class="ln-obj"><h2 class="ln-h">${esc(STR.ln.objT)}</h2><p><b>${esc(card.objective.text)}</b></p></section>${lsBarHost()}</header>
  <div class="ln-media" data-pane="3D" role="region" aria-label="${esc(STR.dk.card3d)}">
    ${sc?`<section class="ln-try" id="lnTry" aria-labelledby="lnTryT"><div class="row"><h2 id="lnTryT" class="ln-h">${esc(STR.ln.tryT)}</h2><span class="xs mut">${esc(STR.ln.tryLead)}</span></div><div id="lnVw"></div></section>`
      :`<section class="ln-try ln-try-none" id="lnTry" aria-labelledby="lnTryT"><h2 id="lnTryT" class="ln-h">${esc(STR.ln.tryT)}</h2><span class="badge">${esc(STR.ln.soon)}</span><span class="xs mut">${esc(STR.ln.trySoon)}</span></section>`}
    <section class="ln-watch" id="lnWatch" data-id="${esc(id)}" aria-labelledby="lnWatchT">${plWatchHtml(id)}</section>
  </div>
  <article class="ln-text" data-pane="text" aria-labelledby="cpT">
    <div class="ln-hid" id="lnHid"><p class="sm"><b id="lnHidT">${esc(STR.ln.hidT)}</b> <span class="xs mut">${esc(STR.ln.lblOffRun)}</span></p><div class="row"><button type="button" class="btn sm" data-ln="reread" data-fk="ln-reread" aria-describedby="lnHidH">${esc(STR.ln.readAgain)}</button><span class="xs mut" id="lnHidH">${esc(STR.ln.readAgainHelp)}</span></div></div>
    <section class="ln-body" id="lnBody" tabindex="-1">${lnBodyHtml(card,lv)}</section>
    ${card.adult?`<section class="ln-adult"><h2 class="ln-h">${esc(STR.ln.adultT)}</h2><p id="lnAdultP">${lnRich(card,card.adult,'adult')}</p></section>`:''}
    ${card.clinical?`<section class="ln-clin"><h2 class="ln-h">${esc(STR.ln.clinicalT)}</h2><p id="lnClinP">${lnRich(card,card.clinical,'clin')}</p></section>`:''}
    ${card.misconceptions.length?`<section class="ln-mis" id="lnMis">${lnMisHtml(card)}</section>`:''}
    <section class="ln-check card" id="lnCheck" aria-labelledby="lnCkT">${lnCheckHtml(card)}</section>
    <section class="ln-expl" id="lnExpl" aria-labelledby="lnExT">${lnExplHtml(card)}</section>
    <section class="ln-rem" id="lnRem" aria-labelledby="lnRmT">${lnRemHtml(card)}</section>
    ${card.shows_up&&card.shows_up.length?`<section class="ln-shows"><h2 class="ln-h">${esc(STR.ln.showsT)}</h2><div class="ln-chips">${card.shows_up.map(x=>{const c=LN.idx.cards.find(q=>q.id===x&&lnVisible(q)),m=MAPD.byId[x];
      return `<button type="button" class="btn sm" data-go="${c?'card='+esc(x):'concept='+esc(x)}">${esc(c?c.title:m?m.name:x)} <span class="xs mut">${esc(x)}</span></button>`;}).join('')}</div></section>`:''}
    <div id="mvConstH">${MAPD.M&&MAPD.byId[id]?mvConst(MAPD.byId[id],true):''}</div>
    ${lnMoreHtml(card)}
    <section class="ln-src" id="lnSrc" aria-labelledby="lnSrcT">${lnSrcHtml(card)}</section>
    ${lsBarFoot()}
    <nav class="ln-pn row" aria-label="${esc(STR.ln.cardRail)}">${prev?`<button type="button" class="btn" data-go="card=${esc(prev.id)}">${icon('back',18)} ${esc(prev.title)}</button>`:''}<span class="sp"></span>${next?`<button type="button" class="btn" data-go="card=${esc(next.id)}">${esc(next.title)} ${icon('fwd',18)}</button>`:''}</nav>
    ${lnRelatedHtml(grp,id)}
  </article>
  <nav class="ln-rail card" data-pane="rail" aria-label="${esc(STR.ln.cardRail)}"><h2 class="ln-h">${esc(STR.ln.groups[id.slice(0,3)]||STR.ln.groupOf(id.slice(0,3)))}</h2>
    ${grp.map(c=>`<button type="button" class="lrow ln-row" data-go="card=${esc(c.id)}"${c.id===id?' aria-current="page"':''}><span class="nm">${esc(c.title)}</span>${lnChip(c.id)}</button>`).join('')}</nav>
  </div>`;
  /* Try it: the card's scene, inline (one engine + canvas, V1) */
  const host=$('#lnVw');
  SC.inline=sc||null;
  if(sc&&host){
    scFile(sc).then(S=>{if(ROUTE.name!=='card'||ROUTE.id!==id||!$('#lnVw'))return;
      const st=SC.st[S.id]||(SC.st[S.id]={});if(card.scene.day!=null&&(LN.lastCard!==id||st.day==null))st.day=card.scene.day;LN.lastCard=id;   // a new card opens at its own day; rotate / back from full 3D keep yours
      if(lnLiveQ(card))lnDrillMount(card);else scViewer($('#lnVw'),S,{inline:true});lnSnapsFill(card);})
    .catch(e=>{const h=$('#lnVw');if(h)h.innerHTML=`<p class="mut sm">${esc(e.message)}</p>`;});}
  if(!MAPD.M)mvConstFill(id);   // K5 (D-114): Needs · Unlocks once map.json is in
  lsBarPaint();
  plWatchFill(id);   // L3: Watch it ▸ once the play files say which idea this card belongs to
  window.LN_READY='card='+id;
  if(dbgOn('learn'))DBG.learn=`learn ${id} · ${lnStatus(id)} · level ${lv} · deck ${lnDeckAll().length} (${lnDeckDue().length} due)${run?' · run open (text folded)':''}`;
};
/* U3 (D-087, P5): a snap row of the same-chapter cards, on every class but desktop (the rail there already shows them, full list) */
function lnRelatedHtml(grp,id){const rel=grp.filter(c=>c.id!==id);if(!rel.length)return '';
  return `<section class="ln-related" aria-labelledby="lnRelT"><h2 id="lnRelT" class="ln-h">${esc(STR.ln.relatedT)}</h2><div class="snap">${rel.map(c=>{const m=MAPD.byId&&MAPD.byId[c.id];
    return `<button type="button" class="nu-card" data-go="card=${esc(c.id)}"><span class="sw L-${esc(m?m.layer:'none')}" aria-hidden="true"></span><span class="nm">${esc(c.title)}</span><span class="id">${esc(c.id)}</span></button>`;}).join('')}</div></section>`;}
function lnMisHtml(card){return `<h2 class="ln-h">${esc(STR.ln.misT)}</h2>${card.misconceptions.map(m=>`<div class="ln-mi"><p><span class="ln-x" aria-hidden="true">✗</span> <span class="sr">${esc(STR.ln.wrongL)}</span><s>${esc(m.wrong)}</s></p><p><span class="ln-ok" aria-hidden="true">✓</span> <span class="sr">${esc(STR.ln.rightL)}</span>${esc(m.right)} <span class="xs mut">[${lnCite(card,m.cite,m.mark)}]</span> ${lnMark(card,m.mark)}</p></div>`).join('')}`;}
function lnBodyHtml(card,lv){return `<h2 class="sr">${esc(STR.ln.levels[lv]||lv)}</h2><p>${lnRich(card,card.body[lv],'b')}</p>`;}
const lnRun=id=>!!(LN.ck[id]&&!LN.ck[id].done);   // a Check run is open: the card text folds away (D-053)
/* More: only when the card has `more` facts; folded, with a count (a heading is never empty — T7) */
function lnMoreHtml(card){const m=card.facts.filter(f=>f.where==='more');if(!m.length)return '';
  return `<details class="ln-more" id="lnMore"${lnSV(card)==='research'?' open':''}><summary><span class="ln-h">${esc(STR.ln.moreT)}</span> <span class="xs mut">${esc(STR.ln.moreN(m.length))}</span></summary><p class="xs mut">${esc(STR.ln.moreLead)}</p><ul class="ln-facts sm">${m.map(lnFactLi(card)).join('')}</ul></details>`;}
/* Sources: the book sections and registry sources the card cites, by name (sources.json; ids alone if it did not load); guide cards: app facts.
   Below, folded, every main fact with its cite + mark (card-spec §7). */
function lnSrcHtml(card){const src=CD.src||{},secN=src.sections||{},chN=src.chapters||{},reg=Object.fromEntries((src.registry||[]).map(r=>[r.id,r]));
  const secs=new Map(),regs=new Map();let app=0;
  for(const c of card.facts.map(f=>f.cite).concat(card.misconceptions.map(m=>m.cite))){if(appCite(c)!=null){app++;continue;}let p;try{p=parseCite(c);}catch(_){continue;}
    for(const x of p.sections){const k=x.sec||x.ch;if(!secs.has(k))secs.set(k,secN[k]||chN[x.ch]||'');}
    for(const x of p.sources)if(!regs.has(x.id))regs.set(x.id,reg[x.id]||null);}
  const book=(reg.R00&&reg.R00.name)||STR.ln.bookDefault;
  const sk=[...secs.keys()].sort(),rk=[...regs.keys()].sort((a,b)=>a.localeCompare(b,undefined,{numeric:true})),main=card.facts.filter(f=>f.where==='main');
  const bkH=(sk.length?`<p class="sm"><b>${esc(STR.ln.srcBook(book))}</b></p><ul class="ln-facts sm ln-srcs">${sk.map(k=>`<li><a class="cite-b" href="#${esc(srcUrlSec(k.slice(0,3),k.length>3?k:null))}"><span class="mono">${esc(k)}</span> <span class="res-t">${esc(secs.get(k))}</span></a></li>`).join('')}</ul>`:'');   // SR1: a book section opens in the Book map
  const rsH=(rk.length?`<p class="sm"><b>${esc(STR.ln.srcOther)}</b></p><ul class="ln-facts sm ln-srcs">${rk.map(k=>{const r=regs.get(k);return `<li><a class="src-hit" href="#res=research&amp;id=${esc(k)}" role="button" aria-haspopup="dialog" data-src="${esc(k)}" aria-label="${esc(STR.src.chipL(k,r?r.name:''))}"><span class="src-chip">${esc(k)}</span></a><span class="src-li-t">${esc(r?(r.title||r.name):'')}${r&&r.tier?` <span class="xs mut">· ${esc(STR.ln.srcTier(r.tier))}</span>`:''}${r&&r.url?` <a class="xs" href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.doi?STR.src.open:STR.src.openWeb)} ↗${STR.src.nt(k)}</a>`:''}</span></li>`;}).join('')}</ul>
      <div class="row"><button type="button" class="btn" data-src-copy="${esc(rk.join(','))}">${esc(STR.src.copyBtn)}</button></div>`:'');   // SR1: every source is a chip → the source sheet; Copy carries the source lines
  return `<h2 id="lnSrcT" class="ln-h">${esc(STR.ln.sourcesT)}</h2>`
    +(lnSV(card)==='research'?rsH+bkH:bkH+rsH)   // SR2 (D-115): Research lists the research sources first
    +(app&&!sk.length&&!rk.length?`<p class="sm">${esc(STR.ln.srcApp)}</p>`:'')
    +(main.length?`<details class="ln-srcf"><summary><span class="sm">${esc(STR.ln.srcFacts(main.length))}</span></summary><ul class="ln-facts sm">${main.map(lnFactLi(card,true)).join('')}</ul></details>`:'')
    +`<p class="xs mut">${esc(STR.ln.marksKey)}</p>`;}

/* ---------- Check (H1: Checks test the objective; one right answer; explain on a miss) ---------- */
const LN_LIVE=['rotate','day','label','trace'],LN_STILL=['frames','folded'],LN_ABC='ABCDE';   // trace (V3, D-075): the live stage + a day row
const lnIsDrill=q=>LN_LIVE.includes(q.type)||LN_STILL.includes(q.type);
function lnCkNew(card){const perm=(q,n,keep)=>{const ix=[...Array(n).keys()];if(keep)return ix;let p=lnShuffle(ix);for(let k=0;['order','frames'].includes(q.type)&&k<20&&p.every((v,j)=>v===j);k++)p=lnShuffle(ix);return p;};   // an order/frames item never starts solved (G-Eng, G-Learn)
  return {i:0,res:[],run:Date.now(),perm:Object.fromEntries(card.checks.map(q=>[q.id,perm(q,(q.options||[]).length,q.type==='day'||q.type==='folded')])),
    iperm:Object.fromEntries(card.checks.filter(q=>q.type==='folded').map(q=>[q.id,perm(q,q.items.length)])),pick:null,done:false,sel:[],fold:{},words:false};}
/* the card on this page and its open run. Homework (CPA Part 2, 28-homework.js) asks a card's question on the pack's own page: a small copy of the card that carries its own run (card.hw, card.ck) */
const lnHere=()=>ROUTE.name==='card'?LN.open[ROUTE.id]||null:ROUTE.name==='pack'&&typeof hwCard==='function'?hwCard():null;
const lnOn=card=>card.hw?lnHere()===card:ROUTE.name==='card'&&ROUTE.id===card.id;
const lnCk=card=>card.hw?card.ck:LN.ck[card.id];
/* the question that needs the live 3D now (rotate in words needs none) */
function lnLiveQ(card){const ck=lnCk(card);if(!ck||ck.done)return null;const q=card.checks[ck.i];return q&&LN_LIVE.includes(q.type)&&!(q.type==='rotate'&&ck.words)?q:null;}
const lnTwoPane=()=>['dev-pl','dev-tl','dev-d'].includes(DEV.cls)&&!document.documentElement.classList.contains('d-stack');   // LAT: a stacked desktop (very big text) is one column
    // the 3D column sits beside the Check: the drill stays there (phone landscape: that column turns sticky + screen-tall while a drill is open — G-Art)
function lnShowState(S,sh){const v=sh.view,w=typeof v==='string'?(S.views||[]).find(x=>x.id===v):v&&typeof v==='object'?v:null;
  const lay=Object.fromEntries(S.layers.map(l=>[l.id,l.on!==false]));Object.assign(lay,sh.layers||{});
  return {day:sh.day,az:w?w.azimuth_deg:S.camera.azimuth_deg,el:w?w.elevation_deg:S.camera.elevation_deg,zoom:sh.zoom||1,cut:{...S.cut,...(sh.cut||{})},layersOn:lay};}
const lnView=(S,id)=>(S.views||[]).find(x=>x.id===id)||null;
/* move the one canvas into the drill (same engine, D-036 (1)); Try it's own view is kept in LN.keep and given back by lnDrillEnd */
function lnDrillMount(card){const q=lnLiveQ(card);if(!q){lnDrillEnd(card);return;}
  scFile(card.scene.id).then(S=>{if(!lnOn(card))return;const ck=lnCk(card);if(!ck||lnLiveQ(card)!==q)return;
    const two=lnTwoPane(),host=two?$('#lnVw'):$('#lnDVw');if(!host)return;const key=card.id+':'+q.id+':'+ck.run;
    if(!LN.keep)LN.keep={id:S.id,card:card.hw?'':card.id,hw:!!card.hw,st:JSON.parse(JSON.stringify(SC.st[S.id]||{}))};
    const home=lnShowState(S,q.show);if(LN.drillKey!==key){LN.drillKey=key;SC.st[S.id]=JSON.parse(JSON.stringify(home));SC.cur=null;}
    const fr=(SC.frames||{})[key];   // L1F: a ruler scene frames itself (scene-spec §8a); the framed view is this drill's Start view
    const tp=q.type==='trace'?(S.parts.find(p=>p.kind==='tracer'&&p.id===q.tracer)||{path:[]}).path:null,t1=tp&&tp.length?tp[tp.length-1].day:q.show.day;   // V3: the trace scrubs show.day → the path's end, stepping over its keys
    SC.drill={type:q.type,mask:(q.type==='day'||(q.type==='trace'&&q.mask_day===true))&&ck.pick===null,labels:q.type==='label'&&ck.pick!==null,pins:q.type==='label'?q.pins.map((p,i)=>({at:p.at,n:i+1})):null,
      trace:tp?q.tracer:null,d0:q.show.day,d1:t1,steps:tp?[q.show.day,...tp.map(k=>k.day).filter(d=>d>q.show.day+0.01)]:null,
      home:fr?{...home,zoom:fr.zoom}:home,zoom0:home.zoom,key,frame:q.type==='label'||q.type==='trace'||S.parts.some(p=>p.kind==='ruler'),shift:fr?fr.shift:undefined};
    const other=two?$('#lnDVw'):$('#lnVw');
    if(other)other.innerHTML=two?`<p class="sm mut ln-inchk">${esc(STR.ln.dr.beside)}</p>`:`<p class="sm mut ln-inchk">${esc(STR.ln.dr.inCheck)} <button type="button" class="lk" data-ln="tochk">${esc(STR.ln.dr.toCheck)}</button></p>`;
    $('#lnTry')?.classList.toggle('drill',two);
    scViewer(host,S,{inline:true,drill:SC.drill});lnPinFit();dlog('learn','drill',q.type,card.id,q.id,two?'beside':'in check');});}
function lnDrillEnd(card){if(!SC.drill&&!LN.keep)return;SC.drill=null;SC.pinFocus=-1;LN.drillKey=null;const k=LN.keep;LN.keep=null;if(k){SC.st[k.id]=k.st;SC.cur=null;}
  $('#lnTry')?.classList.remove('drill');const d=$('#lnDVw');if(d)d.innerHTML='';
  if(card&&!card.hw&&lnOn(card)){const t=$('#lnVw'),S=card.scene&&SC.loaded[card.scene.id];if(t&&S)scViewer(t,S,{inline:true});}}
/* stills for frames, folded and the rotate target: the same engine renders each show (no labels) with its scale bar drawn in (B2) */
function lnSnapsFill(card,tries=0){const imgs=$$('#lnCheck img[data-snap]:not([src])');if(!imgs.length)return;const S=SC.loaded[card.scene.id],ck=lnCk(card);
  if(SC.engErr||!S||!ck){imgs.forEach(i=>{const f=i.closest('figure');if(f)f.classList.add('nopic');});return;}
  if(!SC.eng||SC.cur!==S.id||!SC.ready||SC.eng.lost()){if(tries<60)setTimeout(()=>{if(lnOn(card))lnSnapsFill(card,tries+1);},250);else imgs.forEach(i=>i.closest('figure')?.classList.add('nopic'));return;}   // gave up: the text alternative shows (G-Eng)
  for(const img of imgs){const k=img.dataset.snap,r=lnStill(card,k,CONFIG.viewer.still);if(!r){img.closest('figure')?.classList.add('nopic');continue;}
    img.src=r.url;if(k[0]==='i'&&r.cap){const c=img.closest('figure')?.querySelector('figcaption');if(c)c.textContent+=' · '+STR.ln.dr.bar(r.cap);}}}   // V5e part 2 (G-A11y): sorting pictures can turn on size, so the scale bar's value is also real text (grows with text size)
/* one still of the open question (k: f<n> a frame · i<n> an item · t the rotate target) → {url, cap}; null = the engine can't draw it. The small size is kept, a larger one is drawn when asked */
function lnStill(card,k,size){const S=SC.loaded[card.scene.id],ck=lnCk(card),q=ck&&card.checks[ck.i],W=size.w,H=size.h;if(!S||!q||!SC.eng||SC.cur!==S.id||SC.eng.lost())return null;
  let cap='';const deco=(g,i)=>{const C=CONFIG.viewer.scaleSteps,nice=C.filter(m=>m*i.pxPerMm<=i.w*0.3).pop()||C[0],t=i.illus?STR.vw.illus:STR.vw.mm(nice),u=i.w/360,L=Math.round(i.illus?100*u:nice*i.pxPerMm);cap=i.illus?'':t;   // V5b part 2 (Q9): no cited size → words, no number
    g.fillStyle='rgba(20,22,26,.85)';g.fillRect(i.w-L-26*u,i.h-36*u,L+18*u,28*u);g.strokeStyle='#fff';g.lineWidth=2*u;if(!i.illus){g.beginPath();g.moveTo(i.w-L-17*u,i.h-14*u);g.lineTo(i.w-17*u,i.h-14*u);g.stroke();}
    g.fillStyle='#fff';g.font='600 '+12*u+'px system-ui,sans-serif';g.textAlign='right';g.fillText(t,i.w-17*u,i.h-19*u);};   // u: the bar grows with the still, so it reads the same at every size
  const sh=k==='t'?{...q.show,view:q.target}:k[0]==='f'?q.options[+k.slice(1)].show:q.items[+k.slice(1)].show;
  const st=lnShowState(S,sh),key=S.id+'|'+JSON.stringify(st);if(size===CONFIG.viewer.still&&LN.snap[key])return LN.snap[key];
  const r=SC.eng.snapshot(st,W,H,deco),o=r&&{url:r.url,cap};if(o&&size===CONFIG.viewer.still)LN.snap[key]=o;return o||null;}
/* SFB: tap a picture (order the frames, which is it) → the same still, drawn larger, in a dialog; the other pictures are one tap away, so two of them can be told
   apart. Nothing here gives the answer: the names and their order are the question's own (A, B, C) and the words are the picture's text alternative. */
function lnZoom(card,k){const src=$$('#lnCheck img[data-snap]').filter(i=>i.dataset.snap!=='t'&&i.getAttribute('src'));if(!src.length)return;
  const L=src.map(i=>({k:i.dataset.snap,n:i.closest('figure').dataset.n,alt:i.alt,src:i.src})).sort((a,b)=>a.n.localeCompare(b.n));
  let d=$('#lnZoom');if(!d){d=document.createElement('dialog');d.id='lnZoom';d.className='ln-zoom';d.setAttribute('aria-labelledby','lnZoomT');document.body.appendChild(d);
    d.addEventListener('click',e=>{const b=e.target.closest('[data-z]');if(b){d._show(b.dataset.z);return;}const m=e.target.closest('[data-zm]');if(m){d._mag(+m.dataset.zm);return;}
      if(e.target.id==='lnZoomI'){const r=e.target.getBoundingClientRect();d._mag(0,(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height);return;}
      if(e.target===d||e.target.closest('[data-zx]'))d.close();});
    d.addEventListener('close',()=>{const b=$(`#lnCheck [data-ln="zoom"][data-k="${d._k}"]`);if(b)b.focus();});}   // back on the picture you last looked at
  d.innerHTML=`<div class="grip" aria-hidden="true"><span></span></div><div class="ln-zoomh"><h2 id="lnZoomT"></h2><p class="xs mut" id="lnZoomB"></p><p class="sr" id="lnZoomS" role="status"></p></div><div class="ln-zoomw" id="lnZoomW" role="group" aria-label="${esc(STR.ln.dr.zoomView)}"><img id="lnZoomI" alt=""></div><div class="row"><div class="seg" role="group" aria-label="${esc(STR.ln.dr.zoomPick)}">${L.map(x=>`<button type="button" data-z="${x.k}">${esc(x.n)}</button>`).join('')}</div><span class="row ln-zoomm"><button type="button" class="btn icon" data-zm="-1" aria-label="${esc(STR.ln.dr.zoomOut)}">−</button><button type="button" class="btn icon" data-zm="1" aria-label="${esc(STR.ln.dr.zoomIn)}">+</button></span><span class="sp"></span><button type="button" class="btn" data-zx>${esc(STR.close)}</button></div>`;
  /* magnify (Z = step): drawn once per picture and size; the spot you look at stays when you switch picture, so two pictures can be compared there */
  const V=CONFIG.viewer,N=V.zoomSteps,got={},w=$('#lnZoomW');let Z=0;
  const draw=x=>{const s=Z?V.zoomBig:V.zoomStill,g=x.k+s.w;return got[g]||(got[g]=(lnStill(card,x.k,s)||{}).url)||x.src;};   // the engine is gone (context lost) → the small still, enlarged
  const mark=()=>{w.style.setProperty('--z',N[Z]);w.classList.toggle('on',Z>0);if(Z)w.tabIndex=0;else w.removeAttribute('tabindex');$$('[data-zm]',d).forEach(b=>b.setAttribute('aria-disabled',+b.dataset.zm<0?Z===0:Z===N.length-1));};mark();
  d._mag=(by,fx,fy)=>{const o=N[Z],n=by?Math.max(0,Math.min(N.length-1,Z+by)):(Z+1)%N.length;   // by 0 = a tap: the next step, there; after the last, the whole picture
    if(fx==null){fx=(w.scrollLeft+w.clientWidth/2)/(w.clientWidth*o);fy=(w.scrollTop+w.clientHeight/2)/(w.clientHeight*o);}
    Z=n;mark();$('#lnZoomI').src=draw(L.find(q=>q.k===d._k));w.scrollLeft=fx*w.clientWidth*N[Z]-w.clientWidth/2;w.scrollTop=fy*w.clientHeight*N[Z]-w.clientHeight/2;$('#lnZoomS').textContent=STR.ln.dr.zoomAt(N[Z]);W0=w.clientWidth;};
  let W0=w.clientWidth;new ResizeObserver(()=>{const W=w.clientWidth;if(!W)return;if(W0&&W!==W0&&Z){const f=W/W0;w.scrollLeft=(w.scrollLeft+W0/2)*f-W/2;w.scrollTop=(w.scrollTop+W0/3)*f-W/3;}W0=W;}).observe(w);   // turned while magnified: the same spot stays in the middle (3:2, so half the height = a third of the width)
  d._show=k=>{const x=L.find(q=>q.k===k)||L[0],im=$('#lnZoomI');d._k=x.k;$('#lnZoomT').textContent=x.n;$('#lnZoomS').textContent='';const c=x.k[0]==='i'&&(lnStill(card,x.k,V.still)||{}).cap;$('#lnZoomB').textContent=c?STR.ln.dr.bar(c):'';im.src=draw(x);im.alt=x.alt;
    $$('[data-z]',d).forEach(b=>b.setAttribute('aria-pressed',b.dataset.z===x.k));};
  d._show(k);if(!d.open)d.showModal();const b=$(`[data-z="${d._k}"]`,d);if(b)b.focus();d.scrollTop=0;dlog('learn','picture larger',card.id,k);}
addEventListener('hashchange',()=>{const d=$('#lnZoom');if(d&&d.open)d.close();});   // Back leaves the card: the picture goes with it
/* one option list (mcq, day, rotate in words) */
function lnOptsHtml(q,ck,answered,fmt){return `<div class="ln-opts" role="group" aria-labelledby="lnQ">${ck.perm[q.id].map(k=>{const right=k===q.answer,mine=ck.pick===k,hold=ck.end&&!answered;
      const mark=answered?(right?' ok':mine?' no':''):'';
      return `<button type="button" class="ln-opt${mark}" data-ln="pick" data-o="${k}" ${answered?'aria-disabled="true"':hold?`aria-pressed="${ck.hold===k}"`:''} data-fk="ln-o${k}">${answered&&(right||mine)?`<span aria-hidden="true">${right?'✓':'✗'}</span> `:''}${esc(fmt(q.options[k]))}${answered&&right?` <span class="sr">— ${esc(STR.ln.right)}</span>`:answered&&mine?` <span class="sr">— ${esc(STR.ln.wrong)}</span>`:''}</button>`;}).join('')}</div>${ck.end&&!answered?`<button type="button" class="btn pri hw-ok" data-ln="hwok" data-fk="ln-hwok" ${ck.hold==null?'aria-disabled="true"':''}>${esc(hwSaveT())}</button>`:''}`;}   // CPA Part 2: answers at the end → tap to choose, change your mind, then save
function lnOrderHtml(q,ck,answered,item,label){const perm=ck.perm[q.id],ord=ck.ord||(ck.ord=perm.slice());
  return `<ol class="ln-order${q.type==='frames'?' ln-frames':''}">${ord.map((k,j)=>`<li>${item(k)}${answered?(ck.pickOk[j]?` <span class="ln-ok" aria-hidden="true">✓</span><span class="sr"> — ${esc(STR.ln.rightPlace)}</span>`:` <span class="ln-x" aria-hidden="true">✗</span><span class="sr"> — ${esc(STR.ln.wrongPlace)}</span>`):`<span class="ln-mv"><button type="button" class="btn icon" data-ln="mv" data-j="${j}" data-d="-1" aria-label="${esc(STR.ln.up(label(k)))}" ${j===0?'disabled':''} data-fk="ln-u${k}">${icon('up',18)}</button><button type="button" class="btn icon ln-dn" data-ln="mv" data-j="${j}" data-d="1" aria-label="${esc(STR.ln.down(label(k)))}" ${j===ord.length-1?'disabled':''} data-fk="ln-d${k}">${icon('up',18)}</button></span>`}</li>`).join('')}</ol>
    ${answered?'':`<button type="button" class="btn pri" data-ln="order" data-fk="ln-order">${esc(ck.end?hwSaveT():STR.ln.checkOrder)}</button>`}`;}
const lnFig=(snap,alt,cap)=>`<figure class="ln-fig" data-n="${esc(cap)}"><span class="ln-pic"><img data-snap="${snap}" alt="${esc(alt)}" width="480" height="320">${snap==='t'?'':`<button type="button" class="ln-zoomb" data-ln="zoom" data-k="${snap}" data-fk="ln-z${snap}" aria-haspopup="dialog" aria-label="${esc(STR.ln.dr.zoom(cap))}"><i aria-hidden="true">⤢</i></button>`}</span><figcaption class="xs">${esc(cap)}</figcaption><p class="xs ln-nopic">${esc(STR.ln.dr.noPic)} ${esc(alt)}</p></figure>`;
/* LAT (RULES C13 "Look and act together"): the live stage + the rotate target = one block. One column (phone + tablet portrait): it stands above the question
   and stays pinned under the header while the question and answers scroll (app.css .ln-pinb); two panes: it stays in the drill's body, the stage is in the 3D column. */
function lnPinHtml(card,q){const D=STR.ln.dr,S=SC.loaded[card.scene.id],t=q.type==='rotate'&&S&&lnView(S,q.target);
  return `<div class="ln-pinb${q.type==='rotate'?' ln-dr':''}" id="lnPin" role="group" aria-labelledby="lnQ"${card.hw?' aria-describedby="hwN"':''} tabindex="-1"><div class="ln-dvw" id="lnDVw"></div>${q.type==='rotate'?lnFig('t',D.targetAlt(t?t.label:q.target),D.target):''}</div>`;}
/* the stage takes CONFIG.look.pin of the screen's height, less when the rows under it (big text, small phones) would leave the answers too little room */
function lnPinFit(){const p=$('#lnPin'),c=$('#lnCheck'),st=p&&p.querySelector('#vwStage');if(!c)return;if(!st||!LN.pinAbove){c.style.removeProperty('--pin-h');c.style.removeProperty('--ln-stage');return;}
  const K=CONFIG.look,a=lookArea(),U=a.bot-a.top,rest=p.offsetHeight-st.offsetHeight,done=!c.querySelector('[data-ln=lcheck],[data-ln=rcheck],[data-ln=pick]:not([aria-disabled=true])'),h=Math.round(Math.max(K.minStage,Math.min(innerHeight*(done?K.pinDone:DEV.cls==='dev-p'?K.pin:K.pinTab),U*(1-(done?0.22:K.answers))-rest)));   // answered: nothing left to choose, so the picture grows back and its answer labels fit

  const free=U-rest-h>=K.pinRoom;p.classList.toggle('unpin',!free);   // a very short window (split screen): too little room for even one answer → the block scrolls with the page (G-Eng 3)
  c.style.setProperty('--ln-stage',h+'px');c.style.setProperty('--pin-h',(free?rest+h:0)+'px');const ae=document.activeElement;if(LN.pinWas!==rest+h&&ae&&c.contains(ae)&&!p.contains(ae))ae.scrollIntoView({block:ae.offsetHeight>U-(free?rest+h:0)-20?'start':'nearest',behavior:'instant'});if(LN.toQ&&ae===p&&LN.pinWas!==rest+h)lnShowQ();LN.pinWas=rest+h;   // the picture grew after focus had scrolled: bring the focused line out from under it (G-A11y 3)
  dlog('look','pinned drill: stage',h,'px + rows',rest,'px of',Math.round(U),'px free');}
function lnDrillHtml(card,q,ck,answered,pinned){const D=STR.ln.dr,S=SC.loaded[card.scene.id],stage=pinned?'':lnPinHtml(card,q),altD=(t,o)=>`<details class="ln-alt"${o?' open':''}><summary>${esc(D.alt)}</summary><p class="sm">${esc(t)}</p></details>`;
  let h=`<p class="xs mut ln-dname">${icon('scene',16)} ${esc(D.names[q.type])}</p>`;
  if(q.type==='rotate'&&SC.engErr)ck.words=true;   // no WebGL: the words question carries the drill (card-spec §2a, G-A11y)
  if(q.type==='rotate'){const t=S&&lnView(S,q.target),lab=t?t.label:q.target;
    if(ck.words)return h+`<p class="sm"><b>${esc(D.wordsQ)}</b></p>`+lnOptsHtml(q,ck,answered,o=>o)+(answered?'':`<p><button type="button" class="lk sm" data-ln="rwords">${esc(D.useView)}</button></p>`)+altD(q.alt);
    return h+stage
      +(answered?'':`<div class="row ln-dact"><button type="button" class="btn pri" data-ln="rcheck" data-fk="ln-rcheck">${esc(ck.end?hwSaveT():D.checkView)}</button><button type="button" class="lk sm" data-ln="rwords" data-fk="ln-rwords">${esc(D.words)}</button></div>`)+altD(q.alt);}
  if(q.type==='day')return h+stage+lnOptsHtml(q,ck,answered,D.dayOpt)+altD(q.alt);
  if(q.type==='trace')return h+(answered?'':`<p class="xs mut">${esc(D.traceHint)}</p>`)+stage+lnOptsHtml(q,ck,answered,o=>o)+altD(q.alt,!!SC.engErr);   // no WebGL: the path is told in words (open)
  if(q.type==='label'){const perm=ck.perm[q.id],all=q.pins.every((_,i)=>ck.sel[i]!=null);
    return h+stage+`<div class="ln-pins">${q.pins.map((p,i)=>{const mine=ck.sel[i],okp=answered&&mine===p.answer;
      return `<label class="ln-pin"><span class="ln-pnum" aria-hidden="true">${i+1}</span><span class="sm">${esc(D.pinIs(i+1))}</span><select data-lnpin="${i}" ${answered?'disabled':''} data-fk="ln-pin${i}"><option value="">${esc(D.choose)}</option>${perm.map(k=>`<option value="${k}"${mine===k?' selected':''}>${esc(q.options[k])}</option>`).join('')}</select>${answered?(okp?' <span class="ln-ok" aria-hidden="true">✓</span>':' <span class="ln-x" aria-hidden="true">✗</span>')+`<span class="sr"> — ${esc(okp?STR.ln.right:STR.ln.wrong)}</span>`:''}</label>`;}).join('')}</div>`
      +(answered?'':`<button type="button" class="btn pri" data-ln="lcheck" data-fk="ln-lcheck" ${all?'':'disabled'}>${esc(ck.end?hwSaveT():D.checkLabels)}</button>`)+altD(q.alt);}
  if(q.type==='frames'){const perm=ck.perm[q.id],L=k=>LN_ABC[perm.indexOf(k)];
    return h+`<p class="xs mut">${esc(D.framesHint)}</p>`+lnOrderHtml(q,ck,answered,k=>lnFig('f'+k,q.options[k].text,D.pic(L(k))),k=>D.pic(L(k)))
      +`<details class="ln-alt"><summary>${esc(D.altMany)}</summary><ul class="sm">${perm.map(k=>`<li>${esc(D.pic(L(k)))}: ${esc(q.options[k].text)}</li>`).join('')}</ul></details>`;}
  if(q.type==='folded'){const ip=ck.iperm[q.id],all=q.items.every((_,i)=>ck.fold[i]!=null);
    return h+`<ul class="ln-fold">${ip.map((i,j)=>{const it=q.items[i],mine=ck.fold[i],okp=answered&&mine===it.answer;
      return `<li>${lnFig('i'+i,it.text,D.pic(LN_ABC[j]))}<div class="seg" role="group" aria-label="${esc(D.pic(LN_ABC[j]))}">${q.options.map((o,k)=>`<button type="button" data-ln="fold" data-i="${i}" data-o="${k}" aria-pressed="${mine===k}" ${answered?'aria-disabled="true"':''} data-fk="ln-f${i}-${k}">${esc(o)}</button>`).join('')}</div>${answered?`<p class="xs">${okp?'<span class="ln-ok" aria-hidden="true">✓</span>':'<span class="ln-x" aria-hidden="true">✗</span> '+esc(STR.ln.rightWas(q.options[it.answer]))}<span class="sr"> — ${esc(okp?STR.ln.right:STR.ln.wrong)}</span></p>`:''}</li>`;}).join('')}</ul>`
      +(answered?'':`<button type="button" class="btn pri" data-ln="fcheck" data-fk="ln-fcheck" ${all?'':'disabled'}>${esc(ck.end?hwSaveT():D.checkAll)}</button>`)
      +`<details class="ln-alt"><summary>${esc(D.altMany)}</summary><ul class="sm">${ip.map((i,j)=>`<li>${esc(D.pic(LN_ABC[j]))}: ${esc(q.items[i].text)}</li>`).join('')}</ul></details>`;}
  return h;}
/* the right answer, said in the feedback */
function lnRightHtml(card,q,ck){const D=STR.ln.dr;
  if(q.type==='mcq')return ' '+esc(STR.ln.rightWas(q.options[q.answer]));
  if(q.type==='day')return ' '+esc(STR.ln.rightWas(D.dayOpt(q.options[q.answer])));
  if(q.type==='trace')return ' '+esc(STR.ln.rightWas(q.options[q.answer]));
  if(q.type==='rotate')return ck.words?' '+esc(STR.ln.rightWas(q.options[q.answer])):`</p><p class="sm">${esc(D.offBy(Math.round(ck.pick),q.tol_deg||CONFIG.viewer.tolDefault))} <button type="button" class="lk" data-ln="rshow">${esc(D.showTarget)}</button>`;
  if(q.type==='label')return `</p><ul class="sm">${q.pins.map((p,i)=>`<li>${esc(D.pinRight(i+1,q.options[p.answer]))}</li>`).join('')}</ul><p>`;
  if(q.type==='order')return `</p><p class="sm">${esc(STR.ln.rightOrder)}</p><ol class="sm">${q.options.map(o=>`<li>${esc(o)}</li>`).join('')}</ol><p>`;
  if(q.type==='frames')return `</p><p class="sm">${esc(STR.ln.rightOrder)}</p><ol class="sm">${q.options.map(o=>`<li>${esc(o.text)}</li>`).join('')}</ol><p>`;
  return '';}
function lnCheckHtml(card){const id=card.id,ck=lnCk(card),n=card.checks.length,rec=state.cards[id]||{};
  const head=card.hw?hwHead():`<h2 id="lnCkT" class="ln-h">${esc(STR.ln.checkT)}</h2>`;
  if(!ck)return head+`<p class="sm">${esc(STR.ln.checkLead(n))}</p>${rec.und?`<p class="sm"><span class="ln-ok" aria-hidden="true">✓</span> ${esc(STR.ln.passedBefore)}</p>`:''}<button type="button" class="btn pri" data-ln="start" data-fk="ln-start">${esc(rec.und?STR.ln.checkAgain:STR.ln.checkStart)}</button>`;
  if(ck.done){const r=ck.res.filter(Boolean).length,pass=r===n;
    return head+`<p class="ln-res" tabindex="-1" id="lnRes"><span class="${pass?'ln-ok':'ln-x'}" aria-hidden="true">${pass?'✓':'✗'}</span> ${esc(pass?STR.ln.passed(r,n):STR.ln.failed(r,n))}</p><button type="button" class="btn" data-ln="start" data-fk="ln-start">${esc(STR.ln.checkAgain)}</button>`;}
  const q=card.checks[ck.i],answered=ck.pick!==null,last=ck.i===n-1;
  let body='',above=false;
  if(q.type==='mcq')body=lnOptsHtml(q,ck,answered,o=>o);
  else if(q.type==='order')body=`<p class="xs mut">${esc(ck.end?STR.pk.hw.orderHint:STR.ln.orderHint)}</p>`+lnOrderHtml(q,ck,answered,k=>`<span class="ln-ot">${esc(q.options[k])}</span>`,k=>q.options[k]);
  else if(lnIsDrill(q)){if(q.type==='rotate'&&SC.engErr)ck.words=true;above=!!lnLiveQ(card)&&!lnTwoPane();body=lnDrillHtml(card,q,ck,answered,above);}
  LN.pinAbove=above;
  const ok=answered&&ck.res[ck.i];
  const fb=answered?`<div class="ln-fb" id="lnFb" tabindex="-1"><p><b><span class="${ok?'ln-ok':'ln-x'}" aria-hidden="true">${ok?'✓':'✗'}</span> ${esc(ok?STR.ln.right:STR.ln.wrong)}</b>${ok&&!['rotate'].includes(q.type)?'':lnRightHtml(card,q,ck)}</p>
      <p class="sm">${esc(q.why)}</p>
      <button type="button" class="btn pri" data-ln="next" data-fk="ln-next">${esc(card.hw?hwNextT():last?STR.ln.finish:STR.ln.next)}</button></div>`:'';
  return head+`${card.hw?'':`<p class="xs mut">${esc(STR.ln.qOf(ck.i+1,n))}</p>`}${above?lnPinHtml(card,q):''}<p class="ln-q" id="lnQ" aria-describedby="${card.hw?'hwN':'lnHidT'}"><b>${esc(q.prompt)}</b></p>${body}${fb}`;}
/* Next / Start on one column (V5e part 2, G-A11y): the pinned picture takes the focus and the question stands right under it; a pin that doesn't stick scrolls into view itself.
   The picture gets its height later (lnPinFit), so LN.toQ asks for the same place once more, until the learner scrolls or types. */
function lnShowQ(){const p=$('#lnPin'),q=$('#lnQ'),t=p&&p.classList.contains('unpin')?p:q;LN.toQ=true;LN.pinWas=null;if(t)t.scrollIntoView({block:'start',behavior:'instant'});}
['wheel','touchmove','keydown'].forEach(e=>addEventListener(e,()=>{LN.toQ=false;},{passive:true,capture:true}));
function lnCheckAct(card,a,b){const id=card.id;let ck=lnCk(card),focus=null;
  if(card.hw){if(!ck||a==='start')return;if(a==='next')return hwNext();   // homework: one question at a time, no run on the card
    if(ck.end&&a==='pick'){ck.hold=+b.dataset.o;lnPaint('check');const o=$(`[data-fk="ln-o${ck.hold}"]`);if(o)o.focus({preventScroll:true});return;}
    if(a==='hwok'){if(ck.hold==null)return;a='pick';b={dataset:{o:ck.hold}};}}
  if(a==='start'){ck=LN.ck[id]=lnCkNew(card);focus='#lnQ';}
  else if(!ck)return;
  else if(a==='pick'){if(ck.pick!==null)return;const q=card.checks[ck.i];ck.pick=+b.dataset.o;ck.res[ck.i]=ck.pick===q.answer;lnLog(card,q,ck.res[ck.i]);focus='#lnFb';}
  else if(a==='mv'){const j=+b.dataset.j,d=+b.dataset.d,o=ck.ord,k=o[j];if(j+d<0||j+d>=o.length)return;[o[j],o[j+d]]=[o[j+d],o[j]];
    const edge=(d<0&&j+d===0)||(d>0&&j+d===o.length-1);focus=`[data-fk="${(d<0)!==edge?'ln-u':'ln-d'}${k}"]`;}   // same button again, or the other one at an end
  else if(a==='order'){const q=card.checks[ck.i];ck.pick=ck.ord.slice();ck.pickOk=ck.ord.map((k,j)=>k===j);ck.res[ck.i]=ck.pickOk.every(Boolean);lnLog(card,q,ck.res[ck.i]);focus='#lnFb';}
  else if(a==='rwords'){ck.words=!ck.words;focus=ck.words?'#lnQ':'[data-fk="ln-rcheck"]';}
  else if(a==='rcheck'){const q=card.checks[ck.i],S=SC.loaded[card.scene.id],t=S&&lnView(S,q.target);if(!SC.eng||!SC.mod||!t)return;const st=SC.eng.state();
    ck.pick=SC.mod.viewAngle(st.az,st.el,t.azimuth_deg,t.elevation_deg);ck.res[ck.i]=ck.pick<=(q.tol_deg||CONFIG.viewer.tolDefault);lnLog(card,q,ck.res[ck.i]);focus='#lnFb';}
  else if(a==='rshow'){const q=card.checks[ck.i],S=SC.loaded[card.scene.id],t=S&&lnView(S,q.target);if(SC.eng&&t){SC.eng.view(t.azimuth_deg,t.elevation_deg,null);scSave();}return;}
  else if(a==='lcheck'){const q=card.checks[ck.i];if(!q.pins.every((_,i)=>ck.sel[i]!=null))return;ck.pick=ck.sel.slice();ck.res[ck.i]=q.pins.every((p,i)=>ck.sel[i]===p.answer);lnLog(card,q,ck.res[ck.i]);focus='#lnFb';}
  else if(a==='fold'){if(ck.pick!==null)return;ck.fold[+b.dataset.i]=+b.dataset.o;focus=`[data-fk="ln-f${b.dataset.i}-${b.dataset.o}"]`;}
  else if(a==='fcheck'){const q=card.checks[ck.i];if(!q.items.every((_,i)=>ck.fold[i]!=null))return;ck.pick={...ck.fold};ck.res[ck.i]=q.items.every((it,i)=>ck.fold[i]===it.answer);lnLog(card,q,ck.res[ck.i]);focus='#lnFb';}
  else if(a==='next'){if(ck.i<card.checks.length-1){ck.i++;ck.pick=null;ck.ord=null;ck.pickOk=null;ck.sel=[];ck.fold={};ck.words=false;focus='#lnQ';}
    else{ck.done=true;const r=ck.res.filter(Boolean).length,rec=lnRec(id);rec.checks=(rec.checks||0)+1;rec.best=Math.max(rec.best||0,r/card.checks.length);rec.t=Date.now();
      if(r===card.checks.length){lnSet(id,'read');lnDeckAdd(card);lnSet(id,'und');}stSave();focus='#lnRes';lnPaint('status');lnPaint('expl');lnPaint('remember');}}
  if(card.hw&&ck.end&&focus==='#lnFb')return hwNext();   // answers at the end: straight on, nothing says right or wrong
  lnPaint('check');const f=focus==='#lnQ'&&LN.pinAbove?$('#lnPin'):focus&&$(focus);if(f){if(f.id==='lnQ'&&!f.hasAttribute('tabindex'))f.setAttribute('tabindex','-1');const pin=f.id==='lnPin';f.focus({preventScroll:pin});if(pin)lnShowQ();}}
/* every answer is kept (answers store, union-merged — A1): card:<id>:<q> → {t, ok} */
function lnLog(card,q,ok){if(card.hw)return hwGot(card,q,ok);   // homework never touches the card's answers, status or deck
  state.answers['card:'+card.id+':'+q.id]={t:Date.now(),ok,v:card.version};stSave();}

/* ---------- Can explain (after Understood) ---------- */
function lnExplHtml(card){const id=card.id,s=lnStatus(id),ex=LN.ex[id]||{},head=`<h2 id="lnExT" class="ln-h">${esc(STR.ln.explT)}</h2>`;
  if(s==='exp')return head+`<p class="sm"><span class="ln-ok" aria-hidden="true">✓</span> ${esc(STR.ln.explDone)}</p>`;
  if(s!=='und')return head+`<p class="sm mut">${esc(STR.ln.explNeed)}</p>`;
  return head+`<p class="sm">${esc(STR.ln.explLead)}</p><p class="sm"><b>${esc(card.objective.text)}</b></p>
    ${ex.shown?`<div class="ln-model" id="lnModel" tabindex="-1"><h3 class="sm">${esc(STR.ln.explModel)}</h3><p class="sm">${esc(lnPlain(card.body[lnLevel(card)]))}</p></div>
      <div class="row"><button type="button" class="btn pri" data-ln="exyes" data-fk="ln-exyes">${esc(STR.ln.explYes)}</button><button type="button" class="btn" data-ln="exno" data-fk="ln-exno">${esc(STR.ln.explNo)}</button></div>`
    :`<button type="button" class="btn" data-ln="exshow" data-fk="ln-exshow">${esc(STR.ln.explShow)}</button>`}`;}

/* ---------- Remember prompts on the card ---------- */
function lnRemHtml(card){const ks=(card.remember||[]).map(r=>state.deck[card.id+'#'+r.id]).filter(Boolean),nd=ks.length?Math.min(...ks.map(d=>d.due)):null;
  return `<h2 id="lnRmT" class="ln-h">${esc(STR.ln.rememberT)}</h2><p class="xs mut">${esc(ks.length?STR.ln.dueOn(lnDayLabel(nd)):STR.ln.rememberLead((card.remember||[]).length))}${ks.length?`<span class="sr">${esc(STR.ln.dueSr(ks.length))}</span>`:''}</p>
  <ul class="ln-rq">${(card.remember||[]).map(r=>`<li><details><summary>${esc(r.q)}</summary><p class="sm">${esc(lnPlain(r.a))}</p></details></li>`).join('')}</ul>`;}

/* partial repaints: the 3D, scroll and focus stay (no full render) */
function lnPaint(what){const card=lnHere();if(!card||card.hw&&what!=='check')return;gnPillSoon();   // the pill drops the day while a Check runs
 
  const el={check:'#lnCheck',expl:'#lnExpl',remember:'#lnRem',status:'#lnStatus'}[what],h=$(el);if(!h)return;
  h.innerHTML=what==='check'?lnCheckHtml(card):what==='expl'?lnExplHtml(card):what==='remember'?lnRemHtml(card):lnChip(card.id);
  if(what==='check'){const on=!!card.hw||lnRun(card.id);$('#lnCard')?.classList.toggle('ck-on',on);if(card.hw)$('#lnCard')?.classList.toggle('no-3d',!lnLiveQ(card));if(SC.runOff!==on){SC.runOff=on;if(typeof scOverlay==='function')scOverlay();}if(lnLiveQ(card))lnDrillMount(card);else{lnDrillEnd(card);lnPinFit();}lnSnapsFill(card);}
  if(what==='status')$$('.ln-rail [aria-current] .ln-st').forEach(x=>{x.outerHTML=lnChip(card.id);});
  if(!card.hw&&(what==='status'||what==='check'))lsOnCard();}   // L2: the lesson bar follows Read and a finished run

/* ---------- #deck: one session ---------- */
SCREENS.deck=function(v){
  ROUTE.crumbs=[{label:STR.ln.deckT}];window.LN_READY=null;setTimeout(()=>{if(ROUTE.name==='deck'&&!$('#view [role=status].mut'))window.LN_READY='deck';},0);
  if(!LN.idx&&!LN.err){v.innerHTML=`<p class="mut" role="status">${esc(STR.ln.loading)}</p>`;lnLoad().then(()=>{if(ROUTE.name==='deck')render();},()=>{if(ROUTE.name==='deck')render();});return;}
  const need=[...new Set(lnDeckAll().map(x=>x.id))].filter(id=>!LN.open[id]&&!LN.gone.has(id));
  if(need.length){v.innerHTML=`<p class="mut" role="status">${esc(STR.ln.loading)}</p>`;
    Promise.all(need.map(id=>lnCard(id).catch(()=>{LN.gone.add(id);}))).then(()=>{if(ROUTE.name==='deck')render();});return;}
  const all=lnDeckAll().filter(x=>LN.open[x.id]);
  if(!LN.deck){const due=all.filter(x=>x.due<=Date.now()),nd=lnNextDue();
    v.innerHTML=`<div class="ln-deck"><h1>${esc(STR.ln.deckT)}</h1><p class="mut ln-lead">${esc(STR.ln.deckLead)}</p>
      <section class="card ln-dk">${!all.length?`<p>${esc(STR.ln.deckEmpty)}</p><button type="button" class="btn pri" data-go="cards">${esc(STR.ln.cardsT)}</button>`
      :due.length?`<p><b>${esc(STR.gn.dueRun(due.length,Math.min(due.length,ROUTE.view==='go'?CONFIG.today.goPrompts:CONFIG.learn.deckSession)))}</b></p><button type="button" class="btn pri" data-ln="dstart" data-fk="ln-dstart">${esc(STR.ln.deckStart(Math.min(due.length,ROUTE.view==='go'?CONFIG.today.goPrompts:CONFIG.learn.deckSession)))}</button>`
      :`<p>${esc(STR.ln.dueNone)} ${nd?esc(STR.ln.nextOn(lnDayLabel(nd))):''}</p><button type="button" class="btn" data-ln="dstart" data-early="1" data-fk="ln-dstart">${esc(STR.ln.practise)}</button>`}</section></div>`;return;}
  const s=LN.deck;
  if(s.i>=s.q.length){const g=s.got;s.done=true;v.innerHTML=`<div class="ln-deck"><h1>${esc(STR.ln.deckT)}</h1><section class="card ln-dk"><p id="lnDkEnd" tabindex="-1">${esc(STR.ln.deckDone(g,s.n))}${s.early?' '+esc(STR.ln.earlyNote):''}</p>
      <div class="row"><button type="button" class="btn pri" data-go="today">${esc(STR.ln.back)}</button><button type="button" class="btn" data-go="cards">${esc(STR.ln.cardsT)}</button></div></section></div>`;return;}   // kept until you leave #deck (a rotate re-render shows it again)
  const x=s.q[s.i],card=LN.open[x.id],r=card.remember.find(q=>q.id===x.r);
  v.innerHTML=`<div class="ln-deck"><h1>${esc(STR.ln.deckT)}</h1>
    <section class="card ln-dk" aria-labelledby="lnDkQ"><div class="row"><span class="xs mut">${esc(STR.ln.deckLeft(s.q.length-s.i))}</span><span class="sp"></span><button type="button" class="lk xs" data-go="card=${esc(x.id)}">${esc(card.title)} · ${esc(x.id)}</button></div>
      <p class="ln-dq" id="lnDkQ" tabindex="-1"><b>${esc(r.q)}</b></p>
      ${s.shown?`<div class="ln-da" id="lnDkA" tabindex="-1"><p>${esc(lnPlain(r.a))}</p></div>
        <div class="row ln-grade"><button type="button" class="btn pri" data-ln="dgot" data-fk="ln-dgot">✓ ${esc(STR.ln.gotIt)}</button><button type="button" class="btn" data-ln="dno" data-fk="ln-dno">↻ ${esc(STR.ln.notYetD)}</button></div>`
      :`<button type="button" class="btn pri" data-ln="dshow" data-fk="ln-dshow">${esc(STR.ln.showAns)}</button>`}
    </section></div>`;
};
function lnDeckAct(a,b){
  if(a==='dstart'){const all=lnDeckAll().filter(x=>LN.open[x.id]);
    const q=(b.dataset.early?all.sort((p,q)=>p.due-q.due):all.filter(x=>x.due<=Date.now()).sort((p,q)=>p.due-q.due)).slice(0,ROUTE.view==='go'?CONFIG.today.goPrompts:CONFIG.learn.deckSession);   // #deck=go: On the go (≤ 5 min)
    LN.deck={q,i:0,n:q.length,got:0,shown:false,again:new Set(),early:!!b.dataset.early};render();$('#lnDkQ')?.focus();return;}
  const s=LN.deck;if(!s||!s.q)return;const x=s.q[s.i];
  if(a==='dshow'){s.shown=true;render();$('#lnDkA')?.focus();return;}
  if(a==='dgot'||a==='dno'){const ok=a==='dgot';
    if(!s.again.has(x.k)){if(x.due<=Date.now())lnDeckGrade(x.k,ok);if(ok)s.got++;}   // the first answer sets the schedule — only for a due prompt: practising early never moves a prompt on (G-Learn, method 12)
    if(!ok&&!s.again.has(x.k)){s.again.add(x.k);s.q.push(x);}  // a miss comes back once at the end of the session
    s.i++;s.shown=false;render();($('#lnDkQ')||$('#lnDkEnd'))?.focus();}}

/* Today's Cards module is now folded into the "Next up" snap row + compact line (U3, 10-today.js); the On the go / Study plans stay in 20-lessons.js lsTodayHtml. */

/* ---------- events (one delegated listener) ---------- */
document.addEventListener('click',e=>{const b=e.target.closest('[data-ln]');if(!b)return;const a=b.dataset.ln;
  if(b.getAttribute('aria-disabled')==='true')return;
  if(a.startsWith('d')&&ROUTE.name==='deck'){lnDeckAct(a,b);return;}
  if(ROUTE.name==='cards'){
    if(a==='view'){LN.view=b.dataset.v;lnCardsRepaint();return;}
    if(a==='filtopen'){$('#lnFiltSh')?.showModal();return;}
    if(a==='filtclose'){$('#lnFiltSh')?.close();return;}
    if(a==='filtclear'){LN.filt={st:'',ch:'',tier:'',has3d:false};const d=$('#lnFiltSh');
      if(d){$('#lnfSt',d).value='';$('#lnfCh',d).value='';$('#lnfTier',d).value='';$('#lnfHas3d',d).checked=false;}
      lnCardsRepaint();return;}
    return;}
  const card=lnHere();if(!card)return;
  if(card.hw&&!['pick','hwok','mv','order','next','rwords','rcheck','rshow','lcheck','fold','fcheck','zoom','tochk'].includes(a))return;
  if(a==='ref'){e.preventDefault();const o=b.getAttribute('aria-expanded')!=='true',box=document.getElementById('lnR-'+b.dataset.k);b.setAttribute('aria-expanded',o);if(box)box.classList.toggle('hidden',!o);return;}
  if(a==='srcv'){const v=b.dataset.v;if(!CONFIG.learn.srcViews.includes(v)||card.kind==='guide')return;state.settings.src=v;state.settings.t=Date.now();stSave();   // a tap is a choice: it is saved even on the view a &facts link already shows (else the view would flip back)
    if(ROUTE.facts){ROUTE.facts=null;ROUTE.raw=ROUTE.raw.replace(/&facts=[a-z]+/,'');history.replaceState(history.state,'','#'+ROUTE.raw);}   // the saved choice wins once you switch
    lnSVPaint(card);dlog('learn','facts view',v,card.id);return;}
  if(a==='level'){const l=b.dataset.l;state.settings.level=l;state.settings.t=Date.now();stSave();$('#lnBody').innerHTML=lnBodyHtml(card,l);
    $$('.ln-lv [data-l]').forEach(x=>x.setAttribute('aria-current',x===b));{const h=$('#lnLvH');if(h)h.textContent=lnLvHelp(l);}if(LN.ex[card.id]&&LN.ex[card.id].shown)lnPaint('expl');return;}
  if(['start','pick','mv','order','next','rwords','rcheck','rshow','lcheck','fold','fcheck','hwok'].includes(a)){lnCheckAct(card,a,b);return;}
  if(a==='zoom'){lnZoom(card,b.dataset.k);return;}
  if(a==='reread'){if(!lnRun(card.id))return;dlog('learn','read again — run ended unscored',card.id);delete LN.ck[card.id];lnPaint('check');toast(STR.ln.runEnded);   // D-053: no run counted, answers already given stay logged
    const bd=$('#lnBody');if(bd){bd.scrollIntoView({block:'start',behavior:motionReduced()?'auto':'smooth'});bd.focus({preventScroll:true});}return;}
  if(a==='tochk'){const q=$('#lnQ');if(q){q.setAttribute('tabindex','-1');q.focus();}return;}
  if(a==='exshow'){LN.ex[card.id]={shown:true};lnPaint('expl');$('#lnModel')?.focus();return;}
  if(a==='exyes'){lnSet(card.id,'exp');LN.ex[card.id]=null;lnPaint('expl');lnPaint('status');$('#lnExT')?.setAttribute('tabindex','-1');$('#lnExT')?.focus();return;}
  if(a==='exno'){LN.ex[card.id]=null;lnPaint('expl');$('#lnExT')?.setAttribute('tabindex','-1');$('#lnExT')?.focus();}
});
document.addEventListener('click',e=>{if(e.target.id!=='lnFiltSh')return;const r=e.target.getBoundingClientRect();   // only a tap on the backdrop (outside the sheet) closes it
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)e.target.close();});
document.addEventListener('change',e=>{const t=e.target;if(!t.matches||!t.matches('[data-filt]')||ROUTE.name!=='cards')return;
  LN.filt[t.dataset.filt]=t.dataset.filt==='has3d'?t.checked:t.value;lnCardsRepaint();});
document.addEventListener('keydown',e=>{if(e.key===' '&&e.target.matches&&e.target.matches('a.ln-ref')){e.preventDefault();e.target.click();}});   // role=button: Space too
/* label drill: one select per pin; the pin glows while its select has focus */
document.addEventListener('change',e=>{const t=e.target;if(!t.matches||!t.matches('[data-lnpin]'))return;const card=lnHere(),ck=card&&lnCk(card);if(!ck)return;
  ck.sel[+t.dataset.lnpin]=t.value===''?null:+t.value;const q=card.checks[ck.i],btn=$('[data-ln="lcheck"]');if(btn)btn.disabled=!q.pins.every((_,i)=>ck.sel[i]!=null);});
document.addEventListener('focusin',e=>{const t=e.target,i=t.matches&&t.matches('[data-lnpin]')?+t.dataset.lnpin:-1;if(SC.drill&&SC.pinFocus!==i){SC.pinFocus=i;scOverlay();}});
function lnPinSync(){const card=lnHere();if(!card||!lnLiveQ(card)||!SC.drill)return;
  if(LN.pinAbove===lnTwoPane()){const fk=document.activeElement&&document.activeElement.dataset&&document.activeElement.dataset.fk,hd=card.hw&&hwHeld(PK.hw);lnPaint('check');const n=fk&&$(`#lnCheck [data-fk="${CSS.escape(fk)}"]`);if(n)n.focus({preventScroll:true});else if(hd)hwFocus();return true;}}   // the pinned block moves above / back into the question
onDevice(()=>{const card=lnHere();if(card&&lnLiveQ(card)&&SC.drill&&!lnPinSync())lnDrillMount(card);});
addEventListener('resize',()=>{if(lnHere())requestAnimationFrame(()=>{if(!lnPinSync()){clearTimeout(LN.pinT);LN.pinT=setTimeout(lnPinFit,120);}});});   // phone/tablet portrait ↔ two panes: the drill moves with the layout
/* L1F (G-Learn): a run never survives leaving its card (other screens show labels) */
addEventListener('hashchange',()=>{clearTimeout(LN.readT);{const r=parseHash(location.hash);for(const id of Object.keys(LN.ck))if(lnRun(id)&&!(r.name==='card'&&r.id===id)){delete LN.ck[id];dlog('learn','left the card — run ended unscored',id);}if(r.name!=='card')SC.runOff=false;}{const r=parseHash(location.hash);if(LN.keep&&!(LN.keep.hw?r.raw===ROUTE.raw:r.name==='card'&&r.id===LN.keep.card)){SC.st[LN.keep.id]=LN.keep.st;LN.keep=null;SC.drill=null;LN.drillKey=null;SC.cur=null;}}if(parseHash(location.hash).name!=='deck'&&LN.deck&&(!LN.deck.q||LN.deck.done))LN.deck=null;});
