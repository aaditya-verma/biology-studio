/* Biology Studio — in-app tests, run under ?test=1 by tools/layout-check (and by hand: appTests() in the console).
   Owner doc: build/design-plan.md §7. Pure checks only; nothing here writes to storage. EDIT: add a case per new module. */
'use strict';
function appTests(){
  const out=[],t=(name,ok,info)=>out.push({name,ok:!!ok,info:info||''});
  // device classes (§8a matrix)
  const dc=[[360,640,0,'dev-p'],[640,360,0,'dev-pl'],[932,430,0,'dev-pl'],[768,1024,0,'dev-tp'],[1024,768,0,'dev-tl'],[1180,820,0,'dev-tl'],[1366,1024,0,'dev-tl'],[1024,1366,0,'dev-tp'],
    [1280,720,1,'dev-d'],[1366,768,1,'dev-d'],[1920,1080,1,'dev-d'],[800,1280,0,'dev-tp']];
  dc.forEach(([w,h,f,e])=>t('device '+w+'×'+h+(f?' mouse':' touch'),deviceClass(w,h,!!f)===e,deviceClass(w,h,!!f)));
  // D-087: touch — the screen decides phone vs tablet; the window decides orientation; split screen is never a phone
  const ds=[[937,550,1000,640,'dev-tl',0],[1000,560,1080,640,'dev-tl',0],[900,560,1000,640,'dev-tl',0],[560,900,640,1000,'dev-tp',0],[625,1000,800,1280,'dev-tp',0],
    [640,800,1280,800,'dev-tp',1],[1180,740,820,1180,'dev-tl',0],[740,1100,820,1180,'dev-tp',0],[800,640,800,1280,'dev-tl',1],[390,780,390,844,'dev-p',0],[844,340,844,390,'dev-pl',0],[400,800,1280,800,'dev-tp',1]];
  ds.forEach(([w,h,sw,sh,e,sp])=>t('device '+w+'×'+h+' on screen '+sw+'×'+sh,deviceClass(w,h,false,sw,sh)===e&&deviceSplit(w,h,false,sw,sh)===!!sp,deviceClass(w,h,false,sw,sh)+(deviceSplit(w,h,false,sw,sh)?' split':'')));
  t('device listeners wait for boot, then run',DEV.ready===true&&(()=>{const h=DEV.held;let n=0;DEV.ready=false;devTell([()=>n++],'a','b');DEV.ready=true;const a=n+(DEV.held===h+1?0:9);devTell([()=>n++],'a','b');DEV.held=h;return a===0&&n===1;})(),'');   // RBL
  t('device mouse narrow window = window rule',deviceClass(500,800,true,1920,1080)==='dev-p'&&!deviceSplit(500,800,true,1920,1080));
  // DL2 (D-140): desktop tiers, the sidebar fold, one search
  { const T=(w,h,ts,f)=>deskTier(w,h,ts||1,!!f),has=(x,c)=>x.cls.includes(c);
    t('DL2: tiers 1024–1439 d-s · 1440–1919 d-m · 1920+ d-l',T(1024,768).tier==='d-s'&&T(1439,900).tier==='d-s'&&T(1440,900).tier==='d-m'&&T(1919,1080).tier==='d-m'&&T(1920,1080).tier==='d-l'&&T(2560,1440).tier==='d-l');
    t('DL2: rail below 1440, sidebar above, collapse = rail',has(T(1280,720),'sb-rail')&&!has(T(1440,900),'sb-rail')&&has(T(1440,900,1,true),'sb-rail')&&T(1440,900,1,true).nav===CONFIG.desk.rail);
    t('DL2: short window, narrow bar, card rail only with room',has(T(1366,768),'d-short')&&!has(T(1440,900),'d-short')&&has(T(1100,900),'d-xs')&&!has(T(1440,900),'d-rail')&&has(T(1920,1080),'d-rail'));
    t('DL2: 125 % text keeps the tier, 200 % text drops panes',T(1440,900,1.25).tier==='d-m'&&T(1440,900,2).tier==='d-s'&&has(T(1440,900,2),'d-stack'));
    t('DL2: the bar takes two lines only with bigger text and no room',!has(T(1024,768),'d-wrap')&&has(T(1280,720,1.25),'d-wrap')&&has(T(1440,900,1.5),'d-wrap')&&!has(T(1440,900,1.25),'d-wrap'));
    t('DL2: one search field, page switches host, sidebar fold',!!(document.getElementById('cmdq')&&document.getElementById('cmdq').getAttribute('aria-label')&&document.getElementById('cmd')&&document.getElementById('sbfold')));
    t('DL2: --sel and --hover set',['--sel','--hover'].every(k=>/^#[0-9A-F]{6}$/i.test(getComputedStyle(document.documentElement).getPropertyValue(k).trim())));
    { const I=LN.idx,E=LN.err,id='E06.01.02',m=s=>{LN.idx={cards:[{id,title:'T <b>',status:s}]};LN.err=null;},H=()=>dActs(id)+dCardRow(id),T=FLAGS.test;
      try{FLAGS.test=false;m(CONFIG.learn.show[0]);const a=H();m('draft');const b=H();LN.idx=null;const c=H();LN.err='x';const d=H();
        t('OCM: a concept leads to its card, on every device',(a.match(/data-go="card=E06\.01\.02"/g)||[]).length===2&&!/class="d-only row/.test(a)&&!a.includes('T <b>')&&!a.includes(STR.planned));
        t('OCM: planned only when a learner can open no card; loading and failed say neither',!b.includes('data-go="card=')&&b.includes('>'+STR.planned+'<')&&b.includes(STR.dk.noCard)&&!c.includes(STR.planned)&&!c.includes(STR.dk.noCard)&&d.includes(STR.dk.cardErr)&&!d.includes(STR.planned));
      }finally{LN.idx=I;LN.err=E;FLAGS.test=T;} }
    t('DL2: a block shown twice never repeats an id',dIds('<h2 id="a" x aria-labelledby="a b">')==='<h2 id="a-dk" x aria-labelledby="a-dk b-dk">'); }
  // router: parse ↔ hash round trip, Up
  ['today','map','map=E05','concept=E05.02.01','x=layer&y=day','settings','colours','scene','scene=sc-E00.01.04','scene=sc-E00.01.04&day=16','scene=sc-E00.01.04&day=15.5','day=16'].forEach(h=>t('route '+h,hashOf(parseHash('#'+h))===h,hashOf(parseHash('#'+h))));
  t('route unknown → home',parseHash('#nope').name===CONFIG.home);
  // K5 map views (D-114): addresses round-trip, bad values dropped, Up, the views' rules (week bins, lanes, tile sizes, state order)
  ['map&pick=E05','map&v=week','map&v=week&wk=3','map&v=layer','map&v=layer&node=meso.cv','explore','explore&node=meso','explore=metro','explore=metro&line=cv'].forEach(h=>t('route '+h,hashOf(parseHash('#'+h))===h,hashOf(parseHash('#'+h))));
  t('K5: bad view / week / node / pick dropped',hashOf(parseHash('#map&v=nope'))==='map'&&hashOf(parseHash('#map&v=week&wk=99'))==='map&v=week'&&hashOf(parseHash('#map&v=layer&node=A<b'))==='map&v=layer'&&hashOf(parseHash('#map&pick=x'))==='map'&&hashOf(parseHash('#map&v=week&pick=E05'))==='map&v=week'&&hashOf(parseHash('#explore=metro&node=meso'))==='explore=metro');
  t('K5: Up — pick/view → map, explore → map, metro → explore',JSON.stringify(upOf(parseHash('#map&pick=E05')))==='{"name":"map"}'&&JSON.stringify(upOf(parseHash('#map&v=week')))==='{"name":"map"}'&&JSON.stringify(upOf(parseHash('#explore')))==='{"name":"map"}'&&JSON.stringify(upOf(parseHash('#explore=metro&line=cv')))==='{"name":"explore"}');
  t('K5: explore lights Map on the bar',navOf(parseHash('#explore=metro'))==='map');
  t('K5: week = day ÷ 7 rounded up, day 0 = week 1, after week 8 = Fetal, no day = none',mvWeek({day:[0,1]})===1&&mvWeek({day:[7,8]})===1&&mvWeek({day:[8,9]})===2&&mvWeek({day:[17,21]})===3&&mvWeek({day:[56,60]})===8&&mvWeek({day:[57,60]})===9&&mvWeek({day:null})===null);
  t('K5: lanes — crest rides in Ecto; several / none / extra are Other',MV_LANE.crest==='ecto'&&MV_LANE.ecto==='ecto'&&MV_LANE.meso==='meso'&&MV_LANE.endo==='endo'&&!MV_LANE.multi&&!MV_LANE.none&&!MV_LANE.extra);
  t('K5: tile sizes (≥ 24 → 2×2, ≥ 13 → 2×1)',CONFIG.mapv.tile.big===24&&CONFIG.mapv.tile.wide===13);
  t('K5: words for every state + view',['due','mast','prog','none'].every(k=>STR.mv.st[k])&&['chapter','week','layer'].every(k=>STR.mv.views[k])&&['mastery','due','layer'].every(k=>STR.mv.col[k])&&['all','prog','none'].every(k=>STR.mv.cf[k]));
  { const sv=state.cards,sd=state.deck,si=LN.idx,so=LN.open;try{LN.idx=null;LN.open={};state.cards={'E05.02.01':{read:1,und:2},'E05.02.02':{read:1}};state.deck={'E05.02.03#r1':{due:0}};
    t('K5: state — due › mastered › in progress › not started',mvState('E05.02.03')==='due'&&mvState('E05.02.01')==='mast'&&mvState('E05.02.02')==='prog'&&mvState('E05.01.01')==='none');
    state.deck={'E05.02.01#r1':{due:0}};t('K5: a due mastered concept shows as due',mvState('E05.02.01')==='due');}finally{state.cards=sv;state.deck=sd;LN.idx=si;LN.open=so;} }   // TBF: LN.idx/LN.open set aside — with the card index loaded (card, Today) the deck dropped the demo ids and this failed off the map page
  if(MAPD.M){const o=MAPD.byId['E05.02.01'],h=mvConst(o),T0=mvBloomTree(''),T1=mvBloomTree('meso'),T2=mvBloomTree('meso.cv');
    t('K5: Constellation — one star per need + unlock + the centre',(h.match(/class="mv-star/g)||[]).length===o.prereq.length+o.unlocks.length+1&&(h.match(/class="mv-star ctr/g)||[]).length===1&&!/<button[^>]*mv-star ctr/.test(h));
    t('K5: Bloom rings add up (all → layer → system)',T0.ring.reduce((n,g)=>n+g.L.length,0)===MAPD.C.length&&T1.ring.reduce((n,g)=>n+g.L.length,0)===MAPD.C.filter(x=>x.layer==='meso').length&&T2.ring.every(g=>g.leaf&&g.leaf.layer==='meso'&&g.leaf.system==='cv'));
    {const R=ROUTE,V=MAPD.M.vocab,ok=new Set([...Object.values(V.system),...Object.values(STR.mv.sysShort),...Object.values(V.layer),...Object.values(STR.mv.layerShort)]);let bad=[];   // owner T19: Bloom labels were cut ("Heart …")
      try{for(const l of ['',...Object.keys(V.layer)]){ROUTE={name:'explore',node:l||null};const s=mvBloom('explore'),svg=s.slice(s.indexOf('<svg'),s.indexOf('</svg>'));
        const tx=[...svg.matchAll(/<text[^>]*class="mv-bt(?: s)?"[^>]*>([^<]*)<\/text>/g)].map(m=>m[1].replace(/&amp;/g,'&'));
        /* join a wrapped label's lines back into a name: the longest run of ≤ 3 lines that makes one */
        let i=0;while(i<tx.length){let k=Math.min(3,tx.length-i);while(k>1&&!ok.has(tx.slice(i,i+k).join(' ')))k--;const nm=tx.slice(i,i+k).join(' ');if(!ok.has(nm)||/…/.test(nm))bad.push(nm);i+=k;}}}finally{ROUTE=R;}
      t('K5: Bloom labels are whole names (or the short form), never cut with …',!bad.length,bad.join(' | '));}
    const Ls=mvLines();t('K5: Metro — one line per system, every concept on exactly one line, stops in day order',Ls.reduce((n,x)=>n+x.L.length,0)===MAPD.C.length&&Ls.every(x=>x.L.every((o,i)=>!i||!o.day||(x.L[i-1].day&&x.L[i-1].day[0]<=o.day[0]))));}
  t('up concept → chapter',JSON.stringify(upOf(parseHash('#concept=E05.02.01')))===JSON.stringify({name:'map',ch:'E05'}));
  t('up home → none',upOf(parseHash('#today'))===null);
  // 3D viewer addresses (V1)
  t('scene day parsed',parseHash('#scene=sc-E00.01.04&day=16').day===16&&parseHash('#scene=sc-E00.01.04').day===undefined);
  t('scene bad day ignored',parseHash('#scene=sc-E00.01.04&day=x').day===undefined);
  t('up scene → list',JSON.stringify(upOf(parseHash('#scene=sc-E00.01.04')))===JSON.stringify({name:'scene'}));
  // Studio (S1)
  ['studio','studio=E05.01.01','studio=E05.01.01&gate=G-Learn','calib'].forEach(h=>t('route '+h,hashOf(parseHash('#'+h))===h,hashOf(parseHash('#'+h))));
  t('studio gate default dropped',hashOf(parseHash('#studio=E05.01.01&gate=G-Sci'))==='studio=E05.01.01');
  t('studio bad gate ignored',parseHash('#studio=E05.01.01&gate=nope').gate===undefined&&parseHash('#studio=E05.01.01&gate=constructor').gate===undefined);
  t('up studio card → list',JSON.stringify(upOf(parseHash('#studio=E05.01.01')))===JSON.stringify({name:'studio'}));
  t('up calib → studio',JSON.stringify(upOf(parseHash('#calib')))===JSON.stringify({name:'studio'}));
  t('studio nav only in testing mode',navItems().includes('studio')===!!FLAGS.test);
  // progress map (W1, D-040): addresses, Up, nav only in testing mode, rules on a fixture
  ['progress','progress=board','progress=inputs','step=C1','step=X1.07'].forEach(h=>t('route '+h,hashOf(parseHash('#'+h))===h,hashOf(parseHash('#'+h))));
  t('progress bad view → map',parseHash('#progress=nope').view==='map'&&hashOf(parseHash('#progress=map'))==='progress');
  t('up step → progress',JSON.stringify(upOf(parseHash('#step=C1')))===JSON.stringify({name:'progress'}));
  t('progress nav only in testing mode',navItems().includes('progress')===!!FLAGS.test);
  { const n=navItems().filter(k=>k==='packs').length;t('class packs: one menu entry in testing mode, on the page too',!FLAGS.test||(n===1&&$$('#nav [data-nav=packs],#moreL [data-nav=packs]').length>=1)); }
  t('plan: route',parseHash('#progress=plan').view==='plan'&&hashOf(parseHash('#progress=plan'))==='progress=plan');
  t('desk: route + demo only in testing mode',parseHash('#progress=desk').view==='desk'&&hashOf(parseHash('#progress=desk'))==='progress=desk'&&parseHash('#progress=desk&desk=nope').fx===undefined&&(parseHash('#progress=desk&desk=stale').fx==='stale')===!!FLAGS.test);   // W6
  t('desk: IST time both ways',dkMs('2026-11-27 11:22 IST')===Date.UTC(2026,10,27,5,52)&&dkIst(Date.UTC(2026,10,27,5,52))==='2026-11-27 11:22 IST'&&dkMs('')===null&&dkWhen('2026-11-27 11:22 IST')==='27 Nov, 11:22');
  t('desk: tentative = todo line 1 (as check.py)',trTent({todo:['Tentative — firm up']})&&trTent({todo:['tentative x']})&&!trTent({todo:['x','Tentative']})&&!trTent({todo:[]})&&!trTent(null));
  t('desk: schema 2 + queue read, a bad queue refused (W5b)',dkShape({schema:2,queue:{rows:[],lanes:{}}})&&dkShape({schema:2,queue:null})&&dkShape({schema:1})&&!dkShape({schema:2,queue:{rows:'x',lanes:{}}})&&!dkShape({schema:3}));
  t('tracker: queued status has words, a slug and is dated like planned (W5b)',TR_RULES.statuses.includes('queued')&&STR.tr.st.queued&&STR.tr.stShort.queued&&STR.tr.stHelp.queued&&TR_SLUG.queued==='queued'&&PLAN_DEF.waiting.includes('queued'));
  t('desk: queue reads needs you → running → next jobs; lanes one line; budget heading; short copy labels (G-Art round 1)',(()=>{const T=STR.tr.dk.q,
    h=dkQueue({schema:2,queue:{rows:[{id:'A',status:'failed',kind:'build',lane:'lock',why:[]},{id:'B',status:'running',kind:'commit',lane:'lock',why:[]},{id:'C',status:'waiting',kind:'build',lane:'gpu',why:['waits for B']}],
      next:['C'],lanes:{lock:{running:'B',held:false},gpu:{running:null,held:false},free:{running:null,held:false}},budget:{jobs:1,jobs_cap:4,minutes:20,minutes_cap:180}}},
      ()=>'',()=>'',x=>` <span class="badge bad">${x}</span>`,x=>` <span class="badge">${x}</span>`,'');const i=x=>h.indexOf('>'+x+'</h3>');
    return i(T.stopT)>=0&&i(T.stopT)<i(T.runT)&&i(T.runT)<i(T.nextT)&&i(T.budgetT)>0&&h.includes(T.lanesT+': ')&&!/<h3[^>]*>Lanes/.test(h)&&!/>Copy:/.test(h)&&!h.includes('>waiting<');})());
  t('desk: queue words + copy line',STR.tr.dk.q.T&&STR.tr.dk.q.old&&dkCmd('--run-now R1F')==='python tools/dispatch/dispatch.py --run-now R1F'&&['waiting','ready','running','done','failed','paused','skipped'].every(k=>STR.tr.dk.q.st[k]));
  t('desk: words for every section',['snapT','lockT','nowT','nextT','inT','runsT','slipsT','ciT','chkT','pipeT','ansT'].every(k=>STR.tr.dk[k])&&STR.tr.v.desk&&STR.tr.pl.tent);
  t('plan: scheduler loaded',typeof trPlan==='function'&&PLAN_DEF.rows.length===5&&PLAN_DEF.rows.every(r=>STR.tr.pl.rows[r]));
  (()=>{const d={queue:['B'],steps:[{id:'A',type:'Build',status:'done',lock:true,needs:[],inputs:[]},{id:'B',type:'Build',status:'planned',lock:true,needs:['A'],inputs:[]},
      {id:'C',type:'Research',status:'ready',lock:false,needs:['A'],inputs:[]},{id:'D',type:'Review',status:'planned',lock:false,uses:['prof'],needs:[],inputs:[]}]},P=trPlan(d,'2026-11-21');
    t('plan: dates + rows + prof never planned',P.dates.B.start==='2026-11-21'&&P.dates.B.row==='lock'&&P.dates.C.row==='research'&&!P.dates.D&&P.prof.length===1&&P.critical.length>0);})();
  (()=>{const d={surfaces:{on:['Code','Cowork'],rules:[{if:{uses:'prof'},on:['Code','Cowork'],why:'p'},{if:{lock:true},on:'Code',why:'l'},{if:{type:['Research']},on:'Cowork',why:'r'}]},steps:[]};
    const a=trSurface(d,{type:'Build',lock:true}),b=trSurface(d,{type:'Research',lock:false}),c=trSurface(d,{type:'Build',lock:true,run:{on:'Cowork',why:'x'}}),
      e=trSurface(d,{type:'Build',lock:true,run:{on:'Cowork',why:'x',override:true}}),f=trSurface(d,{type:'Review',uses:['prof'],run:{on:'Cowork',why:'y'}}),g=trSurface(d,{type:'Fix',lock:false});
    t('surface: rules + run (W3)',a.on==='Code'&&a.rule===1&&b.on==='Cowork'&&!c.fit&&c.on==='Cowork'&&e.override&&f.fit&&g.rule===null&&g.on===null);
    t('surface: words',typeof STR.tr.runLine==='function'&&STR.tr.pl.runT&&STR.tr.pl.runSr('Code').includes('Code'));})();
  (()=>{const d={surfaces:{on:['Code','Cowork','split'],traits:['tests','connectors'],rules:[{if:{uses:'prof'},on:['Cowork','Code'],warn:['Code'],why:'p'},
      {if:{uses:'gpu'},on:'Code',hard:true,why:'g'},{if:{files_over:15},on:'Code',hard:true,why:'f'},{if:{trait:'connectors'},on:'Cowork',split:true,why:'c'},
      {if:{type:['Build']},on:'Code',why:'b'}]},steps:[]};
    const p=trSurface(d,{type:'Review',uses:['prof']}),pc=trSurface(d,{type:'Review',uses:['prof'],run:{on:'Code',why:'x'}}),
      sp=trSurface(d,{type:'Build',uses:['gpu'],run:{on:'split',why:'x',traits:['connectors'],handoff:'h'}}),
      fl=trSurface(d,{type:'Research',run:{on:'Cowork',why:'x',files:20}}),cw=trSurface(d,{type:'Research',run:{on:'Cowork',why:'x',traits:['connectors']}});
    t('surface: W3F professor default + warn, split, hard files',p.on==='Cowork'&&!p.warn&&pc.warn&&pc.fit&&sp.allowed.join()==='split'&&sp.fit&&sp.hard
      &&fl.hard&&trRunOff(fl)&&!cw.hard&&cw.on==='Cowork'&&cw.fit&&typeof STR.tr.pl.runWarn==='function'&&STR.tr.pl.runHard);})();
  t('tracker rules',TR_RULES.statuses.length===10&&TR_RULES.met.join()==='owner check,done'&&Object.keys(TR_SLUG).length===10&&TR_RULES.statuses.every(s=>STR.tr.st[s]&&STR.tr.stShort[s]&&STR.tr.stHelp[s]));
  (()=>{const S=[{id:'A',status:'done',needs:[],inputs:[]},{id:'B',status:'owner check',needs:['A'],inputs:[]},{id:'C',status:'ready',needs:['B'],inputs:[],lock:true,chat:'Bio · Build · C'},
      {id:'D',status:'planned',needs:['C'],inputs:[{id:'D.q1',status:'open',blocks:true}]}],by={};S.forEach(s=>by[s.id]=s);
    t('can start when needs met (owner check counts)',trBlockers(by.C,by,{text:null}).length===0);
    t('lock held by another chat blocks',trBlockers(by.C,by,trLockOf('- Build lock: Professor · Bio · Build · X · 1 Nov 2026, 10:00 IST')).some(b=>b.k==='lock'));
    t('own lock does not block',trBlockers(by.C,by,trLockOf('- Build lock: Aaditya · Bio · Build · C · 1 Nov 2026, 10:00 IST')).length===0&&trBlockers(by.C,by,trLockOf('- Build lock: Aaditya · Bio · Build · C2 · 1 Nov 2026, 10:00 IST')).length===1);
    t('unmet need + blocking answer listed',(()=>{const b=trBlockers(by.D,by,{text:null});return b.length===2&&b[0].id==='C'&&b[1].k==='input';})());
    t('depths',JSON.stringify(trDepths(S))===JSON.stringify({A:0,B:1,C:2,D:3}));
    t('loop is cut, flagged',(()=>{const L=[{id:'X',status:'planned',needs:['Y']},{id:'Y',status:'planned',needs:['X']}];const d=trDepths(L);return d.X!=null&&trIssues({steps:L}).some(i=>i.includes('loop'));})());
    t('started with unmet need flagged',trIssues({steps:[{id:'P',status:'planned',needs:[]},{id:'Q',status:'in progress',needs:['P']}]}).length===1);})();
  t('lock line parsed',(()=>{const L=trLockOf('## Lock\n- Build lock: Aaditya · Bio · Build · W1 · 19 Nov 2026, 21:49 IST\n');return L.text&&L.at===Date.UTC(2026,10,19,16,19)&&trLockOf('- Build lock: free (x)').text===null;})());
  t('free lock line: free or **free**, then a space, a full stop or the end',['free','free.','Free since 1 Nov 2026, 05:00 IST','**free** since 1 Nov 2026, 05:00 IST','**free**. Last: X','**free**'].every(v=>trLockOf('## Lock\n- Build lock: '+v+'\n').text===null));
  t('held lock line: a name starting with free, or other bold text',['freeda · Bio · Build · X · 1 Nov 2026, 05:00 IST','free-hand · Bio · Build · X · 1 Nov 2026, 05:00 IST','**freeda** · Bio · Build · X · 1 Nov 2026, 05:00 IST','**held** by X, 1 Nov 2026, 05:00 IST'].every(v=>{const L=trLockOf('## Lock\n- Build lock: '+v+'\n');return L.text===v&&L.at===Date.UTC(2026,9,31,23,30);}));
  t('prompt extracted',(()=>{const keep=TR.plan;TR.plan='x\n**Ready prompt — K9** (chat)\n> line one\n> line two\n\n**Ready prompt — K10**\n> other';const p=trPrompt('K9');TR.plan=keep;return p==='line one\nline two';})());
  t('card rules mirror spec',CARD_RULES.budget.general===90&&CARD_RULES.budget.mbbs===160&&CARD_RULES.limits.sentence===25&&CARD_RULES.limits.newTerms===3);
  t('cite parse',(()=>{const p=parseCite('E05.01, E06.06 Tbl 6.4 · R06 CS6, E10');return p.sections.length===2&&p.sources[0].id==='R06'&&p.xrefs[0].ch==='E10';})());
  t('cite textbook locator: source only (XR10, D-122)',(()=>{const p=parseCite('E05.01 · R10 ch4 p52');try{parseCite('E05.01 ch4 p52');return false;}catch(_){return p.sources[0].id==='R10'&&p.sources[0].loc==='ch4 p52';}})());
  t('cite textbook introduction: source only, page needed (XR11B1, D-150)',(()=>{const p=parseCite('E06.06 · R06, R11 Intro p10');const no=c=>{try{parseCite(c);return false;}catch(_){return true;}};return p.sources[1].id==='R11'&&p.sources[1].loc==='Intro p10'&&no('E06.06 Intro p10')&&no('E06.06 · R11 Intro')&&no('E06.06 · R11 intro p10');})());
  t('cite range refused',(()=>{try{parseCite('E05.01–02');return false;}catch(_){return true;}})());
  t('words skip refs',cWords('Three layers form [f1].')===3&&cSentences('A b [f1]. C d? E.').length===3);
  t('strings for studio',STR.st&&Object.keys(STR.st.checklist).length===17&&STR.nav.studio);
  t('viewer config',CONFIG.viewer&&CONFIG.viewer.dprCap===2&&CONFIG.viewer.scaleSteps.length>3);
  t('strings for viewer',STR.vw&&Object.keys(STR.vw.axes).length===6&&STR.vw.tabs.layers);
  t('motion setting back-filled',stFill({}).settings.motion==='system');
  // storage: fill keeps old saves working (A1/A4); merge never drops (unions)
  const old={rev:3,visited:{a:5}};const f=stFill(JSON.parse(JSON.stringify(old)));t('fill back-fills',f.settings&&f.answers&&f.last&&f.visited.a===5&&f.rev===3);
  const m=stMerge({rev:2,visited:{a:1,b:9},answers:{q:{t:1,v:'x'}},savedAt:1},{rev:4,visited:{a:7},answers:{q:{t:5,v:'y'},r:{t:2}},savedAt:2});
  t('merge unions',m.visited.a===7&&m.visited.b===9&&m.answers.q.v==='y'&&m.answers.r&&m.rev===4);
  // L1 learning core: addresses, Up, nav, statuses, deck spacing, back-fill + merge (A1)
  ['cards','card=E05.01.01','deck'].forEach(h=>t('route '+h,hashOf(parseHash('#'+h))===h,hashOf(parseHash('#'+h))));
  t('card bad id → list',parseHash('#card=nope').name==='cards'&&parseHash('#card=').name==='cards');
  t('up card → cards · deck → today',JSON.stringify(upOf(parseHash('#card=E05.01.01')))===JSON.stringify({name:'cards'})&&JSON.stringify(upOf(parseHash('#deck')))===JSON.stringify({name:'today'}));
  t('cards in the learner nav',CONFIG.nav.includes('cards')&&navOf(parseHash('#card=E05.01.01'))==='cards');
  t('learn config',CONFIG.learn.deckDays.join()==='1,3,7'&&CONFIG.learn.show.includes('reviewed')&&!CONFIG.learn.show.includes('draft'));
  t('L1 fields back-filled',(()=>{const f=stFill({rev:2,visited:{}});return f.cards&&f.deck&&f.settings.level==='general'&&f.last.card===null;})());
  t('L1 merge: statuses keep earliest, deck newer wins',(()=>{const m=stMerge({cards:{a:{read:5,checks:1,best:.5,t:5}},deck:{'a#r1':{step:1,due:9,t:3}},savedAt:1},{cards:{a:{read:7,und:8,checks:2,best:1,t:8}},deck:{'a#r1':{step:0,due:4,t:6}},savedAt:2});
    return m.cards.a.read===5&&m.cards.a.und===8&&m.cards.a.checks===2&&m.cards.a.best===1&&m.deck['a#r1'].step===0;})());
  t('deck day maths',(()=>{const t0=new Date(2026,10,21,22,30).getTime();return new Date(lnAddDays(t0,1)).getDate()===22&&new Date(lnAddDays(t0,7)).getDate()===28&&new Date(lnAddDays(t0,3)).getHours()===0;})());
  t('status pie shapes',['none','read','und','exp'].every(s=>lnPie(s).includes('<svg'))&&STR.ln.st.exp&&STR.ln.st.und);
  t('guide card rules (D-050)',appCite('APP Deck')==='Deck'&&appCite('APP')===''&&appCite('E05.01')===null&&CARD_RULES.marks.includes('ⓘ'));
  // V4 (V4.q2): See-through = the scene's own value or CONFIG.viewer.seeThrough; Solid = the scene's value if solid, else 1; guides keep the switch
  {const S={layers:[{id:'a',token:'epi',opacity:0.3},{id:'b',token:'meso',opacity:0.9},{id:'c',token:'hypo'},{id:'g',token:'guide'}]};
   t('V4 layer steps',scOpVal(S,'a','see')===0.3&&scOpVal(S,'a','solid')===1&&scOpVal(S,'b','see')===CONFIG.viewer.seeThrough&&scOpVal(S,'b','solid')===0.9
     &&scOpVal(S,'c','see')===CONFIG.viewer.seeThrough&&scOpVal(S,'c','solid')===1&&scOpVal(S,'a','see')<SC_SOLID&&CONFIG.viewer.seeThrough<SC_SOLID
     &&scTissue(S.layers[0])&&!scTissue(S.layers[3])&&scOpNow(S,{opac:{a:1}},'a')===1&&scOpNow(S,{},'b')===0.9);
   t('V4 keeps opac on remount',(()=>{const fn=String(scMount);return /setScene\(S,\{[^}]*opac:st\.opac/.test(fn);})());
   t('V6 strings',['see','show','guides','layHint','focusEnd','layReset','layResetDone','focusOff','sheet','sheetHide','dock','chips','chipHint'].every(k=>typeof STR.vw[k]==='string')&&STR.vw.seeL('Syncytium')==='Syncytium: see-through'&&STR.vw.showL('Syncytium')==='Syncytium: show'&&/Syncytium/.test(STR.vw.focusL('Syncytium')+STR.vw.focusOn('Syncytium')+STR.vw.focusHint('Syncytium')));
   // V6 (D-154): two switches per layer. S starts a see-through, b + c solid, h hidden; g = a guide; d = a drill-only layer
   const X={layers:[...S.layers,{id:'h',token:'endo',on:false},{id:'d',token:'ctx',drill:true}]},put=(st,n)=>({layersOn:{...Object.fromEntries(X.layers.map(l=>[l.id,scOn(X,st,l.id)])),...n.on},opac:n.opac,focus:n.focus}),
     go6=(st,...A)=>A.reduce((s,[k,id])=>put(s,scLayNext(X,s,k,id)),st),lv=st=>['a','b','c','h'].map(i=>scLv(X,st,i)).join(),s0='see,solid,solid,hide';
   t('V6 levels at the start',lv({})===s0,lv({}));
   t('V6 See-through: off = Solid, on = see-through, on a hidden layer it also shows it',lv(go6({},['see','a']))==='solid,solid,solid,hide'&&lv(go6({},['see','b']))==='see,see,solid,hide'&&lv(go6({},['see','h']))==='see,solid,solid,see');
   t('V6 Show brings back the last state',lv(go6({},['see','b'],['show','b']))==='see,hide,solid,hide'&&lv(go6({},['see','b'],['show','b'],['show','b']))==='see,see,solid,hide'&&lv(go6({},['show','h']))==='see,solid,solid,solid');
   const f1=go6({},['see','c'],['focus','b']),f2=go6(f1,['focus','a']);
   t('V6 focus: that layer solid, the others see-through; the same name = back',lv(f1)==='see,solid,see,see'&&lv(f2)==='solid,see,see,see'&&lv(go6(f2,['focus','a']))==='see,solid,see,hide'&&go6(f2,['focus','a']).focus===null);
   t('V6 a switch ends the focus and keeps what is shown',(s=>lv(s)==='see,solid,see,hide'&&s.focus===null)(go6(f1,['show','h'])));
   t('V6 focus leaves guides + drill-only layers alone',!('g' in scLayNext(X,{},'focus','a').on)&&!('d' in scLayNext(X,{},'focus','a').on)&&!('d' in scLayNext(X,{},'lreset').on));
   t('V6 Reset = the scene\'s own start values',(s=>lv(s)===s0&&!Object.keys(s.opac).length&&!s.focus)(go6(f2,['see','b'],['lreset'])));}
  // VPZ (D-136): pan + zoom-to-point math — a point under the finger stays put (±1 px), a drag moves the model with it, the clamp keeps ≥ 20 % on the stage
  {const fr={l:-4,r:4,t:2.25,b:-2.25,W:800,H:450},pt=(f,tg,sx,sy)=>[tg[0]+f.l+sx/f.W*(f.r-f.l),tg[1]+f.t-sy/f.H*(f.t-f.b)],sc=(f,k)=>({...f,l:f.l*k,r:f.r*k,t:f.t*k,b:f.b*k});
   let worst=0;for(const [z0,z1,sx,sy] of [[1,2,100,80],[1,4,790,440],[2,1.2,0,0],[3,0.5,400,225],[1,10,650,30]]){const d=vzPivot(fr,z0,z1,sx,sy),f1=sc(fr,z0/z1),w0=pt(fr,[0,0],sx,sy),w1=pt(f1,d,sx,sy),ppu=f1.W/(f1.r-f1.l);worst=Math.max(worst,Math.hypot(w1[0]-w0[0],w1[1]-w0[1])*ppu);}
   t('VPZ zoom to point keeps the point (±1 px)',worst<1,'worst '+worst.toExponential(2)+' px');
   const [du,dv]=vzPx(fr,30,-20);t('VPZ drag moves the model with the finger',Math.abs(du+30*0.01)<1e-12&&Math.abs(dv+20*0.01)<1e-12,du+','+dv);
   const c1=vzClamp({l:780,r:980,t:100,b:300},800,450,0.2),c2=vzClamp({l:-500,r:-300,t:-400,b:-100},800,450,0.2),c3=vzClamp({l:100,r:300,t:100,b:300},800,450,0.2);
   t('VPZ clamp: ≥ 20 % of the box stays on the stage',c1[0]===-20&&c1[1]===0&&c2[0]===340&&c2[1]===160&&c3[0]===0&&c3[1]===0,JSON.stringify([c1,c2,c3]));}
  // VPZ: video zoom — about the point, clamped to the picture, taps mapped through it (spatial Check)
  {const z1=plZAt({s:1,x:0,y:0},2,0.25,0.75,4),pt=z=>[(0.25-z.x)/z.s,(0.75-z.y)/z.s];
   t('VPZ video zoom keeps the point',Math.abs(pt(z1)[0]-0.25)<1e-12&&Math.abs(pt(z1)[1]-0.75)<1e-12&&z1.s===2,JSON.stringify(z1));
   const zc=plZClamp({s:2,x:0.3,y:-1.7});t('VPZ video never shows past its edge, 1×–max',zc.x===0&&zc.y===-1&&plZAt({s:3,x:-1,y:-1},4,0.5,0.5,4).s===4&&plZAt({s:1.2,x:0,y:0},0.1,0.5,0.5,4).s===1,JSON.stringify(zc));
   const q={left:0.125,top:0,width:0.75,height:1},a=plZTap({s:1,x:0,y:0},q,0.5,0.5),b=plZTap({s:2,x:-0.5,y:-0.5},q,0.5,0.5),c=plZTap({s:2,x:0,y:0},q,0.5,0.5);
   t('VPZ spatial-Check tap through the zoom (1× and 2×)',Math.abs(a.x-0.5)<1e-12&&Math.abs(b.x-0.5)<1e-12&&Math.abs(b.y-0.5)<1e-12&&Math.abs(c.x-(0.25-0.125)/0.75)<1e-12&&Math.abs(c.y-0.25)<1e-12,JSON.stringify([a,b,c]));
   t('VPZ words + settings',typeof STR.player.zoomed==='function'&&STR.player.z1L&&STR.vw.resetChip&&STR.vw.moved&&CONFIG.viewer.pan.minIn===0.2&&CONFIG.player.zoom.max===4);}
  t('L1F viewer strings intact',typeof STR.vw.discT==='string'&&typeof STR.vw.termsT==='string'&&typeof STR.vw.discShort==='function');
  t('L1F backup name = local date',stLocalDate(new Date(2026,10,21,0,30))==='2026-11-21'&&stLocalDate(new Date(2026,0,5,23,59))==='2026-01-05');
  t('L1F due line + fold strings (D-053)',STR.ln.dueOn(STR.ln.tomorrow)==='Due tomorrow'&&!!STR.ln.hidT&&!!STR.ln.readAgain&&typeof STR.ln.srcBook==='function'&&lnRun('none-such')===false);
  t('L1F Sources lists sections + registry, guide says app facts',(()=>{const c={facts:[{cite:'E05.01, E06.06 Tbl 6.4 · R06 CS6',where:'main',text:'x',mark:'✔✔'}],misconceptions:[]},g={facts:[{cite:'APP Card',where:'main',text:'y',mark:'ⓘ'}],misconceptions:[]};
    const a=lnSrcHtml(c),b=lnSrcHtml(g);return a.includes('E05.01')&&a.includes('E06.06')&&a.includes('R06')&&!b.includes('R0')&&b.includes(STR.ln.srcApp.slice(0,10));})());
  t('strings for learn',STR.ln&&STR.nav.cards&&STR.navHint.cards&&typeof STR.ln.passed==='function'&&STR.marks['ⓘ']);
  // tokens present (B3)
  const cs=getComputedStyle(document.documentElement);t('germ tokens set',['epi','hypo','ecto','meso','endo','crest','ctx'].every(k=>cs.getPropertyValue('--g-'+k).trim()));
  t('accent set',cs.getPropertyValue('--accent').trim().toLowerCase()==='#994774');
  // strings: every nav item has a label
  t('strings for nav',CONFIG.nav.every(k=>STR.nav[k]&&STR.navHint[k]));
  // U2 look tokens + shell (D-077, D-084)
  t('ladder L0-L4 set, bg = L0, card = L1',['L0','L1','L2','L3','L4'].every(k=>/^#[0-9A-F]{6}$/i.test(cs.getPropertyValue('--'+k).trim()))&&cs.getPropertyValue('--bg').trim()===cs.getPropertyValue('--L0').trim()&&cs.getPropertyValue('--surface').trim()===cs.getPropertyValue('--L1').trim());
  t('elevation + radii + lift tokens',['--e1','--e2','--e3','--lift','--chrome'].every(k=>cs.getPropertyValue(k).trim())&&cs.getPropertyValue('--r-card').trim()==='20px'&&cs.getPropertyValue('--r-in').trim()==='14px');
  t('fonts: Atkinson body, Figtree display, system fallback',/Atkinson Hyperlegible Next/.test(cs.getPropertyValue('--font'))&&/Figtree/.test(cs.getPropertyValue('--font-display'))&&/system-ui/.test(cs.getPropertyValue('--font')));
  t('3D stage keeps #14161A (D-036)',cs.getPropertyValue('--stage-bg').trim().toUpperCase()==='#14161A');
  t('bar = 4 nav items + More, all real nav items',CONFIG.navBar.length===4&&CONFIG.navBar.every(k=>CONFIG.nav.includes(k))&&STR.more&&STR.moreT&&STR.searchGo&&STR.closePanel);
  t('history: canBack + closeStack exist, Back never leaves at step 1',typeof canBack==='function'&&typeof closeStack==='function'&&(HIST.n>1)===canBack());
  t('shell controls present (Search, dock, More sheet)',!!(document.getElementById('srchb')&&document.getElementById('dock')&&document.getElementById('moresh')&&document.getElementById('moreb')));
  // Reviewer mode (H2, D-061): addresses, Up, title/body parse, issue state → words, form link, card sorting, log parse, saved shape
  ['review','review=news','review=mine','rcard=E06.02.01','rtour','rtour=3','updates','updates=2'].forEach(h=>t('route '+h,hashOf(parseHash('#'+h))===h,hashOf(parseHash('#'+h))));
  t('review bad tab → todo',parseHash('#review=nope').view==='todo'&&hashOf(parseHash('#review=todo'))==='review');
  t('rcard bad id → review',parseHash('#rcard=xyz').name==='review');
  t('rtour step: out of range → 1',parseHash('#rtour=9').step===1&&parseHash('#rtour=2').step===2);
  t('up rcard/rtour/updates → review',['rcard=E06.02.01','rtour=2','updates'].every(h=>upOf(parseHash('#'+h)).name==='review'));
  t('strings for review nav',STR.nav.review&&STR.navHint.review&&STR.rv.tourS.length===3);
  t('review nav off in testing mode',!navItems().includes('review')||!FLAGS.test);
  const pt=rvParseTitle('[review] E06.02.01 v2 ✎ Three strips');t('review title parse',pt.card==='E06.02.01'&&pt.ver===2&&pt.verdict==='fix',JSON.stringify(pt));
  t('review title ✓ and ?',rvParseTitle('[review] E05.01.01 v1 ✓ x').verdict==='ok'&&rvParseTitle('[review] E05.01.01 v1 ? x').verdict==='ask');
  t('review feedback title',rvParseTitle('[feedback] hi').kind==='other'&&rvParseTitle('hello')===null);
  const pb=rvParseBody('### Card\n\nE05.02.01 v1 · Notochord\n\n### Overall\n\n? Question');t('review body parse',pb.card==='E05.02.01'&&pb.ver===1&&pb.verdict==='ask',JSON.stringify(pb));
  const I=(o)=>Object.assign({number:1,title:'[review] E05.01.01 v1 ✎ x',state:'open',labels:[{name:'review'}],milestone:null,created_at:'2026-11-21T06:00:00Z',user:{login:CONFIG.review.login}},o);
  t('state open → sent',rvParseIssue(I()).st==='sent');
  t('state fixing label',rvParseIssue(I({labels:[{name:'review'},{name:CONFIG.review.fixingLabel}]})).st==='fixing');
  const fx=rvParseIssue(I({state:'closed',milestone:{title:'v12'}}));t('state closed + milestone → fixed in 12',fx.st==='fixed'&&fx.fixedIn===12);
  t('state closed not planned',rvParseIssue(I({state:'closed',state_reason:'not_planned'})).st==='noChange');
  t('state closed ✓ → done, ? → answered',rvParseIssue(I({state:'closed',title:'[review] E05.01.01 v1 ✓ x'})).st==='done'&&rvParseIssue(I({state:'closed',title:'[review] E05.01.01 v1 ? x'})).st==='answered');
  t('pull requests left out',rvParseIssue(I({pull_request:{}}))===null);
  t('card state: none → todo · same-version ✎ → wait · ✓ → done · older version → todo changed · fixed → todo',
    rvCardState({id:'E05.01.01',version:1},[]).k==='todo'&&rvCardState({id:'E05.01.01',version:1},[rvParseIssue(I())]).k==='wait'
    &&rvCardState({id:'E05.01.01',version:1},[rvParseIssue(I({title:'[review] E05.01.01 v1 ✓ x'}))]).k==='done'
    &&rvCardState({id:'E05.01.01',version:2},[rvParseIssue(I({title:'[review] E05.01.01 v1 ✓ x'}))]).why==='changed'
    &&rvCardState({id:'E05.01.01',version:1},[fx]).why==='fixed');
  {const u=new URL(rvFormUrl('E05.01.01',1,{list:{facts:true},verdict:'fix',where:'body',sure:'mid',note:'Day 16, not 15'})),q=u.searchParams,F=REVIEW_FIELDS;
    t('form link: template, title, fields; the label comes from the form file, not the link (PRI)',q.get('template')===CONFIG.review.form&&!q.has('labels')&&/^\[review\] E05\.01\.01 v1 ✎/.test(q.get('title'))
      &&q.get(F.card).startsWith('E05.01.01 v1')&&q.get(F.verdict)===STR.rv.verdicts.fix&&q.get(F.where)===STR.rv.where.body&&q.get(F.sure)===STR.rv.sure.mid
      &&q.get(F.checklist).startsWith('- [x] ')&&q.get(F.checklist).includes('- [ ] ')&&q.get(F.note)==='Day 16, not 15',u.search.slice(0,120));
    t('form link round-trips its own title',rvParseTitle(q.get('title')).verdict==='fix');}
  // PRI: title-only issues, no label, text fingerprints (card-spec §1b), Copy my review
  {const T='[review] E05.01.01 v1 ✓ Gastrulation · text 3f9a1c07',M={id:'E05.01.01',version:1,fp:'3f9a1c07',changed:'2026-12-10T00:00Z'},S=(o,m)=>rvCardState({...M,...m},[rvParseIssue(I(o))]);
    const a=rvParseIssue(I({title:T,labels:[],body:null}));t('title-only issue, no label: read in full',a&&a.card==='E05.01.01'&&a.verdict==='ok'&&a.fp==='3f9a1c07'&&a.title==='Gastrulation',JSON.stringify(a));
    const b=rvParseIssue(I({title:'A thought',labels:[],body:null}));t('no label, free title: still listed as hers',b&&b.kind==='other'&&b.title==='A thought',JSON.stringify(b));
    t('same text → done, older date or not',S({title:T}).k==='done');
    t('other text → To review, changed',S({title:T},{fp:'aaaaaaaa'}).why==='changed'&&S({title:T.replace('✓','✎')},{fp:'aaaaaaaa'}).why==='changed');
    t('no fingerprint: the date decides',S({title:'[review] E05.01.01 v1 ✓ x'}).why==='changed'&&S({title:'[review] E05.01.01 v1 ✓ x',created_at:'2026-12-11T00:00:00Z'}).k==='done');
    const d={list:{facts:true},verdict:'fix',where:'body',sure:'mid',note:'Day 16'},x=rvPlain('E05.01.01',1,d),y=rvParseIssue(I({title:'hi',labels:[],body:x}));
    t('Copy my review: every answer, and a pasted one is read back',x.includes('- [x] '+STR.rv.list.facts)&&x.includes('- [ ] ')&&x.includes('Day 16')&&x.includes(STR.rv.sure.mid)&&y.card==='E05.01.01'&&y.verdict==='fix',x.slice(0,160));
    const kD=JSON.stringify(state.review.drafts),kI=RV.idx;
    try{RV.idx={cards:[M]};const old=Date.parse('2026-12-01'),D=o=>{state.review.drafts['E05.01.01']={list:{facts:true},verdict:'ok',where:'',sure:'',note:'n',t:old,...o};const r=rvDraftFresh('E05.01.01');return [r,state.review.drafts['E05.01.01']];};
      const kF=RV.cfp,kM=RV.issues;RV.cfp={};
      try{RV.issues=[];const s1=D({sentAt:old}),s2=D({}),s3=D({t:Date.parse('2026-12-20')}),off=r=>r[0]&&!r[1].verdict&&!r[1].list.facts;
        t('ticks for an older text never carry over; a note stays, also after Send without Create',off(s1)&&s1[1].note==='n'&&off(s2)&&s2[1].note==='n'&&!s3[0]&&s3[1].verdict==='ok');
        const s4=D({t:Date.parse('2026-12-20'),fp:'aaaaaaaa'}),s5=D({fp:'3f9a1c07'});
        t('the draft knows its text: not the clock',off(s4)&&s4[1].note==='n'&&s4[1].fp==='3f9a1c07'&&!s5[0]&&s5[1].verdict==='ok');
        RV.issues=[I({created_at:'2026-12-01T00:00:30Z'})];const s6=D({sentAt:old});
        t('cleared ticks are said in the form, with the note named only if there is one',rvFormHtml('E05.01.01',1).includes(esc(STR.rv.cleared('n')))&&!STR.rv.cleared('').includes('note'));
        t('a note stays also when only the title reached GitHub',off(s6)&&s6[1].note==='n');
        RV.cfp={'E05.01.01':'bbbbbbbb'};t('the link carries the text she reads, not a newer index',rvFpTag('E05.01.01')===' · text bbbbbbbb');
        RV.again={};t('an older copy of a card is fetched again, once',rvOld('E05.01.01')&&!rvOld('E05.01.01'));RV.again={};
        RV.cfp={'E05.01.01':null};t('no fingerprint of the text on the screen: none in the link, never the index one',rvFpTag('E05.01.01')==='');
      }finally{RV.cfp=kF;RV.issues=kM;}
    }finally{RV.idx=kI;state.review.drafts=JSON.parse(kD);}
    {const p=rvParseTitle('E05.01.01 v1 ✓ Gastrulation · text 3f9a1c07');t('title without [review]: verdict and fingerprint kept',p.verdict==='ok'&&p.ver===1&&p.fp==='3f9a1c07'&&rvParseTitle('Why E05.01.01?').verdict===null);}}
  t('form needs a verdict, a note for ✎ / ?',!rvFormOk({verdict:''})&&!rvFormOk({verdict:'fix',note:' '})&&rvFormOk({verdict:'ok',note:''})&&rvFormOk({verdict:'ask',note:'why?'}));
  {const L=rvParseLog('# Build log\n\n- 21 Nov 2026 · **L1 polish (app v10, D-056 proposed)** · Fix chat · by A. <!--plain: Card fixes.-->\n- 20 Nov 2026 · **X1 Research · Ch 8** · notes\nnot a line');
    t('updates parse: plain line, else title without ids',L.length===2&&L[0].plain==='Card fixes.'&&L[0].title==='L1 polish'&&L[1].plain===''&&L[1].title==='X1 Research · Ch 8',JSON.stringify(L));}
  {const s=stFill({});t('saved shape has review',s.review&&s.review.on===false&&typeof s.review.seen==='object'&&typeof s.review.drafts==='object');
    const m=stMerge({review:{seen:{a:1},drafts:{x:{t:1,note:'old'}},t:1}},{review:{seen:{a:2,b:1},drafts:{x:{t:2,note:'new'}},on:true,t:2}});
    t('merge review: higher seen, newer draft, newer on',m.review.seen.a===2&&m.review.seen.b===1&&m.review.drafts.x.note==='new'&&m.review.on===true,JSON.stringify(m.review));}
  // H2b guided first session (D-126): chapters + addresses, saved place, practice never counts or sends, first-visit rule, Say hello via rvFormUrl, username results
  {const C=STR.rv.guide;t('guide: 9 chapters, each 2–5 lines + one do-this with a target',C.length===9&&C.every(c=>c.id&&c.h&&Array.isArray(c.p)&&c.p.length>=2&&c.p.length<=5&&c.do&&GUIDE_DO[c.id]&&GUIDE_DO[c.id].ring.length),C.map(c=>c.id).join());
    t('guide chapter order',C.map(c=>c.id).join()==='why,home,read,practice,verdict,send,mine,news,help');
    ['guide=1','guide=4','guide=9','guide','rpractice'].forEach(h=>t('route '+h,hashOf(parseHash('#'+h))===h,hashOf(parseHash('#'+h))));
    {const b=stFill({review:{guide:{ch:'x',doing:-2,ms:NaN}}}).review.guide;t('guide: bad saved numbers back-filled',b.ch===0&&b.doing===0&&b.ms===0,JSON.stringify(b));}
    t('guide bad chapter → where she left off',parseHash('#guide=12').ch===0&&parseHash('#guide=x').ch===0&&parseHash('#guide=3').ch===3);
    t('up guide/rpractice → review',['guide=3','rpractice'].every(h=>upOf(parseHash('#'+h)).name==='review'));
    const s=stFill({review:{on:true,tour:5}});t('saved guide back-filled on an old save (A1)',s.review.guide&&s.review.guide.ch===0&&Array.isArray(s.review.guide.done)&&s.review.guide.p&&s.review.guide.p.list&&s.review.login==='',JSON.stringify(s.review.guide));
    const r=stFill(JSON.parse(JSON.stringify(stFill({review:{guide:{ch:6,done:[1,2,3,4,5],paused:true,doing:6,ms:9e5,p:{verdict:'fix',note:'n',revealed:true}}}}))));   // a reload = save → load
    t('guide place survives a save + load (reload)',r.review.guide.ch===6&&r.review.guide.done.join()==='1,2,3,4,5'&&r.review.guide.paused&&r.review.guide.doing===6&&r.review.guide.p.verdict==='fix'&&r.review.guide.p.revealed&&r.review.guide.p.list,JSON.stringify(r.review.guide));
    const mg=stMerge({review:{guide:{ch:3,done:[1,2],t:1}}},{review:{guide:{ch:5,done:[1,4],t:2},t:2}});t('merge guide: newer place, chapters done = both',mg.review.guide.ch===5&&mg.review.guide.done.join()==='1,2,4',JSON.stringify(mg.review.guide));
    t('rotate keeps the chapter: it is in the address',hashOf({name:'guide',ch:7})==='guide=7');
    {const k0=RV._gdScr,t0=RV._gdT0,y0=scrollY;try{RV._gdScr='test|x';RV._gdT0=Date.now()-CONFIG.review.guideSettleMs-1;gdSettle('test|x');gdSettle('other');t('guide settle: only within its window, only for its own screen (never pulls back later)',scrollY===y0&&CONFIG.review.guideSettleMs>0&&CONFIG.review.guideSettleMs<=5000);}finally{RV._gdScr=k0;RV._gdT0=t0;}}
    const keep=JSON.stringify(state.review.guide),keepD=JSON.stringify(state.review.drafts);
    try{const d=rvDraft(GD_P);d.verdict='fix';d.note='practice note';
      t('practice answers stay in the guide, never with real drafts',state.review.guide.p.note==='practice note'&&!(GD_P in state.review.drafts));
      t('practice: no GitHub link, says nothing is sent',!/href=|github\.com/.test(rvSendHtml(GD_P,1))&&rvSendHtml(GD_P,1).includes(STR.rv.gd.pSend));
      if(RV.idx){const S=rvSort();t('practice never counts (To review, Waiting, Done, drafts, What’s new)',![...S.todo,...S.wait,...S.done,...S.drafts].some(x=>x.m.id===GD_P)&&!rvNews().some(m=>m.id===GD_P)&&!rvCardsAll().some(m=>m.id===GD_P));}
    }finally{state.review.guide=JSON.parse(keep);state.review.drafts=JSON.parse(keepD);}
    const F={fixture:false,tour:false,started:false,mine:0,err:false,busy:false,known:true};
    t('first visit → #guide only with zero reviews',rvFirstOf(F)==='guide'&&rvFirstOf({...F,mine:23})==='home'&&rvFirstOf({...F,tour:true})==='home'&&rvFirstOf({...F,started:true})==='home');
    t('first visit: GitHub not answered yet → wait, failed → home (never push her out)',rvFirstOf({...F,known:false})==='wait'&&rvFirstOf({...F,busy:true})==='wait'&&rvFirstOf({...F,err:true,known:false})==='home'&&rvFirstOf({...F,fixture:true})==='home');
    const hd=gdHelloData('Easy.'),hu=gdHelloUrl('Easy.'),q=new URL(hu).searchParams;
    t('Say hello is built by rvFormUrl (one builder for every link)',hu===rvFormUrl('',0,hd));
    t('Say hello: General feedback form, [hello] title, report + her note',q.get('template')===CONFIG.review.formOther&&!q.has('labels')&&q.get('title')==='[hello] guided session'&&/^Chapters done: \d+ of 9\nTime in the tour \(long breaks not counted\): about \d+ min\nDevice: .+\nApp version: v\d+\n\nEasy\.$/.test(q.get(REVIEW_FIELDS.note))&&q.get(REVIEW_FIELDS.where)===STR.rv.gd.rWhere,q.get(REVIEW_FIELDS.note));
    const ph=rvParseIssue({number:30,title:'[hello] guided session',state:'open',labels:[],created_at:'2026-12-19T06:00:00Z',user:{login:CONFIG.review.login}});
    t('her hello shows under My feedback (no label needed)',ph&&ph.kind==='other'&&ph.hello&&ph.st==='sent'&&ph.title==='guided session',JSON.stringify(ph));
    t('general feedback link goes through rvFormUrl too',rvOtherUrl()===rvFormUrl('',0,{kind:'other',title:'[feedback] '})&&new URL(rvOtherUrl()).searchParams.get('template')===CONFIG.review.formOther);
    t('username check: 200 found, 404 none, 403 rate limit, 403 with calls left / 500 cannot check',rvUserResult(200,'59',0)==='found'&&rvUserResult(404,'58',0)==='none'&&rvUserResult(403,'0',0)==='limited'&&rvUserResult(429,null,0)==='limited'&&rvUserResult(403,'12',60)==='limited'&&rvUserResult(403,'12',0)==='cant'&&rvUserResult(500,'40',0)==='cant');
    t('username shape',RV_LOGIN_RE.test('komalverma00500-byte')&&!RV_LOGIN_RE.test('-bad')&&!RV_LOGIN_RE.test('a--b')&&!RV_LOGIN_RE.test('a b')&&!RV_LOGIN_RE.test('x'.repeat(40)));
    t('help sheet: every Review screen named',['review','rcard','updates','guide','rpractice'].every(k=>STR.rv.help.screen[k]&&STR.rv.help.names[k])&&STR.rv.help.gloss.length>=7);}
  // V3 trace a cell (D-075): rules mirror the spec, path stepping, notes, a give-away refused, the engine's path (when loaded)
  t('trace rules + strings',CARD_RULES.types.includes('trace')&&DRILL_TYPES.includes('trace')&&CARD_RULES.traceIn.join()==='epiblast,streak,mesoderm,endoderm'&&LN_LIVE.includes('trace')&&!!STR.ln.dr.names.trace&&!!STR.ln.dr.traceHint);
  {const S={id:'sc-x',days:[{day:15},{day:17}],layers:[{id:'tracer',token:'ctx',ring:true,drill:true,label:'Marked cell'}],views:[],
      parts:[{kind:'disc',layers:{}},{kind:'tracer',id:'t-a',layer:'tracer',disclaimer:'marked cell drawn larger',path:[{day:15,x:0,y:0,in:'epiblast'},{day:15.5,x:0,y:0,in:'streak'},{day:17,x:0,y:0,in:'endoderm'}]}],disclaimers:['colours illustrative']};
    const run=q=>{const c=[];drillRules(q,'q9','trace',q.options,S,(code)=>c.push(code));return c;},q0={prompt:'Where does the marked cell end up?',tracer:'t-a',show:{day:15},options:['Ectoderm','Mesoderm','Endoderm'],answer:2,ends:'endoderm',alt:'It goes under and settles in the bottom layer.'};
    t('trace drill: a good one is clean',run(q0).length===0,run(q0).join());
    t('trace drill: answer in the prompt refused (D-065)',run({...q0,prompt:'Does it end in the endoderm?'}).includes('E-drill'));
    t('trace drill: ends ≠ path, late start, unknown tracer',run({...q0,ends:'mesoderm'}).includes('E-drill')&&run({...q0,show:{day:16}}).includes('E-drill')&&run({...q0,tracer:'t-b'}).includes('E-drill'));
    t('trace anchor listed',sceneAnchors(S).has('tracer-t-a'));
    const keep=SC.drill;try{SC.drill={type:'trace',trace:'t-a',d0:15,d1:17,steps:[15,15.5,17]};
    t('trace steps: ▶ next key, ◀ previous, stays at the ends',scStep(15,1)===15.5&&scStep(15.5,1)===17&&scStep(17,1)===17&&scStep(17,-1)===15.5&&scStep(15,-1)===15);
    t('trace notes: the drawn-larger line first',scDiscs(S)[0]==='marked cell drawn larger'&&scDiscs(S).length===2);
    SC.drill=null;t('no trace: whole-day steps, scene notes',scStep(15.3,1)===16&&scStep(15.3,-1)===15&&scDiscs(S).length===1);}finally{SC.drill=keep;}}
  if(SC.mod&&SC.mod.TRACE_IN)t('trace layers: engine = card rules',SC.mod.TRACE_IN.join()===CARD_RULES.traceIn.join()&&SC.mod.TRACE_NEURO.join()===CARD_RULES.traceNeuro.join());
  t('trace rules: a neural scene ends in its own places, a disc scene keeps the germ layers',loftIds({parts:[{kind:'neural'}]})===CARD_RULES.traceNeuro&&loftIds({parts:[{kind:'disc'},{kind:'neural'}]})===null);
  if(SC.mod&&SC.mod.traceAt&&SC.loaded['sc-E00.01.04']){const S=SC.loaded['sc-E00.01.04'],A=SC.mod.traceAt(S,'t-endo',15),B=SC.mod.traceAt(S,'t-endo',17),M=SC.mod.traceAt(S,'t-endo',15.5);
    t('traceAt: epiblast → streak → endoderm, deeper at the end',A.in==='epiblast'&&M.in==='streak'&&B.in==='endoderm'&&B.z<M.z&&M.z<A.z&&B.end==='endoderm',JSON.stringify([A.in,M.in,B.in]));}
  if(SC.mod&&SC.mod.traceAt){const S={units:{mm_per_unit:0.1},camera:{fit_mm:1},days:[{day:18,params:{}},{day:20,params:{}}],parts:[{kind:'loft',path:{kind:'straight',length_mm:0.1},outlines:[{id:'a',layer:'x',mirror:true,keys:{'18':[[1,0],[2,0],[2,1]],'20':[[3,0],[4,0],[4,1]]}},{id:'b',layer:'x',keys:{'18':null,'20':[[1,0],[2,0],[2,1]]}}]},{kind:'tracer',id:'t-a',path:[{day:18,x:0,y:1,in:'a'},{day:20,x:0,y:-1,in:'a'}]},{kind:'tracer',id:'t-m',path:[{day:18,x:0,y:1,in:'a'},{day:20,x:0,y:1,in:'a'}]},{kind:'tracer',id:'t-b',path:[{day:18,x:0,y:1,in:'b'},{day:20,x:0,y:1,in:'a'}]}]};   // V5a part 2 (D-125 f)
    const A=SC.mod.traceAt(S,'t-a',18),B=SC.mod.traceAt(S,'t-a',20);
    t('traceAt on a loft: rides the outline anchor, y < 0 = mirrored side',!!A&&!!B&&A.loft&&Math.abs(A.y-5/3)<1e-6&&Math.abs(B.y+11/3)<1e-6&&B.end==='a',JSON.stringify([A&&A.y,B&&B.y]));
    const M=SC.mod.traceAt(S,'t-m',19),N=SC.mod.traceAt(S,'t-b',18);   // G-Eng: the shape eases between keys; an outline not drawn yet falls back to the other key's
    t('traceAt on a loft: eased midpoint; absent outline → the other key',!!M&&Math.abs(M.y-8/3)<1e-6&&!!N&&Math.abs(N.y-5/3)<1e-6,JSON.stringify([M&&M.y,N&&N.y]));}
  if(SC.mod&&SC.mod.sacShapes){const S={units:{mm_per_unit:1},camera:{fit_mm:10},days:[{day:21,params:{}},{day:35,params:{}}],parts:[{kind:'sac',outlines:[   // V5b (D-143): sac + villi
      {id:'sh',layer:'x',keys:{'21':[[0,1],[2,0],[0,-1]],'35':[[0,2],[4,0],[0,-2]]}},{id:'em',layer:'x',solid:'slab',depth:0.5,keys:{'21':[[-1,0],[1,0],[0,2]],'35':null}}]}]};
    const A=SC.mod.sacShapes(S,S.parts[0],21),B=SC.mod.sacShapes(S,S.parts[0],28),em=A.find(x=>x.id==='em');
    t('sacShapes: revolve default, slab h = depth × half its height, eased; null shrinks away',A[0].solid==='revolve'&&!!em&&em.solid==='slab'&&Math.abs(em.h-0.5)<1e-9&&Math.abs(B[0].pts[1][0]-3)<1e-9&&!SC.mod.sacShapes(S,S.parts[0],35).some(x=>x.id==='em'),JSON.stringify(B[0].pts[1]));
    const R=SC.mod.villiRoots([[0,0],[10,0]],{from:0,to:1,roots:5,side:1});
    t('villiRoots: N roots evenly by length, side 1 = left normal',R.length===5&&Math.abs(R[0].p[0]-1)<1e-9&&Math.abs(R[4].p[0]-9)<1e-9&&R[0].n[1]===1,JSON.stringify(R.map(r=>r.p[0])));}
  if(SC.mod&&SC.mod.formTubes){const M=SC.mod,S={"units":{"mm_per_unit":2},"camera":{"fit_mm":9},"days":[{"day":20,"size_mm":2},{"day":30,"size_mm":6}],"parts":[{"kind":"form","tubes":[{"id":"body","layer":"x","size":true,"fine":true,"keys":{"20":[[0,0,-0.4,0.05,0.2],[0.1,0,0,0.06,0.25],[0,0,0.4,0.05,0.2]],"30":[[0.2,0,-0.3,0.1,0.1],[-0.1,0,0,0.2,0.18],[0.2,0,0.3,0.15,0.15]]}},{"id":"bud","layer":"x","mirror":true,"across":"z","keys":{"20":null,"30":[[0,0.15,0.1,0.03,0.06],[0.05,0.25,0.1,0.02,0.07]]}}]}]},WANT={"20":[[-0.01407,0.0,-0.44781,0.95932,0.0,-0.28233,0.0,1.0,0.0,0.004,0.016],[-0.00828,0.0,-0.42813,0.95932,0.0,-0.28233,0.0,1.0,0.0,0.0405,0.162],[-0.01407,0.0,0.44781,0.95932,-0.0,0.28233,0.0,1.0,0.0,0.004,0.016]],"24":[[0.13495,0.0,-0.73546,0.99144,-0.0,0.13054,0.0,1.0,0.0,0.00922,0.02247],[0.12878,0.0,-0.68859,0.99144,-0.0,0.13054,0.0,1.0,0.0,0.0933,0.22746],[0.13885,0.0,0.7651,0.99144,0.0,-0.13054,0.0,1.0,0.0,0.01161,0.02486],[0.01958,0.29477,0.1704,-0.89443,0.44721,0.0,0.0,0.0,1.0,0.00144,0.00288],[0.0337,0.32299,0.1704,-0.89443,0.44721,0.0,0.0,0.0,1.0,0.01678,0.03721],[0.06294,0.38149,0.1704,-0.89443,0.44721,0.0,0.0,0.0,1.0,0.00096,0.00336]],"30":[[0.82791,0.0,-1.0936,0.64741,-0.0,0.76214,0.0,1.0,0.0,0.024,0.024],[0.73408,0.0,-1.0139,0.64741,-0.0,0.76214,0.0,1.0,0.0,0.243,0.243],[0.94186,0.0,1.1904,0.64741,0.0,-0.76214,0.0,1.0,0.0,0.036,0.036],[-0.04012,0.36976,0.3,-0.89443,0.44721,0.0,0.0,0.0,1.0,0.0072,0.0144],[0.03047,0.51094,0.3,-0.89443,0.44721,0.0,0.0,0.0,1.0,0.08391,0.18609],[0.17675,0.80349,0.3,-0.89443,0.44721,0.0,0.0,0.0,1.0,0.0048,0.0168]]};   // V5e: the form part; WANT = tools/scene-check/form-fixture.json (form.py --write-fixture), so the engine and the checker cannot drift
    const got=d=>M.formTubes(S,S.parts[0],d).flatMap(tb=>{const R=M.tubeRings(tb.pts,tb.across,tb.fine);return [0,5,R.length-1].map(i=>[...R[i].c,...R[i].n,...R[i].w,R[i].a,R[i].b]);});
    t('form: engine = scene-check numbers (tubes, rings, growing from nothing)',Object.entries(WANT).every(([d,W])=>{const G=got(+d);return G.length===W.length&&G.every((r,i)=>r.every((v,j)=>Math.abs(v-W[i][j])<2e-5));}),JSON.stringify(got(24)[0]));
    const L={units:{mm_per_unit:1},camera:{fit_mm:5},days:[{day:10,stage:'CS09',size_mm:2},{day:20,stage:'CS12',size_mm:4,blend:true}],parts:[{kind:'loft',path:{kind:'straight',length_mm:1},outlines:[{id:'a',layer:'x',step:{'20':[0,0.4]},keys:{'10':[[0,0],[1,0],[0,1]],'20':[[0,0],[3,0],[0,1]]}},{id:'b',layer:'x',step:{'20':[0.5,1]},keys:{'10':[[0,0],[1,0],[0,1]],'20':[[0,0],[3,0],[0,1]]}},{id:'c',layer:'x',days:[15,20],keys:{'10':[[0,0],[1,0],[0,1]]}},{id:'d',layer:'x',step:{'20':[0.5,1]},keys:{'10':null,'20':[[0,0],[3,0],[0,1]]}}]}]},A=d=>Object.fromEntries(M.loftShapes(L,L.parts[0],d).map(o=>[o.id,o.pts[1][0]]));
    t('loft step: one outline is done before the next begins; days: absent outside them (engine = card rules)',A(14).a===3&&A(14).b===1&&A(14).c===undefined&&A(15).c===1&&A(20).b===3&&A(14).d===undefined&&loftPresent(L,'d',14)===false&&loftPresent(L,'d',18)===true&&loftPresent(L,'c',14)===false,JSON.stringify(A(14)));
    t('stamp: between keys, a blend claims no stage; the keys do',M.stampOf(L,15).stage===''&&M.stampOf(L,15).blend===true&&M.stampOf(L,20).stage==='CS12'&&M.stampOf(L,10).stage==='CS09');}
  if(SC.mod&&SC.mod.curvedShapes){const M=SC.mod,S={units:{mm_per_unit:0.1},camera:{fit_mm:3},days:[{day:20,params:{s_tail:-10,s_head:12,a:0,f0:4,f1:10,b:0,off_x:0,off_z:0}},{day:24,params:{s_tail:-14,s_head:18,a:120,f0:6,f1:14,b:90,off_x:1,off_z:-2}}],parts:[{kind:'loft',path:{kind:'curved',length_mm:0.2,bends:[{deg:'a',from:'f0',to:'f1'},{deg:'b',from:-9,to:-3}]},outlines:[{id:'band',layer:'x',band:true,anchor:0.25,keys:{'20':[[-8,1,0.2],[0,1,0.2],[11,1,0.2]],'24':[[-12,2,0.4],[0,2,0.4],[17,2,0.4]]}},{id:'plate',layer:'x',days:[21,24],keys:{'20':[[8,-1],[10,-1],[10,-3]],'24':[[13,-1],[16,-1],[16,-5]]}},{id:'sac',layer:'x',space:true,ride:{tail:[1,0,0],head:[0,0,0.5]},keys:{'20':[[-10,-1],[0,-8],[12,-1]],'24':[[-6,-9],[2,-14],[9,-12]]}},{id:'wall',layer:'x',space:true,ride:{turn:false,head:[0,1,1]},keys:{'20':[[0,-6],[12,-2],[12,0]],'24':[[0,-12],[8,-14],[9,-12]]}}]}]};   // V5d (D-157): the curved loft; WANT = tools/scene-check/curved.py on the same scene (its --selftest checks the same numbers)
    const WANT={band:[[-9.580015,-4.648105],[0.725187,0.650546],[13.119681,-7.44856],[12.749985,-8.011448],[0.642001,-0.017734],[-9.268999,-5.245421]],plate:[[9.736448,-4.581931],[10.138519,-7.111695],[6.803846,-7.578498]],sac:[[-8.310333,-6.558106],[1.367188,-12.101562],[11.06921,-8.908086]],wall:[[0.0,-10.101562],[11.402925,-11.864041],[12.086519,-9.864041]]},G=M.loftShapes(S,S.parts[0],22.5);
    t('curved loft: engine = scene-check numbers (path, band, days, ride, ride without turning)',G.map(o=>o.id).join()===Object.keys(WANT).join()&&G.every(o=>o.pts.length===WANT[o.id].length&&o.pts.every((q,i)=>Math.hypot(q[0]-WANT[o.id][i][0],q[1]-WANT[o.id][i][1])<1e-4)),JSON.stringify(G[0]&&G[0].pts[0]));
    const F=M.pathAt({bends:[{deg:'a',from:2,to:6}]},{s_tail:-8,s_head:10,a:90}),e=F(10),m=F(-8);
    t('curved path: 0° behind the bend, the full angle past it, bends toward ventral',Math.abs(m[0]+8)<1e-9&&Math.abs(m[2])<1e-9&&Math.abs(e[2]+Math.PI/2)<1e-9&&e[1]<-4,JSON.stringify(e));
    t('curved loft: an outline is absent outside its days, for the engine and the card rules',!M.loftShapes(S,S.parts[0],20.9).some(o=>o.id==='plate')&&loftPresent(S,'plate',20.9)===false&&loftPresent(S,'plate',21)===true);
    t('curved loft: carries no marked cell',M.traceAt({...S,parts:[...S.parts,{kind:'tracer',id:'t-x',path:[{day:20,x:0,y:1,in:'band'},{day:24,x:0,y:1,in:'band'}]}]},'t-x',22)===null);
    t('degrees from the cut face: a curved loft faces both sides',scOffCut(S,-90)===0&&scOffCut(S,90)===0&&scOffCut(S,0)===90);}
  if(SC.mod&&SC.mod.neuroPieces){const M=SC.mod,b={length_units:20,plate_w:2.9,head_w:1.6,plate_tail:0.12,fold:0.24,swell:0,front_tail:0.5,front_head:0.5,front_second:1,som_first:0.66,som_pitch:1,som_size:0.9,sheet_w:3.4,crest:0,gap_at:0.4,gap_len:0,pairs:0};   // V5c: neural + somites
    const S={units:{mm_per_unit:0.1},camera:{fit_mm:2},days:[{day:18,params:b},{day:20,params:{pairs:3}},{day:22,params:{length_units:30,plate_w:3.8,head_w:1.7,fold:0.42,plate_tail:0.06,front_tail:0.425,front_head:0.62,som_first:0.68,som_pitch:1.2,som_size:1.05,pairs:8}},{day:24,params:{length_units:37.5,front_tail:0.24,front_head:0.8,front_second:0.93,som_first:0.7,som_pitch:1.15,pairs:15,swell:0.5}},{day:28,params:{length_units:50,plate_w:5.6,front_tail:0,front_head:0.88,front_second:0.88,som_first:0.72,pairs:27,swell:1,crest:0.3}},{day:30,params:{length_units:55,plate_w:6,som_pitch:1.1,pairs:34,crest:1}}],
      parts:[{kind:'neural',layers:{neural:'n',crest:'c'},thick:0.5,zone:2.6,crest_lag:6},{kind:'somites',layers:{somites:'s',sclerotome:'k'},gap:0.5,start_day:19}]};
    t('pairs: 0 until day 19, whole at the keys, never fall',M.pairCount(S,18.9)===0&&M.pairCount(S,20)===3&&M.pairCount(S,30)===34&&Array.from({length:49},(_,i)=>M.pairCount(S,18+i/4)).every((v,i,A)=>!i||v>=A[i-1]-1e-9));
    const open=(d,s)=>!M.neuroState(S,d).closed(s);
    t('second site: only from 14 pairs, backwards only',[22,23,23.3].every(d=>open(d,0.97))&&!open(24,0.95)&&open(24,0.9)&&!open(28,0.9));
    t('one gap: gap_at + gap_len open a closed tube, both sides stay shut',(()=>{const G=JSON.parse(JSON.stringify(S));G.days[4].params.gap_len=0.1;const q=M.neuroState(G,28);return !q.closed(0.4)&&q.closed(0.3)&&q.closed(0.5)&&q.close(0.4)<0.9;})());
    let least=9;for(const d of [20,21.5,22,22.75,24,26,28,30]){const q=M.neuroState(S,d);for(let i=1;i<=Math.ceil(q.pairs);i++){const o=M.somiteAt(q,i),y=Math.min(...o.pts.map(p=>p[0]));if(o.sec.f<0.3)continue;for(let k=-4;k<=4;k++){const c=M.neuralSection(q,q.sOf(o.x+k/4*o.hx));if(c)least=Math.min(least,y-c.ext);}}}
    t('somites never touch the tube: a clear gap along every drawn block',least>=0.3,least.toFixed(2));
    t('crest: none before the tube is closed there, none in the head',M.crestCells(M.neuroState(S,24)).length===0&&(()=>{const q=M.neuroState(S,30),C=M.crestCells(q);return C.length>20&&C.every(c=>q.closed(q.sOf(c[0]))&&c[0]<q.pairX(7));})());
    let far=0;for(let d=18;d<30;d+=0.1){const A=[d,d+0.002].map(x=>{const q=M.neuroState(S,x);return [0.1,0.3,0.5,0.7,0.9,0.94].map(s=>M.surfaceSection(q,s).line);});A[0].forEach((l,i)=>l.forEach((p,j)=>{far=Math.max(far,Math.hypot(p[0]-A[1][i][j][0],p[1]-A[1][i][j][1]));}));}   // two moments 3 minutes apart: a moving sheet is fine, a jump is not
    t('surface ectoderm: never jumps between days',far<0.15,far.toFixed(2));
    t('pair cut: mesoderm at the face every day, never both a block and the band',(()=>{for(let d=19.05;d<=30;d+=0.05){const q=M.neuroState(S,d),x0=q.pairX(9),r=M.neuroPieces(S,{...S.parts[1]},d,{x0,x1:x0+2.5}),a=r.anchors,k=['paraxial-cut','somite-cut','dermomyotome'].filter(n=>a[n]).length;if(k!==1)return false;}return true;})());
    {const T={...S,parts:[...S.parts,{kind:'tracer',id:'t-c',pair:9,path:[{day:28,x:0.3,y:1,in:'tube-roof'},{day:29,x:0.3,y:1,in:'beside-tube'},{day:30,x:0.3,y:1,in:'somite-front'}]},{kind:'tracer',id:'t-r',pair:9,path:[{day:28,x:0.3,y:-1,in:'beside-tube'},{day:30,x:0.3,y:-1,in:'somite-front'}]}]};   // V5c part 2: the marked crest cell
     const P=[28,29,30].map(d=>M.traceAt(T,'t-c',d)),q=[28,29,30].map(d=>{const n=M.neuroState(T,d),o=M.somiteAt(n,9);return {o,c:M.neuralSection(n,n.sOf(o.x))};});
     t('traceAt in a neural scene: tube roof → gap beside the tube → front half of the somite',P[0].y===0&&P[0].z<q[0].c.top&&P[0].z>q[0].c.top-q[0].c.t&&P[1].y>q[1].c.ext&&P[1].y<q[1].o.y-q[1].o.ry&&P[2].y>q[2].o.y-q[2].o.ry&&P[2].y<q[2].o.y&&P.every((p,i)=>p.x>q[i].o.x&&p.x<q[i].o.x+q[i].o.hx)&&P[2].end==='somite-front',JSON.stringify(P.map(p=>[p.y,p.z])));
     t('traceAt in a neural scene: y < 0 = right side; no cell before its pair',M.traceAt(T,'t-r',30).y<0&&M.traceNeuroPos(T,{pair:9},{in:'tube-roof',x:0,y:1},20)===null);}
    const c9=(d)=>{const q=M.neuroState(S,d);return q.closed(q.sOf(q.pairX(9)));};t('level of pair 9: open at day 22, closed at days 24 and 28',!c9(22)&&c9(24)&&c9(28));
    t('neural anchors: engine names are all listed for cards',(()=>{const L=sceneAnchors({parts:S.parts.map(p=>({...p,layers:{neural:1,surface:1,notochord:1,endoderm:1,crest:1,somites:1,sclerotome:1}}))});return [20,22,24,30].every(d=>S.parts.every(p=>[null,{x0:M.neuroState(S,d).pairX(9),x1:1e9}].every(cut=>Object.keys(M.neuroPieces(S,{...p,layers:{neural:1,surface:1,notochord:1,endoderm:1,crest:1,somites:1,sclerotome:1}},d,cut).anchors).every(k=>L.has(k)))));})());}
  if(SC.mod&&SC.mod.illustrative){const D=(a,b)=>({camera:{fit_mm:1},days:[{day:112,size_mm:1,drawn:a},{day:266,size_mm:2,drawn:b}]}),T={mm:160,cite:'E08.04',mark:'✔'},I=SC.mod.illustrative;   // V5b part 2 (Q9)
    t('scale bar: a number only where the drawn size is cited (on the key; between keys only if both are)',I(D('illustrative',T),112)&&I(D('illustrative',T),200)&&!I(D('illustrative',T),266)&&!I(D(T,T),200)&&!I(D(undefined,undefined),200));}
  {const K=[21,28,35,266].map(day=>({day})),C=CONFIG.viewer,s=7*C.secPerDay;   // V5e: Play never spends more than stepMaxSec between two key days
   t('Play: 2.5 s a day, capped per step',Math.abs(scPlayAt(K,21,C.secPerDay)-(21+(7*C.secPerDay>C.stepMaxSec?7/C.stepMaxSec*C.secPerDay:1)))<1e-6&&scPlayAt(K,35,C.stepMaxSec)===266&&scPlayAt(K,21,3*C.stepMaxSec+1)===266&&Math.abs(scPlayAt([{day:18},{day:20}],18,C.secPerDay)-19)<1e-6,s);}
  {const L=k=>({kind:'loft',path:{kind:k}}),D=[{drawn:'illustrative'}];   // V5e (G-A11y): the spoken text says which way the slice runs
   t('slice text: along the midline, across the body, none',scSliceSay({parts:[L('curved')],days:[{}]}).startsWith(STR.vw.midSlice)&&scSliceSay({parts:[L('straight')],days:D}).startsWith(STR.vw.crossSlice)&&scSliceSay({parts:[L('straight')],days:[{}]})===''&&scSliceSay({parts:[{kind:'form'}],days:[{}]})==='');}
  t('growth strip: view text names front, side and back of the body',/from the back;/.test(STR.vw.viewBody(8,180,{up:'Head end'}))&&/from its left side;/.test(STR.vw.viewBody(8,82,{up:'Head end'}))&&/right side/.test(STR.vw.viewBody(8,-90,{up:'Head end'}))&&/from the front;/.test(STR.vw.viewBody(8,-14,{up:'Head end'}))&&/head end at the top/.test(STR.vw.viewBody(8,0,{up:'Head end'})));
  t('organ scenes: view text names the scene\'s own ends, never the embryo axes',/fetal side at the top/.test(STR.vw.viewTextO(12,{up:'Fetal side',down:'Maternal side'}))&&/onto the maternal side/.test(STR.vw.viewTextO(-80,{up:'Fetal side',down:'Maternal side'}))&&!/dorsal|head/.test(STR.vw.viewTextO(12,null))&&/from the side/.test(STR.vw.viewTextO(0,null,90))&&/from behind/.test(STR.vw.viewTextO(0,null,180)));
  t('degrees from the cut face: sac −90°, loft either end',scOffCut({parts:[{kind:'sac'}]},-90)===0&&scOffCut({parts:[{kind:'sac'}]},90)===180&&scOffCut({parts:[{kind:'loft'}]},180)===0&&scOffCut({parts:[{kind:'loft'}]},-90)===90);
  t('swatches: shade + pattern classes',scShade({shade:'dark',pattern:'speck'})===' sh-dark pt-speck'&&scShade({})==='');
  if(typeof lsTests==='function')lsTests(t);   // L2 lessons, Today plans, Mixed review (20-lessons.js)
  if(typeof srcTests==='function')srcTests(t);   // SR1 sources + Resources (21-sources.js)
  // L3 player (D-107, D-127): a small play file — 3 ideas, a primer, one spatial Check; the fake clock steps frames like a video
  { const PF={episode:'S1E01',cut:'lesson',version:'01',duration:60,ideas:[{id:'S1E01.L.i01',start:0,pause_at:19.3,title:'A'},{id:'S1E01.L.i02',start:19.6,pause_at:39.7,title:'B',check_by:'E05.01.02'},{id:'S1E01.L.i03',start:40,pause_at:null,title:'C'}],
      primer:{start:3,end:9,parts:[{term:'germ layers',card:'E05.01.01'},{term:'notochord',card:'E05.02.01'}]},checks:[{line:'L31',kind:'spatial',at:47.3,options:['a','b'],answer:1,region:{box:[0.4,0.4,0.6,0.6]}}],cards:{core:['E05.01.01'],support:['E05.02.01']}};
    const keepS=JSON.stringify(state.settings),keepC=state.cards,keepP=state.player;
    try{state.settings.pace='';
      const fps=CONFIG.player.fps,st=plStops(PF,'ideas');let worst=0,okAll=true;
      for(const dt of [1/60,1/30,1/24,0.04]){const m=new PlFake(60);let from=0,hits=[];m.currentTime=0;   // pause lands within 1 frame of pause_at, at any frame rate up to 25 fps
        for(let i=0;i<5000&&m.currentTime<60;i++){m.step(dt);const h=plHit(st,from,m.currentTime,fps);if(h){worst=Math.max(worst,m.currentTime-h.at);if(m.currentTime-h.at>Math.max(dt,1/fps)+1e-9||m.currentTime<h.at-0.5/fps-1e-9)okAll=false;hits.push(h.id);from=h.at;m.currentTime=h.at;}}
        if(hits.join()!=='S1E01.L.i01,S1E01.L.i02,L31')okAll=false;}
      t('player: Study pace pauses at every break + Check, within 1 frame (fake clock)',okAll,'worst Δ '+worst.toFixed(3)+' s');
      t('player: the stop after Next is not hit again (from = pause_at)',plHit(st,19.3,19.31,fps)===null&&plHit(st,19.3,39.7,fps).id==='S1E01.L.i02');
      t('player: a seek back re-arms the stops after it',plHit(st,10-0.002,19.3,fps).id==='S1E01.L.i01');
      t('player: Watch never pauses; a Short never pauses',plStops(PF,'watch').length===0&&plPace({...PF,cut:'short'})==='watch'&&plStops({...PF,cut:'short'},plPace({...PF,cut:'short'})).length===0);
      t('player: Study pace is the Lesson default, Watch the Short default; spec 1 (no ideas) → Watch (C1)',plPace(PF)==='ideas'&&plPace({...PF,ideas:[]})==='watch'&&CONFIG.player.pace.short==='watch');
      state.settings.pace='watch';t('player: the pace setting wins over the default',plPace(PF)==='watch');state.settings.pace='';
      t('player: resume at the start of the saved idea; a new version resumes at the same idea id',plResumeT(PF,{idea:'S1E01.L.i02',t:33,v:'01'})===19.6&&plResumeT({...PF,version:'02'},{idea:'S1E01.L.i02',t:33,v:'01'})===19.6&&plResumeT(PF,null)===0&&plResumeT({...PF,version:'02'},{t:33,v:'01'})===0);
      state.cards={'E05.01.01':{read:1,und:2}};t('player: Skip offer only when every primer card is Understood (B4)',!plCanSkip(PF));
      state.cards={'E05.01.01':{read:1,und:2},'E05.02.01':{read:1,und:3}};t('player: … and offered once they all are',plCanSkip(PF)&&!plCanSkip({...PF,primer:null}));
      state.cards={'E05.01.01':{und:2}};t('player: Ready to watch = weighted share Understood, core ×2 (B5)',plReady(PF)===67&&plReady({...PF,cards:{}})===null);
      state.player={};const o=plSaveCheck('S1E01','L31',0,false),o2=plSaveCheck('S1E01','L31',1,true);t('player: in-video Check saved for stats only (B4)',o2.n===2&&o2.ok===1&&o2.last===1&&!state.cards['E05.02.01']);
      const f=stFill({settings:{theme:'dark'},player:{S1E01:{idea:'x',checks:null}}});t('player: state back-fill (A1) — player{}, pace, captions, checks{}',f.player.S1E01.idea==='x'&&typeof f.player.S1E01.checks==='object'&&f.player.S1E01.checks&&f.settings.pace===''&&f.settings.cc===true&&typeof stFill({}).player==='object');
      const mg=stMerge({player:{S1E01:{...plNewEp(),idea:'a',tt:1,checks:{L31:{n:3,ok:1}}}}},{player:{S1E01:{...plNewEp(),idea:'b',tt:2,checks:{L31:{n:1,ok:1}}}}});t('player: merge keeps the newer copy and the larger Check count',mg.player.S1E01.idea==='b'&&mg.player.S1E01.checks.L31.n===3);
      {const hid=['plPanel','plStage','plNext','plWhy'].map(i=>document.getElementById(i)).filter(Boolean);hid.forEach(e=>{e.dataset.tid=e.id;e.id='';});const box=document.createElement('div');box.innerHTML='<div id="plStage"><section id="plPanel" class="hidden"></section></div>';box.style.display='none';document.body.appendChild(box);   // G-A11y r2: answering a Check fills the why and locks the chips
       const keep={open:PL.open,play:PL.play,ep:PL.ep,stopAt:PL.stopAt},c={line:'L31',kind:'mcq',prompt:'P',panel:'P?',options:['A','B'],answer:1,why:'W.',cite:'E05.01',card:'E05.01.03'};
       Object.assign(PL,{play:{episode:'S1E01T',ideas:[],question:'Q'},ep:'S1E01T'});state.player={};plPanel({kind:'check',c,at:1});plAnswer(1,'test');plAnswer(0,'test');
       const ch=[...box.querySelectorAll('[data-pl=ans]')];t('player: answering a Check fills the why, locks the chips, marks yours + the right one (once)',/W\./.test((box.querySelector('#plWhy')||{}).textContent||'')&&ch.every(b=>b.getAttribute('aria-disabled')==='true')&&/your answer/.test(ch[1].textContent)&&/right answer/.test(ch[1].textContent)&&plSv('S1E01T').checks.L31.n===1,box.innerHTML.slice(0,200));
       box.remove();hid.forEach(e=>{e.id=e.dataset.tid;delete e.dataset.tid;});Object.assign(PL,keep);delete state.player.S1E01T;}
      {const box=[0.3,0.4,0.7,0.5],c={answer:1,region:{box}},cl={answer:1,region:{box,layers:[{option:0,box:[0.3,0.3,0.7,0.4]},{option:1,box},{option:2,box:[0.3,0.5,0.7,0.6]}]}};   // L3F: the General's tap Check scores the layer you tapped
       t('player: a tap picks the layer under it; off every layer is not an answer; one box = right or a miss',plTapOpt(cl,0.5,0.45)===1&&plTapOpt(cl,0.5,0.35)===0&&plTapOpt(cl,0.5,0.55)===2&&plTapOpt(cl,0.5,0.9)===null&&plTapOpt(cl,0.1,0.45)===null&&plTapOpt(c,0.5,0.45)===1&&plTapOpt(c,0.5,0.9)===-1);}
      {const keep=PL.shown,p={episode:'S1E01',cut:'lesson',ideas:[],labels:[],lines:[{id:'Q',start:1,end:2,text:'Ask?'},{id:'A',start:5,end:6,text:'The answer.'}],checks:[{line:'Q',reveal_at:5}]};   // L3F: no answers in the transcript before the try
       PL.shown=new Set();const a=plTranscript(p);PL.shown=new Set(['Q']);const b=plTranscript(p);PL.shown=keep;t('player: the transcript hides a Check’s answer line until it is tried',/Ask\?/.test(a)&&!/The answer\./.test(a)&&a.includes(esc(STR.player.trHidden))&&/The answer\./.test(b),a);}
      const mg2=stMerge({player:{S1E01:{...plNewEp(),tt:1,checks:{L32:{n:2}},replays:{i1:4},reach:{i1:2}}}},{player:{S1E01:{...plNewEp(),tt:2,checks:{L31:{n:1}},replays:{i1:1,i2:1}}}});
      t('player: merge keeps keys from the older copy too (G-Eng)',mg2.player.S1E01.checks.L32.n===2&&mg2.player.S1E01.checks.L31.n===1&&mg2.player.S1E01.replays.i1===4&&mg2.player.S1E01.replays.i2===1&&mg2.player.S1E01.reach.i1===2,JSON.stringify(mg2.player.S1E01));
      ['ep=S1E01','ep=S1E01&cut=lesson','ep=S1E01&cut=general&idea=S1E01.G.i02','ep=S1E01&cut=lesson&idea=i03&t=95'].forEach(h=>t('route '+h,hashOf(parseHash('#'+h))===h,hashOf(parseHash('#'+h))));
      t('player: bad episode → Lessons; bad cut / idea / t dropped; Up → Lessons',parseHash('#ep=x').name==='lessons'&&hashOf(parseHash('#ep=S1E01&cut=nope&idea=<b>&t=-3'))==='ep=S1E01'&&JSON.stringify(upOf(parseHash('#ep=S1E01')))==='{"name":"lessons"}');
      t('player: words for every cut, pace and panel line',CONFIG.player.cuts.every(c=>STR.player.cuts[c])&&['ideas','watch'].every(k=>STR.player.pace[k]&&STR.player.paceHint[k])&&STR.player.done(3,8)==='Idea 3 of 8 done'&&STR.player.next&&STR.player.replay&&STR.player.checkY);
    }finally{state.settings=JSON.parse(keepS);state.cards=keepC;state.player=keepP;} }
  // WEN: Watch entry — buttons follow the play index, never a list in code
  { const keepW=PL.watch,E=STR.player.entry,box=document.createElement('div'),links=()=>[...box.querySelectorAll('a')].map(a=>a.getAttribute('href')+'|'+a.textContent.trim());
    try{PL.watch=[{ep:'S1E01',title:'G <b>',ch:'E05',cuts:plCuts({cuts:{short:{}}})}];box.innerHTML=plEntryHost('today');
      t('watch entry: one published cut = one button on Today',links().join()==='#ep=S1E01&cut=short|Short ▶'&&!box.querySelector('.hidden')&&!box.querySelector('b b'),links().join());
      box.innerHTML=plEntryHost('learn','E05')+plEntryHost('learn','E06');t('watch entry: the row only in the episode’s chapter on Learn',links().length===1&&box.children[1].classList.contains('hidden')&&/S1E01 · Watch ▶/.test(box.textContent));
      PL.watch[0].cuts=plCuts({cuts:{short:{},lesson:{},general:{},nope:{}}});box.innerHTML=plEntryHost('today');
      t('watch entry: a new cut in the play index adds its button; an unknown cut adds none',links().join()==='#ep=S1E01&cut=lesson|Lesson ▶,#ep=S1E01&cut=general|General ▶,#ep=S1E01&cut=short|Short ▶',links().join());
      t('watch entry: each button’s name starts with its label and says the episode',[...box.querySelectorAll('a')].every(a=>/^(Lesson|General|Short): watch S1E01/.test(a.getAttribute('aria-label'))));
      PL.watch=[];box.innerHTML=plEntryHost('today')+plEntryHost('learn','E05');t('watch entry: nothing published = nothing shown',box.querySelectorAll('.hidden').length===2&&!links().length);
      t('watch entry: words for every cut, a chapter for every episode',CONFIG.player.cuts.every(c=>E.cuts[c])&&CONFIG.player.eps.every(e=>CONFIG.learn.groups.includes(CONFIG.player.chapter[e])));
    }finally{PL.watch=keepW;} }
  t('watch it: CONFIG.player.teachesPart names an idea of a published episode and cards (S1E05L)',Object.entries(CONFIG.player.teachesPart).every(([i,c])=>CONFIG.player.eps.includes(i.split('.')[0])&&[].concat(c).length>0&&[].concat(c).every(plCardId)));
  t('watch it: CONFIG.player.teaches names an idea of a published episode and a card, a list of cards, or null (no link)',Object.entries(CONFIG.player.teaches).every(([i,c])=>CONFIG.player.eps.includes(i.split('.')[0])&&(c===null||[].concat(c).length>0&&[].concat(c).every(plCardId))));
  // S1E03L (D-153): Up next in release order, the end card, the best Watch it link
  { const keepW=PL.watch,keepM=PL.cardMap,keepS=JSON.stringify(state.settings),box=document.createElement('div'),A={ep:'S1E01',title:'Gastrulation',cuts:['lesson','general','short']},B={ep:'S1E03',title:'Noto <b>',cuts:['general','short']},Z={ep:'S1E05',title:'Later',cuts:['short']};
    const end=(p,L,bad)=>{const r=plEndHtml({cards:{core:['E05.02.01']},...p},L,bad);box.innerHTML=r.html;return [...box.querySelectorAll('a')].map(a=>a.getAttribute('href')).join();};
    try{const O=CONFIG.player.order;t('up next: release order (01 → 03 → 05 → 02 → 04 → 06, then 07 to 19 by number), every episode in it once',O.join()===['01','03','05','02','04','06','07','08','09',...Array.from({length:10},(_,i)=>String(i+10))].map(n=>'S1E'+n).join()&&CONFIG.player.eps.every(e=>O.filter(x=>x===e).length===1));
      t('up next: the next published episode; an unpublished one is skipped; none after the newest',plNextEp('S1E01',[A,B]).ep==='S1E03'&&plNextEp('S1E01',[A,Z]).ep==='S1E05'&&plNextEp('S1E03',[A,B])===null&&plNextEp('S1E99',[A,B])===null);
      {const W=CONFIG.player.eps.map(ep=>({ep,title:ep,cuts:['general']})),seen=[];for(let e=O[0];e&&seen.length<=W.length;e=(plNextEp(e,W)||{}).ep)seen.push(e);t('up next: from the first episode you reach every published one, once each',seen.slice().sort().join()===CONFIG.player.eps.slice().sort().join(),seen.join());}
      {const W=['S1E13','S1E08','S1E11'].map(ep=>({ep,title:ep,cuts:['general','short']}));t('up next: 03 → 05 → 08 while S1E02, 04, 06 and 07 are not out (S1E05L)',(W=>plNextEp('S1E03',W).ep==='S1E05'&&plNextEp('S1E05',W).ep==='S1E08')(['S1E08','S1E05','S1E03'].map(ep=>({ep,title:ep,cuts:['general']}))));
        t('about this video: paragraphs escaped; nothing drawn without them',plAboutHtml({episode:'S1E05'})===''&&plAboutHtml({episode:'S1E05',about:[]})===''&&/&lt;b&gt;/.test(plAboutHtml({episode:'S1E05',about:['<b>x']}))&&(plAboutHtml({episode:'S1E05',about:['a','b']}).match(/<p /g)||[]).length===2);
        t('up next: 08 → 11 → 13 while the episodes between them are not out (S1E11L, S1E13L)',plNextEp('S1E08',W).ep==='S1E11'&&plNextEp('S1E11',W).ep==='S1E13'&&plNextEp('S1E13',W)===null);}
      state.settings.level='mbbs';t('up next: same cut if it has one, else your Level’s, else the General',plCutFor(B.cuts,'short')==='short'&&plCutFor(A.cuts,'nope')==='lesson'&&plCutFor(B.cuts,'lesson')==='general'&&plCutFor(Z.cuts,'general')==='short');
      t('end card: a long cut → Up next + its core card; titles escaped',end({episode:'S1E01',cut:'general'},[A,B])==='#ep=S1E03&cut=general,#card=E05.02.01'&&/Up next: Noto <b>/.test(box.querySelector('h2').textContent)&&!box.querySelector('b'),box.innerHTML.slice(0,200));
      t('end card: a Short → the full episode first, then Up next',end({episode:'S1E01',cut:'short',cards:{}},[A,B])==='#ep=S1E01&cut=lesson,#ep=S1E03&cut=short');
      t('end card: the newest episode says so; after a failed load it makes no claim',end({episode:'S1E03',cut:'general'},[A,B])==='#card=E05.02.01'&&box.querySelector('h2').textContent===STR.player.end.last&&(end({episode:'S1E03',cut:'general'},[],true),box.querySelector('h2').textContent!==STR.player.end.last));
      const o=(cut,idea,tier,core)=>({ep:'E',cut,idea,tier,core}),w=L=>{PL.cardMap={x:L};return plWatchFor('x').idea;};
      t('watch it: the card’s own episode, then your cut, then teaching idea → parts intro → recap; first of the best',w([o('lesson','sup',0,false),o('general','own',0,true),o('general','own2',0,true)])==='own'&&w([o('general','g',0,true),o('lesson','recap',2,true),o('lesson','parts',1,true)])==='parts'&&w([o('lesson','parts',1,true),o('lesson','teach',0,true)])==='teach');
      {const keep={...PL},hid=['pl','plEnd','plCtl','plStage','plPlay','plLive'].map(i=>document.getElementById(i)).filter(Boolean),rt=ROUTE.name;hid.forEach(e=>{e.dataset.tid=e.id;e.id='';});   // the draw step and its guards; the whole flow (real ended event, full screen, scroll) is player_flows in tools/layout-check/check.py
       const d=document.createElement('div');d.id='pl';d.innerHTML='<div id="plStage"></div><div id="plCtl"><button id="plPlay"></button></div><section id="plEnd" class="hidden"></section><p id="plLive"></p>';document.body.appendChild(d);const x=d.querySelector('#plEnd'),shown=()=>!x.classList.contains('hidden');
       try{ROUTE.name='ep';const pf={episode:'S1E01',cut:'general',duration:10,ideas:[],lines:[],checks:[],cards:{core:['E05.01.01']}};Object.assign(PL,{play:pf,ep:'S1E01',el:d,media:null,watch:[A,B],watchBad:false,watchP:Promise.resolve()});
        plEndDraw(pf);const q=PL.atEnd=true;plEndDraw(pf);const a=shown();plEnd(false);const b=shown();plEndDraw(pf);const c=shown();PL.atEnd=true;plEndDraw({...pf});t('end card: shows at the end, hides after it, never draws late or for another video',q&&a&&!b&&!c&&!shown(),[a,b,c].join());
       }finally{d.remove();hid.forEach(e=>{e.id=e.dataset.tid;delete e.dataset.tid;});ROUTE.name=rt;Object.keys(PL).forEach(k=>{PL[k]=keep[k];});}}
      t('route: &at=end is testing only',FLAGS.test?hashOf(parseHash('#ep=S1E03&cut=short&at=end'))==='ep=S1E03&cut=short&at=end':true);
    }finally{PL.watch=keepW;PL.cardMap=keepM;state.settings=JSON.parse(keepS);} }
  { const P=(...c)=>({primer:{start:10.3,parts:c.map(card=>({card}))}});t('watch it: a card that is every one of the parts opens at the parts; one part of several, or no parts, does not',plAllParts(P('a','a','a'),'a')&&!plAllParts(P('a','b'),'a')&&!plAllParts(P(),'a')&&!plAllParts({primer:null},'a')); }
  // SFB: each version keeps its own place; a "Meet the parts" link starts at the parts; names, never ids; the debug strip has its own room
  { const L={episode:'S1E01',cut:'lesson',version:'01',duration:60,ideas:[{id:'S1E01.L.i01',start:0},{id:'S1E01.L.i02',start:20}]},G={...L,cut:'general',ideas:[{id:'S1E01.G.i01',start:0}]};
    const sv={...plNewEp(),cut:'general',idea:'S1E01.G.i01',at:{lesson:{idea:'S1E01.L.i02',t:25,v:'01'},general:{idea:'S1E01.G.i01',t:3,v:'01'}}};
    t('player: each version resumes at its own idea',plResumeT(L,plPlace(L,sv,'general'))===20&&plResumeT(G,plPlace(G,sv,'general'))===0);
    const old={...plNewEp(),cut:'lesson',idea:'S1E01.L.i02',t:25,v:'01',at:undefined};
    t('player: a place saved before v63 still counts, for its own version only',plResumeT(L,plPlace(L,old,'lesson'))===20&&plPlace(G,old,'lesson')===null&&plPlace(G,{...old,cut:'general'},'general')===null&&plPlace(L,undefined,'')===null);
    const o1={cut:'general',idea:'S1E01.L.i02',t:99,v:'01'};plOldPlace(o1,'general');const o2={cut:'lesson',idea:'S1E01.L.i02',t:25,v:'01'};plOldPlace(o2,'lesson');
    t('player: an old place is filed under its own version',o1.at.lesson.idea==='S1E01.L.i02'&&!o1.at.general&&plResumeT(G,plPlace(G,{...plNewEp(),...o1},'general'))===0&&plResumeT(L,plPlace(L,o1,'general'))===20&&o2.at.lesson.t===25);
    const a=stMerge({player:{S1E01:{...plNewEp(),tt:1,at:{lesson:{idea:'l1'},general:{idea:'g1'}}}}},{player:{S1E01:{...plNewEp(),tt:2,at:{general:{idea:'g2'}}}}}).player.S1E01.at;
    t('player: merging two saves keeps every version’s place, the newer one first',a.lesson.idea==='l1'&&a.general.idea==='g2');
    const a2=stMerge({player:{S1E01:{...plNewEp(),tt:5,at:{lesson:{idea:'late',tt:5},general:{idea:'g',tt:1}}}}},{player:{S1E01:{...plNewEp(),tt:9,at:{lesson:{idea:'early',tt:2},general:{idea:'g9',tt:9}}}}}).player.S1E01.at;
    t('player: … per version, the copy that saved it last',a2.lesson.idea==='late'&&a2.general.idea==='g9');
    t('watch it: a parts link carries its second, an idea link none',plWatchHash({ep:'S1E01',cut:'general',idea:'S1E01.G.i01',t:16.4})==='ep=S1E01&cut=general&idea=S1E01.G.i01&t=16.4'&&plWatchHash({ep:'S1E01',cut:'lesson',idea:'S1E01.L.i02',t:null})==='ep=S1E01&cut=lesson&idea=S1E01.L.i02'&&hashOf(parseHash('#ep=S1E01&cut=general&idea=S1E01.G.i01&t=16.4'))==='ep=S1E01&cut=general&idea=S1E01.G.i01&t=16.4');
    const kn=PL.names,kw=PL.watch,kp=PL.play;try{PL.names={S1E01:'Gastrulation'};PL.watch=null;PL.play=null;t('player: the episode’s name, never its id',plName('S1E01')==='Gastrulation'&&plName('S1E99')===''&&!/S\dE\d/.test(plEndHtml({episode:'S1E99',cut:'general',cards:{}},[],false).html.replace(/<button[^>]*class="edit[\s\S]*?<\/button>/g,'')));}finally{PL.names=kn;PL.watch=kw;PL.play=kp;}
    const V=CONFIG.viewer;t('frames: every still keeps one shape; magnified ones are drawn finer',[V.still,V.zoomStill,V.zoomBig].every(x=>x.w/x.h===1.5)&&V.still.w<V.zoomStill.w&&V.zoomStill.w<V.zoomBig.w&&V.zoomSteps[0]===1); }
  // CB1 chapter boards: addresses, who may open one, practice only, the drawing, one switch at a time
  { const L=CONFIG.boards.live,T=FLAGS.test,ex=h=>hashOf(parseHash('#'+h));
    try{FLAGS.test=true;['board=E06','board=E06&stop=5','board=E06&stop=7&mode=test'].forEach(h=>t('route '+h,ex(h)===h,ex(h)));
      t('board: bad stop / mode dropped; no such board → the chapter; bad chapter → the map',ex('board=E06&stop=-1&mode=x')==='board=E06'&&ex('board=E05')==='map=E05'&&ex('board=<b>')==='map');
      t('board: Up → its chapter, Map lit',JSON.stringify(upOf(parseHash('#board=E06&stop=5')))==='{"name":"map","ch":"E06"}'&&navOf(parseHash('#board=E06'))==='map');
      FLAGS.test=false;CONFIG.boards.live=[];t('board: a learner gets the chapter page until the board is live (C1)',ex('board=E06&stop=5')==='map=E06');CONFIG.boards.live=['E06'];t('board: live = opens for a learner',ex('board=E06')==='board=E06');
    }finally{FLAGS.test=T;CONFIG.boards.live=L;}
    t('board: Learn and Test me words exist',['swState','rightPic','crumb'].every(k=>typeof STR.bd[k]==='function')&&STR.bd.hiddenAt.head&&STR.bd.hiddenAt.tail);
    const e=(a,b)=>bdBack(28,75,1.35,[a,b]).open.map(x=>x.at).join();
    t('board: the drawing opens only the end outside the closed stretch',e(.03,.97)===''&&e(.24,.97)==='head'&&e(.03,.86)==='tail'&&e(.2,.52)==='head,tail');
    t('board: the text alternative follows the drawing',/closed from end to end/.test(bdAlt(28,[.03,.97]))&&/open at the head/.test(bdAlt(28,[.24,.97]))&&/open at the tail/.test(bdAlt(28,[.03,.76]))&&/both ends/.test(bdAlt(23,[.2,.52])));
    t('board: no bad numbers in the drawing',[18,23,28].every(d=>!/NaN|undefined|Infinity/.test(JSON.stringify(bdBack(d,75,1.35,[.2,.5])))));
    t('board: --paper set',/^#[0-9A-F]{6}$/i.test(getComputedStyle(document.documentElement).getPropertyValue('--paper').trim())); }
  // LAT (RULES C13 "Look and act together"): Try it fills its panel round the corner notes; the shares add up
  { const q=(w,h)=>[{x:200-w/2,y:150-h/2},{x:200+w/2,y:150-h/2},{x:200+w/2,y:150+h/2},{x:200-w/2,y:150+h/2}],F=CONFIG.viewer.fill,f=(P,B)=>fillZoom(P,B,400,300,1,0),K=CONFIG.look;
    const a=f(q(100,50),[]);t('look: a small model grows to the set share of the panel',a&&Math.abs(a.zoom-F.w*4)<1e-6&&Math.abs(a.shift)<1e-6,JSON.stringify(a));
    const n={l:0,t:0,r:160,b:120},b=f(q(100,50),[n]);t('look: it stops short of a corner note, or moves clear of it',b&&b.zoom>1&&(200-50*b.zoom>=n.r||(0.5+b.shift)*300-25*b.zoom>=n.b),JSON.stringify(b));
    t('look: a model that already fills the panel stays',f(q(360,200),[])===null);
    const o=f(q(420,100),[]);t('look: one wider than the panel comes back inside it',o&&420*o.zoom<=400*CONFIG.viewer.fit.maxW+1,JSON.stringify(o));
    t('look: picture + answers leave each other room on one column',K.pin+K.answers<1&&K.pinDone>=K.pin&&K.minStage>=120&&K.sheet<=.5&&K.sheetMax<=.65&&K.sheetClose<K.sheet&&K.pairs.every(p=>p.min>=.5));
    const g=lookArea();t('look: the free screen lies between header and bar',g.top>=0&&g.bot<=innerHeight&&g.bot>g.top); }
  /* FVC: the chips of each mode, and that a Check's chips never give its answer away */
  if(typeof scChips==='function'){const S={layers:[{id:'a',label:'Neural folds (day 21)',group:'tissue'},{id:'b',label:'Gut tube'},{id:'p',label:'Path',drill:1}],labels:[{layer:'a',text:'x'},{at:'q',layer:'b',text:'y'},{at:'r',layer:'b',text:'z'}]},ids=x=>x.map(c=>c.id).join();
    t('dock: Explore has every layer but the drill helpers',ids(scChips(S,null)).split(',').sort().join()==='a,b');
    t('dock: a path question has no chips',scChips(S,{type:'trace'}).length===0);
    const D=scChips(S,{type:'day',home:{layersOn:{a:true,b:true}}}).find(c=>c.id==='a');t('dock: a day question never names a day',!D||!/day/i.test(D.text),JSON.stringify(D));
    const n=scChips(S,{type:'label',pins:[{at:'a',n:1},{at:'q',n:2}]});t('dock: a pin question shows numbers, not names',n.length===2&&n.every(c=>c.pin&&!/neural|gut/i.test(c.text)),JSON.stringify(n));
    t('dock: two pins on one layer = no chips (it would tell which belong together)',scChips(S,{type:'label',pins:[{at:'q',n:1},{at:'r',n:2}]}).length===0);
    t('dock: names come once it is answered',scChips(S,{type:'label',pins:[{at:'a',n:1}],labels:['x']}).every(c=>c.text==='Neural folds (day 21)'));}
  // GAN: a whole 3D view in an address (day, angle, cut with its thickness, layers)
  { const full='scene=sc-X&day=20&az=-90&el=86&cut=x,0,0.02&hide=endo,crest&show=path&see=neural:0.35&zoom=1.35&at=0,0.1,-0.2',P=h=>parseHash('#'+h);
    t('view: a whole view goes out and comes back the same',hashOf(P(full))===full,hashOf(P(full)));
    t('view: a cut that is off keeps its thickness',hashOf(P('scene=sc-X&day=22&az=0&el=0&cut=off,x,0,0.02'))==='scene=sc-X&day=22&az=0&el=0&cut=off,x,0,0.02'&&P('scene=sc-X&cut=off,x,0,0.02').cam.cut.slab_mm===0.02);
    t('view: a day-only address has no view',!P('scene=sc-X&day=20').cam&&hashOf(P('scene=sc-X&day=20'))==='scene=sc-X&day=20');
    t('view: broken parts are left out',!P('scene=sc-X&az=x&el=5&cut=z,0&hide=<b>&see=a:9&zoom=99&at=1,2').cam);
    t('view: an angle past half a turn is the same angle',P('scene=sc-X&az=270&el=0').cam.az===-90&&P('scene=sc-X&az=180&el=0').cam.az===180);
    const S={id:'sc-X',camera:{azimuth_deg:10,elevation_deg:20},cut:{axis:'x',at:0,on:false},parts:[],layers:[{id:'neural'},{id:'endo'},{id:'path',on:false},{id:'dr',on:false,drill:1}]},s=scCamSt(S,P(full).cam);
    t('view: it sets angle, cut and every layer, and ignores a layer the scene lacks',s.az===-90&&s.el===86&&s.cut.on&&s.cut.slab_mm===0.02&&s.layersOn.endo===false&&s.layersOn.path===true&&s.layersOn.neural===true&&!('crest' in s.layersOn)&&s.opac.neural===0.35&&s.zoomed);
    const n=scCamNow(S,{...s,tgt:[0,0,0]},false);t('view: what is on screen gives the same view; no zoom unless the reader set one',camStr(n)==='&az=-90&el=86&cut=x,0,0.02&hide=endo&show=path&see=neural:0.35',camStr(n));
    { const q='scene=sc-X&az=0&el=0&labels=first-join,somites',T={...S,labels:[{text:'First join'},{text:'Somites'}]};
      t('view: a label list survives a link; none = no labels',hashOf(P(q))===q&&hashOf(P('scene=sc-X&az=0&el=0&labels=none'))==='scene=sc-X&az=0&el=0&labels=none'&&P('scene=sc-X&labels=none').cam.labels.length===0);
      t('view: unknown label texts are ignored',scCamSt(T,{labels:['first-join','zz']}).lbl.join()==='first-join'&&scCamSt(T,{labels:['zz']}).lbl===undefined&&scCamSt(T,{labels:[]}).lbl.length===0); }
    t('view: missing parts take the scene’s own start',(x=>x.az===10&&x.el===20&&x.cut.on===false&&x.layersOn.endo===true&&!x.zoomed)(scCamSt(S,{hide:['zz']}))); }
  // LEC1a saved lecture views: step labels win, lock and mask end at the reveal, nothing holds outside the view's own scene or in a drill
  { const L={id:'X.L1',views:[{id:'V1',scene:'sc-X',day:18,cam:{az:180,el:12,zoom:1.6,labels:['A','B']},lock:true,mask_day:true}],slides:[{id:'s1',title:'T',steps:[{view:'V1'},{view:'V1',labels:[]},{fig:'f'}]}]},X=lvSteps(L),kl=SC.lec,kd=SC.drill,kr=ROUTE;
    { const box=[{x:100,y:150},{x:700,y:150},{x:700,y:250},{x:100,y:250}],f=(B,max,ex,lb,W=800,H=400)=>lvFillZoom(box,B,W,H,1,0,max,ex,lb);
      t('lecture view: the zoom is a ceiling, never passed',f([],1.2).zoom===1.2&&f([],3).zoom<1.33);
      t('lecture view: a note box moves or shrinks the model, a hopeless stage gives null',(r=>r.zoom<=1.2&&200+(r.shift)*400-50*r.zoom>=180)(f([{l:0,r:800,t:0,b:180}],1.2))&&f([{l:0,r:800,t:0,b:400}],1)===null);
      t('lecture view: end words and labels get their room',f([],1.3,{e:{w:90,h:30},at:'beside'}).zoom<f([],1.3,{e:{w:90,h:30},at:'above'}).zoom&&f([{l:0,r:800,t:0,b:150}],1.3,null,{w:120,h:30}).shift>f([{l:0,r:800,t:0,b:150}],1.3).shift); }
    t('lecture view: a picture once revealed opens revealed',(x=>!lvView(x).rev&&!lvView(x,new Set(['b'])).rev&&lvView(x,new Set(['a'])).rev)({key:'a',labels:[],view:{scene:'s',day:1,cam:{}}}));
    t('lecture view: a step’s own label list wins; a step without a view is left out',X.length===2&&X[0].labels.join()==='A,B'&&X[1].labels.length===0&&X[1].key==='X.L1:s1:2');
    try{SC.drill=null;SC.lec=lvView(X[0]);ROUTE=parseHash('#scene=sc-X');t('lecture view: locked and day hidden until the reveal',lvLock()&&lvMask()&&lvMute()&&gnHere().day===null);
      SC.lec.rev=true;t('lecture view: the reveal frees both, the labels stay as listed',!lvLock()&&!lvMask()&&!lvMute()&&SC.lec.labels.join()==='A,B');
      SC.lec.rev=false;ROUTE=parseHash('#scene=sc-Y');t('lecture view: another scene is never held',!lvLock()&&!lvMask()&&!lvNow());
      ROUTE=parseHash('#scene=sc-X');SC.drill={};t('lecture view: a drill is never held by it',!lvLock()&&!lvNow());}finally{SC.lec=kl;SC.drill=kd;ROUTE=kr;} }
  // GAN graph-aware navigation: which structures a layer or label stands for, when jumps are allowed, safe rows, days in the card's own words
  { const kd=GI.d,kr=ROUTE,ko=GN.open,st=(name,days)=>({name,teach:[{card:'E05.02.01',facts:['f1']}],cards:[],scenes:[{id:'sc-X',days}],episodes:[],boards:[],differs:[],sources:[]});try{
      GI.d={structures:{'st.gut':st('Gut',[20,25]),'st.cloaca':st('Cloaca',[24,30])},scenes:{'sc-X':{layers:{a:['st.gut','st.cloaca']},labels:[{layer:'a',text:'Gut tube',ids:['st.gut']},{layer:'a',text:'Cloaca',ids:['st.cloaca']}]}},
        moments:{S1E99:{general:[{idea:'i1',start:0,ids:['st.gut']},{idea:'i2',start:10,ids:['st.cloaca','st.none']}]}},days:[{days:[29,35],basis:'week',what:'<b>Cord</b>',card:'E08.05.01',ids:[]},{days:[30,30],basis:'day',what:'One day',card:'E07.01.01',ids:[]}]};
      const L=a=>a.join();
      t('nav: a label finds its own structure, inside its scene and layer',L(giLabel('sc-X','a','Gut tube'))==='st.gut'&&!giLabel('sc-X','b','Gut tube').length&&!giLabel('sc-Y','a','Gut tube').length);
      t('nav: a layer that covers several structures gives them all; an unknown one none',L(giLayer('sc-X','a'))==='st.gut,st.cloaca'&&!giLayer('sc-X','zz').length&&giOf('constructor')===null&&giOf('nope')===null);
      ROUTE=parseHash('#deck');t('nav: no jumps while a question is open',!gnMay()&&Object.keys(GN.kinds).every(k=>{const b=gnBody({k,id:k==='concept'?'E05.02.01':'st.gut'});return !/data-(go|gn|gnback)=/.test(b.h)&&!/Gut|Notochord/.test(b.t);}));
      ROUTE=parseHash('#map=E06');t('nav: … and jumps are back outside it',gnMay()&&/data-go="card=E05.02.01"/.test(GN.kinds.st.html('st.gut'))&&(GN.kinds.pick.html('st.gut,st.cloaca,st.none').match(/data-gn=/g)||[]).length===2);
      t('nav: a row for the page you are on is not a jump',!/data-go/.test(gnRow('map=E06','x'))&&/data-go="map=E05"/.test(gnRow('map=E05','x')));
      t('nav: names and texts from data are made safe',!/<img/.test(gnRow('map=E05','<img src=x>','<img src=y>'))&&!/<b>Cord/.test(gnDayHtml(30)));
      t('nav: also on this day: the narrowest row first; a week stays a week, never a day',gnChanges(30).map(r=>r.what)[0]==='One day'&&gnWhen({basis:'week',days:[29,35]})==='week 5'&&gnWhen({basis:'month',days:[61,90]})==='month 3'&&gnWhen({basis:'day',days:[17,17]})==='day 17'&&gnWhen({basis:'birth',days:[266,266]})==='at birth'&&!gnChanges(36).length,gnWhen({basis:'week',days:[29,35]}));
      { const P=gnSceneParts({id:'sc-X'},22);t('nav: the parts list puts what is on screen first, each structure once',L(P.now)==='st.gut'&&L(P.other.map(x=>x.id))==='st.cloaca'); }
      { const P={ideas:[{id:'i1',start:0},{id:'i2',start:10}]},n=x=>L(gnPartsNow('S1E99','general',P,x));t('nav: the player lists the parts of the idea on screen',n(5)==='st.gut'&&n(12)==='st.cloaca'&&!gnPartsNow('S1E99','short',P,5).length); }
      { const P={ideas:[{id:'i1',start:0,end:10},{id:'i2',start:10,end:20}],checks:[{line:'G1',at:6}]},no=new Set();t('nav: the player lists no parts before the idea’s questions are answered',gnAsk(P,2,no)&&gnAsk(P,8,no)&&!gnAsk(P,8,new Set(['G1']))&&!gnAsk(P,12,no)); }
    }finally{GI.d=kd;ROUTE=kr;GN.open=ko;}
    t('nav: every sheet kind has a title, a body and words',['concept','trail','st','pick','scene','now'].every(k=>GN.kinds[k]&&typeof GN.kinds[k].title==='function'&&typeof GN.kinds[k].html==='function')); }
  // CPA class packs (docs/pack-spec.md): one reader, one writer, limits, hostile links, addresses, what is saved
  { const C=CONFIG.packs,raw=j=>'1.'+pkB64(typeof j==='string'?j:JSON.stringify(j)),rd=j=>pkRead(raw(j)),L=C.live,T=FLAGS.test;
    const P={title:'Week 3: “strips” · सप्ताह ३ 👩‍🔬',note:'Line 1\nLine 2 <b>&',items:['v:S1E01.general','c:E05.02.01','s:sc-E05.02.01@17','l:https://example.org/a?b=1|Read this','m:Then try it','h'],q:['E05.02.01#q2','E05.02.01#q3'],due:'2027-01-08',o:{g:true,a:false,r:false}};
    const r=pkRead(pkWrite(P));t('pack: write → read gives the same pack',r.ok&&!r.drop&&r.pack.title===P.title&&r.pack.note===P.note&&r.pack.items.map(x=>x.s).join()===P.items.join()&&r.pack.q.join()===P.q.join()&&r.pack.due===P.due&&JSON.stringify(r.pack.o)===JSON.stringify(P.o),JSON.stringify(r).slice(0,200));
    t('pack: write → read → write is stable',pkWrite({...r.pack})===pkWrite(P));
    const a=n=>'a'.repeat(n),one={i:['c:E05.02.01']},ok=(j,d=0)=>{const x=rd(j);return x.ok&&x.drop===d;};
    t('pack: title and note at the limit stay, one over is dropped',ok({...one,t:a(C.title),n:a(C.note)})&&ok({...one,t:a(C.title+1)},1)&&ok({...one,n:a(C.note+1)},1)&&rd({...one,t:a(C.title+1)}).pack.title==='');
    const notes=n=>Array.from({length:n},(_,i)=>'m:n'+i),links=n=>Array.from({length:n},(_,i)=>'l:https://example.org/'+i),qs=n=>Array.from({length:n},(_,i)=>'E05.02.01#q'+(i+1));
    t('pack: items at the limit, one over',ok({i:notes(C.items)})&&ok({i:notes(C.items+1)},1));t('pack: web links at the limit, one over',ok({i:links(C.links)})&&ok({i:links(C.links+1)},1));
    t('pack: questions at the limit, one over',ok({i:['h'],h:{q:qs(C.questions)}})&&ok({i:['h'],h:{q:qs(C.questions+1)}},1));
    t('pack: label, short note and address at the limit, one over',!!pkItem('l:https://example.org|'+a(C.label))&&!pkItem('l:https://example.org|'+a(C.label+1))&&!!pkItem('m:'+a(C.mid))&&!pkItem('m:'+a(C.mid+1))&&!!pkUrl('https://example.org/'+a(C.url-20))&&!pkUrl('https://example.org/'+a(C.url-19)));
    t('pack: a code at the read limit is read, one over is not',pkRead('1.'+a(C.readMax-2)).why!=='long'&&pkRead('1.'+a(C.readMax-1)).why==='long');
    t('pack: only https addresses',['javascript:alert(1)','data:text/html,x','http://example.org','https://u:p@example.org','https://u@example.org','//example.org','https://','https://localhost','blob:https://example.org/x','ftp://example.org',' '].every(u=>!pkItem('l:'+u+'|x')));
    t('pack: a | in an address never splits the label',pkItem('l:'+pkUrl('https://example.org/a|b').url+'|L').label==='L');
    t('pack: broken links say why and never throw',[['','empty'],['x','version'],['0.abcd','version'],['2.abcd','newer'],['1.a','code'],['1.@@','code'],['1.'+pkB64('{"i":['),'json'],[raw('null'),'shape'],[raw('[]'),'shape'],[raw({i:'c:E05.02.01'}),'shape'],[raw({i:[]}),'none'],['1._w','text'],[undefined,'empty'],[{},'empty']].every(([c,w])=>{const x=pkRead(c);return !x.ok&&x.why===w;}),JSON.stringify([['x'],['1.a'],['1._w']].map(c=>pkRead(c[0]).why)));
    t('pack: unknown types, bad ids and wrong kinds are dropped',ok({i:['c:E05.02.01','x:1','c:E5.2.1','c:E05.02.01<','s:sc-E05.02.01@x','v:S1E01','constructor',1,null,{},['c:E05.02.01']]},10));
    t('pack: the same item twice counts once',ok({i:['c:E05.02.01','c:E05.02.01','s:sc-E05.02.01','s:sc-E05.02.01@17']},2));
    { const x=rd('{"i":["c:E05.02.01"],"__proto__":{"t":"bad","bad":1},"constructor":1,"o":{"__proto__":{"r":0}},"h":{"__proto__":{"q":["E05.02.01#q1"]}}}');t('pack: __proto__ in a link changes nothing',x.ok&&x.pack.title===''&&x.pack.o.r===true&&!x.pack.q.length&&({}).bad===undefined&&({}).t===undefined); }
    t('pack: text loses control and direction characters, keeps joiners',pkClean('a\u202Eb\u0000c\u2066d\uFEFF')==='abcd'&&pkClean('क्‍ष 👩‍🔬')==='क्‍ष 👩‍🔬'&&pkClean('\ud800x')==='x');
    t('pack: homework needs questions, and a place',ok({i:['c:E05.02.01','h']},1)&&ok({i:['c:E05.02.01'],h:{q:['E05.02.01#q1']}},1));
    t('pack: a date must be real',pkDate('2027-02-28')&&!pkDate('2027-02-30')&&!pkDate('2027-2-3')&&!pkDate(20270101)&&ok({...one,h:{d:'2027-13-01'}},1));
    const evil='<img src=x onerror=1>',H=pkHomeHtml({key:'k',code:'c',drop:0,pack:{title:evil,note:evil,due:null,q:[],o:{g:true,a:false,r:true}}},{rows:[{n:1,x:{k:'m'},icon:'note',title:evil,sub:evil,min:0}],q:[],gone:0,min:1},false);t('pack: a title, note or label is text, never HTML',!H.includes('<img')&&(H.match(/&lt;img/g)||[]).length>=4);
    try{FLAGS.test=true;const c=pkWrite({items:['c:E05.02.01']});['packs','packs=find&p=p1','packs=share&p=p1','pack='+c,'pack='+c+'&v=guide','pack='+c+'&at=2','card=E05.02.01&pk=abc.1','scene=sc-E05.02.01&day=17&pk=abc.2','ep=S1E01&cut=general&pk=abc.3'].forEach(h=>t('route '+pkRedact(h),hashOf(parseHash('#'+h))===h,pkRedact(hashOf(parseHash('#'+h)))));
      t('pack: a bad step, view or key is dropped',hashOf(parseHash('#card=E05.02.01&pk=<b>'))==='card=E05.02.01'&&hashOf(parseHash('#pack='+c+'&at=99'))==='pack='+c&&hashOf(parseHash('#packs=find&p=<b>'))==='packs'&&hashOf(parseHash('#packs=nope&p=p1'))==='packs');
      FLAGS.test=false;C.live=false;t('pack: closed for learners until packs are live (C1)',parseHash('#pack='+c).name===CONFIG.home&&parseHash('#packs').name===CONFIG.home);}finally{FLAGS.test=T;C.live=L;}
    { const cur=PK.cur;try{PK.cur={key:'abc',code:'1.x',n:1,pack:{o:{r:false}}};t('pack: exploring off opens only this pack’s own addresses',pkAllows('pack=1.x')&&pkAllows('#card=E05.02.01&pk=abc.1')&&!pkAllows('map')&&!pkAllows('card=E05.02.01')&&!pkAllows('pack=1.y')&&!pkAllows('card=E05.02.01&pk=abd.1'));
        t('pack: Up inside a pack is the pack; its first page has none',upOf({name:'card',id:'E05.02.01',pk:'abc.1'}).code==='1.x'&&upOf({name:'pack',code:'1.x'})===null);PK.cur.pack.o.r=true;t('pack: exploring on opens everything',pkAllows('map'));}finally{PK.cur=cur;} }
    t('pack: a pack link is never shown or logged',pkRedact('#pack=1.abc&v=guide')==='#pack=…&v=guide'&&pkRedact('map=E05')==='map=E05');
    { const f=stFill({packs:{on:1,list:{p1:{title:9,items:['c:E05.02.01','bad'],q:'x',due:'no',o:null,t:5,later:'kept'},'<b>':{},p2:null}}}).packs;t('pack: an old or bad save is filled in, a future field stays',f.on===true&&Object.keys(f.list).join()==='p1'&&f.list.p1.title===''&&f.list.p1.items.join()==='c:E05.02.01'&&f.list.p1.o.r===true&&f.list.p1.later==='kept'&&Array.isArray(f.list.p1.q)&&stFill({}).packs.on===false);
      const mk=(ti,tm,del)=>({packs:{on:false,t:tm,list:{p1:del?{del:tm,t:tm}:{title:ti,items:[],t:tm}}}});t('pack: merging two saves keeps the newer copy; a deleted pack stays deleted',stMerge(mk('old',1),mk('new',2)).packs.list.p1.title==='new'&&stMerge(mk('new',2),mk('old',1)).packs.list.p1.title==='new'&&!!stMerge(mk('a',1),mk('',2,true)).packs.list.p1.del); }
    { const q=(id,o)=>({id,type:'mcq',prompt:'P'+id+' '+'x'.repeat(200),options:['a','b'],answer:0,why:'w',...o}),H={list:['E05.02.01#q1','E05.02.01#q2'],got:{'E05.02.01#q1':[1,0],'E05.02.01#q2':[0,1]},cards:{'E05.02.01':{id:'E05.02.01',title:'T',checks:[q('q1'),q('q2')]}},fin:+new Date(2027,0,5,18,30)},p={title:'Week 3',due:'2027-01-08'},x=hwText(p,H,'  Asha \u202e\n12 ');
      t('homework: the message has the title, the name, the first-try score, what was missed and when',['Week 3: homework','From: Asha 12','Score on the first try: 1 of 2','2. T: Pq2','18:30','not marks'].every(s=>x.includes(s))&&!x.includes('Pq1')&&!x.includes('after the due')&&x.split('\n').every(l=>pkLen(l)<=C.missQ+4),x);
      t('homework: no name, no name line; late is said; nothing missed is said',!hwText(p,H,' ').includes('From')&&hwText({...p,due:'2027-01-04'},H,'').includes('(after the due date)')&&hwText(p,{...H,got:{'E05.02.01#q1':[1,0],'E05.02.01#q2':[1,0]}},'').includes('Nothing missed'));
      t('homework: the longest message in English letters stays under 1800 characters as a WhatsApp link',encodeURIComponent(hwText({title:a(C.title)},{...H,list:Array.from({length:C.questions},()=>'E05.02.01#q2'),got:{'E05.02.01#q2':[0,1]}},a(99))).length<C.maxLink,encodeURIComponent(hwText({title:a(C.title)},{...H,list:Array.from({length:C.questions},()=>'E05.02.01#q2'),got:{'E05.02.01#q2':[0,1]}},a(99))).length);
      t('homework: only well-formed answers are read back',JSON.stringify(hwClean({p:{'E05.02.01#q1':[1,2,'x'],'E05.02.01#q2':[0],'<b>':[1,0],'E05.02.01#q3':[2,0],'E05.02.01#q4':'1'},f:'7',n:'Asha'}))==='{"p":{"E05.02.01#q1":[1,2],"E05.02.01#q2":[0,-1]},"f":7}'&&[null,[],{},{p:{}},{p:{'E05.02.01#q1':[5]}},'x'].every(h=>hwClean(h)===null)); }
    { const k="biotest";t('homework: answers never go to the tab store',(()=>{const K=CONFIG.keys.pack;try{CONFIG.keys.pack=k;PKS.write('sessionStorage',{a:{c:'1.x',s:[],h:{p:{'E05.02.01#q1':[1,0]},f:0}}});return !(sessionStorage.getItem(k)||'').includes('"h"');}finally{sessionStorage.removeItem(k);CONFIG.keys.pack=K;}})()); }
    { const w=PKS.write,rd=PKS.read,m=PKS.mem,T0=FLAGS.test,h=PK.hw,hs=PK.hws;let S={};try{FLAGS.test=false;PKS.mem={};PKS.read=b=>b==='localStorage'?JSON.parse(JSON.stringify(S)):{};PKS.write=(b,o)=>{if(b==='localStorage')S=JSON.parse(JSON.stringify(o));return true;};
        const c={key:'k1',code:'1.x',pack:{o:{a:false}}},R={q:['E05.02.01#q1','E05.02.01#q2'],cards:{}},tab=()=>{PK.hws={};PK.hw=null;const H=hwGet(c,R,1);return {H,A:PK.hws};},A0={c:'1.x',s:[1],t:1,d:null};PKS.put('k1',A0);
        const a=tab(),b=tab(),b0={...A0};PK.hw=a.H;a.H.got={'E05.02.01#q1':[1,0]};hwSave();PKS.put('k1',{...b0,s:[2]});const kept=!!S.k1.h&&S.k1.s.join()==='1,2';
        PK.hw=b.H;b.H.got={'E05.02.01#q1':[0,1],'E05.02.01#q2':[1,0]};hwSave();const first=S.k1.h.p['E05.02.01#q1'][0]===1;PK.hw=a.H;a.H.t0-=5;b.H.t0-=5;a.H.sent=true;hwSave();const gone=!S.k1.h;PK.hw=b.H;hwSave();PKS.put('k1',{...b0,h:{p:{'E05.02.01#q1':[1,0]}}});
        const clean=!S.k1.h;
        const wait=()=>{const n=Date.now();while(Date.now()<=n);};wait();const d=tab();PK.hw=d.H;d.H.got={'E05.02.01#q2':[1,0]};PKS.mem={k1:{...b0,s:[1]}};S.k1.s=[1,3];hwSave();const opened=S.k1.s.join()==='1,3';PK.hw=a.H;hwSave();const again=!!S.k1.h&&!!S.k1.h.p['E05.02.01#q2'];
        t('homework in two tabs: nothing is wiped, the first answer stays, sent answers never come back',kept&&first&&gone&&clean,JSON.stringify([kept,first,gone,clean,S]));t('homework in two tabs: sending again leaves a newer run alone, opened items stay',opened&&again,JSON.stringify([opened,again,S]));}finally{PKS.write=w;PKS.read=rd;PKS.mem=m;FLAGS.test=T0;PK.hw=h;PK.hws=hs;} }
    t('homework: every answer mode has its words',[STR.pk.hw.save,STR.pk.hw.saveLast,STR.pk.hw.finish,STR.pk.hw.backB,STR.pk.hw.wa,STR.pk.hw.copy].every(Boolean)&&STR.pk.hw.score(1,2)==='1 of 2 right'&&!STR.pk.hwSoon&&!STR.pk.hwNot);
    t('pack: words exist for every kind, reason and guide part',['c','s','v','l','m','q'].every(k=>STR.pk.kind[k])&&['broken','newer','none'].every(k=>STR.pk.bad[k].t&&STR.pk.bad[k].p)&&['start','v','c','s','sMouse','l'].every(k=>STR.pk.guideW[k].t)&&STR.pk.guideW.h(2).p&&CONFIG.player.cuts.every(c=>STR.pk.cuts[c]));
  }
  dlog('test',out.filter(x=>!x.ok).length+' failed of '+out.length);return out;
}
