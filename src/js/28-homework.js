/* Biology Studio — homework run + send back (CPA Part 2): the questions a teacher picked, asked with the cards' own Checks and 3D drills, then one message the student sends.
   Owner docs: docs/pack-spec.md §4 + §4a (what is stored, what is sent) · layouts: build/design-plan.md §4.15. Screen: #pack=<code>&at=<n> where item n is the homework (27-packs.js pkStep).
   One Check engine: a question is a small copy of its card holding that one question (hw:true, its own ck); 18-learn.js draws and marks it exactly as on the card
   (lnHere, lnCk), the viewer runs in its Check mode (D-168): 3D beside the question or pinned above it (LAT), chips never name an answer.
   It changes nothing else: lnLog hands the result to hwGot, so no card status, deck, recall or state.answers.
   Student data: right / missed per question and the option picked live in PK.hw (memory) and, before the due date, in this device's localStorage entry of the pack (PKS). Never in state,
   sessionStorage, a backup, a log, the overlay, the address or a request. The name lives in its field only; the message is built on the tap. EDIT: words in STR.pk.hw. */
'use strict';
const hwOn=()=>typeof PK!=='undefined'&&!!PK.hw&&!!PK.hw.card&&ROUTE.name==='pack'&&!!PK.cur&&PK.cur.key===PK.hw.key&&PK.cur.n===PK.hw.n;   // a question is on the page
const hwCard=()=>hwOn()?PK.hw.card:null;

/* ---------- the stored part of an entry: {p:{<question>:[0|1, option or -1]}, f: finished at} (pure; appTests) ---------- */
function hwClean(h){if(!h||typeof h!=='object'||Array.isArray(h)||!h.p||typeof h.p!=='object')return null;const p={};let n=0;
  for(const k of Object.keys(h.p)){const v=h.p[k];if(n<CONFIG.packs.questions&&/^E\d\d\.\d\d\.\d\d#q\d{1,2}$/.test(k)&&Array.isArray(v)&&(v[0]===0||v[0]===1)){p[k]=[v[0],Number.isInteger(v[1])&&v[1]>=0&&v[1]<20?v[1]:-1];n++;}}
  return n?{p,f:+h.f>0?+h.f:0}:null;}
/* the run of this pack: one in memory; made from the stored part after a reload */
function hwGet(c,R,n){const A=PK.hws||(PK.hws={});let H=A[c.code];if(!H){const e=PKS.hw(c.key,c.code),s=e&&hwClean(e.h);H=A[c.code]={key:c.key,code:c.code,t0:Date.now(),got:s?s.p:{},fin:s?s.f:0,on:!!s,card:null,again:null,second:{},sent:false};}
  PK.hw=H;H.n=n||H.n;H.list=R.q;H.end=!c.pack.o.a;H.cards=R.cards;return H;}
const hwLeft=H=>H.again?H.again.filter(k=>!(k in H.now)):H.list.filter(k=>!H.got[k]);
const hwScore=H=>H.list.filter(k=>H.got[k]&&H.got[k][0]).length;
const hwMissed=H=>H.list.filter(k=>H.got[k]&&!H.got[k][0]);
const hwTodo=H=>hwMissed(H).filter(k=>!H.second[k]);   // missed and not yet right on a second try
const hwQ=(H,k)=>{const [id,q]=k.split('#'),c=H.cards[id];return {card:c,q:c.checks.find(x=>x.id===q)};};
const hwIsLate=(due,t)=>!!due&&stLocalDate(new Date(t||Date.now()))>due;
/* how far this device is, for the pack's page: null = not started */
function hwSo(c,R){const m=(PK.hws||{})[c.code],e=PKS.hw(c.key,c.code),h=m?{p:m.got}:e&&hwClean(e.h);if(!h)return null;const n=R.q.filter(k=>h.p[k]).length;return n?{n,m:R.q.length}:null;}
/* two tabs with the same pack: the store's first answers win; a run that was sent from another tab is not written back */
function hwSave(){const H=PK.hw,e=H&&PKS.get(H.key);if(!e||e.c!==H.code)return;const s=PKS.hw(H.key,H.code),o={...e};delete o.h;if(s&&s.z)o.z=s.z;
  if(H.sent){if(H.z)return;H.z=Date.now();if(s&&s.h&&s.z>H.t0)return;o.z=H.z;}   // only the first tap on Send clears the store; answers of a newer run (another tab) stay
  else{if(s&&s.z>H.t0)return;if(s&&s.h)H.got={...H.got,...s.h.p};if(!H.fin&&!H.list.some(k=>!H.got[k]))H.fin=Date.now();if(Object.keys(H.got).length)o.h={p:H.got,f:H.fin};}PKS.put(H.key,o,true);}

/* ---------- the run ---------- */
function hwNew(H,k){const {card,q}=hwQ(H,k),o={...card,checks:[q],hw:true,hwk:k};o.ck=lnCkNew(o);o.ck.end=H.end&&!H.again;return o;}
/* called by lnLog: the first answer counts; a second try is only shown on this page */
function hwGot(card,q,ok){const H=PK.hw,k=card.hwk,ck=card.ck;if(!H)return;if(H.again){H.now[k]=ok;if(ok)H.second[k]=true;return;}
  if(H.got[k])return;H.got[k]=[ok?1:0,Number.isInteger(ck.pick)&&['mcq','day','trace'].concat(ck.words?'rotate':[]).includes(q.type)?ck.pick:-1];if(!hwLeft(H).length)H.fin=Date.now();hwSave();}
/* the 3D could not start (no WebGL): draw the question again, so its words version stands in (13-viewer.js) */
function hwNoGl(){const c=hwCard();if(!c||c.noGl)return;c.noGl=true;const q=c.checks[0];if(q.type==='rotate'&&c.ck.pick===null)c.ck.words=true;lnPaint('check');const f=$('#lnQ');if(f&&document.activeElement===document.body){f.setAttribute('tabindex','-1');f.focus({preventScroll:true});}}
function hwStop(){scStop();const H=PK.hw;if(H&&H.card){lnDrillEnd(H.card);H.card=null;}SC.runOff=false;}
function hwNext(){const H=PK.hw;if(!H)return;hwStop();if(!hwLeft(H).length)H.again=null;hwShow();}
/* redraw this page and put the focus where the next thing is */
function hwShow(){render();scrollTo(0,0);hwReady.then(()=>{if(ROUTE.name!=='pack'||!PK.hw)return;PK.hw.fk=hwOn()?PK.hw.card.hwk:'';hwFocus();});}
function hwFocus(){const f=hwOn()&&(LN.pinAbove?$('#lnPin'):$('#lnQ'))||$('#hwT');if(!f)return;if(!f.hasAttribute('tabindex'))f.setAttribute('tabindex','-1');f.focus({preventScroll:true});}
/* a redraw of the open question (light ↔ dark, a late file) must not drop the focus: true while it is still where hwShow put it, or nowhere */
const hwHeld=H=>{const a=document.activeElement;return !!H.card&&H.fk===H.card.hwk&&(!a||a===document.body||['lnQ','lnPin'].includes(a.id)||a.matches('#view h1.sr'));};
let hwReady=Promise.resolve();
function hwDraw(v,c,R,r){const T=STR.pk.hw,H=hwGet(c,R,r.n),nm=($('#hwNm')||{}).value;hwReady=Promise.resolve();
  if(H.again&&!H.card&&!hwLeft(H).length)H.again=null;const left=hwLeft(H);if(!H.card&&(!left.length||!H.on)){v.innerHTML=left.length?hwIntro(c,H,r):hwEnd(c,H);const f=$('#hwNm');if(f&&nm)f.value=nm;return true;}   // a redraw (light ↔ dark) keeps the typed name; it is never stored
  if(!H.card)H.card=hwNew(H,left[0]);
  const turn=H.turn=(H.turn|0)+1,held=hwHeld(H),card=H.card,q=card.checks[0],sc=lnIsDrill(q)&&card.scene?card.scene.id:null;
  if(sc&&!SC.loaded[sc]){v.innerHTML=`<h1 class="sr">${esc(T.t)}</h1><p class="mut" role="status">${esc(STR.pk.loading)}</p>`;
    hwReady=scIndexLoad().then(()=>scFile(sc)).then(()=>{if(hwCard()===card&&H.turn===turn){const k=held||hwHeld(H);hwRun(v,H);if(k)hwFocus();window.PK_READY=ROUTE.raw;}},()=>{if(hwCard()===card&&H.turn===turn){v.innerHTML=`<section class="card pk-msg" role="alert"><h1 id="hwT" tabindex="-1">${esc(STR.pk.loadT)}</h1><p>${esc(T.noScene)}</p><button type="button" class="btn pri" data-hw="retry">${esc(STR.pk.retry)}</button></section>`;window.PK_READY=ROUTE.raw;}});return false;}
  const fb=(document.activeElement||{}).id==='lnFb';hwRun(v,H);if(fb&&$('#lnFb'))hwReady=Promise.resolve().then(()=>{const f=$('#lnFb');if(f)f.focus({preventScroll:true});});else if(held)hwReady=Promise.resolve().then(()=>{if(hwCard()===card&&hwHeld(H))hwFocus();});return true;}
/* live 3D question: the card page's own two panes. Picture question: the engine draws its pictures from a stage nobody sees. Words only: one column. */
function hwRun(v,H){const card=H.card,q=card.checks[0];if(q.type==='rotate'&&SC.engErr)card.ck.words=true;const live=!!lnLiveQ(card),pics=LN_STILL.includes(q.type);SC.inline=card.scene?card.scene.id:null;SC.runOff=true;
  v.innerHTML=`<div class="ln-card ck-on pk-hw${live?'':' no-3d'}" id="lnCard" data-id="${esc(card.id)}"><h1 class="sr">${esc(STR.pk.hw.t)}</h1>
    ${live||q.type==='rotate'&&!SC.engErr?`<div class="ln-media"><section class="ln-try" id="lnTry" aria-label="${esc(STR.dk.card3d)}"><div id="lnVw"></div></section></div>`:pics?`<div class="hw-off" aria-hidden="true" inert><div id="lnVw"></div></div>`:''}
    <article class="ln-text"><section class="ln-check card" id="lnCheck" aria-labelledby="lnQ">${lnCheckHtml(card)}</section>${editBtn('card',card.id,CONFIG.cards.dir+card.id+'.json')}</article></div>`;
  if(live)lnDrillMount(card);else{lnPinFit();if(pics&&SC.loaded[card.scene.id])scViewer($('#lnVw'),SC.loaded[card.scene.id],{inline:true});}
  lnSnapsFill(card);}
/* the line over the question (18-learn.js lnCheckHtml) */
const hwHead=()=>{const H=PK.hw,T=STR.pk.hw,L=H.again||H.list;return `<p class="xs mut hw-n"><span id="hwN">${esc(H.again?T.againOf(L.indexOf(H.card.hwk)+1,L.length):T.qOf(L.indexOf(H.card.hwk)+1,L.length))}</span>${H.again?` <button type="button" class="lk sm" data-hw="stop">${esc(T.backB)}</button>`:''}</p>`;};
const hwLast=()=>{const H=PK.hw;return !hwLeft(H).filter(k=>k!==H.card.hwk).length;};
const hwNextT=()=>hwLast()?PK.hw.again?STR.pk.hw.backB:STR.pk.hw.finish:STR.ln.next;
/* answers at the end: one button saves the answer and goes on; nothing says right or wrong yet */
const hwSaveT=()=>hwLast()?STR.pk.hw.saveLast:STR.pk.hw.save;

/* ---------- first page · result + send back ---------- */
function hwIntro(c,H,r){const T=STR.pk.hw,late=hwIsLate(c.pack.due),d3=H.list.filter(k=>lnIsDrill(hwQ(H,k).q)).length,keep=PKS.box(pkPast(c.pack.due))==='localStorage'&&PKS.ok!==false;
  return `<section class="card pk-step hw-in"><span class="pk-ic">${icon(r.icon,24)}</span><h1 id="hwT">${esc(r.title)}</h1>
    <ul class="hw-l">${c.pack.due?`<li>${esc(late?T.lateP(pkDue(c.pack.due)):T.dueP(pkDue(c.pack.due)))}</li>`:''}<li>${esc(H.end?T.atEnd:T.atOnce)}</li>${d3?`<li>${esc(T.has3d(d3))}</li>`:''}<li>${esc(T.once)}</li><li>${esc(keep?T.keeps(!!c.pack.due):T.keepsNot)}</li></ul>
    <p><button type="button" class="btn pri pk-big" data-hw="start">${esc(T.start)}</button></p><p class="sm mut">${esc(T.practice)}</p>
    <div class="row"><button type="button" class="btn" data-pk="home">${esc(STR.pk.backTo)}</button></div>${editBtn('screen','pack homework','src/js/28-homework.js + content/strings.js (STR.pk.hw)')}</section>`;}
/* one question on the result page: the right answer and why, folded, so a missed one can be tried again first */
function hwRight(q){const D=STR.ln.dr,L=a=>`<ul class="sm">${a.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`,W=STR.ln.rightWas;
  if(q.type==='label')return `<p>${esc(STR.pk.hw.rightP)}</p>`+L(q.pins.map((p,i)=>D.pinRight(i+1,q.options[p.answer])))+(q.alt?`<p class="sm mut">${esc(q.alt)}</p>`:'');
  if(q.type==='order'||q.type==='frames')return `<p>${esc(STR.ln.rightOrder)}</p><ol class="sm">${q.options.map(o=>`<li>${esc(o.text||o)}</li>`).join('')}</ol>`;
  if(q.type==='folded')return `<p>${esc(STR.pk.hw.rightP)}</p>`+L(q.items.map(it=>it.text+': '+q.options[it.answer]));
  return `<p>${esc(W(q.type==='day'?D.dayOpt(q.options[q.answer]):q.options[q.answer]))}</p>`;}
function hwRow(c,H,k,i){const T=STR.pk.hw,{card,q}=hwQ(H,k),[ok,pick]=H.got[k]||[0,-1],R=PK.res[c.key],row=R.rows.find(r=>r.x.k==='c'&&r.x.id===card.id),fmt=q.type==='day'?STR.ln.dr.dayOpt:o=>o;
  return `<li class="card"><details class="hw-d"><summary><span class="${ok?'ln-ok':'ln-x'}" aria-hidden="true">${ok?'✓':'✗'}</span><span class="nm">${i+1}. ${esc(q.prompt)}</span><span class="sm hw-r">${esc(ok?T.right:H.second[k]?T.second:T.missed)}</span></summary>
    <div class="hw-b">${!ok&&pick>=0&&q.options[pick]!==undefined?`<p>${esc(T.yours(fmt(q.options[pick])))}</p>`:''}${hwRight(q)}<p class="sm">${esc(q.why)}</p>
    ${row||c.pack.o.r?`<p><button type="button" class="btn sm" data-go="${esc(row?pkHash(c,row):'card='+card.id)}">${esc(T.openCard(card.title))}</button></p>`:''}</div></details></li>`;}
function hwEnd(c,H){const T=STR.pk.hw,n=hwScore(H),m=H.list.length,miss=hwMissed(H).length,todo=hwTodo(H).length;
  return `<div class="hw-end"><div class="hw-e1"><h1 id="hwT" tabindex="-1">${esc(T.score(n,m))}</h1><p class="mut">${esc(todo?T.missP(todo):miss?T.gotP:T.allP)}</p>
      <div class="row">${todo?`<button type="button" class="btn" data-hw="again" data-fk="hw-again">${esc(T.again(todo))}</button>`:''}<button type="button" class="btn hw-jump" data-hw="tosend">${esc(T.sendT)}</button></div>
      <p class="sm mut">${esc(T.tapQ)}</p><ol class="pk-rows hw-rows">${H.list.map((k,i)=>hwRow(c,H,k,i)).join('')}</ol></div>
    <section class="hw-e2" aria-labelledby="hwS"><h2 id="hwS" tabindex="-1">${esc(T.sendT)}</h2><label for="hwNm"><b>${esc(T.name)}</b></label><input type="text" id="hwNm" maxlength="${CONFIG.packs.name}" autocomplete="off" autocapitalize="words" spellcheck="false" data-1p-ignore data-lpignore="true" placeholder="${esc(T.namePh)}" aria-describedby="hwWhat">
      <div class="card" id="hwWhat"><p><b>${esc(T.whatT)}</b></p><p class="sm">${esc(T.whatP(n,m,miss,hwIsLate(c.pack.due,H.fin)))}</p></div>
      <div class="pk-send"><button type="button" class="btn pri pk-big" data-hw="wa">${icon('send',20)} ${esc(T.wa)}</button><p class="sm pk-ok" role="status" id="hwSay"></p>
        <div class="row"><button type="button" class="btn" data-hw="mail">${esc(STR.pk.email)}</button><button type="button" class="btn" data-hw="copy">${esc(T.copy)}</button></div></div>
      <p class="sm mut">${esc(T.practice)}</p><div class="row"><button type="button" class="btn" data-pk="home">${esc(STR.pk.backTo)}</button></div></section>
    ${editBtn('screen','pack homework result','src/js/28-homework.js + content/strings.js (STR.pk.hw)')}</div>`;}
/* the student's message, as plain text (pure; appTests). name = what is in the field at the tap */
function hwText(p,H,name){const T=STR.pk.hw,cut=s=>{const a=[...s];return a.length>CONFIG.packs.missQ?a.slice(0,CONFIG.packs.missQ-1).join('').trimEnd()+'…':s;},nm=pkClean(name).replace(/ {2,}/g,' '),miss=hwMissed(H),t=new Date(H.fin||Date.now());
  return [T.mT(p.title||STR.pk.untitled),nm&&T.mName([...nm].slice(0,CONFIG.packs.name).join('')),T.mScore(hwScore(H),H.list.length),miss.length?T.mMiss+'\n'+miss.map(k=>(H.list.indexOf(k)+1)+'. '+cut(hwQ(H,k).card.title+': '+hwQ(H,k).q.prompt)).join('\n'):T.mNone,
    T.mWhen(t.toLocaleString('en-GB',{weekday:'short',day:'numeric',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit'}),hwIsLate(p.due,t)),T.mFoot].filter(Boolean).join('\n');}
function hwClick(b){const a=b.dataset.hw,H=PK.hw,c=PK.cur,T=STR.pk.hw;if(!H||!c)return;
  if(a==='start'){delete PK.hws[c.code];hwGet(c,{q:H.list,cards:H.cards},H.n).on=true;return hwShow();}   // the run starts now, from what this device holds now: another tab may have answered or sent since this page opened
  if(a==='retry'){SC.idxP=SC.idx?SC.idxP:null;return hwShow();}
  if(a==='again'){H.again=hwTodo(H);H.now={};return hwShow();}
  if(a==='tosend'){const s=$('#hwS');s.scrollIntoView({block:'start',behavior:'instant'});s.focus({preventScroll:true});return;}
  if(a==='stop'){hwStop();H.again=null;return hwShow();}
  const f=$('#hwNm'),t=hwText(c.pack,H,f?f.value:''),done=w=>{H.sent=true;hwSave();const s=$('#hwSay');if(s){s.textContent='';setTimeout(()=>{s.textContent=w;},30);}};   // handed over: the score leaves this device's storage, the page keeps it until it is closed
  if(a==='wa'){pkOpen('https://wa.me/?text='+encodeURIComponent(t));return done(T.sentWa);}
  if(a==='mail'){pkOpen('mailto:?subject='+encodeURIComponent(T.mT(c.pack.title||STR.pk.untitled))+'&body='+encodeURIComponent(t.replace(/\n/g,'\r\n')));return done(T.sentMail);}
  if(a==='copy')navigator.clipboard&&navigator.clipboard.writeText?navigator.clipboard.writeText(t).then(()=>done(T.sentCopy),()=>hwHand(t,done)):hwHand(t,done);}
/* no clipboard: show the text to copy by hand; it leaves the dialog when that closes */
function hwHand(t,done){const d=$('#editdlg');pkCopyHand(t);d.addEventListener('close',()=>{$('#editTxt').value='';},{once:true});done(STR.pk.hw.sentHand);}
document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('[data-hw]');if(b&&!b.disabled)hwClick(b);});
/* leaving the question: it is asked again next time; what was answered stays (memory, and this device before the due date) */
addEventListener('hashchange',()=>{if(PK.hw&&PK.hw.card&&parseHash(location.hash).raw!==ROUTE.raw)PK.hw.card=null;});
/* testing mode only: jump to a state for the layout check — a question by its id, 'done' (the first right, the rest missed) or 'again' */
function hwDemo(what){if(!FLAGS.test||!PK.cur)return;const R=PK.res[PK.cur.key],H=hwGet(PK.cur,R,PK.cur.n);hwStop();H.on=true;H.got={};H.second={};H.again=null;H.sent=false;H.fin=Date.now();
  if(what==='done'||what==='again')H.list.forEach((k,i)=>{H.got[k]=[i?0:1,-1];});if(what==='again'){H.again=hwMissed(H);H.now={};}else if(what!=='done'){if(!H.list.includes(what))return;H.card=hwNew(H,what);}window.PK_READY='';hwShow();}
