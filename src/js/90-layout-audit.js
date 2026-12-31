/* Biology Studio — layout audit (RULES C8 + C13), run by tools/layout-check on every size and by ?debug=layout (button in the overlay).
   Ported from DrumPath v36 14-layout-check.js, plus tap size, text size and fixed-over-controls. Owner doc: build/design-plan.md §7.
   Checks the current screen: overlap · spill · page-wider · tap < --tap · text < --fs-min · fixed/sticky bars covering a control · a word split mid-word in a list title or h1 (L1F)
   · U2 part 2 (D-087): ctrl-overlap (boxes or tap areas of two controls) · ring-touch (boxes grown by box-shadow spread / outline) · pill-wrap · slider-label
   · stage-collide (3D labels vs labels, stamp, notes, gizmo, scale) · no-scroll-cue (a side panel hides content with no "More ↓"). Each has a --selftest case in tools/layout-check.
   · U3b: label-on-model (a scene label on the model's outline) · frame-small (model < 50 % of the stage's width and height at the start view).
   EDIT: thresholds come from the CSS tokens; skip an element on purpose with data-layout-skip. */
'use strict';
function layoutAudit(root){
  root=root||document.body;const issues=[],W=document.documentElement.clientWidth,H=innerHeight,cs=getComputedStyle(document.documentElement);
  const px=v=>{const d=document.createElement('div');d.style.cssText='position:absolute;visibility:hidden;width:'+v;document.body.appendChild(d);const w=d.getBoundingClientRect().width;d.remove();return w;};
  const TAP=px(cs.getPropertyValue('--tap').trim()||'44px'),FSMIN=px(cs.getPropertyValue('--fs-min').trim()||'12px');
  const closedIn=el=>{for(let d=el.closest('details:not([open])');d;d=d.parentElement&&d.parentElement.closest('details:not([open])')){const sm=d.querySelector(':scope>summary');if(!(sm&&sm.contains(el)))return true;}return false;};
  const vis=el=>{if(closedIn(el))return false;const s=getComputedStyle(el);if(s.display==='none'||s.visibility==='hidden'||+s.opacity===0)return false;const r=el.getBoundingClientRect();return r.width>0&&r.height>0;};
  const scrollsX=el=>{for(let p=el.parentElement;p&&p!==document.body;p=p.parentElement){const o=getComputedStyle(p).overflowX;if(o==='auto'||o==='scroll')return p;}return null;};
  const name=el=>{let s=el.tagName.toLowerCase();if(el.id)s+='#'+el.id;const c=[...el.classList].slice(0,2).join('.');if(c)s+='.'+c;const t=(el.textContent||'').trim().replace(/\s+/g,' ').slice(0,28);return s+(t?' “'+t+'”':'');};
  const skip=el=>el.closest('svg,textarea,select,#dbg,[data-layout-skip],.sr');
  const clipTo=(el,r)=>{let L=r.left,T=r.top,R=r.right,B=r.bottom;for(let p=el;p&&p!==document.body;p=p.parentElement){const s=getComputedStyle(p);
    if(s.overflowX!=='visible'||s.overflowY!=='visible'){const q=p.getBoundingClientRect();L=Math.max(L,q.left);T=Math.max(T,q.top);R=Math.min(R,q.right);B=Math.min(B,q.bottom);}}
    return R-L>1&&B-T>1?{left:L,top:T,right:R,bottom:B}:null;};
  const boxes=[],tw=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,{acceptNode:n=>n.textContent.trim()?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_REJECT});let n;
  while((n=tw.nextNode())){const el=n.parentElement;if(!el||!vis(el)||skip(el))continue;const rg=document.createRange();rg.selectNodeContents(n);
    for(const r0 of rg.getClientRects()){if(r0.width<2||r0.height<2)continue;const r=clipTo(el,r0);if(r)boxes.push({el,r});}
    const fs=parseFloat(getComputedStyle(el).fontSize);if(fs+0.01<FSMIN&&!el.closest('.mono.slog'))issues.push({kind:'text-small',what:name(el)+' '+fs+'px < '+FSMIN+'px'});}
  // 1. text overlapping other text (not nested; fixed/sticky bars excluded — check 6 covers them)
  const seen=new Set();
  for(let i=0;i<boxes.length;i++)for(let j=i+1;j<boxes.length;j++){const a=boxes[i],b=boxes[j];if(a.el===b.el||a.el.contains(b.el)||b.el.contains(a.el))continue;
    const x=Math.min(a.r.right,b.r.right)-Math.max(a.r.left,b.r.left),y=Math.min(a.r.bottom,b.r.bottom)-Math.max(a.r.top,b.r.top);
    if(x>2&&y>3){const fx=e=>{for(let p=e;p;p=p.parentElement){const s=getComputedStyle(p).position;if(s==='fixed'||s==='sticky')return true;}return false;};if(fx(a.el)||fx(b.el))continue;
      const k=name(a.el)+'|'+name(b.el);if(!seen.has(k)){seen.add(k);issues.push({kind:'overlap',what:name(a.el)+'  ⟷  '+name(b.el)});}}}
  // 2. text spilling out of its own box
  root.querySelectorAll('*').forEach(el=>{if(!vis(el)||skip(el)||el.closest('input'))return;const s=getComputedStyle(el);if(![...el.childNodes].some(c=>c.nodeType===3&&c.textContent.trim()))return;
    if(el.scrollWidth>el.clientWidth+2&&s.overflowX==='visible'&&s.textOverflow!=='ellipsis'&&el.clientWidth>0&&s.display!=='inline')issues.push({kind:'spill',what:name(el)+' needs '+el.scrollWidth+'px, has '+el.clientWidth+'px'});});
  // 3. page wider than the screen (sideways scroll only inside areas meant to scroll, §8a rule 6)
  if(document.documentElement.scrollWidth>W+1){const wide=[...root.querySelectorAll('*')].filter(el=>vis(el)&&!scrollsX(el)&&el.getBoundingClientRect().right>W+1&&getComputedStyle(el).position!=='fixed');
    issues.push({kind:'page-wider',what:'page '+document.documentElement.scrollWidth+'px on '+W+'px: '+wide.filter(el=>!wide.some(o=>o!==el&&o.contains(el))).slice(0,4).map(name).join(', ')});}
  // 4. tap targets smaller than --tap (touch 44, mouse 36), visible part only
  const ctrls=[...root.querySelectorAll('button,a[href],input:not([type=file]):not(.sr),select,summary,[role=button],label.btn')].filter(el=>vis(el)&&!el.closest('#dbg,[data-layout-skip],.sr'));
  ctrls.forEach(el=>{const r=el.getBoundingClientRect();if(el.closest('.sr'))return;
    if(el.matches('input[type=checkbox],input[type=radio]')){const l=el.closest('label');if(l){const q=l.getBoundingClientRect();if(q.height+0.5>=TAP&&q.width+0.5>=Math.min(TAP,W))return;}}   // H2: a box inside a tap-sized label — the label is the target (WCAG 2.5.8)
    if(r.width+0.5<Math.min(TAP,W)||r.height+0.5<TAP){const inline=getComputedStyle(el).display==='inline'&&el.tagName==='A';if(!inline)issues.push({kind:'tap-small',what:name(el)+' '+Math.round(r.width)+'×'+Math.round(r.height)+' < '+TAP});}});
  // 4b. a control pushed past the side of its own pane or card (hidden or needing a sideways scroll there); tables meant to scroll are fine
  const snaps=new Set();ctrls.forEach(el=>{if(el.closest('.xt-wrap,.seg,.tr-mapw')||[el.closest('.vw-chips'),el.closest('.vw-one')].some(r=>r&&r.scrollWidth>r.clientWidth+1))return;   // areas meant to scroll sideways (crosstab, progress map — W1, U3 D-087)
    const sn=el.closest('.snap');if(sn){if(snaps.has(sn))return;snaps.add(sn);el=sn;}   // a snap row scrolls its cards (U3), so the row itself is the subject: it must stay inside its card or pane (G-Eng r1, U3b)
    const r=el.getBoundingClientRect();for(let p=el.parentElement;p&&p!==document.body;p=p.parentElement){const s=getComputedStyle(p);
    if(s.overflowX!=='visible'||p.matches('.card,.pane')){const q=p.getBoundingClientRect(),pr=q.right-(parseFloat(s.borderRightWidth)||0);if(r.right>pr+1||r.left<q.left-1)issues.push({kind:'clipped',what:name(el)+' sticks out of '+name(p)+' by '+Math.round(Math.max(r.right-pr,q.left-r.left))+'px'});break;}}});
  // 5. cut off at the right edge inside a card that doesn't scroll
  root.querySelectorAll('.card,.pane').forEach(c=>{if(!vis(c))return;const r=c.getBoundingClientRect();if(r.right>W+1&&!scrollsX(c))issues.push({kind:'cut',what:name(c)+' runs past the screen edge'});});
  // 6. fixed/sticky bars covering a control in view (C8 "nothing fixed over controls")
  const bars=[...document.querySelectorAll('*')].filter(el=>{const p=getComputedStyle(el).position;return (p==='fixed'||p==='sticky')&&vis(el)&&!el.closest('#dbg,dialog,.toast')&&!el.matches('thead th,th.rh,.pane');});
  ctrls.forEach(el=>{if(bars.some(b=>b.contains(el)))return;const r=clipTo(el,el.getBoundingClientRect());if(!r||r.bottom<=0||r.top>=H)return;   // visible part only (scroll areas clip)
    const cx=Math.min(Math.max((r.left+r.right)/2,0),W-1),cy=Math.min(Math.max((r.top+r.bottom)/2,0),H-1),hit=document.elementFromPoint(cx,cy);
    if(!(hit&&!el.contains(hit)&&!hit.contains(el)))return;const bar=bars.find(b=>b.contains(hit));if(!bar)return;
    // a bar at a screen edge only counts if scrolling can't uncover the control (bottom bar at page end, top bar at page top)
    const br=bar.getBoundingClientRect(),sc=document.scrollingElement,atEnd=sc.scrollTop+H>=sc.scrollHeight-1,atTop=sc.scrollTop<=0;
    if(hit.closest('.vw.inl .vw-sheet')&&!el.closest('.vw'))return;   // FVC: a card's open settings sheet lies over the card's text on purpose; it closes when focus or scrolling leaves the picture
    if(bar.matches('.bd-paper,.bd-svg,.ln-pinb')&&!atTop&&br.top<H/2)return;   // LAT: a pinned visual works like the header: scrolling back brings the control out (look-apart checks both fit at once)
    if(br.top>H/2&&!atEnd)return;if(br.bottom<H/2&&!atTop&&getComputedStyle(bar).position!=='sticky')return;if(br.bottom<H/2&&getComputedStyle(bar).position==='sticky'&&!atTop)return;
    issues.push({kind:'fixed-over',what:name(el)+' covered by '+name(bar)});});
  // 7. L1F (T7): a word split across two lines in a list-row title or an h1 ("Gast/rulati/on" on tablet portrait) — titles wrap on words; a break at a hyphen or dash is a word break, not mid-word
  root.querySelectorAll('.lrow .nm,h1').forEach(el=>{if(!vis(el)||skip(el))return;const w2=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);let t;
    while((t=w2.nextNode())){for(const m of t.textContent.matchAll(/[\p{L}\p{N}]{4,}/gu)){const r=document.createRange();r.setStart(t,m.index);r.setEnd(t,m.index+m[0].length);
      const qs=[...r.getClientRects()].filter(q=>q.width>1),bx=el.matches('h1')?(el.closest('.card,section,.pane,main')||el):(()=>{let p=t.parentElement;while(p&&p!==el&&getComputedStyle(p).display==='inline')p=p.parentElement;return p||el;})(),   // h1: the column it lives in (G-Eng r2: never the squeezed box itself)
      cs2=getComputedStyle(bx),room=bx.clientWidth-(parseFloat(cs2.paddingLeft)||0)-(parseFloat(cs2.paddingRight)||0);   // the word's own box (a chip inside the title may be narrower)
      if(qs.reduce((a,q)=>a+q.width,0)>room+1)continue;   // D-087: a word wider than its whole line (200 % text) can only break — not a layout fault
      if(new Set(qs.map(q=>Math.round(q.top))).size>1){issues.push({kind:'midword',what:name(el)+' splits “'+m[0]+'”'});return;}}}});
  // 8–13: U2 part 2 (D-087) — the C8 fails the owner saw live on v18 (T13b) that 1–7 could not see
  issues.push(...layoutAudit2(root,ctrls,TAP,clipTo,vis,name));
  return issues;
}
/* U3b: area (px²) of box r {l,t,r,b} that lies inside convex polygon poly [{x,y}] (Sutherland–Hodgman clip) — label-on-model; the viewer's label placement uses it too */
function polyRectArea(poly,r){if(!poly||poly.length<3)return 0;let P=poly.map(p=>[p.x,p.y]);
  const E=[[p=>p[0]>=r.l,(a,b)=>[r.l,a[1]+(r.l-a[0])/(b[0]-a[0])*(b[1]-a[1])]],[p=>p[0]<=r.r,(a,b)=>[r.r,a[1]+(r.r-a[0])/(b[0]-a[0])*(b[1]-a[1])]],
    [p=>p[1]>=r.t,(a,b)=>[a[0]+(r.t-a[1])/(b[1]-a[1])*(b[0]-a[0]),r.t]],[p=>p[1]<=r.b,(a,b)=>[a[0]+(r.b-a[1])/(b[1]-a[1])*(b[0]-a[0]),r.b]]];
  for(const[ins,x]of E){const o=[];for(let i=0;i<P.length;i++){const a=P[i],b=P[(i+1)%P.length];if(ins(b)){if(!ins(a))o.push(x(a,b));o.push(b);}else if(ins(a))o.push(x(a,b));}P=o;if(P.length<3)return 0;}
  let s=0;for(let i=0;i<P.length;i++){const a=P[i],b=P[(i+1)%P.length];s+=a[0]*b[1]-b[0]*a[1];}return Math.abs(s)/2;}
function layoutAudit2(root,ctrls,TAP,clipTo,vis,name){
  const out=[],ov=(a,b,m)=>Math.min(a.right,b.right)-Math.max(a.left,b.left)>(m||1)&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>(m||1);
  const nested=(a,b)=>a.contains(b)||b.contains(a)||(a.closest('label')&&a.closest('label')===b.closest('label'));
  const inlineA=el=>el.tagName==='A'&&getComputedStyle(el).display==='inline';
  const layer=el=>{for(let p=el;p&&p!==document.body;p=p.parentElement){if(p.matches('dialog[open]'))return p;const ps=getComputedStyle(p).position;if(ps==='fixed')return 'fixed';if(ps==='sticky')return p;}return null;};   // an open dialog is its own layer; every other fixed control shares one (dock ⟷ fold handle)
  let modal=null;try{modal=document.querySelector('dialog[open]:modal');}catch(_){modal=document.querySelector('dialog[open]');}   // :modal is Chrome 105+ / Safari 15.6+   // every fixed control shares one layer (dock ⟷ fold handle are compared)   // fixed/sticky bars over the page are check 6's job (fixed-over), not a pair here
  const C=ctrls.filter(el=>!inlineA(el)&&!el.closest('.vw-lbls')&&(!modal||modal.contains(el))).map(el=>{const f=el.getBoundingClientRect(),r=clipTo(el,f);return r?{el,r,f,ly:layer(el)}:null;}).filter(Boolean);
  // 8. ctrl-overlap: two controls' boxes, or one's tap area and the other's box, overlap. Tap area = the box grown to --tap (centred);
  //    a range slider's thumb reaches (--tap − thumb) / 2 past each end of its track (so a ◀ flush with the slider's start is inside its tap area)
  const tapOf=({el,r,f})=>{let L=r.left,R=r.right,T=r.top,B=r.bottom;   // grown from the control's full size (a cell half-scrolled out of its frame is not "small")
    if(el.matches('input[type=range]')){const th=parseFloat(getComputedStyle(el).getPropertyValue('--thumb'))||16,g=Math.max(0,(TAP-th)/2);L-=g;R+=g;}
    else if(!(el.matches('input[type=checkbox],input[type=radio]')&&el.closest('label'))){const gw=Math.max(0,(TAP-f.width)/2);L-=gw;R+=gw;}
    const gh=Math.max(0,(TAP-f.height)/2);T-=gh;B+=gh;return {left:L,right:R,top:T,bottom:B};};
  const seenO=new Set(),seenR=new Set();
  C.sort((a,b)=>a.r.top-b.r.top);
  for(let i=0;i<C.length;i++){const a=C[i],ta=tapOf(a);for(let j=i+1;j<C.length;j++){const b=C[j];if(b.r.top-a.r.bottom>TAP)break;if(nested(a.el,b.el)||a.ly!==b.ly)continue;
    const tb=tapOf(b),hit=ov(a.r,b.r)?'boxes':(ov(ta,b.r)||ov(tb,a.r))?'tap areas':'';
    if(hit){const k=name(a.el)+'|'+name(b.el);if(!seenO.has(k)){seenO.add(k);out.push({kind:'ctrl-overlap',what:name(a.el)+'  ⟷  '+name(b.el)+' ('+hit+')'});}}}}
  // 9. ring-touch: boxes grown by their box-shadow spread (+ offset; blur ignored) and outline (width + offset) — e.g. the on-rings of two neighbouring chips
  const grow=({el,r})=>{const s=getComputedStyle(el);let L=0,R=0,T=0,B=0;
    if(s.boxShadow&&s.boxShadow!=='none')for(const sh of s.boxShadow.split(/,(?![^(]*\))/)){if(/inset/.test(sh))continue;const n=(sh.replace(/rgba?\([^)]*\)|#[0-9a-f]+|[a-z]+\([^)]*\)/gi,'').match(/-?[\d.]+px/g)||[]).map(parseFloat);
      const [x=0,y=0,,sp=0]=n;if(sp<=0&&!x&&!y)continue;L=Math.max(L,sp-x);R=Math.max(R,sp+x);T=Math.max(T,sp-y);B=Math.max(B,sp+y);}
    if(s.outlineStyle!=='none'&&el!==document.activeElement){const o=(parseFloat(s.outlineWidth)||0)+(parseFloat(s.outlineOffset)||0);if(o>0){L=Math.max(L,o);R=Math.max(R,o);T=Math.max(T,o);B=Math.max(B,o);}}
    return {left:r.left-L,right:r.right+R,top:r.top-T,bottom:r.bottom+B,g:L||R||T||B};};
  const G=C.map(c=>Object.assign({},c,{q:grow(c)}));
  for(let i=0;i<G.length;i++){const a=G[i];for(let j=i+1;j<G.length;j++){const b=G[j];if(b.r.top-a.r.bottom>40)break;if(!a.q.g&&!b.q.g)continue;if(nested(a.el,b.el)||a.ly!==b.ly||ov(a.r,b.r))continue;
    if(ov(a.q,b.q,0.5)){const k=name(a.el)+'|'+name(b.el);if(!seenR.has(k)){seenR.add(k);out.push({kind:'ring-touch',what:name(a.el)+'  ⟷  '+name(b.el)+' (rings/shadows meet)'});}}}}
  // 10. pill-wrap: a pill-shaped row of controls (.seg, [data-pill], or radius ≥ half its height) whose controls sit on more than one row, or a control in it whose words wrap
  const pillish=p=>p.matches('[data-pill]')||parseFloat(getComputedStyle(p).borderTopLeftRadius)>=p.getBoundingClientRect().height/2-1;   // pill-shaped: radius ≥ half its height (a .seg restyled as a grid with --r corners is a grid, and may wrap)
  const pills=[...root.querySelectorAll('.seg,[data-pill],.vw-tabs')].filter(p=>vis(p)&&!p.closest('#dbg,[data-layout-skip]')&&pillish(p));
  pills.forEach(p=>{    const kids=[...p.querySelectorAll('button,a[href],[role=button]')].filter(el=>vis(el)&&el.closest('.seg,[data-pill],.vw-tabs')===p);if(kids.length<2)return;
    const tops=kids.map(el=>el.getBoundingClientRect().top);if(Math.max(...tops)-Math.min(...tops)>4){out.push({kind:'pill-wrap',what:name(p)+' wraps onto '+new Set(tops.map(Math.round)).size+' rows'});return;}
    const lines=el=>{const rg=document.createRange();rg.selectNodeContents(el);const q=[...rg.getClientRects()].filter(x=>x.width>1).sort((a,b)=>a.top-b.top);let n=0,bot=-1e9;
      for(const x of q){if(x.top>=bot-2){n++;bot=x.bottom;}else bot=Math.max(bot,x.bottom);}return n;};   // a badge inside a tab is on the same line, not a wrap
    const w=kids.find(el=>lines(el)>1);
    if(w)out.push({kind:'pill-wrap',what:name(w)+' wraps its words inside '+name(p)});});
  // 11. slider-label: a slider's tick labels stay inside the slider's own box
  root.querySelectorAll('.vw-keys,[data-slider-ticks]').forEach(k=>{if(!vis(k))return;const rg=k.closest('.vw-range,[data-slider]')||k.parentElement;const inp=rg&&rg.querySelector('input[type=range]');if(!inp||!vis(inp))return;
    const q=inp.getBoundingClientRect();[...k.children].filter(vis).forEach(sp=>{const r=sp.getBoundingClientRect();if(r.left<q.left-1||r.right>q.right+1)out.push({kind:'slider-label',what:name(sp)+' sits '+Math.round(Math.max(q.left-r.left,r.right-q.right))+'px outside '+name(inp)});});});
  // 11b. slider-crowd (V5a part 2, owner phone test): two shown day-tick labels closer than CONFIG.viewer.keyGap − 2 px (d18–d22 crowded on a phone)
  root.querySelectorAll('.vw-keys').forEach(k=>{if(!vis(k))return;const G=((window.CONFIG&&CONFIG.viewer&&CONFIG.viewer.keyGap)||12)-2;
    const R=[...k.children].filter(sp=>vis(sp)&&!sp.classList.contains('kh')).map(sp=>({sp,r:sp.getBoundingClientRect()})).sort((a,b)=>a.r.left-b.r.left);
    for(let i=1;i<R.length;i++){const g=R[i].r.left-R[i-1].r.right;if(g<G)out.push({kind:'slider-crowd',what:name(R[i-1].sp)+' and '+name(R[i].sp)+' are '+Math.round(g)+'px apart (< '+G+')'});}});
  // 11c. label-clip (V5a part 2): a shown 3D label lies under the sticky header (the page scrolled the stage's top under it)
  {const hd=document.querySelector('header.top');if(hd&&vis(hd)){const hr=hd.getBoundingClientRect();root.querySelectorAll('.vw-stage .vw-lb:not(.hidden),.vw-stage .vw-pin:not(.hidden)').forEach(el=>{if(!vis(el))return;const r=el.getBoundingClientRect();
    if(r.bottom>0&&r.top<hr.bottom-1&&r.right>hr.left&&r.left<hr.right)out.push({kind:'label-clip',what:name(el)+' sits under the header ('+Math.round(hr.bottom-r.top)+'px)'});});}}
  // 12. stage-collide: on a 3D stage, a shown label touches another label, the stamp, the notes line, the axis gizmo or the scale bar
  root.querySelectorAll('.vw-stage').forEach(st=>{if(!vis(st))return;const shown=el=>vis(el)&&!el.classList.contains('hidden');
    const L=[...st.querySelectorAll('.vw-lb,.vw-pin')].filter(shown).map(el=>({el,r:el.getBoundingClientRect()}));
    const O=[...st.querySelectorAll('.vw-stamp,.vw-disc,.vw-giz,.vw-scale,.vw-bar,.vw-ctl .vw-chips,.vw-dfold')].filter(el=>shown(el)&&(el.textContent.trim()||el.tagName==='CANVAS'||el.matches('.vw-dfold'))).map(el=>({el,r:el.getBoundingClientRect()}));
    for(let i=0;i<L.length;i++){for(let j=i+1;j<L.length;j++)if(ov(L[i].r,L[j].r))out.push({kind:'stage-collide',what:name(L[i].el)+'  ⟷  '+name(L[j].el)});
      for(const o of O)if(ov(L[i].r,o.r))out.push({kind:'stage-collide',what:name(L[i].el)+'  ⟷  '+name(o.el)});}});
  // 14–15. U3b (D-087 left for U3, D-106): on a 3D stage that hands the audit its model outline (stageModel — the live viewer, or a selftest fixture), not a drill (drills frame + pin themselves, L1F/V2):
  //   label-on-model: a shown scene label (not an axis label) lies on the model; frame-small: at the scene's start view the model spans < 50 % of the stage's width AND height
  if(typeof stageModel==='function')root.querySelectorAll('.vw-stage').forEach(st=>{if(!vis(st)||st.closest('.vw.drill'))return;const M=stageModel(st),H=M&&M.hull,LH=M&&M.lblHull||H;if(!H||H.length<3)return;const sr=st.getBoundingClientRect(),ov=st.querySelectorAll('.vw-lb[data-over]:not(.hidden)').length,cap=parseFloat(getComputedStyle(document.documentElement).fontSize)>17?3:2;if(ov>cap)out.push({kind:'label-on-model',what:ov+' labels placed on the model as a last resort (at most '+cap+')'});   // V5d (G-Eng): 2 at normal text, 3 (every subject) once text is enlarged on a small phone — a name on the drawing beats a nameless ring (G-A11y)
    st.querySelectorAll('.vw-lb:not(.hidden):not(.ax):not(.hov):not([data-over])').forEach(el=>{if(!vis(el))return;const q=el.getBoundingClientRect(),r={l:q.left-sr.left,t:q.top-sr.top,r:q.right-sr.left,b:q.bottom-sr.top},a=LH.length>2?polyRectArea(LH,r):0;   // lblHull: without a surrounding piece (scene-spec §6 `surround`)
     
      if(a>4)out.push({kind:'label-on-model',what:name(el)+' '+Math.round(100*a/((r.r-r.l)*(r.b-r.t)))+' % on the model'});});
    if(M.start){const xs=H.map(p=>p.x),ys=H.map(p=>p.y),fw=(Math.min(sr.width,Math.max(...xs))-Math.max(0,Math.min(...xs)))/sr.width,fh=(Math.min(sr.height,Math.max(...ys))-Math.max(0,Math.min(...ys)))/sr.height;
      if(fw<0.5&&fh<0.5)out.push({kind:'frame-small',what:name(st)+' model spans '+Math.round(100*fw)+' % × '+Math.round(100*fh)+' % of the stage at the start view (want ≥ 50 % of one)'});}});
  // 13. no-scroll-cue: a side panel that scrolls, with content hidden below and no visible "More ↓" cue
  root.querySelectorAll('.vw-panel,[data-cue]').forEach(p=>{if(!vis(p))return;const s=getComputedStyle(p);if(!/(auto|scroll)/.test(s.overflowY))return;
    if(p.scrollHeight-p.clientHeight>8&&p.scrollTop+p.clientHeight<p.scrollHeight-8){const c=p.querySelector(':scope>.cue');if(!(c&&vis(c)))out.push({kind:'no-scroll-cue',what:name(p)+' hides '+Math.round(p.scrollHeight-p.clientHeight-p.scrollTop)+'px below with no cue'});}});
  // 14. guide-cover (H2b, D-126): the guided tour's strip never covers the target it rings (the strip is in the same box as the target: compare within root)
  root.querySelectorAll('[data-gd-target]').forEach(t=>{if(!vis(t))return;const box=t.closest('[data-gd-box]')||document;const s=box.querySelector('.gd-strip');if(!s||!vis(s))return;
    if(ov(s.getBoundingClientRect(),t.getBoundingClientRect(),0.5))out.push({kind:'guide-cover',what:name(t)+' under '+name(s)});});
  out.push(...layoutAuditLook(root,vis,name));out.push(...layoutAuditDock(root,vis,name));
  if(document.documentElement.classList.contains('dev-d')||root.matches&&root.matches('[data-desk]'))out.push(...layoutAuditDesk(root,vis,name));
  return out;
}
/* 15–18. desktop only (DL2, D-140): width-used · pane-empty · sideways · one-search. A selftest case marks itself data-desk and is measured in its own box. */
/* LAT (RULES C13 "Look and act together"): look-apart = a visual and one of the controls that change it can't be on screen together (or the control hides more of the
   visual than its pair allows). For each pair of CONFIG.look.pairs: bring the visual to the top, scroll the control into view the shortest way, then measure how much of
   the visual still shows — inside its scroll boxes, under the header, above the floating bar. Scroll positions are put back. EDIT: CONFIG.look.pairs */
function lookSeen(el){const r=el.getBoundingClientRect();if(!r.width||!r.height)return 0;let L=Math.max(0,r.left),T=Math.max(0,r.top),R=Math.min(document.documentElement.clientWidth,r.right),B=Math.min(innerHeight,r.bottom);
  for(let p=el.parentElement;p&&p!==document.body&&p!==document.documentElement;p=p.parentElement){const s=getComputedStyle(p);if(s.overflowX!=='visible'||s.overflowY!=='visible'){const q=p.getBoundingClientRect();L=Math.max(L,q.left);T=Math.max(T,q.top);R=Math.min(R,q.right);B=Math.min(B,q.bottom);}}
  document.querySelectorAll('header.top,.nav,.dock,.vw-sheet,.ln-pinb,.bd-paper,.bd-svg,.pl-view,[data-look-v]').forEach(b=>{if(b.contains(el)||el.contains(b))return;const pin=!b.matches('header.top,.nav,.dock,.vw-sheet');const s=getComputedStyle(b),q=b.getBoundingClientRect();if(s.display==='none'||!/fixed|sticky/.test(s.position)||!q.width||q.right<=L||q.left>=R)return;
    if(pin&&q.top>innerHeight/2)return;if(q.width<(R-L)*.5)return;if(q.top<=T+(pin?12:1)&&q.bottom>T)T=Math.min(B,q.bottom);else if(q.bottom>=B-1&&q.top<B)B=Math.max(T,q.top);});
  return Math.max(0,R-L)*Math.max(0,B-T)/(r.width*r.height);}
function layoutAuditLook(root,vis,name){const out=[],P=typeof CONFIG!=='undefined'&&CONFIG.look?CONFIG.look.pairs:[{n:'test',in:'[data-look-box]',v:'[data-look-v]',c:'[data-look-c]',min:.5}],keep=new Map(),se=document.scrollingElement;
  const save=el=>{for(let p=el;p;p=p.parentElement)if(!keep.has(p)&&(p===se||p.scrollHeight>p.clientHeight+1||p.scrollWidth>p.clientWidth+1))keep.set(p,[p.scrollLeft,p.scrollTop]);};
  if(document.querySelector('dialog[open]'))return out;save(se);
  P.forEach(q=>{const boxes=[...root.querySelectorAll(q.in)];if(root.matches(q.in))boxes.push(root);boxes.forEach(b=>{const v=b.querySelector(q.v);if(!v||!vis(v))return;let worst=null;
    b.querySelectorAll(q.c).forEach(c=>{if(!vis(c)||c.disabled||c.matches('.edit')||v.contains(c)||c.closest('[hidden],.sr'))return;save(c);save(v);v.scrollIntoView({block:'start',behavior:'instant'});c.scrollIntoView({block:'nearest',inline:'nearest',behavior:'instant'});
      const sv=lookSeen(v),sc=lookSeen(c);if((sv+.01<q.min||sc<.85)&&(!worst||sv<worst.sv))worst={sv,sc,c};});
    if(worst)out.push({kind:'look-apart',what:q.n+': with '+name(worst.c)+' in view ('+Math.round(100*worst.sc)+' %), '+name(v)+' shows '+Math.round(100*worst.sv)+' % (want ≥ '+Math.round(100*q.min)+' %)'});});});
  /* pin-hidden: with each Pin dropdown of a label drill in view, every numbered pin shows in full, and the debug box (when on) is off the picture */
  root.querySelectorAll('.vw.drill .vw-stage').forEach(st=>{const pins=[...st.querySelectorAll('.vw-pin')],box=st.closest('#lnCard'),dbg=document.querySelector('#dbg');if(!pins.length||!box||!vis(st))return;const bad=new Map();
    const at=w=>pins.forEach((p,i)=>{const r=p.getBoundingClientRect(),d=dbg&&vis(dbg)?dbg.getBoundingClientRect():null,off=p.classList.contains('hidden')||lookSeen(p)<.97,un=d&&r.left<d.right&&r.right>d.left&&r.top<d.bottom&&r.bottom>d.top;if((off||un)&&!bad.has(i))bad.set(i,'pin '+(i+1)+(off?' is off screen':' sits under the debug box')+' with '+w);});
    save(st);st.scrollIntoView({block:'start',behavior:'instant'});
    box.querySelectorAll('#lnCheck [data-lnpin],#lnCheck [data-ln=lcheck]').forEach(c=>{if(!vis(c))return;save(c);c.scrollIntoView({block:'nearest',behavior:'instant'});at(c.dataset.lnpin!=null?'the Pin '+(+c.dataset.lnpin+1)+' dropdown in view':'the Check button in view');});
    bad.forEach(w=>out.push({kind:'pin-hidden',what:w}));});
  keep.forEach((p,el)=>{if(el.scrollLeft!==p[0]||el.scrollTop!==p[1])el.scrollTo({left:p[0],top:p[1],behavior:'instant'});});return out;}
/* FVC (RULES C13, D-168): the floating dock of a 3D viewer, measured with its picture at the top of the free screen and on what a finger would hit.
   dock-away = the dock, its chips and at least half of the picture are not on screen together (a) · ctrl-trapped = a control of the dock or of the open sheet can't be
   brought into view, or something lies over it: page scroll lock, debug box, bar (b, e) · sheet-over = the open sheet leaves under half of the picture (c) · dock-tap = a dock
   control or chip under 44 px, on every device (d) · dock-first = a card opens sideways with its dock or chips below the screen, before any scroll (FVC2) · check-cover = Settings lies
   over a running Check's question or answers (D-168 m) · dock-over = the dock or a chip lies over the scale bar, compass, stamp or notes. Scroll positions are put back. */
function layoutAuditDock(root,vis,name){const out=[],se=document.scrollingElement,keep=new Map(),HALF=.5,MIN=44;if(document.querySelector('dialog[open]'))return out;
  const save=el=>{for(let p=el;p;p=p.parentElement)if(!keep.has(p)&&(p===se||p.scrollHeight>p.clientHeight+1||p.scrollWidth>p.clientWidth+1))keep.set(p,[p.scrollLeft,p.scrollTop]);};
  const top=c=>{const r=c.getBoundingClientRect(),x=(Math.max(0,r.left)+Math.min(document.documentElement.clientWidth,r.right))/2,y=(Math.max(0,r.top)+Math.min(innerHeight,r.bottom))/2,e=document.elementFromPoint(x,y);return !!e&&(c.contains(e)||e.contains(c)&&!!e.closest('label'));};
  root.querySelectorAll('.vw').forEach(vw=>{const st=vw.querySelector('.vw-stage'),dock=vw.querySelector('.vw-ctl'),sheet=vw.querySelector('.vw-sheet'),open=sheet&&vis(sheet);if(!st||!vis(st))return;
    vw.querySelectorAll('.vw-ctl button,.vw-ctl input,.vw-chip').forEach(c=>{if(!vis(c))return;const r=c.getBoundingClientRect();if(r.width+.5<MIN||r.height+.5<MIN)out.push({kind:'dock-tap',what:name(c)+' '+Math.round(r.width)+'×'+Math.round(r.height)+' < '+MIN});});
    if(vw.closest('.ck-on,.pk-hw')){const q=[...document.querySelectorAll('#lnCheck .ln-q,#lnCheck #lnQ,#lnCheck .ln-opt,#lnCheck select,#lnCheck button')].concat([...root.querySelectorAll('[data-ckq]')]).filter(vis),s=sheet&&vis(sheet)?sheet.getBoundingClientRect():null;
      if(s)q.forEach(e=>{const r=e.getBoundingClientRect();if(Math.min(s.right,r.right)-Math.max(s.left,r.left)>1&&Math.min(s.bottom,r.bottom)-Math.max(s.top,r.top)>1)out.push({kind:'check-cover',what:'Settings over '+name(e)});});}
    if(!dock||!vis(dock))return;
    const H=document.documentElement.classList;if(vw.matches('.inl:not(.drill)')&&!['dev-p','dev-tp','d-stack'].some(c=>H.contains(c))&&se.scrollTop<1){const y0=root.matches&&root.matches('section[id]')?root.getBoundingClientRect().top:0;   // a test case counts from its own top
      [...dock.querySelectorAll('.vw-chips,.vw-bar,.vw-dfold')].filter(vis).forEach(p=>{const d=Math.round(p.getBoundingClientRect().bottom-y0-innerHeight);if(d>0)out.push({kind:'dock-first',what:name(p)+' opens '+d+' px below the screen'});});}
    ['.vw-scale','.vw-giz','.vw-stamp','.vw-dbtn'].forEach(q=>{const e=st.querySelector(q);if(!e||!vis(e))return;const a=e.getBoundingClientRect();[...dock.querySelectorAll('.vw-chips,.vw-bar,.vw-dfold')].filter(vis).forEach(p=>{const b=p.getBoundingClientRect();if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>1&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1)out.push({kind:'dock-over',what:name(p)+' over '+name(e)});});});
    save(se);save(st);st.scrollIntoView({block:'start',behavior:'instant'});
    const sr=st.getBoundingClientRect(),seen=lookSeen(st),parts=[...dock.querySelectorAll('.vw-chips,.vw-bar,.vw-dfold')].filter(vis),over=parts.reduce((n,p)=>{const r=p.getBoundingClientRect();return n+r.width*r.height;},0)/(sr.width*sr.height);
    parts.forEach(p=>{const s=lookSeen(p);if(s<.98)out.push({kind:'dock-away',what:name(p)+' shows '+Math.round(100*s)+' % with the picture in view'});});
    if(seen-over+.01<HALF)out.push({kind:open?'sheet-over':'dock-away',what:name(st)+' keeps '+Math.round(100*(seen-over))+' % free of '+(open?'the sheet and ':'')+'the dock (want ≥ 50 %)'});
    const C=[...dock.querySelectorAll('button,input')].concat(open?[...sheet.querySelectorAll('button,input,select,a[href]')]:[]);
    C.forEach(c=>{if(!vis(c)||c.disabled||c.closest('[hidden],.sr'))return;save(c);c.scrollIntoView({block:'nearest',inline:'nearest',behavior:'instant'});const row=c.closest('.vw-chips'),part=row?lookSeen(c)*Math.max(1,c.offsetWidth/row.clientWidth):lookSeen(c);if(part<.85||!top(c))out.push({kind:'ctrl-trapped',what:name(c)+' can’t be reached (shows '+Math.round(100*lookSeen(c))+' %)'});});});
  keep.forEach((p,el)=>{if(el.scrollLeft!==p[0]||el.scrollTop!==p[1])el.scrollTo({left:p[0],top:p[1],behavior:'instant'});});return out;}
/* ?debug=look: every press says how much of its visual is on screen (overlay line + console) */
if(typeof dbgOn==='function'&&dbgOn('look'))document.addEventListener('click',e=>{const q=CONFIG.look.pairs.find(q=>e.target.closest(q.in)&&e.target.closest(q.c)),v=q&&e.target.closest(q.in).querySelector(q.v);if(!v)return;
  const s=lookSeen(v);DBG.look='look  '+q.n+' · visual '+Math.round(100*s)+' % on screen '+(s+.01>=q.min?'✓':'✗ want '+Math.round(100*q.min)+' %');dlog('look',DBG.look);dbgPaint();},true);
function layoutAuditDesk(root,vis,name){const out=[],box=root.matches('[data-desk]')?root:null,D=typeof CONFIG!=='undefined'?CONFIG.desk:{minUsed:.85,minUsedW:1440,fill:[]};
  if((()=>{try{return document.querySelector('dialog[open]:modal');}catch(_){return document.querySelector('dialog[open]');}})()&&!box)return out;   // the page behind a dialog is not on show
  const W=box?box.getBoundingClientRect().width:innerWidth,fill=box||(typeof ROUTE!=='undefined'&&D.fill.includes(ROUTE.name));
  const P=[...root.querySelectorAll('[data-pane]')].filter(vis).filter(p=>!p.parentElement.closest('[data-pane]'));
  // 15. width-used: at ≥ 1440 px the panes + nav cover ≥ 85 % of the window (side by side counts once)
  if(P.length&&fill&&(box||innerWidth>=D.minUsedW)){const nav=box?null:document.querySelector('#nav'),I=P.map(p=>p.getBoundingClientRect()).sort((a,b)=>a.left-b.left);let u=nav&&vis(nav)?nav.getBoundingClientRect().width:0,end=-1e9;
    for(const r of I){const a=Math.max(r.left,end);if(r.right>a){u+=r.right-a;end=r.right;}}
    if(u/W<D.minUsed)out.push({kind:'width-used',what:'panes use '+Math.round(100*u/W)+' % of '+Math.round(W)+' px (want ≥ '+Math.round(100*D.minUsed)+' %)'});}
  // 15b. the main pane's own content (not its box) spans ≥ 70 % of it, so blank space inside a wide pane shows up too
  if(fill)P.filter(p=>p.matches('[data-pane="canvas"],[data-pane="list"],[data-pane="path"]')&&!p.matches('[data-few]')).forEach(p=>{const r=p.getBoundingClientRect();let a=1e9,b=-1e9;
    p.querySelectorAll('*').forEach(e=>{if(e.children.length&&!e.matches('button,a,svg,select,table'))return;const q=e.getBoundingClientRect();if(q.width>1&&q.height>1){a=Math.min(a,q.left);b=Math.max(b,q.right);}});
    if(b>a&&(b-a)/r.width<.7)out.push({kind:'width-used',what:p.dataset.pane+' content spans '+Math.round(100*(b-a)/r.width)+' % of its pane (want ≥ 70 %)'});});
  // 15c. page-scroll: panes of fixed height scroll inside themselves, the page never does
  {const E=box||document.documentElement,h=box?box.clientHeight:innerHeight;if(P.length&&P.every(p=>p.matches('.dp')&&/(auto|scroll)/.test(getComputedStyle(p).overflowY))&&E.scrollHeight>h+2)out.push({kind:'page-scroll',what:'the page is '+E.scrollHeight+' px tall behind panes that end inside '+h});}
  // 16. pane-empty: a pane shows something to read or use, and its content fills ≥ 40 % of it (a very tall pane counts as 800 px: a short list is not a fault there)
  P.forEach(p=>{const has=p.innerText.trim()||p.querySelector('canvas,button,a[href],[tabindex]');if(!has){out.push({kind:'pane-empty',what:p.dataset.pane+' has nothing in it'});return;}
    const s=getComputedStyle(p);if(p.matches('.vw-stage,[data-pane="3D"],[data-few]'))return;const want=/(auto|scroll)/.test(s.overflowY)?.4:.25;   // a column that only stretches to match its neighbours (Today) needs 25 %; data-few = search results, as many as there are
    const r=p.getBoundingClientRect();let b=r.top;p.querySelectorAll('*').forEach(e=>{if(e.children.length&&!e.matches('button,a,svg,select'))return;const q=e.getBoundingClientRect();if(q.height&&q.bottom>b)b=q.bottom;});
    const f=(b-r.top+p.scrollTop)/Math.min(r.height,800);if(f<want)out.push({kind:'pane-empty',what:p.dataset.pane+' is '+Math.round(100*f)+' % full (want ≥ '+Math.round(100*want)+' %)'});});
  // 17. sideways: nothing scrolls sideways on desktop (a data table may: .xt-wrap; the progress map pans: .tr-mapw; at very big text (.d-stack) a choice bar scrolls with its fade, as on a phone, D-087)
  root.querySelectorAll('*').forEach(e=>{if(e.scrollWidth-e.clientWidth<2||!e.clientWidth||(e.matches('.seg')&&document.documentElement.classList.contains('d-stack'))||e.closest('.xt-wrap,.tr-mapw,.vw-chips,#dbg,textarea,input,select,.vw-stage,[data-layout-skip]')||!vis(e))return;
    if(/(auto|scroll)/.test(getComputedStyle(e).overflowX))out.push({kind:'sideways',what:name(e)+' scrolls sideways by '+(e.scrollWidth-e.clientWidth)+' px'});});
  // 18. one-search: exactly one app search on screen (a page's own list filter — Resources — is labelled as a filter, not a search)
  const q=[...(box||document).querySelectorAll('input[type=search]')].filter(e=>vis(e)&&!e.matches('[data-rf]')).length;
  if((box?box.hasAttribute('data-want-search'):document.querySelector('#cmd')&&!document.documentElement.classList.contains('pk-lock'))&&q!==1)out.push({kind:'one-search',what:q+' search boxes on screen (want 1)'});
  return out;}
