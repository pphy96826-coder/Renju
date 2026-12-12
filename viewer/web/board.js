// The history index counts individual stones. The strategy always stores
// complete pairs. Odd indices let the player stop between White and Black.
const grid=[],starsAt=new Set([48,56,112,168,176]);
let cursor=97,replyTimer=0,autoStep=0;
function stampGrid(){
 const b=$('board'),frag=document.createDocumentFragment();
 const axis=(x,y,text)=>{
   const v=document.createElement('span');v.className='axis';v.style.left=x+'%';v.style.top=y+'%';
   v.textContent=text;v.setAttribute('aria-hidden','true');frag.append(v);
 };
 for(let j=0;j<15;j++){
   const k=6.25*(j+1);
   axis(2.3,k,15-j);axis(k,97.64,String.fromCharCode(65+j));
 }
 for(const i of R){
   const v=document.createElement('button');
   v.style.left=(i%15+.5)*6.25+'%';v.style.top=(Math.floor(i/15)+.5)*6.25+'%';
   v.dataset.cell=cell(i);v.tabIndex=-1;v.innerHTML='<i></i>';
   v.onpointerenter=e=>{if(e.pointerType!=='touch')hoverCell(i)};
   v.onpointerleave=()=>hoverCell(-1);
   v.onclick=()=>playWhite(i);
   v.onfocus=()=>{if(v.matches(':focus-visible'))hoverCell(i)};
   v.onblur=()=>hoverCell(-1);
   v.onkeydown=e=>{
     const actions={ArrowRight:1,ArrowLeft:-1,ArrowUp:-15,ArrowDown:15};
     if(!(e.key in actions))return;
     e.preventDefault();e.stopPropagation();
     let pos=i;
     do{pos=(pos+225+actions[e.key])%225}while(grid[pos].disabled&&pos!==i);
     setCursor(pos);grid[pos].focus({preventScroll:true});
   };
   frag.append(v);grid.push(v);
 }
 b.append(frag);
}
function setCursor(i){
 if(grid[cursor])grid[cursor].tabIndex=-1;
 cursor=i;if(i>=0)grid[i].tabIndex=0;
}
let previewSquares=[];
function pointAtBoard(item){
 if(!ready)return;
 const link=item?.s&&item.s.q.length>state.q.length&&includesPath(state,item.s)&&!half;
 const w=link?item.s.q[state.q.length]:-1,b=link?item.s.q[state.q.length+1]:-1;
 if(w<0&&!previewSquares.length||w===previewSquares[0]&&b===previewSquares[1])return;
 for(const i of previewSquares)grid[i].classList.remove('hintWhite','hintBlack');
 previewSquares=[];
 if(link){
   previewSquares=[w,b];grid[w].classList.add('hintWhite');grid[b].classList.add('hintBlack');
   readMove(w);
 }else if(hoverBoard>=0)readMove(hoverBoard);else updateNotice();
}
function showEnd(end,s){
 return remaining?end-s.q.length:end;
}
function pickerStats(w=-1){
 if(!ready)return;
 const done=state.term&&!half,n=stepIndex+1;
 const d=game.distribution(state);
 const target=w>=0&&d.ds[w]&&!half;
 const sh=target?replyShape(state,w):boardShape(state);
 const at=state.q.length+(target?2:0);
 const total=terminalCount(sh);
 const key=positionKey(state)+'/'+w+'/'+n;
 if($('lensData').dataset.key===key)return;
 $('lensData').dataset.key=key;
 const bits=[];
 for(let i=0;i<sh[0].length;i++)if(sh[0][i]){
   const m=sh[0][i],end=at+2*i;
   bits.push('<i style="width:'+100*m/total+'%;background:'+hs(endHue(end),94,69)+'"></i>');
 }
 $('fanMeter').innerHTML=bits.join('');
 const pair=target?childOf(state,w).s:state;
 const name=openingName(pair)?.[0];
 $('pickerTitle').textContent=target?(name?name+' · ':'')+'白 '+cell(w)+' → 黑 '+cell(d.bs[w]):done?'黑棋成五':half?'黑方应对':'白 '+(n+1)+' · '+d.xs.length+' 个落点';
 $('pickerInfo').textContent=fineNum.format(total)+' 条棋序';
 $('pickerPrompt').textContent=target?'点击落子，展开这一支':done?'可悔棋或重新开局':half?'等待谱定黑着':'悬停预览，落子后展开下一层';
 $('pickerCount').textContent=target&&pair.term?'黑方直接成五':done?'终局':(225-pair.q.length)+' 个后续白应';
 if(!target)$('pickerCount').textContent=done?'第 '+n+' 手':'';
}
function readMove(w){
 pickerStats(w);
 const d=game.distribution(state),end=d.ds[w],n=state.q.length;
 $('notice').textContent='白 '+cell(w)+' · 黑 '+cell(d.bs[w]);
 $('deadline').textContent='原谱 '+n+' + '+(end-n)+' = '+end+' 手';
}
function hoverCell(i){
 if(!ready||spatial&&volume?.directory.pin)return;
 if(hoverBoard>=0){
   grid[hoverBoard].classList.remove('ghost');
   const response=game.distribution(state).bs[hoverBoard];
   grid[response]?.classList.remove('hintBlack');
 }
 hoverBoard=-1;
 if(i>=0&&!half&&!state.term&&!grid[i].disabled){
   if(volume?.directory.ply)volume.directory.close();
   if(spatial&&volume&&!eq(volume.s,state))volume.locate();
   hoverBoard=i;grid[i].classList.add('ghost');
   grid[game.distribution(state).bs[i]].classList.add('hintBlack');
   readMove(i);
 }else updateNotice();
 invalidate(live);invalidate(graph);invalidate(volume);
}
function updateNotice(){
 pickerStats();
 const n=state.q.length;
 $('notice').textContent=half?'黑方应在 '+cell(state.q.at(-1))+'，点「前进」查看':state.term?'黑方在 '+cell(state.q.at(-1))+' 合法成五':
   numbers?(remaining?'从白 '+(n+1)+' 起计，亮框标出最长':'格内是原谱终局手数'):n===1?'点击空点落白子，黑方自动应对':movePair(state)+'　已落 '+n+' 手';
 $('deadline').textContent=state.term&&!half?'共 '+n+' 手':(remaining&&numbers?'最多再走 '+(state.finish-stepIndex-1)+' 手':'原谱最长至 '+state.finish+' 手');
}
function renderTrack(){
 const q=historyLine.at(-1).q;
 const t=$('track'),frag=document.createDocumentFragment();
 q.forEach((p,i)=>{
   const b=document.createElement('button');
   b.innerHTML='<i class="pearl '+(i%2?'':'dark')+'">'+(i+1)+'</i>'+cell(p);
   b.className=i===stepIndex?'current':i>stepIndex?'future':'';
   b.title='第 '+(i+1)+' 手 · '+(i%2?'白 ':'黑 ')+cell(p);
   if(i===stepIndex)b.setAttribute('aria-current','step');
   b.onclick=()=>seek(i);
   frag.append(b);
 });
 t.replaceChildren(frag);
 const current=t.children[stepIndex];
 t.scrollLeft=Math.max(0,current.offsetLeft-(t.clientWidth-current.offsetWidth)*.6);
}
function renderBoard(newMove=-1){
 previewSquares=[];
 hoverBoard=-1;
 const done=!half&&state.term,d=game.distribution(state);
 const used=new Int16Array(225);
 for(let k=0;k<=stepIndex;k++)used[state.q[k]]=k+1;
 const focused=grid.includes(document.activeElement);
 for(const i of R){
   const b=grid[i],move=used[i],label=cell(i);
   let cls='cell',text='',info='';
   b.disabled=!!(move||done||half);
   if(move){
     cls+=(move%2?' B':' W')+(move===stepIndex+1?' last':'')+(newMove===i?' new':'');
     text=move;info=(move%2?'黑':'白')+'，第 '+move+' 手';
   }else{
     if(starsAt.has(i))cls+=' star';
     if(half&&i===state.q.at(-1)){cls+=' clue';info='黑应'}
     if(!done&&!half){
       const final=d.ds[i];
       info='白棋，黑应 '+cell(d.bs[i])+'，原谱最长至第 '+final+' 手，还可走 '+(final-state.q.length)+' 手';
       if(numbers){
         const hue=endHue(final);
         cls+=' score'+(final===d.max?' max':'');text=showEnd(final,state);
         b.style.setProperty('--shade',hs(hue,58,23,.94));b.style.setProperty('--hue',hs(hue,92,88));b.style.setProperty('--ring',hs(hue,82,74,.55));
       }
     }
   }
   b.className=cls;
   const lab=label+' '+info;
   b.setAttribute('aria-label',lab);
   if(b.firstChild.textContent!==String(text))b.firstChild.textContent=text;
 }
 setCursor(!done&&!half?(cursor>=0&&!grid[cursor].disabled?cursor:d.ordered[0]):-1);
 if(focused&&cursor>=0)grid[cursor].focus({preventScroll:true});
 $('endLine').innerHTML=done?game.line(state).map(a=>{
   const x=a[0],y=a.at(-1);
   return '<line x1="'+(x%15+1)+'" x2="'+(y%15+1)+'" y1="'+(Math.floor(x/15)+1)+'" y2="'+(Math.floor(y/15)+1)+'" stroke="#ffdd8f" stroke-width=".092" stroke-linecap="round"/>';
 }).join(''):'';
 $('turn').textContent=half?'轮到黑方':done?'黑方胜':'白方选点';
 $('sideStone').classList.toggle('dark',done||half);
 $('ply').textContent='第 '+(stepIndex+(done?1:2))+' 手';
 $('undo').disabled=stepIndex===0;$('redo').disabled=stepIndex===historyLine.at(-1).q.length-1;
 $('numbers').disabled=done||half;btnState($('numbers'),numbers);
 $('remaining').hidden=!numbers||done||half;
 btnState($('remaining'),remaining);
 $('remaining').textContent=remaining?'看终局':'看剩余';
 $('numberText').textContent=remaining&&numbers?'最多剩余':'原谱最长';
 updateNotice();renderTrack();
 if(ready)reviewFor(state);
 const pinned=volume?.directory;
 if(spatial&&pinned?.pin&&pinned.anchor===state&&pinned.current()){
   pointAtBoard(childOf(state,pinned.w));
   $('pickerPrompt').textContent='已选中，确认后落子';
 }
}
function stopDemo(){
 if(automatic!=null)clearTimeout(automatic);
 automatic=null;autoStep=0;
 $('demo').innerHTML=icon('play')+'最长线演示';btnState($('demo'),false);
}
function put(i,animate=false,keep=false){
 clearTimeout(replyTimer);replyTimer=0;
 stepIndex=clamp(i,0,historyLine.at(-1).q.length-1);
 state=historyLine[Math.ceil(stepIndex/2)];half=!!(stepIndex%2);
 if(animate)audioTick(half);
 dismissTip();
 renderBoard(animate?state.q[stepIndex]:-1);
 front.focus=null;graph.focus=null;live.focus=null;volume.focus=null;
 volume.sync();
 if(!keep||!artView)live.locate();
 if(!keep||artView||spatial)graph.locate();
 requestRedraw();
}
function seek(i){stopDemo();put(i)}
function playWhite(i){
 if(!ready||half||state.term||replyTimer||!game.distribution(state).ds[i])return;
 stopDemo();
 const next=childOf(state,i).s;historyLine=game.path(next);
 put(next.q.length-2,true);
 replyTimer=setTimeout(()=>{put(next.q.length-1,true)},motion?275:45);
}
function newPosition(s,cut=false,keep=false){
 stopDemo();historyLine=game.path(s);
 put(s.q.length-1-Number(cut),false,keep);
}
function activate(item){
 if(!item||item.expand||!ready)return;
 // The tree views may display adjacent replies but never invent a prefix.
 if(item.from===volume||item.from===live||item.from===graph||item.from===front){
   if(!item.s||half||state.term||!item.s.parent||!eq(item.s.parent,state)){
     notify('请先在棋盘选下一手。要更换已走的白着，请先悔棋。');return;
   }
   if(item.from===volume){
     playWhite(item.s.ws.at(-1));return;
   }
 }
 const linked=item.from===live||item.from===graph;
 if(linked&&item.from===graph&&item.s&&!item.cut&&!item.s.term)graph.expanded.add(positionKey(item.s));
 newPosition(item.s,item.cut,linked);
 if(item.from===graph){
   graph.layout();
   const here=graph.lines.find(r=>eq(r.s,state.parent||state)),row=here?.rows.find(r=>r.w===state.ws.at(-1));
   if(row&&item.y!=null)graph.cy=row.y-(item.y-graph.h*.5)/graph.z;
 }
 if(item.from===front)goToGame('volume');
}
function resetGame(){newPosition(game.root);front.fit()}
function runDemo(){
 if(automatic!==null){stopDemo();return}
 if(state.term&&!half)resetGame();
 clearTimeout(replyTimer);replyTimer=0;
 $('demo').innerHTML=icon('pause')+'暂停演示';btnState($('demo'),true);
 const advance=()=>{
   if(half){put(stepIndex+1,true)}
   else if(!state.term){
     const w=game.distribution(state).ordered[0];
     historyLine=game.path(childOf(state,w).s);put(stepIndex+1,true);
   }
   if(state.term&&!half){stopDemo();return}
   automatic=setTimeout(advance,half?360:658);
 };
 automatic=setTimeout(advance,130);
}
function parseLine(str){
 const words=str.normalize('NFKC').trim().toUpperCase().split(/[\s,、→;|·。\-]+/).filter(Boolean);
 check(words.length>0,'请输入坐标。');
 const moves=words.map(parseMove);
 const whole=moves[0]===112;
 check(moves.length<=(whole?35:17),'超出本棋谱最长手数。');
 let s=game.root;
 for(let j=whole?1:0;j<moves.length;j+=whole?2:1){
   s=game.advance(s,moves[j]);
   if(whole&&j+1<moves.length)
     check(moves[j+1]===s.q.at(-1),'第 '+(j+2)+' 手与棋谱不符，应为 '+cell(s.q.at(-1))+'。');
 }
 return [s,whole&&moves.length%2===0];
}
function dialog(importing){
 dismissTip();
 $('modalTitle').textContent=importing?'导入棋谱':'使用说明';
 $('tips').hidden=importing;$('jump').hidden=!importing;
 $('formError').textContent='';$('modal').showModal();
 if(importing)$('sequence').focus();requestRedraw();
}
function bindBoard(){
 $('undo').onclick=()=>seek(stepIndex-(half?1:2));$('redo').onclick=()=>seek(stepIndex+(half?1:2));
 $('reset').onclick=resetGame;$('demo').onclick=runDemo;
 $('remaining').onclick=()=>{remaining=!remaining;renderBoard();volume.refresh();requestRedraw()};
 $('numbers').onclick=()=>{numbers=!numbers;renderBoard();requestRedraw()};
 $('sample').onclick=()=>{$('sequence').value='H8 G15 I7 I15 G9 H15 F10 E11 J6';$('formError').textContent=''};
 $('jump').onsubmit=e=>{
   e.preventDefault();
   try{
     const [s,cut]=parseLine($('sequence').value);
     newPosition(s,cut);$('modal').close();goToGame();
   }catch(error){$('formError').textContent=error.message}
 };
 $('import').onclick=()=>dialog(true);
 $('copy').onclick=async()=>{
   const line=lineName(state,half);
   try{await navigator.clipboard.writeText(line);notify('已复制 '+(stepIndex+1)+' 手棋序')}
   catch{$('sequence').value=line;dialog(true);$('sequence').select();$('formError').textContent='已选中棋序，按系统复制快捷键即可。'}
 };
}
