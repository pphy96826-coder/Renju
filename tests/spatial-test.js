(async()=>{
 const v=volume,r=v.directory,saved=motion;
 const t0=performance.now();
 let n=0;
 const ok=(x,m)=>{n++;if(!x)throw Error('3D '+m)};
 const near=(x,y,m)=>ok(Math.abs(x-y)<1e-7*Math.max(1,Math.abs(x),Math.abs(y)),m);
 const report={};
 const draw=()=>{v.draw(performance.now());v.updateBar()};
 const setMode=mode=>{v.orient(mode);draw()};
 const histogram=ds=>{const a={};for(const x of ds)if(x)a[x]=(a[x]||0)+1;return a};
 motion=false;stopDemo();resetGame();switchTree('volume');
 $('play').scrollIntoView({behavior:'instant',block:'start'});
 await waitFrame();await waitFrame();
 const root=game.root,d0=game.distribution(root);
 const path=boardShape(root);
 ok(path[0].length===18,'35 levels');
 ok(path[0].reduce((x,y)=>x+y,0)===7376459620884,'histories');
 ok(countAt(path,1,35).join()==='884633856,884633856','last ply');
 ok(countAt(path,1,4).join()==='49728,0','fourth ply');
 ok(countAt(path,1,2).join()==='224,0','second ply');
 ok(JSON.stringify(histogram(d0.ds))==='{"31":20,"33":92,"35":112}','opening lengths');
 const checkWidths=s=>{
   const d=game.distribution(s),a=shares(s);
   near(d.xs.reduce((b,w)=>b+a[w],0),1,'conserved');
   for(const w of d.xs){
     near(a[w]*d.sum,terminalCount(replyShape(s,w)),'one strand per physical history');
     ok(d.hi>=d.counts[w]&&endHue(d.ds[w])===finishHues[(d.ds[w]-9)/2],'end colour');
   }
   near(Array.from(boardShape(s)[1]).reduce((x,y)=>x+y,0),1,'end widths');
 };
 checkWidths(root);setMode('overhead');
 const topTest=()=>{
   const s=v.s,d=game.distribution(s);
   let cnt=0;
   for(const row of v.nodes){
     const w=row.w,[x,y]=row.path.at(-1),h=v.hit(x,y);
     near(x,v.hx+(w%15-7)*v.a,'physical X');
     near(y,v.hy+(Math.floor(w/15)-7)*v.a,'physical Y');
     ok(h&&h.w===w&&h.s.q.at(-1)===d.bs[w]&&!h.cut,'plan hit '+cell(w));
     ++cnt;
   }
   ok(cnt===225-s.q.length,'plan size');
   return cnt;
 };
 report.planRoot=topTest();
 const pick=parseMove('I9');
 ok(!r.previewMove(112)&&!r.pin,'refuse occupied preview');
 ok(r.previewMove(pick)&&r.previewMove(pick)&&stepIndex===0,'a shared link only pins');
 const status=$('branchAction').getBoundingClientRect(),bounds=v.el.getBoundingClientRect();
 ok(v.project(0,7.97,1)[1]+7<status.top-bounds.y,'all column letters above confirmation');
 const sticky=()=>r.pin&&grid[pick].classList.contains('hintWhite')&&grid[parseMove('G9')].classList.contains('hintBlack');
 ok(sticky(),'pin and board');
 setMode('oblique');
 ok(sticky(),'pin survives camera change');
 $('numbers').click();ok(sticky(),'longest label preserves pin');$('numbers').click();
 ok(sticky(),'clearing longest label preserves pin');
 hoverCell(97);
 ok(sticky(),'hover cannot silently cancel pin');
 $('branchClear').dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
 ok(!r.pin&&state===root&&$('branchAction').hidden,'keyboard dismissal');
 setMode('overhead');
 let positions=0;
 for(const w of d0.xs){
   const s=childOf(root,w).s,d=game.distribution(s),t=openingTile(w);
   checkWidths(s);
   ok(d.xs.length===222&&s.finish===t.end,'child mask');
   for(const x of R){
     ok(d.ds[x]===t.depths[x],'physical book vs crown');
     if(d.ds[x])positions++;
   }
 }
 ok(positions===49728,'pair coverage');report.openingPairs=positions;
 v.show(childOf(root,97).s);draw();report.planChild=topTest();
 v.fit();setMode('sideways');ok(v.nodes.length===224,'whole tree');
 let tips=0;
 for(const row of v.nodes){
   ok(row.path.length===row.lng,'one segment per physical ply');
   row.path.forEach((p,j)=>near(p[1],v.hy+(17-j)*v.step,'side ply height'));
   for(const arc of row.forks||[]){
     if(!arc)continue;
     arc.forEach((p,j)=>near(p[1],v.hy+(17-j)*v.step,'cut level'));
   }
 }
 for(const p of v.hits){
   if(!p.aggregate||!p.leaf)continue;
   const e=reachPly(p.parent,p.w,p.ply,true);
   ok(!e.cut&&e.s.term&&e.s.q.length===p.ply,'nonterminal tip');
   ok(e.s.ws[0]===p.w&&game.line(e.s).some(a=>a.length===5),'tip witness');
   tips++;
 }
 ok(tips>=224,'all 224 principal tips');report.terminalBundles=tips;
 for(let k=1;k<=35;k++){
   // A height is never a playable position. Picking anywhere on a
   // descendant must only identify the first as-yet-unplayed reply.
   const y=v.project(0,0,k)[1];
   const hit=r.at(v.w/2,y);ok(hit===0||hit===2,'only next ply '+k);
   ok(state===root&&!half&&stepIndex===0,'preview touched the game');
 }
 const shot=async w=>{
   const pos=state,step=stepIndex,n=pos.q.length;
   const d=game.distribution(pos);
   const tip=filamentPlan(pos).byW.get(w).bands.at(-1);
   ok(!grid[w].disabled&&grid.filter(a=>!a.disabled).length===225-n,'current board '+n);
   r.click(n+3,false,{bin:tip});
   ok(!r.pin&&state===pos,'deep commit blocked');
   r.click(n+1,false,{bin:tip});
   ok(r.pin&&r.w===w&&state===pos&&!$('branchAction').hidden,'preview this branch');
   if(n%4===1)$('branchGo').click();else r.click(n+1,true,{bin:tip});
   ok(half&&stepIndex===step+1&&state.q[n]===w&&grid.every(a=>a.disabled),'only white committed');
   const pending=state;
   r.commit();r.click(n+1,false,{bin:tip});grid[(w+1)%225].click();
   ok(state===pending&&half&&stepIndex===step+1,'no duplicate move during black response');
   const deadline=performance.now()+10000;
   while(half&&performance.now()<deadline)await waitFrame();
   ok(!half&&stepIndex===step+2&&state.q[n+1]===d.bs[w],'fixed black');
   ok(eq(state.term?state.parent:state,v.s),'fractal focus');
 };
 await shot(97);
 ok(state.q.join()==='112,97,98'&&v.s===state,'choose H9');
 ok(game.distribution(v.s).xs.length===222,'children after H9');
 $('upLayer').click();draw();
 ok(!r.current()&&!$('resumeHere').hidden&&state!==root&&v.s===root,'ancestor review is read-only');
 ok(!r.previewMove(parseMove('I9')),'cannot move from an inactive ancestor');
 $('resumeHere').click();draw();
 ok(r.current()&&$('resumeHere').hidden&&eq(state,v.s),'locate from ancestor');
 $('undo').click();ok(state===root,'undo pair');
 const far=reachPly(root,97,35,true).s;
 activate({from:v,s:far});ok(state===root,'far terminal not playable');
 let steps=0;
 while(!state.term&&steps<17){
   draw();const s=state,d=game.distribution(s),w=d.ordered[0];
   ok(r.nextPly()===s.q.length+1,'next ply');
   if(s.q.length===33){
     setMode('oblique');
     const unit=grid[112].firstElementChild.getBoundingClientRect().width;
     near(v.a*STONE,unit,'full final filament = board stone');
     report.finalStonePx=unit;
     const p=filamentPlan(v.s);
     ok(p.final&&v.nodes.length===192,'one game per final white');
     ok(v.nodes.every(a=>a.bands.length===1&&a.bands[0].hi-a.bands[0].lo===1),'192 unit fibres');
     v.zoom(v.hx,v.hy,.69);draw();$('sameScale').click();draw();
     near(v.a*STONE,unit,'snap to stone');
   }
   await shot(w);steps++;
   ok(state.q.length===steps*2+1&&state.q.at(-1)===d.bs[w],'fixed response');
 }
 ok(steps===17&&state.term&&state.q.length===35&&r.ply===0,'complete branch');
 ok(grid.every(a=>a.disabled)&&!$('branchAction').offsetHeight,'terminal lock');
 report.fullSelections=steps;
 resetGame();setMode('overhead');
 const anchor=positionKey(state);
 for(const level of [1.8,2.6,4.6,2.4,.34]){
   v.zoom(v.hx,v.hy,level);draw();
   ok(positionKey(v.s)===anchor&&positionKey(state)===anchor,'zoom cannot auto-choose');
 }
 v.fit();setMode('oblique');
 const sample=v.nodes.find(a=>a.w===97);
 ok(sample.path.length===35,'oblique route length');
 v.fit();loadCase();draw();
 ok(game.distribution(state).xs.length===208,'O10 case');
 const dd=game.distribution(state),o=parseMove('O10');
 const h=report.ends=histogram(dd.ds);
 ok(h[27]===167&&h[29]===8&&h[31]===33&&dd.ds[o]===31,'original spectrum');
 ok(cell(dd.bs[o])==='K12'&&cell(dd.bs[0])==='G12'&&dd.ds[0]===27,'original lookup');
 r.hover(o);
 ok(grid[o].classList.contains('hintWhite')&&grid[dd.bs[o]].classList.contains('hintBlack'),'answer highlighted');
 r.close();ok(state.q.length===17&&stepIndex===16,'preview preserves O10 position');
 const cache=positionKey(state);
 const until=performance.now()+100000;
 while(queryState&&performance.now()<until)await waitFrame();
 const list=reviewCache.get(cache)?.rows;
 ok(list&&list.length===29,'review results');
 const reply=list.find(x=>x.w===o);
 ok(cell(reply.line[0])==='E11'&&reply.end===27&&checkAttack(state,o,reply.line),'O10 verified alternative');
 const wrong=reply.line.slice();wrong[0]=o;
 ok(!checkAttack(state,o,wrong),'reject occupied attack');
 const wrong2=reply.line.slice();wrong2[1]=o;
 ok(!checkAttack(state,o,wrong2),'reject invalid defence');
 for(const a of list)ok(a.end<dd.ds[a.w]&&checkAttack(state,a.w,a.line),'alternative evidence');
 report.review=list.length;
 $('watch').click();showPair(31);
 ok($('duel').open&&activePair.base.length===31&&activePair.alt.length===27,'dual replay');
 $('exitDuel').click();ok(positionKey(state)===cache&&!half,'no replay mutation');
 $('remaining').click();
 ok(remaining&&grid[o].textContent==='14','remaining count');
 $('remaining').click();ok(grid[o].textContent==='31','absolute count');
 if(numbers)$('numbers').click();
 resetGame();v.fit();setMode('sideways');motion=saved;requestRedraw();
 return {checks:n,report,ms:Math.round(performance.now()-t0)};
})()
