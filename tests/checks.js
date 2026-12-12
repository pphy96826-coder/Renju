(async()=>{
 const nav=front, saved=motion;
 const report={};
 let cnt=0;
 const assert=(ok,msg)=>{if(!ok)throw Error(msg);cnt++};
 const near=(a,b,msg)=>assert(Math.abs(a-b)<1e-7,msg+' '+a+' '+b);
 const frames=async n=>{for(let i=0;i<n;i++)await waitFrame()};
 const t0=performance.now();
 assert(ready&&game.distribution(game.root).xs.length===224,'root');
 assert(grid.filter(a=>a.disabled).length===1,'empty board');
 assert(tree.nodes.length===224&&tree.twigs.length===35,'opening tree');
 for(const w of tree.d.xs){
   const u=game.advance(game.root,w);
   const d=game.distribution(u);
   assert(d.xs.length===222,'reply count');
   const o=optical(u);
   const sum=o.flow.limbs.reduce((z,segments)=>z+(segments[0]?.weight||0),0);
   const share=shares(game.root)[w];
   near(inheritedWidth(game.root,w)*sum/NEST,254*share,'level width');
   const q=openingName(u);
   if(q)report[q[0]]=(report[q[0]]||0)+1;
   assert(o.activeNodes.length===222,'mask');
   assert(d.max===u.finish,'depth');
 }
 assert(report['花月']===4&&report['浦月']===4,'openings');
 const q=game.follow([97]);
 popupInfo({s:q});assert($('popName').textContent==='花月','flower');
 const r=game.follow([96]);
 popupInfo({s:r});assert($('popName').textContent==='浦月','moon');
 assert(lineName(q)==='H8 H9 I9'&&lineName(r)==='H8 G9 G7','main lines');
 motion=false;nav.fit();nav.draw(0);
 assert(nav.hits.length===225,'all root hits');
 const selected=nav.hits.find(x=>x.n?.w===97);
 const target=nav.hit(selected.x,selected.y);
 assert(eq(q,target.s),'hit H9');
 preview(target,40,68);assert(!$('popup').hidden&&$('popSeq').textContent===lineName(q),'opening preview');dismissTip();
 const copy=tree.byW.get(97).p;
 nav.zoom(selected.x,selected.y,2.8);
 near(nav.proj(copy)[0],selected.x,'pointer anchor x');near(nav.proj(copy)[1],selected.y,'pointer anchor y');
 const before=nav.proj(copy);
 nav.pan(-17,24);near(nav.proj(copy)[0],before[0]-17,'drag x');near(nav.proj(copy)[1],before[1]+24,'drag y');
 nav.z=7.5;nav.cx=copy[0];nav.cy=copy[1];nav.draw(0);
 const until=performance.now()+40000;
 while((!photos.has(':97')||photos.size<4)&&performance.now()<until)await frames(1);
 assert(photos.has(':97')&&photos.size>=4,'sibling crowns');
 nav.z=13;nav.draw(0);
 const sub=nav.hits.find(h=>h.pair===97&&h.n);
 assert(!!sub,'next-level miniature hit');
 const deep=nav.hit(sub.x,sub.y);
 assert(deep.s.ws[0]===97&&deep.s.ws[1]===sub.n.w&&deep.s.q.length===5,'nested click');
 assert(state===game.root,'lens navigation does not alter game');
 nav.fit();
 const f=[];let s=game.root;
 while(!s.term){
   const d=game.distribution(s),o=optical(s);
   assert(d.xs.length===225-s.q.length&&o.activeNodes.length===d.xs.length,'legal board');
   const list=d.ordered;
   for(const twig of tree.twigs){
     near(twig.nodes.reduce((sum,n)=>sum+o.flow.weights[n.w]*254,0),o.flow.sprays[twig.i],'twig width');
   }
   for(let i=1;i<list.length;i++){
     const a=list[i-1],b=list[i];
     assert(Math.sign(d.counts[a]-d.counts[b])===Math.sign(o.flow.weights[a]-o.flow.weights[b]),'exact terminal-count order');
   }
   near(o.flow.sprays.reduce((a,b)=>a+b,0),254,'root width');
   const w=list[0],n=tree.byW.get(w),u=game.advance(s,w);
   f.push(w);
   if(!u.term){
     nav.cx=n.p[0]+.137;nav.cy=n.p[1]+.241;nav.z=47;
     const old=nav.proj(n.p);nav.normalize();
     assert(eq(nav.frontier,u),'descended: '+s.q.length);
     const next=nav.proj(MID);
     near(next[0],old[0],'rebase x');near(next[1],old[1],'rebase y');
     near(nav.z,47/NEST,'local scale');
   }
   s=u;
 }
 report.longest=lineName(s);
 assert(s.q.length===35&&game.line(s).length>=1&&f.length===17,'longest');
 while(nav.frontier.parent){
   const prev=nav.frontier,w=prev.ws.at(-1);
   nav.z=1;nav.cx=MID[0];nav.cy=MID[1];nav.normalize();
   const p=nav.proj(tree.byW.get(w).p);
   near(p[0],nav.w/2,'return x');near(p[1],nav.h/2,'return y');
   assert(eq(prev.parent,nav.frontier),'ascended');
 }
 assert(eq(nav.frontier,game.root),'zoom returned');nav.fit();
 assert(state===game.root,'game still unchanged');
 const [u]=parseLine('G15 I15 H15 E11');
 assert(u.term&&lineName(u)==='H8 G15 I7 I15 G9 H15 F10 E11 J6','short line');
 for(const bad of ['H8 H8','H8 H9 G9','H8 H9 I9 H9','A16','O0','32','H8 G15 I7 I15 G9 H15 F10 E11 J6 O1']){
   let error=false;try{parseLine(bad)}catch{error=true}
   assert(error,'reject '+bad);
 }
 const [v,cut]=parseLine('H8 G15 I7 I15 G9 H15 F10 E11');
 newPosition(v,cut);
 assert(half&&document.querySelectorAll('#board .cell.B,#board .cell.W').length===8,'half turn');
 $('redo').click();
 assert(!half&&state.term&&$('endLine').children.length>0,'winning line');
 $('undo').click();assert(!state.term&&stepIndex===6,'undo');$('redo').click();assert(state.term,'redo');
 $('reset').click();
 $('numbers').click();assert(document.querySelectorAll('#board .cell.score').length===224,'numbers');
 assert(document.querySelector('#board [data-cell="H9"] i').textContent==='35','end number');
 grid[97].click();assert(half&&stepIndex===1,'white visible');
 await new Promise(resolve=>setTimeout(resolve,90));
 assert(!half&&lineName(state)==='H8 H9 I9','black response');
 assert(document.querySelectorAll('#board .cell.score').length===222,'next numbers');
 for(const x of game.distribution(state).xs)assert(grid[x].firstChild.textContent===String(game.distribution(state).ds[x]),'cell number');
 switchTree(false);graph.resize();graph.draw(0);
 assert(graph.lines.length===2&&graph.lines[0].rows.length===224,'graph expansion');
 const row=graph.hits.find(p=>p.cut&&p.s.q.length===3&&p.y>14&&p.y<graph.h-14);
 assert(!!row,'graph visible');
 const g=graph.hit(row.x,row.y);assert(g.cut&&g.s.q.length===5,'white node click');
 activate(g);assert(half&&stepIndex===3,'graph half step');$('redo').click();assert(stepIndex===4&&!half,'graph black step');
 graph.draw(0);const plus=graph.hits.find(h=>h.expand&&!h.open&&h.x>0&&h.x<graph.w&&h.y>0&&h.y<graph.h);
 assert(!!plus,'sibling +');
 const item=graph.hit(plus.x,plus.y),length=graph.lines.length;graph.expand(item);assert(graph.lines.length===length+1,'graph subtree');
 graph.expand(item);assert(graph.lines.length===length,'graph fold');
 switchTree(true);newPosition(s);graph.fit();assert(graph.lines.length===17,'all deep path levels');
 for(const e of graph.lines)near(e.budget,e.rows.reduce((a,b)=>a+b.width,0),'conserved graph');
 assert($('turn').textContent==='黑方胜'&&$('ply').textContent==='第 35 手','end');
 $('reset').click();$('numbers').click();
 activate(target);
 assert(spatial&&eq(state,q)&&eq(volume.s,q),'cover enters next 3D board');
 $('reset').click();motion=saved;requestRedraw();
 return {checks:cnt,report,tiles:photos.size,offThread:capable,ms:performance.now()-t0};
})()
