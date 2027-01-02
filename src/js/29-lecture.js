/* Biology Studio — lectures (LEC1a: the saved 3D views; LEC1b adds the class view here). Owner docs: docs/lecture-spec.md (format), docs/scene-spec.md §8b (saved view), build/design-plan.md §2.
   A lecture file is content/<book>/lectures/<id>.json; it holds no facts (tools/lecture-check). Today only testing mode sees it: ?test=1&debug=lecture lists every saved view on the 3D tab and opens each one,
   full stage or half stage (beside the slide's words), with Reveal. Learners see no change.
   One view at a time lives in SC.lec (memory only, A1): {scene, day, cam, zoom (a ceiling), labels, lock, mask, ends, rev, fresh, keep}. 13-viewer.js asks lvNow() / lvLock() / lvMask() / lvMute();
   it never stands in an address, so a shared link can't freeze a viewer. Leaving the scene gives the reader's own view of it back (keep).
   EDIT: words in STR.lv · which lectures exist: CONFIG.lectures · the end words' distance: LV.gap. */
'use strict';
const LV={files:{},err:null,half:false,gap:10,seen:new Set()};   // seen: pictures revealed since the lecture was opened; Back never hides a day again (RULES B2)
const lvTest=()=>FLAGS.test&&dbgOn('lecture');
function lvLoad(){if(!LV.p)LV.p=Promise.all(CONFIG.lectures.list.map(id=>cdJson(CONFIG.lectures.dir+id+'.json').then(L=>{LV.files[id]=L;}))).catch(e=>{LV.err=e&&e.message||String(e);});return LV.p;}
/* pure (91-tests): every picture of a lecture in slide order → [{key, slide, n, step, view, labels}]; a step's own label list wins over the view's (lecture-spec §4) */
function lvSteps(L){const V=Object.fromEntries(L.views.map(v=>[v.id,v]));return L.slides.flatMap((s,i)=>(s.steps||[]).map((st,j)=>({st,j})).filter(x=>V[x.st.view]).map(({st,j})=>({key:`${L.id}:${s.id}:${j+1}`,slide:s,n:i+1,step:j+1,view:V[st.view],labels:st.labels||V[st.view].cam.labels||[]})));}
/* pure: the view one step opens, as 13-viewer.js needs it */
function lvView(x,seen){const v=x.view;return {key:x.key,scene:v.scene,day:v.day,cam:v.cam,zoom:v.cam.zoom||1,labels:x.labels.slice(),lock:!!v.lock,mask:!!v.mask_day,ends:!!v.ends,rev:!!(seen&&seen.has(x.key)),fresh:true,step:x};}
function lvOpen(x){const was=SC.lec,same=was&&lvNow()&&was.scene===x.view.scene;if(was&&!same){const k=LV.seen;lvClose();LV.seen=k;}SC.lec={...lvView(x,LV.seen),keep:same?was.keep:null,lbl0:same?was.lbl0:SC.labels,seq:same?was.seq:null,sheet:false};
  dlog('lecture','open',x.key,x.view.id,'labels',x.labels.join(', ')||'none',SC.lec.lock?'locked':'');scStop();if(same)render();else go({name:'scene',id:x.view.scene});}
/* called before the scene's screen is drawn: sets everything the view lists, once per opening; a route that is not the view's own closes it */
function lvMount(S){const L=SC.lec;if(!L)return;if(L.seq==null)L.seq=HIST.seq;if(L.scene!==S.id||L.seq!==HIST.seq||ROUTE.day!=null||ROUTE.cam){lvClose();return;}
  requestAnimationFrame(lvFit);   // once more when the page is whole: the testing line above it moves the picture down
  if(!L.fresh)return;L.fresh=false;HIST.fresh=false;if(!L.keep)L.keep={...(SC.st[S.id]||{})};
  SC.st[S.id]={...scCamSt(S,L.cam),zoom:undefined,zoomed:false,day:L.day,cam:'lec:'+L.key,camFit:true};SC.cur=null;SC.mountNav=null;SC.labels=true;SC.discOpen=false;}
function lvClose(){const L=SC.lec;if(!L)return;SC.lec=null;LV.seen=new Set();SC.labels=L.lbl0;if(L.keep)SC.st[L.scene]=L.keep;SC.cur=null;DBG.lecture='';dlog('lecture','closed',L.key);}
function lvReset(){const L=SC.lec,b=[$('#vwReset'),$('#vwStage')].includes(document.activeElement);L.fresh=true;render();if(b||document.activeElement===document.body)$('#vwStage').focus({preventScroll:true});vzSay(STR.vw.resetDone);}
function lvReveal(){const L=lvNow();if(!L||L.rev)return;L.rev=true;LV.seen.add(L.key);render();vzSay(STR.lv.revealed(L.mask?STR.vw.dayLong(L.day):''));}
/* is the camera still where the view put it? (the Reset view chip) */
const lvHome=st=>{const L=SC.lec,d=Math.abs(((st.az-L.cam.az)%360+540)%360-180);return d<0.5&&Math.abs(st.el-L.cam.el)<0.5;};
/* the dock while locked: every held control stays in place, greyed, and says why (lecture-spec §3) */
const LV_HELD='[data-vw=dprev],[data-vw=dnext],[data-vw=play],[data-vw=chip],[data-vw=sheet],[data-gn=scene]';
function lvSync(){const vw=$('#vw'),L=lvNow();if(!vw||!L)return;const k=lvLock();vw.classList.add('lv-on');vw.classList.toggle('lv-lock',k);if(!k)return;
  $$(LV_HELD,vw).forEach(b=>{b.setAttribute('aria-disabled','true');b.setAttribute('aria-describedby','lvWhy');b.title=STR.lv.locked;});
  const sl=$('#vwDay');if(sl){sl.disabled=true;sl.setAttribute('aria-describedby','lvWhy');if(lvMask())sl.setAttribute('aria-valuetext',STR.lv.dayHidden);}
  const bar=$('#vwCtl .vw-bar');if(bar)bar.insertAdjacentHTML('beforebegin',`<p class="lv-why" id="lvWhy">${esc(STR.lv.locked)}</p>`);}
addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('#vw [aria-disabled=true],#gnPill');if(!b||!lvLock())return;e.preventDefault();e.stopImmediatePropagation();vzSay(STR.lv.locked);},true);   // one gate for every held control (and the trail, which names the scene's day)
/* Head end / Tail end: the body's own head-to-tail direction on the screen */
const lvAxis=E=>{const c=E.axisDirs().cranial,n=Math.hypot(c.x,c.y);return n<0.3?null:{x:c.x/n,y:c.y/n};};   // the body points at the viewer: no end to name (the compass still does)
/* the largest view of the whole model that stays clear of the stamp, notes, compass, scale bar and dock, with room for its labels and end words: a lecture's zoom is a ceiling (scene-spec §8b) */
function lvFill(stage,z,sh){const L=SC.lec,E=SC.eng,P=E.outline(),sr=stage.getBoundingClientRect(),g=6,W=stage.clientWidth,H=stage.clientHeight;if(!P||P.length<3)return null;
  const B=['#vwStamp','#vwDisc','#vwGiz','#vwScale','#lvWhy','#vwCtl .vw-bar','#vwCtl .vw-dfold'].map(s=>$(s)).filter(el=>el&&el.offsetParent!==null).map(el=>{const r=el.getBoundingClientRect(),l=el.id==='vwScale'?Math.min(r.left,r.right-lvScaleMax(W,H)-24):r.left;return {l:l-sr.left-g,r:r.right-sr.left+g,t:r.top-sr.top-g,b:r.bottom-sr.top+g};});
  const u=L.ends?lvAxis(E):null,e=u?lvSize(Object.values(STR.lv.ends),'vw-end'):null,lb=L.labels.length?lvSize(L.labels):null,flat=u&&Math.abs(u.x)>=Math.abs(u.y);
  const beside=u&&{e,at:flat?'beside':'tall'},tries=u?(flat?[beside,{e,at:'above'}]:[beside]):[{at:''}];let best=null;
  for(const q of tries)for(const s of lb&&L.labels.length>1?[0,1,2,3]:[0]){const r=lvFillZoom(P,B,W,H,z,sh,L.zoom,q,lb&&{...lb,split:s});if(r&&(!best||r.zoom>best.zoom*1.1))best={...r,at:q.at};}
  if(!best&&lb){const r=lvFillZoom(P,B,W,H,z,sh,L.zoom,tries[0],null);if(r)best={...r,at:tries[0].at};}   // no room for the labels (200 % text on a phone): the model still stays clear of the notes
  L.endAt=best?best.at:'beside';return best;}
/* how big the labels will be: a probe, because on the first drawing the real ones are not there yet */
function lvSize(words,cls=''){const box=$('#vwLbls');if(!box)return {w:84,h:28};const a=words.map(t=>{const s=document.createElement('span');s.className='vw-lb '+cls;s.style.visibility='hidden';s.innerHTML=(cls?'':'<i class="sw"></i>')+esc(t);box.appendChild(s);return s;}),r={w:Math.max(...a.map(x=>x.offsetWidth)),h:Math.max(...a.map(x=>x.offsetHeight))};a.forEach(s=>s.remove());return r;}
const lvScaleMax=(W,H)=>W<460||H<320?70:130;
/* pure (91-tests): outline P + note boxes B on a W × H stage at zoom z, shift sh → {zoom ≤ max, shift} or null; ex = the end words {e:{w,h}, at}, lb = a label's size (two must fit: over the model, or split: one over and one under it, 1 in the middle, 2 the lower one at the left end, 3 at the right end) */
function lvFillZoom(P,B,W,H,z,sh,max,ex,lb){const y0=(0.5+sh)*H,Q=P.map(p=>({x:p.x-W/2,y:p.y-y0})),x0=Math.min(...Q.map(q=>q.x)),x1=Math.max(...Q.map(q=>q.x)),t=Math.min(...Q.map(q=>q.y)),b=Math.max(...Q.map(q=>q.y)),G=LV.gap,
  ov=(a,c)=>a.l<c.r&&a.r>c.l&&a.t<c.b&&a.b>c.t,ax=[];Q.forEach((p,i)=>{const q=Q[(i+1)%Q.length];if(p.x!==q.x||p.y!==q.y)ax.push([p.y-q.y,q.x-p.x]);});
  const sep=(M,c)=>ax.some(([ux,uy])=>{let a0=1/0,a1=-1/0;for(const m of M){const v=m.x*ux+m.y*uy;if(v<a0)a0=v;if(v>a1)a1=v;}const V=[c.l*ux+c.t*uy,c.r*ux+c.t*uy,c.r*ux+c.b*uy,c.l*ux+c.b*uy];return a1<=Math.min(...V)||Math.max(...V)<=a0;});
  const extra=(k,cy)=>{const l=W/2+x0*k,r=W/2+x1*k,T=cy+t*k,D=cy+b*k,m=(T+D)/2,c=(l+r)/2,o=[],e=ex&&ex.e;
    if(ex&&ex.at==='beside')o.push({l:l-G-e.w,r:l,t:m-e.h/2,b:m+e.h/2},{l:r,r:r+G+e.w,t:m-e.h/2,b:m+e.h/2});else if(ex&&ex.at==='above')o.push({l,r:l+e.w,t:T-G-e.h,b:T},{l:r-e.w,r,t:T-G-e.h,b:T});
    else if(ex&&ex.at==='tall')o.push({l:c-e.w/2,r:c+e.w/2,t:T-G-e.h,b:T},{l:c-e.w/2,r:c+e.w/2,t:D,b:D+G+e.h});
    if(lb&&lb.split){const at=q=>q<2?c-lb.w/2:q===2?l:r-lb.w,a=at(lb.split===1?1:lb.split===2?3:2),d=at(lb.split);o.push({l:a,r:a+lb.w,t:T-12-lb.h,b:T},{l:d,r:d+lb.w,t:D,b:D+12+lb.h});}
    else if(lb)o.push({l:c-6-lb.w,r:c-6,t:T-12-lb.h,b:T},{l:c+6,r:c+6+lb.w,t:T-12-lb.h,b:T});return o;};
  const step=Math.max(3,Math.round(H/90)),ok=(k,cy)=>{const box={l:W/2+x0*k,r:W/2+x1*k,t:cy+t*k,b:cy+b*k},X=extra(k,cy);if([box,...X].some(a=>a.l<6||a.r>W-6||a.t<6||a.b>H-6))return false;if(X.some(a=>B.some(c=>ov(a,c))))return false;
    const near=B.filter(c=>ov(box,c));if(!near.length)return true;const M=Q.map(q=>({x:W/2+q.x*k,y:cy+q.y*k}));return near.every(c=>sep(M,c));};
  for(let k=max/z;k*z>0.2;k*=0.97){const mid=H/2-(t+b)/2*k;for(let d=0;d<H/2;d+=step)for(const cy of d?[mid+d,mid-d]:[mid]){const s=cy/H-0.5;if(Math.abs(s)<=0.45&&ok(k,cy))return {zoom:z*k,shift:s};}}
  return null;}
function lvEnds(E,W,H,cov,hit,placed,seen){const u=lvAxis(E),P=u?E.outline():null,ok0=P&&P.length>2,xs=ok0?P.map(p=>p.x):[0],ys=ok0?P.map(p=>p.y):[0],B={l:Math.min(...xs),r:Math.max(...xs),t:Math.min(...ys),b:Math.max(...ys)},c={x:(B.l+B.r)/2,y:(B.t+B.b)/2},up=u&&SC.lec.endAt==='above'&&Math.abs(u.x)>=Math.abs(u.y);
  for(const el of $$('#vwLbls .vw-end')){const s=el.dataset.end==='head'?1:-1;el.classList.toggle('hidden',!ok0);if(!ok0)continue;
    const w=el.offsetWidth,h=el.offsetHeight,v={x:u.x*s,y:u.y*s};let x,y,side;
    if(up){x=v.x>0?B.r-w:B.l;y=B.t-LV.gap-h;side={x:0,y:-1};}   // above its own end: on a narrow stage the model then has the whole width
    else{const t=scRayOut(P,c,v)+LV.gap,half=Math.abs(v.x)*w/2+Math.abs(v.y)*h/2;x=c.x+v.x*(t+half)-w/2;y=c.y+v.y*(t+half)-h/2;side={x:-v.y,y:v.x};}
    let ok=null;for(let d=0;d<=120&&!ok;d+=6)for(const q of d?[d,-d]:[0]){if(up&&q<0)continue;const l=Math.max(4,Math.min(W-4-w,x+side.x*q)),tp=Math.max(cov+4,Math.min(H-4-h,y+side.y*q)),r={l,t:tp,r:l+w,b:tp+h};if(!hit(r)){ok=r;break;}}   // pushed off the dock and the notes, never off the stage
    if(!ok){el.classList.add('hidden');continue;}
    placed.push({l:ok.l-3,t:ok.t-3,r:ok.r+3,b:ok.b+3});el.style.transform=`translate(${Math.round(ok.l)}px,${Math.round(ok.t)}px)`;seen.push(el.textContent);}
  const L=SC.lec;if(dbgOn('lecture')&&L)DBG.lecture=`lecture ${L.key} · ${L.step.view.id} · labels ${L.labels.join(', ')||'none'}${L.lock?' · lock'+(L.rev?' (open)':''):''}${L.mask&&!L.rev?' · day hidden':''} · zoom ${L.zoom} asked, ${E.state().zoom.toFixed(2)} used`;}
/* ---------- testing mode: the list on the 3D tab, the strip over an open view ---------- */
function lvList(){if(!lvTest()||!CONFIG.lectures.list.length)return '';const all=CONFIG.lectures.list.map(id=>LV.files[id]);
  if(LV.err||all.some(x=>!x)){if(!LV.err)lvLoad().then(()=>{if(ROUTE.name==='scene'&&!ROUTE.id)render();});return `<p class="mut" role="status">${esc(LV.err?STR.lv.fail+' ('+LV.err+')':STR.vw.loading)}</p>`;}
  return all.map(L=>{const X=lvSteps(L);return `<section class="lv-list"><h2>${esc(STR.lv.listT(L.title))}</h2><p class="sm mut">${esc(STR.lv.listLead)}</p><ul>${L.views.map(v=>{const own=X.filter(x=>x.view===v),seen=new Set();
    return `<li><b class="mono">${esc(v.id)}</b> <span class="sm">${esc(STR.vw.dayLong(v.day))}${v.lock?' · '+esc(STR.lv.lockW):''}${v.mask_day?' · '+esc(STR.lv.maskW):''}</span>${own.filter(x=>{const k=x.labels.join();return seen.has(k)?false:seen.add(k);}).map(x=>`<button type="button" class="btn sm" data-lv="open" data-k="${esc(x.key)}" data-fk="lv-${esc(x.key)}" aria-label="${esc(STR.lv.openL(v.id,x.slide.title,x.labels))}">${esc(STR.lv.slideN(x.n))} · ${esc(x.labels.join(', ')||STR.lv.noLbl)}</button>`).join('')}</li>`;}).join('')}</ul></section>`;}).join('');}
/* a sheet that opens or closes over the picture is a route change too, but not a way out of the view */
function lvStay(){if(SC.lec)SC.lec.seq=HIST.seq;}
const lvAll=()=>Object.values(LV.files).flatMap(lvSteps);
function lvFrame(){const L=SC.lec,x=L.step,all=lvAll(),i=all.findIndex(q=>q.key===L.key),b=(a,t,dis,ex='')=>`<button type="button" class="btn sm" data-lv="${a}" data-fk="lv-b-${a}"${dis?' disabled':''}${ex}>${esc(t)}</button>`;
  return `<div class="lv${LV.half?' lv-half':''}${['dev-p','dev-pl'].includes(DEV.cls)&&parseFloat(getComputedStyle(document.documentElement).fontSize)>=24?' lv-big':''}" id="lvBox"><div class="lv-bar" role="group" aria-label="${esc(STR.lv.bar)}"><b class="mono">${esc(x.view.id)}</b>${b('prev',STR.lv.prev,i<1)}${b('next',STR.lv.next,i<0||i>=all.length-1)}${L.lock?b('reveal',STR.lv.reveal,L.rev):''}${b('half',STR.lv.half,false,` aria-pressed="${LV.half}"`)}${b('close',STR.lv.close)}${L.lock&&!L.rev?`<span class="lv-why2" aria-hidden="true">${esc(STR.lv.locked)}</span>`:''}</div>
    <div class="lv-row"><div id="vwHost"></div>${LV.half?lvWords(x):''}</div></div>`;}
/* the slide's words beside the picture, as far as LEC1a needs them to judge a half stage; the real slide is LEC1b */
function lvWords(x){const s=x.slide,c=s.check&&LV.cards&&LV.cards[s.check.split('#')[0]],q=c&&c.checks.find(k=>k.id===s.check.split('#')[1]);
  if(s.check&&!c){const id=s.check.split('#')[0];cdJson(CONFIG.cards.dir+id+'.json').then(j=>{(LV.cards||(LV.cards={}))[id]=j;if(lvNow()&&LV.half)render();}).catch(()=>{});}
  return `<section class="lv-words" data-pane="words" aria-label="${esc(STR.lv.words)}"><h2>${esc(s.title)}</h2>${s.ask||q?`<p>${esc(s.ask||q.prompt)}</p>`:''}${q&&q.options.every(o=>typeof o==='string')?`<ol type="A">${q.options.map(o=>`<li>${esc(o)}</li>`).join('')}</ol>`:''}${s.line?`<p>${esc(s.line)}</p>`:''}</section>`;}
document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('[data-lv]');if(!b)return;const a=b.dataset.lv,all=lvAll(),L=SC.lec;
  if(a==='open'){const x=all.find(q=>q.key===b.dataset.k);if(x)lvOpen(x);return;}if(!L)return;
  if(a==='prev'||a==='next'){const x=all[all.findIndex(q=>q.key===L.key)+(a==='next'?1:-1)];if(x){lvOpen(x);if([document.body,$('#cpT')].includes(document.activeElement)){const o=$(`[data-lv=${a}]:not(:disabled)`)||$('[data-lv=half]');if(o)o.focus({preventScroll:true});}}}
  else if(a==='reveal'){lvReveal();const o=$('[data-lv=half]');if(o)o.focus({preventScroll:true});}
  else if(a==='half'){LV.half=!LV.half;L.fresh=true;render();}
  else if(a==='close')go('scene');});
/* the picture fills what the strip leaves; upright, a half stage is the top half (the viewer's own sheet rules set --vw-h) */
function lvFit(){const s=$('#lvBox .lv-row');if(!s)return;const h=Math.max(160,Math.floor(lookArea().bot-s.getBoundingClientRect().top-scrollY-10))+'px';if(s.style.getPropertyValue('--lv-h')!==h)s.style.setProperty('--lv-h',h);}
addEventListener('resize',lvFit);
