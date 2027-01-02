/* Biology Studio — settings that code reads (RULES I6). Owner doc: build/design-plan.md §6. EDIT: values here, not in code. */
'use strict';
const CONFIG={
  book:'E',                                   // EDIT: book code (README) — every content path is under it
  mapUrl:'content/E/map.json',                // EDIT: K1 map data
  idb:{name:'biostudio',ver:1,stores:['state','answers','files']},   // D-019; add stores only (A1)
  saveDelayMs:400,                            // debounce between a change and the write
  saveLogMax:20,
  keys:{theme:'biostudio.theme',slog:'biostudio.savelog',flags:'biostudio.flags',stash:'biostudio.stash',dockFold:'biostudio.dockfold',desk:'biostudio.desk',sideFold:'biostudio.sidefold',dbgOpen:'biostudio.dbgopen',pack:'biostudio.pack',vwDock:'biostudio.vwdock'},   // dockFold (D-087): Back dock folded on this device · sideFold (DL2, D-140): desktop sidebar collapsed on this device · dbgOpen (SFB): debug box unfolded on this device · vwDock (FVC): the 3D viewer's dock folded on this device
  nav:['today','cards','map','scene','res','settings'],   // EDIT: order of the main nav (SR1, D-098: Resources before Settings — in the More sheet on phone portrait)
  navBar:['today','cards','map','scene'],     // EDIT (U2, D-077): the phone-portrait floating bar = these 4 + More; every other item goes in the More sheet
  navTest:['packs','studio','progress'],              // EDIT: nav items shown only in testing mode (S1 Studio, W1 progress map — #progress still opens without it; CPA class packs: always there, v72)
  routes:['today','lessons','lesson','mix','cards','card','deck','map','concept','x','scene','day','settings','colours','studio','calib','progress','step','review','rcard','rtour','updates','guide','rpractice','res','explore','ep','board','pack','packs'],   // first key of the hash; see src/js/05-router.js
  home:'today',
  nav2:{tipMs:1500,tipShowMs:6000,room:{gap:8,min:150,seen:.4},dayRows:5,tapPx:8,tapMs:600,dblMs:320,jumps:4,steps:5,restoreMs:2500,restoreMaxMs:15000,settleFrames:12,indexUrl:'content/structure-index.json'},   // EDIT (GAN): how long Back keeps looking for your place while the page draws · frames it must hold · the structure index (tools/index)
  mapv:{tile:{big:24,wide:13},lastWeek:8},   // EDIT (K5, D-114): Mosaic tile sizes by concept count (≥ big → 2×2, ≥ wide → 2×1); River weeks 1–lastWeek, then Fetal
  leaveWindowMs:2000,                         // Android Back at home: a second press within this leaves
  // device classes (§2, D-087): touch — the SCREEN's short side < phone ⇒ phone, else tablet (orientation from the window); fine pointer — window ≥ tablet wide ⇒ desktop
  // split screen = the window < splitW of the screen's width or < splitH of its height (compact chrome, never a phone)
  device:{phone:600,tablet:1024,splitW:0.75,splitH:0.7,settleMs:[450,1200]},   // settleMs (TBF, T17): the class is re-read at these times (ms) after a resize / turn, once the window size has settled (some tablets report it late)
  // EDIT (DL2, D-140): desktop — tier starts (window px), rail / sidebar widths (px; keep --rail-w in app.css in step), and the screens whose panes must fill the window
  desk:{dm:1440,dl:1920,narrow:1200,wrap:1100,stack:1000,short:800,textFree:1.25,rail:72,sideM:220,sideL:232,cardRail:1360,
    unlocks:8,unlocksShort:5,minUsed:0.85,minUsedW:1440,
    fill:['today','cards','map','concept','x','explore','scene','card','lessons','lesson','settings','board']},
  sheet:{gripH:28,closePx:120,closeFrac:0.3},   // EDIT (D-087): phone bottom sheets — the grab zone at the top, and how far a drag must go to close (px, or share of the sheet's height)
  xt:{x:'layer',y:'day'},                     // default crosstab
  debugAreas:['map','viewer','layout','store','router','device','test','studio','tracker','learn','review','lessons','guide','player','board','look','packs','dock','nav','lecture'],
  navPacks:'packs',                           // EDIT (CPA): nav item added once #packs has been opened on this device (testing mode always shows it: navTest)
  navReview:'review',                         // EDIT (H2): nav item added after Cards once Reviewer mode is on (not in testing mode — its nav is full)
  // EDIT: 3D viewer (V1; design plan §2 3D row, RULES H8). Budgets stay "Expected" until pipeline reference §2 is Measured (C4).
  look:{   // EDIT (LAT, RULES C13 "Look and act together"): shares of the free height
    pin:0.4, pinTab:0.45, pinDone:0.46, answers:0.32, minStage:120, pinRoom:64,          // one column: the pinned drill stage (phone · tablet portrait · once answered), the least share left to the question + answers, least stage px
    sheet:0.5, sheetMax:0.62, sheetClose:0.22, low:700, sheetSide:440, sheetBody:96, minBox:300,               // the 3D viewer's settings sheet (FVC): opens at this share of the free height, drags up to sheetMax, let go under sheetClose = closed; low = a wide window this short (px) gives a card's sheet the room beside the picture, at most sheetSide px wide; least px for a tab's content (grows with the text), least viewer px
    boardPin:0.55, boardMin:96,                                               // a board figure is pinned when it takes at most this share of the free height
    /* layout-check: visual v and each control c of the pair must be on screen together (min = share of the visual that must show); in = look for v + c inside each of these */
    pairs:[{n:'3D viewer',in:'.vw:not(.inl):not(.drill)',v:'.vw-stage',c:'.vw-sheet :is(button,input)',min:.5},{n:'Try it',in:'.vw.inl',v:'.vw-stage',c:'.vw-sheet :is(button,input)',min:.5},
      {n:'drill',in:'#lnCard:not(.pk-hw):has(.vw.drill)',v:'#vwStage',c:'#lnCheck :is([data-ln=pick],[data-ln=rcheck],[data-ln=lcheck],[data-lnpin])',min:.85},{n:'homework',in:'#lnCard.pk-hw:has(.vw.drill)',v:'#vwStage',c:'#lnCheck :is([data-ln=pick],[data-ln=hwok],[data-ln=rcheck],[data-ln=lcheck],[data-lnpin])',min:.85},{n:'picture',in:':is(.ln-frames,.ln-fold) li',v:'.ln-fig img',c:'button',min:.85},
      {n:'board',in:'.bd[data-look]',v:'.bd-svg',c:':is(#bdCtl button,#bdPanel .ln-opt)',min:.85},{n:'player',in:'.pl',v:'#plView',c:':is(#plCtl .pl-bar button,#plCtl .pl-bar input,#plPanel button)',min:.5},{n:'test',in:'[data-look-box]',v:'[data-look-v]',c:'[data-look-c]',min:.5}]
  },
  viewer:{
    scenesUrl:'content/E/scenes/',            // EDIT: scene files (docs/scene-spec.md)
    segmentsUrl:'content/E/segments.json',    // EDIT (V5b): segment-mode organs (scene-spec §3 `mode`, §10)
    engine:'src/js/14-scene3d.mjs',           // loaded on first open (three.js r170 in lib/three-r170/)
    dprCap:2,                                 // §2 rule 7
    turn:{az:15,el:12}, lostMs:1500, drillShift:0.1, pinOffset:12,pinFar:90, lblPhone:{w:480,max:4}, tapMs:2500,   // V5b part 2: pinFar = px a pin with its answered label may stand from its dot; lblPhone = about this many scene labels on a stage narrower than w px (priority 1 always; axis labels and drill pins not counted); tapMs = how long a tapped name stays
    lblGaps:[10,26,48], keyGap:12,   // keyGap (V5a part 2, owner phone test): px kept between two shown day-tick labels (d18–d22 crowded at 6 px); the layout audit uses it too
    fill:{w:0.8,h:0.84,gap:8,want:0.6,small:360},   // EDIT (LAT, owner T24): a card's Try it fills its panel: the model may take this share of the stage's width / height, gap px clear of the corner notes; want = the share the layout check asks for (fit.min on a stage under small px tall: its corner notes take the room)
    fit:{min:0.5,maxW:0.9,maxH:0.8,top:8,bottom:12,maxZoom:4}, frame:{padTop:30,pad:8,pin:34,maxIn:2.5,traceMaxIn:4,trace:26,slicePl:0.7,curvedP:1.1,curvedPl:0.6,cellGap:11},   // curvedP / curvedPl = a curved slice's label drill on a phone, portrait / landscape: share of the zoom that leaves pin px round the pins, never past maxIn (V5d: at 1.1 / 0.6 every answered label finds a spot off its own dot at 100 % text; at 125 % on the smallest phones one may be left to the selects under the picture); slicePl = a slice's label drill in phone landscape zooms to this share of the free height, so the answered labels fit (V5c); frame (L1F): room kept around the embryo + ruler when a drill frames itself (px; padTop fits the ruler's '1 mm' label; pin = room around each pinned structure in a label drill)
      // EDIT (V2): drill turn buttons (°), wait before 'The 3D stopped', drill framing (share of the stage height), pin offset (px)
    still:{w:480,h:320}, zoomStill:{w:1200,h:800}, zoomBig:{w:2400,h:1600}, zoomSteps:[1,2,4], tolDefault:25,       // EDIT (V2): drill stills (px; zoomStill = tapped larger, zoomBig = magnified there, zoomSteps = how much; SFB), rotate tolerance when a card sets none (card-spec §2a)
    budget:{phoneTris:150000,phoneFps:30},    // H8 until Measured
    scaleSteps:[0.001,0.002,0.005,0.01,0.02,0.05,0.1,0.2,0.5,1,2,5,10,20,50,100],   // mm — scale bar picks the largest that fits 130 px (V5b: µm membrane + cm fetal scenes)
    secPerDay:2.5, stepMaxSec:8,              // Play speed (full motion); V5e: no step between two key days takes longer than stepMaxSec (months of growth would run for minutes)
    dock:{slider:60, holdMs:450,slip:10,corner:104,bar:162,wide:760,gap:6},   // EDIT (FVC): press a layer chip this long = see-through (a finger that moves more than slip px is a swipe) · px a free corner needs beside the dock (bar = with a scale bar in it, up to 130 px long) · stage px from which the compass stays bottom left · px between the dock and the scale bar · slider = least px for the day slider (scBarFit)
    stepMs:1600,                              // Play with reduced motion: jump key to key
    pan:{minIn:0.2, dbl:2, keyPx:40, sayMs:700},   // EDIT (VPZ, D-136): ≥ minIn of the model's screen box stays on the stage · double-tap on the model zooms ×dbl about it · Shift+arrows move keyPx · 'View moved' said once the moving stops for sayMs
    tweenMs:450,                              // view preset camera move (0 with reduced motion)
    measure:{phaseMs:4000,warmFrames:10,orbitDegPerS:20,stress:[50000,150000,300000]},   // ?debug=viewer › Measure fps
    seeThrough:0.35              // EDIT (V4): See-through for a layer the scene draws solid
  },
  // EDIT (L3, D-107, D-127): the episode player. Play files are written by tools/episode/play_pack.py from a published render version;
  // the video is a GitHub Release asset: host + tag + '/' + file (720p everywhere until 1080p is Measured, L3.q6). ?test=1&fixture=player plays
  // the fixtures (script.json `_break` times, a fake media clock) — never shown as real.
  player:{
    dir:'content/E/episodes/', eps:['S1E01','S1E03','S1E05','S1E08','S1E11','S1E13'], cuts:['lesson','general','short'],
    order:['S1E01','S1E03','S1E05','S1E02','S1E04','S1E06','S1E07','S1E08','S1E09','S1E10','S1E11','S1E12','S1E13','S1E14','S1E15','S1E16','S1E17','S1E18','S1E19'],   // EDIT (S1E03L, DSK.q-S1ORDER, D-153; whole season since S1E08L: after 06 by number, S1E19 storyboard N12): release order — Up next at the end of a video; an episode shows only once it is in `eps` and has a published cut
    chapter:{S1E01:'E05',S1E03:'E05',S1E05:'E05',S1E08:'E06',S1E11:'E06',S1E13:'E06'},   // EDIT (WEN): the Learn chapter that shows an episode's Watch row; which cuts show = its play/index.json
    teachesPart:{'S1E01.G.i01':'E00.01.01','S1E01.L.i02':'E00.01.01','S1E05.G.i02':'E05.04.01'},   // EDIT (S1E05L, G-Learn): Watch it — a card of which an idea covers only a part (besides the card it teaches); the link then says so. One card or a list (S1E01: the streak marks head and tail, one of the three axes; S1E05: what the middle layer builds, one of the three layers)
    teaches:{'S1E01.L.i03':'E05.01.03','S1E01.L.i04':'E05.01.04','S1E01.G.i03':'E05.01.04','S1E03.G.i01':null,'S1E05.G.i01':null,'S1E05.G.i02':'E05.04.02','S1E08.G.i02':null,'S1E11.G.i03':['E06.02.04','E06.02.02'],'S1E13.G.i03':'E06.03.02'},   // EDIT (S1E03L, G-Learn): Watch it — the card an idea teaches, where the card its Check tests is not the one it teaches best; null = links no card, a list = each card in it (S1E11 idea 3 teaches somites and what their cells build; S1E13 idea 3 shows the gut tube; S1E03 idea 1 asks the question, idea 2 answers it; S1E05 idea 1 says that the place matters, idea 2 says which place builds what, the card's objective; S1E08 idea 2 shows the weeks, idea 3 explains why they are the risky ones, the card's objective)
    endWait:1500,   // EDIT: ms the end card waits for the list of episodes before it shows without Up next
    fixtureTitle:{S1E01:'Gastrulation',S1E03:'Notochord',S1E05:'Mesoderm fates',S1E08:'Weeks 3 to 8',S1E11:'Mesoderm strips',S1E13:'Body folding'}, fixtureCuts:{S1E03:['general','short'],S1E05:['general','short'],S1E08:['general','short'],S1E11:['general','short'],S1E13:['general','short']},   // testing only (?fixture=player): titles (the real ones are in play/index.json) + the cuts an episode has fixtures for (none listed = all)
    host:'https://github.com/aaditya-verma/biology-studio/releases/download/',   // EDIT: video host base URL (D-127 a)
    fixture:'tools/layout-check/fixtures/play-%e-%c.json',
    zoom:{max:4, dbl:2, keyStep:0.1, tapMs:320, tapPx:24, dragPx:6},   // EDIT (VPZ, D-136): picture zoom 1×–max · double-tap ×dbl · arrows move keyStep of the frame · double-tap window · a move under dragPx is still a tap
    pace:{lesson:'ideas',general:'ideas',short:'watch'},   // EDIT: default pace per cut — Study pace (ideas) for Lessons, Watch for Shorts (D-107); Settings › Study overrides
    cutForLevel:{mbbs:'lesson',general:'general'},          // EDIT: the cut a Level opens first
    fps:30, seekS:5, fakeRate:1                             // EDIT: frame rate for the 1-frame pause rule · ←/→ seek step (s) · fixture clock speed
  },
  // EDIT (SR1, D-098): Resources + source sheet — repo links for dossiers and THIRD_PARTY (read on GitHub)
  src:{repo:'https://github.com/aaditya-verma/biology-studio/blob/main/',dossiers:'studio-docs/research/dossiers/',index:'studio-docs/research/source-index.md'},
  // EDIT: progress map (W1, D-040) — read live from the deployed repo (GitHub Pages serves the repo root; .nojekyll keeps .md raw)
  tracker:{
    steps:'studio-docs/build/steps.json', status:'studio-docs/claude/STATUS.md', plan:'studio-docs/build/master-plan.md', backlog:'studio-docs/build/ideas-backlog.md',
    repo:'https://github.com/aaditya-verma/biology-studio/blob/main/',   // EDIT: links to D-ids, checklist (open in GitHub)
    desk:'https://raw.githubusercontent.com/aaditya-verma/biology-studio/desk-data/build/desk.json',   // EDIT (W6, D-101): the Dispatcher's snapshot — fetched when the Desk tab opens (W6.q3)
    deskFx:'tools/layout-check/fixtures/desk-%s.json', deskFxs:['fresh','stale','empty'],   // testing mode only: #progress=desk&desk=stale (layout-check)
    deskStaleH:6, deskRefetchMin:10, deskTimeoutS:10   // stale after this many hours unless the snapshot says otherwise; fetch again when the tab opens after N min; give up (→ saved copy, CONFIG.keys.desk) after N s
  },
  // EDIT: cards + Studio (S1; docs/card-spec.md). Studio is testing mode only (?test=1) — nothing it does is saved; export the JSON and commit it.
  cards:{
    dir:'content/E/cards/',                   // card files + index.json + calibration.json
    sources:'content/E/sources.json',
    fixtures:{'E05.02.01':'tools/layout-check/fixtures/E05.02.01-drills.json'},   // EDIT: testing-only demo cards (?test=1&fixture=drills) — all five drill types; never shown to learners         // derived by tools/card-check --write-sources (registry, decisions, sections, terms)
    checkDelayMs:250,                         // live card-check after typing
    roles:['Lead scientist','Research librarian','Learning designer','Story director / writer','Art director','QA & accessibility','Owner']   // playbook §1
  },
  // EDIT: learning core (L1; docs/card-spec.md §7, design plan §4.8). Statuses Read → Understood → Can explain (B4).
  learn:{
    show:['reviewed','shipped'],              // card statuses a learner sees (testing mode also shows drafts)
    levels:['general','mbbs'],                // level toggle order; a card's optional levels (school, neet, pg) join when it has them
    level:'general',                          // default level for a new save
    srcViews:['book','research'],             // SR2 (D-115): the card's Book · Research switch, in order
    srcView:'book',                           // EDIT: default for a new save — Book = the book's answer, research sources folded
    deckDays:[1,3,7],                         // Remember deck spacing in days: step 0 → +1 d, 1 → +3 d, 2+ → +7 d (master plan §9 lists 21/60 later)
    deckSession:20,                           // most prompts in one deck session
    readMs:1500,                              // a card counts as Read after it has been open this long
    groups:['E00','E01','E05','E06','E07','E08','E09','E13','E14','E15'],   // EDIT: card list order (chapters with cards)
    // EDIT (L2, D-070; docs/lesson-spec.md): the chapter path — one lesson per chapter in content/<book>/lessons/<ch>.json, in this order
    lessons:['E00','E05','E06','E07','E08'],
    lessonDir:'content/E/lessons/',
    mix:{n:8,minCards:4,minChapters:2,perCard:2,restDays:1,keep:60,recallDays:30,types:['mcq','order']}   // Mixed review (IB03): questions per run · Understood cards + chapters needed · most questions per card · prefer cards Understood ≥ restDays ago · runs kept · recall window · Check types asked (drills stay on their card)
  },
  // EDIT (CB1; docs/board-spec.md): chapter boards — one page of diagrams per chapter, #board=E06[&stop=5][&mode=test]
  boards:{
    dir:'content/E/boards/',
    list:['E06'],                             // boards that exist (testing mode opens all of them)
    live:[]                                   // boards learners see = status shipped (tools/board-check compares the two); any other chapter opens as before (C1)
  },
  lectures:{
    dir:'content/E/lectures/',
    list:['E06.L1'],                          // lectures that exist (testing mode only: their saved 3D views open with ?debug=lecture; the class view is LEC1b)
    live:[],                                  // lectures learners see = status shipped (tools/lecture-check compares the two)
    moveOn:0.7,                               // share of right answers after which the teacher panel may say "move on" (docs/lecture-spec.md §5)
    moveOnHint:false                          // EDIT (LEC1.q5): off until the source of 0.7 is in research/source-registry.md
  },
  // EDIT (CPA; docs/pack-spec.md): class packs. A lower limit here never breaks a link already sent: the reader's own cap is readMax
  packs:{
    homework:true,                            // EDIT: false hides the answers switch on Share and leaves homework out of the minutes and the message (28-homework.js)
    live:true,                                // EDIT: false = packs open in testing mode only
    base:'https://aaditya-verma.github.io/biology-studio/', format:1,
    title:80, note:400, items:20, links:3, questions:10, url:300, label:60, mid:200, msg:600,   // characters / counts per pack
    name:40, missQ:90,                        // homework sent back: longest name or roll number · characters of a missed question in the message
    maxLink:1800, qrMax:900, readMax:4096, scan:200,   // longest link made · longest link drawn as a QR code · longest code read · entries looked at in one list
    min:{card:2,scene:1,video:3,questionS:40},         // minutes a card / scene takes, a video whose length is unknown, seconds a question
    keep:12, keepDays:60, dayOpts:30, soonMax:8, showLink:64,   // packs remembered on a student's device · for how long · most start days listed · most "Coming" rows · characters of the link shown
    qrLib:'lib/qrcode-generator-1.4.4/qrcode.js',
    fixture:'tools/layout-check/fixtures/packs.json'   // ?test=1&fixture=pack
  },
  // EDIT (L2): Today plans (IB01; design plan §4.1) — On the go ≤ 5 min · Study 15–30 min
  today:{goPrompts:8,promptS:15,checkS:120,goMax:5,studyMin:15,studyMax:30},   // checkS = the estimate for one Check
  // EDIT: Reviewer mode (H2, D-060/D-061; design plan §4.10). The human science reviewer reads cards, ticks a plain checklist and sends
  // ✓ / ✎ / ? as a pre-filled GitHub Issue Form; My feedback reads her issues back from the public API (no token; 60 calls an hour per network).
  review:{
    name:'Komal',                             // EDIT: how the home greets the reviewer
    login:'komalverma00500-byte',             // EDIT: the reviewer's GitHub username (public) — My feedback lists issues she opened
    owner:'Aaditya',                          // who decides on a fix (D-060)
    repo:'aaditya-verma/biology-studio',
    api:'https://api.github.com/repos/aaditya-verma/biology-studio/issues',
    newIssue:'https://github.com/aaditya-verma/biology-studio/issues/new',
    form:'card-review.yml', formOther:'other-feedback.yml',   // .github/ISSUE_TEMPLATE/ — field ids must match REVIEW_FIELDS in 19-review.js
    label:'review', fixingLabel:'fixing',     // the forms add `review`; the owner adds `fixing` when he agrees to a fix; a closed issue with milestone vN = fixed in vN
    refreshMs:300000, maxUrl:7000,           // maxUrl: the form link stays under ~7 KB (the note is shortened past it)
                            // check GitHub at most every 5 min on its own (Check for news always asks)
    show:['reviewed','shipped'],              // cards under To review; drafts are listed below, folded
    updatesUrl:'studio-docs/logs/build-log.md',   // #updates reads the plain line <!--plain: …--> of each log entry (else its title)
    updatesShow:6, updatesPage:20,            // updates on What's new; per page on #updates
    fixture:'tools/layout-check/fixtures/review-issues.json',   // ?test=1&fixture=review: demo issues (every state + a rate-limit case) instead of GitHub
    // EDIT (H2b, D-126): the guided first session #guide — the practice card (made up, never sent or counted) and the username check (public API, no token;
    // only the login is kept, in state.review.login, and used in place of `login` above). ?test=1&fixture=guide[&ch=n]: a fresh guide at chapter n (demo issues, no GitHub).
    practice:'content/review/GUIDE-P1.json', userApi:'https://api.github.com/users/',
    guideStepCapMs:600000, guideDoingMs:6*3600e3, guideSettleMs:3000                     // time in the tour (Say hello report): each step counts at most 10 min (a long pause is not 'time taken'); guideSettleMs: for 3 s after a do-this screen opens, a repaint that covers the target scrolls it back (CI race)
  }
};
