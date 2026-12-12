// This reader never changes the book. It accepts only a verifiable
// continuous-four strategy with a strictly earlier worst-case terminal.
const demoLine='I9 I7 G8 H9 J12 I10 F8 D10';
let queryWorker=null,queryState=null,queryIndex=0,reviewed=null,activePair=null,duelFrame=0,duelTimer=0;
const reviewCache=new Map();
function checkAttack(s,w,line){
 const d=game.distribution(s),end=s.q.length+1+line.length;
 if(!d.ds[w]||!line.length||!(line.length%2)||line.length>9||end>=d.ds[w])return false;
 let B=s.B,W=s.W|bit[w];
 const q=s.q.concat(w);
 if(fives[w].some(([m])=>(W&m)===m))return false;
 for(let i=0;i<line.length;i+=2){
   const b=line[i];
   if(!Number.isInteger(b)||b<0||b>=225||q.includes(b)||!q.some(x=>zone(b,x)))return false;
   const fixed=game.pins.get(colorKey(q));
   if(fixed!=null&&fixed!==b)return false;
   const v=judge(B,W,b);
   if(i===line.length-1)return v===1;
   if(v!==0)return false;
   q.push(b);B|=bit[b];
   const defense=line[i+1];
   const points=wins(B,W,q.filter((_,j)=>!(j%2)));
   if(!points.length||!points.includes(defense))return false;
   // Enumerate every legal white reply. A white five (including overline)
   // invalidates the witness. All replies except the explicit continuation
   // must leave at least one legal, unblocked, unpinned exact five.
   for(const x of R){
     if((B|W)&bit[x])continue;
     const after=W|bit[x];
     if(fives[x].some(([m])=>(after&m)===m))return false;
     if(x===defense)continue;
     const forced=s.mayPin!==false&&game.pinWhite.has(x)?game.pins.get(colorKey(q.concat(x))):undefined;
     const fin=forced??points.find(y=>y!==x);
     if(fin==null||fin===x||!points.includes(fin)||judge(B,after,fin)!==1)return false;
   }
   if(points.length>1&&i+3!==line.length)return false;
   W|=bit[defense];q.push(defense);
 }
 return false;
}
function finishReview(){
 if(queryWorker)queryWorker.terminate();
 queryWorker=null;queryState=null;++queryIndex;
}
function reviewFor(s){
 if(queryState&&(queryState!==s||half))finishReview();
 const e=$('runReview'),a=$('reviewNote');
 const enabled=!half&&!s.term&&s.q.length>=7;
 e.disabled=!enabled;
 e.textContent=queryWorker?'停止复查':'复查本局';
 reviewed=enabled&&reviewCache.get(positionKey(s));
 $('reviewList').hidden=$('variation').hidden=true;
 if(queryState===s){a.textContent='正在后台逐点检查。复查期间可以继续对弈。';return}
 if(half||s.term){
   a.textContent=half?'黑方应着后可继续复查。':'本局已结束。回看棋序可复查较早的局面。';return;
 }
 if(!reviewed){
   a.textContent=enabled?'原谱按固定黑着计算。用连续冲四再查每个白应，看能否提前成五。':'黑方至少有三子才能冲四。黑 7 后可与原谱比较，也可直接查看示例。';
   if(!enabled){e.disabled=false;e.textContent='查看示例'}
   return;
 }
 const {rows,short}=reviewed;
 e.textContent=rows.length?'收起对照':'重新复查';
 const scope=game.distribution(s).xs.length;
 a.textContent='复查 '+scope+' 个白应，'+(rows.length?'其中 '+rows.length+' 个有更快的胜法。点击坐标比较。':'本轮未找到更短的连续冲四。')+' 只查黑应起 9 手内的连续冲四。'+(short?short+' 个点达到搜索预算。':'');
 if(!rows.length)return;
 const l=$('reviewList');
 l.replaceChildren();l.hidden=false;
 for(const r of rows){
   const b=document.createElement('button');
   b.innerHTML=cell(r.w)+' <span>'+game.distribution(s).ds[r.w]+' → '+r.end+'</span>';
   b.title='白 '+cell(r.w)+' 后，黑改走 '+cell(r.line[0]);
   b.onpointerenter=()=>hoverCell(r.w);b.onpointerleave=()=>hoverCell(-1);
   b.onclick=()=>showAttack(r);
   r.btn=b;l.append(b);
 }
 showAttack(rows.find(r=>r.w===parseMove('O10'))||rows[0]);
}
function showAttack(r){
 for(const x of reviewed.rows)btnState(x.btn,x===r);
 let s=childOf(state,r.w).s;
 while(!s.term)s=childOf(s,game.distribution(s).ordered[0]).s;
 const alt=state.q.concat(r.w,r.line),n=state.q.length+1;
 activePair={n,base:s.q,alt,w:r.w};
 const original=game.distribution(state);
 $('variation').hidden=false;
 $('altLabel').textContent='白 '+n+' 下 '+cell(r.w)+'　原谱黑 '+cell(original.bs[r.w])+' 最迟第 '+s.q.length+' 手，改走 '+cell(r.line[0])+' 最迟第 '+r.end+' 手。';
 const trail=$('altPath');trail.replaceChildren();
 r.line.forEach((p,j)=>{
   const b=document.createElement('span');b.className=j%2?'white':'black';
   b.textContent=(j%2?'白':'黑')+(n+j+1)+' '+cell(p);trail.append(b);
 });
 const l=$('reviewList');
 l.scrollLeft=Math.max(0,r.btn.offsetLeft-l.offsetLeft-l.clientWidth*.42);
}
function startReview(){
 if(half||state.term)return;
 stopDemo();finishReview();
 if(state.q.length<7){loadCase();return}
 const s=queryState=state,seq=queryIndex;
 const note=$('reviewNote');
 reviewFor(s);
 if(!window.Worker){
   finishReview();note.textContent='此浏览器不支持后台复查。原谱仍可正常使用。';return;
 }
 const failed=()=>{
   if(seq!==queryIndex)return;
   finishReview();$('runReview').textContent='重试';
   note.textContent='复查未完成，本次未采用任何候选。原谱仍可正常使用。';
 };
 try{
   const u=URL.createObjectURL(new Blob([$('shortWorker').textContent],{type:'text/javascript'}));
   queryWorker=new Worker(u);URL.revokeObjectURL(u);
   queryWorker.onerror=failed;
   queryWorker.onmessage=async e=>{
     try{
       const {rows,short}=e.data,allowed=[];
       let stamp=performance.now();
       for(const r of rows){
         if(seq!==queryIndex||s!==state)return;
         if(checkAttack(s,r.w,r.line))allowed.push({...r,end:s.q.length+1+r.line.length});
         if(performance.now()-stamp>6){await waitFrame();stamp=performance.now()}
       }
       if(seq!==queryIndex||s!==state)return;
       finishReview();if(reviewCache.size>=12)reviewCache.delete(reviewCache.keys().next().value);
       reviewCache.set(positionKey(s),{rows:allowed,short});reviewFor(s);
     }catch(e){console.warn(e);failed()}
   };
   queryWorker.postMessage({q:s.q,ds:game.distribution(s).ds,pins:meta.pins});
 }catch{failed()}
}
function loadCase(){
 numbers=true;remaining=false;
 newPosition(parseLine(demoLine)[0]);switchTree('volume');
 volume.orient('sideways');volume.row=5;volume.refresh();
 if(!reviewed)startReview();
 $('play').scrollIntoView({behavior:motion?'smooth':'instant',block:'start'});
}
function drawDuel(canvas,out,all,upto){
 const q=all.slice(0,upto),c=canvas.getContext('2d'),S=34,N=544;
 const at=i=>[S*(1+i%15),S*(1+Math.floor(i/15))];
 const g=c.createLinearGradient(0,0,N,N);
 g.addColorStop(0,'#214758');g.addColorStop(1,'#1c2548');c.fillStyle=g;c.fillRect(0,0,N,N);
 for(let i=0;i<15;i++){
   const x=(i+1)*S;
   stroke(c,[[x,S],[x,N-S]],1,'#9fd7eb9c');
   stroke(c,[[S,x],[N-S,x]],1,'#9fd7eb9c');
   type3(c,[14,x],15-i,15,'#c8edfa');type3(c,[x,N-13],String.fromCharCode(65+i),15,'#c8edfa');
 }
 q.forEach((p,i)=>{
   const pt=at(p),white=i%2;
   disk(c,pt,15,white?'#f6faff':'#050e19');
   if(i===q.length-1)circle(c,pt,16,2.5,'#ffda78');
   type3(c,pt,i+1,17,white?'#0b2237':'#eff7ff',650);
 });
 const done=q.length===all.length;
 if(done){
   const B=q.reduce((m,i,j)=>j%2?m:m|bit[i],0n);
   for(const [span,e] of fives[q.at(-1)])if((span&B)===span&&!(B&e)){
     const line=R.filter(i=>bit[i]&span);
     stroke(c,line.map(at),3,'#ffe482cb');
   }
 }
 out.textContent='第 '+q.length+' 手　'+(q.length%2?'黑 ':'白 ')+cell(q.at(-1))+(done?' · 成五':'');
}
function stopPairs(){
 clearInterval(duelTimer);duelTimer=0;$('animatePair').textContent='播放';
}
function showPair(k){
 const {base,alt,n}=activePair;
 duelFrame=clamp(k,n,base.length);$('duelSlider').value=duelFrame;
 drawDuel($('origBoard'),$('origLabel'),base,duelFrame);
 drawDuel($('altBoard'),$('altMove'),alt,duelFrame);
 $('backPair').disabled=duelFrame===n;$('advancePair').disabled=duelFrame===base.length;
 if(duelFrame===base.length)stopPairs();
}
function bindReview(){
 $('caseStudy').onclick=loadCase;
 $('runReview').onclick=()=>{
   if(queryState){finishReview();reviewFor(state)}
   else if(reviewed?.rows.length){reviewCache.delete(positionKey(state));reviewFor(state)}
   else startReview();
 };
 $('watch').onclick=()=>{
   if(!activePair)return;
   dismissTip();stopDemo();
   const {base,alt,n,w}=activePair;
   $('duelCaption').textContent='白 '+n+' 落在 '+cell(w)+'，两条策略的起点相同。';
   $('origTitle').textContent='原谱 · 最迟第 '+base.length+' 手';
   $('altTitle').textContent='连续冲四 · 最迟第 '+alt.length+' 手';
   $('duelSlider').min=n;$('duelSlider').max=base.length;
   $('duel').showModal();showPair(n+1);
 };
 $('duel').onclose=()=>{stopPairs();requestRedraw()};
 $('exitDuel').onclick=()=>$('duel').close();
 $('duelSlider').oninput=()=>{stopPairs();showPair(+$('duelSlider').value)};
 $('backPair').onclick=()=>{stopPairs();showPair(duelFrame-1)};
 $('advancePair').onclick=()=>{stopPairs();showPair(duelFrame+1)};
 $('animatePair').onclick=()=>{
   if(duelTimer){stopPairs();return}
   if(duelFrame===activePair.base.length)showPair(activePair.n);
   $('animatePair').textContent='暂停';
   duelTimer=setInterval(()=>showPair(duelFrame+1),670);
 };
}
