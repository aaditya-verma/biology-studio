/* Biology Studio — class packs (CPA): a teacher picks items, arranges them and shares ONE link that holds the pack; students open it.
   Owner doc: docs/pack-spec.md (format, limits, what is dropped, what is never stored) · layouts: build/design-plan.md §2.
   Screens: #packs (My packs · find · arrange · share) and #pack=<code> (pack home · guide · steps); items open in the app's own card, viewer and player with a pack bar.
   A link is untrusted: pkRead takes known keys one by one, pkResolve checks every id against the app's lists, every text goes through esc().
   Student data: PKS (this device only) — never in `state`, a backup, a request, a log or the debug overlay.
   Debug: ?debug=packs. Demo: ?test=1&fixture=pack (sample packs) and &fixture=pack-bad. EDIT: limits in CONFIG.packs, words in STR.pk. */
'use strict';
const PK={res:{},cur:null,q:'',type:'',ch:'',look:null,open:null,form:'',del:'',say:'',cards:null,cardsP:null,eps:null,epsP:null,qr:null,seeded:null,why:'',drag:null,err:''};
const pkLive=()=>CONFIG.packs.live||FLAGS.test;

/* ---------- format: one strict reader, one writer (pure; appTests) ---------- */
/* control + text-direction characters go; joiners (ZWJ/ZWNJ) stay — Hindi and emoji need them; a lone surrogate would break the UTF-8 */
const PK_CTRL=/[\u0000-\u0009\u000b-\u001f\u007f-\u009f\u00ad\u061c\u200b\u200e\u200f\u2028\u2029\u202a-\u202e\u2060-\u206f\ufeff\ufff9-\uffff]/g, PK_SUR=/[\ud800-\udbff][\udc00-\udfff]|[\ud800-\udfff]/g;   // no lookbehind: an older Safari would not load the file at all
const pkClean=(s,lines)=>typeof s!=='string'?'':(lines?s.replace(/\r\n?/g,"\n").replace(/\t/g," "):s.replace(/[\r\n\t]+/g,' ')).replace(PK_CTRL,'').replace(PK_SUR,m=>m.length===2?m:'').replace(/\n{3,}/g,'\n\n').trim();
const pkLen=s=>[...s].length;
/* https only, a real host, no user name or password; '|' is written %7C because it splits address and label */
function pkUrl(s){if(typeof s!=='string'||s.length>CONFIG.packs.url*2)return null;let u;try{u=new URL(s.trim());}catch(_){return null;}
  if(u.protocol!=='https:'||!u.hostname.includes('.')||u.username||u.password)return null;const h=u.href.replace(/\|/g,'%7C');return h.length<=CONFIG.packs.url?{url:h,host:u.host}:null;}
function pkDate(s){const m=typeof s==='string'&&/^(\d{4})-(\d\d)-(\d\d)$/.exec(s);if(!m)return null;const d=new Date(+m[1],+m[2]-1,+m[3]);
  return d.getFullYear()===+m[1]&&d.getMonth()===+m[2]-1&&d.getDate()===+m[3]?s:null;}
/* 'c:E05.02.01' → {k:'c',id,s:canonical} or null */
function pkItem(s){if(typeof s!=='string')return null;let m;
  if(s==='h')return {k:'h',s};
  if((m=/^c:(E\d\d\.\d\d\.\d\d)$/.exec(s)))return {k:'c',id:m[1],s};
  if((m=/^s:(sc-E\d\d\.\d\d\.\d\d)(?:@(\d{1,3}(?:\.\d)?))?$/.exec(s))){const o={k:'s',id:m[1],s};if(m[2]!=null)o.day=+m[2];return o;}
  if((m=/^v:(S\d{1,2}E\d\d)\.([a-z]{1,12})$/.exec(s)))return {k:'v',ep:m[1],cut:m[2],s};
  if(s.startsWith('l:')){const i=s.indexOf('|'),u=pkUrl(i<0?s.slice(2):s.slice(2,i)),lb=i<0?'':pkClean(s.slice(i+1));if(!u||pkLen(lb)>CONFIG.packs.label)return null;return {k:'l',url:u.url,host:u.host,label:lb,s:'l:'+u.url+(lb?'|'+lb:'')};}
  if(s.startsWith('m:')){const t=pkClean(s.slice(2),true);return t&&pkLen(t)<=CONFIG.packs.mid?{k:'m',text:t,s:'m:'+t}:null;}
  return null;}
const pkB64=s=>{const b=new TextEncoder().encode(s);let o='';for(let i=0;i<b.length;i+=8192)o+=String.fromCharCode(...b.subarray(i,i+8192));return btoa(o).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');};
function pkUnB64(s){if(s.length%4===1)throw new Error('base64');const o=atob(s.replace(/-/g,'+').replace(/_/g,'/'));return new TextDecoder('utf-8',{fatal:true}).decode(Uint8Array.from(o,c=>c.charCodeAt(0)));}
const pkOwn=(o,k)=>o&&typeof o==='object'&&!Array.isArray(o)&&Object.prototype.hasOwnProperty.call(o,k)?o[k]:undefined;
/* a list of item strings → valid items within the limits; drop = how many were left out */
function pkItems(a){const C=CONFIG.packs,out=[],seen=new Set();let links=0,drop=0;
  for(const x of a){const it=out.length<C.items?pkItem(x):null,key=it&&(it.k==='c'||it.k==='s'||it.k==='v'?it.k+(it.id||it.ep+it.cut):it.s);
    if(!it||seen.has(key)||(it.k==='l'&&links>=C.links)){drop++;continue;}seen.add(key);if(it.k==='l')links++;out.push(it);}
  return {out,drop};}
function pkQs(a){const out=[];let drop=0;for(const x of a){if(typeof x==='string'&&/^E\d\d\.\d\d\.\d\d#q\d{1,2}$/.test(x)&&!out.includes(x)&&out.length<CONFIG.packs.questions)out.push(x);else drop++;}return {out,drop};}
/* code → {ok, pack, drop} or {ok:false, why:'empty'|'long'|'version'|'newer'|'code'|'text'|'json'|'shape'|'none'}. Never throws. */
function pkRead(code){const C=CONFIG.packs,bad=why=>({ok:false,why});
  if(typeof code!=='string'||!code)return bad('empty');if(code.length>C.readMax)return bad('long');
  const m=/^(\d{1,3})\.([A-Za-z0-9_-]+)$/.exec(code);if(!m)return bad(/^\d{1,3}\./.test(code)?'code':'version');if(m[1]!==String(C.format))return bad(+m[1]>C.format?'newer':'version');
  let j;try{j=pkUnB64(m[2]);}catch(e){return bad(e instanceof TypeError?'text':'code');}
  try{j=JSON.parse(j);}catch(_){return bad('json');}
  if(!j||typeof j!=='object'||Array.isArray(j)||!Array.isArray(pkOwn(j,'i')))return bad('shape');
  let drop=0;const txt=(v,max,lines)=>{if(v===undefined)return '';const s=pkClean(v,lines);if(typeof v!=='string'||pkLen(s)>max){drop++;return '';}return s;};
  const it=pkItems(j.i.slice(0,C.scan)),h=pkOwn(j,'h'),hq=pkOwn(h,'q'),q=pkQs(Array.isArray(hq)?hq.slice(0,C.scan):[]),o=pkOwn(j,'o'),flag=(k,d)=>{const v=pkOwn(o,k);return v===undefined?d:v===1||v===true;};
  drop+=it.drop+q.drop+Math.max(0,j.i.length-C.scan);let items=it.out;
  if(!q.out.length&&items.some(x=>x.k==='h')){items=items.filter(x=>x.k!=='h');drop++;}
  if(!items.some(x=>x.k==='h')&&q.out.length){drop+=q.out.length;q.out=[];}
  const hd=pkOwn(h,'d'),due=hd===undefined?null:pkDate(hd);if(hd!==undefined&&!due)drop++;
  const pack={title:txt(pkOwn(j,'t'),C.title),note:txt(pkOwn(j,'n'),C.note,true),items,q:q.out,due,o:{g:flag('g',true),a:flag('a',false),r:flag('r',true)}};
  return items.length?{ok:true,pack,drop}:{ok:false,why:'none',drop};}
/* pack (or a saved draft: items as strings) → code. The only writer. */
function pkWrite(p){const j={},t=pkClean(p.title),n=pkClean(p.note,true),i=pkItems((p.items||[]).map(x=>typeof x==='string'?x:x.s)).out,q=i.some(x=>x.k==='h')?pkQs(p.q||[]).out:[];
  if(t)j.t=t;if(n)j.n=n;j.i=i.filter(x=>x.k!=='h'||q.length).map(x=>x.s);if(q.length)j.h={q};const d=pkDate(p.due);if(d)j.h=Object.assign(j.h||{},{d});
  const o=p.o||{};j.o={g:o.g===false?0:1,a:o.a?1:0,r:o.r===false?0:1};return CONFIG.packs.format+'.'+pkB64(JSON.stringify(j));}
const pkLink=code=>CONFIG.packs.base+(FLAGS.test?'?test=1':'')+'#pack='+code;
/* a short name for a code (FNV-1a), used in item addresses: #card=…&pk=<key>.<n> */
function pkKey(code){let h=0x811c9dc5;for(let i=0;i<code.length;i++){h^=code.charCodeAt(i);h=Math.imul(h,0x01000193)>>>0;}return h.toString(36);}
/* a pack link never reaches a log, the overlay or the saved route */
const pkRedact=h=>{const s=String(h??''),q=new URLSearchParams(s.replace(/^#/,''));if(!q.has('pack'))return s;   // read as the router reads it, so %70ack= is caught too
  return (s[0]==='#'?'#':'')+'pack=…'+(q.get('v')==='guide'?'&v=guide':'')+(/^\d{1,2}$/.test(q.get('at')||'')?'&at='+q.get('at'):'');};

/* ---------- lists the ids are checked against ---------- */
const pkShown=id=>{const m=LN.idx&&LN.idx.cards.find(c=>c.id===id);return m&&CONFIG.learn.show.includes(m.status)?m:null;};   // reviewed only, in testing mode too
function pkEps(){if(PK.eps)return Promise.resolve(PK.eps);if(!PK.epsP)PK.epsP=Promise.all(CONFIG.player.eps.map(ep=>plIndex(ep).then(async ix=>{const cuts=plCuts(ix),dur={};
    await Promise.all(cuts.map(c=>plFile(ep,c).then(f=>{dur[c]=+f.duration||0;},()=>{})));return {ep,title:ix.title||ep,ch:CONFIG.player.chapter[ep]||'',cuts,dur};}))).then(a=>(PK.eps=a)).catch(e=>{PK.epsP=null;throw e;});return PK.epsP;}
async function pkScenes(){if(!SC.idx)await scIndexLoad();if(!SC.idx){SC.idxP=null;throw new Error('scenes');}return SC.idx.scenes;}
async function pkCards(){if(!LN.idx)await lnLoad();return LN.idx.cards;}
/* every shareable card, read once for the maker (search by objective, its questions); a card that fails to load stays pickable without them */
function pkCardFiles(){if(!PK.cardsP)PK.cardsP=pkCards().then(L=>Promise.all(L.filter(c=>pkShown(c.id)).map(c=>cdCard(c.id).then(x=>[c.id,x],()=>null)))).then(a=>(PK.cards=Object.fromEntries(a.filter(Boolean)))).catch(e=>{PK.cardsP=null;throw e;});return PK.cardsP;}
/* pack → rows a student can open. A list that can't be loaded throws (never counted as a missing item). */
async function pkResolve(p){const has=k=>p.items.some(x=>x.k===k),qc=[...new Set(p.q.map(q=>q.split('#')[0]))];
  const [,sc,eps]=await Promise.all([has('c')||qc.length?pkCards():null,has('s')?pkScenes():null,has('v')?pkEps():null]);
  const cards={};await Promise.all(qc.filter(pkShown).map(id=>cdCard(id).then(c=>{cards[id]=c;})));
  const q=p.q.filter(x=>{const [id,qi]=x.split('#');return cards[id]&&cards[id].checks.some(k=>k.id===qi);}),rows=[];
  p.items.forEach((x,i)=>{const r=pkRow(x,{sc,eps,q});if(r)rows.push({...r,n:i+1});});
  return {rows,q,gone:p.items.length-rows.length+(p.q.length-q.length),min:pkMin(rows),cards};}
/* one item → what a row shows; null = not in the app's lists */
function pkRow(x,L){const T=STR.pk,M=CONFIG.packs.min;
  if(x.k==='c'){const m=pkShown(x.id);return m?{x,icon:'cards',title:m.title,sub:T.kind.c,min:M.card}:null;}
  if(x.k==='s'){const s=L.sc&&L.sc.find(q=>q.id===x.id);if(!s)return null;const ok=x.day!=null&&x.day>=s.days[0]&&x.day<=s.days[1];return {x:ok?x:{...x,day:undefined},icon:'scene',title:s.title,sub:T.kind.s+(ok?' · '+T.atDay(x.day):''),min:M.scene,days:s.days};}
  if(x.k==='v'){const e=L.eps&&L.eps.find(q=>q.ep===x.ep);return e&&e.cuts.includes(x.cut)?{x,icon:'play',title:e.title,sub:T.kind.v+' · '+T.cuts[x.cut],min:(e.dur[x.cut]||M.video*60)/60}:null;}
  if(x.k==='l')return {x,icon:'link',title:x.label||x.host,sub:T.kind.l+' · '+x.host,min:0};
  if(x.k==='m')return {x,icon:'note',title:x.text,sub:T.kind.m,min:0};
  if(x.k==='h')return L.q.length?{x,icon:'quiz',title:T.hwN(L.q.length),sub:T.hwSub,min:CONFIG.packs.homework?L.q.length*M.questionS/60:0}:null;   // no time for what does not open yet (CPB)
  return null;}
const pkMin=rows=>Math.max(1,Math.round(rows.reduce((n,r)=>n+r.min,0)));
const pkDue=d=>{const [y,m,k]=d.split('-').map(Number);return new Date(y,m-1,k).toLocaleDateString('en-GB',{weekday:'short',day:'numeric',month:'short'});};
const pkPast=d=>!!d&&stLocalDate()>d;

/* ---------- PKS: what a student's device remembers (localStorage; sessionStorage after the due date or in testing mode; memory if both are blocked) ---------- */
const PKS={mem:{},
  box(late){return FLAGS.test||late?'sessionStorage':'localStorage';},
  read(b){try{const j=JSON.parse(window[b].getItem(CONFIG.keys.pack)),o={};if(j&&typeof j==='object')for(const k of Object.keys(j)){const e=j[k];
      if(/^[a-z0-9]{1,8}$/.test(k)&&e&&typeof e.c==='string'&&pkKey(e.c)===k&&Array.isArray(e.s)){o[k]={c:e.c,s:e.s.filter(n=>Number.isInteger(n)&&n>0&&n<=CONFIG.packs.items),t:+e.t||0,d:pkDate(e.d)};const h=b==='localStorage'&&hwClean(e.h);if(h)o[k].h=h;if(+e.z>0)o[k].z=+e.z;}}return o;}catch(_){return {};}},
  /* homework answers (h) go to this device's own store only, before the due date: never to sessionStorage (a late pack, testing mode) */
  write(b,o){try{if(b!=='localStorage')o=Object.fromEntries(Object.entries(o).map(([k,{h,...e}])=>[k,e]));if(Object.keys(o).length)window[b].setItem(CONFIG.keys.pack,JSON.stringify(o));else window[b].removeItem(CONFIG.keys.pack);return true;}catch(_){return false;}},
  /* past the due date or too old: gone from this device */
  tidy(){if(FLAGS.test)return;const o=this.read('localStorage'),n=Object.keys(o).length,old=Date.now()-CONFIG.packs.keepDays*864e5;for(const k of Object.keys(o))if(pkPast(o[k].d)||o[k].t<old)delete o[k];
    Object.keys(o).sort((a,b)=>o[b].t-o[a].t).slice(CONFIG.packs.keep).forEach(k=>delete o[k]);if(Object.keys(o).length!==n)this.write('localStorage',o);},
  get(k){return this.mem[k]||this.read('sessionStorage')[k]||(FLAGS.test?null:this.read('localStorage')[k])||null;},
  /* the homework part (h = answers, z = when it was sent) belongs to the store, not to this tab: only hwSave writes it (own), so a second tab never brings sent answers back or wipes new ones */
  hw(k,c){const e=FLAGS.test?null:this.read('localStorage')[k];return e&&e.c===c?e:null;},
  put(k,e,own){const late=pkPast(e.d),b=this.box(late),o=this.read(b),l=b==='localStorage'&&o[k]&&o[k].c===e.c?o[k]:null;if(!own){const {h,z,...r}=e;e=r;if(l&&l.h)e.h=l.h;if(l&&l.z)e.z=l.z;}if(l)e.s=[...new Set(l.s.concat(e.s))];
    this.mem[k]=e;o[k]=e;this.ok=this.write(b,o);if(late&&!FLAGS.test){const l=this.read('localStorage');if(l[k]){delete l[k];this.write('localStorage',l);}}},   // past its date: this tab only
  open(code,due){const k=pkKey(code);let e=this.get(k);if(!e||e.c!==code){delete PK.res[k];e={c:code,s:[],d:due};}   // two codes with one key (a crafted link): the newer one replaces the older
    e.t=Date.now();e.d=due;this.put(k,e);return k;},
  mark(k,n){const e=this.get(k);if(!e||e.s.includes(n))return;e.s=e.s.concat(n);e.t=Date.now();this.put(k,e);}};

/* ---------- the pack a page belongs to (05-router.js calls pkEnter on every route change, before the page is drawn) ---------- */
const pkMatch=(r,x)=>!!x&&((r.name==='card'&&x.k==='c'&&x.id===r.id)||(r.name==='scene'&&x.k==='s'&&x.id===r.id)||(r.name==='ep'&&x.k==='v'&&x.ep===r.id));
const pkParsePk=v=>{const m=/^([a-z0-9]{1,8})\.(\d{1,2})$/.exec(v||'');return m?{key:m[1],n:+m[2]}:null;};
function pkEnter(r,was){let c=null;PK.say='';
  PK.back=was&&was.name===r.name?r.name==='pack'&&was.v==='guide'&&!r.v?'guide':r.name==='packs'&&was.view==='share'&&r.view!=='share'?'share':'':'';   // closing the guide or Share: the focus goes back to its button

  if(pkLive()&&r.name==='pack'){const d=pkRead(r.code);PK.why=d.ok?'':d.why;if(d.ok){c={key:PKS.open(r.code,d.pack.due),code:r.code,pack:d.pack,drop:d.drop,n:r.at&&'lmh'.includes((d.pack.items[r.at-1]||{k:'-'}).k)?r.at:0};}PK.bad=d.ok?null:d;}
  else if(pkLive()&&r.pk){const a=pkParsePk(r.pk),e=a&&PKS.get(a.key),d=e&&pkRead(e.c);if(d&&d.ok&&pkMatch(r,d.pack.items[a.n-1]))c={key:a.key,code:e.c,pack:d.pack,drop:d.drop,n:a.n};else r.pk=null;}
  PK.cur=c;if(c&&c.n)PKS.mark(c.key,c.n);if(c)pkReady(c);
  const h=document.documentElement;h.classList.toggle('pk-on',!!(c&&c.n));h.classList.toggle('pk-lock',pkLocked());h.classList.toggle('pk-full',r.name==='packs'||r.name==='pack');
  pkDbg();}
const pkLocked=()=>!!(PK.cur&&!PK.cur.pack.o.r);
/* the resolved rows of a pack, once: {rows, q, gone, min} · {err} when a list did not load */
function pkReady(c){const R=PK.res[c.key];if(R&&!R.err)return R;if(R&&R.p)return R;const o=PK.res[c.key]={p:null};
  o.p=pkResolve(c.pack).then(x=>{PK.res[c.key]=x;},e=>{PK.res[c.key]={err:e.message||'load'};if(c.n)toast(STR.pk.loadP);}).then(()=>{pkDbg();if(PK.cur&&PK.cur.key===c.key){if(ROUTE.name==='pack')render();else syncShell();}});return o;}
function pkRetry(){const c=PK.cur;if(!c)return;delete PK.res[c.key];SC.idxP=SC.idx?SC.idxP:null;SC.err=SC.idx?SC.err:null;pkReady(c);render();}
const pkHome=c=>'pack='+c.code;
function pkHash(c,row){const x=row.x,pk='&pk='+c.key+'.'+row.n;
  return x.k==='c'?'card='+x.id+pk:x.k==='s'?'scene='+x.id+(x.day!=null?'&day='+x.day:'')+pk:x.k==='v'?'ep='+x.ep+'&cut='+x.cut+pk:pkHome(c)+'&at='+row.n;}
/* Next: the address is replaced, so Back always returns to the pack; a hashchange is sent because the viewer and player clean up on it */
function pkSwap(h){history.replaceState(history.state,'','#'+h);dispatchEvent(new HashChangeEvent('hashchange'));}
function pkToHome(){const c=PK.cur;if(!c)return;const was=(HIST.pos[HIST.n-1]||{}).raw||'';if(HIST.n>1&&(was+'&').startsWith(pkHome(c)+'&'))goBack();else pkSwap(pkHome(c));}
/* exploring off: only this pack's own addresses may open (go(), links, search) */
function pkAllows(h){if(!pkLocked())return true;const r=parseHash('#'+String(h).replace(/^#/,'')),c=PK.cur;return r.name==='pack'?r.code===c.code:!!(r.pk&&(pkParsePk(r.pk)||{}).key===c.key);}
function pkBlock(){toast(STR.pk.locked);}
/* the pack bar, in the top bar's place for the trail (06-shell.js syncShell), so it covers nothing */
function pkBar(){const c=PK.cur;if(!c||!c.n)return '';const T=STR.pk,R=PK.res[c.key]||{},i=R.rows?R.rows.findIndex(r=>r.n===c.n):-1,m=R.rows?R.rows.length:0,last=i>=0&&i===m-1;
  return `<div class="pk-bar" role="group" aria-label="${esc(T.bar)}"><button type="button" class="pk-bb" data-pk="home" aria-label="${esc(T.backTo)}">${icon('back',18)}<span>${esc(T.packW)}</span></button>
    <b class="pk-n">${i<0?'…':esc(T.nOf(i+1,m))}</b>${R.err?`<button type="button" class="pk-bb pk-next" data-pk="retry">${esc(T.retry)}</button></div>`:`<button type="button" class="pk-bb pk-next" data-pk="next"${i<0?' disabled':''} aria-label="${esc(last?T.finish:T.nextL(R.rows&&R.rows[i+1]?R.rows[i+1].title:''))}"><span>${esc(last?T.done:T.next)}</span>${icon(last?'check':'fwd',18)}</button></div>`}`;}   // a div: the shell hides extra spans of the trail
function pkNext(){const c=PK.cur,R=c&&PK.res[c.key];if(!R||!R.rows)return;const i=R.rows.findIndex(r=>r.n===c.n),n=R.rows[i+1];if(n)pkSwap(pkHash(c,n));else pkToHome();}

/* ---------- student: pack home · guide · step pages ---------- */
SCREENS.pack=function(v){const T=STR.pk,c=PK.cur;ROUTE.crumbs=[{label:T.crumb}];window.PK_READY='';
  const page=(t,p,b='')=>{v.innerHTML=`<section class="card pk-msg"><p class="sm mut">${esc(T.made)}</p><h1>${esc(t)}</h1><p>${esc(p)}</p><div class="row">${b}</div></section>`;window.PK_READY=ROUTE.raw;};
  if(!c){const w=PK.why==='newer'?'newer':PK.why==='none'?'none':'broken';page(T.bad[w].t,T.bad[w].p,`<button type="button" class="btn pri" data-go="${CONFIG.home}">${esc(T.openApp)}</button>`);return;}
  const R=PK.res[c.key]||{};
  if(R.err){page(T.loadT,T.loadP,`<button type="button" class="btn pri" data-pk="retry">${esc(T.retry)}</button>`);return;}
  if(!R.rows){v.innerHTML=`<p class="mut" role="status">${esc(T.loading)}</p>`;return;}
  if(!R.rows.length){page(T.bad.none.t,T.bad.none.p,pkLocked()?'':`<button type="button" class="btn pri" data-go="${CONFIG.home}">${esc(T.openApp)}</button>`);return;}
  if(ROUTE.at){const r=R.rows.find(x=>x.n===ROUTE.at);if(r&&['l','m','h'].includes(r.x.k)){if(pkStep(v,c,R,r)!==false)window.PK_READY=ROUTE.raw;return;}}
  const g=ROUTE.v==='guide'&&c.pack.o.g,side=g&&DEV.cls==='dev-d',sheet=g&&DEV.cls==='dev-tl';
  if(g&&!side&&!sheet)v.innerHTML=`<div class="pk-guidep"><button type="button" class="btn ghost pk-back" data-pk="home">${icon('back',18)} ${esc(T.backTo)}</button>${pkGuide(c,R,'h1')}</div>`;
  else{v.innerHTML=pkHomeHtml(c,R,side)+(sheet?`<dialog class="pk-dlg" id="pkGd" aria-labelledby="pkGT"><div class="pk-dsc" data-cue>${pkGuide(c,R,'h2')}</div><div class="row pk-dft"><span class="sp"></span><button type="button" class="btn" data-pk="home">${esc(STR.close)}</button></div></dialog>`:'');
    if(sheet)pkDialog('#pkGd',pkToHome);}
  window.PK_READY=ROUTE.raw;};
function pkDialog(s,leave){const d=$(s);if(!d)return;d.addEventListener('cancel',e=>{e.preventDefault();leave();});d.addEventListener('click',e=>{if(e.target!==d)return;const b=d.getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)leave();});d.showModal();cueSoon();}
function pkHomeHtml(c,R,side){const T=STR.pk,p=c.pack,e=PKS.get(c.key)||{s:[]},did=R.rows.filter(r=>e.s.includes(r.n)).length,next=pkNextRow(c,R),gone=c.drop+R.gone;
  const start=`<p class="xs mut">${esc(PKS.box(pkPast(p.due))==='localStorage'&&PKS.ok!==false?T.stays:T.staysTab)}</p><div class="pk-start"><div class="pk-go">${p.o.g?`<button type="button" class="btn" data-pk="guide" data-fk="pk-guide"${PK.back==='guide'?' data-focus-first':''}${side?' aria-expanded="true"':''}>${esc(T.guide)}</button>`:''}<button type="button" class="btn pri pk-big" data-pk="start" data-fk="pk-start">${icon('play',20)} ${esc(!did?T.start:next?T.goOn:T.again)}</button></div></div>`;
  return `<div class="pk-home${side?' has-guide':''}">
    <div class="pk-lead"><p class="sm mut">${esc(T.made)}</p><h1>${esc(p.title||T.untitled)}</h1>
      ${p.note?`<section class="card pk-note"><p class="pk-text">${esc(p.note)}</p><p class="sm mut">${esc(T.noteFrom)}</p></section>`:''}
      <div class="row pk-meta"><p><b>${esc(T.about(R.min))}</b>${p.due?` · ${esc((pkPast(p.due)?T.wasDue:T.due)(pkDue(p.due),CONFIG.packs.homework?p.q.length:0))}`:''}${did?` · ${esc(T.opened(did,R.rows.length))}`:''}</p></div>
      ${gone?`<p class="sm pk-gone" role="status">${esc(T.gone(gone))}</p>`:''}${start}</div>
    <div class="pk-list"><h2 class="sr">${esc(T.inPack)}</h2><ol class="pk-rows">${R.rows.map(r=>`<li>${pkStuRow(r,e.s.includes(r.n),r.x.k==='h'?hwSo(c,R):null)}</li>`).join('')}</ol>
      ${p.o.r?`<p class="pk-expl"><button type="button" class="btn sm" data-go="${CONFIG.home}">${esc(T.explore)}</button></p>`:''}${editBtn('screen','pack','src/js/27-packs.js + content/strings.js (STR.pk)')}</div>
    ${side?`<aside class="card pk-side" aria-label="${esc(T.guideT)}">${pkGuide(c,R,'h2')}<button type="button" class="btn" data-pk="home">${esc(T.hideGuide)}</button></aside>`:''}</div>`;}
/* where Continue goes: the first item not opened yet, or homework that is not finished */
const pkHwHalf=c=>{const w=hwSo(c,PK.res[c.key]);return !!w&&w.n<w.m;};
function pkNextRow(c,R){const s=(PKS.get(c.key)||{s:[]}).s;return R.rows.find(r=>!s.includes(r.n)||r.x.k==='h'&&pkHwHalf(c));}
const pkStuRow=(r,on,hw)=>`<button type="button" class="pk-row" data-pk="item" data-n="${r.n}"><span class="pk-ic">${icon(r.icon,24)}</span><span class="pk-tx"><b class="${r.x.k==='m'?'pk-clip':''}">${esc(r.title)}</b><span class="sm mut">${esc(r.sub)}${hw?' · '+esc(STR.pk.hw.so(hw.n,hw.m)):on?' · '+esc(STR.pk.seen):''}</span></span><span class="sm mut pk-min">${on&&!(hw&&hw.n<hw.m)?icon('check',20):''}${r.min?esc(STR.pk.min(Math.max(1,Math.round(r.min)))):''}</span></button>`;
function pkGuide(c,R,h){const T=STR.pk.guideW,has=k=>R.rows.some(r=>r.x.k===k),rows=[['packs',T.start]];   // only what is in this pack
  if(has('v'))rows.push(['play',R.rows.some(r=>r.x.k==='v'&&r.x.cut!=='short')?T.v:T.vShort]);if(has('c'))rows.push(['cards',T.c]);if(has('s'))rows.push(['scene',DEV.input==='in-mouse'?T.sMouse:T.s]);if(has('l'))rows.push(['link',T.l]);if(has('h'))rows.push(['quiz',T.h(R.q.length)]);
  return `<${h} id="pkGT" class="pk-ghd" tabindex="-1" autofocus>${esc(T.t)}</${h}><p class="mut">${esc(T.lead)}</p><ul class="pk-gl">${rows.map(([i,w])=>`<li><span class="pk-ic">${icon(i,24)}</span><div><${h==='h1'?'h2':'h3'}>${esc(w.t)}</${h==='h1'?'h2':'h3'}><p>${esc(w.p)}</p></div></li>`).join('')}</ul><p class="card pk-wa"><b>${esc(T.waT)}</b> ${esc(T.waP)}</p>`;}
/* a note or a web link (site name shown, one tap to confirm by leaving); the homework is 28-homework.js. false = still loading */
function pkStep(v,c,R,r){const T=STR.pk,x=r.x;if(x.k==='h')return hwDraw(v,c,R,r);
  v.innerHTML=`<section class="card pk-step"><span class="pk-ic">${icon(r.icon,24)}</span>${x.k==='m'?`<h1>${esc(T.kind.m)}</h1><p class="pk-text">${esc(x.text)}</p><p class="sm mut">${esc(T.noteFrom)}</p>`
    :x.k==='l'?`<h1>${esc(r.title)}</h1><p>${esc(T.leaveP)}</p><p class="pk-host"><b>${esc(x.host)}</b></p><p class="xs mut pk-url">${esc(x.url)}</p><p class="sm mut">${esc(T.leaveWarn)}</p><p><a class="btn pri" href="${esc(x.url)}" target="_blank" rel="noopener noreferrer" data-pk="leave">${esc(T.leaveB(x.host))}</a></p>`:''}
    <div class="row"><button type="button" class="btn" data-pk="home">${esc(T.backTo)}</button></div>${editBtn('screen','pack step','src/js/27-packs.js + content/strings.js (STR.pk)')}</section>`;return true;}

/* ---------- maker: saved drafts (state.packs, add-only; 04-storage.js calls pkFill / pkMerge) ---------- */
const pkNewSt=()=>({on:false,list:{},t:0});
/* outside data (an old save, a backup file): keep what is ours and well-formed; unknown fields of a draft stay (A1) */
function pkFill(s){const d=pkNewSt();s=s&&typeof s==='object'&&!Array.isArray(s)?s:{};const o={...d,...s,on:!!s.on,t:+s.t||0,list:{}},str=(v,n)=>typeof v==='string'?[...v].slice(0,n).join(''):'',C=CONFIG.packs;
  const L=s.list&&typeof s.list==='object'?s.list:{};for(const k of Object.keys(L)){const p=L[k];if(!/^p[a-z0-9]{1,12}$/.test(k)||!p||typeof p!=='object'||Array.isArray(p))continue;
    if(p.del){o.list[k]={id:k,del:+p.del||1,t:+p.t||0};continue;}
    o.list[k]={...p,id:k,title:str(p.title,C.title),note:str(p.note,C.note),items:pkItems(Array.isArray(p.items)?p.items:[]).out.map(x=>x.s),q:pkQs(Array.isArray(p.q)?p.q:[]).out,due:pkDate(p.due),o:{g:!(p.o&&p.o.g===false),a:!!(p.o&&p.o.a),r:!(p.o&&p.o.r===false)},msg:typeof p.msg==='string'?str(p.msg,C.msg):null,made:+p.made||0,t:+p.t||0};}
  return o;}
function pkMerge(a,b){a=pkFill(a);b=pkFill(b);const n=b.t>a.t?b:a,o={...a,...b,...n,on:a.on||b.on,t:Math.max(a.t,b.t),list:{...a.list}};for(const k of Object.keys(b.list))if(!o.list[k]||b.list[k].t>o.list[k].t)o.list[k]=b.list[k];return o;}
const pkAll=()=>Object.values(state.packs.list).filter(p=>!p.del).sort((a,b)=>b.t-a.t);
const pkGet=id=>{const p=state.packs.list[id];return p&&!p.del?p:null;};
function pkSave(p){p.t=state.packs.t=Date.now();stSave();pkDbg();}
function pkNew(o={}){let id;do id='p'+Date.now().toString(36)+Math.floor(Math.random()*1296).toString(36);while(state.packs.list[id]);const now=Date.now();
  const p=state.packs.list[id]={id,title:'',note:'',items:[],q:[],due:null,o:{g:true,a:false,r:true},msg:null,made:now,t:now,...o,id};pkSave(p);return p;}
const pkPicked=(p,s)=>{const x=pkItem(s);return p.items.findIndex(y=>{const z=pkItem(y);return z&&z.k===x.k&&(x.k==='c'||x.k==='s'?z.id===x.id:x.k==='v'?z.ep===x.ep&&z.cut===x.cut:y===s);});};
/* the homework row exists exactly while there are questions */
function pkHwSync(p){const i=p.items.indexOf('h');if(p.q.length&&i<0){if(p.items.length>=CONFIG.packs.items){p.q=[];return false;}p.items.push('h');}else if(!p.q.length&&i>=0)p.items.splice(i,1);return true;}
/* toggle a card, scene or video, or a card's questions ('q:<card id>'); returns the words to say */
function pkToggle(p,s){const T=STR.pk,C=CONFIG.packs;
  if(s.startsWith('q:')){const id=s.slice(2),had=p.q.filter(q=>q.startsWith(id+'#'));if(had.length)p.q=p.q.filter(q=>!q.startsWith(id+'#'));
    else{const all=((PK.cards&&PK.cards[id])||{checks:[]}).checks.map(q=>id+'#'+q.id),room=C.questions-p.q.length;if(!room)return T.qFull(C.questions);p.q=p.q.concat(all.slice(0,room));if(!pkHwSync(p))return T.full(C.items);pkSave(p);return all.length>room?T.qSome(room,all.length):T.added;}
    pkHwSync(p);pkSave(p);return T.removed;}
  const i=pkPicked(p,s);if(i>=0){p.items.splice(i,1);pkSave(p);return T.removed;}if(p.items.length>=C.items)return T.full(C.items);const h=p.items.indexOf('h');p.items.splice(h===p.items.length-1&&h>=0?h:p.items.length,0,s);pkSave(p);return T.added;}
const pkCtx=p=>({sc:SC.idx&&SC.idx.scenes,eps:PK.eps,q:p.q.filter(x=>{const [id,k]=x.split('#'),c=PK.cards&&PK.cards[id];return !!pkShown(id)&&(!c||c.checks.some(z=>z.id===k));})});
const pkRowsOf=p=>{const L=pkCtx(p);return p.items.map((s,i)=>({i,s,...(pkRow(pkItem(s),L)||{x:pkItem(s),gone:true,icon:'close',title:STR.pk.notHere,sub:pkItem(s).id||pkItem(s).ep||'',min:0})}));};
/* what a link would hold: items the app no longer shows are left out, so a student never meets them */
function pkOut(p){const rows=pkRowsOf(p).filter(r=>!r.gone),q=pkCtx(p).q,code=pkWrite({...p,items:rows.map(r=>r.s),q}),url=pkLink(code);return {rows,q,code,url,len:url.length,over:url.length-CONFIG.packs.maxLink,min:pkMin(rows)};}
const pkMsg=(p,O)=>p.msg!=null?p.msg:STR.pk.msg(p.title||STR.pk.untitled,{v:O.rows.filter(r=>r.x.k==='v').length,c:O.rows.filter(r=>r.x.k==='c').length,s:O.rows.filter(r=>r.x.k==='s').length,q:CONFIG.packs.homework?O.q.length:0},O.min,p.due?pkDue(p.due):'',p.o.g);

/* everything Find can show. Concepts with no card come up as "Coming" when searched for. */
function pkFindList(){const T=STR.pk,q=PK.q.trim().toLowerCase(),tk=q.split(/\s+/).filter(Boolean),chT=ch=>T.ch(+ch.slice(1)),out=[];
  const trm=id=>{const o=MAPD.byId[id];return o?o.name+' '+(o.terms||[]).map(t=>(((MAPD.M.terms||{})[t])||{}).term||'').join(' '):'';};
  if(LN.idx)for(const c of LN.idx.cards)if(pkShown(c.id)){const f=PK.cards&&PK.cards[c.id],ch=c.id.slice(0,3),h=c.title+' '+(f?f.objective.text:'')+' '+trm(c.id)+' '+c.id;
    out.push({k:'c',s:'c:'+c.id,ch,icon:'cards',title:c.title,sub:T.kind.c+' · '+chT(ch)+' · '+T.min(CONFIG.packs.min.card),hay:h,text:f?f.objective.text:''});
    if(f&&f.checks.length){const n=f.checks.length,d=f.checks.filter(x=>lnIsDrill(x)).length;out.push({k:'q',s:'q:'+c.id,ch,icon:'quiz',title:T.qRow(c.title,n),sub:T.kind.q+' · '+(d?T.in3d(d):chT(ch)),hay:h,text:f.checks.map(x=>x.prompt).join(' · ')});}}
  if(SC.idx)for(const s of SC.idx.scenes){const ch=s.id.slice(3,6);out.push({k:'s',s:'s:'+s.id,ch,icon:'scene',title:s.title,sub:T.kind.s+' · '+T.days(s.days),hay:s.title+' '+s.summary+' '+s.cards.map(trm).join(' '),text:s.summary});}
  if(PK.eps)for(const e of PK.eps)for(const c of e.cuts)out.push({k:'v',s:'v:'+e.ep+'.'+c,ch:e.ch,icon:'play',title:e.title,sub:T.kind.v+' · '+T.cuts[c]+(e.dur[c]?' · '+T.mmss(e.dur[c]):''),hay:e.title+' '+T.cuts[c],text:T.cutHelp[c]});
  if(tk.length&&MAPD.M&&LN.idx&&(!PK.type||PK.type==='c'))for(const o of MAPD.C)if(!pkShown(o.id))out.push({k:'c',soon:true,ch:o.ch,icon:'cards',title:o.name,sub:chT(o.ch)+' · '+T.notYet,hay:trm(o.id)+' '+o.id});
  const all=out.filter(r=>tk.every(t=>r.hay.toLowerCase().includes(t))),n=k=>all.filter(r=>!r.soon&&r.k===k&&(!PK.ch||r.ch===PK.ch)).length,count={c:n('c'),s:n('s'),v:n('v'),q:n('q')},chs=CONFIG.learn.groups.map(ch=>({ch,n:all.filter(r=>!r.soon&&r.ch===ch&&(!PK.type||r.k===PK.type)).length}));
  const L=all.filter(r=>(!PK.type||r.k===PK.type)&&(!PK.ch||r.ch===PK.ch)),hit=r=>tk.length&&tk.every(t=>r.title.toLowerCase().includes(t))?0:1;
  const soon=L.filter(r=>r.soon).slice(0,CONFIG.packs.soonMax);return {rows:L.filter(r=>!r.soon).map((r,i)=>[r,i]).sort((a,b)=>hit(a[0])-hit(b[0])||a[1]-b[1]).map(a=>a[0]).concat(soon),count,chs};}

/* ---------- maker screens ---------- */
SCREENS.packs=function(v){const T=STR.pk;ROUTE.crumbs=[{label:T.packsT}];window.PK_READY='';
  if(!state.packs.on){state.packs.on=true;state.packs.t=Date.now();stSave();buildShell();}   // the first visit adds Class packs to More (like #review)
  const again=()=>{if(ROUTE.name==='packs')render();},need=[];
  if(!LN.idx)need.push(pkCards());if(!SC.idx)need.push(pkScenes());if(!PK.eps)need.push(pkEps());if(!MAPD.M&&!MAPD.err)need.push(mapLoad());
  if(['pack','pack-bad'].includes(FLAGS.fixture)&&!PK.seeded)need.push(PK.seeded=cdJson(CONFIG.packs.fixture).then(j=>{PK.demo=FLAGS.fixture==='pack-bad'?j.bad:j.links;state.packs.list=pkFill({list:j.drafts}).list;}));
  if(need.length&&!PK.err){v.innerHTML=`<h1>${esc(T.packsT)}</h1><p class="mut" role="status">${esc(T.loading)}</p>`;Promise.all(need).then(again,e=>{PK.err=e.message||'load';again();});return;}
  if(PK.err){v.innerHTML=`<section class="card pk-msg"><h1>${esc(T.loadT)}</h1><p>${esc(T.loadP)}</p><button type="button" class="btn pri" data-pk="mretry">${esc(T.retry)}</button></section>`;window.PK_READY=ROUTE.raw;return;}
  if(!PK.cards)pkCardFiles().then(again,()=>{});
  let p=ROUTE.p?pkGet(ROUTE.p):null;
  if(ROUTE.view==='home'||!p)pkMine(v);else if(ROUTE.view==='share'&&!isDesk())v.innerHTML=`<div class="pk-m">${pkStepsNav(p)}<h1>${esc(T.shareT)}</h1>${pkShareHtml(p)}</div>`;
  else if(isDesk()){v.innerHTML=pkDeskHtml(p)+(ROUTE.view==='share'?`<dialog class="pk-dlg pk-dlg-w" id="pkSh" aria-labelledby="pkShT"><div class="pk-dsc" data-cue><h2 id="pkShT" class="pk-ghd" tabindex="-1" autofocus>${esc(T.shareT)}</h2>${pkShareHtml(p)}</div><div class="row pk-dft"><span class="sp"></span><button type="button" class="btn" data-pk="unshare">${esc(STR.close)}</button></div></dialog>`:'');if(ROUTE.view==='share')pkDialog('#pkSh',pkUnshare);}
  else if(ROUTE.view==='arrange')v.innerHTML=`<div class="pk-m">${pkStepsNav(p)}${pkArrangeHtml(p)}</div>`;else v.innerHTML=pkFindHtml(p);
  if(ROUTE.view==='share'&&p)pkQr(p);
  if(PK.cards)window.PK_READY=ROUTE.raw;pkDbg();};
const pkTo=(view,p)=>'packs='+view+'&p='+p.id;
function pkUnshare(){const p=pkGet(ROUTE.p);if(HIST.n>1&&HIST.names[HIST.n-1]==='packs')goBack();else go(p?pkTo('arrange',p):'packs',{replace:true});}
const pkStepsNav=p=>{const T=STR.pk,V=ROUTE.view;return `<nav class="pk-steps seg" aria-label="${esc(T.steps)}">${[['find',T.stFind],['arrange',T.stArr],['share',T.stShare]].map(([k,l])=>`<button type="button" data-pk="view" data-v="${k}" data-fk="pk-v-${k}"${k===V?' aria-current="step"':''}>${esc(l)}</button>`).join('')}</nav>`;};
function pkMine(v){const T=STR.pk,L=pkAll();
  v.innerHTML=`<div class="pk-m pk-mine"><h1>${esc(T.packsT)}</h1><p class="mut">${esc(T.packsLead)}</p><p class="row pk-newr"><button type="button" class="btn pri" data-pk="new" data-fk="pk-new">${esc(T.newB)}</button>${FLAGS.test?` <button type="button" class="btn sm" data-pk="longest">${esc(T.longest)}</button>`:''}</p>
    ${L.length?`<ul class="pk-ml">${L.map(p=>{const O=pkOut(p),nm=p.title||T.untitled;return `<li class="card"><h2>${esc(nm)}</h2><p class="sm mut">${esc(T.itemsN(O.rows.length))} · ${O.rows.length?esc(T.about(O.min))+' · ':''}${esc(T.changed(new Date(p.t).toLocaleDateString('en-GB',{day:'numeric',month:'short'})))}</p>
      ${PK.del===p.id?`<p role="alert">${esc(T.delAsk)}</p><div class="row"><button type="button" class="btn" data-pk="delyes" data-id="${esc(p.id)}">${esc(T.delYes)}</button><button type="button" class="btn" data-pk="delno" data-fk="pk-delno">${esc(T.delNo)}</button></div>`
      :`<div class="row">${[['open',T.edit],['share',T.stShare],['copy',T.dup],['del',T.del]].map(([a,l])=>`<button type="button" class="btn sm" data-pk="${a}" data-id="${esc(p.id)}" data-fk="pk-${a}-${esc(p.id)}" aria-label="${esc(l+': '+nm)}">${esc(l)}</button>`).join('')}</div>`}</li>`;}).join('')}</ul>`:`<section class="card"><p>${esc(T.none)}</p></section>`}
    ${FLAGS.fixture==='pack-bad'&&PK.demo?`<section class="card"><h2>${esc(T.demoBad)}</h2><div class="row">${Object.entries(PK.demo).map(([k,d])=>`<button type="button" class="btn sm" data-go="pack=${esc('code' in d?d.code:'1.'+pkB64(JSON.stringify(d.json)))}">${esc(k)}</button>`).join('')}</div></section>`:''}
    <p class="xs mut">${esc(T.savedHere)}</p>${editBtn('screen','packs','src/js/27-packs.js + content/strings.js (STR.pk)')}</div>`;}
/* the search box + rows; the filters sit beside them on phone landscape + desktop, above them elsewhere */
function pkFilters(F){const T=STR.pk,tot=F.count.c+F.count.s+F.count.v+F.count.q;
  return `<div class="pk-filt" role="group" aria-label="${esc(T.filters)}"><div class="pk-types" role="group" aria-label="${esc(T.typeT)}">${[['',T.all,tot],['c',T.types.c,F.count.c],['s',T.types.s,F.count.s],['v',T.types.v,F.count.v],['q',T.types.q,F.count.q]].map(([k,l,n])=>`<button type="button" class="pk-chip" data-pk="type" data-v="${k}" data-fk="pk-t-${k}" aria-pressed="${PK.type===k}">${esc(l)} <span class="mut xs">${n}</span></button>`).join('')}</div>
    <label class="sm pk-chl">${esc(T.chapter)} <select id="pkCh"><option value="">${esc(T.allCh)}</option>${F.chs.map(x=>`<option value="${x.ch}"${PK.ch===x.ch?' selected':''}>${esc(T.chName(x.ch))} (${x.n})</option>`).join('')}</select></label></div>`;}
function pkRowsHtml(p,F){const T=STR.pk;return F.rows.length?F.rows.map(r=>{if(r.soon)return `<div class="pk-row soon"><span class="pk-ic">${icon(r.icon,24)}</span><span class="pk-tx"><b>${esc(r.title)}</b><span class="sm mut">${esc(r.sub)}</span></span><span class="sm mut">${esc(T.coming)}</span></div>`;
    const on=r.k==='q'?p.q.some(q=>q.startsWith(r.s.slice(2)+'#')):pkPicked(p,r.s)>=0;return `<button type="button" class="pk-row" role="checkbox" aria-checked="${on}" data-pk="pick" data-s="${esc(r.s)}" data-fk="pk-r-${esc(r.s)}"><span class="pk-ic">${icon(r.icon,24)}</span><span class="pk-tx"><b>${esc(r.title)}</b><span class="sm mut">${esc(r.sub)}</span></span><span class="pk-box" aria-hidden="true">${on?icon('check',18):''}</span></button>`;}).join(''):`<p class="mut">${esc(T.noHit)}</p>`;}
const pkSearch=()=>`<div class="pk-q"><span aria-hidden="true">${icon('search',20)}</span><input type="text" inputmode="search" enterkeyhint="search" id="pkQ" autocomplete="off" value="${esc(PK.q)}" placeholder="${esc(STR.pk.searchPh)}" aria-label="${esc(STR.pk.searchPh)}"></div>`;
const pkTray=p=>{const T=STR.pk,O=pkOut(p);return `<div class="pk-tray" id="pkTray"><p><b>${esc(T.inN(O.rows.length))}</b><span class="sm mut">${esc(O.rows.length?T.about(O.min):T.pickOne)}</span></p><button type="button" class="btn pri" data-pk="view" data-v="arrange"${p.items.length?'':' disabled'}>${esc(T.stArr)}</button></div>`;};
function pkFindHtml(p){const T=STR.pk,F=pkFindList();
  const pl=DEV.cls==='dev-pl';return `<div class="pk-find">${pkStepsNav(p)}${pl?pkTray(p):''}<h1>${esc(T.findT)}</h1>${pkSearch()}${pkFilters(F)}<div class="pk-res" id="pkRes">${pkRowsHtml(p,F)}</div>
    <section class="card pk-pane" aria-labelledby="pkPT"><h2 id="pkPT">${esc(p.title||T.untitled)}</h2><div id="pkMini">${pkMini(p)}</div></section>${pl?'':pkTray(p)}<p class="sr" role="status" id="pkSay"></p>${editBtn('screen','packs find','src/js/27-packs.js + content/strings.js (STR.pk)')}</div>`;}
const pkMini=p=>{const T=STR.pk,R=pkRowsOf(p);return R.length?`<ol class="pk-mini">${R.map(r=>`<li><span aria-hidden="true">${icon(r.icon,20)}</span><span class="nm">${esc(r.title)}</span><button type="button" class="btn ghost icon" data-pk="rm" data-i="${r.i}" data-fk="pk-rm-${r.i}" aria-label="${esc(T.rmL(r.title))}">${icon('close',18)}</button></li>`).join('')}</ol>`:`<p class="mut">${esc(T.empty)}</p>`;};
function pkDeskHtml(p){const T=STR.pk,F=pkFindList();return `<div class="pk-desk"><section class="card pk-dl" data-cue aria-label="${esc(T.filters)}">${pkFilters(F)}<p><button type="button" class="btn sm" data-go="packs">${esc(T.packsT)}</button></p></section>
    <section class="pk-dm" aria-label="${esc(T.findT)}"><h1>${esc(T.findT)}</h1>${pkSearch()}<div class="pk-res" id="pkRes" data-cue>${pkRowsHtml(p,F)}</div><div class="card pk-prev" id="pkPrev">${pkPrevHtml(F)}</div></section>
    <section class="card pk-dr" aria-labelledby="pkPT"><h2 id="pkPT">${esc(p.title||T.untitled)}</h2><div class="pk-drs" data-cue>${pkArrangeHtml(p)}</div><div class="pk-foot"><p class="sm mut" data-pklen>${esc(pkLenT(p))}</p>${pkGoShare(p)}</div></section></div>`;}
const pkGoShare=p=>`<button type="button" class="btn pri pk-big" data-pk="view" data-v="share" data-fk="pk-share" id="pkGoShare"${PK.back==='share'?' data-focus-first':''}${p.items.length?'':' disabled'}>${esc(STR.pk.shareB)}</button>`;
function pkPrevHtml(F){const T=STR.pk,r=F.rows.find(x=>x.s&&x.s===PK.look)||(F.rows[0]&&F.rows[0].s?F.rows[0]:null);return r?`<h2>${esc(r.title)}</h2><p class="sm mut">${esc(r.sub)}</p><p>${esc(r.text||'')}</p>`:`<p class="sm mut">${esc(T.prevNone)}</p>`;}

function pkArrangeHtml(p){const T=STR.pk,C=CONFIG.packs,R=pkRowsOf(p),D=isDesk(),h=D?'h2':'h1',links=R.filter(r=>r.x.k==='l').length;
  const row=(r,n)=>{const open=PK.open===r.s;return `<li class="pk-ai${open?' open':''}" data-i="${r.i}"><div class="pk-ar"><button type="button" class="pk-row" data-pk="unfold" data-s="${esc(r.s)}" data-fk="pk-u-${r.i}" aria-expanded="${open}"><span class="pk-ic">${icon(r.icon,24)}</span><span class="pk-tx"><b class="${r.x.k==='m'?'pk-clip':''}">${esc(r.title)}</b><span class="sm mut">${esc(r.sub)}${r.x.k==='h'?`<span data-pkdue>${p.due?' · '+esc(T.dueS(pkDue(p.due))):''}</span>`:''}</span></span></button><span class="pk-grab" data-pkdrag="${r.i}" title="${esc(T.drag)}" aria-hidden="true">${icon('grab',22)}</span></div>
      ${open?`<div class="pk-tools"><div class="row"><button type="button" class="btn sm" data-pk="up" data-i="${r.i}" data-fk="pk-up"${n?'':' disabled'}>${esc(T.up)}</button><button type="button" class="btn sm" data-pk="down" data-i="${r.i}" data-fk="pk-down"${n<R.length-1?'':' disabled'}>${esc(T.down)}</button><button type="button" class="btn sm" data-pk="rm" data-i="${r.i}">${esc(T.rm)}</button></div>
        ${r.x.k==='s'&&r.days?`<label class="sm">${esc(T.startDay)} <select id="pkDay" data-i="${r.i}"><option value="">${esc(T.dayAuto)}</option>${pkDays(r.days).map(d=>`<option value="${d}"${r.x.day===d?' selected':''}>${esc(T.dayN(d))}</option>`).join('')}</select></label>`:''}${r.x.k==='h'?pkHwPick(p):''}</div>`:''}</li>`;};
  const one=DEV.cls==='dev-p'||DEV.cls==='dev-tp',head=`<label for="pkTi">${esc(T.titleL)}</label><input type="text" id="pkTi" maxlength="${C.title}" value="${esc(p.title)}" placeholder="${esc(T.untitled)}" autocomplete="off">
      <label for="pkNo">${esc(T.noteL)}</label><textarea id="pkNo" rows="${one?2:4}" maxlength="${C.note}" aria-describedby="pkNoH">${esc(p.note)}</textarea><p class="xs mut" id="pkNoH">${esc(T.noteHelp)}</p>`,
    tail=`<label for="pkDu">${esc(T.dueL)}</label><input type="date" id="pkDu" value="${esc(p.due||'')}">`,H=`<${h}>${esc(D?T.stArr:T.arrT)}</${h}>`;
  return `<div class="pk-arr">${one?H+`<div class="pk-aset">${head}</div>`:''}<div class="pk-aitems">${one?'':H}<p class="sm mut" id="pkSum">${esc(pkSum(p))}</p>${R.length?`<p class="sm mut">${esc(T.arrHelp)}</p>`:''}
      ${R.length?`<ol class="pk-al" id="pkAl">${R.map(row).join('')}</ol>`:`<p class="mut">${esc(T.empty)}</p>`}
      <div class="row pk-adds"><button type="button" class="btn" data-pk="form" data-v="l" data-fk="pk-fl" aria-expanded="${PK.form==='l'}"${links<C.links&&R.length<C.items?'':' disabled'}>${icon('link',20)} ${esc(T.addLink)}</button><button type="button" class="btn" data-pk="form" data-v="m" data-fk="pk-fm" aria-expanded="${PK.form==='m'}"${R.length<C.items?'':' disabled'}>${icon('note',20)} ${esc(T.addNote)}</button>${p.q.length?'':`<button type="button" class="btn" data-pk="form" data-v="h" data-fk="pk-fh" aria-expanded="${PK.form==='h'}">${icon('quiz',20)} ${esc(T.addHw)}</button>`}</div>
      ${PK.form==='l'?`<div class="card pk-form"><label for="pkLu">${esc(T.linkU)}</label><input type="text" inputmode="url" id="pkLu" maxlength="${C.url}" autocomplete="off" placeholder="https://"><label for="pkLl">${esc(T.linkL)}</label><input type="text" id="pkLl" maxlength="${C.label}" autocomplete="off"><p class="xs mut">${esc(T.linkHelp)}</p><p class="sm pk-err" role="alert" id="pkFe"></p><button type="button" class="btn pri" data-pk="addl">${esc(T.add)}</button></div>`
      :PK.form==='m'?`<div class="card pk-form"><label for="pkMt">${esc(T.noteM)}</label><textarea id="pkMt" rows="3" maxlength="${C.mid}"></textarea><p class="xs mut">${esc(T.midHelp)}</p><p class="sm pk-err" role="alert" id="pkFe"></p><button type="button" class="btn pri" data-pk="addm">${esc(T.add)}</button></div>`:PK.form==='h'&&!p.q.length?`<div class="card pk-form">${pkHwPick(p)}</div>`:''}</div>
    <div class="pk-aset">${one?'':head}${tail}${D?'':`<p class="sm" data-pklen>${esc(pkLenT(p))}</p>${one?'':pkGoShare(p)}`}</div>
    ${one?`<div class="pk-tray pk-sbar">${pkGoShare(p)}</div>`:''}
    <p class="sr" role="status" id="pkSay"></p>${editBtn('screen','packs arrange','src/js/27-packs.js + content/strings.js (STR.pk)')}</div>`;}
const pkDays=d=>{const a=[];for(let i=Math.ceil(d[0]);i<=d[1];i++)a.push(i);if(a.length<=CONFIG.packs.dayOpts)return a;const s=Math.ceil(a.length/CONFIG.packs.dayOpts);return a.filter((x,i)=>i%s===0||i===a.length-1);};
const pkSum=p=>{const O=pkOut(p);return STR.pk.itemsN(O.rows.length)+' · '+STR.pk.about(O.min);};
const pkLenT=p=>{const O=pkOut(p),T=STR.pk;return O.over>0?T.tooLong(O.over):T.len(O.len,CONFIG.packs.maxLink);};
/* homework: the Checks of the cards in this pack (and of cards already chosen), one tick per question */
function pkHwPick(p){const T=STR.pk,ids=[...new Set(p.items.map(pkItem).filter(x=>x.k==='c').map(x=>x.id).concat(p.q.map(q=>q.split('#')[0])))].filter(pkShown);
  return `<p class="sm"><b>${esc(T.hwPick(p.q.length,CONFIG.packs.questions))}</b></p>${ids.length?ids.map(id=>{const c=PK.cards&&PK.cards[id];return c?`<fieldset class="pk-fs"><legend>${esc(c.title)}</legend>${c.checks.map(q=>{const k=id+'#'+q.id,on=p.q.includes(k);return `<label class="pk-ql"><input type="checkbox" data-pkq="${esc(k)}" id="pkq-${esc(id.replace(/\./g,'_')+'_'+q.id)}"${on?' checked':''}${!on&&p.q.length>=CONFIG.packs.questions?' disabled':''}><span>${esc(q.prompt)}${lnIsDrill(q)?` <span class="xs mut">${esc(T.is3d)}</span>`:''}</span></label>`;}).join('')}</fieldset>`:'';}).join(''):`<p class="sm mut">${esc(T.hwNone)}</p>`}`;}

/* ---------- share ---------- */
function pkShareHtml(p){const T=STR.pk,O=pkOut(p),bad=O.over>0,one=['dev-p','dev-tp'].includes(DEV.cls),sw=(k,l,on,off)=>`<button type="button" class="tgl-row pk-sw" role="switch" aria-checked="${!!p.o[k]}" data-pk="opt" data-v="${k}" data-fk="pk-o-${k}"><span class="nm">${esc(l)}<span class="sm mut" data-pkon="${esc(on)}" data-pkoff="${esc(off)}">${esc(p.o[k]?on:off)}</span></span><span class="sm" aria-hidden="true">${esc(p.o[k]?T.on:T.off)}</span><i class="tgl" aria-hidden="true"></i></button>`;
  const qr=DEV.cls==='dev-p'?`<details class="card pk-qrc"><summary>${esc(T.qrT)}</summary><div id="pkQr">${esc(T.loading)}</div></details>`:`<section class="card pk-qrc"><h2>${esc(T.qrT)}</h2><div id="pkQr">${esc(T.loading)}</div></section>`;   // one column (upright phone, tablet): message and send come before the QR code (T43); two columns: it stays under the link
  return `<div class="pk-share"><div class="pk-s1"><section class="card"><h2>${esc(p.title||T.untitled)}</h2><p class="pk-link" id="pkLinkT">${esc(pkShort(O.url))}</p><p class="sm${bad?' pk-err':' mut'}" data-pklen${bad?' role="alert"':''}>${esc(pkLenT(p))}</p>
      <div class="row"><button type="button" class="btn" data-pk="cplink"${bad?' disabled':''}>${icon('link',20)} ${esc(T.copyLink)}</button><button type="button" class="btn" data-pk="try"${bad?' disabled':''}>${esc(T.tryIt)}</button></div></section>
      ${one?'':qr}</div>
    <div class="pk-s2"><section class="card">${sw('g',T.oG,T.oGon,T.oGoff)}${CONFIG.packs.homework&&O.q.length?sw('a',T.oA,T.oAon,T.oAoff):''}${sw('r',T.oR,T.oRon,T.oRoff)}</section>
      <label for="pkMs"><b>${esc(T.msgL)}</b></label><textarea id="pkMs" rows="5"${p.msg==null?'':' aria-describedby="pkOwnT"'} maxlength="${CONFIG.packs.msg}">${esc(pkMsg(p,O))}</textarea><div class="pk-own" id="pkOwn"${p.msg==null?' hidden':''}><p class="sm" id="pkOwnT">${esc(T.ownMsg)}</p><button type="button" class="btn sm" data-pk="automsg">${esc(T.autoMsg)}</button></div>
      <div class="pk-send"><button type="button" class="btn pri pk-big" data-pk="send"${bad?' disabled':''}>${icon('send',20)} ${esc(navigator.share?T.send:T.copyAll)}</button><p class="xs mut">${esc(navigator.share?T.sendSub:T.copySub)}</p><p class="sm pk-ok" role="status" id="pkSayS"></p>
      <div class="row"><button type="button" class="btn" data-pk="wa"${bad?' disabled':''}>WhatsApp</button><button type="button" class="btn" data-pk="mail"${bad?' disabled':''}>${esc(T.email)}</button></div></div>
      ${one?qr:''}
      <p class="sm mut">${esc(T.oldLink)}</p>${CONFIG.packs.homework&&O.q.length?`<p class="sm mut">${esc(T.practice)}</p>`:''}${FLAGS.test?`<p class="sm mut">${esc(T.testLink)}</p>`:''}</div>
    ${editBtn('screen','packs share','src/js/27-packs.js + content/strings.js (STR.pk)')}</div>`;}
const pkShort=u=>{const s=u.replace(/^https:\/\//,'');return s.length>CONFIG.packs.showLink?s.slice(0,CONFIG.packs.showLink)+'…':s;};
/* the QR library loads on this screen only; nothing goes to an online service */
function pkQrLoad(){if(!PK.qr)PK.qr=new Promise((ok,no)=>{if(window.qrcode)return ok();const s=document.createElement('script');s.src=CONFIG.packs.qrLib;s.onload=()=>ok();s.onerror=()=>{PK.qr=null;s.remove();no(new Error('qr'));};document.head.appendChild(s);});return PK.qr;}
function pkQrSvg(url){const q=window.qrcode(0,'L');q.addData(url,'Byte');q.make();const n=q.getModuleCount();let d='';for(let y=0;y<n;y++)for(let x=0;x<n;x++)if(q.isDark(y,x))d+=`M${x+4} ${y+4}h1v1h-1z`;
  return `<svg class="pk-qr" viewBox="0 0 ${n+8} ${n+8}" role="img" aria-label="${esc(STR.pk.qrAlt)}" shape-rendering="crispEdges"><path fill="#fff" d="M0 0h${n+8}v${n+8}H0z"/><path fill="#000" d="${d}"/></svg>`;}
function pkQr(p){const el=$('#pkQr'),O=pkOut(p),T=STR.pk;if(!el)return;if(O.len>CONFIG.packs.qrMax){el.innerHTML=`<p class="sm">${esc(T.qrLong)}</p>`;return;}
  pkQrLoad().then(()=>{const e=$('#pkQr');if(e&&ROUTE.view==='share'&&ROUTE.p===p.id)e.innerHTML=pkQrSvg(pkOut(p).url)+`<p class="xs mut">${esc(T.qrHint)}</p>`;},()=>{const e=$('#pkQr');if(e)e.innerHTML=`<p class="sm">${esc(T.qrFail)}</p>`;});}
async function pkCopy(t,ok){try{await navigator.clipboard.writeText(t);if($('#pkSh'))pkSay(ok);else toast(ok);}   // a toast sits behind the desktop Share dialog
  catch(_){pkCopyHand(t);}}
function pkCopyHand(t){const d=$('#editdlg');$('#editT').textContent=STR.pk.copyHand;$('#editChatL').parentElement.classList.add('hidden');$('#editTxt').value=t;$('#editMsg').textContent='';d.addEventListener('close',()=>$('#editChatL').parentElement.classList.remove('hidden'),{once:true});d.showModal();$('#editTxt').select();}

/* ---------- events ---------- */
const pkSay=s=>{const e=$('#pkSayS')||$('#pkSay');if(e){e.textContent='';setTimeout(()=>{e.textContent=s;},30);}};
/* Find: redraw the rows, counts and tray in place — the search box keeps its focus and caret, the list its scroll */
function pkFindPaint(p,rows=true){const ae=document.activeElement,fk=ae&&ae.dataset&&ae.dataset.fk,ch=ae&&ae.id==='pkCh',F=pkFindList(),r=$('#pkRes');   // who has the focus is read before anything is redrawn
  if(r&&rows){const y=r.scrollTop;r.innerHTML=pkRowsHtml(p,F);r.scrollTop=y;}
  const f=$('.pk-filt');if(f)f.outerHTML=pkFilters(F);
  const m=$('#pkMini');if(m)m.innerHTML=pkMini(p);const t=$('#pkTray');if(t)t.outerHTML=pkTray(p);const d=$('.pk-drs');if(d){const y=d.scrollTop;d.innerHTML=pkArrangeHtml(p);d.scrollTop=y;$$('#view .pk-foot [data-pklen]').forEach(x=>{x.textContent=pkLenT(p);});const g=$('#pkGoShare');if(g)g.disabled=!p.items.length;}const pv=$('#pkPrev');if(pv)pv.innerHTML=pkPrevHtml(F);
  if(ch)$('#pkCh').focus({preventScroll:true});else if(fk){const e=document.querySelector(`#view [data-fk="${CSS.escape(fk)}"]`);if(e)e.focus({preventScroll:true});}cueSoon();return F;}
/* say how many results there are, once typing pauses */
function pkHits(F){clearTimeout(PK.hitT);PK.hitT=setTimeout(()=>{if(ROUTE.name==='packs'&&$('#pkRes'))pkSay(F.rows.length?STR.pk.hits(F.rows.filter(r=>!r.soon).length):STR.pk.noHit);},700);}
function pkArrPaint(p,fk){if(isDesk())pkFindPaint(p);else render();if(fk){const e=document.querySelector(`#view [data-fk="${fk}"]`);if(e&&!e.disabled)e.focus({preventScroll:true});}}
function pkMove(p,i,j){if(i===j||j<0||j>=p.items.length)return false;const [x]=p.items.splice(i,1);p.items.splice(j,0,x);pkSave(p);return true;}
function pkClick(b,e){const a=b.dataset.pk,T=STR.pk,c=PK.cur,p=ROUTE.name==='packs'?pkGet(b.dataset.id||ROUTE.p):null,C=CONFIG.packs;
  if(a==='home')return pkToHome();if(a==='next')return pkNext();if(a==='retry')return pkRetry();
  if(a==='mretry'){PK.err='';PK.epsP=null;if(!SC.idx){SC.idxP=null;SC.err=null;}LN.err=null;return render();}
  if(a==='guide'&&c)return ROUTE.v==='guide'?pkToHome():go(pkHome(c)+'&v=guide');
  if(a==='start'&&c){const R=PK.res[c.key];return go(pkHash(c,pkNextRow(c,R)||R.rows[0]));}
  if(a==='item'&&c){const r=PK.res[c.key].rows.find(x=>x.n===+b.dataset.n);if(r)go(pkHash(c,r));return;}
  if(a==='new'){const n=pkNew();PK.q='';PK.type='';PK.ch='';PK.open=null;PK.form='';return go(pkTo('find',n));}
  if(a==='longest')return pkLongest();if(a==='delno'){const id=PK.del;PK.del='';render();const n=$(`#view [data-fk="pk-del-${id}"]`);if(n)n.focus();return;}
  if(!p)return;
  if(a==='open')return go(pkTo('arrange',p));if(a==='share')return go(pkTo('share',p));if(a==='view'){PK.open=null;PK.form='';return go(pkTo(b.dataset.v,p),{replace:b.dataset.v!=='share'||!isDesk()});}
  if(a==='automsg'){p.msg=null;pkSave(p);$('#pkMs').value=pkMsg(p,pkOut(p));$('#pkOwn').hidden=true;$('#pkMs').removeAttribute('aria-describedby');$('#pkMs').focus();return;}
  if(a==='copy'){const {id,made,t,...r}=JSON.parse(JSON.stringify(p));pkNew({...r,msg:null,title:[...T.dupOf(p.title||T.untitled)].slice(0,C.title).join('')});render();toast(T.dupDone);return;}
  if(a==='del'){PK.del=p.id;render();const n=$('#view [data-fk="pk-delno"]');if(n)n.focus();return;}
  if(a==='delyes'){state.packs.list[p.id]={id:p.id,del:Date.now(),t:Date.now()};state.packs.t=Date.now();PK.del='';stSave();render();const n=$v('#view h1');if(n){n.setAttribute('tabindex','-1');n.focus();}toast(T.deleted);return;}
  if(a==='unshare')return pkUnshare();
  if(a==='type'){PK.type=b.dataset.v;return pkHits(pkFindPaint(p));}
  if(a==='pick'){PK.look=b.dataset.s;const w=pkToggle(p,b.dataset.s);pkFindPaint(p);pkSay(w+' '+T.inN(p.items.length));if(w!==T.added&&w!==T.removed)toast(w);return;}
  if(a==='rm'){const i=+b.dataset.i,s=p.items[i];if(s==null)return;p.items.splice(i,1);if(s==='h')p.q=[];PK.open=null;pkSave(p);if(ROUTE.view==='find'&&!isDesk())pkFindPaint(p);else pkArrPaint(p);pkSay(T.removed+' '+T.inN(p.items.length));
    const n=$(`#view [data-fk="pk-rm-${Math.min(i,p.items.length-1)}"]`)||$(`#view [data-fk="pk-u-${Math.min(i,p.items.length-1)}"]`);const z=n||$('#view [data-fk="pk-fl"]:not([disabled])')||$('#pkQ');if(z)z.focus({preventScroll:true});return;}
  if(a==='unfold'){PK.open=PK.open===b.dataset.s?null:b.dataset.s;return pkArrPaint(p,b.dataset.fk);}
  if(a==='up'||a==='down'){const i=+b.dataset.i,j=i+(a==='up'?-1:1);if(pkMove(p,i,j)){pkArrPaint(p);const q=$(`#view [data-fk="pk-${a}"]`),o=$(`#view [data-fk="pk-${a==='up'?'down':'up'}"]`),f=q&&!q.disabled?q:o;if(f)f.focus();pkSay(T.moved(j+1,p.items.length));}return;}
  if(a==='form'){PK.form=PK.form===b.dataset.v?'':b.dataset.v;pkArrPaint(p);const f=$('#pkLu')||$('#pkMt');if(f)f.focus();return;}
  if(a==='addl'||a==='addm'){const s=a==='addl'?'l:'+$('#pkLu').value.trim().replace(/\|/g,'%7C')+'|'+$('#pkLl').value:'m:'+$('#pkMt').value,x=pkItem(s),er=$('#pkFe');
    if(!x){const w=$('#pkLu')||$('#pkMt');er.textContent=a==='addl'?T.badLink:T.badNote;w.setAttribute('aria-invalid','true');w.setAttribute('aria-describedby','pkFe');w.focus();return;}if(p.items.includes(x.s)){er.textContent=T.twice;return;}if(p.items.length>=C.items){er.textContent=T.full(C.items);return;}
    p.items.push(x.s);PK.form='';pkSave(p);pkArrPaint(p,a==='addl'?'pk-fl':'pk-fm');pkSay(T.added);return;}
  if(a==='opt'){p.o[b.dataset.v]=!p.o[b.dataset.v];pkSave(p);return pkSharePaint(p);}
  const O=pkOut(p),msg=()=>$('#pkMs').value.trim(),full=()=>(msg()?msg()+'\n\n':'')+O.url;if(O.over>0)return;
  if(a==='cplink')return pkCopy(O.url,T.copiedLink);if(a==='try')return go('pack='+O.code);
  if(a==='send'){if(!navigator.share)return pkCopy(full(),T.copiedAll);navigator.share({text:full()}).catch(er=>{if(er.name!=='AbortError')pkCopy(full(),T.copiedAll);});return;}
  if(a==='wa')return pkOpen('https://wa.me/?text='+encodeURIComponent(full()));
  if(a==='mail')return pkOpen('mailto:?subject='+encodeURIComponent(p.title||T.untitled)+'&body='+encodeURIComponent(full().replace(/\n/g,'\r\n')));}
/* built on the tap only; testing records the address instead of leaving when a fixture is on */
function pkOpen(u){if(FLAGS.fixture){window.PK_LAST_URL=u;return;}const a=document.createElement('a');a.href=u;a.rel='noopener noreferrer';if(u.startsWith('https:'))a.target='_blank';document.body.appendChild(a);a.click();a.remove();}
/* the switches and the message change the page in place (focus and scroll stay) */
function pkSharePaint(p){const O=pkOut(p),T=STR.pk;$$('#view .pk-sw').forEach(b=>{const on=!!p.o[b.dataset.v],s=b.querySelector('[data-pkon]');b.setAttribute('aria-checked',on);s.textContent=on?s.dataset.pkon:s.dataset.pkoff;b.children[1].textContent=on?T.on:T.off;});
  const l=$('#pkLinkT');if(l)l.textContent=pkShort(O.url);$$('#view [data-pklen]').forEach(e=>{e.textContent=pkLenT(p);});if(p.msg==null&&$('#pkMs'))$('#pkMs').value=pkMsg(p,O);pkQr(p);}
/* testing: the longest link the app allows, for the owner's WhatsApp check (filled with notes until the next character would be too many) */
function pkLongest(){const C=CONFIG.packs,L=C.links,base=LN.idx.cards.filter(c=>pkShown(c.id)).slice(0,C.items-2-L).map(c=>'c:'+c.id).concat(SC.idx.scenes.slice(0,2).map(s=>'s:'+s.id)),u=Array.from({length:L},(_,i)=>'https://example.org/'+(i+1)+'-'),p=pkNew({title:STR.pk.longestT});
  const put=()=>{p.items=base.concat(u.map((x,i)=>'l:'+x+'|'+STR.pk.kind.l+' '+(i+1)));return pkOut(p).over<=0;},W=STR.pk.longestN;put();   // a full pack: the most items and links, then the note and the addresses grow until the next character would be too many
  while(pkLen(p.note)<C.note){const n=p.note;p.note+=W[n.length%W.length];if(!put()){p.note=n;break;}}p.note=p.note.trimEnd();
  for(let i=0;i<L;i++)while(u[i].length<C.url){const x=u[i];u[i]+='a';if(!put()){u[i]=x;break;}}
  put();pkSave(p);go(pkTo('share',p));}
document.addEventListener('click',e=>{const t=e.target;if(!t.closest)return;
  if(pkLocked()){const l=t.closest('a[href^="#"],[data-go],[data-nav]'),h=l&&(l.dataset.go||l.dataset.nav||(l.getAttribute('href')||'').slice(1));if(h&&!l.closest('[role=button]:not([data-go])')&&!pkAllows(h)){e.preventDefault();e.stopImmediatePropagation();pkBlock();return;}}
  const b=t.closest('[data-pk]');if(b&&!b.disabled)pkClick(b,e);},true);
document.addEventListener('input',e=>{const t=e.target;if(ROUTE.name!=='packs')return;const p=pkGet(ROUTE.p);if(!p)return;
  if(t.id==='pkQ'){PK.q=t.value;pkHits(pkFindPaint(p));return;}
  if(t.id==='pkTi'||t.id==='pkNo'){p[t.id==='pkTi'?'title':'note']=t.value;pkSave(p);$$('#view [data-pklen]').forEach(x=>{x.textContent=pkLenT(p);});return;}
  if(t.id==='pkMs'){p.msg=t.value;pkSave(p);$('#pkOwn').hidden=false;t.setAttribute('aria-describedby','pkOwnT');}});
document.addEventListener('change',e=>{const t=e.target;if(ROUTE.name!=='packs')return;const p=pkGet(ROUTE.p);if(!p)return;
  if(t.id==='pkCh'){PK.ch=t.value;pkHits(pkFindPaint(p));}
  else if(t.id==='pkDu'){p.due=pkDate(t.value);pkSave(p);$$('#view [data-pklen]').forEach(x=>{x.textContent=pkLenT(p);});$$('#view [data-pkdue]').forEach(x=>{x.textContent=p.due?' · '+STR.pk.dueS(pkDue(p.due)):'';});}   // in place: a redraw would take the date field away while it is typed
  else if(t.id==='pkDay'){const i=+t.dataset.i,x=pkItem(p.items[i]);if(x&&x.k==='s'){p.items[i]='s:'+x.id+(t.value?'@'+t.value:'');PK.open=p.items[i];pkSave(p);pkArrPaint(p);const d=$('#pkDay');if(d)d.focus();}}
  else if(t.dataset.pkq){const k=t.dataset.pkq,id=t.id;if(t.checked){if(p.q.length<CONFIG.packs.questions&&!p.q.includes(k))p.q.push(k);}else p.q=p.q.filter(q=>q!==k);
    if(!pkHwSync(p))toast(STR.pk.full(CONFIG.packs.items));if(p.q.length){PK.open='h';PK.form='';}else{PK.open=null;PK.form='h';}pkSave(p);pkArrPaint(p);const x=document.getElementById(id);if(x)x.focus({preventScroll:true});pkSay(STR.pk.hwPick(p.q.length,CONFIG.packs.questions));}});
/* drag by the handle (mouse or finger); the buttons under a row do the same without dragging */
document.addEventListener('pointerdown',e=>{const g=e.target.closest&&e.target.closest('[data-pkdrag]');if(!g||e.button)return;e.preventDefault();const li=g.closest('li');PK.drag={i:+g.dataset.pkdrag,to:+g.dataset.pkdrag,li,y:e.clientY,id:e.pointerId};li.classList.add('dragging');try{g.setPointerCapture(e.pointerId);}catch(_){}});
document.addEventListener('pointermove',e=>{const D=PK.drag;if(!D||e.pointerId!==D.id)return;D.li.style.transform=`translateY(${e.clientY-D.y}px)`;const L=$$('#pkAl>li');let to=0;L.forEach((x,k)=>{if(k===D.i)return;const r=x.getBoundingClientRect();if(e.clientY>r.top+r.height/2)to++;});D.to=to;L.forEach((x,k)=>{const at=k>D.i?k-1:k;x.classList.toggle('drop-b',k!==D.i&&at===to);x.classList.toggle('drop-a',k!==D.i&&to===L.length-1&&at===to-1);});});
const pkDrop=ok=>{const D=PK.drag;if(!D)return;PK.drag=null;D.li.style.transform='';D.li.classList.remove('dragging');$$('#pkAl>li').forEach(x=>x.classList.remove('drop-a','drop-b'));const p=pkGet(ROUTE.p);if(ok&&p&&pkMove(p,D.i,D.to)){pkArrPaint(p);pkSay(STR.pk.moved(D.to+1,p.items.length));}};
document.addEventListener('pointerup',e=>{if(PK.drag&&PK.drag.id===e.pointerId)pkDrop(true);});document.addEventListener('pointercancel',e=>{if(PK.drag&&PK.drag.id===e.pointerId)pkDrop(false);});
onDevice(()=>{if(ROUTE.name!=='packs'&&!(ROUTE.name==='pack'&&ROUTE.v==='guide'))return;
  const ae=document.activeElement,f=ae&&ae.id,dp=ae&&ae.dataset&&ae.dataset.pk,y=scrollY,keep=[...document.querySelectorAll('#view :is(input[type=text],textarea)[id]')].map(e=>[e.id,e.value]);render();   // half-typed words stay through a turn
  for(const [id,val] of keep){const e=document.getElementById(id);if(e&&e.value!==val)e.value=val;}if(f&&$('#'+f))$('#'+f).focus({preventScroll:true});else if(dp&&!document.activeElement.matches('[data-pk]')){const b=$v(`#view [data-pk="${dp}"]`);if(b)b.focus({preventScroll:true});}scrollTo(0,y);});   // guide and share change place (page · sheet · side panel), so these two redraw; picks, words and scroll live in PK / state

/* overlay line: numbers and reasons only — never the note, a title or a name */
function pkDbg(){if(typeof dbgOn!=='function'||!dbgOn('packs'))return;const c=PK.cur,R=c&&PK.res[c.key]||{},p=ROUTE.name==='packs'&&ROUTE.p?pkGet(ROUTE.p):null;
  DBG.packs=c?`packs  format ${CONFIG.packs.format} · link ${pkLink(c.code).length} · kept ${R.rows?R.rows.length:'…'} · dropped ${c.drop+(R.gone||0)}${R.err?' · not loaded':''} · step ${c.n||'home'} · explore ${c.pack.o.r?'on':'off'}`:ROUTE.name==='pack'?`packs  not opened · reason ${PK.why||'—'}`:p?`packs  draft ${p.id} · items ${p.items.length} · questions ${p.q.length} · link ${pkOut(p).len}/${CONFIG.packs.maxLink}`:`packs  saved ${state&&state.packs?pkAll().length:0}`;}
