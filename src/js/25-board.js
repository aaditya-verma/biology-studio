/* Biology Studio — chapter boards (CB1): #board=E06[&stop=5][&mode=test] — one page of diagrams per chapter, Learn | Test me.
   Owner doc: docs/board-spec.md (data, types, rules); build/design-plan.md §2 + §4 (layouts). Checker: tools/board-check.
   A board file (content/E/boards/<ch>.json) holds ids, titles, prompts and short labels only. Every fact, mark and cite on this page is read from the
   card by its id ("E06.01.02#f4", or "#m1" = a mix-up the card corrects), so a card correction shows here at once.
   Types in CB1: chain · fate · switch · pick (CB2 adds day + slice). A stop's number = the number in its id (permanent, A2).
   Practice only (CB1.q1 = A): Test me never writes a card status; nothing here is saved (session memory BD). Learners see no board until its chapter is in
   CONFIG.boards.live. EDIT: words STR.bd · settings CONFIG.boards · colours = the layer tokens + --paper · debug ?debug=board. */
'use strict';
const BD={files:{},P:{},err:{},st:{},test:{},ok:new Set(),sayT:0};
const bdSeen=ch=>CONFIG.boards.list.includes(ch)&&(FLAGS.test||CONFIG.boards.live.includes(ch));   // who may open it (05-router.js asks)
const bdNo=s=>+s.id.split('.s')[1];
const bdStops=ch=>BD.files[ch]?BD.files[ch].stops:[];
const bdStop=r=>{const S=bdStops(r.ch);return S.find(s=>bdNo(s)===r.stop)||S[0];};
const bdRef=ref=>{const[id,x]=ref.split('#');return {id,x};};
/* a fact (or the mix-up's correction) as the card has it now */
function bdFact(ref){const{id,x}=bdRef(ref),c=LN.open[id];if(!c)return null;
  if(x[0]==='m'){const m=c.misconceptions[+x.slice(1)-1];return m?{card:c,ref,wrong:lnPlain(m.wrong),text:lnPlain(m.right),cite:m.cite,mark:m.mark}:null;}
  const f=lnFact(c,x);return f?{card:c,ref,text:f.text,cite:f.cite,mark:f.mark}:null;}
/* every card id a board points to */
function bdCards(b){const s=new Set();JSON.stringify(b.stops,(k,v)=>{if(typeof v==='string'){const m=/^(E\d\d\.\d\d\.\d\d)(#[fm]\d+)?$/.exec(v);if(m)s.add(m[1]);}return v;});return [...s];}
function bdLoad(ch){if(!BD.P[ch])BD.P[ch]=(async()=>{
    const [b]=await Promise.all([cdJson(CONFIG.boards.dir+ch+'.json'),LN.idx?null:lnLoad(),mapLoad(),scIndexLoad(),cdSources().catch(()=>null),plCardMap()]);
    if(!MAPD.M){MAPD.loading=null;throw new Error('map.json');}   // mapLoad keeps a failed try and does not throw: clear it so Try again loads it
    if(!MAPD.M.chapters.some(c=>c.id===ch))throw new Error(ch+' is not in map.json');
    if(!SC.idx)SC.idxP=null;   // same for the scene list: the board works without 3D buttons and asks again on the next visit
    await Promise.all(bdCards(b).map(id=>LN.open[id]||lnCard(id)));BD.files[ch]=b;delete BD.err[ch];dlog('board',ch,b.stops.length,'stops,',bdCards(b).length,'cards');return b;})()
  .catch(e=>{BD.err[ch]=e.message;delete BD.P[ch];throw e;});return BD.P[ch];}

/* ---------- state of a stop (this session) ---------- */
const bdSt=s=>BD.st[s.id]||(BD.st[s.id]=s.type==='chain'?{on:s.switch.start==='on'}:s.type==='fate'?{g:s.start,b:0}:s.type==='switch'?{s:null}:{p:null});
/* Test me shows the stop in the state its question asks about, never the learner's own */
const bdView=(s,test)=>{if(!test)return bdSt(s);const q=s.test[0];return s.type==='chain'?{on:q.state==='on'}:s.type==='fate'?{g:q.state,b:-1}:s.type==='switch'?{s:q.state==='base'?null:q.state}:{p:null};};
const bdAns=s=>BD.test[s.id]||(BD.test[s.id]={perm:s.test[0].kind==='mcq'?lnShuffle(s.test[0].options.map((_,i)=>i)):null,pick:null});
const bdRight=s=>{const a=bdAns(s);return a.pick!==null&&a.pick===s.test[0].answer;};
function bdNow(s){const v=bdSt(s);   // the fact the current move shows (Learn)
  return s.type==='chain'?s.show[v.on?'on':'off']:s.type==='fate'?s.groups.find(g=>g.id===v.g).branches[v.b].fact
    :s.type==='switch'?(s.switches.find(x=>x.id===v.s)||s.base).fact:v.p?s.pics.find(p=>p.id===v.p).fact:null;}

/* ---------- drawing: the back view (schematic; owner: docs/board-spec.md §5) ---------- */
/* Head on the left. closed = [from, to] of the body length (0 head · 1 tail) where the neural tube is shut; outside it the plate lies open. */
function bdBack(day,cy,k,closed){
  const cl=(v,a,b)=>Math.max(a,Math.min(b,v)),sm=t=>{t=cl(t,0,1);return t*t*(3-2*t);},lp=(a,b,t)=>a+(b-a)*t,r=v=>Math.round(v*10)/10;
  const poly=p=>'M'+p.map(q=>r(q[0])+' '+r(q[1])).join('L')+'Z',X=s=>22+s*316,[a,b]=closed,OPEN=.031;
  const rr=(x,y,w,h,q)=>{q=Math.min(q,w/2,h/2);return `M${r(x+q)} ${r(y)}h${r(w-2*q)}q${r(q)} 0 ${r(q)} ${r(q)}v${r(h-2*q)}q0 ${r(q)} ${r(-q)} ${r(q)}h${r(2*q-w)}q${r(-q)} 0 ${r(-q)} ${r(-q)}v${r(2*q-h)}q0 ${r(-q)} ${r(q)} ${r(-q)}Z`;};
  const hw=s=>k*lp(46,27,sm(s))*Math.sqrt(cl(1-Math.pow(Math.abs(2*s-1),5),0,1)),g0=k*lp(1,.55,sm((day-18)/4));
  const gm=s=>g0*lp(27,17,sm(s*1.4))*Math.sqrt(cl(1-Math.pow(Math.abs(2*s-1),8),0,1));
  const band=(s0,s1,oA,oB)=>{const u=[],d=[];for(let i=0;i<=28;i++){const s=lp(s0,s1,i/28),h=gm(s)*Math.min(oA?1:sm((s-s0)/.13),oB?1:sm((s1-s)/.13));u.push([X(s),cy-h]);d.push([X(s),cy+h]);}return poly(u.concat(d.reverse()));};
  const open=[];if(a>OPEN)open.push({at:'head',d:band(.03,a,1,0),x0:X(0),x1:X(a)});if(b<1-OPEN)open.push({at:'tail',d:band(b,.97,0,1),x0:X(b),x1:X(1)});
  const u=[],d=[];for(let i=0;i<=48;i++){const s=i/48;u.push([X(s),cy-hw(s)]);d.push([X(s),cy+hw(s)]);}
  const T=[[19.6,0],[20,2],[22,8],[24,15],[26,21],[28,27]];let n=0;for(let i=1;i<T.length;i++)if(day>=T[i-1][0])n=lp(T[i-1][1],T[i][1],cl((day-T[i-1][0])/(T[i][0]-T[i-1][0]),0,1));
  let som='';for(let i=0;i<Math.floor(n);i++){const x=X(.27)+i*7.9,s=(x-22)/316,o=Math.max(gm(s)*(s>b?sm((s-b)/.13):s<a?sm((a-s)/.13):0),7*k)+4*k;som+=rr(x,cy-o-7*k,6,7*k,1.6)+rr(x,cy+o,6,7*k,1.6);}
  return {body:poly(u.concat(d.reverse())),tube:rr(X(a),cy-5*k,X(b)-X(a),10*k,5*k),open,som};}
const bdEnds=c=>({head:c[0]>.031,tail:c[1]<.969});
/* text alternative, from the same numbers the drawing uses */
const bdAlt=(day,c)=>{const e=bdEnds(c);return STR.bd.altBack(day,e.head&&e.tail?'both':e.head?'head':e.tail?'tail':'none');};
/* each fill = its layer colour + its pattern (B3); the patterns live once in bdDefs() */
const bdFill=(d,layer,cls='')=>`<path class="bd-f bd-${layer}${cls}" d="${d}"/><path d="${d}" fill="url(#bdP-${layer})" aria-hidden="true"/>`;
const bdDefs=()=>`<svg class="bd-defs" width="0" height="0" aria-hidden="true" focusable="false"><defs>
  <pattern id="bdP-ecto" width="6" height="6" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1.2" fill="var(--pat-ink-light)"/></pattern>
  <pattern id="bdP-meso" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="1" height="4" fill="var(--pat-ink)"/></pattern></defs></svg>`;
function bdBackSvg(day,closed,o){const H=o.h,g=bdBack(day,H/2,o.k,closed);
  return `<svg class="bd-svg" viewBox="0 0 360 ${H}" ${o.deco?'aria-hidden="true"':`role="img" aria-label="${esc(bdAlt(day,closed))}"`} focusable="false"><path class="bd-body" d="${g.body}"/>${bdFill(g.som,'meso')}${g.open.map(p=>bdFill(p.d,'ecto',' bd-open')).join('')}${bdFill(g.tube,'ecto')}${o.ring?g.open.map(p=>`<rect class="bd-ring" x="${Math.round(p.x0-6)}" y="4" width="${Math.round(p.x1-p.x0+12)}" height="${H-8}" rx="12"/>`).join(''):''}</svg>`;}
const bdStamp=d=>`<p class="bd-stamp">${esc(STR.bd.stamp(d))}</p>`;
const bdAxis=()=>`<div class="bd-ax" aria-hidden="true"><span>${esc(STR.bd.headEnd)}</span><span>${esc(STR.bd.tailEnd)}</span></div>`;
const bdKey=()=>`<ul class="bd-key"><li><span class="sw L-ecto" aria-hidden="true"></span> ${esc(STR.bd.keyNeural)}</li><li><span class="sw L-meso" aria-hidden="true"></span> ${esc(STR.bd.keySomites)}</li></ul>`;

/* ---------- the four types ---------- */
const bdSw=(id,lab,on)=>`<button type="button" role="switch" aria-checked="${on}" class="tgl-row" data-bd="sw" data-v="${esc(id)}" data-fk="bd-sw-${esc(id)}"><span class="nm">${esc(lab)}</span><i class="tgl" aria-hidden="true"></i></button>`;
const BDT={
  chain:{fig(s,v,hide){const k=v.on?'on':'off',N=s.nodes.map(n=>({...n,...(n[k]||{})})),L=s.links.map(l=>({...l,...(l[k]||{})})),ans=s.nodes[s.nodes.length-1].id;
      const ar={go:'<path d="M10 1v17M4 12l6 6 6-6"/>',stop:'<path d="M10 1v16M2 18h16"/>',none:'<path d="M10 1v18" stroke-dasharray="2 4"/>'};
      return `<ol class="bd-chain">${N.map((n,i)=>{const q=hide&&n.id===ans;return `<li><div class="bd-node${n.faded?' off':''}">${n.layer?`<span class="sw ${q?'L-none':'L-'+esc(n.layer)}" aria-hidden="true"></span>`:''}<span class="nm">${q?`<span aria-hidden="true">?</span><span class="sr">${esc(STR.bd.hidden)}</span>`:esc(n.label)}</span>${n.note?`<span class="bd-note">${esc(n.note)}</span>`:''}</div>${L[i]?`<div class="bd-link ${L[i].kind}"><svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true" focusable="false">${ar[L[i].kind]}</svg><span>${esc(L[i].verb)}</span></div>`:''}</li>`;}).join('')}</ol><p class="bd-stamp">${esc(STR.bd.stampChain)}</p>`;},
    ctl:(s,v)=>bdSw('main',s.switch.label,v.on)},
  fate:{fig(s,v,hide,test){const g=s.groups.find(x=>x.id===v.g);
      return `<div class="bd-grp" role="group" aria-label="${esc(STR.bd.tissues)}">${s.groups.map(x=>test?`<div class="bd-g${x.id===v.g?' on':''}"><span class="sw L-${esc(x.layer)}" aria-hidden="true"></span><span>${esc(x.label)}${x.id===v.g?`<span class="sr">, ${esc(STR.bd.shown)}</span>`:''}</span></div>`:`<button type="button" class="bd-g" data-bd="grp" data-v="${esc(x.id)}" data-fk="bd-g-${esc(x.id)}" aria-pressed="${x.id===v.g}"><span class="sw L-${esc(x.layer)}" aria-hidden="true"></span><span>${esc(x.label)}</span></button>`).join('')}</div>
        <ul class="bd-tree g-${esc(g.layer)}" aria-label="${esc(g.label)}">${g.branches.map((b,i)=>{const to=hide?`<span aria-hidden="true">?</span><span class="sr">${esc(STR.bd.hidden)}</span>`:esc(b.to),h=`<span class="fr">${esc(b.from)}</span><span class="ar" aria-hidden="true">→</span><span class="to">${to}</span>`;
          return `<li>${test?`<div class="bd-b">${h}</div>`:`<button type="button" class="bd-b" data-bd="br" data-v="${i}" data-fk="bd-b-${i}" aria-pressed="${i===v.b}">${h}</button>`}</li>`;}).join('')}</ul>`;},ctl:()=>''},
  switch:{fig(s,v,hide){const x=s.switches.find(y=>y.id===v.s),c=(x||s.base).set.closed,lab=x&&x.labels||[],at=k=>lab.filter(l=>l.at===k).map(l=>`<b>${hide?`<span aria-hidden="true">?</span><span class="sr">${esc(STR.bd.hiddenAt[k])}</span>`:esc(l.text)}</b>`).join('');
      return `${bdAxis()}${bdBackSvg(s.day,c,{h:150,k:1.35,ring:true})}<div class="bd-ax bd-lab"><span>${at('head')}</span><span>${at('tail')}</span></div>${bdKey()}${bdStamp(s.day)}`;},
    ctl:(s,v)=>s.switches.map(x=>bdSw(x.id,x.label,v.s===x.id)).join('')},
  pick:{fig(s,v,hide){const a=hide?bdAns(s):null,done=hide?a.pick!==null:!!v.p,cur=hide?a.pick:v.p;
      return `${bdAxis()}<div class="bd-pics" role="group" aria-label="${esc(hide?s.test[0].prompt:STR.bd.pics)}">${s.pics.map((p,i)=>{const L='ABC'[i]||i+1,mine=cur===p.id,mark=done&&(mine||(hide&&p.right))?(p.right?'ok':'no'):'';
          return `<button type="button" class="bd-pic ${mark}" data-bd="pic" data-v="${esc(p.id)}" data-fk="bd-p-${esc(p.id)}" ${hide&&done?'aria-disabled="true"':''} aria-pressed="${mine}"><span class="bd-pl"><b>${esc(L)}</b>${mark?` <span aria-hidden="true">${mark==='ok'?'✓':'✗'}</span><span class="sr"> ${esc(mark==='ok'?STR.bd.picOk:STR.bd.picNo)}</span>`:''}</span>${bdBackSvg(s.day,p.set.closed,{h:86,k:.86,deco:true})}<span class="sr">${esc(bdAlt(s.day,p.set.closed))}</span></button>`;}).join('')}</div>${bdKey()}${bdStamp(s.day)}`;},ctl:()=>''}
};

/* ---------- the fact block and the buttons ---------- */
function bdFactHtml(ref){const f=bdFact(ref);if(!f)return `<p class="mut" role="alert">${esc(STR.bd.noFact(ref))}</p>`;
  return `<div class="bd-fact" data-ref="${esc(ref)}">${f.wrong?`<p class="bd-wrong"><span class="xs mut">${esc(STR.bd.mixup)}</span> ${esc(f.wrong)}</p>`:''}<p class="bd-ft">${esc(f.text)}</p>
    <p class="bd-src">${lnMark(f.card,f.mark)} <span class="xs">${esc(STR.markShort[f.mark]||'')}</span> <span class="xs mut">[${lnCite(f.card,f.cite,f.mark)}]</span></p>
    <p class="xs mut">${esc(STR.bd.from(f.card.title))} <span class="mono">${esc(ref)}</span></p></div>`;}
/* 3D: the stop's own scene + day, or the scene of the fact's card (scene.from = "card"); no scene = no button (handoff §6) */
function bdScene(s,ref){const c=s.scene;if(!c||!SC.idx)return null;
  if(c.from==='card'){const x=ref&&scenesFor(bdRef(ref).id)[0];return x?{id:x.id}:null;}
  const x=SC.idx.scenes.find(y=>y.id===c.id);return x&&c.day>=x.days[0]&&c.day<=x.days[1]?c:null;}
function bdGo(s,ref){const id=ref?bdRef(ref).id:s.cards[0],sc=bdScene(s,ref),w=plWatchFor(id);
  return `<div class="row bd-go"><button type="button" class="btn pri" data-go="card=${esc(id)}" data-fk="bd-card">${esc(STR.bd.openCard)}</button>
    ${sc?`<button type="button" class="btn" data-go="${esc(hashOf({name:'scene',id:sc.id,day:sc.day}))}" data-fk="bd-3d">${icon('scene',18)} ${esc(STR.bd.open3d(sc.day))}</button>`:''}
    ${w?`<a class="btn" href="#${esc(hashOf({name:'ep',id:w.ep,cut:w.cut,idea:w.idea}))}" data-fk="bd-watch">${icon('play',18)} ${esc(STR.bd.watch)}</a>`:''}</div>${sc&&sc.normal?`<p class="xs mut">${esc(STR.bd.normal3d)}</p>`:''}`;}
const bdCardsHtml=s=>`<section class="bd-cards"><h3 class="ln-h">${esc(STR.bd.cardsT)}</h3>${s.cards.map(id=>{const c=LN.open[id];return `<button type="button" class="lrow ln-row" data-go="card=${esc(id)}" data-fk="bd-c-${esc(id)}"><span class="nm">${esc(c?c.title:id)}</span>${lnChip(id)}</button>`;}).join('')}</section>`;
function bdPanel(s,test){
  if(!test){const ref=bdNow(s),more=(s.more||[]);
    return `<section aria-label="${esc(STR.bd.factT)}"><h3 class="ln-h">${esc(STR.bd.factT)}</h3>${ref?bdFactHtml(ref):`<p class="mut">${esc(STR.bd.pickFirst)}</p>`}${bdGo(s,ref)}</section>
      ${more.length?`<details class="bd-more"><summary>${esc(STR.bd.more)}</summary>${more.map(bdFactHtml).join('')}</details>`:''}${bdCardsHtml(s)}`;}
  const q=s.test[0],a=bdAns(s),done=a.pick!==null,ok=bdRight(s),i=bdStops(ROUTE.ch).indexOf(s),nx=bdStops(ROUTE.ch)[i+1];
  const opts=q.kind==='mcq'?`<div class="ln-opts" role="group" aria-labelledby="bdQ">${a.perm.map(k=>{const r=k===q.answer,m=k===a.pick,sh=done&&(r||m);
      return `<button type="button" class="ln-opt${sh?(r?' ok':' no'):''}" data-bd="opt" data-v="${k}" data-fk="bd-o-${k}" ${done?'aria-disabled="true"':''}>${sh?`<span aria-hidden="true">${r?'✓':'✗'}</span> `:''}${esc(q.options[k])}${sh?`<span class="sr"> — ${esc(r?STR.ln.right:STR.ln.wrong)}</span>`:''}</button>`;}).join('')}</div>`:done?'':`<p class="mut">${esc(STR.bd.tapPic)}</p>`;
  return `<section aria-label="${esc(STR.bd.qT)}">${q.kind==='mcq'?`<h3 id="bdQ" class="bd-q">${esc(q.prompt)}</h3>`:''}${opts}
    ${done?`<div class="bd-why"><p class="bd-v ${ok?'ok':'no'}"><b>${esc(ok?STR.ln.right:STR.ln.wrong)}</b></p>${bdFactHtml(q.fact)}
      <div class="row"><button type="button" class="btn${nx?'':' pri'}" data-bd="retry" data-fk="bd-retry">${esc(STR.bd.retry)}</button>${nx?`<button type="button" class="btn pri" data-bd="next" data-fk="bd-next">${esc(STR.bd.next)}</button>`:''}</div>${bdGo(s,q.fact).replace('btn pri','btn')}</div>`:''}
    <p class="xs mut">${esc(STR.bd.practice)}</p></section>`;}

/* ---------- paint ---------- */
const bdTest=()=>ROUTE.mode==='test';
function bdPaint(){const s=bdStop(ROUTE),t=bdTest(),T=BDT[s.type],v=bdView(s,t),hide=t&&bdAns(s).pick===null,ae=document.activeElement,fk=ae&&ae.dataset&&ae.dataset.fk;
  const fig=$('#bdFig'),ctl=$('#bdCtl'),pan=$('#bdPanel'),y=window.scrollY;if(!fig)return;
  const c=t?'':T.ctl(s,v);fig.innerHTML=T.fig(s,v,s.type==='pick'?t:hide,t);ctl.innerHTML=c;ctl.classList.toggle('hidden',!c);pan.innerHTML=bdPanel(s,t);
  $$('.bd-stops [data-no]').forEach(b=>{const x=bdStops(ROUTE.ch).find(y=>bdNo(y)===+b.dataset.no),done=BD.ok.has(x.id);b.querySelector('.tick').textContent=done?'✓':'';b.querySelector('.sr').textContent=done?', '+STR.bd.done:'';});
  if(fk&&document.activeElement!==ae){const n=document.querySelector(`#view [data-fk="${CSS.escape(fk)}"]`);if(n)n.focus({preventScroll:true});}
  bdFit();if(window.scrollY!==y)window.scrollTo({top:y,behavior:'instant'});   // measuring shortens the page for a moment: the switch stays under the finger (LAT G-Eng 1)
  DBG.board='board  '+s.id+' · '+s.type+' · '+(t?'test '+JSON.stringify(bdAns(s)):'learn '+JSON.stringify(v)+' → '+(bdNow(s)||'—'))+' · right '+BD.ok.size+'/'+bdStops(ROUTE.ch).length+' · '+BD.files[ROUTE.ch].status;dbgPaint();cueSoon();}
/* LAT (RULES C13 "Look and act together"): a drawn figure that leaves room for its switches and answers stays on screen (app.css .bd-fit). Lists, trees and picture picks are their own controls */
function bdFit(){const b=$('#bd'),f=$('#bdFig');if(!b||!f)return;b.classList.remove('bd-fit','bd-one','bd-tall','bd-bare');b.style.removeProperty('--bd-svg');const a=lookArea(),U=a.bot-a.top,st=b.querySelector('.bd-stage'),pn=$('#bdPanel'),sv=[...f.children].find(e=>e.matches('.bd-svg'));   // the drawn figure itself; a picture pick's small drawings are its answers
  const one=pn.getBoundingClientRect().top>=st.getBoundingClientRect().bottom-2,tall=one||st.offsetHeight>U-8;let fit=!!sv;   // tall: its switches don't fit under the figure, so the figure pins and they scroll
  if(sv&&tall){const h=sv.getBoundingClientRect().height,rest=f.offsetHeight-h,room=U*CONFIG.look.boardPin,bare=rest+Math.min(h,CONFIG.look.boardMin)>room,cap=bare?Math.max(80,Math.min(room,U*0.4)):Math.max(CONFIG.look.boardMin,room-rest);b.style.setProperty('--bd-svg',cap+'px');b.classList.toggle('bd-bare',bare);}   // bare: at very big text only the drawing pins, its key and day line scroll
  b.toggleAttribute('data-look',!!sv);b.classList.toggle('bd-fit',fit);b.classList.toggle('bd-one',one);b.classList.toggle('bd-tall',tall);b.style.setProperty('--bd-h',Math.round(b.classList.contains('bd-bare')?sv.getBoundingClientRect().height:f.offsetHeight)+'px');dlog('look','board figure',f.offsetHeight,'px of',Math.round(U),fit?'pinned':'not pinned');}
addEventListener('resize',()=>{if(ROUTE.name==='board')requestAnimationFrame(()=>{const y=window.scrollY;bdFit();if(window.scrollY!==y)window.scrollTo({top:y,behavior:'instant'});});});
function bdSay(t){const l=$('#bdLive');if(!l)return;l.textContent='';clearTimeout(BD.sayT);BD.sayT=setTimeout(()=>{l.textContent=t;},30);}   // one live region that outlives the repaints; cleared first so the same words are read again
/* after an answer: bring the why into view, but never push the focused answer under the header (WCAG 2.4.11) */
function bdReveal(a){const w=$('.bd-why'),h=$('header.top');if(!w||!a||!h)return;const pad=DEV.cls==='dev-p'?150:16,need=w.getBoundingClientRect().bottom-(innerHeight-pad),room=a.getBoundingClientRect().top-Math.max(0,h.getBoundingClientRect().bottom)-10-($('#bd').matches('.bd-fit:is(.bd-one)')?parseFloat($('#bd').style.getPropertyValue('--bd-h'))||0:0);
  const y=Math.min(need,room);if(y>0||room<0)scrollBy(0,room<0?room:y);}
const bdSayFact=(ref,pre)=>{const f=bdFact(ref);bdSay((pre?pre+' ':'')+(f?f.text:''));};
function bdMove(o){const r={name:'board',ch:ROUTE.ch,stop:ROUTE.stop,mode:ROUTE.mode,...o};go(r,{replace:true});}   // a stop or mode change replaces the address: Back leaves the board, and coming back finds the same stop + mode

SCREENS.board=function(v,prev){
  const ch=ROUTE.ch,c=MAPD.M&&MAPD.M.chapters.find(x=>x.id===ch);
  ROUTE.crumbs=[{label:STR.nav.map,hash:'map'},{label:ch,hash:'map='+ch},{label:STR.bd.crumb(ch)}];window.BD_READY='';
  if(!BD.files[ch]||!c){if(BD.err[ch]){v.innerHTML=`<div class="card"><h1>${esc(STR.bd.title)}</h1><p role="alert">${esc(STR.bd.fail)} <span class="xs mut">${esc(BD.err[ch])}</span></p><button type="button" class="btn" data-bd="reload">${esc(STR.bd.reload)}</button></div>`;return;}
    v.innerHTML=`<p class="mut" role="status">${esc(STR.bd.loading)}</p>`;const back=()=>{if(ROUTE.name==='board'&&ROUTE.ch===ch)render();};bdLoad(ch).then(back,back);return;}
  const S=bdStops(ch),s=bdStop(ROUTE),t=bdTest(),b=BD.files[ch];if(!SC.idx)scIndexLoad().then(()=>{if(!SC.idx)SC.idxP=null;else if(ROUTE.name==='board')bdPaint();});
  const asked=ROUTE.stop;ROUTE.stop=bdNo(s);if(asked&&asked!==ROUTE.stop)history.replaceState(history.state,'','#'+hashOf(ROUTE));   // no such stop: the address names the one shown
  const moved=prev&&prev.name==='board'&&prev.ch===ch;
  v.innerHTML=`${bdDefs()}<div class="bdw"><div class="bd${t?' bd-t':''}" id="bd" data-type="${esc(s.type)}">
    <header class="bd-head"><div class="bd-tt"><h1>${esc(c.title)}</h1><p class="xs mut">${esc(STR.bd.lead(ch,S.length))}${b.status!=='shipped'?` · <span class="badge">${esc(STR.bd.draft)}</span>`:''}</p></div>
      <div class="seg bd-mode" role="group" aria-label="${esc(STR.bd.mode)}">${['learn','test'].map(m=>`<button type="button" data-bd="mode" data-v="${m}" data-fk="bd-m-${m}" aria-pressed="${(m==='test')===t}">${esc(STR.bd.modes[m])}</button>`).join('')}</div></header>
    <nav class="bd-stops" data-pane="stops" aria-label="${esc(STR.bd.stops)}"><ol>${S.map(x=>`<li><button type="button" data-bd="stop" data-no="${bdNo(x)}" data-fk="bd-s-${bdNo(x)}"${x===s?' aria-current="step"':''}><span class="no">${bdNo(x)}</span><span class="nm">${esc(x.title)}</span><span class="tick" aria-hidden="true"></span><span class="sr"></span></button></li>`).join('')}</ol></nav>
    <section class="bd-stage" data-pane="canvas" aria-labelledby="bdT"><div class="row bd-sh"><h2 id="bdT" tabindex="-1">${esc(s.title)}</h2>${editBtn('stop',s.id,CONFIG.boards.dir+ch+'.json')}</div><p class="bd-ask">${esc(!t?s.ask:s.test[0].kind==='pick'?s.test[0].prompt:STR.bd.askTest)}</p>
      <div class="bd-paper" id="bdFig"></div><div class="bd-ctl" id="bdCtl"></div></section>
    <aside class="bd-panel" id="bdPanel" data-pane="panel" aria-label="${esc(STR.bd.panel)}"></aside></div></div><p class="sr" role="status" id="bdLive"></p>`;
  bdPaint();if(moved&&prev.stop!==ROUTE.stop&&BD.toTitle){const h=$('#bdT');setTimeout(()=>{h.focus({preventScroll:true});h.scrollIntoView({block:'nearest'});},0);}BD.toTitle=false;
  window.BD_READY=location.hash.slice(1);   // tools/layout-check waits for this
};
document.addEventListener('click',e=>{const x=e.target.closest('[data-bd]');if(!x||ROUTE.name!=='board')return;const k=x.dataset.bd,v=x.dataset.v;
  if(k==='reload'){delete BD.err[ROUTE.ch];render();return;}
  if(!BD.files[ROUTE.ch]||x.getAttribute('aria-disabled')==='true')return;
  const s=bdStop(ROUTE),st=bdSt(s),q=s.test[0];dlog('board',s.id,k,v||x.dataset.no||'');
  if(k==='stop'){bdMove({stop:+x.dataset.no});return;}
  if(k==='mode'){bdMove({mode:v==='test'?'test':undefined});return;}
  if(k==='next'){const S=bdStops(ROUTE.ch);BD.toTitle=true;bdMove({stop:bdNo(S[S.indexOf(s)+1])});return;}
  if(k==='retry'){delete BD.test[s.id];bdPaint();const f=$('#bdPanel .ln-opt')||$('#bdFig .bd-pic');if(f)f.focus();bdSay(q.prompt);return;}
  if(k==='opt'||(k==='pic'&&bdTest())){const a=bdAns(s);if(a.pick!==null)return;a.pick=k==='opt'?+v:v;const ok=bdRight(s);if(ok)BD.ok.add(s.id);bdPaint();
    bdSayFact(q.fact,ok?STR.ln.right:STR.ln.wrong+' '+(q.kind==='mcq'?STR.ln.rightWas(q.options[q.answer])+'.':STR.bd.rightPic('ABC'[s.pics.findIndex(p=>p.right)])));bdReveal($(`[data-bd="${k}"][data-v="${v}"]`));return;}
  if(k==='pic'){st.p=v;const p=s.pics.find(y=>y.id===v);bdPaint();bdSayFact(p.fact,p.right?STR.bd.picOk+'.':STR.bd.picNo+'.');return;}
  if(bdTest())return;let pre='';   // the moves below are Learn's
  if(k==='sw'){if(s.type==='chain'){st.on=!st.on;pre=STR.bd.swState(s.switch.label,st.on);}
    else{const was=s.switches.find(y=>y.id===st.s),now=st.s===v?null:s.switches.find(y=>y.id===v);st.s=now?v:null;pre=(now||s.base).label+'.'+(now&&was?' '+STR.bd.swOff(was.label):'');}}   // one switch at a time: turning one on turns the other off; none on = the base state
  else if(k==='grp'){st.g=v;st.b=0;}
  else if(k==='br')st.b=+v;else return;
  bdPaint();bdSayFact(bdNow(s),pre);});
