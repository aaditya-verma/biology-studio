/* Biology Studio — episode player (L3, D-107, D-127): #ep=S1E01[&cut=lesson|general|short][&idea=S1E01.L.i03][&t=95].
   Owner docs: build/design-plan.md §2 (player rows) + §8, docs/episode-spec.md §3 + §6 (play files), RULES B4, B5, C1, C13, D10, H1, H5, A1–A4.
   Plays a cut from its play file (content/E/episodes/<ep>/play/<cut>-v<NN>.json, written by tools/episode/play_pack.py from a published
   render version; video = a GitHub Release asset, CONFIG.player.host). Testing only: ?test=1&fixture=player plays the fixtures in
   tools/layout-check/fixtures/ (script.json `_break` times, a FAKE media clock, a made-up tap box) — never shown as real.
   Study pace (Lessons' default): pauses within 1 frame of each idea's pause_at (requestVideoFrameCallback, rAF fallback), holds the frame,
   hides captions and shows the idea pause panel (episode question · Idea n of N done · title · next_q · Next idea ▸ · Replay idea ↺ ·
   Check yourself); pauses at the end of each in-video Check line for its answer chips (a spatial Check: tap the region on the held frame).
   Watch pace plays straight through; Shorts and spec 1 episodes always play as Watch (C1). Primer chips link the parts' cards; *Know these?
   Skip ▸* only when every part card is Understood (B4), never automatic. Scrubber idea ticks · transcript grouped by idea · captions ·
   keys · ⚑ fix-it → Review feedback (H2 General feedback form) · Watch it on cards · Watch entry on Today + Learn (WEN) · state.player[ep] (add only, A1) · stats on the device.
   End of a video (S1E03L, D-153): a card under the controls — a Short offers the full episode, every cut offers Up next in release order
   (CONFIG.player.order, only published episodes), Watch again, Check yourself; never plays by itself. Testing: &at=end.
   No end-of-episode quiz (L3.q2 → RC2). Reduced motion: never autoplays (L3.q8; S1E01 has no reduced-motion rendering).
   EDIT: settings in CONFIG.player · words in STR.player · data in the play files (never in code). */
'use strict';
const PL={idx:{},files:{},play:null,ep:null,cut:null,media:null,fake:false,stops:[],from:0,open:null,stopAt:null,delta:null,watch:null,watchP:null,
  raf:0,vfc:0,tick:0,el:null,err:null,cardMap:null,cardMapP:null,lastUi:0,names:{},atEnd:false,watchBad:false,cc:true,host:'',shown:new Set()};
const plFx=()=>FLAGS.test&&FLAGS.fixture==='player';
const plFmt=t=>{t=Math.max(0,Math.floor(t||0));return Math.floor(t/60)+':'+String(t%60).padStart(2,'0');};
const plName=ep=>{const w=(PL.watch||[]).find(x=>x.ep===ep);return (PL.play&&PL.play.episode===ep&&PL.play.title)||(w&&w.title)||PL.names[ep]||'';};   // SFB: the episode's name (never its id); '' until its files are read
const plCardId=s=>/^E\d\d\.\d\d\.\d\d$/.test(s||'');

/* ---------- data ---------- */
function plIndex(ep){
  if(PL.idx[ep])return PL.idx[ep];
  const C=CONFIG.player;
  PL.idx[ep]=plFx()?Promise.resolve({spec:1,episode:ep,title:C.fixtureTitle[ep]||ep,fixture:true,cuts:Object.fromEntries((C.fixtureCuts[ep]||C.cuts).map(c=>[c,{v:null,file:C.fixture.replace('%e',ep).replace('%c',c)}]))})
    :cdJson(C.dir+ep+'/play/index.json').then(j=>{for(const c of Object.keys(j.cuts||{}))j.cuts[c].file=C.dir+ep+'/play/'+j.cuts[c].file;return j;});
  PL.idx[ep].then(ix=>{if(ix.title)PL.names[ep]=ix.title;},()=>{delete PL.idx[ep];});
  return PL.idx[ep];}
const plCuts=ix=>CONFIG.player.cuts.filter(c=>((ix&&ix.cuts)||{})[c]);   // the published cuts, in the player's order
function plFile(ep,cut){const k=ep+'|'+cut;if(!PL.files[k])PL.files[k]=plIndex(ep).then(ix=>{const c=(ix.cuts||{})[cut];if(!c)throw new Error('no '+cut);return cdJson(c.file);});
  PL.files[k].catch(()=>{delete PL.files[k];});return PL.files[k];}
/* Watch it (cards): card id → [{ep, cut, idea, tier, core}] — an idea teaches its check_by card (a Check's line id → that Check's card); a primer part
   opens the video at the primer itself (SFB: its idea starts with the cold open). Best link (S1E03L, D-153): CONFIG.player.teaches wins over the Check's card; then the episode whose core card it is (in any cut), your Level's cut, a teaching idea before a
   primer part before the closing recap (tier 0 · 1 · 2) */
/* S1E08L (G-Learn, D-167 b): every part of the primer comes from this one card, so the parts are what teaches it: the link skips the cold open */
const plAllParts=(p,id)=>!!(p.primer&&p.primer.parts.length)&&p.primer.parts.every(q=>q.card===id);
function plCardMap(){if(PL.cardMapP)return PL.cardMapP;
  PL.cardMapP=Promise.all(CONFIG.player.eps.map(ep=>plIndex(ep).then(ix=>Promise.all(Object.keys(ix.cuts||{}).map(c=>plFile(ep,c).catch(()=>null)))).catch(()=>[]))).then(all=>{
    const m={},T=CONFIG.player.teaches||{},TP=CONFIG.player.teachesPart||{};const add=(id,o)=>{if(plCardId(id))(m[id]||(m[id]=[])).push(o);};
    for(const list of all)for(const p of list||[]){if(!p||!p.ideas||!p.ideas.length)continue;
      const pi=p.primer?p.ideas.find(d=>d.start<=p.primer.start+1e-3&&p.primer.start<(d.end||1e9)):null;
      const core=id=>list.some(q=>q&&((q.cards||{}).core||[]).includes(id)),lk=(id,d,tier,part)=>add(id,{ep:p.episode,name:p.title||'',cut:p.cut,idea:d.id,tier,part:part?d.title:'',core:core(id),t:tier===1||(d===pi&&plAllParts(p,id))?Math.ceil(p.primer.start*10)/10:null}),last=p.ideas.length>1?p.ideas[p.ideas.length-1]:null;
      p.ideas.forEach(d=>{const c=(p.checks||[]).find(x=>x.line===d.check_by);[].concat(d.id in T?T[d.id]:c?c.card:d.check_by).forEach(id=>lk(id,d,d===last?2:0));[].concat(TP[d.id]||[]).forEach(id=>lk(id,d,d===last?2:0,true));});   // teaches: one card or a list (S1E11L); teachesPart: the link says it covers a part (S1E05L)
      if(p.primer&&pi)p.primer.parts.forEach(q=>lk(q.card,pi,1));}
    if(!all.some(l=>l&&l.length))PL.cardMapP=null;   // nothing loaded (offline?) → try again next time
    return (PL.cardMap=m);}).catch(()=>{PL.cardMapP=null;return (PL.cardMap={});});
  return PL.cardMapP;}
function plWatchFor(id){const L=(PL.cardMap||{})[id];if(!L||!L.length)return null;const want=CONFIG.player.cutForLevel[state.settings.level]||'lesson';
  const rank=o=>(o.core?0:20)+(o.cut===want?0:10)+(o.tier||0);return L.reduce((a,b)=>rank(b)<rank(a)?b:a);}   // first of the best
const plWatchHash=w=>hashOf({name:'ep',id:w.ep,cut:w.cut,idea:w.idea,t:w.t});
/* the card reader's Watch it strip (18-learn.js): Coming soon until a play file links the card */
function plWatchHtml(id){const w=plWatchFor(id);
  if(!w)return `<h2 id="lnWatchT" class="ln-h">${esc(STR.ln.watchT)}</h2><span class="badge">${esc(STR.ln.soon)}</span><span class="xs mut">${esc(STR.ln.watchSoon)}</span>`;
  return `<h2 id="lnWatchT" class="ln-h">${esc(STR.ln.watchT)}</h2><a class="btn" href="#${esc(plWatchHash(w))}">${esc(STR.player.watchIt)}</a><span class="xs mut">${esc(STR.player[w.part?'watchLeadI':w.tier===1?'watchLeadP':'watchLead'](w.name||w.ep,STR.player.cuts[w.cut],w.part))}</span>${FLAGS.test&&plFx()?`<span class="badge">${esc(STR.player.fxBadge)}</span>`:''}`;}
function plWatchFill(id){plCardMap().then(()=>{const s=$('#lnWatch');if(s&&s.dataset.id===id)s.innerHTML=plWatchHtml(id);});}

/* Watch entry (WEN): the Watch card on Today + the Watch row in the episode's chapter on Learn. One button per cut in play/index.json, so a
   new cut shows by itself when its play file lands; no published cut (or no connection) = nothing shown. The hosts are drawn empty and filled
   in place when the index has loaded (no re-render: focus and scroll stay). EDIT: words in STR.player.entry · chapter in CONFIG.player.chapter */
function plEntryLoad(){if(!PL.watchP){let bad=false;
    PL.watchP=Promise.all(CONFIG.player.eps.map(ep=>plIndex(ep).then(ix=>({ep,title:ix.title||'',ch:CONFIG.player.chapter[ep]||'',cuts:plCuts(ix)}),e=>{bad=true;dlog('player','watch',ep,'no play index:',e.message);return null;}))).then(a=>{
      PL.watch=a.filter(w=>w&&w.cuts.length);PL.watchBad=bad;if(bad)PL.watchP=null;   // a failed load tries again on the next visit
      DBG.watch='watch '+(PL.watch.map(w=>w.ep+' ['+w.cuts.join(' ')+'] → '+(w.ch||'no chapter')).join(' · ')||'no published cut')+(bad?' · load failed':'');dlog('player',DBG.watch);});}
  return PL.watchP.then(()=>{$$('[data-entry]').forEach(h=>{const x=plEntryHtml(h.dataset.entry,h.dataset.ch);if(!h.innerHTML)h.innerHTML=h.closest('.d-only')?dIds(x):x;h.classList.toggle('hidden',!x);});window.PL_WATCH=true;});}   // PL_WATCH: tools/layout-check waits for it
const plEntryHost=(kind,ch)=>{const x=plEntryHtml(kind,ch),cls=x?'':' hidden';return kind==='today'?`<section class="card td-watch${cls}" data-entry="today" aria-labelledby="tdWatchT">${x}</section>`:`<div class="ln-vids${cls}" data-entry="learn" data-ch="${esc(ch)}">${x}</div>`;};
function plEntryHtml(kind,ch){const E=STR.player,W=E.entry,L=(PL.watch||[]).filter(w=>kind==='today'||w.ch===ch);if(!L.length)return '';
  const btns=w=>`<div class="row pl-ebtns" role="group" aria-label="${esc(W.group(w.ep,w.title))}">${w.cuts.map(c=>`<a class="btn" href="#${esc(hashOf({name:'ep',id:w.ep,cut:c}))}" aria-label="${esc(W.btnL(W.cuts[c],w.ep,w.title))}">${esc(W.cuts[c])} <span aria-hidden="true">▶</span></a>`).join('')}</div>`;
  const tail=w=>(plFx()?`<span class="badge" title="${esc(E.fxHint)}">${esc(E.fxBadge)}</span>`:'')+editBtn('episode',w.ep,CONFIG.player.dir+w.ep+'/play/index.json');
  return kind==='today'?`<h2 id="tdWatchT">${esc(W.t)}</h2>${L.map(w=>`<div class="td-ep"><p><b>${esc(w.title||w.ep)}</b> <span class="mono sm mut">${esc(w.ep)}</span> ${tail(w)}</p>${btns(w)}</div>`).join('')}`
    :L.map(w=>`<div class="ln-vid"><span class="ln-rt"><span class="nm">${esc(W.row(w.ep))} <span aria-hidden="true">▶</span></span><span class="sm mut">${esc(w.title)}</span></span>${tail(w)}${btns(w)}</div>`).join('');}

/* ---------- pure rules (tested in 91-tests.js) ---------- */
/* VPZ (D-136): video zoom z = {s, x, y} in frame units (the frame is 1 × 1): translate(x, y) then scale(s) about the top-left. 1×–max; never shows past the picture's edge */
function plZClamp(z){const s=Math.max(1,z.s);return {s,x:Math.min(0,Math.max(1-s,z.x)),y:Math.min(0,Math.max(1-s,z.y))};}
function plZAt(z,f,px,py,max){const s=Math.max(1,Math.min(max,z.s*f)),cx=(px-z.x)/z.s,cy=(py-z.y)/z.s;return plZClamp({s,x:px-cx*s,y:py-cy*s});}   // zoom about (px, py): that point stays put
function plZTap(z,q,px,py){return {x:((px-z.x)/z.s-q.left)/q.width,y:((py-z.y)/z.s-q.top)/q.height};}   // a point on the frame → picture units (q = the picture's box in the frame at 1×, letterbox out)
function plPace(play){const C=CONFIG.player;if(!play||play.cut==='short'||!(play.ideas&&play.ideas.length))return 'watch';   // Shorts never pause; spec 1 → Watch (C1)
  const s=state&&state.settings.pace;return s==='ideas'||s==='watch'?s:(C.pace[play.cut]||'watch');}
function plStops(play,pace){if(pace!=='ideas')return [];
  const s=[];(play.ideas||[]).forEach((d,k)=>{if(d.pause_at!=null)s.push({kind:'break',at:d.pause_at,k,id:d.id});});
  (play.checks||[]).forEach(c=>s.push({kind:'check',at:c.at,c,id:c.line}));
  return s.sort((a,b)=>a.at-b.at);}
/* the next stop after `from` that the clock reached at t (half a frame early counts: the frame on screen already shows it) */
function plHit(stops,from,t,fps){const half=0.5/(fps||CONFIG.player.fps);return stops.find(s=>s.at>from+1e-3&&t>=s.at-half)||null;}
function plIdeaAt(play,t){const I=play.ideas||[];let k=-1;for(let i=0;i<I.length;i++)if(I[i].start<=t+1e-6)k=i;return k;}
/* resume: the start of the saved idea (a new video version resumes at the same idea id, not the same second) */
function plResumeT(play,sv){if(!sv)return 0;const I=play.ideas||[];if(sv.idea){const d=I.find(x=>x.id===sv.idea);if(d)return d.start;}
  return sv.v===play.version&&Number.isFinite(sv.t)?Math.max(0,Math.min(sv.t,play.duration-1)):0;}
/* SFB: each version (cut) keeps its own place: going back to the Lesson after the General opens the Lesson's idea, not its first. A record saved before v63 has one
   place per episode: used only when it belongs to this version (its idea is one of this video's) */
function plPlace(play,sv,prevCut){const p=sv&&sv.at&&sv.at[play.cut];if(p&&typeof p==='object')return p;
  if(!sv||prevCut!==play.cut)return null;return sv.idea&&!(play.ideas||[]).some(d=>d.id===sv.idea)?null:sv;}
/* that old place, filed under the version it belongs to: the idea's own letter (S1E01.L.i03 = Lesson) wins over the version last open (before v63 a Short or General could keep a Lesson's idea) */
function plOldPlace(S,cut){S.at=S.at||{};const own={L:'lesson',G:'general'}[String(S.idea||'').split('.')[1]]||cut;if(!cut||S.at[cut]||S.at[own]||!(S.idea||S.t))return;
  S.at[own]=own===cut?{idea:S.idea,t:S.t,v:S.v,tt:S.tt}:{idea:S.idea,t:0,v:null,tt:S.tt};}
function plCanSkip(play){const P=play.primer;return !!(P&&P.parts.length&&P.parts.every(q=>state.cards[q.card]&&state.cards[q.card].und));}   // B4: every part card Understood
function plReady(play){const C=(play.cards||{}),core=C.core||[],sup=C.support||[];const w=core.length*2+sup.length;if(!w)return null;   // B5: Ready to watch = weighted share Understood
  const u=id=>!!(state.cards[id]&&state.cards[id].und);return Math.round(100*(core.filter(u).length*2+sup.filter(u).length)/w);}
function plSv(ep){const P=state.player;if(!P[ep]||typeof P[ep]!=='object')P[ep]=plNewEp();return P[ep];}
/* plNewEp() lives in 04-storage.js (stFill back-fills with it before this file loads) */
function plSaveCheck(ep,line,i,ok){const S=plSv(ep),o=S.checks[line]||{n:0,ok:0};o.n++;if(ok)o.ok++;o.last=ok?1:0;o.pick=i;o.t=Date.now();S.checks[line]=o;S.tt=Date.now();stSave();return o;}

/* ---------- fake media clock (fixture only) ---------- */
class PlFake{
  constructor(dur){this.duration=dur;this.currentTime=0;this.paused=true;this.ended=false;this.playbackRate=CONFIG.player.fakeRate;this._ev={};this._fcb=[];this._last=0;this.buffered={length:0};}
  addEventListener(n,f){(this._ev[n]||(this._ev[n]=[])).push(f);}
  _emit(n){(this._ev[n]||[]).forEach(f=>{try{f();}catch(e){console.error(e);}});}
  play(){if(!this.paused)return Promise.resolve();if(this.currentTime>=this.duration)this.currentTime=0;this.paused=false;this.ended=false;this._last=performance.now();this._emit('play');this._loop();return Promise.resolve();}
  pause(){if(this.paused)return;this.paused=true;this._emit('pause');}
  seek(t){this.currentTime=Math.max(0,Math.min(this.duration,t));this._emit('timeupdate');this._emit('seeked');}
  step(dt){this.currentTime=Math.min(this.duration,this.currentTime+dt);const f=this._fcb;this._fcb=[];f.forEach(cb=>cb(0,{mediaTime:this.currentTime}));}   // tests: one frame of dt seconds
  requestVideoFrameCallback(cb){this._fcb.push(cb);return this._fcb.length;}
  cancelVideoFrameCallback(){this._fcb=[];}
  _loop(){requestAnimationFrame(now=>{if(this.paused)return;const dt=Math.min(0.25,(now-this._last)/1000)*this.playbackRate;this._last=now;
    this.step(dt);this._emit('timeupdate');if(this.currentTime>=this.duration){this.paused=true;this.ended=true;this._emit('pause');this._emit('ended');return;}this._loop();});}
}

/* ---------- screen ---------- */
SCREENS.ep=function(v){const E=STR.player,ep=ROUTE.id;plSave();plStop();window.PL_READY=null;
  ROUTE.crumbs=[{label:E.title,hash:'lessons'},{label:plName(ep)||E.epT}];
  v.innerHTML=`<div class="pl" id="pl" data-ep="${esc(ep)}"><p class="mut sm" role="status">${esc(E.loading)}</p></div>`;
  plIndex(ep).then(ix=>{const cuts=plCuts(ix);if(!cuts.length)throw new Error('no cuts');
    const S=plSv(ep),want=ROUTE.cut||S.cut||CONFIG.player.cutForLevel[state.settings.level]||cuts[0],cut=cuts.includes(want)?want:cuts[0];
    return plFile(ep,cut).then(play=>{if(ROUTE.name!=='ep'||ROUTE.id!==ep)return;plMount(play,cuts);});})
  .catch(e=>{if(ROUTE.name!=='ep')return;PL.err=e.message;const el=$('#pl');if(el)el.innerHTML=`<h1 tabindex="-1">${esc(plName(ep)||E.epT)}</h1><section class="card"><p><b>${esc(E.soonT)}</b></p><p class="sm mut">${esc(E.soonLead)}</p><a class="btn" href="#lessons">${esc(E.toLessons)}</a></section>`;window.PL_READY=ROUTE.raw;});
};
function plMount(play,cuts){const E=STR.player,ep=play.episode,cut=play.cut,S=plSv(ep),pace=plPace(play),fx=!!play.fixture,short=cut==='short';
  Object.assign(PL,{play,ep,cut,fake:fx,stops:plStops(play,pace),open:null,stopAt:null,delta:null,err:null,z:{s:1,x:0,y:0},zMoved:false,shown:new Set(),cc:state.settings.cc!==false,host:fx?'fixture':CONFIG.player.host,atEnd:false});
  const prevCut=S.cut;plOldPlace(S,prevCut);   // SFB: a place saved before v63 moves to its own version before another one opens
  S.cut=cut;S.opens=(S.opens||0)+1;if(!S.t0)S.t0=Date.now();S.tt=Date.now();stSave();
  const N=(play.ideas||[]).length,rd=plReady(play),rung=play.media&&play.media.rungs&&play.media.rungs[0];
  const src=rung?CONFIG.player.host+play.media.tag+'/'+rung.file:'';
  const vttSrc=play.captions&&play.captions.vtt?CONFIG.player.dir+ep+'/play/'+play.captions.vtt:'';
  const ticks=(play.ideas||[]).map((d,k)=>`<span class="pl-tick" style="left:${(100*d.start/play.duration).toFixed(3)}%" data-k="${k}"></span>`).join('');
  const el=$('#pl');PL.el=el;
  el.className='pl'+(short?' pl-short':'')+(fx?' pl-fx':'');
  el.innerHTML=`<header class="pl-head"><div class="row"><span class="mono mut">${esc(E.cuts[cut])}${play.version?' · v'+esc(play.version):''}</span>${fx?`<span class="badge" title="${esc(E.fxHint)}">${esc(E.fxBadge)}</span>`:''}<span class="sp"></span>${rd!=null?`<span class="badge" title="${esc(E.readyHint)}">${esc(E.ready(rd))}</span>`:''}</div>
      <h1 id="plT" tabindex="-1">${esc(play.title||E.epT)}</h1>
      <div class="row pl-cuts">${cuts.length>1?`<div class="seg" role="group" aria-label="${esc(E.cutL)}">${cuts.map(c=>`<button type="button" data-pl="cut" data-c="${c}" aria-pressed="${c===cut}">${esc(E.cuts[c])}</button>`).join('')}</div>`:''}
      ${short?'':`<div class="seg" role="group" aria-label="${esc(E.paceL)}" aria-describedby="plPaceH">${['ideas','watch'].map(k=>`<button type="button" data-pl="pace" data-p="${k}" aria-pressed="${pace===k}">${esc(E.pace[k])}</button>`).join('')}</div><span class="xs mut" id="plPaceH">${esc(E.paceHint[pace])}</span>`}</div></header>
    <div class="pl-main">
     <div class="pl-col">
      <div class="pl-stage stage-dark" id="plStage" data-frame="${esc(play.frame)}">
        <div class="pl-view" id="plView" role="group" aria-label="${esc(E.viewL)}">${fx?`<div class="pl-fake" id="plFake" aria-hidden="true"><b>${esc(E.fxStage)}</b><span id="plFakeT"></span><span id="plFakeI" class="xs"></span></div>`
          :`<video id="plVid" playsinline preload="metadata" src="${esc(src)}" aria-label="${esc(E.vidName(play.title||E.epT,E.cuts[cut]))}" aria-describedby="plTr">${vttSrc?`<track kind="captions" srclang="en" label="English" src="${esc(vttSrc)}"${PL.cc?' default':''}>`:''}</video>`}</div>
        <button type="button" class="pl-z1 hidden" id="plZ1" data-pl="z1" aria-label="${esc(E.z1L)}" title="${esc(E.z1L)} (0)"><span aria-hidden="true">⟲ 1×</span></button>
        <p class="pl-cc hidden" id="plCC" aria-hidden="true"></p>
        <div class="pl-primer hidden" id="plPrimer"></div>
        <section class="pl-panel hidden" id="plPanel" aria-labelledby="plPanT"></section>
      </div>
      <div class="pl-ctl" id="plCtl">
        <div class="pl-bar"><button type="button" class="btn pri icon" data-pl="play" id="plPlay" aria-label="${esc(E.play)}">▶</button>
          <div class="pl-scrub"><input type="range" id="plRange" min="0" max="${play.duration}" step="1" value="0" aria-label="${esc(E.seekL)}" aria-valuetext="0:00"><span class="pl-ticks" aria-hidden="true">${ticks}</span></div>
          <span class="mono sm pl-time" id="plTime">0:00 / ${plFmt(play.duration)}</span></div>
        <div class="row pl-acts">${N?`<button type="button" class="btn" data-pl="replay" aria-keyshortcuts="Shift+ArrowLeft">${esc(E.replay)}</button>`:''}
          ${short||!(vttSrc||fx)?'':`<button type="button" class="btn" data-pl="cc" aria-pressed="${PL.cc}" aria-keyshortcuts="C">${esc(E.cc)}</button>`}
          ${(play.ideas||[]).length?`<button type="button" class="btn" id="plParts" data-gn="now" aria-haspopup="dialog">${esc(STR.gn.partsB)}</button>`:''}
          <button type="button" class="btn" data-pl="fs" aria-keyshortcuts="F">${esc(E.fs)}</button>
          <button type="button" class="btn" data-pl="fix" aria-expanded="false" aria-controls="plFix">${esc(E.fixB)}</button>
          ${editBtn('play file',ep+' '+cut,fx?CONFIG.player.fixture.replace('%e',ep).replace('%c',cut):CONFIG.player.dir+ep+'/play/'+cut+'-v'+play.version+'.json')}</div>
        <form class="card pl-fix hidden" id="plFix"><label class="sm" for="plFixN">${esc(E.fixLead)}</label><textarea id="plFixN" rows="3" maxlength="1500" aria-describedby="plFixW"></textarea>
          <p class="xs mut" id="plFixW"></p><div class="row"><button type="submit" class="btn pri">${esc(E.fixSend)}</button><button type="button" class="btn" data-pl="fixx">${esc(E.fixCancel)}</button></div></form>
      </div>
      <section class="card pl-end hidden" id="plEnd" aria-labelledby="plEndT"></section>
     </div>
     <aside class="pl-side" aria-labelledby="plTrT"><h2 class="ln-h" id="plTrT">${esc(E.trT)}</h2><div class="pl-tr" id="plTr">${plTranscript(play)}</div>
       ${short?'':`<p class="xs mut">${esc(motionReduced()?E.rmNote:E.noAuto)}</p>`}${plAboutHtml(play)}</aside>
    </div><p class="sr" id="plLive" role="status" aria-live="polite"></p>`;
  ROUTE.crumbs=[{label:E.title,hash:'lessons'},{label:play.title||E.epT}];syncShell();   // SFB: the trail and the tab say the episode's name
  const m=fx?new PlFake(play.duration):$('#plVid');PL.media=m;
  ['play','pause','ended'].forEach(n=>m.addEventListener(n,()=>{plUi(true);if(n==='play'){plEnd(false);PL.from=m.currentTime;plWatch();}if(n==='pause')plSave();if(n==='ended')plEnd(true);}));
  m.addEventListener('timeupdate',()=>{plUi(false);if(document.hidden&&!m.paused)plFrame(m.currentTime);});   // frame callbacks stop in a hidden tab: timeupdate still stops at an idea break
  m.addEventListener('seeked',()=>{plUi(true);if(m.currentTime<play.duration-0.5)plEnd(false);});
  if(!fx){m.addEventListener('loadedmetadata',()=>plCcApply());m.addEventListener('error',()=>{PL.err='video: '+(m.error&&m.error.code);plLive(E.vidErr);});}
  /* where to start: &t= · &idea= · the saved idea (resume at the start of the idea) */
  let t0=plResumeT(play,plPlace(play,S,prevCut));if(ROUTE.idea){const d=(play.ideas||[]).find(x=>x.id===ROUTE.idea||x.id.endsWith('.'+ROUTE.idea));if(d)t0=d.start;}
  if(ROUTE.t!=null)t0=Math.min(play.duration,ROUTE.t);
  plSeek(t0);plCcApply();
  const atEnd=FLAGS.test&&ROUTE.at==='end';if(atEnd)plSeek(play.duration);
  if(FLAGS.test&&ROUTE.at&&!atEnd){const st=PL.stops.find(s=>s.kind===(ROUTE.at==='check'?'check':'break')&&(ROUTE.at==='check'||!ROUTE.idea||s.id===(plIdeaOf(ROUTE.idea)||{}).id))||PL.stops.find(s=>s.kind===(ROUTE.at==='check'?'check':'break'));
    if(st){plSeek(st.at);plStopHere(st,st.at);}}   // layout-check: open the panel / a Check without playing
  plZInput($('#plView'));plZApply();
  if(document.activeElement===document.body&&!PL.open){const h=$('#plT');scrollTo(0,0);if(h)h.focus({preventScroll:true});}   // WEN (G-A11y): the page is drawn after render() placed the focus: start at its top, on the title (the old page's scroll put the video off a phone screen); never takes focus from a control
  plUi(true);if(atEnd)plEnd(true).then(()=>{window.PL_READY=ROUTE.raw;});else window.PL_READY=ROUTE.raw;
}
const plIdeaOf=q=>(PL.play&&PL.play.ideas||[]).find(x=>x.id===q||x.id.endsWith('.'+q));
function plLineHtml(play,l){if(plHidden(play,l))return `<i class="mut">${esc(STR.player.trHidden)}</i>`;const raw=l.text,rg=[];(play.labels||[]).filter(x=>x.t>=l.start-0.5&&x.t<=l.end+0.5).forEach(x=>{const mm=new RegExp('\\b'+x.term.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'\\b','i').exec(raw);if(mm&&!rg.some(r=>mm.index<r[1]&&r[0]<mm.index+mm[0].length))rg.push([mm.index,mm.index+mm[0].length]);});
    rg.sort((p,q)=>p[0]-q[0]);let h='',i=0;for(const [a,b] of rg){h+=esc(raw.slice(i,a))+'<b>'+esc(raw.slice(a,b))+'</b>';i=b;}return h+esc(raw.slice(i));}   // match on the raw words, escape the pieces   // visual-style §10: a label's term bold at its time
function plTranscript(play){const E=STR.player,I=play.ideas||[],L=play.lines||[];
  const bold=l=>plLineHtml(play,l);
  if(!I.length)return `<ol class="pl-lines">${L.map(l=>`<li data-l="${esc(l.id)}">${bold(l)}</li>`).join('')}</ol>`;
  return I.map((d,k)=>`<section class="pl-grp" data-k="${k}"><h3 class="pl-gh"><button type="button" class="lrow" data-pl="jump" data-k="${k}"><span class="mono xs mut">${plFmt(d.start)}</span> <span class="nm">${esc(E.ideaN(k+1,I.length))} · ${esc(d.title)}</span></button>${editBtn('idea',d.id,'content/E/episodes/'+play.episode+'/script.json (ideas) → play file')}</h3>
    <ol class="pl-lines">${L.filter(l=>l.idea===d.id).map(l=>`<li data-l="${esc(l.id)}">${bold(l)}</li>`).join('')}</ol></section>`).join('');}

/* S1E05L: what the video is based on, what is simplified, the AI voice — the release's public text (play file `about`, optional; EDIT: ABOUT in tools/episode/<ep>_data.py) */
const plAboutHtml=play=>{const A=(Array.isArray(play.about)?play.about:[]).filter(x=>typeof x==='string'&&x);return A.length?`<section class="pl-about" aria-labelledby="plAbT"><h2 class="ln-h" id="plAbT">${esc(STR.player.aboutT)}</h2>${A.map(x=>`<p class="sm">${esc(x)}</p>`).join('')}${editBtn('about',play.episode,'tools/episode/'+play.episode.toLowerCase()+'_data.py (ABOUT) → play file')}</section>`:'';};

/* ---------- clock + stops ---------- */
/* L3F (G-Learn): the transcript never shows a Check's answer line before you answer, skip or play past it (it sits right under the question on a tablet) */
const plHidden=(play,l)=>(play.checks||[]).some(c=>c.reveal_at===l.start&&!PL.shown.has(c.line));
function plReveal(f){const play=PL.play;(play&&play.checks||[]).forEach(c=>{if(PL.shown.has(c.line)||!f(c))return;PL.shown.add(c.line);
  const l=(play.lines||[]).find(x=>x.start===c.reveal_at),li=l&&[...$$('#plTr [data-l]')].find(x=>x.dataset.l===l.id);if(li)li.innerHTML=plLineHtml(play,l);});}
function plAlive(){return !!(PL.el&&document.contains(PL.el)&&ROUTE.name==='ep');}
function plStop(){const m=PL.media;if(m){try{m.pause();}catch(_){}if(m.cancelVideoFrameCallback&&PL.vfc)try{m.cancelVideoFrameCallback(PL.vfc);}catch(_){}}
  cancelAnimationFrame(PL.raf);PL.media=null;PL.el=null;PL.open=null;}
function plSeek(t){const m=PL.media;if(!m)return;t=Math.max(0,Math.min(PL.play.duration,t));
  if(PL.fake)m.seek(t);else m.currentTime=t;PL.from=t-1e-3*2;   // a seek re-arms every stop after t (and one exactly at t)
  if(Math.abs(t-(PL.stopAt||-9))>0.01)plPanel(null);plUi(true);}
function plWatch(){const m=PL.media;if(!m||m.paused)return;if(m.cancelVideoFrameCallback&&PL.vfc)try{m.cancelVideoFrameCallback(PL.vfc);}catch(_){}cancelAnimationFrame(PL.raf);   // one chain only
  if(typeof m.requestVideoFrameCallback==='function'){const cb=(now,meta)=>{if(!plAlive()||PL.media!==m)return;plFrame(meta&&meta.mediaTime!=null?meta.mediaTime:m.currentTime);if(!m.paused)PL.vfc=m.requestVideoFrameCallback(cb);};PL.vfc=m.requestVideoFrameCallback(cb);}
  else{const f=()=>{if(!plAlive()||PL.media!==m||m.paused)return;plFrame(m.currentTime);PL.raf=requestAnimationFrame(f);};PL.raf=requestAnimationFrame(f);}}   // old Android: rAF fallback (L3 risk)
function plFrame(t){const m=PL.media;if(m&&(m.seeking||Math.abs(t-m.currentTime)>0.25))return;   // a frame from before a seek: never a stop
  const s=plHit(PL.stops,PL.from,t,CONFIG.player.fps);plPrimerUi(t);if(s)plStopHere(s,t);}
function plStopHere(s,t){const m=PL.media;m.pause();PL.delta=+(t-s.at).toFixed(3);   // Δ = how far past pause_at the frame was when seen (≤ 1 frame), then the held frame is pause_at itself
  if(PL.fake)m.seek(s.at);else m.currentTime=s.at;PL.from=s.at;PL.stopAt=s.at;plPanel(s);
  const S=plSv(PL.ep);if(s.kind==='break'){const d=PL.play.ideas[s.k];S.reach[d.id]=(S.reach[d.id]||0)+1;S.idea=(PL.play.ideas[s.k+1]||d).id;}plSave();
  dlog('player','stop',s.kind,s.id,'at',s.at,'Δ',PL.delta);}
function plSave(){if(!PL.play||!PL.media)return;const S=plSv(PL.ep),k=plIdeaAt(PL.play,PL.media.currentTime);S.cut=PL.cut;S.v=PL.play.version;S.t=+PL.media.currentTime.toFixed(2);
  const own=(PL.play.ideas||[]).some(d=>d.id===S.idea);if(k>=0&&!(PL.open&&PL.open.kind==='break'))S.idea=PL.play.ideas[k].id;else if(k<0||!own)S.idea='';   // a Short has no ideas: never keep another version's
  S.tt=Date.now();S.at[PL.cut]={idea:S.idea,t:S.t,v:S.v,tt:S.tt};stSave();}

/* ---------- panel (idea break · in-video Check) ---------- */
function plPanel(s){const p=$('#plPanel'),E=STR.player,was=!!PL.open;PL.open=s;if(!p)return;const st=$('#plStage');
  st&&st.classList.toggle('pl-held',!!s);if(!s&&st)st.classList.remove('pl-left');st&&st.classList.toggle('pl-tapping',!!(s&&s.kind==='check'&&s.c.kind==='spatial'));
  if(!s){p.classList.add('hidden');p.innerHTML='';PL.stopAt=null;plCcApply();
    if(was&&st&&!document.fullscreenElement){if(st.getBoundingClientRect().top<(parseFloat(getComputedStyle(st).scrollMarginTop)||0)-1)st.scrollIntoView({block:'start',behavior:'instant'});const pb=$('#plPlay');pb&&pb.scrollIntoView({block:'nearest',behavior:'instant'});}return;}   // LAT (G-A11y): the question closes → the video comes back into view, and Play (it takes the focus) with it
  const play=PL.play,I=play.ideas||[];let h;
  if(s.kind==='break'){const d=I[s.k],nx=I[s.k+1];
    h=`<div class="grip" aria-hidden="true"><span></span></div><p class="xs mut pl-q">${esc(play.question)}</p>
      <p class="sm pl-done">${esc(E.done(s.k+1,I.length))}</p><h2 id="plPanT">${esc(d.title)}</h2><p class="sm pl-recall">${esc(E.recall)}</p>${d.next_q?`<p class="pl-nq">${esc(d.next_q)}</p>`:''}
      <div class="row pl-pacts"><button type="button" class="btn pri" data-pl="next" id="plNext" aria-keyshortcuts="N ArrowRight">${esc(nx?E.next:E.toEnd)}</button>
      <button type="button" class="btn" data-pl="replay" aria-keyshortcuts="Shift+ArrowLeft">${esc(E.replay)}</button>
      ${plCardId(d.check_by)?`<a class="btn" href="#card=${esc(d.check_by)}" data-pl="cy">${esc(E.checkY)}</a>`:''}${editBtn('idea',d.id,'content/E/episodes/'+play.episode+'/script.json (ideas) → play file')}</div>`;
    plLive(E.liveDone(s.k+1,I.length,d.title));}
  else{const c=s.c,sv=plSv(PL.ep).checks[c.line];
    h=`<div class="grip" aria-hidden="true"><span></span></div><p class="xs mut">${esc(E.checkT)}</p><h2 id="plPanT">${esc(c.panel||c.prompt)}</h2>
      ${c.kind==='spatial'?`<p class="sm pl-taph">${esc(E.tapHint)}</p>`:''}
      <div class="pl-chips" role="group" aria-labelledby="plPanT">${c.options.map((o,i)=>`<button type="button" class="btn" data-pl="ans" data-i="${i}">${esc(o)}</button>`).join('')}</div>
      <div id="plWhy" role="status"></div>
      <div class="row pl-pacts"><button type="button" class="btn" data-pl="next" id="plNext">${esc(E.showMe)}</button>${c.kind==='spatial'&&DEV.cls==='dev-p'?`<button type="button" class="btn" data-pl="fs">${esc(E.tapFs)}</button>`:''}${editBtn('check',c.line,'content/E/episodes/'+play.episode+'/video-checks.json (tools/episode/'+play.episode.toLowerCase()+'_data.py VCHECKS)')}</div>
      ${sv?`<p class="xs mut">${esc(E.before(sv.ok,sv.n))}</p>`:''}`;
    plLive(E.liveCheck(c.panel||c.prompt));}
  p.innerHTML=h;p.classList.remove('hidden');plCcApply();
  const bx=s.kind==='check'&&s.c.region&&s.c.region.box;st&&st.classList.toggle('pl-left',!!bx&&bx[0]+bx[2]>1);   // the panel moves to the side away from the tap box
  const inflow=getComputedStyle(p).position==='static',sm=motionReduced()||(FLAGS.test&&ROUTE.at)?'auto':'smooth';   // G-Art: the panel's actions on screen (in-flow sheet) or the stage at the top (phone landscape)
  if(inflow&&st&&(bx||DEV.cls!=='dev-tp'))st.scrollIntoView({block:'start',behavior:sm});   // L3F: a tap Check needs the whole picture on screen, the panel follows under it (LAT: every panel on a phone, so the pinned video never covers the question)
  else if(inflow)p.scrollIntoView({block:'nearest',behavior:sm});else if(DEV.cls==='dev-pl'&&st)st.scrollIntoView({block:'start',behavior:sm});
  if(!(FLAGS.test&&ROUTE.at)){const n=s.kind==='check'?$('#plPanel [data-pl=ans]'):$('#plNext');n&&n.focus({preventScroll:true});}}
/* a spatial Check's tap in picture units → the option tapped; -1 = a miss (one box only); null = not on any layer, so not an answer (region.layers) */
function plTapOpt(c,x,y){const inb=b=>x>=b[0]&&x<=b[2]&&y>=b[1]&&y<=b[3],L=c.region.layers;if(!L)return inb(c.region.box)?c.answer:-1;const h=L.find(l=>inb(l.box));return h?h.option:null;}
function plAnswer(i,how){const s=PL.open;if(!s||s.kind!=='check'||$('#plPanel [data-pl=ans][aria-disabled=true]'))return;   // answered once
  const c=s.c,ok=i===c.answer,E=STR.player;
  plSaveCheck(PL.ep,c.line,i,ok);plReveal(x=>x.line===c.line);
  $$('#plPanel [data-pl=ans]').forEach(b=>{const k=+b.dataset.i;b.setAttribute('aria-disabled','true');b.classList.toggle('ok',k===c.answer);b.classList.toggle('bad',k===i&&!ok);if(k===i)b.setAttribute('aria-pressed','true');
    const sr=[k===i?E.srYours:'',k===c.answer?E.srRight:''].filter(Boolean).join('');if(sr)b.insertAdjacentHTML('beforeend',`<span class="sr">${esc(sr)}</span>`);});
  const w=$('#plWhy');if(w)w.innerHTML=`<p class="sm"><b>${esc(ok?E.right:E.notQuite)}</b> ${esc(c.why)} <span class="mono xs mut">[${esc(c.cite)}]</span></p>`;
  const n=$('#plNext');if(n){n.textContent=E.seeReveal;n.focus();}dlog('player','check',c.line,how,i,ok);}
function plNext(){const s=PL.open,m=PL.media;if(!s||!m)return;if(s.kind==='check')plReveal(c=>c.line===s.c.line);plPanel(null);plFocusPlay();PL.from=s.at;m.play();}
function plFocusPlay(){const b=$('#plPlay');b&&b.focus({preventScroll:true});}   // a closing panel takes its focused button with it (G-A11y)
function plReplay(){const m=PL.media,play=PL.play;if(!m||!play||!(play.ideas||[]).length)return;
  const k=PL.open&&PL.open.kind==='break'?PL.open.k:Math.max(0,plIdeaAt(play,m.currentTime));const d=play.ideas[k];
  const S=plSv(PL.ep);S.replays[d.id]=(S.replays[d.id]||0)+1;stSave();const had=!!PL.open;plPanel(null);if(had)plFocusPlay();plSeek(d.start);m.play();plLive(STR.player.liveReplay(d.title));}

/* ---------- end of a video (S1E03L, D-153) ---------- */
/* the next published episode in release order; L = the published episodes [{ep, title, cuts}] (PL.watch) */
function plNextEp(ep,L){const O=CONFIG.player.order,i=O.indexOf(ep);return i<0?null:O.slice(i+1).map(e=>(L||[]).find(w=>w.ep===e)).find(Boolean)||null;}
/* the cut to open: the one asked for, else your Level's, else the General, else the first published */
function plCutFor(cuts,want){return [want,CONFIG.player.cutForLevel[state.settings.level],'general'].find(c=>cuts.includes(c))||cuts[0];}
function plEndHtml(play,L,bad){const E=STR.player,N=E.end,me=(L||[]).find(w=>w.ep===play.episode),nx=plNextEp(play.episode,L),ln=(ep,cut)=>esc(hashOf({name:'ep',id:ep,cut}));
  const longs=play.cut==='short'&&me?me.cuts.filter(c=>c!=='short'):[],full=longs.length?plCutFor(longs):null,nc=nx?plCutFor(nx.cuts,play.cut):null,card=((play.cards||{}).core||[])[0];
  const nm=play.title||(me&&me.title)||E.epT,nt=nx?nx.title||E.epT:'';
  const h=full?N.full:nx?N.next(nt):bad?'':N.last,lead=full?N.fullLead:nx||bad?'':N.lastLead;
  const nb=(pri,txt)=>`<a class="btn${pri?' pri':''}" href="#${ln(nx.ep,nc)}">${esc(txt)}</a>`;
  return {h,html:`${h?`<p class="xs mut">${esc(N.done(nm,E.cuts[play.cut]))}</p>`:''}<h2 id="plEndT">${esc(h||N.done(nm,E.cuts[play.cut]))}</h2>${lead?`<p class="sm">${esc(lead)}</p>`:''}
    <div class="row pl-pacts">${full?`<a class="btn pri" href="#${ln(play.episode,full)}">${esc(N.fullB(E.cuts[full]))}</a>`:nx?nb(true,N.watch(E.cuts[nc],nt)):''}
    ${full&&nx?nb(false,N.then(nt)+' ▸'):''}${plCardId(card)?`<a class="btn${full||nx?'':' pri'}" href="#card=${esc(card)}" aria-label="${esc(N.cardL)}">${esc(N.card)}</a>`:''}
    <button type="button" class="btn" data-pl="again">${esc(N.again)}</button>${editBtn('release order',play.episode,'src/js/02-config.js (CONFIG.player.order)')}</div>`};}
/* leave full screen, then wait for the page to be laid out again: the browser puts the old scroll place back after the change (G-Eng). Never blocks: gives up after 1 s */
function plFullOut(){if(!document.fullscreenElement)return Promise.resolve();
  return new Promise(ok=>{const done=()=>requestAnimationFrame(()=>requestAnimationFrame(ok));document.addEventListener('fullscreenchange',done,{once:true});setTimeout(ok,1000);document.exitFullscreen().catch(ok);});}
/* scroll the end card in, only when you are at the video (not while reading the transcript or a form), and only as far as the focused control stays on screen (G-A11y) */
function plEndScroll(x){const s=$('#plStage'),c=$('#plCtl'),a=document.activeElement;if(!s||!c||c.getBoundingClientRect().bottom<0||s.getBoundingClientRect().top>innerHeight)return;   // video + controls all off screen
  const cs=getComputedStyle(x),mt=parseFloat(cs.scrollMarginTop)||0,r=x.getBoundingClientRect();let d=Math.min(r.bottom+(parseFloat(cs.scrollMarginBottom)||0)-innerHeight,r.top-mt);
  if(a&&a!==document.body&&PL.el&&PL.el.contains(a)&&a.tabIndex>=0){if(a.closest('.pl-side,#plFix'))return;d=Math.min(d,a.getBoundingClientRect().top-mt);}   // tabIndex<0: the page title, not a control
  if(d>0)scrollBy({top:d,behavior:motionReduced()||(FLAGS.test&&ROUTE.at)?'auto':'smooth'});}
/* Watch again: bring the picture back into view, but never leave the focused Play button under the bar (short windows) */
function plAgainScroll(){const s=$('#plStage'),p=$('#plPlay'),x=$('#plEnd');if(!s||!p||!x)return;const top=parseFloat(getComputedStyle(s).scrollMarginTop)||0,bot=parseFloat(getComputedStyle(x).scrollMarginBottom)||0;
  const d=Math.max(Math.min(0,s.getBoundingClientRect().top-top),p.getBoundingClientRect().bottom+bot-innerHeight);if(Math.abs(d)>1)scrollBy({top:d,behavior:motionReduced()?'auto':'smooth'});}
/* reading the transcript while the card above it opens or closes: call before the change, call the result after → the line you are on stays put (measured after the browser's own scroll anchoring); false = focus is elsewhere */
function plKeepLine(){const a=document.activeElement;if(!a||!a.closest||!a.closest('.pl-side'))return ()=>false;const y=a.getBoundingClientRect().top;
  return ()=>{requestAnimationFrame(()=>requestAnimationFrame(()=>{if(document.activeElement===a)scrollBy({top:a.getBoundingClientRect().top-y,behavior:'instant'});}));return true;};}
function plEnd(on){const b=$('#plEnd');PL.atEnd=!!on;if(!on){if(b&&!b.classList.contains('hidden')){if(b.contains(document.activeElement))plFocusPlay();const keep=plKeepLine();b.classList.add('hidden');b.innerHTML='';keep();}return Promise.resolve();}
  const play=PL.play,out=plFullOut();   // the card is outside the full-screen picture
  let late=true;const wait=new Promise(ok=>setTimeout(ok,CONFIG.player.endWait));   // a hanging load never holds the card back
  return Promise.race([plEntryLoad().then(()=>{late=false;},()=>{}),wait]).then(()=>out).then(()=>plEndDraw(play,late||PL.watchBad));}
function plEndDraw(play,bad){const x=$('#plEnd');if(!plAlive()||!x||PL.play!==play||!PL.atEnd)return;
    const keep=plKeepLine();
    const r=pkLocked()?plEndHtml(play,null,true):plEndHtml(play,PL.watch,bad);x.innerHTML=r.html;x.classList.remove('hidden');
    if(!keep())plEndScroll(x);plLive(STR.player.end.live(play.title||STR.player.epT,r.h));   // focus stays where it was; nothing starts by itself
    dlog('player','end',play.episode,play.cut,'→',(plNextEp(play.episode,PL.watch)||{}).ep||'no next');}

/* ---------- UI updates ---------- */
function plUi(force){const m=PL.media,play=PL.play;if(!m||!play||!plAlive())return;const now=performance.now();if(!force&&now-PL.lastUi<200)return;PL.lastUi=now;
  const t=m.currentTime,E=STR.player,b=$('#plPlay'),r=$('#plRange');
  if(b){b.textContent=m.paused?'▶':'❚❚';b.setAttribute('aria-label',m.paused?E.play:E.pause);}
  if(r&&document.activeElement!==r){r.value=t;}if(r)r.setAttribute('aria-valuetext',plFmt(t)+' / '+plFmt(play.duration));
  const tm=$('#plTime');if(tm)tm.textContent=plFmt(t)+' / '+plFmt(play.duration);
  plReveal(c=>!m.paused&&t>=c.reveal_at);
  gnPillSoon();const k=plIdeaAt(play,t),line=(play.lines||[]).find(l=>t>=l.start&&t<l.end+0.4);
  $$('#plTr [data-l]').forEach(li=>li.classList.toggle('on',!!line&&li.dataset.l===line.id));
  if(k!==PL.lastK){PL.lastK=k;const sd=$('.pl-side'),g0=$('#plTr .pl-grp[data-k="'+k+'"]');if(sd&&g0&&getComputedStyle(sd).overflowY!=='visible')sd.scrollTo({top:Math.max(0,g0.offsetTop-8),behavior:'auto'});}   // the rail keeps the current idea in view (G-Art NIT)
  $$('#plTr .pl-grp').forEach(g=>{const on=+g.dataset.k===k;g.classList.toggle('on',on);const jb=g.querySelector('[data-pl=jump]');if(jb){if(on)jb.setAttribute('aria-current','true');else jb.removeAttribute('aria-current');}});$$('#plStage ~ .pl-ctl .pl-tick,#plCtl .pl-tick').forEach(x=>x.classList.toggle('on',+x.dataset.k<=k));
  if(PL.fake){const ft=$('#plFakeT'),fi=$('#plFakeI');if(ft)ft.textContent=plFmt(t)+' / '+plFmt(play.duration);if(fi)fi.textContent=k>=0?E.ideaN(k+1,play.ideas.length)+' · '+play.ideas[k].title:'';}
  const cc=$('#plCC');if(cc){const on=(PL.fake||PL.z.s>1.001)&&PL.cc&&!PL.open&&!!line&&play.cut!=='short';cc.classList.toggle('hidden',!on);cc.textContent=on?line.text:'';}
  plPrimerUi(t);
  if(dbgOn('player'))DBG.player=plDbgLine();
  if(force||now-(PL.tick||0)>5000){PL.tick=now;if(!m.paused)plSave();}}
function plPrimerUi(t){const P=PL.play&&PL.play.primer,box=$('#plPrimer');if(!box)return;const on=!!P&&t>=P.start-0.05&&t<P.end&&!PL.open;
  if(!on){if(!box.classList.contains('hidden')){box.classList.add('hidden');box.innerHTML='';}return;}
  if(!box.classList.contains('hidden'))return;const E=STR.player;
  box.innerHTML=`<p class="xs">${esc(E.primerT)}</p><div class="pl-pchips">${P.parts.map(q=>`<a class="btn sm" href="#card=${esc(q.card)}">${esc(q.term)}</a>`).join('')}</div>${plCanSkip(PL.play)?`<button type="button" class="btn pri sm" data-pl="skip">${esc(E.skip)}</button>`:''}`;
  box.classList.remove('hidden');plLive(E.primerT+(plCanSkip(PL.play)?' '+E.skip:''));}
function plCcApply(){const m=PL.media;if(!m||PL.fake)return;const on=PL.cc&&!PL.open&&!(PL.z&&PL.z.s>1.001);for(const tr of m.textTracks||[])tr.mode=on?'showing':'hidden';}
function plLive(s){const l=$('#plLive');if(l){l.textContent='';setTimeout(()=>{l.textContent=s;},30);}}
function plDbgLine(){const m=PL.media,p=PL.play;if(!m||!p)return '';let buf=0;try{const b=m.buffered;for(let i=0;i<b.length;i++)if(b.start(i)<=m.currentTime&&m.currentTime<=b.end(i))buf=b.end(i)-m.currentTime;}catch(_){}
  const k=plIdeaAt(p,m.currentTime),nx=PL.stops.find(s=>s.at>m.currentTime+1e-3);
  return ['player '+p.cut+' v'+(p.version||'fx')+' · '+(PL.fake?'fake clock':'video')+' · pace '+plPace(p)+' · host '+PL.host,
    'idea   '+(k>=0?p.ideas[k].id:'—')+' · next stop '+(nx?nx.kind+' '+nx.id+' @ '+nx.at:'—')+' · last Δ '+(PL.delta==null?'—':PL.delta+' s')+' · rVFC '+(typeof m.requestVideoFrameCallback==='function'),
    'rung   '+(p.media&&p.media.rungs&&p.media.rungs[0]?p.media.rungs[0].rung:'—')+' · buffered '+buf.toFixed(1)+' s · up next '+((plNextEp(p.episode,PL.watch)||{}).ep||'—')+' · about '+(document.querySelectorAll('#pl .pl-about p').length||'none')].join('\n');}

/* ---------- events ---------- */
document.addEventListener('click',e=>{const b=e.target.closest('[data-pl]');
  if(!b){const st=e.target.closest('#plStage');if(st&&PL.open&&PL.open.kind==='check'&&PL.open.c.kind==='spatial'&&!e.target.closest('#plPanel,#plPrimer')){   // spatial Check: a tap on the held frame
      const c=PL.open.c,q=plPic(),bx=c.region&&c.region.box;if(!q||!bx)return;const {x,y}=plZTap(PL.z,q,(e.clientX-q.fr.left)/q.fr.width,(e.clientY-q.fr.top)/q.fr.height);   // VPZ: through the zoom
      if(x<0||x>1||y<0||y>1){dlog('player','tap off the picture',x.toFixed(3),y.toFixed(3));return;}   // a stray tap (letterbox, panel edge) is not an answer
      const o=plTapOpt(c,x,y);if(o===null){dlog('player','tap on no layer',x.toFixed(3),y.toFixed(3));const w=$('#plWhy');if(w&&!$('#plPanel [data-pl=ans][aria-disabled=true]'))w.innerHTML=`<p class="sm">${esc(STR.player.tapMiss)}</p>`;return;}   // in the panel, not a toast: a toast is outside the full-screen stage
      plAnswer(o,'tap '+x.toFixed(3)+','+y.toFixed(3));}
    return;}
  if(!PL.play)return;const a=b.dataset.pl,m=PL.media,E=STR.player;
  if(a==='play'){if(!m)return;if(m.paused){if(PL.open)plNext();else m.play();}else m.pause();return;}
  if(a==='next'){plNext();return;}
  if(a==='replay'){plReplay();return;}
  if(a==='again'){if(!m)return;plEnd(false);plFocusPlay();plSeek(0);plLive('');plAgainScroll();m.play();return;}
  if(a==='ans'){plAnswer(+b.dataset.i,'chip');return;}
  if(a==='skip'){const S=plSv(PL.ep);S.skippedPrimer=Date.now();stSave();plSeek(PL.play.primer.end);plLive(E.liveSkip);return;}
  if(a==='jump'){const d=PL.play.ideas[+b.dataset.k];if(d){plSeek(d.start);ROUTE.idea=d.id;delete ROUTE.t;delete ROUTE.at;plAddr();}return;}
  if(a==='cc'){PL.cc=!PL.cc;state.settings.cc=PL.cc;state.settings.t=Date.now();stSave();b.setAttribute('aria-pressed',PL.cc);plCcApply();plUi(true);return;}
  if(a==='fs'){plFull();return;}
  if(a==='z1'){plZSet({s:1,x:0,y:0});plFocusPlay();return;}
  if(a==='cut'){go({name:'ep',id:PL.ep,cut:b.dataset.c,pk:ROUTE.pk},{replace:true});return;}
  if(a==='pace'){state.settings.pace=b.dataset.p;state.settings.t=Date.now();stSave();const t=m?m.currentTime:0;go({name:'ep',id:PL.ep,cut:PL.cut,t:+t.toFixed(1),pk:ROUTE.pk},{replace:true});return;}
  if(a==='fix'){const f=$('#plFix');if(!f)return;const on=f.classList.toggle('hidden');b.setAttribute('aria-expanded',!on);if(!on){if(m)m.pause();$('#plFixW').textContent=plWhere();$('#plFixN').focus();}return;}
  if(a==='fixx'){const f=$('#plFix');f&&f.classList.add('hidden');const fb=$('[data-pl=fix]');if(fb){fb.setAttribute('aria-expanded','false');fb.focus();}return;}
});
document.addEventListener('submit',e=>{if(e.target.id!=='plFix')return;e.preventDefault();if(!PL.play)return;
  const note=$('#plFixN').value.trim(),where=plWhere(),u=rvFormUrl(null,null,{kind:'other',title:'[player] '+where,note:(note||STR.player.fixNone)+'\n\n'+where,where});   // H2 General feedback form: the same builder as every review link (PRI fixes cover it)
  window.open(u,'_blank','noopener');toast(STR.player.fixSent);$('#plFix').classList.add('hidden');const fb=$('[data-pl=fix]');if(fb){fb.setAttribute('aria-expanded','false');fb.focus();}dlog('player','fix-it',where);});
function plWhere(){const p=PL.play,m=PL.media;if(!p||!m)return '';const k=plIdeaAt(p,m.currentTime);
  return `${p.episode} · ${STR.player.cuts[p.cut]} · v${p.version||'fixture'} · ${plFmt(m.currentTime)} (${m.currentTime.toFixed(1)} s)${k>=0?' · '+p.ideas[k].id+' '+p.ideas[k].title:''} · app v${APP.v}`;}
document.addEventListener('input',e=>{if(e.target.id!=='plRange'||!PL.media)return;plSeek(+e.target.value);});
document.addEventListener('pointermove',e=>{const r=e.target.id==='plRange'?e.target:null;if(!r||!PL.play||!(PL.play.ideas||[]).length)return;   // desktop: hover shows the idea title
  const q=r.getBoundingClientRect(),t=(e.clientX-q.left)/q.width*PL.play.duration,k=plIdeaAt(PL.play,t);r.title=k>=0?STR.player.ideaN(k+1,PL.play.ideas.length)+' · '+PL.play.ideas[k].title:'';},{passive:true});
document.addEventListener('keydown',e=>{if(ROUTE.name!=='ep'||!PL.media||e.ctrlKey||e.metaKey||e.altKey)return;const tg=e.target;
  if(tg&&tg.matches&&tg.matches('input:not([type=range]),textarea,select')||$('dialog[open]'))return;
  if(tg&&tg!==document.body&&!(tg.closest&&tg.closest('#pl')))return;   // single keys act only inside the player (WCAG 2.1.4)
  const m=PL.media,k=e.key,brk=PL.open&&PL.open.kind==='break',chk=PL.open&&PL.open.kind==='check',btn=tg&&tg.matches&&tg.matches('button,a');
  if(chk&&(k==='ArrowLeft'||k==='ArrowRight'||k==='ArrowUp'||k==='ArrowDown')&&tg.closest&&tg.closest('#plPanel .pl-chips')){e.preventDefault();   // arrows move between the chips; a Check never closes by itself
    const cs=[...$$('#plPanel [data-pl=ans]')],i=cs.indexOf(tg),d=k==='ArrowLeft'||k==='ArrowUp'?-1:1;if(i>=0)cs[(i+d+cs.length)%cs.length].focus();return;}
  if(k==='+'||k==='='){e.preventDefault();plZKey(1.25);return;}if(k==='-'){e.preventDefault();plZKey(0.8);return;}if(k==='0'&&PL.z.s>1.001){e.preventDefault();plZSet({s:1,x:0,y:0});return;}   // VPZ: zoom keys, about the centre (focus moves only if the focused chip/frame hides — plZApply, G-A11y #3)
  if(tg.id==='plView'&&PL.z.s>1.001&&k.startsWith('Arrow')){e.preventDefault();const d=CONFIG.player.zoom.keyStep;plZSet({...PL.z,x:PL.z.x+(k==='ArrowLeft'?-d:k==='ArrowRight'?d:0),y:PL.z.y+(k==='ArrowUp'?-d:k==='ArrowDown'?d:0)});return;}   // the focused, zoomed picture: plain arrows move it that way, as a drag does (the viewer needs Shift: its plain arrows turn)
  if(chk&&(k==='ArrowLeft'||k==='ArrowRight'))return;
  if(tg.id==='plRange'&&(k==='ArrowLeft'||k==='ArrowRight')){e.preventDefault();plSeek(m.currentTime+(k==='ArrowLeft'?-1:1)*CONFIG.player.seekS);return;}
  if(tg.id==='plRange'&&(k==='PageUp'||k==='PageDown')&&(PL.play.ideas||[]).length){e.preventDefault();const I=PL.play.ideas,j=Math.max(0,plIdeaAt(PL.play,m.currentTime))+(k==='PageUp'?-1:1);if(I[j])plSeek(I[j].start);return;}
  if((k===' '&&!btn)||k==='k'||k==='K'){e.preventDefault();$('#plPlay').click();return;}
  if((k==='n'||k==='N'||(k==='ArrowRight'&&!e.shiftKey))&&PL.open){e.preventDefault();plNext();return;}
  if(k==='ArrowLeft'&&e.shiftKey){e.preventDefault();plReplay();return;}
  if((k==='ArrowLeft'||k==='ArrowRight')&&!brk&&tg.id!=='plRange'){e.preventDefault();plSeek(m.currentTime+(k==='ArrowLeft'?-1:1)*CONFIG.player.seekS);return;}
  if(k==='c'||k==='C'){const b=$('[data-pl=cc]');b&&b.click();return;}
  if(k==='f'||k==='F'){plFull();return;}
  if(k==='Escape'&&PL.open){e.preventDefault();plPanel(null);plFocusPlay();}});
function plFull(){const st=$('#plStage');if(!st)return;if(document.fullscreenElement){document.exitFullscreen().catch(()=>{});return;}
  (st.requestFullscreen?st.requestFullscreen():Promise.reject()).then(()=>{try{if(PL.cut!=='short')screen.orientation.lock('landscape').catch(()=>{});}catch(_){}}).catch(()=>toast(STR.player.fsNo));}
addEventListener('hashchange',()=>{if(PL.media&&!/^#?ep=/.test(location.hash))plSave(),plStop();});   // leaving the player: no clock or frame chain left running
/* the picture's box on screen: the video (or fake stage) minus its letterbox — a spatial Check's tap box is in picture units */
function plPic(){const el=$('#plView');if(!el)return null;const r=el.getBoundingClientRect(),v=$('#plVid');   // VPZ: the frame (never transformed); the picture box in frame units, at 1×
  const ar=v&&v.videoWidth?v.videoWidth/v.videoHeight:(PL.cut==='short'?9/16:16/9);if(!r.width||!r.height)return null;
  let w=r.width,h=r.height;if(w/h>ar)w=h*ar;else h=w/ar;return {fr:r,left:(r.width-w)/2/r.width,top:(r.height-h)/2/r.height,width:w/r.width,height:h/r.height};}
/* VPZ (D-136, VPZ.q1): zoom + move the picture — pinch, Ctrl+scroll (plain scroll once zoomed), double-tap (2× about the point; at > 1× back to 1×),
   one finger / mouse drag moves when zoomed (no turn in a video), keys + − 0 and arrows on the focused picture. Zoom stays through play and pause;
   captions, primer, panel and the 1× chip are outside the frame, unzoomed. A spatial Check: taps answer, so double-tap zoom is off (pinch / scroll stay) */
function plZSet(z,say){const was=PL.z.s;PL.z=plZClamp(z);plZApply();const on=PL.z.s>1.001;
  if(say||(was>1.001)!==on)plLive(on?STR.player.zoomed(PL.z.s):STR.player.zoomOff);
  dlog('player','zoom',PL.z.s.toFixed(2),'origin',(-PL.z.x).toFixed(3)+','+(-PL.z.y).toFixed(3));}
function plZApply(){const v=$('#plView'),el=v&&v.firstElementChild,b=$('#plZ1'),z=PL.z,on=z.s>1.001;if(!v||!el)return;
  el.style.transform=on?`translate(${(z.x*100).toFixed(3)}%,${(z.y*100).toFixed(3)}%) scale(${z.s.toFixed(4)})`:'';   // % of the element = of the frame: a resize or rotate keeps the same view
  v.classList.toggle('zoomed',on);if(on)v.tabIndex=0;else v.removeAttribute('tabindex');if(b)b.classList.toggle('hidden',!on);
  if(!on&&(document.activeElement===v||document.activeElement===b))plFocusPlay();if(PL.zOn!==on){PL.zOn=on;plCcApply();plUi(true);}}   // G-Eng #4: captions switch only when 1× is crossed — no forced UI pass (and save) on every pinch move   // G-A11y #2: a hiding chip or frame hands focus to Play
function plZInput(v){if(!v)return;const C=CONFIG.player.zoom,P=new Map();let tap=null;
  const at=(e,r)=>[(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height];
  v.addEventListener('pointerdown',e=>{if(e.pointerType==='mouse'&&e.button!==0)return;if(!P.size)PL.zMoved=false;P.set(e.pointerId,{x:e.clientX,y:e.clientY,x0:e.clientX,y0:e.clientY});
    if(PL.z.s>1.001||P.size>1)try{v.setPointerCapture(e.pointerId);}catch(_){}});
  v.addEventListener('pointermove',e=>{const p=P.get(e.pointerId);if(!p)return;const r=v.getBoundingClientRect();if(!r.width)return;
    if(P.size===1&&PL.z.s>1.001){if(!PL.zMoved&&Math.hypot(e.clientX-p.x0,e.clientY-p.y0)>C.dragPx)PL.zMoved=true;if(PL.zMoved)plZSet({...PL.z,x:PL.z.x+(e.clientX-p.x)/r.width,y:PL.z.y+(e.clientY-p.y)/r.height});}
    else if(P.size===2){const o=[...P.entries()].find(([k])=>k!==e.pointerId)[1],d0=Math.hypot(p.x-o.x,p.y-o.y),d1=Math.hypot(e.clientX-o.x,e.clientY-o.y);PL.zMoved=true;
      let z={...PL.z,x:PL.z.x+(e.clientX-p.x)/2/r.width,y:PL.z.y+(e.clientY-p.y)/2/r.height};if(d0>10)z=plZAt(z,d1/d0,((e.clientX+o.x)/2-r.left)/r.width,((e.clientY+o.y)/2-r.top)/r.height,C.max);plZSet(z);}
    p.x=e.clientX;p.y=e.clientY;});
  const up=e=>{const p=P.get(e.pointerId);P.delete(e.pointerId);if(!p||e.type!=='pointerup'||P.size||PL.zMoved)return;   // a drag or pinch is never a tap
    const now=performance.now();if(tap&&now-tap.t<C.tapMs&&Math.hypot(e.clientX-tap.x,e.clientY-tap.y)<C.tapPx){tap=null;
      if(PL.open&&PL.open.kind==='check'&&PL.open.c.kind==='spatial')return;const r=v.getBoundingClientRect();
      if(PL.z.s>1.001)plZSet({s:1,x:0,y:0});else{const [x,y]=at(e,r),s=Math.min(C.max,C.dbl);plZSet({s,x:0.5-x*s,y:0.5-y*s});}}   // 2× with the tapped point brought to the centre (G-A11y #4: a one-pointer way to reach any part — no drag)
    else tap={t:now,x:e.clientX,y:e.clientY};};
  v.addEventListener('pointerup',up);v.addEventListener('pointercancel',up);
  const two=e=>{if(e.touches&&e.touches.length>1&&e.cancelable)e.preventDefault();};v.addEventListener('touchstart',two,{passive:false});v.addEventListener('touchmove',two,{passive:false});   // G-Eng #5: at 1× the page keeps one-finger scroll, but a pinch is never taken over by the browser (no pointercancel mid-pinch)
  v.addEventListener('click',e=>{if(PL.zMoved){PL.zMoved=false;e.stopPropagation();}},true);   // the click after a drag is not a spatial-Check tap
  v.addEventListener('wheel',e=>{if(!e.ctrlKey&&PL.z.s<=1.001)return;e.preventDefault();const r=v.getBoundingClientRect(),[x,y]=at(e,r);plZSet(plZAt(PL.z,Math.exp(-e.deltaY*0.0015),x,y,C.max));},{passive:false});}   // 1×: a plain scroll scrolls the page (Ctrl+scroll = trackpad pinch zooms)
function plZKey(f){plZSet(plZAt(PL.z,f,0.5,0.5,CONFIG.player.zoom.max),true);}
function plAddr(){if(ROUTE.name!=='ep')return;history.replaceState(history.state,'','#'+hashOf(ROUTE));}   // keep the address current without a new step or a redraw
addEventListener('pagehide',()=>{if(ROUTE.name==='ep')plSave();});
document.addEventListener('visibilitychange',()=>{if(document.hidden&&ROUTE.name==='ep')plSave();});

/* ---------- Settings › Your data: on-device stats (replays, drop-off per idea, in-video Checks) ---------- */
function plStatsHtml(){const E=STR.player,P=state.player||{};const eps=Object.keys(P).filter(k=>P[k]&&typeof P[k]==='object'&&P[k].opens);
  if(!eps.length)return `<p class="sm mut">${esc(E.statsNone)}</p>`;
  return eps.map(ep=>{const S=P[ep],rp=Object.entries(S.replays||{}),ck=Object.values(S.checks||{}),rc=Object.keys(S.reach||{}).length;
    return `<p class="sm"><b>${esc(ep)}</b> · ${esc(E.statsLine(S.opens,rc,rp.reduce((n,[,v])=>n+v,0),ck.filter(c=>c.last).length,ck.length,!!S.skippedPrimer))}</p>${rp.length?`<p class="xs mut">${esc(E.replaysL)} ${rp.map(([k,v])=>esc(k.split('.').pop())+' ×'+v).join(' · ')}</p>`:''}`;}).join('');}
