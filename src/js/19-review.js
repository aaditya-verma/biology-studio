/* Biology Studio — Reviewer mode (H2, D-060 / D-061): a guided home for the human science reviewer (the Professor).
   Owner docs: build/design-plan.md §2 (Review rows) + §4.10, build/setup-guide.md §0 (Reviewer: start here), RULES C13, I5–I6, I8.
   #review (To review · What's new · My feedback) · #rcard=<id> (read a card + plain checklist + ✓ / ✎ / ? + note + how sure → a pre-filled
   GitHub Issue Form) · #rtour[=2|3] (3-screen guided tour, replayable) · #updates[=page] (plain-English updates from logs/build-log.md).
   My feedback reads her issues from the public GitHub API (no token): one call, cached in the saved state, conditional (ETag), never more
   than every CONFIG.review.refreshMs on its own; a rate limit (403/429) or offline keeps the cached list and says when it was checked.
   Issue state → words: open = Sent · open + label `fixing` = Being fixed · closed + milestone vN = Fixed in version N · closed ✓ = Done ·
   closed "not planned" = Closed, no change · closed ? = Answered. Nothing here writes to the repo — she presses Create on GitHub.
   Debug: ?debug=review (overlay line + a Debug section: parsed issues, Clear the saved list, Pretend to be). Demo: ?test=1&fixture=review.
   H2b (D-126) guided first session: #guide[=n] (9 chapters: STR.rv.guide[] words, GUIDE_DO where each 'do this' opens + what it rings; place in
   state.review.guide, Resume / Pause / Skip; the address carries the chapter, so reload + rotate keep it) · #rpractice (the made-up practice card GUIDE-P1:
   never sent, never counted) · GitHub username check (public GET /users/<login>, nothing stored but the login) · Say hello (a General feedback issue, built
   by rvFormUrl like every link) · a ? help sheet on every Review screen (this page, words + marks, the chapters, Stuck? → Tell Aaditya).
   First visit: #review → #guide only for a reviewer who has sent nothing (rvFirstOf); she, with reviews, gets a one-time New line on Review home instead.
   Debug: ?debug=guide (overlay line + a Debug section on #guide). Demo: ?test=1&fixture=guide[&ch=n] (a fresh guide at chapter n, the demo issues).
   EDIT: words in STR.rv · settings in CONFIG.review · form field ids = REVIEW_FIELDS = .github/ISSUE_TEMPLATE/card-review.yml ids. */
'use strict';
const RV={idx:null,idxErr:null,cards:{},cfp:{},again:{},kept:{},opening:{},issues:null,src:'',http:0,rate:null,limitUntil:0,busy:false,err:'',upd:null,updErr:'',as:'',open:{},triedAt:0,uc:null,practice:null};   // uc: the last username check {login, st, http} (H2b)   // triedAt: last call to GitHub, success or not — the 5-min window counts from it (G-Eng: no retry loop)
/* EDIT: the Issue Form's field ids (must match .github/ISSUE_TEMPLATE/card-review.yml and other-feedback.yml) */
const REVIEW_FIELDS={card:'card',verdict:'verdict',where:'where',sure:'sure',checklist:'checklist',note:'note'};
const RV_LIST=['facts','timing','gaps','words','adult','qs','mix','fig'],RV_VERD=['ok','fix','ask'],RV_SURE=['high','mid','low'],RV_WHERE=['obj','body','facts','mis','adult','clin','qs','rem'];
const RV_SYM={ok:'✓',fix:'✎',ask:'?'};

/* ---------- small helpers ---------- */
const rvLogin=()=>RV.as||(typeof state!=='undefined'&&state&&state.review&&state.review.login)||CONFIG.review.login;   // H2b: a checked username (state.review.login) replaces CONFIG.review.login
const rvTime=t=>t?new Date(t).toLocaleString([], {day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}):'';
const rvDay=t=>t?new Date(t).toLocaleDateString([], {day:'numeric',month:'short'}):'';
const rvSaveR=()=>{state.review.t=Date.now();stSave();};
function rvTurnOn(){if(FLAGS.test||state.review.on)return;state.review.on=true;rvSaveR();buildShell();}   // the Review tab appears for her from the first visit

/* ---------- issues: parse (pure — appTests use these) ---------- */
/* the text fingerprint (card-spec §1b): written in the title (GitHub's own app keeps only the title) and in the Card line */
const RV_FP=/\s*·\s*text ([0-9a-f]{8})\b/;
const rvFpOf=s=>(String(s||'').match(RV_FP)||[])[1]||null;
/* title the app writes: "[review] E06.02.01 v1 ✎ Three strips of mesoderm · text 3f9a1c07" · general: "[feedback] …" */
function rvParseTitle(t){t=String(t||'');let m=t.match(/^\s*\[review\]\s*(E\d\d\.\d\d\.\d\d)\s+v(\d+)\s*(✓|✎|\?)?/u);
  if(m)return {kind:'card',card:m[1],ver:+m[2],verdict:m[3]?{'✓':'ok','✎':'fix','?':'ask'}[m[3]]:null,fp:rvFpOf(t)};
  if(/^\s*\[(feedback|hello)\]/i.test(t))return {kind:'other',card:null,ver:null,verdict:null,hello:/^\s*\[hello\]/i.test(t)};   // H2b: Say hello = General feedback titled [hello]
  m=t.match(/(E\d\d\.\d\d\.\d\d)(?:\s+v(\d+)\s*(✓|✎|\?)?)?/u);   // she took [review] off the title: the rest still counts
  return m?{kind:'card',card:m[1],ver:m[2]?+m[2]:null,verdict:m[3]?{'✓':'ok','✎':'fix','?':'ask'}[m[3]]:null,fp:rvFpOf(t)}:null;}
/* the form body: "### Card\n\nE06.02.01 v1 · …\n\n### Overall\n\n✎ Needs a fix" — fallback when she edited the title */
function rvParseBody(b){b=String(b||'');const sec=k=>{const m=b.match(new RegExp('###\\s*'+k+'\\s*\\n+([^\\n#][^\\n]*)','i'));return m?m[1].trim():'';};
  const c=sec('Card').match(/(E\d\d\.\d\d\.\d\d)\s*v?(\d+)?/),o=sec('Overall');
  return {card:c?c[1]:null,ver:c&&c[2]?+c[2]:null,fp:rvFpOf(sec('Card')),verdict:/✓/.test(o)?'ok':/✎/.test(o)?'fix':/\?/.test(o)?'ask':null};}
function rvStateOf(it,verdict){const labels=(it.labels||[]).map(l=>typeof l==='string'?l:l.name);
  if(it.state==='open')return labels.includes(CONFIG.review.fixingLabel)?{st:'fixing'}:{st:'sent'};
  const mt=it.milestone&&String(it.milestone.title||'').match(/^v?\s*(\d+)$/i);
  if(mt)return {st:'fixed',fixedIn:+mt[1]};
  if(it.state_reason==='not_planned')return {st:'noChange'};
  return {st:verdict==='ask'?'answered':'done'};}
/* every issue counts, label or not, whatever its title (PRI): rvMine keeps only hers */
function rvParseIssue(it){if(!it||it.pull_request)return null;const t=rvParseTitle(it.title),b=rvParseBody(it.body),p=t||{kind:b.card?'card':'other',card:null,ver:null,verdict:null};
  const card=p.card||b.card,ver=p.ver??b.ver,verdict=p.verdict||b.verdict,fp=p.fp||b.fp||null,s=rvStateOf(it,verdict);
  return {n:it.number,hello:!!(t&&t.hello),title:String(it.title||'').replace(/^\s*\[(review|feedback|hello)\]\s*/i,'').replace(/^E\d\d\.\d\d\.\d\d\s+v\d+\s*[✓✎?]?\s*/u,'').replace(RV_FP,''),kind:card?'card':'other',card,ver,verdict,fp,...s,
    url:/^https:\/\/github\.com\//.test(it.html_url||'')?it.html_url:'',comments:it.comments||0,created:Date.parse(it.created_at)||0,closed:Date.parse(it.closed_at)||0,updated:Date.parse(it.updated_at)||0,by:(it.user&&it.user.login)||''};}
/* the saved list keeps only what the screens need (A1: small state) */
const rvCompact=it=>({number:it.number,title:it.title,state:it.state,state_reason:it.state_reason||null,labels:(it.labels||[]).map(l=>({name:l.name||l})),
  milestone:it.milestone?{title:it.milestone.title}:null,created_at:it.created_at,closed_at:it.closed_at,updated_at:it.updated_at,comments:it.comments,html_url:it.html_url,
  user:{login:it.user&&it.user.login},body:String(it.body||'').slice(0,600),pull_request:it.pull_request?1:undefined});
const rvMine=()=>(RV.issues||[]).map(rvParseIssue).filter(x=>x&&(!x.by||x.by.toLowerCase()===rvLogin().toLowerCase())).sort((a,b)=>b.created-a.created);

/* ---------- issues: fetch (live · fixture · cache) ---------- */
function rvUseCache(){const c=state.review.cache;if(c&&Array.isArray(c.items)){RV.issues=c.items;if(!RV.src)RV.src='cache';}}
async function rvFetch(force){
  if(RV.busy)return;const C=CONFIG.review,now=Date.now();
  if(FLAGS.fixture==='review'||FLAGS.fixture==='guide'){if(RV.issues&&!force)return;RV.busy=true;try{const j=await cdJson(C.fixture);RV.issues=j.items.map(rvCompact);RV.src='fixture';RV.http=200;RV.err='';
      if(new URLSearchParams(location.search).get('rvlimit')==='1'){RV.err='limited';RV.http=403;RV.limitUntil=now+20*60e3;RV.src='cache';}   // demo: the rate-limit message over the "saved" list
      state.review.cache={at:now-(RV.err?95*60e3:0),etag:'',items:RV.issues,status:RV.http};}
    catch(e){RV.err='bad';RV.issues=RV.issues||[];dlog('review','fixture',e.message);}finally{RV.busy=false;setTimeout(rvPaint,0);}return;}
  rvUseCache();const c=state.review.cache;
  /* never paint from here: a screen calls rvFetch while it draws (G-Eng: no render ↔ fetch recursion); the screen shows RV.err itself */
  if(typeof navigator!=='undefined'&&navigator.onLine===false){RV.err='offline';return;}   // offline first, so it is named even inside the 5-min window (G-Eng r2)
  if(!force&&((c&&(!c.login||c.login===rvLogin())&&now-(c.at||0)<C.refreshMs)||now-RV.triedAt<C.refreshMs))return;   // H2b: a list saved for another login is not fresh
  if(RV.limitUntil>now){RV.err='limited';return;}
  RV.busy=true;RV.triedAt=now;setTimeout(rvPaint,0);
  const lg=rvLogin(),url=C.api+'?state=all&per_page=100&sort=created&direction=desc&creator='+encodeURIComponent(lg);   // the login asked for is the one stored (G-Eng)
  try{const h={Accept:'application/vnd.github+json'};if(c&&c.etag&&c.login===lg)h['If-None-Match']=c.etag;
    const r=await fetch(url,{headers:h,cache:'no-store'});RV.http=r.status;
    const rem=r.headers.get('x-ratelimit-remaining'),reset=+r.headers.get('x-ratelimit-reset')||0,ra=+r.headers.get('retry-after')||0;
    RV.rate=rem==null?null:+rem;dlog('review','GET',r.status,'rate',rem);
    if(r.status===304){state.review.cache={...c,at:now,status:304};RV.err='';RV.src='live';}
    else if(r.ok){const j=await r.json();const items=(Array.isArray(j)?j:[]).map(rvCompact);
      RV.issues=items;RV.src='live';RV.err='';state.review.cache={at:now,etag:r.headers.get('etag')||'',items,status:200,login:lg};}
    else if(r.status===429||ra||(r.status===403&&rem==='0')){RV.err='limited';RV.limitUntil=ra?now+ra*1000:reset?reset*1000:now+15*60e3;}   // a 403 with calls left is not a rate limit (G-Eng)
    else if(r.status===404||r.status===422){RV.err='bad';}   // 422: an unknown login (Pretend to be)
    else RV.err='bad';
    rvSaveR();}
  catch(e){RV.err=navigator.onLine===false?'offline':'bad';dlog('review','fetch failed',e.message);}
  finally{RV.busy=false;setTimeout(rvPaint,0);if(RV.refetch){RV.refetch=false;state.review.cache=null;RV.issues=null;RV.triedAt=0;setTimeout(()=>rvFetch(true),0);}}}

/* ---------- cards ---------- */
function rvLoad(){
  if(!RV.idx&&!RV.idxErr&&!RV._p)RV._p=cdIndex().then(j=>{RV.idx=j;},e=>{RV.idxErr=e.message;}).finally(()=>{RV._p=null;rvPaint();});
  cdSources().catch(()=>{});}
/* the fingerprint of the text on the screen, worked out here from the card itself = fingerprint() in tools/card-check/check.py (card-spec §1b; card-check --parity compares them).
   So an old copy of a card (offline, or a new version just went live) can never be sent as the new text. null: no crypto (a plain http address) */
function rvFpText(c){const n=x=>x===undefined?null:x,L=x=>x||[];
  return {title:n(c.title),objective:n((c.objective||{}).text),body:n(c.body),facts:L(c.facts).map(f=>[n(f.id),n(f.text),n(f.where)]),mis:L(c.misconceptions).map(m=>[n(m.id),n(m.wrong),n(m.right)]),
    adult:n(c.adult),clinical:n(c.clinical),remember:L(c.remember).map(r=>[n(r.id),n(r.q),n(r.a)]),
    checks:L(c.checks).map(q=>({id:n(q.id),type:n(q.type),prompt:n(q.prompt),options:L(q.options).map(o=>o&&typeof o==='object'?o.text||'':o),answer:n(q.answer),why:n(q.why),alt:n(q.alt),pins:L(q.pins).map(p=>[n(p.at),n(p.answer)]),items:L(q.items).map(i=>[n(i.text),n(i.answer)])}))};}
async function rvFpCalc(c){const sort=x=>Array.isArray(x)?x.map(sort):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,sort(x[k])])):x;
  try{const h=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(sort(rvFpText(c)))));return [...new Uint8Array(h)].slice(0,4).map(b=>b.toString(16).padStart(2,'0')).join('');}
  catch(e){dlog('review','no fingerprint',e.message);return null;}}
/* open a card: always asked for again (it may have changed while the app is open), with the index, which says what is newest */
function rvOpenCard(id){if(RV.opening[id])return RV.opening[id];CD.idxP=null;delete CD.files[id];
  const ix=cdIndex().then(j=>{RV.idx=j;RV.idxErr=null;},e=>{RV.idxErr=e.message;});RV._p=ix.finally(()=>{RV._p=null;rvPaint();});
  const cf=cdCard(id).then(async c=>{RV.cfp[id]=await rvFpCalc(c);RV.cards[id]=c;},e=>{RV.cards[id]=RV.kept[id]||{err:e.message};});
  return RV.opening[id]=Promise.all([cf,ix]).then(()=>{delete RV.opening[id];});}
/* the index knows a newer text than the one kept: fetch the card again, once per newer text */
function rvOld(id){const m=rvMeta(id),f=RV.cfp[id];if(!m||!m.fp||!f||f===m.fp||RV.again[id]===m.fp)return false;RV.again[id]=m.fp;return true;}
const rvCardsAll=()=>RV.idx?RV.idx.cards.filter(c=>c.status!=='retired'&&/^E(0[1-9]|[1-9]\d)/.test(c.id)):[];   // concept cards only (guide cards E00 are about the app)
/* To review / Waiting / Done for one card, from her issues (D-060: her ✓ = the human science pass for that version) */
/* did the teaching text or a question change after this review? By fingerprint; an older review without one: by its date (card-spec §1b) */
const rvTextNew=(m,x)=>x.fp&&m.fp?x.fp!==m.fp:!!(m.changed&&x.created&&Date.parse(m.changed)>x.created);
function rvCardState(m,mine){const its=mine.filter(x=>x.card===m.id).sort((a,b)=>b.created-a.created),last=its[0];
  if(!last)return {k:'todo',why:'new'};
  if(last.st==='fixed')return {k:'todo',why:'fixed',last};
  if((last.ver!=null&&last.ver<(m.version||1))||rvTextNew(m,last))return {k:'todo',why:'changed',last};
  if(last.verdict==='ok'||last.st==='done'||last.st==='noChange'||last.st==='answered')return {k:'done',last};
  return {k:'wait',last};}
function rvSort(){const mine=rvMine(),out={todo:[],wait:[],done:[],drafts:[]};
  for(const m of rvCardsAll()){if(!CONFIG.review.show.includes(m.status)){out.drafts.push({m});continue;}
    const s=rvCardState(m,mine);out[s.k].push({m,...s});}
  return out;}
function rvNews(){return rvCardsAll().filter(m=>CONFIG.review.show.includes(m.status)&&(state.review.seen[m.id]||0)<(m.version||1));}

/* ---------- updates from logs/build-log.md (plain line <!--plain: …--> or the title) ---------- */
function rvParseLog(md){const out=[];
  for(const line of String(md||'').split('\n')){if(!/^- \d{1,2} [A-Z][a-z]{2} \d{4} · /.test(line))continue;
    const date=line.slice(2).split(' · ')[0],tm=line.match(/\*\*(.+?)\*\*/),pm=line.match(/<!--\s*plain:\s*([\s\S]+?)\s*-->/);
    const title=tm?tm[1]:'';
    out.push({date,key:date+'|'+title,plain:pm?pm[1]:'',title:title.replace(/\s*\((?:[^()]*\b(?:D-\d+|v\d+)\b[^()]*)\)/g,'').replace(/\s+/g,' ').trim()});}
  return out;}
function rvUpdLoad(){if(RV.upd||RV.updErr||RV._u)return;
  RV._u=fetch(CONFIG.review.updatesUrl,{cache:'no-cache'}).then(r=>{if(!r.ok)throw new Error('HTTP '+r.status);return r.text();})
    .then(t=>{RV.upd=rvParseLog(t);},e=>{RV.updErr=e.message;}).finally(()=>{RV._u=null;rvPaint();});}
function rvUpdNew(){if(!RV.upd)return 0;const k=state.review.updKey;if(!k)return RV.upd.filter(u=>u.date===RV.upd[0].date).length;   /* never looked: only the newest day counts as new */const i=RV.upd.findIndex(u=>u.key===k);return i<0?RV.upd.length:i;}
const rvUpdLi=(u,isNew,noDate)=>`<li class="rv-upd${u.plain?'':' rv-tech'}">${noDate?'':`<span class="xs mut">${esc(u.date)}</span>`}${isNew&&!noDate?` <span class="badge rv-new">${esc(STR.rv.newCard)}</span>`:''}<span class="rv-ut">${esc(u.plain||u.title)}</span></li>`;   // in a dated group: no date, New once on the group (G-Art)

/* ---------- the Issue Form link ---------- */
const rvMeta=id=>(RV.idx&&RV.idx.cards.find(c=>c.id===id))||null;
function rvCardTitle(id){const m=rvMeta(id),c=RV.cards[id];return m?m.title:(c&&c.title)||'';}
const rvFpNow=id=>{if(id in RV.cfp)return RV.cfp[id];const m=rvMeta(id);return (m&&m.fp)||null;};   // of the text on her screen
const rvFpTag=id=>{const f=rvFpNow(id);return f?' · text '+f:'';};
const rvTicks=d=>RV_LIST.map(k=>(d.list&&d.list[k]?'- [x] ':'- [ ] ')+STR.rv.list[k]).join('\n');
/* the `review` label comes from the form file itself: a labels= in the link needs rights she does not have (PRI) */
function rvFormUrl(id,ver,d){const C=CONFIG.review,F=REVIEW_FIELDS,v=d.verdict;
  if(d.kind==='other'){const p=new URLSearchParams({template:C.formOther,title:String(d.title||'[feedback] ')});   // H2b: General feedback (Say hello, Stuck?) — the same builder, so a fix to the links (PRI) covers every one
    let note=String(d.note||'').slice(0,3000);p.set(F.note,note);if(d.where)p.set(F.where,d.where);
    while((C.newIssue+'?'+p.toString()).length>C.maxUrl&&note.length>100){note=note.slice(0,Math.floor(note.length*0.85))+'…';p.set(F.note,note);}
    return C.newIssue+'?'+p.toString();}
  const p=new URLSearchParams({template:C.form,title:`[review] ${id} v${ver} ${RV_SYM[v]||''} ${rvCardTitle(id)}${rvFpTag(id)}`.replace(/\s+/g,' ').trim()});
  p.set(F.card,`${id} v${ver} · ${rvCardTitle(id)}${rvFpTag(id)}`);p.set(F.verdict,STR.rv.verdicts[v]||'');
  p.set(F.where,d.where?STR.rv.where[d.where]:STR.rv.whereAny);p.set(F.sure,d.sure?STR.rv.sure[d.sure]:'');
  p.set(F.checklist,rvTicks(d));let note=String(d.note||'').slice(0,1500);p.set(F.note,note);
  while((C.newIssue+'?'+p.toString()).length>C.maxUrl&&note.length>100){note=note.slice(0,Math.floor(note.length*0.85))+'…';p.set(F.note,note);}   // long non-Latin notes encode long (G-Eng)
  return C.newIssue+'?'+p.toString();}
/* Copy my review (PRI): the same answers as plain text with the form's own headings, so rvParseBody reads a pasted one. For GitHub's app, which drops the fields */
function rvPlain(id,ver,d){const E=STR.rv,sec=(h,t)=>'### '+h+'\n\n'+(String(t||'').trim()||'_No response_');
  if(d.kind==='other')return ['### '+E.plain.tell+'\n\n'+String(d.note||'').trim(),sec(E.plain.app,d.where)].join('\n\n');
  return [sec(E.plain.card,`${id} v${ver} · ${rvCardTitle(id)}${rvFpTag(id)}`),sec(E.plain.verdict,E.verdicts[d.verdict]),sec(E.plain.where,d.where?E.where[d.where]:E.whereAny),sec(E.plain.sure,d.sure?E.sure[d.sure]:''),sec(E.plain.list,rvTicks(d)),sec(E.plain.note,d.note)].join('\n\n');}
async function rvCopy(text,btn){if(FLAGS.test)window.RV_LAST_COPY=text;   // layout-check reads it
  try{await navigator.clipboard.writeText(text);const h=btn&&btn.closest('dialog')&&btn.parentElement.querySelector('.rv-ch');
    if(h){h.textContent=STR.rv.copied;h.classList.remove('mut');h.classList.add('good');}else toast(STR.rv.copied);}   // the toast lies behind an open sheet: say it inside
  catch(_){const o=btn&&btn.closest('dialog')&&btn.parentElement.querySelector('.rv-ch');if(o){o.textContent=STR.rv.copyHelp;o.classList.remove('good');o.classList.add('mut');}   // an earlier "Copied" is no longer true
    const d=$('#editdlg'),x=$('#editTxt'),L=$('#editChatL').parentElement,n=STR.rv[btn&&btn.dataset.k!=='card'?'copyNote':'copyBtn'];   // the Edit-this window, dressed for her: no chat line, plain names; put back when it closes
    $('#editT').textContent=n;x.setAttribute('aria-label',n);x.setAttribute('aria-describedby','editMsg');$('#editCopy').textContent=STR.rv.copyWord;L.classList.add('hidden');x.value=text;$('#editMsg').textContent=STR.rv.copyHand;$('#editCopy').dataset.ok=STR.rv.copied;
    d.addEventListener('close',()=>{L.classList.remove('hidden');x.setAttribute('aria-label',STR.editT);$('#editCopy').textContent=STR.copy;delete $('#editCopy').dataset.ok;x.removeAttribute('aria-describedby');},{once:true});d.showModal();x.focus();x.select();}}
const rvCopyBtn=k=>`<button type="button" class="btn rv-copy" data-rv="copy" data-k="${k}" data-fk="rv-copy-${k}">${esc(STR.rv[k==='card'?'copyBtn':'copyNote'])}</button><p class="xs mut rv-ch" role="status">${esc(STR.rv.copyHelp)}</p>`;
const rvOtherUrl=()=>rvFormUrl('',0,{kind:'other',title:'[feedback] '});
function rvFormOk(d){if(!d||!RV_VERD.includes(d.verdict))return false;if(d.verdict!=='ok'&&!String(d.note||'').trim())return false;return true;}
const rvDraft=id=>id===GD_P?state.review.guide.p:state.review.drafts[id]||(state.review.drafts[id]={list:{},verdict:'',where:'',sure:'',note:'',t:0});   // H2b: the practice card's answers live in the guide, never with the real drafts
const GD_P='GUIDE-P1';

/* ---------- shared pieces ---------- */
function rvStatusLine(){const c=state.review.cache,E=STR.rv;
  if(RV.busy){rvAnnounce(E.checking);return `<p class="xs mut">${esc(E.checking)}</p>`;}
  const at=c&&c.at?E.checkedAt(rvTime(c.at)):E.neverChecked;
  const msg=RV.err==='limited'?E.limited(rvTime(RV.limitUntil)):RV.err==='offline'?E.offline:RV.err==='bad'?E.loadBad:'';
  rvAnnounce(msg);return `<p class="xs ${msg?'rv-warn':'mut'}">${esc(msg?msg+' ':'')}${esc(at)}</p>`;}
/* one live region for the whole session (created once, only its text changes — G-A11y) */
function rvAnnounce(msg,again){let l=document.getElementById('rvLive');if(!l){l=document.createElement('div');l.id='rvLive';l.className='sr';l.setAttribute('role','status');document.body.appendChild(l);}
  if(again)l.textContent='';   // the same words for the next card are news too
  if(msg&&l.textContent!==msg)setTimeout(()=>{l.textContent=msg;},50);}
const rvStChip=x=>{const E=STR.rv,w=x.st==='fixed'?E.states.fixed(x.fixedIn):E.states[x.st];return `<span class="rv-stw"><span class="rv-st st-${esc(x.st)}"><span class="rv-dot" aria-hidden="true"></span>${esc(w)}</span><span class="xs mut rv-sth">${esc(E.stateHelp[x.st]||'')}</span></span>`;};   // the meaning is printed (phones never show a hover title — G-Learn)
const rvVerd=v=>v?`<span class="rv-v v-${esc(v)}" role="img" aria-label="${esc(STR.rv.verdicts[v])}">${esc(RV_SYM[v])}</span>`:'';
function rvCardRow(x){const m=x.m,E=STR.rv,why=x.why==='changed'?E.changed:x.why==='fixed'?E.fixedBack:'',d=state.review.drafts[m.id];
  const sent=d&&d.sentAt&&!(x.last&&x.last.created>=d.sentAt-6e4);   // she opened GitHub but no issue shows yet
  return `<a class="lrow rv-row" href="#rcard=${esc(m.id)}"><span class="nm">${esc(m.title)}</span><span class="rv-sub xs">${why?`<span class="badge">${esc(why)}</span>`:''}${sent?`<span class="badge">${esc(E.sentOn(rvDay(d.sentAt)))}</span>`:''}${m.status==='draft'?`<span class="badge b-detail">draft</span>`:''}<span class="id">${esc(m.id)}</span></span></a>`;}
function rvMineLi(x){const E=STR.rv;
  return `<li class="rv-mine"><a href="${esc(x.url)}" target="_blank" rel="noopener" class="rv-ml">${rvVerd(x.verdict)}<span class="rv-mt"><b>${esc(x.kind==='card'?x.title||E.aboutCard(x.card):x.title||E.other)}</b>
    <span class="xs mut">${esc(x.card?E.aboutCard(x.card)+(x.ver?' · '+E.version(x.ver):''):E.other)} · ${esc(rvDay(x.created))}${x.comments?' · '+esc(E.replies(x.comments)):''}</span></span>${rvStChip(x)}<span class="sr">${esc(E.openGh)} ${esc(E.newTab)}</span></a></li>`;}

/* ---------- #review home ---------- */
SCREENS.review=function(v){const E=STR.rv;ROUTE.crumbs=[{label:E.title}];
  if(gdFixture())return;rvTurnOn();rvLoad();rvUseCache();rvUpdLoad();
  rvFetch(false);
  /* H2b (D-126): a first visit opens the guide only for a reviewer who has never sent anything; anyone else (the Professor, with her reviews) stays here */
  const first=rvFirst();
  if(first==='guide'&&!RV._gdGo){RV._gdGo=1;go({name:'guide',ch:1},{replace:true});return;}
  if(first==='wait'){v.innerHTML=`<div class="rv-home"><header class="rv-hd"><h1>${esc(E.hello(CONFIG.review.name))}</h1><p class="mut" role="status">${esc(E.gd.ready)}</p></header></div>`;window.RV_READY='(wait)';return;}
  /* first visit (after the tour): everything there now is her starting point — What's new then lists only what changes after today (the demo keeps it all new) */
  if(!state.review.seenAt&&RV.idx&&(RV.upd||RV.updErr)&&FLAGS.fixture!=='review'){for(const m of rvCardsAll())state.review.seen[m.id]=Math.max(state.review.seen[m.id]||0,m.version||1);
    state.review.updKey=RV.upd&&RV.upd[0]?RV.upd[0].key:'';state.review.seenAt=Date.now();rvSaveR();}
  const S=rvSort(),mine=rvMine(),news=rvNews(),nu=rvUpdNew(),tab=ROUTE.view||'todo';
  const tabBtn=(k,n)=>`<button type="button" data-rvtab="${k}" data-fk="rvtab-${k}" aria-current="${tab===k}" aria-controls="rv-${k}">${esc(E.tabs[k])}${n?` <span class="rv-n" aria-hidden="true">${n}</span><span class="sr">, ${n}</span>`:''}</button>`;
  const todo=`<section class="card rv-pane" id="rv-todo" aria-labelledby="rvTodoT"><h2 id="rvTodoT">${esc(E.tabs.todo)}</h2>${pkLive()?`<p><button type="button" class="btn" data-go="packs">${icon('packs',20)} ${esc(STR.pk.packsT)}</button></p>`:''}
      ${RV.idx?`<p class="sm mut">${esc(E.todoLead(S.todo.length))}</p>${S.todo.map(rvCardRow).join('')}`:`<p class="sm mut">${esc(RV.idxErr?STR.ln.loadFail:STR.ln.loading)}</p>`}
      ${S.wait.length?`<h3 class="sm rv-h3">${esc(E.waitingT)}</h3><p class="xs mut">${esc(E.waitingLead)}</p>${S.wait.map(rvCardRow).join('')}`:''}
      ${S.drafts.length?`<details class="rv-drafts"><summary><span class="sm"><b>${esc(E.draftsT)}</b> <span class="mut">(${S.drafts.length})</span></span></summary><p class="xs mut">${esc(E.draftsLead)}</p>${S.drafts.map(rvCardRow).join('')}</details>`:''}</section>`;
  const newsP=`<section class="card rv-pane" id="rv-news" aria-labelledby="rvNewsT"><h2 id="rvNewsT">${esc(E.tabs.news)}</h2><p class="sm mut">${esc(E.newsLead)}</p>
      ${news.length?`<h3 class="sm rv-h3">${esc(E.newsCards(news.length))}</h3>${news.map(m=>rvCardRow({m,why:(state.review.seen[m.id]?'changed':'')})).join('')}`:''}
      <h3 class="sm rv-h3">${esc(E.newsUpd)}</h3>${RV.upd?(RV.upd.length?`<ul class="rv-updl">${RV.upd.slice(0,CONFIG.review.updatesShow).map((u,i)=>rvUpdLi(u,i<nu)).join('')}</ul>`:`<p class="sm mut">${esc(E.updNone)}</p>`):`<p class="sm mut">${esc(RV.updErr?E.updFail:STR.ln.loading)}</p>`}
      ${!news.length&&!nu&&RV.upd?`<p class="sm mut">${esc(E.newsNone)}</p>`:''}
      <div class="row rv-acts"><a class="btn" href="#updates">${esc(E.updatesAll)}</a>${news.length||nu?`<button type="button" class="btn" data-rv="seen" data-fk="rv-seen">${esc(E.seenAll)}</button>`:''}</div></section>`;
  const mineP=`<section class="card rv-pane" id="rv-mine" aria-labelledby="rvMineT"><h2 id="rvMineT">${esc(E.tabs.mine)}</h2><p class="sm mut">${esc(E.mineLead)}</p>
      ${rvStatusLine()}${mine.length?`<ul class="rv-minel">${mine.map(rvMineLi).join('')}</ul>`:`<p class="sm">${esc(E.mineNone)}</p>`}
      <p class="xs mut">${esc(E.mineSign)}</p>
      <div class="row rv-acts"><button type="button" class="btn" data-rv="refresh" data-fk="rv-refresh"${RV.busy?' aria-disabled="true"':''}>${esc(E.refresh)}</button><a class="btn" href="${esc(rvOtherUrl())}" target="_blank" rel="noopener">${esc(E.otherBtn)}<span class="sr"> ${esc(E.newTab)}</span></a></div></section>`;
  v.innerHTML=`${gdStrip()}<div class="rv-home" data-tab="${esc(tab)}">
    <header class="rv-hd"><h1>${esc(E.hello(CONFIG.review.name))}</h1><p class="mut rv-lead">${esc(E.lead)}</p>
      ${gdNewLine()}<div class="row">${gdHomeBtn()}<a class="btn" href="#rtour">${esc(E.gd.shortTour)}</a>${rvHelpBtn()}${editBtn('screen','review','src/js/19-review.js + content/strings.js (STR.rv)')}</div></header>
    <div class="seg rv-tabs" role="group" aria-label="${esc(E.tabsL)}">${tabBtn('todo',S.todo.length)}${tabBtn('news',news.length+nu)}${tabBtn('mine',mine.filter(x=>x.st==='sent'||x.st==='fixing').length)}</div>
    <div class="rv-grid">${todo}${newsP}${mineP}</div>${dbgOn('review')?rvDebugHtml():''}</div>`;
  rvDbg();gdAfter();window.RV_READY=hashOf(ROUTE);
};
function rvDebugHtml(){const mine=rvMine(),c=state.review.cache;
  return `<section class="card rv-dbg"><h2>${esc(STR.rv.dbgT)}</h2><p class="mono">src ${esc(RV.src||'—')} · http ${RV.http||'—'} · rate ${RV.rate??'—'} · cache ${c&&c.at?Math.round((Date.now()-c.at)/60e3)+' min':'—'} · login ${esc(rvLogin())}</p>
    <div class="slog" tabindex="0">${mine.map(x=>esc(`#${x.n} ${x.card||'other'} v${x.ver??'?'} ${x.verdict||'-'} text ${x.fp||'by date'} → ${x.st}${x.fixedIn?' v'+x.fixedIn:''}`)).join('\n')||'—'}</div>
    <div class="row"><button type="button" class="btn" data-rv="clear">${esc(STR.rv.dbgClear)}</button>
      <label class="sm">${esc(STR.rv.dbgAs)} <input type="text" id="rvAs" value="${esc(RV.as)}" placeholder="${esc(CONFIG.review.login)}"></label><button type="button" class="btn" data-rv="as">OK</button></div></section>`;}
function rvDbg(){const S=RV.idx?rvSort():null,c=state.review.cache;
  DBG.review=`review ${RV.src||'—'} · issues ${(RV.issues||[]).length} · http ${RV.http||'—'} · rate ${RV.rate??'—'} · cache ${c&&c.at?Math.round((Date.now()-c.at)/60e3)+'m':'—'}${S?' · todo '+S.todo.length:''}`;dbgPaint();}

/* ---------- #rcard=<id> — read the card, answer the plain checklist ---------- */
function rvBodyHtml(card,text){
  return esc(text).replace(/\s*\[(f\d+(?:\s*,\s*f\d+)*)\]/g,(m,ids)=>' '+ids.split(',').map(s=>`<sup class="rv-fn"><span class="sr">${esc(STR.rv.factN(''))}</span>${esc(s.trim().slice(1))}</sup>`).join(''));}
function rvCardHtml(card,lv){const E=STR.rv,src=CD.src||{},secN=src.sections||{};
  const reg=Object.fromEntries((src.registry||[]).map(r=>[r.id,r]));
  const secOf=c=>{try{const p=parseCite(c);return p.sections.map(x=>`${STR.rv.secOf(x.sec||x.ch)}${secN[x.sec||x.ch]?' “'+secN[x.sec||x.ch]+'”':''}`).concat(p.sources.map(x=>reg[x.id]?reg[x.id].name:x.id)).join(' · ');}catch(_){return c;}};   // sources by name, not id (G-Learn)
  const mk=f=>f.mark?` · <span class="rv-mk"><b>${esc(f.mark)}</b> ${esc(E.marks[f.mark]||'')}</span>`:'';
  const levels=Object.keys(card.body).filter(k=>E.levels[k]);
  const ck=q=>{let a='';if(q.type==='mcq')a=`<ol class="rv-opts" type="A">${q.options.map((o,i)=>`<li${i===q.answer?' class="rv-ok"':''}>${esc(o)}${i===q.answer?` <b>✓ ${esc(E.qRight)}</b>`:''}</li>`).join('')}</ol>`;
    else if(q.type==='order')a=`<p class="xs"><b>${esc(E.qOrder)}:</b></p><ol class="rv-opts">${q.options.map(o=>`<li>${esc(o)}</li>`).join('')}</ol>`;
    else a=`<p class="xs mut">${esc(E.q3d)}</p>`;
    return `<li class="rv-q"><p><b>${esc(q.prompt)}</b></p>${a}${q.why?`<p class="xs"><b>${esc(E.qWhy)}:</b> ${esc(q.why)}</p>`:''}</li>`;};
  return `<section class="rv-sec" id="rvs-obj"><h2 class="rv-h">${esc(E.objT)}</h2><p>${esc(card.objective&&card.objective.text||'')}</p></section>
   <section class="rv-sec" id="rvs-body"><h2 class="rv-h">${esc(E.bodyT)}</h2>
     ${levels.length>1?`<div class="row"><span class="sm mut">${esc(E.readFor)}</span><div class="seg" role="group" aria-label="${esc(E.readFor)}">${levels.map(l=>`<button type="button" data-rvlv="${l}" aria-current="${l===lv}">${esc(E.levels[l])}</button>`).join('')}</div></div>`:''}
     <p class="rv-body">${rvBodyHtml(card,card.body[lv]||'')}</p></section>
   <section class="rv-sec" id="rvs-facts"><h2 class="rv-h">${esc(E.factsT)}</h2><ol class="rv-facts">${card.facts.map(f=>`<li value="${esc(f.id.slice(1))}"><span>${esc(f.text)}</span><span class="xs mut rv-src">${esc(secOf(f.cite))}${mk(f)}</span></li>`).join('')}</ol></section>
   ${card.misconceptions&&card.misconceptions.length?`<section class="rv-sec" id="rvs-mis"><h2 class="rv-h">${esc(E.misT)}</h2><ul class="rv-mis">${card.misconceptions.map(m=>`<li><p><span class="bad">✗ ${esc(E.wrongL)}</span> ${esc(m.wrong)}</p><p><span class="good">✓ ${esc(E.rightL)}</span> ${esc(m.right)}</p></li>`).join('')}</ul></section>`:''}
   ${card.adult?`<section class="rv-sec" id="rvs-adult"><h2 class="rv-h">${esc(E.adultT)}</h2><p>${rvBodyHtml(card,card.adult)}</p></section>`:''}
   ${card.clinical?`<section class="rv-sec" id="rvs-clin"><h2 class="rv-h">${esc(E.clinT)}</h2><p>${rvBodyHtml(card,typeof card.clinical==='string'?card.clinical:card.clinical.text||'')}</p></section>`:''}
   <section class="rv-sec" id="rvs-qs"><h2 class="rv-h">${esc(E.qT)}</h2><ol class="rv-qs">${card.checks.map(ck).join('')}</ol></section>
   ${card.remember&&card.remember.length?`<section class="rv-sec" id="rvs-rem"><h2 class="rv-h">${esc(E.remT)}</h2><ul class="rv-rem">${card.remember.map(r=>`<li><p><b>${esc(r.q)}</b></p><p class="sm">${esc(E.remA)}: ${rvBodyHtml(card,r.a)}</p></li>`).join('')}</ul></section>`:''}`;}
/* what she sent before, against the card now: a ✓ for this very text, or what is new since (the list = the card log's `changed`, card-spec §2) */
function rvSince(id){const m=id===GD_P?null:rvMeta(id);return m?rvCardState(m,rvMine()):{};}
/* ticks and ✓ given for an older text never carry over to the new one; a note she has not sent yet stays (PRI) */
/* which text: the fingerprint saved with the answers; a draft from before v74 has none, so its date decides. The note always stays: only she clears it (Start again) */
function rvDraftFresh(id){const m=id===GD_P?null:rvMeta(id),d=state.review.drafts[id],f=m&&rvFpNow(id);if(!m||!d||!f)return false;
  if(d.fp?d.fp===f:!m.changed||Math.max(d.t||0,d.sentAt||0)>=Date.parse(m.changed))return false;
  if(!d.verdict&&!Object.values(d.list||{}).some(Boolean))return false;
  (RV.cleared=RV.cleared||{})[id]=true;   // say it: the form tells her why it is empty
  state.review.drafts[id]={list:{},verdict:'',where:d.where||'',sure:'',note:d.note||'',t:Date.now(),fp:f};rvSaveR();return true;}
function rvSinceSync(id){const card=RV.cards[id],f=$('#rvForm'),clr=rvDraftFresh(id);const cT=clr?STR.rv.cleared(rvDraft(id).note):'';if(clr)rvAnnounce(cT,true);if(clr&&f&&card){const inF=f.contains(document.activeElement);f.innerHTML=rvFormHtml(id,card.version||1);rvSendSync(id,card.version||1);if(inF){const t=$('#rvFormT');t.tabIndex=-1;t.focus({preventScroll:true});}}
  const s=rvSince(id),ok=$('#rvAlready'),b=$('#rvChg');if(ok)ok.hidden=!(s.k==='done'&&s.last.verdict==='ok');if(!b)return;
  const on=s.why==='changed',c=RV.cards[id],l=on&&c&&c.log?[...c.log].reverse().find(x=>x.issue===s.last.n&&Array.isArray(x.changed)):null;
  const h=on?`<h2 class="rv-h">${esc(STR.rv.changed)}</h2>${l?`<ul class="sm">${l.changed.map(t=>`<li>${esc(t)}</li>`).join('')}</ul>`:`<p class="sm">${esc(STR.rv.changedAny)}</p>`}`:'';
  if(b._h!==h){b._h=h;b.innerHTML=h;}if(on&&b.hidden)rvAnnounce(STR.rv.changed+(clr?'. '+cT:''),true);b.hidden=!on;}   // it can appear after the page: say so
function rvFormHtml(id,ver){const E=STR.rv,d=rvDraft(id);
  return `<h2 id="rvFormT">${esc(E.formT)}</h2><p class="sm good" id="rvAlready" hidden>${esc(E.alreadyOk)}</p>${RV.cleared&&RV.cleared[id]&&!d.verdict?`<p class="sm">${esc(E.cleared(d.note))}</p>`:''}
   <fieldset class="rv-fs"><legend class="rv-h">${esc(E.listT)}</legend>${RV_LIST.map(k=>`<label class="rv-tick"><input type="checkbox" data-rvf="list" value="${k}"${d.list[k]?' checked':''}><span>${esc(E.list[k])}</span></label>`).join('')}<p class="xs mut">${esc(E.listNote)}</p></fieldset>
   <fieldset class="rv-fs"><legend class="rv-h">${esc(E.verdictT)}</legend><div class="rv-verds">${RV_VERD.map(k=>`<button type="button" class="rv-vb v-${k}" data-rvf="verdict" value="${k}" aria-pressed="${d.verdict===k}"><b>${esc(E.verdicts[k])}</b><span class="xs">${esc(E.verdictHelp[k])}</span></button>`).join('')}</div></fieldset>
   <label class="rv-lab" for="rvWhere">${esc(E.whereT)}</label><select id="rvWhere" data-rvf="where"><option value="">${esc(E.whereAny)}</option>${RV_WHERE.map(k=>`<option value="${k}"${d.where===k?' selected':''}>${esc(E.where[k])}</option>`).join('')}</select>
   <label class="rv-lab" for="rvNote">${esc(E.noteT)}</label><textarea id="rvNote" data-rvf="note" rows="4" maxlength="1500" placeholder="${esc(E.notePh)}">${esc(d.note)}</textarea>
   <fieldset class="rv-fs"><legend class="rv-h">${esc(E.sureT)}</legend><div class="seg">${RV_SURE.map(k=>`<button type="button" data-rvf="sure" value="${k}" aria-pressed="${d.sure===k}">${esc(E.sure[k])}</button>`).join('')}</div></fieldset>
   ${rvSendHtml(id,ver)}`;}
function rvSendHtml(id,ver){const E=STR.rv,d=rvDraft(id),needNote=d.verdict&&d.verdict!=='ok'&&!String(d.note||'').trim();
  if(id===GD_P)return `<div id="rvSendBox"><div class="gd-psend"><p><b>${esc(E.gd.pSend)}</b></p><p class="xs mut">${esc(E.gd.pSendHelp)}</p></div></div>
   <p class="xs mut" id="rvSendHelp" role="status">${esc(needNote?E.noteNeed:'')}</p><p class="xs"><button type="button" class="btn ghost rv-clear" data-rv="reset" data-fk="rv-reset">${esc(E.clear)}</button></p>`;   // H2b: practice — no link is ever built
  return `<div id="rvSendBox"><a class="btn pri rv-send" id="rvSend" data-rv="send" aria-describedby="rvSendHelp">${esc(E.send)}<span class="sr"> ${esc(E.newTab)}</span></a></div>
   <p class="xs mut" id="rvSendHelp" role="status">${esc(needNote?E.noteNeed:E.sendHelp)}</p>${rvCopyBtn('card')}<p class="xs mut">${esc(E.draftKept)} <button type="button" class="btn ghost rv-clear" data-rv="reset" data-fk="rv-reset">${esc(E.clear)}</button></p>`;}
/* Send is updated in place (the help line is a live region that must stay the same node — G-A11y) */
function rvSendSync(id,ver){
  if(id===GD_P){const h=$('#rvSendHelp'),d=rvDraft(id),t=d.verdict&&d.verdict!=='ok'&&!String(d.note||'').trim()?STR.rv.noteNeed:'';if(h&&h.textContent!==t)h.textContent=t;return;}   // practice: only the note rule
  const a=$('#rvSend');if(!a)return;const d=rvDraft(id),ok=rvFormOk(d);
  if(ok){a.href=rvFormUrl(id,ver,d);a.target='_blank';a.rel='noopener';a.removeAttribute('aria-disabled');a.removeAttribute('role');a.removeAttribute('tabindex');}
  else{a.removeAttribute('href');a.removeAttribute('target');a.setAttribute('role','link');a.setAttribute('aria-disabled','true');a.setAttribute('tabindex','0');}
  /* the help line always says what is needed now (G-A11y r2): after a tap on Send it stays a warning until that need is met */
  const h=$('#rvSendHelp');if(!h)return;const E=STR.rv,need=!d.verdict?'verdict':(d.verdict!=='ok'&&!String(d.note||'').trim())?'note':'';
  const warn=h.classList.contains('rv-warn')&&need,t=warn?(need==='verdict'?E.verdictNeed:E.noteNeed):need==='note'?E.noteNeed:E.sendHelp;
  if(!warn)h.classList.remove('rv-warn');if(h.textContent!==t)h.textContent=t;}
SCREENS.rcard=function(v,prev){const E=STR.rv,id=ROUTE.id;if(gdFixture())return;rvTurnOn();if(prev.name&&prev.name!=='rcard')RV.again={};if(rvOld(id)){RV.kept[id]=RV.cards[id];delete RV.cards[id];}if(!RV.cards[id])rvOpenCard(id);rvLoad();rvUseCache();rvFetch(false);
  ROUTE.crumbs=[{label:E.title,hash:'review'},{label:rvCardTitle(id)||id}];
  const card=RV.cards[id];
  if(!card){v.innerHTML=`<h1>${esc(rvCardTitle(id)||id)}</h1><p class="mut">${esc(STR.ln.loading)}</p>`;
    rvOpenCard(id).finally(()=>{if(ROUTE.name==='rcard'&&ROUTE.id===id)render({raw:'(loading)'});});return;}   // a 'route change' so focus moves to the card's h1 (G-A11y)
  if(card.err){v.innerHTML=`<h1>${esc(id)}</h1><p class="bad">${esc(STR.ln.noCard(id))}</p><a class="btn" href="#review">${esc(E.title)}</a>`;return;}
  const ver=card.version||1;if((state.review.seen[id]||0)<ver){state.review.seen[id]=ver;rvSaveR();}
  const lv=RV.open[id]||(card.body.mbbs?'mbbs':'general');
  v.innerHTML=`${gdStrip()}<div class="rv-card"><header class="rv-chd"><p class="xs mut"><span class="mono">${esc(id)}</span> · ${esc(E.version(ver))}${card.status==='draft'?' · <b>'+esc(E.draftNote)+'</b>':''}</p>
      <h1>${esc(card.title)}</h1><p class="sm mut">${esc(E.cardLead)}</p>
      <div class="row"><a class="btn" href="#card=${esc(id)}">${esc(E.asStudent)}</a><a class="btn rv-jump" href="#rvForm" data-rv="jump">${esc(E.formT)} ↓</a>${rvHelpBtn()}${editBtn('card',id,'content/E/cards/'+id+'.json')}</div>
      <div class="rv-chg" id="rvChg" hidden></div></header>
    <div class="rv-cols"><article class="rv-read" aria-label="${esc(card.title)}">${rvCardHtml(card,lv)}</article>
      <aside class="card rv-form" id="rvForm" aria-labelledby="rvFormT">${rvFormHtml(id,ver)}</aside></div></div>`;
  rvSendSync(id,ver);rvSinceSync(id);rvDbg();gdAfter();window.RV_READY=hashOf(ROUTE);
};

/* ---------- #rtour — 3 screens, replayable ---------- */
const RV_TOUR_ICON=['review','cards','progress'];
SCREENS.rtour=function(v){const E=STR.rv,n=E.tourS.length,i=Math.min(n,ROUTE.step||1),s=E.tourS[i-1];
  ROUTE.crumbs=[{label:E.title,hash:'review'},{label:E.tourT}];
  v.innerHTML=`<section class="card rv-tour" aria-labelledby="rvTourH"><p class="xs mut">${esc(E.tourT)} · ${esc(E.step(i,n))}</p>
    <div class="rv-tico" aria-hidden="true">${icon(RV_TOUR_ICON[i-1],56)}</div><h1 id="rvTourH">${esc(s.h)}</h1>
    <ol class="rv-tp">${s.p.map(p=>`<li>${esc(p)}</li>`).join('')}</ol>
    <div class="rv-dots" aria-hidden="true">${E.tourS.map((_,k)=>`<span class="${k===i-1?'on':''}"></span>`).join('')}</div>
    <div class="row rv-tnav">${i>1?`<button type="button" class="btn" data-rvt="${i-1}">${esc(E.tourBack)}</button>`:`<button type="button" class="btn ghost" data-rvt="done">${esc(E.tourSkip)}</button>`}<span class="sp"></span>
      ${i<n?`<button type="button" class="btn pri" data-rvt="${i+1}">${esc(E.tourNext)}</button>`:`<button type="button" class="btn pri" data-rvt="done">${esc(E.tourDone)}</button>`}</div></section>`;
  window.RV_READY=hashOf(ROUTE);
};

/* ---------- #updates ---------- */
SCREENS.updates=function(v){const E=STR.rv;ROUTE.crumbs=[{label:E.title,hash:'review'},{label:E.updT}];rvUpdLoad();
  const nu=rvUpdNew(),k=(ROUTE.page||1)*CONFIG.review.updatesPage,U=RV.upd||[];
  const groups=[];for(const [i,u] of U.slice(0,k).entries()){let g=groups[groups.length-1];if(!g||g.date!==u.date)groups.push(g={date:u.date,items:[]});g.items.push([u,i<nu]);}
  v.innerHTML=`${gdStrip()}<div class="rv-updp"><div class="rv-hrow"><h1>${esc(E.updT)}</h1>${rvHelpBtn()}</div><p class="mut rv-lead">${esc(E.updLead)}</p>
    ${RV.upd?(U.length?groups.map(g=>`<section class="card rv-ug"><h2 class="sm">${esc(g.date)}${g.items.some(x=>x[1])?` <span class="badge rv-new">${esc(E.newCard)}</span>`:''}</h2><ul class="rv-updl">${g.items.map(([u,n])=>rvUpdLi(u,n,true)).join('')}</ul></section>`).join(''):`<p>${esc(E.updNone)}</p>`):`<p class="mut">${esc(RV.updErr?E.updFail:STR.ln.loading)}</p>`}
    ${U.length>k?`<p><button type="button" class="btn" data-rvpage="${(ROUTE.page||1)+1}" data-fk="rv-more">${esc(E.updMore)}</button></p>`:''}</div>`;
  gdAfter();window.RV_READY=hashOf(ROUTE);
};

/* ---------- repaint without losing place (lists change after a fetch) ---------- */
function rvPaint(){if(!['review','rcard','updates','guide','rpractice'].includes(ROUTE.name))return;
  if(ROUTE.name==='rpractice'){rvSendSync(GD_P,1);gdDbg();return;}
  if(ROUTE.name==='rcard'){const card=RV.cards[ROUTE.id];if(card&&!card.err){rvSendSync(ROUTE.id,card.version||1);rvSinceSync(ROUTE.id);}rvDbg();return;}
  const a=document.activeElement,h=!!(a&&a.matches&&a.matches('#view h1')),fk=a&&a.dataset&&a.dataset.fk,id=a&&a.id;   // keep focus over the repaint (G-A11y: it fell to BODY)
  const y=scrollY;render();scrollTo(0,y);
  if(document.activeElement===document.body||!document.activeElement){const t=h?$('#view h1'):fk?$(`#view [data-fk="${CSS.escape(fk)}"]`):id?document.getElementById(id):null;if(t){if(h)t.tabIndex=-1;t.focus({preventScroll:true});}}}

/* ---------- events ---------- */
document.addEventListener('click',e=>{
  const tb=e.target.closest('[data-rvtab]');if(tb){go({name:'review',view:tb.dataset.rvtab},{replace:true});return;}
  const tt=e.target.closest('[data-rvt]');if(tt){const s=tt.dataset.rvt;if(s==='done'){state.review.tour=Date.now();rvSaveR();go({name:'review'});}else go({name:'rtour',step:+s},{replace:true});return;}
  const pg=e.target.closest('[data-rvpage]');if(pg){const y=scrollY;go({name:'updates',page:+pg.dataset.rvpage},{replace:true});scrollTo(0,y);return;}
  const lv=e.target.closest('[data-rvlv]');if(lv&&rvFormId()){const id=rvFormId(),card=id===GD_P?RV.practice:RV.cards[id];RV.open[id]=lv.dataset.rvlv;const art=$('.rv-read');if(art&&card){art.innerHTML=rvCardHtml(card,lv.dataset.rvlv);if(id===GD_P)gdSlipMark();const b=$(`[data-rvlv="${lv.dataset.rvlv}"]`);if(b)b.focus();}return;}
  const f=e.target.closest('button[data-rvf]');if(f&&rvFormId()){const d=rvDraft(rvFormId()),k=f.dataset.rvf;d[k]=d[k]===f.value?'':f.value;rvStamp(d);if(rvFormId()===GD_P)gdSave();else rvSaveR();
    $$(`button[data-rvf="${k}"]`).forEach(b=>b.setAttribute('aria-pressed',String(d[k]===b.value)));rvPaint();return;}
  const a=e.target.closest('[data-rv]');if(!a)return;const act=a.dataset.rv;
  if(act==='refresh'){if(!RV.busy){rvFetch(true);if(!RV.busy)rvPaint();}return;}   // offline / rate-limited: redraw so the message shows (G-Eng r2)
  if(act==='seen'){for(const m of rvCardsAll())state.review.seen[m.id]=Math.max(state.review.seen[m.id]||0,m.version||1);if(RV.upd&&RV.upd[0])state.review.updKey=RV.upd[0].key;state.review.seenAt=Date.now();rvSaveR();render();const t=$('#rvNewsT');if(t&&!$('[data-fk="rv-seen"]')){t.setAttribute('tabindex','-1');t.focus({preventScroll:true});}return;}   // the button is gone after: focus What's new (G-A11y r2)
  if(act==='jump'){e.preventDefault();const t=$('#rvForm');if(t){t.scrollIntoView({block:'start',behavior:'auto'});const h=$('#rvFormT');if(h){h.setAttribute('tabindex','-1');h.focus({preventScroll:true});}}return;}
  if(act==='copy'&&a.dataset.k!=='card'){rvCopy(rvPlain('',0,a.dataset.k==='hello'?gdHelloData(($('#gdHelloNote')||{}).value||''):rvTellData()),a);return;}
  if(act==='send'||act==='copy'){const d=rvDraft(ROUTE.id);if(!rvFormOk(d)){e.preventDefault();const h=$('#rvSendHelp');if(h){h.textContent=d.verdict?STR.rv.noteNeed:STR.rv.verdictNeed;h.classList.add('rv-warn');h.scrollIntoView({block:'nearest',behavior:'auto'});}return;}   // the line scrolls under the pinned Send
    if(act==='copy'){const c=RV.cards[ROUTE.id];rvCopy(rvPlain(ROUTE.id,(c&&c.version)||1,d),a);dlog('review','copy',ROUTE.id);return;}
    d.sentAt=Date.now();rvSaveR();toast(STR.rv.sentToast);dlog('review','send',ROUTE.id,d.verdict);
    if(FLAGS.test){window.RV_LAST_URL=a.getAttribute('href');if(FLAGS.fixture){e.preventDefault();}}   // the demo never leaves the app (layout-check reads the URL)
    return;}
  if(act==='reset'){if(ROUTE.name==='rpractice'){const g=state.review.guide;g.p={...gdNew().p,revealed:g.p.revealed,t:Date.now()};gdSave();render();return;}
    state.review.drafts[ROUTE.id]={list:{},verdict:'',where:'',sure:'',note:'',t:Date.now()};rvSaveR();render();return;}
  if(act==='help'){rvHelpOpen(a);return;}
  if(act==='helpx'){const d=$('#rvhelp');if(d&&d.open)d.close();return;}   // an empty draft, newer — a merge with an older save can't bring the old answers back (G-Eng)
  if(act==='clear'){state.review.cache=null;RV.issues=null;RV.src='';RV.limitUntil=0;rvSaveR();render();return;}
  if(act==='as'){const i=$('#rvAs');RV.as=(i&&i.value.trim())||'';state.review.cache=null;RV.issues=null;rvFetch(true);return;}
});
document.addEventListener('keydown',e=>{const a=e.target.closest&&e.target.closest('#rvSend[aria-disabled="true"]');if(a&&(e.key==='Enter'||e.key===' ')){e.preventDefault();a.click();}});
const rvFormId=()=>ROUTE.name==='rcard'?ROUTE.id:ROUTE.name==='rpractice'?GD_P:null;   // H2b: the practice card uses the same form
const rvStamp=d=>{d.t=Date.now();const f=rvFpNow(rvFormId());if(f)d.fp=f;};   // when, and for which text
const rvFormSave=()=>{if(rvFormId()===GD_P)gdSave();else rvSaveR();};
document.addEventListener('change',e=>{const f=e.target.closest('[data-rvf]');if(!f||!rvFormId())return;const d=rvDraft(rvFormId());
  if(f.dataset.rvf==='list')d.list[f.value]=f.checked;else if(f.dataset.rvf==='where')d.where=f.value;rvStamp(d);rvFormSave();rvPaint();});
document.addEventListener('input',e=>{const f=e.target.closest('textarea[data-rvf="note"]');if(!f||!rvFormId())return;const d=rvDraft(rvFormId());d.note=f.value;rvStamp(d);rvFormSave();rvPaint();});
addEventListener('online',()=>{RV.again={};if(['review','rcard'].includes(ROUTE.name)){RV.err='';rvFetch(true);}});

/* ================= H2b guided first session (D-126; design plan §4.10b) ================= */
/* EDIT: where each chapter's "do this" opens and what it rings (first visible match) — keyed by STR.rv.guide[].id; a new chapter needs a row here */
const GUIDE_DO={why:{go:{name:'review'},ring:['.rv-hd']},home:{go:{name:'review'},ring:['.rv-tabs','.rv-grid']},
  read:{go:()=>({name:'rcard',id:gdCardId()}),ring:['#rvs-facts']},practice:{go:{name:'rpractice'},ring:['#gdReveal']},
  verdict:{go:{name:'rpractice'},ring:['.rv-verds']},send:{go:{name:'rpractice'},ring:['.gd-psend']},
  mine:{go:{name:'review',view:'mine'},ring:['#rv-mine']},news:{go:{name:'review',view:'news'},ring:['#rv-news']},help:{go:{name:'review'},ring:['#rvHelpBtn']}};
const gd=()=>state.review.guide;
const gdN=()=>STR.rv.guide.length;
function gdSave(){const g=gd();g.t=Date.now();state.review.t=g.t;stSave();}
const gdFinished=()=>{const n=gdN(),d=gd().done;for(let i=1;i<=n;i++)if(!d.includes(i))return false;return true;};
function gdMark(i){const g=gd();if(i>=1&&i<=gdN()&&!g.done.includes(i)){g.done.push(i);g.done.sort((a,b)=>a-b);}}
/* time in the tour: each step adds the time since the last one, at most CONFIG.review.guideStepCapMs (she may have walked away) */
function gdTick(){const g=gd(),now=Date.now();if(g.tick&&now-g.tick<=CONFIG.review.guideStepCapMs)g.ms+=now-g.tick;g.tick=now;}
const gdGoOf=D=>typeof D.go==='function'?D.go():D.go;
function gdCardId(){const S=RV.idx?rvSort():null,x=S&&(S.todo[0]||S.wait[0]||S.done[0]);return x?x.m.id:(rvCardsAll()[0]||{id:'E05.01.01'}).id;}
/* where a first visit to #review goes — pure (appTests): 'guide' only with no review of hers anywhere; 'wait' while GitHub is still being asked */
function rvFirstOf(o){if(o.fixture||o.tour||o.started||o.mine>0||o.err)return 'home';if(o.busy||!o.known)return 'wait';return 'guide';}
function rvFirst(){const g=gd();return rvFirstOf({fixture:!!FLAGS.fixture,tour:!!state.review.tour,started:!!(g.ch||g.done.length||g.dismissed||g.skipped||g.hello),
  mine:rvMine().length,err:!!RV.err,busy:RV.busy,known:RV.src==='live'||(RV.src==='cache'&&!!state.review.cache)});}
/* ?test=1&fixture=guide[&ch=n]: a fresh guide at chapter n (testing mode saves nothing) — returns true when it moved the page */
function gdFixture(){if(FLAGS.fixture!=='guide'||RV._gfx)return false;RV._gfx=1;const n=+new URLSearchParams(location.search).get('ch'),ch=Number.isInteger(n)&&n>=1&&n<=gdN()?n:1;
  state.review.guide=gdNew();Object.assign(state.review.guide,{ch,t0:Date.now()});if(ROUTE.name==='guide'&&ROUTE.ch===ch)return false;go({name:'guide',ch},{replace:true});return true;}

/* ---------- Review home: the one-time New line + the guide button ---------- */
function gdNewLine(){const g=gd(),G=STR.rv.gd;if(g.dismissed||g.ch||g.done.length||gdFinished())return '';
  return `<div class="gd-new" role="note"><p class="sm"><b>${esc(G.newLine)}</b></p><div class="row"><a class="btn pri" href="#guide=1" data-gd="start">${esc(G.newStart)}</a><button type="button" class="btn ghost" data-gd="hide" data-fk="gd-hide">${esc(G.newHide)}</button></div></div>`;}
function gdHomeBtn(){const g=gd(),G=STR.rv.gd,fin=gdFinished();if(!fin&&!g.ch&&!g.done.length&&!g.dismissed)return '';   // the New line carries Start
  const c=Math.min(g.ch,gdN());return `<a class="btn" href="#guide${!fin&&c?'='+c:'=1'}" data-gd="start">${esc(fin?G.again:c?G.resume(c):G.start)}</a>`;}

/* ---------- the strip on a "do this" screen + the ring on its target ---------- */
function gdStrip(){const g=gd(),G=STR.rv.gd,C=STR.rv.guide;if(g.doing&&Date.now()-(g.t||0)>CONFIG.review.guideDoingMs){g.doing=0;gdSave();}const i=g.doing,s=C[i-1];if(!s)return '';   // a 'do this' left open for hours is forgotten (G-Eng)
  return `<div class="gd-strip" id="gdStrip" role="region" aria-label="${esc(G.stripL)}"><p class="sm gd-stt"><b>${esc(G.chap(i,C.length))}</b> · ${esc(s.do)}</p>
    <div class="row"><a class="btn" href="#guide=${i}">${esc(G.stripBack)}</a><button type="button" class="btn pri" data-gd="sdone" data-fk="gd-sdone">${esc(i<C.length?G.stripDone:G.stripLast)}</button></div></div>`;}
function gdOnTarget(D){const t=gdGoOf(D);return ROUTE.name===t.name&&(!t.view||ROUTE.view===t.view)&&(t.name!=='rcard'||!!ROUTE.id);}
function gdAfter(){const g=gd();gdDbg();if(!g.doing)return;gdTick();{const st=$('#gdStrip');if(st)st.classList.remove('gd-flat');st.classList.toggle('gd-flat',st.offsetHeight>innerHeight*0.34);}   // big text: a tall strip scrolls away instead of sticking (G-A11y)
  const s=STR.rv.guide[g.doing-1],D=s&&GUIDE_DO[s.id];if(!D||!gdOnTarget(D))return;
  const t=D.ring.map(q=>$('#view '+q)).find(el=>el&&el.getClientRects().length);if(!t)return;
  $$('#view [data-gd-target]').forEach(e=>{if(e!==t){e.classList.remove('gd-ring');e.removeAttribute('data-gd-target');}});t.classList.add('gd-ring');t.setAttribute('data-gd-target',s.id);
  const key=g.doing+'|'+location.hash;if(RV._gdScr!==key){RV._gdScr=key;RV._gdT0=Date.now();rvAnnounce(STR.rv.gd.chap(g.doing,gdN())+'. '+s.do);requestAnimationFrame(()=>gdScrollTo(t));   // a screen reader hears what to do (G-A11y)
    if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>requestAnimationFrame(()=>gdSettle(key)));}
  else if(Date.now()-(RV._gdT0||0)<CONFIG.review.guideSettleMs)requestAnimationFrame(()=>gdSettle(key));}   // a repaint just after (review list, cache, fonts) can push the target under the strip: put it back (CI race, layout-check guide-cover)
function gdSettle(key){if(RV._gdScr!==key||Date.now()-(RV._gdT0||0)>CONFIG.review.guideSettleMs)return;const t=$('#view [data-gd-target]'),st=$('#gdStrip');if(!t||!st)return;
  if(getComputedStyle(st).position==='sticky'&&t.getBoundingClientRect().top<st.getBoundingClientRect().bottom+4)gdScrollTo(t);}   // only while the screen settles, and only if it is covered: never pulls back someone who scrolled
/* bring the target into view below the header + a sticky strip (it is never under the strip — layout-check guide-cover) */
function gdScrollTo(t){if(!t.isConnected)return;const hd=$('header.top'),st=$('#gdStrip');let off=(hd?Math.max(0,hd.getBoundingClientRect().bottom):0)+12;
  if(st&&getComputedStyle(st).position==='sticky')off+=st.getBoundingClientRect().height;
  for(let p=t.parentElement;p&&p!==document.body;p=p.parentElement){const o=getComputedStyle(p).overflowY;   // inside a column that scrolls on its own (the sticky review form on tablet landscape + desktop): scroll it too
    if((o==='auto'||o==='scroll')&&p.scrollHeight>p.clientHeight+2){const q=p.getBoundingClientRect(),r=t.getBoundingClientRect();p.scrollTop+=r.top-q.top-12;break;}}
  const r=t.getBoundingClientRect();if(r.top<off||r.top>innerHeight*0.55)scrollTo({top:Math.max(0,scrollY+r.top-off),behavior:'auto'});}

/* ---------- #guide=n ---------- */
SCREENS.guide=function(v){const E=STR.rv,G=E.gd,C=E.guide,n=C.length;if(gdFixture())return;rvTurnOn();rvLoad();rvUseCache();rvFetch(false);
  const g=gd(),i=Math.min(n,Math.max(1,ROUTE.ch||g.ch||1));   // a saved place past the end (fewer chapters, a newer device, bad data) never loops (G-Eng)
  if(!ROUTE.ch||ROUTE.ch!==i){go({name:'guide',ch:i},{replace:true});return;}   // the chapter lives in the address: reload and rotate keep it (C13)
  if(g.ch!==i||g.paused||g.doing){g.ch=i;g.paused=false;g.doing=0;g.skipped=0;if(!g.t0)g.t0=Date.now();gdSave();}else if(!g.t0){g.t0=Date.now();gdSave();}
  gdTick();RV._gdScr=null;
  const s=C[i-1],last=i===n,hello=rvMine().find(x=>x.hello);
  ROUTE.crumbs=[{label:E.title,hash:'review'},{label:G.title}];
  const li=t=>`<li>${esc(t)}</li>`;
  const user=s.id==='send'?`<div class="gd-user"><label class="rv-lab" for="gdUser">${esc(G.userT)}</label><div class="row gd-urow"><input type="text" id="gdUser" autocomplete="off" autocapitalize="none" spellcheck="false" inputmode="text" maxlength="39" value="${esc(RV.gdUser!=null?RV.gdUser:state.review.login||(RV.uc&&RV.uc.login)||'')}" placeholder="${esc(CONFIG.review.login)}" aria-describedby="gdUserMsg gdUserHelp"><button type="button" class="btn" data-gd="user" data-fk="gd-user">${esc(G.userBtn)}</button></div>
      <p class="xs" id="gdUserMsg" role="status">${esc(gdUserMsg())}</p><p class="xs mut" id="gdUserHelp">${esc(G.userHelp)}</p></div>`:'';
  const hi=last?`<div class="gd-hello"><h2 class="rv-h">${esc(G.helloT)}</h2><p class="sm">${esc(G.helloLead)}</p>
      <label class="rv-lab" for="gdHelloNote">${esc(G.helloNote)}</label><textarea id="gdHelloNote" rows="3" maxlength="800" placeholder="${esc(G.helloPh)}">${esc(RV.gdNote||'')}</textarea>
      <a class="btn pri gd-hb" id="gdHello" data-gd="hello" href="${esc(gdHelloUrl(RV.gdNote||''))}" target="_blank" rel="noopener">${esc(G.helloBtn)}<span class="sr"> ${esc(E.newTab)}</span></a>
      ${rvCopyBtn('hello')}
      <p class="xs ${hello?'good':'mut'}" id="gdHelloMsg" role="status">${esc(hello?G.helloDone(hello.n):g.hello?G.helloSent:'')}</p></div>`:'';
  v.innerHTML=`<section class="card rv-tour gd" aria-labelledby="gdH"><div class="gd-top"><p class="xs mut">${esc(G.title)} · ${esc(G.chap(i,n))}</p><span class="sp"></span>${rvHelpBtn()}${editBtn('screen','guide','src/js/19-review.js + content/strings.js (STR.rv.guide)')}</div>
    <div class="rv-dots" aria-hidden="true">${C.map((_,k)=>`<span class="${k===i-1?'on':g.done.includes(k+1)?'dn':''}"></span>`).join('')}</div>
    <h1 id="gdH">${esc(s.h)}</h1><ul class="rv-tp gd-p">${s.p.map(li).join('')}</ul>
    <div class="gd-do"><p class="sm"><b>${esc(G.doT)}:</b> ${esc(s.do)}</p><button type="button" class="btn" id="gdDo" data-gd="do">${esc(G.show)}</button></div>
    ${user}${hi}
    <div class="row rv-tnav gd-nav">${i>1?`<button type="button" class="btn" data-gd="prev">${esc(G.back)}</button>`:''}<span class="sp"></span><button type="button" class="btn gd-shown" data-gd="do">${esc(G.show)}</button>${last?`<button type="button" class="btn pri" data-gd="finish">${esc(G.finish)}</button>`:`<button type="button" class="btn pri" data-gd="next">${esc(G.next)}</button>`}</div>
    <div class="row gd-more"><button type="button" class="btn ghost" data-gd="pause">${esc(G.pause)}</button><button type="button" class="btn ghost" data-gd="skip">${esc(G.skip)}</button><a class="btn ghost" href="#rtour">${esc(G.shortTour)}</a></div>
    <details class="gd-chs"${["dev-tl","dev-d"].includes(typeof DEV!=="undefined"&&DEV.cls)?" open":""}><summary><span class="sm"><b>${esc(G.chList)}</b> <span class="mut">(${g.done.length}/${n} ${esc(G.chDone)})</span></span></summary><ol class="gd-chl">${C.map((c,k)=>`<li><a href="#guide=${k+1}"${k+1===i?' aria-current="step"':''}><span>${esc(c.h)}</span>${g.done.includes(k+1)?` <span class="xs good">✓ ${esc(G.chDone)}</span>`:''}${k+1===i?` <span class="xs mut">· ${esc(G.chHere)}</span>`:''}</a></li>`).join('')}</ol></details>
</section>
    ${dbgOn('guide')?gdDebugHtml():''}`;
  if(RV._gdAnn!==i){RV._gdAnn=i;rvAnnounce(G.annCh(i,n,s.h));}gdDbg();window.RV_READY=hashOf(ROUTE);   // once per chapter, not on every repaint
};

/* ---------- #rpractice — the practice card (made up; never sent, never counted) ---------- */
SCREENS.rpractice=function(v){const E=STR.rv,G=E.gd;if(gdFixture())return;rvTurnOn();cdSources().catch(()=>{});
  ROUTE.crumbs=[{label:E.title,hash:'review'},{label:G.title,hash:'guide'},{label:G.pT}];
  const P=RV.practice;
  if(!P){v.innerHTML=`${gdStrip()}<h1>${esc(G.pT)}</h1><p class="mut">${esc(STR.ln.loading)}</p>`;
    if(!RV._pp)RV._pp=cdJson(CONFIG.review.practice).then(j=>{RV.practice=j;},e=>{RV.practice={err:e.message};}).finally(()=>{RV._pp=null;if(ROUTE.name==='rpractice')render({raw:'(loading)'});});return;}
  if(P.err){RV.practice=null;v.innerHTML=`<h1>${esc(G.pT)}</h1><p class="bad">${esc(P.err)}</p><a class="btn" href="#guide">${esc(G.stripBack)}</a>`;return;}   // tried again on the next visit
  const g=gd(),lv=RV.open[GD_P]||'general',sl=P.slip||{};
  v.innerHTML=`${gdStrip()}<div class="rv-card gd-prac"><header class="rv-chd"><p class="xs"><span class="badge gd-pb">${esc(G.pT)}</span></p>
      <h1>${esc(P.title)}</h1><p class="sm mut">${esc(G.pLead)}</p>
      <div class="row"><button type="button" class="btn" id="gdReveal" data-gd="reveal" data-fk="gd-reveal" aria-expanded="${!!g.p.revealed}" aria-controls="gdSlip">${esc(G.reveal)}</button><a class="btn rv-jump" href="#rvForm" data-rv="jump">${esc(E.formT)} ↓</a>${rvHelpBtn()}${editBtn('practice',GD_P,CONFIG.review.practice)}</div>
      <div class="gd-slip" id="gdSlip"${g.p.revealed?'':' hidden'}><h2 class="rv-h">${esc(G.revealT)}</h2><p class="sm"><span class="bad">✗</span> ${esc(sl.wrong||'')}</p><p class="sm"><span class="good">✓</span> ${esc(sl.right||'')}</p><p class="sm">${esc(sl.why||'')}</p></div></header>
    <div class="rv-cols"><article class="rv-read" aria-label="${esc(P.title)}">${rvCardHtml(P,lv)}</article>
      <aside class="card rv-form" id="rvForm" aria-labelledby="rvFormT">${rvFormHtml(GD_P,1)}</aside></div></div>`;
  gdSlipMark();rvSendSync(GD_P,1);gdAfter();window.RV_READY=hashOf(ROUTE);
};
/* revealed: the slip's fact gets the accent ring + a word (B3: ring + label, never a fill alone) */
function gdSlipMark(){const P=RV.practice,g=gd();if(!P||!P.slip||!g.p.revealed)return;const li=$(`#rvs-facts li[value="${CSS.escape(String(P.slip.fact).slice(1))}"]`);
  if(li&&!li.querySelector('.gd-sl')){li.classList.add('gd-slipf');li.insertAdjacentHTML('afterbegin',`<b class="gd-sl xs">${esc(STR.rv.gd.slipMark)}</b>`);}}

/* ---------- GitHub username check (public API, no token; only the login is kept) ---------- */
function rvUserResult(status,rem,ra){if(status===200)return 'found';if(status===404)return 'none';if(status===429||ra||(status===403&&String(rem)==='0'))return 'limited';return 'cant';}   // pure (appTests); a 403 with calls left is not a rate limit (as rvFetch)
const RV_LOGIN_RE=/^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$/;
async function rvUserCheck(raw){if(RV.uc&&RV.uc.st==='checking')return;const login=String(raw||'').trim().replace(/^@/,''),now=Date.now();   // one check at a time: each costs one of 60 calls an hour
  if(!RV_LOGIN_RE.test(login)){RV.uc={login,st:'badname',http:0};return gdUserPaint();}
  if(RV.limitUntil>now){RV.uc={login,st:'limited',http:RV.http||403};return gdUserPaint();}   // the issues call was told to wait: so is this one (one limit per network)
  if(navigator.onLine===false){RV.uc={login,st:'cant',http:0};return gdUserPaint();}
  RV.uc={login,st:'checking',http:0};gdUserPaint();
  try{let status,rem=null,ra=0,j=null;
    if(FLAGS.test&&FLAGS.fixture){status=login.toLowerCase()===CONFIG.review.login.toLowerCase()?200:/limit/i.test(login)?403:404;rem=status===403?'0':'59';j=status===200?{login:CONFIG.review.login}:null;}   // demo: never GitHub (her login = found, a name with "limit" = rate-limited, else not found)
    else{const r=await fetch(CONFIG.review.userApi+encodeURIComponent(login),{headers:{Accept:'application/vnd.github+json'},cache:'no-store'});status=r.status;rem=r.headers.get('x-ratelimit-remaining');ra=+r.headers.get('retry-after')||0;
      const reset=+r.headers.get('x-ratelimit-reset')||0;if(rem!=null)RV.rate=+rem;if(r.ok)j=await r.json();
      if(rvUserResult(status,rem,ra)==='limited')RV.limitUntil=ra?now+ra*1000:reset?reset*1000:now+15*60e3;}
    const st=rvUserResult(status,rem,ra);RV.uc={login:(j&&j.login)||login,st,http:status};dlog('guide','user',login,status,st);
    if(st==='found'){const was=rvLogin();state.review.login=RV.uc.login;rvSaveR();
      if(was.toLowerCase()!==RV.uc.login.toLowerCase()&&!(FLAGS.test&&FLAGS.fixture)){if(RV.busy)RV.refetch=true;else{state.review.cache=null;RV.issues=null;RV.triedAt=0;rvFetch(true);}}}}   // My feedback now lists her issues (after the call in flight, if any)
  catch(e){RV.uc={login,st:'cant',http:0};dlog('guide','user failed',e.message);}
  gdUserPaint();}
function gdUserMsg(){const G=STR.rv.gd,u=RV.uc;if(!u)return state.review.login?G.userNow(state.review.login):'';
  return u.st==='found'?G.userFound(u.login):u.st==='none'?G.userNone(u.login):u.st==='limited'?G.userLimited(rvTime(RV.limitUntil||Date.now()+15*60e3)):u.st==='badname'?G.userBad:u.st==='checking'?G.userChecking:G.userCant;}
function gdUserPaint(){const m=$('#gdUserMsg');if(m){const t=gdUserMsg();if(m.textContent!==t)m.textContent=t;m.classList.toggle('rv-warn',!!RV.uc&&['none','limited','cant','badname'].includes(RV.uc.st));m.classList.toggle('good',!!RV.uc&&RV.uc.st==='found');}const f=$('#gdUser');if(f){if(RV.uc&&['none','badname'].includes(RV.uc.st))f.setAttribute('aria-invalid','true');else f.removeAttribute('aria-invalid');}gdDbg();}

/* ---------- Say hello: a General feedback issue with the session report, built by rvFormUrl ---------- */
function gdHelloData(note){const G=STR.rv.gd,g=gd(),n=gdN(),cls=typeof DEV!=='undefined'?DEV.cls:'';
  const rep=[G.rCh(g.done.length,n),G.rTime(Math.max(1,Math.round((g.ms||0)/60e3))),G.rDev(G.devW[cls]||cls||'?'),G.rApp(APP.v)].join('\n');
  return {kind:'other',title:G.rTitle,where:G.rWhere,note:rep+(String(note||'').trim()?'\n\n'+String(note).trim():'')};}
const gdHelloUrl=note=>rvFormUrl('',0,gdHelloData(note));

/* ---------- ? help sheet (a dialog: Esc or Close returns focus to ?; on phones a bottom sheet with a grip) ---------- */
function rvHelpBtn(){const H=STR.rv.help;return `<button type="button" class="btn rv-helpb" id="rvHelpBtn" data-rv="help" aria-haspopup="dialog" title="${esc(H.btnL)}"><span aria-hidden="true">?</span><span class="sr">${esc(H.btnL)}</span></button>`;}
const rvTellData=()=>{const H=STR.rv.help,nm=ROUTE.name;return {kind:'other',title:H.tellTitle(H.names[nm]||nm),where:H.tellWhere('#'+hashOf(ROUTE),APP.v),note:''};};
function rvHelpHtml(){const H=STR.rv.help,G=STR.rv.gd,C=STR.rv.guide,g=gd(),nm=ROUTE.name;
  const tell=rvFormUrl('',0,rvTellData());
  return `<div class="grip" aria-hidden="true"><span></span></div><div class="row rv-hshd"><h2 id="rvHelpT" tabindex="-1">${esc(H.t)}</h2><span class="sp"></span>${editBtn('screen','help','src/js/19-review.js + content/strings.js (STR.rv.help)')}<button type="button" class="btn" data-rv="helpx">${esc(H.close)}</button></div>
    <h3 class="rv-h">${esc(H.screenT)}</h3><p class="sm">${esc(H.screen[nm]||H.screen.review)}</p>
    <h3 class="rv-h">${esc(H.glossT)}</h3><dl class="rv-gl">${H.gloss.map(([k,d])=>`<dt>${esc(k)}</dt><dd class="sm">${esc(d)}</dd>`).join('')}</dl>
    <h3 class="rv-h">${esc(H.chT)}</h3><ol class="gd-chl">${C.map((c,k)=>`<li><a href="#guide=${k+1}" data-rv="helpgo"><span>${esc(c.h)}</span>${g.done.includes(k+1)?` <span class="xs good">✓ ${esc(G.chDone)}</span>`:''}</a></li>`).join('')}</ol>
    <h3 class="rv-h">${esc(H.stuckT)}</h3><ul class="sm rv-stk">${H.stuck.map(t=>`<li>${esc(t)}</li>`).join('')}</ul>
    <p class="xs mut">${esc(H.tellLead)}</p><p><a class="btn" id="rvTell" href="${esc(tell)}" target="_blank" rel="noopener">${esc(H.tell)}<span class="sr"> ${esc(STR.rv.newTab)}</span></a></p>${rvCopyBtn('tell')}`;}
function rvHelpOpen(from){let d=$('#rvhelp');
  if(!d){d=document.createElement('dialog');d.id='rvhelp';d.className='rv-hsheet';d.setAttribute('aria-labelledby','rvHelpT');document.body.appendChild(d);
    d.addEventListener('close',()=>{const b=RV._helpFrom;RV._helpFrom=null;if(b&&b.isConnected)b.focus({preventScroll:true});else{const q=$('#rvHelpBtn');if(q)q.focus({preventScroll:true});}});
    d.addEventListener('click',e=>{if(e.target===d){const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close();}});}   // a tap on the backdrop closes it
  RV._helpFrom=from||document.activeElement;d.innerHTML=rvHelpHtml();if(!d.open)d.showModal();const h=$('#rvHelpT');if(h)h.focus();dlog('guide','help',ROUTE.name);}

/* ---------- debug (?debug=guide) ---------- */
function gdDbg(){if(typeof state==='undefined'||!state.review)return;const g=gd(),p=g.p,h=rvMine().find(x=>x.hello),u=RV.uc;
  DBG.guide=`guide ch ${g.ch||'—'} · done ${g.done.join(',')||'—'}${g.paused?' · paused':''}${g.skipped?' · skipped':''}${g.doing?' · doing '+g.doing:''} · ${Math.round((g.ms||0)/60e3)} min · practice ${p.verdict||'-'}${p.note?' +note':''}${p.revealed?' revealed':''} · user ${u?u.st+' http '+(u.http||'—'):'—'}${state.review.login?' ('+state.review.login+')':''} · hello ${h?'#'+h.n:g.hello?'opened':'—'}`;
  if(typeof dbgPaint==='function')dbgPaint();}
function gdDebugHtml(){const g=gd(),n=gdN();
  return `<section class="card rv-dbg"><h2>${esc(STR.rv.gd.dbgT)}</h2><div class="slog" tabindex="0">${esc(JSON.stringify({...g,p:{...g.p,note:g.p.note?g.p.note.length+' chars':''}},null,1))}</div>
    ${window.RV_LAST_URL?`<p class="sm">${esc(STR.rv.gd.dbgLink)} <a href="${esc(window.RV_LAST_URL)}" target="_blank" rel="noopener">${esc(decodeURIComponent(String(window.RV_LAST_URL).split('?')[1]||'').slice(0,240))}</a></p>`:''}
    <div class="row"><button type="button" class="btn" data-gd="dreset">${esc(STR.rv.gd.dbgReset)}</button><label class="sm">${esc(STR.rv.gd.dbgJump)} <select id="gdJump">${Array.from({length:n},(_,k)=>`<option value="${k+1}"${k+1===ROUTE.ch?' selected':''}>${k+1}</option>`).join('')}</select></label></div></section>`;}

/* ---------- guide events ---------- */
document.addEventListener('click',e=>{const b=e.target.closest('[data-gd]');if(!b)return;const act=b.dataset.gd,g=gd(),n=gdN(),i=ROUTE.name==='guide'?ROUTE.ch||g.ch||1:g.ch||1;
  if(act==='prev'){go({name:'guide',ch:Math.max(1,i-1)},{replace:true});return;}
  if(act==='next'){gdMark(i);gdSave();go({name:'guide',ch:Math.min(n,i+1)},{replace:true});return;}
  if(act==='finish'){gdMark(i);g.doing=0;g.paused=false;gdSave();toast(STR.rv.gd.allDone);go({name:'review'});return;}
  if(act==='do'){const D=GUIDE_DO[STR.rv.guide[i-1].id];if(!D)return;g.doing=i;gdSave();RV._gdScr=null;go(gdGoOf(D));return;}
  if(act==='sdone'){const k=g.doing||i;gdMark(k);g.doing=0;gdSave();go({name:'guide',ch:Math.min(n,k+1)});return;}
  if(act==='pause'){g.paused=true;g.doing=0;gdSave();toast(STR.rv.gd.pausedToast);go({name:'review'});return;}
  if(act==='skip'){g.skipped=Date.now();g.doing=0;gdSave();toast(STR.rv.gd.skippedToast);go({name:'review'});return;}
  if(act==='start'){return;}   // a plain link to #guide=n (the guide screen sets the place)
  if(act==='hide'){g.dismissed=Date.now();gdSave();render();const t=$('#rvHelpBtn');if(t)t.focus({preventScroll:true});return;}   // the line is gone after: focus stays in the header (G-A11y)
  if(act==='reveal'){g.p.revealed=!g.p.revealed;g.p.t=Date.now();gdSave();render();return;}
  if(act==='user'){const f=$('#gdUser');rvUserCheck(f?f.value:'');return;}
  if(act==='hello'){const f=$('#gdHelloNote');b.href=gdHelloUrl(f?f.value:'');g.hello=Date.now();gdSave();toast(STR.rv.gd.helloSent);const m=$('#gdHelloMsg');if(m&&!m.classList.contains('good'))m.textContent=STR.rv.gd.helloSent;dlog('guide','hello');
    if(FLAGS.test){window.RV_LAST_URL=b.getAttribute('href');if(FLAGS.fixture)e.preventDefault();const d=document.querySelector('#view .rv-dbg');if(d)d.outerHTML=gdDebugHtml();}return;}   // the demo never leaves the app (layout-check reads the URL)
  if(act==='dreset'){state.review.guide=gdNew();gdSave();go({name:'guide',ch:1},{replace:true});render();return;}
});
document.addEventListener('click',e=>{const a=e.target.closest('a[data-rv="helpgo"]');if(!a)return;const d=$('#rvhelp');RV._helpFrom=null;if(d&&d.open)d.close();});   // a chapter link in the sheet: close it, then go
document.addEventListener('keydown',e=>{if(e.key==='Enter'&&e.target&&e.target.id==='gdUser'){e.preventDefault();rvUserCheck(e.target.value);}});
document.addEventListener('input',e=>{if(e.target&&e.target.id==='gdUser')RV.gdUser=e.target.value;});   // a repaint keeps what she typed (G-Eng)
document.addEventListener('input',e=>{if(e.target&&e.target.id==='gdHelloNote'){RV.gdNote=e.target.value;const a=$('#gdHello');if(a)a.href=gdHelloUrl(RV.gdNote);}});
document.addEventListener('change',e=>{if(e.target&&e.target.id==='gdJump')go({name:'guide',ch:+e.target.value},{replace:true});});
