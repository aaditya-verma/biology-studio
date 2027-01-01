/* Biology Studio — desktop panes (DL2, D-140): what the wide window adds beside the touch layouts — chapter tree, chapter canvas, an inspector that is
   never empty, Learn preview, lesson list + next step, 3D scene list, Today in three columns. Desktop (dev-d) only; hidden by CSS elsewhere (.d-only);
   except a concept's Open card (dActs, dCardRow), which every device shows (OCM).
   Owner doc: build/design-plan.md §2 + §4.3; keys, search, drawers: 07-dshell.js. Every function returns HTML; the screens place it.
   Scrolling panes are class dp + data-pane="name" + data-key (same key after a redraw = the pane keeps its scroll, 07-dshell.js paneKeep).
   Data that loads later (cards, lessons, scenes) fills in place: [data-dfill] hosts, dFill(). EDIT: words in STR.dk; counts in CONFIG.desk. */
'use strict';
const dPane=(name,key,lab,html,cls,id)=>`<aside${id?` id="${id}"`:''} class="d-only dp${cls?' '+cls:''}" data-pane="${name}" data-key="${esc(key)}" aria-label="${esc(lab)}">${html}</aside>`;
/* the same block shown twice (touch copy + desktop copy) must not repeat ids */
const dIds=h=>h.replace(/ (id|aria-labelledby|aria-describedby|aria-controls|for)="([^"]+)"/g,(m,a,v)=>` ${a}="${v.split(/\s+/).map(x=>x+'-dk').join(' ')}"`);
const dBar=(d,n,lab)=>`<span class="dk-bar"${lab?` role="img" aria-label="${esc(lab)}"`:' aria-hidden="true"'}><i style="width:${n?Math.round(100*d/n):0}%"></i></span>`;
const dStat=(b,t)=>`<div class="dk-stat"><b>${esc(b)}</b><span class="xs mut">${esc(t)}</span></div>`;
const dChs=ch=>MAPD.C.filter(o=>o.ch===ch);
const dMast=L=>L.filter(o=>['und','exp'].includes(lnStatus(o.id))).length;
const dCards=ch=>lnList().filter(c=>c.id.slice(0,3)===ch);
const dRow=(go,nm,sub,end,cur)=>`<button type="button" class="lrow dk-row" data-ri data-go="${esc(go)}"${cur?' aria-current="true"':''}><span class="nm">${esc(nm)}${sub?`<br><span class="xs mut">${esc(sub)}</span>`:''}</span>${end||''}</button>`;
const dNum=(n,w)=>`<span class="xs mut n">${esc(n)}<span class="sr"> ${esc(w)}</span></span>`;

/* ---------- tree: every chapter, by part ---------- */
const bmPassF=o=>{const q=BM.q;BM.q='';const r=bmPass(o);BM.q=q;return r;};   // the Filters sheet alone — a chapter page is never narrowed by the search box
function dTree(){const M=MAPD.M,cur=ROUTE.ch||ROUTE.pick||(ROUTE.name==='concept'?(ROUTE.id||'').slice(0,3):null),f=Object.values(BM.F).some(Boolean);let part=-1,h='';
  for(const c of M.chapters){const L=dChs(c.id),n=f?L.filter(bmPassF).length:L.length;
    if(c.part!==part){if(part!==-1)h+='</div>';part=c.part;h+=`<h3 class="dk-part">${esc(STR.parts[part]||'')}</h3><div role="group" aria-label="${esc(STR.parts[part]||'')}">`;}
    h+=`<button type="button" class="lrow dk-ch" data-ri data-go="map=${esc(c.id)}"${cur===c.id?' aria-current="true"':''} title="${esc(c.id+' '+c.title)}"><span class="mono">${esc(c.id)}</span><span class="nm">${esc(c.title)}</span>${dNum(n,STR.concepts)}</button>`;}
  return `<div class="dk-tree" data-rove="list">${h}</div></div>`;}
const dTreePane=()=>dPane('tree','tree',STR.tree,dTree(),'dm-only dk-ptree');

/* ---------- inspector, nothing picked: the book ---------- */
function dBook(){const C=MAPD.C,M=MAPD.M,x1=C.filter(o=>o.x1).length,ma=dMast(C),top=[...C].sort((a,b)=>b.unlock_n-a.unlock_n).slice(0,CONFIG.desk.unlocks);
  const pairs=[['layer','day'],['system','chapter'],['tier','chapter'],['mark','chapter'],['cs','layer']];
  return `<div class="dk-ov"><h2>${esc(STR.bmProgT)}</h2><div class="dk-stats">${dStat(ma,STR.dk.mastered)}${dStat(x1,STR.dk.researched)}${dStat(M.chapters.length,STR.chapters)}</div>
     ${dBar(ma,C.length,STR.mv.tileMast(ma,C.length))}<p class="xs mut">${esc(STR.mv.tileMast(ma,C.length))} · ${esc(STR.bmResearched(x1,C.length))}</p>
     <h3>${esc(STR.unlocks)} <span class="xs mut">${esc(STR.dk.unlocksCap)}</span></h3>
     <ol class="dk-rank" data-rove="list">${top.map((o,i)=>`<li><button type="button" class="lrow dk-row" data-ri data-go="concept=${esc(o.id)}" title="${esc(o.name)}"><span class="mut num r" aria-hidden="true">${i+1}</span>${sw(o.layer)}<span class="nm">${esc(o.name)}</span><span class="id">${esc(o.id)}</span><b class="num">${o.unlock_n}</b></button></li>`).join('')}</ol>
     <h3>${esc(STR.crosstab)}</h3><div data-rove="list">${pairs.map(([x,y])=>`<button type="button" class="lrow dk-row" data-ri data-go="x=${x}&y=${y}"><span class="nm">${esc(BM_DIMS[x].label)} × ${esc(BM_DIMS[y].label)}</span>${icon('fwd',18)}</button>`).join('')}</div></div>`;}

/* ---------- inspector, a chapter: overview (opener = picked on the home, so it also offers Open chapter) ---------- */
function dChap(ch,opener){const c=MAPD.M.chapters.find(x=>x.id===ch);if(!c)return dBook();
  const L=dChs(ch),ma=dMast(L),x1=L.filter(o=>o.x1).length,cards=LN.idx?dCards(ch):[],les=LS.les[ch],isL=CONFIG.learn.lessons.includes(ch),secs=MAPD.M.sections.filter(s=>s.ch===ch);
  let lesson='';if(isL&&les){const k=lsCount(ch,les),st=lsResume(ch,les),mins=les.sittings.reduce((a,s)=>a+lsMin(s),0);
    lesson=`<section class="dk-box"><h3>${esc(STR.dk.lessonOf(lsName(ch)))}</h3><p class="xs mut">${esc(STR.ls.chLine(les.sittings.length,mins,lsCardsOf(les).length))} · ${esc(STR.ls.stepsDone(k.done,k.n))}</p>${dBar(k.done,k.n)}
      ${st?`<button type="button" class="btn${opener?'':' pri'}" data-go="${esc(lsHash(ch,st))}">${esc(k.done?STR.dk.contLesson:STR.dk.startLesson)}</button>`:`<button type="button" class="btn" data-go="lesson=${esc(ch)}">${esc(STR.ls.openDone)}</button>`}</section>`;}
  else if(isL&&!LS.err[ch])lesson=`<section class="dk-box"><p class="xs mut">${esc(STR.ls.loading)}</p></section>`;
  const first=cards.find(x=>lnStatus(x.id)==='none')||cards[0],scs=(SC.idx?SC.idx.scenes:[]).filter(s=>s.cards.some(i=>i.startsWith(ch+'.')));
  const start=(first?dRow('card='+first.id,first.title,STR.dk.cardKind+' · '+first.id,icon('fwd',18)):'')+scs.slice(0,2).map(s=>dRow('scene='+s.id,s.title,STR.nav.scene+' · '+STR.vw.daysRange(s.days),icon('fwd',18))).join('');
  return `<div class="dk-ov" data-dfill="chap" data-ch="${esc(ch)}" data-op="${opener?1:''}"><p class="dk-eye">${esc(STR.dk.chEye)}</p><h2 tabindex="-1" data-mvfocus>${esc(STR.dk.glance(ch))}</h2>${opener?`<p>${esc(c.title)}</p>`:''}
    <div class="dk-stats">${dStat(ma+' / '+L.length,STR.dk.mastered)}${dStat(LN.idx?cards.length:'…',STR.dk.cards)}${dStat(x1+' / '+L.length,STR.dk.researched)}</div>
    ${opener?`<button type="button" class="btn pri dk-wide" data-go="map=${esc(ch)}">${esc(STR.mv.openCh)} ${icon('fwd',18)}</button>`:''}${lesson}
    ${start?`<h3>${esc(STR.startT)}</h3><div data-rove="list">${start}</div>`:''}
    <h3>${esc(STR.dk.sections)}</h3><div data-rove="list">${secs.map(s=>`<button type="button" class="lrow dk-row" data-ri data-go="map=${esc(ch)}&sec=${esc(s.id)}"><span class="id">${esc(s.id)}</span><span class="nm">${esc(s.title)}</span>${dNum(L.filter(o=>o.sec===s.id).length,STR.concepts)}</button>`).join('')}</div></div>`;}
/* a concept: the buttons at the top of its page, on every device (OCM: a concept found by search or on the map leads to its card in one tap). Phone + tablet:
   no second 3D button (Open in 3D is lower on the page), and the row keeps its height while the card list loads, so nothing below it moves */
const dCardOf=id=>LN.idx?LN.idx.cards.find(c=>c.id===id&&lnVisible(c)):null;
const dHere=id=>ROUTE.name==='card'&&ROUTE.id===id;   // this page in a sheet over its own card (26-nav.js): a button would lead nowhere, so it says so
const dNoCard=w=>LN.idx?w:LN.err?STR.dk.cardErr:STR.ln.loading;   // no card · the list did not load · still loading
function dActs(id){const card=dCardOf(id),s=scenesFor(id)[0];
  return `<div class="row dk-acts" data-dfill="acts" data-id="${esc(id)}">${card&&dHere(id)?`<span class="sm mut">${esc(STR.gn.hereNow)}</span>`:card?`<button type="button" class="btn pri" data-go="card=${esc(id)}">${esc(STR.dk.openCard)}</button>`:`<span class="t-only sm mut">${esc(dNoCard(STR.dk.noCard))}</span>`}${s?`<button type="button" class="btn d-only" data-go="scene=${esc(s.id)}">${icon('scene',18)} ${esc(STR.dk.open3d)}</button>`:''}</div>`;}
/* the same page, lower: the row "Card" */
function dCardRow(id){const c=dCardOf(id);
  return `<dd class="dk-cardrow" data-dfill="card" data-id="${esc(id)}">${c&&dHere(id)?esc(c.title)+' · '+esc(STR.gn.hereNow):c?`<div class="links"><button type="button" class="lk" data-go="card=${esc(id)}">${esc(STR.dk.openCard)} · ${esc(c.title)}</button></div>`:esc(dNoCard(STR.planned))}</dd>`;}
/* the last row, "3D": it used to be missing when the page was drawn before the list of scenes arrived */
function dSceneRow(id){const L=scenesFor(id);
  return `<div class="dk-scrow" data-dfill="scenes" data-id="${esc(id)}">${L.length?`<dt>${esc(STR.nav.scene)}</dt><dd><div class="links">${L.map(s=>`<button type="button" class="lk" data-go="scene=${esc(s.id)}">${esc(STR.vw.open)} · ${esc(s.title)}</button>`).join('')}</div></dd>`:''}</div>`;}
/* load what the panes show, then fill them where they are (no redraw: scroll and focus stay) */
function dNeed(ch){const con=ROUTE.name==='concept',w=[];if(!isDesk()&&!con)return;   // touch: only a concept page needs the card list
  if(!LN.idx&&(con||!LN.err)){const again=!!LN.err;LN.err=null;if(again)dFill();   // a concept page asks again after a failed load
    const id=ROUTE.id,p=lnLoad();w.push(p);if(con)p.catch(()=>null).then(()=>{if(ROUTE.name==='concept'&&ROUTE.id===id)deskSay(dCardOf(id)?STR.dk.openCard:dNoCard(STR.dk.noCard));});}   // the change is spoken once
  if(!SC.idx&&!SC.err)w.push(scIndexLoad());
  if(!isDesk()){w.forEach(p=>p.catch(()=>null).then(dFill));return;}   // each on its own: Open card never waits for the scenes
  if(ch&&CONFIG.learn.lessons.includes(ch)&&!LS.les[ch]&&!LS.err[ch])w.push(lsLoad(ch));
  if(w.length)Promise.all(w.map(p=>Promise.resolve(p).catch(()=>null))).then(dFill);}
function dFill(){$$('[data-dfill]').forEach(h=>{const k=h.dataset.dfill,x=k==='chap'?dChap(h.dataset.ch,!!h.dataset.op):k==='card'?dCardRow(h.dataset.id):k==='scenes'?dSceneRow(h.dataset.id):dActs(h.dataset.id);if(h.outerHTML!==x&&!h.contains(document.activeElement))h.outerHTML=x;});roveSync();}
onDevice(()=>{if(isDesk()&&DK_MAP.includes(ROUTE.name))dNeed(ROUTE.ch||ROUTE.pick);});

/* ---------- canvas: one chapter ---------- */
function dChapter(ch,o){const V=MAPD.M.vocab,all=dChs(ch.id),L=all.filter(bmPassF),n=l=>all.filter(x=>x.layer===l).length,mix=Object.keys(V.layer).filter(l=>l!=='none'&&n(l));
  return `<p class="dk-eye">${esc(ch.id)} · ${all.length} ${esc(STR.concepts)}${ch.pages?` · ${pages(ch.pages)} (${esc(STR.locator)})`:''}</p><div class="row dk-t"><h1>${esc(ch.title)}</h1>${editBtn('chapter',ch.id,'tools/map/concepts.txt (sections of '+ch.id+')')}</div>
    ${mix.length?`<div class="bm-mix" role="img" aria-label="${esc(mix.map(l=>V.layer[l]+' '+n(l)).join(', '))}">${mix.map(l=>`<span class="L-${esc(l)}" style="width:${n(l)/all.length*100}%"></span>`).join('')}</div>
    <ul class="bm-mix-key">${mix.map(l=>`<li>${sw(l)} ${esc(V.layer[l])} <b>${n(l)}</b></li>`).join('')}</ul>`:''}
    ${L.length<all.length?`<p class="sm" role="status">${esc(STR.shown(L.length,all.length))}</p>`:''}
    <div class="dk-secs" data-rove="list">${MAPD.M.sections.filter(s=>s.ch===ch.id).map(s=>{const ss=L.filter(x=>x.sec===s.id),hit=ROUTE.sec===s.id;if(!ss.length&&!hit)return '';
      return `<section><h2 class="bm-sec${hit?' hit':''}" data-sec="${esc(s.id)}"${hit?' data-focus-first':''}>${esc(s.id)} ${esc(s.title)} <span class="xs mut">${s.pages?'· '+pages(s.pages):''}</span></h2>${ss.map(x=>crow(x,!!o&&o.id===x.id,' data-ri')).join('')||`<p class="xs mut">${esc(STR.src.secEmpty)}</p>`}</section>`;}).join('')}</div>`;}
/* a filter changed on a chapter page (the home repaints itself, 11-bookmap.js bmRefreshTree) */
function dMapRepaint(){const t=$('.dk-ptree');if(t)t.innerHTML=dTree();const c=$('.dk-canvas');if(c&&ROUTE.ch){const ch=MAPD.M.chapters.find(x=>x.id===ROUTE.ch);if(ch)c.innerHTML=dChapter(ch,ROUTE.name==='concept'?MAPD.byId[ROUTE.id]:null);}roveSync();}
const dHomeHead=()=>`<div class="d-only dk-h"><h1>${esc(ROUTE.name==='explore'?STR.mv.tabExplore:STR.mapTitle)}</h1><p class="sm mut">${esc(STR.dk.bookLine(MAPD.M.chapters.length,MAPD.C.length))}</p></div>`;

/* ---------- Learn: chapters │ list │ preview ---------- */
const DK_ST=['none','read','und','exp'];
function dLnSide(){const L=lnList(),by={};L.forEach(c=>{const g=c.id.slice(0,3);(by[g]||(by[g]=[])).push(c);});const due=lnDeckDue().length,all=lnDeckAll().length;
  return `<h2>${esc(STR.dk.byChapter)}</h2><div data-rove="list">${CONFIG.learn.groups.filter(g=>by[g]).map(g=>`<button type="button" class="lrow dk-row" data-ri data-dkgrp="${esc(g)}"><span class="nm">${esc(STR.ln.groups[g]||STR.ln.groupOf(g))}</span>${dNum(by[g].length,STR.dk.cards)}</button>`).join('')}</div>
    <h3>${esc(STR.ln.progressT)}</h3><ul class="dk-key">${DK_ST.map(s=>`<li><span aria-hidden="true">${lnPie(s)}</span> ${esc(STR.ln.st[s])} <b class="num">${L.filter(c=>lnStatus(c.id)===s).length}</b></li>`).join('')}</ul>
    <section class="dk-box"><h3>${esc(STR.ln.deckT)}</h3><p class="xs mut">${esc(all?(due?STR.ln.due(due):STR.ln.dueNone):STR.ln.deckEmpty)}</p>${all?`<button type="button" class="btn" data-go="deck">${esc(due?STR.ln.deckStart(due):STR.ln.practise)}</button>`:''}</section>`;}
function dLnLine(){const L=lnList(),due=lnDeckDue().length;return `<p class="d-only sm mut dk-line">${DK_ST.map(s=>L.filter(c=>lnStatus(c.id)===s).length+' '+esc(STR.ln.st[s])).join(' · ')}${due?` · <button type="button" class="lk" data-go="deck">${esc(STR.ln.due(due))}</button>`:''}</p>`;}
function dPickCard(){const L=lnList();return (LN.pick&&L.find(c=>c.id===LN.pick))||(state.last.card&&L.find(c=>c.id===state.last.card))||L.find(c=>lnStatus(c.id)==='none')||L[0]||null;}
function dPrev(){const m=dPickCard();if(!m)return `<p class="mut">${esc(STR.ln.filtNone)}</p>`;const id=m.id,c=LN.open[id],o=MAPD.byId&&MAPD.byId[id],s=scenesFor(id)[0],i=DK_ST.indexOf(lnStatus(id));
  const chip=(ok,t)=>`<li class="badge${ok?' on':''}">${ok?'✓ ':''}${esc(t)}</li>`,body=c&&c.body[lnLevel(c)],para=body?[].concat(body).map(x=>typeof x==='string'?x:x.text||'').filter(Boolean)[0]||'':'';
  return `<p class="dk-eye">${esc(STR.dk.preview)} · ${esc(id)}${o?' · '+esc(STR.tierShort(o.tier)):''}</p><h2>${esc(m.title)}</h2>
    ${c?`<h3>${esc(STR.ln.objT)}</h3><p>${esc(c.objective.text)}</p>`:`<p class="mut" role="status">${esc(LN.gone.has(id)?STR.ln.loadFail:STR.ln.loading)}</p>`}
    <ul class="dk-chips" aria-label="${esc(STR.ls.stepsOf(m.title))}">${chip(i>=1,STR.ls.kind.read)}${c?chip(i>=2,STR.ls.kind.check+' · '+STR.dk.questions(c.checks.length)):''}${s?chip(false,'3D'):''}${c&&c.remember?chip(false,STR.ls.kind.remember+' · '+c.remember.length):''}</ul>
    <button type="button" class="btn pri dk-wide" data-go="card=${esc(id)}">${esc(STR.dk.openCard)}</button>
    ${para?`<h3>${esc(STR.dk.inShort)}</h3><p>${esc(lnPlain(para))}</p>`:''}
    ${s?`<h3>${esc(STR.nav.scene)}</h3>${dRow('scene='+s.id,s.title,STR.vw.daysRange(s.days),icon('fwd',18))}`:''}
    ${o&&o.prereq.length?`<h3>${esc(STR.needs)}</h3><div class="links">${o.prereq.filter(x=>MAPD.byId[x]).map(x=>`<button type="button" class="lk" data-go="${lnList().some(y=>y.id===x)?'card':'concept'}=${esc(x)}">${esc(MAPD.byId[x].name)}</button>`).join('')}</div>`:''}`;}
function dPrevPaint(){const h=$('#dkPrev');if(!h)return;const m=isDesk()?dPickCard():null;
  $$('#lnCardsBody .ln-rowc').forEach(b=>{if(m&&b.dataset.go==='card='+m.id)b.setAttribute('aria-current','true');else b.removeAttribute('aria-current');});   // touch: no row is picked, a tap opens the card
  if(!isDesk())return;h.innerHTML=dPrev();roveSync();
  if(m&&!LN.open[m.id]&&!LN.gone.has(m.id))lnCard(m.id).then(()=>{const q=dPickCard();if(ROUTE.name==='cards'&&q&&q.id===m.id)dPrevPaint();},()=>{LN.gone.add(m.id);if(ROUTE.name==='cards')dPrevPaint();});}
onDevice(()=>{if(ROUTE.name==='cards')dPrevPaint();});
/* desktop list: a click (or an arrow) shows the card in the preview; a click on the shown one, Enter or Open card opens it */
document.addEventListener('click',e=>{if(!isDesk()||ROUTE.name!=='cards')return;
  const g=e.target.closest('[data-dkgrp]');if(g){if(LN.view!=='chapter'){LN.view='chapter';lnCardsRepaint();}
    if(!document.getElementById('lnG-'+g.dataset.dkgrp)){const f=$('#lnFiltSh [data-ln=filtclear]');if(f)f.click();cmdPaint();}   // a filter hid that chapter: show it
    const t=document.getElementById('lnG-'+g.dataset.dkgrp);if(t)t.scrollIntoView({block:'start',behavior:motionReduced()?'auto':'smooth'});return;}
  const b=e.target.closest('#lnCardsBody .ln-rowc[data-go^="card="]');if(!b||b.getAttribute('aria-current')==='true')return;
  e.preventDefault();e.stopPropagation();LN.pick=b.dataset.go.slice(5);dPrevPaint();const pc=dPickCard();if(pc)deskSay(STR.dk.preview+': '+pc.title);const p=$('#dkPrev');if(p)p.scrollTop=0;},true);

/* ---------- Lessons: lessons │ path │ next step ---------- */
function dLsList(cur){return `<h2>${esc(STR.ls.pathT)}</h2><p class="xs mut">${esc(STR.dk.lsLead)}</p><div data-rove="list">${CONFIG.learn.lessons.map(ch=>{const L=LS.les[ch];if(!L)return `<p class="sm mut">${esc(lsName(ch))}</p>`;const c=lsCount(ch,L),mins=L.sittings.reduce((a,s)=>a+lsMin(s),0);
    return `<button type="button" class="lrow dk-row dk-les" data-ri data-go="lesson=${esc(ch)}"${cur===ch?' aria-current="true"':''}><span class="nm">${esc(lsName(ch))}<br><span class="xs mut">${esc(STR.ls.chLine(L.sittings.length,mins,lsCardsOf(L).length))}</span>${dBar(c.done,c.n)}<span class="xs mut">${esc(STR.ls.stepsDone(c.done,c.n))}</span></span></button>`;}).join('')}</div>`;}
function dNext(ch){const L=LS.les[ch],st=L&&lsResume(ch,L);if(!st)return `<div class="dk-ov"><p class="dk-eye">${esc(STR.ls.nextStep)}</p><h2>${esc(STR.dk.allDone)}</h2><p class="sm">${esc(STR.ls.allDone)}</p><button type="button" class="btn" data-go="mix">${esc(STR.ls.mixT)}</button></div>`;
  const all=lsSteps(L),sit=all.filter(s=>s.si===st.si),pos=sit.findIndex(s=>s.id===st.id)+1,c=LN.open[st.card],after=all.slice(all.findIndex(s=>s.id===st.id)+1).filter(s=>lsState(ch,s)==='open').slice(0,4);
  return `<div class="dk-ov"><p class="dk-eye">${esc(STR.ls.nextStep)}</p><h2>${esc(STR.ls.kind[st.kind])}: ${esc(lnTitle(st.card))}</h2><p class="xs mut">${esc(st.card)} · ${esc(STR.ls.sitN(st.si+1))} · ${esc(STR.ls.stepOf(pos,sit.length))}</p>
    <ul class="dk-chips" aria-label="${esc(STR.ls.stepsOf(lnTitle(st.card)))}">${all.filter(s=>s.card===st.card).map(s=>{const k=lsState(ch,s);return `<li class="badge${k==='done'?' on':''}"${s.id===st.id?' aria-current="step"':''}><span aria-hidden="true">${LS_MARK[k]}</span> ${esc(STR.ls.kind[s.kind])}<span class="sr"> — ${esc(STR.ls.stState[k])}</span></li>`;}).join('')}</ul>
    <p class="sm">${esc(STR.ls.how[st.kind])}</p>
    <div class="row"><button type="button" class="btn pri" data-go="${esc(lsHash(ch,st))}" data-fk="dk-go">${esc(STR.dk.goTo)}</button>${lsState(ch,st)==='open'?`<button type="button" class="btn" data-dkskip="${esc(st.id)}" data-ch="${esc(ch)}" data-fk="dk-skip">${esc(STR.ls.skip)}</button>`:''}</div>
    ${c?`<h3>${esc(STR.ln.objT)}</h3><p>${esc(c.objective.text)}</p>`:''}
    ${after.length?`<h3>${esc(STR.dk.afterThat)}</h3><div data-rove="list">${after.map(s=>dRow(lsHash(ch,s),STR.ls.kind[s.kind]+': '+lnTitle(s.card),STR.ls.sitN(s.si+1),icon('fwd',18))).join('')}</div>`:''}</div>`;}
document.addEventListener('click',e=>{const b=e.target.closest('[data-dkskip]');if(!b)return;lsMark(b.dataset.ch,b.dataset.dkskip,'skip');render();});

/* ---------- 3D: scenes ---------- */
function dScenes(){const S=SC.idx?SC.idx.scenes:[];return `<h2 class="dk-eye">${esc(STR.dk.scenesN(S.length))}</h2><div data-rove="list">${S.map(s=>dRow('scene='+s.id,s.title,STR.vw.daysRange(s.days)+' · '+STR.vw.cardsN(s.cards.length),'',ROUTE.id===s.id)).join('')}</div>`;}

/* ---------- Today: three columns of equal height from the same parts ---------- */
function dToday(p){const les=CONFIG.learn.lessons.filter(ch=>LS.les[ch]).map(ch=>{const c=lsCount(ch,LS.les[ch]);
    return `<button type="button" class="lrow dk-row" data-ri data-go="lesson=${esc(ch)}"><span class="nm">${esc(lsName(ch))}</span>${dBar(c.done,c.n)}${dNum(c.done+' / '+c.n,STR.dk.stepsSr)}</button>`;}).join('');
  const lesBox=`<section class="card dk-tles" aria-labelledby="tdLesT"><h2 id="tdLesT">${esc(STR.ls.pathT)}</h2>${les?`<div data-rove="list">${les}</div>`:`<p class="mut sm" role="status">${esc(STR.ls.loading)}</p>`}</section>`;
  const hero=p.hero.replace('<div class="stats">',`<h1>${esc(STR.todayTitle)}</h1><div class="stats">`),stats=p.stats.replace('class="btn pri"','class="btn"').replace(esc(STR.researched),esc(STR.dk.researched));   // one primary per view (D-036): Start
  return `<div class="d-only td-dk"><div data-pane="start" role="region" aria-label="${esc(STR.dk.tdStart)}">${dIds(hero+p.start)}</div><div data-pane="plan" role="region" aria-label="${esc(STR.dk.tdPlan)}">${dIds(p.plan)}${lesBox}</div><div data-pane="more" role="region" aria-label="${esc(STR.dk.tdMore)}">${dIds(p.watch+p.next+stats+p.coming)}</div></div>`;}
