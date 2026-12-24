/* Biology Studio — device + input classes (§8a, RULES C13). Owner doc: build/design-plan.md §2 (class rule, D-087).
   Sets one of dev-p / dev-pl / dev-tp / dev-tl / dev-d, in-touch / in-mouse and (split screen) in-split on <html>, on load, rotate and resize.
   U2 part 2 (D-087): on touch, phone vs tablet comes from the SCREEN's short side (system bars, page zoom and split screen shrink the window,
   not the device); orientation comes from the window. Changing class never re-renders or reloads: layouts switch in CSS, so place is kept.
   RBL: a resize while the app still loads sets the classes at once, but listeners wait for deviceReady() (99-boot.js) — they use files that load later.
   Debug: ?debug=device logs each held call; the overlay's device line shows how many were held. */
'use strict';
const DEV={cls:'',input:'',split:false,sw:0,sh:0,listeners:[],tier:'',tierListeners:[],ready:false,held:0};
function deviceClass(w,h,fine,sw,sh){  // pure, so the tests and tools/layout-check can call it · w,h = window · sw,sh = screen (default: the window)
  const C=CONFIG.device,land=w>h,win=Math.min(w,h);
  if(fine){   // a mouse/trackpad: desktop windows resize freely, so the window decides (unchanged from A0)
    if(w>=C.tablet)return 'dev-d';
    if(win<C.phone)return land?'dev-pl':'dev-p';
    return land?'dev-tl':'dev-tp';}
  const scr=Math.min(sw||w,sh||h);   // EDIT: CONFIG.device.phone — the screen's short side below it = a phone
  if(scr<C.phone)return land?'dev-pl':'dev-p';
  return land?'dev-tl':'dev-tp';   // every touch screen ≥ phone is a tablet (big touch screens too)
}
function deviceSplit(w,h,fine,sw,sh){  // pure: a tablet window much smaller than its screen (split screen / pop-up window) — compact chrome, never a phone
  if(fine||!sw||!sh||Math.min(sw,sh)<CONFIG.device.phone)return false;
  if((w>h)!==(sw>sh))[sw,sh]=[sh,sw];   // G-Eng: iOS/iPadOS keep screen.* in portrait — compare with the screen turned to the window's orientation
  return w<CONFIG.device.splitW*sw||h<CONFIG.device.splitH*sh;}   // EDIT: CONFIG.device.splitW / splitH
/* DL2 (D-140): desktop tiers — d-s (2 panes, rail) · d-m (3 panes, sidebar) · d-l (3 panes, wide). Pure. ts = text scale (root font / 16): big text above
   CONFIG.desk.textFree makes the window count as narrower, so panes drop instead of squeezing the words. Returns every class the tier sets. */
function deskTier(w,h,ts,fold){const C=CONFIG.desk,e=w/Math.max(1,(ts||1)/C.textFree),t=e>=C.dl?'d-l':e>=C.dm?'d-m':'d-s',o=[t];
  if(e<C.narrow)o.push('d-xs');if(e<C.stack)o.push('d-stack');if(h<C.short)o.push('d-short');if((ts||1)>1&&w/ts<C.wrap)o.push('d-wrap');if(t==='d-s'||fold)o.push('sb-rail');
  const nav=t==='d-s'||fold?C.rail:t==='d-l'?C.sideL:C.sideM;if((w-nav-48)/Math.max(1,(ts||1))>=C.cardRail)o.push('d-rail');   // room for 3D │ text │ rail on a card
  return {tier:t,cls:o,nav};}
const DESK_CLS=['d-s','d-m','d-l','d-xs','d-stack','d-short','d-wrap','sb-rail','d-rail'];
const sideFolded=()=>{try{return localStorage.getItem(CONFIG.keys.sideFold)==='1';}catch(_){return false;}};
/* RBL: before boot the listeners are skipped, not queued: the first render() paints the bar, panes and cues for the class set by then.
   EDIT: a new onDevice/onTier listener must not be the only place its part is first drawn. */
function devTell(L,now,was){if(!DEV.ready){if(!was)return;DEV.held++;dlog('device','loading: class set, redraw left to the first render',was||'—','→',now||'—');return;}
  L.forEach(f=>{try{f(now,was);}catch(e){console.error(e);}});}
function deviceReady(){DEV.ready=true;}   // 99-boot.js, once the shell is built and right before the first render
function deskApply(){const h=document.documentElement,on=DEV.cls==='dev-d',T=deskTier(innerWidth,innerHeight,parseFloat(getComputedStyle(h).fontSize)/16,sideFolded()),was=DEV.tier;
  DESK_CLS.forEach(c=>h.classList.toggle(c,on&&T.cls.includes(c)));DEV.tier=on?T.tier:'';
  if(was!==DEV.tier){dlog('device','tier',was||'—','→',DEV.tier||'—');devTell(DEV.tierListeners,DEV.tier,was);}}
const onTier=f=>DEV.tierListeners.push(f);
function deviceApply(){
  const fine=matchMedia('(pointer: fine)').matches,hover=matchMedia('(hover: hover)').matches;const sw=screen.width||innerWidth,sh=screen.height||innerHeight;
  const cls=deviceClass(innerWidth,innerHeight,fine,sw,sh),input=fine&&hover?'in-mouse':'in-touch',split=deviceSplit(innerWidth,innerHeight,fine,sw,sh),h=document.documentElement;
  DEV.sw=sw;DEV.sh=sh;
  h.classList.toggle('big-text',parseFloat(getComputedStyle(h).fontSize)>=28&&innerHeight<700);   // G-Art (D-087): ≥ 175 % text on a short window — the full viewer stacks its panel (EDIT: 28 px, 700 px)
  if(cls===DEV.cls&&input===DEV.input&&split===DEV.split){deskApply();return;}
  h.classList.remove('dev-p','dev-pl','dev-tp','dev-tl','dev-d','in-mouse','in-touch');h.classList.add(cls,input);h.classList.toggle('in-split',split);
  const was=DEV.cls;DEV.cls=cls;DEV.input=input;DEV.split=split;deskApply();dlog('device',was||'start','→',cls,input,devLine());
  devTell(DEV.listeners,cls,was);
}
const devLine=()=>DEV.cls+(DEV.tier?' '+DEV.tier:'')+' · screen '+DEV.sw+'×'+DEV.sh+' · window '+innerWidth+'×'+innerHeight+(DEV.split?' · split':'');   // overlay + Settings › Version (D-087)
const onDevice=f=>DEV.listeners.push(f);
let devT=0,devS=[];const devSoon=()=>{clearTimeout(devT);devT=setTimeout(deviceApply,80);devS.forEach(clearTimeout);devS=CONFIG.device.settleMs.map(ms=>setTimeout(deviceApply,ms));};
addEventListener('resize',devSoon);   // TBF (D-113 (1), T17): a turn re-checks once more after it settles — a tablet can report the old window size at the last resize, which left the landscape class on a portrait screen (the folded sheet looked open)
addEventListener('DOMContentLoaded',()=>deviceApply());addEventListener('load',()=>deviceApply());   // the text size is known only after styles load (big-text flag)
try{matchMedia('(pointer: fine)').addEventListener('change',deviceApply);screen.orientation&&screen.orientation.addEventListener('change',()=>{deviceApply();devSoon();});matchMedia('(orientation: portrait)').addEventListener('change',devSoon);}catch(_){}
