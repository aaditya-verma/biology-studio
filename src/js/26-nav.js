/* Biology Studio — graph-aware navigation (GAN; merges MBL): sheets that open over the page you are on, and exact Back.
   Owner doc: build/design-plan.md §3 (addresses, Back) + §4 (screens). Index data: content/structure-index.json (tools/index — generated, never by hand).
   How it works: a sheet is a step in the app's history (history.state.sheet = {k, id}) with the same address as the page under it. Back closes the sheet first;
   a jump out of a sheet is the next step, so Back from there opens the same sheet again, on the same page, at the same scroll place (05-router.js posKeep/posRestore).
   Kinds of sheet: GN.kinds[k] = {title(id), html(id), ready?()} — a Promise from ready() fills the sheet when its data is in.
   ?debug=nav: each open, close and jump. EDIT: words in STR.gn; sizes in app.css §GAN; times in CONFIG.nav2. */
'use strict';
const GN={kinds:{},open:null,from:null,scr:{},fold:new Set(),row:{}};
const gnKey=s=>s?s.k+'|'+s.id:'';
function gnDialog(){let d=$('#gnSh');if(d)return d;
  d=document.createElement('dialog');d.id='gnSh';d.className='sheet gn-sheet';d.setAttribute('aria-labelledby','gnT');document.body.appendChild(d);
  d.addEventListener('cancel',e=>{e.preventDefault();gnClose();});   // Esc = Back
  d.addEventListener('toggle',e=>{const k=e.target.dataset&&e.target.dataset.fold;if(k)GN.fold[e.target.open?'add':'delete'](k);},true);   // a fold stays as it was left when Back opens the sheet again
  d.addEventListener('close',()=>{if(GN.open)gnClose();});           // dragged shut on a phone (06-shell.js sheetDrag)
  d.addEventListener('click',e=>{if(e.target!==d)return;const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)gnClose();});
  return d;}
/* is the sheet about to open over a 3D model? Then the model gets room (gnRoom). A card counts when most of its model is in sight */
const gnOver=()=>{const v=$v('#vwStage');return !!v&&(ROUTE.name==='scene'||ROUTE.name==='card'&&lookSeen(v)>=CONFIG.nav2.room.seen);};
/* open = one step in the history */
function gnOpen(k,id,opener){if(!GN.kinds[k])return false;if(pkLocked()){pkBlock();return false;}   // CPA: exploring off - a sheet is a list of ways out
  const s={k,id,over:GN.open?GN.open.over:gnOver()};if(gnKey(GN.open)===gnKey(s))return true;
  if(GN.open){const b=$('#gnB');GN.scr[gnKey(GN.open)]=b?b.scrollTop:0;}else GN.from=gnMark(opener||document.activeElement);
  scStop();const T=$('#gnTip');if(T)T.remove();   // Play stops first: the day under a sheet stays still
  posKeep();HIST.n++;HIST.names[HIST.n]=ROUTE.name;for(const n of Object.keys(HIST.pos))if(+n>=HIST.n)delete HIST.pos[n];
  history.pushState({bs:'app',n:HIST.n,sheet:s,from:GN.from},'',location.hash||'#'+CONFIG.home);
  delete GN.scr[gnKey(s)];delete GN.row[gnKey(s)];gnShow(s);syncShell();return true;}
function gnClose(){if(!GN.open||HIST.busy)return;if(history.state&&history.state.sheet){HIST.busy=true;setTimeout(()=>{HIST.busy=false;},700);history.back();}else gnHide();}
/* the control that opened the sheet, as a selector: it survives a redraw and gets the focus back */
function gnMark(el){if(!el||el===document.body||!el.closest)return null;if(el.id)return '#'+CSS.escape(el.id);
  for(const a of ['data-gn','data-go'])if(el.hasAttribute(a)){const box=el.closest('[id]');return (box?'#'+CSS.escape(box.id)+' ':'')+`[${a}="${CSS.escape(el.getAttribute(a))}"]`;}return null;}
/* the index is on its way, or could not be loaded (offline before the first visit) */
const gnWait=()=>GI.bad?`<p role="status">${esc(STR.gn.ixFail)}</p><button type="button" class="btn" data-gnretry>${esc(STR.retry)}</button>`:'<p class="mut" role="status">…</p>';
/* what a sheet may show now: while a question is open only the trail opens, and it has no jumps. The one gate for every kind, however the sheet was opened (link, tap, Back) */
const gnBody=s=>s.k==='trail'||gnMay()?{t:GN.kinds[s.k].title(s.id),h:!GI.d&&GN.kinds[s.k].ix?gnWait():GN.kinds[s.k].html(s.id)}:{t:STR.gn.jumpsT,h:`<p class="sm mut">${esc(STR.gn.inCheck)}</p>`};
function gnShow(s){const d=gnDialog(),K=GN.kinds[s.k];GN.open=s;dlog('nav','sheet',gnKey(s));
  const fill=()=>{if(gnKey(GN.open)!==gnKey(s))return;const B=gnBody(s);
    d.dataset.k=s.k;d.innerHTML=`<div class="grip" aria-hidden="true"><span></span></div><div class="row gn-h"><h2 id="gnT" tabindex="-1">${esc(B.t)}</h2><span class="sp"></span><button type="button" class="btn icon ghost" id="gnX" aria-label="${esc(STR.close)}" title="${esc(STR.close)}">${icon('close',20)}</button></div><div class="gn-b" id="gnB">${B.h}</div>`;
    $('#gnX').onclick=gnClose;document.documentElement.classList.toggle('gn-over',!!s.over);const b=$('#gnB');b.scrollTop=GN.scr[gnKey(s)]||0;if(!d.open)d.showModal();const w=GN.row[gnKey(s)];(w&&$v(w)||$('#gnT')).focus({preventScroll:true});   // back in a sheet: the row you used
    cueSoon();gnRoom();};
  fill();const p=K.ready&&K.ready(s.id);if(p)p.then(fill,()=>{});}
function gnHide(quiet){const d=$('#gnSh'),b=$('#gnB');if(GN.open&&b)GN.scr[gnKey(GN.open)]=b.scrollTop;GN.open=null;if(d&&d.open)d.close();gnRoom();
  const t=!quiet&&GN.from&&$v(GN.from);GN.from=null;if(t)t.focus({preventScroll:true});}
/* over a 3D model: while a sheet is open the stage takes the free screen beside or above it and the model fits itself in, so the sheet never covers it (C13). On a card the page first moves the model to the top; closing gives the place back (gnSync) */
function gnRoom(){const h=document.documentElement,d=$('#gnSh'),st=GN.open&&GN.open.over&&d&&d.open?$v('#vwStage'):null;h.classList.remove('gn-low','gn-side');if(!st){if(!GN.open)h.classList.remove('gn-over');return;}
  const G=CONFIG.nav2.room;let r=st.getBoundingClientRect();const side=d.offsetLeft>r.left+80;if(!side&&ROUTE.name==='card'){scrollBy({top:r.top-$('.top').getBoundingClientRect().bottom-G.gap,behavior:'instant'});r=st.getBoundingClientRect();}
  if(side){const w=Math.min(r.right-d.offsetLeft+G.gap,r.width-G.min);if(w>G.gap){h.style.setProperty('--gn-w',Math.round(w)+'px');h.classList.add('gn-side');}}
  else{const t=Math.max(G.min,d.offsetTop-r.top-G.gap);if(t<r.height){h.style.setProperty('--gn-h',Math.round(t)+'px');h.classList.add('gn-low');}}}
let gnRT=0;addEventListener('resize',()=>{clearTimeout(gnRT);gnRT=setTimeout(gnRoom,200);});
/* called by routeChanged: true = only a sheet changed, the page under it stays as it is */
function gnSync(st){const want=st&&st.sheet&&GN.kinds[st.sheet.k]?st.sheet:null,had=GN.open;if(!want&&!had)return false;
  if(st&&st.from)GN.from=st.from;
  if(!want){const back=posStop||had.over&&ROUTE.name==='card';syncShell();gnHide();if(back)posRestore();return true;}   // the shell first: it redraws, then the focus goes back to the control
  if(gnKey(want)!==gnKey(had)){if(had){const b=$('#gnB');GN.scr[gnKey(had)]=b?b.scrollTop:0;}gnShow(want);}
  syncShell();return true;}

/* ---------- MBL 2: a concept link on a Learn card opens over the card; the bottom bar stays on Learn ---------- */
GN.kinds.concept={title:id=>{const o=MAPD.byId[id];return o?o.name:id;},
  ready:()=>MAPD.M?null:mapLoad(),
  html:id=>{const o=MAPD.byId[id];if(!MAPD.M)return `<p class="mut" role="status">…</p>`;if(!o)return `<p class="empty">${esc(STR.noConcept(id))}</p>`;
    return bmConcept(o).replace(/<h1 id="cpT"[^>]*>[\s\S]*?<\/h1>/,'').replace('aria-labelledby="cpT"','aria-labelledby="gnT"').replace(/<button[^>]*data-act="closestack"[\s\S]*?<\/button>/,'')
      +`<div class="row gn-foot"><button type="button" class="btn" data-go="concept=${esc(id)}" data-gnout>${esc(STR.gn.inMap)}</button></div>`;}};
document.addEventListener('click',e=>{const b=e.target.closest('[data-go^="concept="]');if(!b||ROUTE.name!=='card'||b.hasAttribute('data-gnout'))return;
  e.preventDefault();e.stopPropagation();gnOpen('concept',b.dataset.go.slice(8),b);},true);

/* ---------- the structure index (generated; loaded once: with the first 3D scene, or the first sheet that needs it) ---------- */
const GI={d:null,p:null,bad:false};
function giLoad(){if(!GI.p)GI.p=fetch(CONFIG.nav2.indexUrl,{cache:'no-cache'}).then(r=>{if(!r.ok)throw new Error('HTTP '+r.status);return r.json();}).then(d=>{GI.d=d;GI.bad=false;dlog('nav','index',Object.keys(d.structures).length,'structures');return d;})
  .catch(e=>{GI.p=null;GI.bad=true;dlog('nav','index failed',e.message);return null;});return GI.p;}
const giOf=id=>GI.d&&Object.hasOwn(GI.d.structures,id)?GI.d.structures[id]:null;
/* what a scene's layer, or one of its labels, stands for: an id list (a layer may cover several structures; a guide stands for none) */
const giSc=id=>GI.d&&GI.d.scenes[id]||{layers:{},labels:[]};
const giLayer=(scene,layer)=>giSc(scene).layers[layer]||[];
const giLabel=(scene,layer,text)=>[...new Set(giSc(scene).labels.filter(l=>l.layer===layer&&l.text===text).flatMap(l=>l.ids))];

/* ---------- rules: what may be opened now (mode-aware) ----------
   check = a question is open (card Check, drill, board Test me, player Check): nothing that names a part, a day or another card's answer. */
function gnMode(){const r=ROUTE;if(r.name==='pack')return typeof hwOn==='function'&&hwOn()?'check':'learn';if(r.name==='card')return lnRun(r.id)||(typeof SC!=='undefined'&&SC.drill)?'check':'learn';if(r.name==='board')return r.mode==='test'?'check':'learn';
  if(r.name==='ep')return PL.open&&PL.open.kind==='check'?'check':'player';if(r.name==='mix'||r.name==='deck')return 'check';return r.name==='scene'?'explore':'learn';}
const gnMay=()=>gnMode()!=='check';

/* ---------- 2 · the "Where am I" pill: chapter · idea · day · id, in the top bar (always in view, covers nothing). A tap opens the trail ---------- */
const GN_PILL=['card','scene','ep','board'];
function gnHere(){const r=ROUTE,B=MAPD.byId,h={ch:null,idea:'',day:null,id:r.id||''},vis=c=>SC.st&&SC.st[c]&&SC.st[c].day;
  if(r.name==='card'){const c=LN.open[r.id];h.ch=r.id.slice(0,3);h.idea=c?c.title:B[r.id]?B[r.id].name:'';if(c&&c.scene&&SC.inline)h.day=vis(c.scene.id);}
  else if(r.name==='scene'){const s=SC.idx&&SC.idx.scenes.find(x=>x.id===r.id);h.ch=(r.id||'').slice(3,6);h.idea=s?s.title:'';h.day=vis(r.id);}
  else if(r.name==='board'){h.ch=r.ch;h.id=r.ch+(r.stop?'.B.s'+r.stop:'.B');h.idea=(bdStops(r.ch).find(x=>x.id===h.id)||{title:STR.bd.title}).title;}
  else if(r.name==='ep'){h.ch=CONFIG.player.chapter[r.id]||null;const p=PL.play,k=p&&PL.media?plIdeaAt(p,PL.media.currentTime):-1;h.idea=p?(k>=0?p.ideas[k].title:p.title):'';}
  if(!gnMay()||lvNow())h.day=null;   // the day may be the question, now or in the next one
  if(h.day!=null&&!isFinite(h.day))h.day=null;return h;}
function gnPillHtml(){const h=gnHere(),d=h.day!=null?STR.gn.day(fmtDay(h.day)):'',full=[h.ch&&STR.ls.chShort(h.ch),h.idea,d,h.id].filter(Boolean);
  return `<button type="button" class="gn-pill" id="gnPill" data-gn="trail" aria-haspopup="dialog" aria-label="${esc(STR.gn.pill+': '+full.join(', '))}">${h.ch?`<b>${esc(STR.ls.chShort(h.ch))}</b>`:''}<span class="gn-pi">${esc(h.idea)}</span>${d?`<span class="gn-pd">${esc(d)}</span>`:''}<span class="gn-pid mono">${esc(h.id)}</span></button>`;}
function gnPill(){const c=$('#crumbs');if(!c||PK.cur&&PK.cur.n||!GN_PILL.includes(ROUTE.name)||!ROUTE.id&&!ROUTE.ch)return;const h=gnPillHtml(),b=$('#gnPill');document.documentElement.classList.add('has-pill');if(b&&b.outerHTML===h)return;
  const t=document.createElement('template');t.innerHTML=h;const n=t.content.firstChild;
  if(b&&b.children.length===n.children.length){b.setAttribute('aria-label',n.getAttribute('aria-label'));[...n.children].forEach((x,i)=>{const o=b.children[i];if(o.className===x.className&&o.textContent!==x.textContent)o.firstChild?o.firstChild.data=x.textContent:o.textContent=x.textContent;});if(b.outerHTML===h)return;}   // the same button while the day runs: a press is never lost
  const f=b&&document.activeElement===b;c.innerHTML=h;if(f)$('#gnPill').focus({preventScroll:true});}
let gnPT=0;function gnPillSoon(){if(gnPT)return;gnPT=setTimeout(()=>{gnPT=0;gnPill();},120);}   // the day slider and the player move it: at most 8 times a second

/* ---------- sheet: the trail (where this sits, where you came from, where to go next) ---------- */
/* a row for the page you are on is not a jump: it says so */
const gnRow=(go,t,sub,extra)=>go===ROUTE.raw||go.startsWith('card=')&&ROUTE.name==='card'&&go==='card='+ROUTE.id?`<p class="lrow gn-row gn-now"><span class="nm">${esc(t)}<br><span class="xs mut">${esc(STR.gn.hereNow)}</span></span></p>`:`<button type="button" class="lrow gn-row" data-go="${esc(go)}"${extra||''}><span class="nm">${esc(t)}${sub?`<br><span class="xs mut">${esc(sub)}</span>`:''}</span>${icon('fwd',18)}</button>`;
const gnSec=(t,h,none)=>h?`<section class="gn-s"><h3>${esc(t)}</h3>${h}</section>`:none?`<section class="gn-s"><h3>${esc(t)}</h3><p class="sm mut">${esc(none)}</p></section>`:'';
/* long tails fold; what is open stays open on Back */
const gnFold=(t,h)=>{const k=gnKey(GN.open)+'|'+t;return h?`<details class="ln-more gn-fold" data-fold="${esc(k)}"${GN.fold.has(k)?' open':''}><summary class="sm">${esc(t)}</summary>${h}</details>`:'';};
const gnCh=id=>STR.ls.chShort(id.slice(0,3));
const gnCardGo=id=>LN.idx&&LN.idx.cards.some(c=>c.id===id&&lnVisible(c))?'card='+id:'concept='+id;
const gnName=id=>{const c=LN.idx&&LN.idx.cards.find(x=>x.id===id&&lnVisible(x));return c?c.title:MAPD.byId[id]?MAPD.byId[id].name:id;};
/* 4 · jumps from the graph for one card */
function gnJumps(id){const o=MAPD.byId[id],due=[...new Set(lnDeckDue().map(x=>x.id))].filter(x=>x!==id),K=CONFIG.nav2.jumps,L=a=>a.slice(0,K).map(i=>gnRow(gnCardGo(i),gnName(i),gnCh(i))).join('');
  return gnSec(STR.gn.needs,o&&L(o.prereq),STR.gn.needsNone)+gnSec(STR.gn.unlocks,o&&L(o.unlocks),STR.gn.unlocksNone)+gnSec(STR.gn.due,due.length?gnRow('deck=go',STR.gn.recall(due.length,Math.min(due.length,CONFIG.today.goPrompts)),STR.gn.recallS):'');}
const gnCardHere=()=>ROUTE.name==='card'?ROUTE.id:ROUTE.name==='scene'?((SC.idx&&SC.idx.scenes.find(s=>s.id===ROUTE.id)||{cards:[]}).cards.find(c=>LN.idx&&LN.idx.cards.some(x=>x.id===c&&lnVisible(x)))||null):null;
const gnNeed=()=>Promise.all([MAPD.M?null:mapLoad(),LN.idx?null:lnLoad().catch(()=>null),SC.idx?null:scIndexLoad(),GI.d?null:giLoad()]);
GN.kinds.trail={title:()=>STR.gn.pill,ready:()=>MAPD.M&&LN.idx&&SC.idx&&GI.d?null:gnNeed(),html:()=>{const h=gnHere(),o=MAPD.byId[gnCardHere()],ch=h.ch&&MAPD.M&&MAPD.M.chapters.find(c=>c.id===h.ch),sec=o&&MAPD.M.sections.find(s=>s.id===o.sec);
  if(!gnMay())return `<p>${esc([h.ch&&STR.ls.chShort(h.ch),h.idea].filter(Boolean).join(' · '))}</p><p class="sm mut">${esc(STR.gn.inCheck)}</p>`;
  const back=[];for(let n=HIST.n-2,seen=new Set([ROUTE.raw]);n>0&&back.length<CONFIG.nav2.steps;n--){const p=HIST.pos[n];if(!p||seen.has(p.raw))continue;seen.add(p.raw);back.push(`<button type="button" class="lrow gn-row" data-gnback="${n}">${icon('back',18)}<span class="nm">${esc(gnTitle(p.raw))}</span></button>`);}
  return gnSec(STR.gn.sits,(ch?gnRow('map='+ch.id,ch.id+' '+ch.title,STR.gn.chapter):'')+(sec?gnRow('map='+o.ch+'&sec='+o.sec,sec.id+' '+sec.title,STR.gn.section):'')+(h.day!=null?`<p class="sm gn-here">${esc(STR.gn.day(fmtDay(h.day)))}</p>`:'')+(h.id?`<p class="xs mut mono">${esc(h.id)}</p>`:''))
    +gnSec(STR.gn.came,back.join(''))+(o?gnJumps(o.id):'')+(h.day!=null?gnFold(STR.gn.alsoT(fmtDay(h.day)),gnDayHtml(h.day)):'');}};
function gnTitle(raw){const r=parseHash('#'+raw);return r.name==='card'||r.name==='concept'?gnName(r.id):r.name==='scene'&&r.id?((SC.idx&&SC.idx.scenes.find(s=>s.id===r.id))||{title:r.id}).title:r.name==='map'&&r.ch?STR.ls.chShort(r.ch):r.name==='ep'?r.id:STR.nav[navOf(r)]||STR.app;}

/* ---------- 5 · also on this day: what else changes in the body (each row opens its card), then the other scenes that reach this day ---------- */
/* a card that says "week 5" is shown as "week 5", never as a day (DSK.q-SIWEEK) */
function gnWhen(r){const [a,b]=r.days,U={week:7,month:30}[r.basis],x=U?Math.ceil(a/U):a,y=U?Math.ceil(b/U):b;return STR.gn.when[r.basis in STR.gn.when?r.basis:'day'](x,y);}
/* a day row says what changes; put the part's name first unless the words already hold it */
function gnSubject(r){const n=r.ids.filter(giOf).map(i=>giOf(i).name.replace(/ *\(.*?\)/g,'')),w=r.what.toLowerCase();return !n.length||n.some(x=>w.includes(x.toLowerCase().replace(/s$/,'')))?'':n.slice(0,2).join(', ')+(n.length>2?' +'+(n.length-2):'')+': ';}
function gnChanges(day){const d=Math.round(day),here=gnCardHere();return GI.d&&day!=null?GI.d.days.filter(r=>r.basis!=='order'&&r.days[0]<=d&&d<=r.days[1]&&r.card!==here).sort((p,q)=>(p.days[1]-p.days[0])-(q.days[1]-q.days[0])).slice(0,CONFIG.nav2.dayRows):[];}
function gnDayList(day){const here=ROUTE.name==='scene'?ROUTE.id:SC.inline;return SC.idx&&day!=null?SC.idx.scenes.filter(s=>s.id!==here&&s.days[0]-1e-6<=day&&day<=s.days[1]+1e-6).map(s=>({s,card:s.cards.find(c=>LN.idx&&LN.idx.cards.some(x=>x.id===c&&lnVisible(x)))})):[];}
function gnDayHtml(day){return gnChanges(day).map(r=>gnRow('card='+r.card,gnSubject(r)+r.what,gnWhen(r)+' · '+gnName(r.card))).join('')
  +gnSec(STR.gn.dayScenes,gnDayList(day).map(({s,card})=>`<div class="gn-two">${card?gnRow('card='+card,gnName(card),s.title):''}<button type="button" class="btn sm" data-go="scene=${esc(s.id)}&day=${esc(fmtDay(day))}" aria-label="${esc(STR.dk.open3d+': '+s.title)}">3D</button></div>`).join(''));}

/* ---------- 3 · the structure sheet: where the studio shows this part ---------- */
const gnStRow=(id,sub)=>giOf(id)?`<button type="button" class="lrow gn-row" data-gn="st|${esc(id)}"><span class="nm">${esc(giOf(id).name)}${sub?`<br><span class="xs mut">${esc(sub)}</span>`:''}</span>${icon('fwd',18)}</button>`:'';
GN.kinds.st={ix:1,title:id=>(giOf(id)||{name:STR.gn.noStT}).name,ready:GN.kinds.trail.ready,html:id=>{const s=giOf(id);if(!s)return `<p class="mut" role="status">${esc(STR.gn.noSt)}</p>`;
  const scn=x=>(SC.idx&&SC.idx.scenes.find(q=>q.id===x.id)||{title:x.id}).title,here=ROUTE.name==='scene'?ROUTE.id:null,eps=CONFIG.player.eps,card=x=>gnRow('card='+x.card,gnName(x.card),x.more?STR.gn.inMore:gnCh(x.card)),[first,...more]=s.teach;
  const named=t=>gnSec(t,s.cards.map(c=>gnRow('card='+c,gnName(c),gnCh(c))).join(''));
  const dif=[...new Map(s.differs.map(x=>[x.text||x.card,x])).values()];
  return gnSec(STR.gn.teach,first&&card(first),s.pending?STR.gn.pending:STR.gn.teachNone)
    +gnSec(STR.gn.differs,dif.map(x=>gnRow('card='+x.card,x.text||gnName(x.card),x.text?gnName(x.card):STR.gn.newer)).join(''))
    +(first?'':named(STR.gn.until))
    +gnSec(STR.gn.scenes,s.scenes.filter(x=>x.id!==here).map(x=>gnRow('scene='+x.id+'&day='+fmtDay(x.days[0]),scn(x),STR.gn.days(fmtDay(x.days[0]),fmtDay(x.days[1])))).join(''))
    +gnSec(STR.gn.eps,s.episodes.filter(x=>eps.includes(x.ep)).map(x=>gnRow(`ep=${x.ep}&cut=${x.cut}&t=${x.t}`,x.title||x.ep,STR.gn.at(STR.player.cuts[x.cut]||x.cut,x.t))).join(''))
    +gnFold(STR.gn.more,gnSec(STR.gn.teachMore,more.map(card).join(''))+(first?named(STR.gn.cards):'')
    +gnSec(STR.gn.boards,s.boards.filter(x=>bdSeen(x.ch)).map(x=>gnRow(`board=${x.ch}&stop=${x.stop}`,x.title,STR.ls.chShort(x.ch)+' · '+STR.gn.stop(x.stop))).join(''))
    +gnSec(STR.gn.sources,s.sources.length?`<div class="row">${s.sources.map(r=>`<button type="button" class="btn sm" data-go="res=research&id=${esc(r)}">${esc(r)}</button>`).join('')}</div>`:''))
    +(FLAGS.test?`<div class="row gn-foot"><span class="xs mut mono">${esc(id)}</span>${editBtn('structure',id,'content/E/structures/aliases.json')}</div>`:'');}};
/* one layer that covers several structures: the reader says which one */
GN.kinds.pick={ix:1,title:()=>STR.gn.pickT,ready:GN.kinds.trail.ready,html:v=>v.split(',').map(i=>gnStRow(i)).join('')||`<p class="sm mut">${esc(STR.gn.noSt)}</p>`};
/* open what was meant: one structure = its sheet, several = the list */
function gnOpenIds(ids,opener){const L=ids.filter(giOf);if(!L.length)return false;return L.length===1?gnOpen('st',L[0],opener):gnOpen('pick',L.join(','),opener);}

/* ---------- the 3D viewer: a tap on a part or its label opens its sheet; the dock button lists them all (keyboard, screen reader, small parts) ---------- */
const gnDockBtn=()=>`<button type="button" class="btn icon gn-dock" data-gn="scene" data-fk="gn-dock" aria-haspopup="dialog" aria-label="${esc(STR.gn.sceneB)}" title="${esc(STR.gn.sceneB)}">${icon('parts',20)}</button>`;
/* every structure the open scene names, in the order of its labels; the ones on screen today first */
/* is this structure named in that scene on that day? */
const gnDaysIn=(i,sc)=>((giOf(i)||{scenes:[]}).scenes.find(x=>x.id===sc)||{days:[-1,-1]}).days;
const gnShows=(i,sc,day)=>day==null||gnDaysIn(i,sc)[0]-1e-6<=day&&day<=gnDaysIn(i,sc)[1]+1e-6;
function gnSceneParts(S,day){const X=giSc(S.id),ids=[...new Set([...(X.whole||[]),...X.labels.flatMap(l=>l.ids),...Object.values(X.layers).flat()])].filter(giOf),at=i=>gnDaysIn(i,S.id),on=i=>gnShows(i,S.id,day);
  return {now:ids.filter(on),other:ids.filter(i=>!on(i)).map(i=>({id:i,days:at(i)}))};}
GN.kinds.scene={ix:1,title:()=>STR.gn.sceneB,ready:GN.kinds.trail.ready,html:()=>{const S=scCur();if(!S)return '';const h=gnHere(),c=gnCardHere(),P=gnSceneParts(S,h.day);
  const chips=L=>L.length?`<div class="gn-parts">${L.join('')}</div>`:'',chip=(i,d)=>`<button type="button" class="btn sm" data-gn="st|${esc(i)}">${esc(giOf(i).name)}${d?` <span class="mut">· ${esc(d)}</span>`:''}</button>`;
  return gnSec(STR.gn.sceneT,chips(P.now.map(i=>chip(i))),STR.gn.sceneNone)+(c?gnJumps(c):'')
    +gnFold(STR.gn.otherDays,chips(P.other.map(x=>chip(x.id,STR.gn.days(fmtDay(x.days[0]),fmtDay(x.days[1]))))))
    +(h.day!=null?gnFold(STR.gn.alsoT(fmtDay(h.day)),gnDayHtml(h.day)):'');}};
/* the first 3D scene opened on a device says once that parts can be tapped */
/* the tip keeps above the dock and clear of the scale bar, whose words, length and place can change while it shows (scOverlay calls this on every pass).
   TIP: it never covers the day badge, the notes button, the compass or Reset view. No room for the sentence → the short one, then the short one at the left edge; no room for that either → the tip goes, and the next scene tries again, unless it was up for 2 s already */
const GN_TIP_CLEAR=['#vwStamp','#vwDisc','#vwGiz','#vwReset'];   // EDIT: what the tip may not cover
function gnTipPut(t,st){const c=$v('#vwCtl'),sc=$('#vwScale'),s=st.getBoundingClientRect(),b=sc&&sc.getBoundingClientRect(),w=t.offsetWidth,h=t.offsetHeight,l=t.offsetLeft;let y=c?c.offsetHeight+16:12;
  if(b&&b.width&&l<b.right-s.left+6&&l+w>b.left-s.left-6){const lo=s.bottom-b.bottom,hi=s.bottom-b.top;if(y<hi+6&&y+h>lo-6)y=Math.round(hi+8);}if(t.style.bottom!==y+'px')t.style.bottom=y+'px';
  const r=t.getBoundingClientRect();return r.top>=s.top+4&&!GN_TIP_CLEAR.some(q=>{const e=$v(q),o=e&&e.getBoundingClientRect();return o&&o.width&&r.left<o.right+4&&r.right>o.left-4&&r.top<o.bottom+4&&r.bottom>o.top-4;});}
const GN_TIP_TRY=[['tip',''],['tipShort',''],['tipShort','0']];   // EDIT: wording and left margin, tried in order: the sentence, the short one, the short one at the left edge
function gnTipFit(){const t=$('#gnTip'),st=t&&$v('#vwStage');if(!st)return;
  for(let i=+(t.dataset.try||0);i<GN_TIP_TRY.length;i++){const [k,m]=GN_TIP_TRY[i];t.dataset.try=i;if(t.textContent!==STR.gn[k])t.textContent=STR.gn[k];t.style.marginLeft=m;if(gnTipPut(t,st)){t.dataset.on=t.dataset.on||Date.now();return;}}
  if(!t.dataset.on&&!GN.tipGone)vzSay(STR.gn.tip);   // no room on the picture, but a screen reader still says it, once
  t.remove();GN.tipGone=true;if(!(Date.now()-t.dataset.on>2000)){state.settings.tapTip=0;stSave();}dlog('nav','tip','no room, next scene');}
function gnTip(){giLoad();if(state.settings.tapTip||pkLocked()||ROUTE.name!=='scene'||ROUTE.cam||SC.lec)return;setTimeout(()=>{const st=ROUTE.name==='scene'&&!GN.open&&$v('#vwStage');if(!st||state.settings.tapTip||pkLocked()||$('#gnTip'))return;state.settings.tapTip=1;stSave();
  const t=document.createElement('p');t.id='gnTip';t.className='gn-tip';t.setAttribute('role','status');st.appendChild(t);t.textContent=STR.gn.tip;
  gnTipFit();scOverlay();setTimeout(()=>{t.remove();if($v('#vwStage'))scOverlay();},CONFIG.nav2.tipShowMs);},CONFIG.nav2.tipMs);}
/* what lies under a point of the stage: a drawn label first (it sits on top), else the part of the model */
function gnAt(x,y){const S=scCur(),E=SC.eng;if(!S||!E)return [];const lb=$$('#vwLbls .vw-lb:not(.hov)').find(e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);return e.getClientRects().length&&c.visibility!=='hidden'&&+c.opacity>.05&&x>=r.left-4&&x<=r.right+4&&y>=r.top-8&&y<=r.bottom+8;});
  if(lb){const it=(SC.lbl||[]).find(q=>q.k===lb.dataset.k);if(it)return giLabel(S.id,it.layer,it.text);}
  const r=SC.canvas.getBoundingClientRect(),id=E.pick(x-r.left,y-r.top),L=id?giLayer(S.id,id):[],day=gnHere().day,now=L.filter(i=>gnShows(i,S.id,day));return now.length?now:L;}   // a layer changes its name as it grows: only today's structures
/* ?debug=structures: the ids, number of links and state of the tapped shape, in the debug box's log and in a note */
function gnDbg(ids){if(!dbgOn('structures'))return;const n=ids.reduce((a,i)=>{const s=giOf(i);return a+(s?s.teach.length+s.cards.length+s.scenes.length+s.episodes.length+s.boards.length+s.differs.length:0);},0),f=ids.filter(i=>!giOf(i)||giOf(i).pending).map(i=>i+(giOf(i)?' pending':' not in the index')).join(', ');dlog('structures',STR.gn.dbgHit(ids.join(', '),n,f));toast(STR.gn.dbgHit(ids.join(', '),n,f));}
/* one short, still tap with one finger; a second tap, a second finger or a drag = zoom, pinch, turn — never a jump */
const GN_TAP={p:null,t:0,n:0};   // n: a later press or another page cancels a tap that waits for the index
function gnTapOff(){clearTimeout(GN_TAP.t);GN_TAP.t=0;GN_TAP.n++;}
function gnTapGo(p){GN_TAP.t=0;if(GN.open||pkLocked()||lvMute()||SC.drill||!gnMay()||!scCur())return;const L=gnAt(p.x,p.y);dlog('nav','tap',L.join()||'no structure');gnDbg(L);gnOpenIds(L,$('#vwStage'));}
document.addEventListener('pointerdown',e=>{gnTapOff();GN_TAP.p=e.target===SC.canvas&&e.button===0&&e.isPrimary?{x:e.clientX,y:e.clientY,t:e.timeStamp}:null;},true);
document.addEventListener('pointercancel',()=>{GN_TAP.p=null;gnTapOff();},true);
document.addEventListener('dblclick',gnTapOff,true);
document.addEventListener('pointerup',e=>{const p=GN_TAP.p,N=CONFIG.nav2;GN_TAP.p=null;if(!p||lvMute()||SC.drill||!gnMay()||Math.hypot(e.clientX-p.x,e.clientY-p.y)>N.tapPx||e.timeStamp-p.t>N.tapMs)return;
  const twice=GN_TAP.up&&e.timeStamp-GN_TAP.up<N.dblMs;GN_TAP.up=e.timeStamp;if(twice)return;const n=GN_TAP.n,r=ROUTE;GN_TAP.t=setTimeout(()=>{if(r!==ROUTE)return;if(GI.d)gnTapGo(p);else giLoad().then(d=>{if(n!==GN_TAP.n||r!==ROUTE)return;if(d)gnTapGo(p);else toast(STR.gn.ixFail);});},N.dblMs);},true);

/* ---------- the player: the parts named in the idea on screen (the player stops first; back = the same second) ---------- */
function gnPartsNow(ep,cut,play,t){const k=Math.max(0,plIdeaAt(play,t)),d=(play.ideas||[])[k],M=GI.d&&GI.d.moments[ep]&&GI.d.moments[ep][cut],m=M&&d&&M.find(x=>x.idea===d.id);return m?m.ids.filter(giOf):[];}
/* a question of this idea that is still to come, or was closed unanswered: the list would name its answer, so it waits */
const gnAsk=(play,t,shown)=>{const d=(play.ideas||[])[Math.max(0,plIdeaAt(play,t))];return !!d&&(play.checks||[]).some(c=>c.at>=d.start-.05&&c.at<=(d.end??1e9)+.05&&!shown.has(c.line));};
GN.kinds.now={ix:1,title:()=>STR.gn.partsT,ready:GN.kinds.trail.ready,html:()=>PL.play&&PL.media?gnAsk(PL.play,PL.media.currentTime,PL.shown)?`<p class="sm mut">${esc(STR.gn.partsAsk)}</p>`:gnPartsNow(PL.ep,PL.cut,PL.play,PL.media.currentTime).map(i=>gnStRow(i)).join('')||`<p class="sm mut">${esc(STR.gn.partsNone)}</p>`:''};

document.addEventListener('click',e=>{const w=GN.open&&e.target.closest('#gnB button');if(w)GN.row[gnKey(GN.open)]=gnMark(w);if(e.target.closest('[data-gnretry]')&&GN.open){GI.bad=false;gnShow(GN.open);return;}
  const g=e.target.closest('[data-gn]');if(g){e.preventDefault();e.stopPropagation();const [k,...id]=g.dataset.gn.split('|');
    if(ROUTE.name==='ep'&&PL.media&&PL.play){if(!PL.media.paused)PL.media.pause();if(!GN.open){ROUTE.cut=PL.cut;ROUTE.idea=null;ROUTE.t=Math.floor(PL.media.currentTime*10)/10;ROUTE.raw=hashOf(ROUTE);plAddr();}}gnOpen(k,id.join('|')||'',g);return;}   // the player stops first
  const b=e.target.closest('[data-gnback]');if(b){e.stopPropagation();const k=HIST.n-+b.dataset.gnback;if(k>0&&!HIST.busy){HIST.busy=true;setTimeout(()=>{HIST.busy=false;},700);history.go(-k);}}},true);
