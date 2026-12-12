'use strict';
const $=id=>document.getElementById(id);
const symbols={
  arrow:'M4 12h16m-6-6 6 6-6 6',upRight:'M6 18 18 6M6 6h12v12',down:'M12 3v18M5 14l7 7 7-7',
  wind:'M3 8h10a3 3 0 1 0-3-3M2 12h17a3 3 0 1 0-3-3M4 16h9a3 3 0 1 1-3 3',
  sound:'M3 9h4l5-4v14l-5-4H3ZM16 8a6 6 0 0 1 0 8M19 5a10 10 0 0 1 0 14',mute:'M3 9h4l5-4v14l-5-4H3ZM17 10l5 5m0-5-5 5',
  help:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM9 9a3 3 0 1 1 4.25 2.7C12.3 12.1 12 12.8 12 14m0 3h.01',
  github:'M9 21v-4c-4 1-4-2-6-2M15 21v-3.6c.05-1-.25-1.7-1-2 3.6-.4 6-1.6 6-6 0-1.25-.4-2.5-1.2-3.3.2-.7.45-1.92-.1-3.6-1.15-.2-2.7.5-4.1 1.45a13 13 0 0 0-5.2 0C8 3 6.3 2.3 5.3 2.5a6.1 6.1 0 0 0-.2 3.6C4.4 7 4 8.2 4 9.4c0 4.4 2.5 5.6 6 6-.8.6-1 1.35-1 2.15',
  cursor:'M4 3l6 17 2.3-7.4L20 10ZM13 13l7 7',
  split:'M12 4v5m0 0h-7v6m7-6h7v6M4 15h3v4H3v-4ZM17 15h4v4h-4ZM10 2h4v4h-4Z',
  tree:'M12 21V9M5 8l7 7 7-7M3 13l9 6 9-6M10 4l2-2 2 2-2 2Z',
  grid:'M3 3h18v18H3ZM3 9h18M3 15h18M9 3v18M15 3v18',
  undo:'M9 5 3 11l6 6M4 11h10c5 0 7 2 7 7',redo:'M15 5l6 6-6 6m5-6H10c-5 0-7 2-7 7',
  reset:'M3 11a9 9 0 1 1 2.8 7.5M3 5v6h6',play:'M6 4l14 8-14 8Z',pause:'M8 5v14M16 5v14',
  expand:'M8 3H3v5M16 3h5v5M3 16v5h5M21 16v5h-5',close:'M6 6l12 12M6 18 18 6',
  locate:'M12 2v4m0 12v4m10-10h-4M6 12H2m17 0a7 7 0 1 1-14 0 7 7 0 0 1 14 0Zm-5 0a2 2 0 1 1-4 0 2 2 0 0 1 4 0Z',
  layers:'M12 3l10 5-10 5L2 8ZM2 12l10 5 10-5M2 16l10 5 10-5',
  list:'M8 6h13M8 12h13M8 18h13M3 6h.1M3 12h.1M3 18h.1',copy:'M9 8h11v13H9ZM5 16H3V3h11v2',
  enter:'M21 5v10H4m6-6-6 6 6 6',download:'M12 3v12M6 9l6 6 6-6M3 15v5h18v-5',
  minus:'M5 12h14',plus:'M5 12h14M12 5v14',fit:'M9 3H4v5M15 3h5v5M4 16v5h5M20 16v5h-5M8 12h8'
};
function icon(key){return '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="'+symbols[key]+'"/></svg>'}
for(const el of document.querySelectorAll('[data-icon]'))el.innerHTML=icon(el.dataset.icon);
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
let motion=!reduced.matches,sound=false,soundCtx;
let game,state,half=false,numbers=false,historyLine=[],stepIndex=0,artView=true;
let volume,spatial=true,remaining=false;
let front,live,graph,tree,atlasImage,ready=false,sceneRoot,gameReady=false;
let hoverBoard=-1,automatic=null,blink=0,lastStamp=0;
const meta=JSON.parse($('config').textContent);
const controls=[$('start'),$('explore'),...document.querySelectorAll('[data-open]')];
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
const waitFrame=()=>new Promise(r=>requestAnimationFrame(r));
function eq(a,b){return a===b||a.q.length===b.q.length&&a.q.every((x,i)=>x===b.q[i])}
function includesPath(parent,s){return parent.q.length<=s.q.length&&parent.q.every((x,i)=>x===s.q[i])}
let toastHandle;
function notify(text,delay=2300){
  clearTimeout(toastHandle);$('toast').textContent=text;$('toast').hidden=false;
  toastHandle=setTimeout(()=>$('toast').hidden=true,delay);
}
function btnState(el,on){el.setAttribute('aria-pressed',String(on))}
function parseMove(t){
  if(!/^[A-O]([1-9]|1[0-5])$/.test(t))throw Error('无效坐标 '+t+'，请使用 A1 至 O15。');
  return t.charCodeAt(0)-65+(15-Number(t.slice(1)))*15;
}
function cacheBytes(id) {
  const txt=$(id).textContent;
  if(Uint8Array.fromBase64)return Uint8Array.fromBase64(txt);
  const bytes=atob(txt),out=new Uint8Array(bytes.length);
  for(let i=0;i<bytes.length;i++)out[i]=bytes.charCodeAt(i);
  return out;
}
function starfield(){
 const el=$('stars'),px=Math.min(1.65,devicePixelRatio||1),w=innerWidth,h=innerHeight;
 el.width=w*px;el.height=h*px;
 const c=el.getContext('2d'),rand=rng(173);
 c.scale(px,px);
 for(let j=0;j<w*h/1850;j++){
   const x=rand()*w,y=rand()*h,b=rand();
   c.globalAlpha=.1+rand()*.47;
   disk(c,[x,y],.23+b**5*1.1,hs(182+rand()*91,80,80));
   if(b>.98)radiance(c,[x,y],9,201,.54);
 }
 c.globalAlpha=1;
 // Faint, low ridges of light at the horizon.
 const band=(hue,alpha,offset,x1,width)=>{
   for(let j=0;j<29;j++){
     const path=cubic([-2,h*(.87+offset+j*.002)],[x1*w,h*(.51+j*.007)],[w*.4,h*(1.2-j*.003)],[w*1.06,h*(.74-j*.002)],63);
     stroke(c,path,width,hs(hue,86,63,alpha*(1-j/32)));
   }
 };
 band(189,.050,0,.13,.59);band(247,.035,-.12,.27,.72);
}
function lineName(s,cut=false){
  const len=s.q.length-(cut?1:0);
  return s.q.slice(0,len).map(cell).join(' ');
}
function movePair(s,cut=false){
  const q=s.q,n=q.length;
  return n===1?'黑 H8':cut?'白 '+cell(q[n-2]):'白 '+cell(q[n-2])+' · 黑 '+cell(q[n-1]);
}
function openingName(s,cut=false){
  if(s.q.length-(cut?1:0)<3)return null;
  // D4 and I7 in the Chinese rules, appendix I. No label applies unless
  // the actual first three stones match under a whole-board D4 transform.
  if(s.rep===97&&D[s.k][98]===s.q[2])return ['花月','直指 · D4','白二正贴天元，黑三斜接，两黑一白占据小方格的三个角。白四可封黑棋斜线的一端，也可尝试反击。'];
  if(s.rep===96&&D[s.k][126]===s.q[2])return ['浦月','斜指 · I7','白二斜贴天元，黑三沿另一条斜线与黑一相连。白二与黑三之间隔一格，可以观察两条斜线上的攻防。'];
  return null;
}
function drawMini(s,cut){
 const a=$('mini'),c=a.getContext('2d');
 const ps=s.q.slice(0,s.q.length-(cut?1:0)),N=330,S=20,O=25;
 const bg=c.createLinearGradient(0,0,N,N);bg.addColorStop(0,'#295671');bg.addColorStop(1,'#192a50');
 c.fillStyle=bg;c.fillRect(0,0,N,N);c.strokeStyle='#98cce888';c.lineWidth=1.3;
 for(let j=0;j<15;j++){
   const x=O+S*j;
   c.beginPath();c.moveTo(O,x);c.lineTo(N-O,x);c.moveTo(x,O);c.lineTo(x,N-O);c.stroke();
   c.font='12px sans-serif';c.textAlign='center';c.textBaseline='middle';c.fillStyle='#cce1f4';
   if(j%2===0){c.fillText(String(15-j),11,x);c.fillText(String.fromCharCode(65+j),x,315)}
 }
 const xy=p=>[O+p%15*S,O+Math.floor(p/15)*S];
 for(const x of [48,56,112,168,176])disk(c,xy(x),3.35,'#bbd6ed');
 ps.forEach((p,i)=>{
   const pos=xy(p);disk(c,pos,9.4,i%2?'#f6fbff':'#07101e');
   c.strokeStyle=i===ps.length-1?'#6cffe2':'#bed8f9a0';c.lineWidth=i===ps.length-1?2:1;c.stroke();
   c.font='600 12px sans-serif';c.fillStyle=i%2?'#1b2541':'#edf6ff';c.fillText(i+1,...pos);
 });
}
let tipItem=null;
function popupInfo(item){
 const {s,cut=false}=item;
 const num=s.q.length-(cut?1:0);
 const data=openingName(s,cut);
 const text=num===1?'天元':data?data[0]:'白二 '+cell(s.q[1]);
 $('popName').textContent=text;
 $('popN').textContent=(data?data[1]+' · ':'')+'第 '+num+' 手';
 $('popRole').textContent=cut?'白方落子':s.term?'黑方成五':'最近落子';
 $('popPair').textContent=movePair(s,cut);
 $('popMaxLabel').textContent=s.term&&!cut?'对局结束':'原谱最长至第 '+s.finish+' 手';
 $('popMax').textContent=s.term&&!cut?'黑胜':'还可走 '+(s.finish-num)+' 手';
 if(s.parent){
   $('popScope').textContent=(cut?'黑应 '+cell(s.q.at(-1))+' · ':'')+fineNum.format(terminalCount(boardShape(s)))+' 根';
 }else $('popScope').textContent='224 种白二';
 $('popStory').textContent=data?data[2]:s.term&&!cut?'最后一手合法成五。':cut?'点击后可停在白着，单步查看黑应。':num===1?'黑一固定在棋盘中心 H8。':'下一层有 '+(225-num)+' 个合法白应。';
 if(item.aggregate){
   const n=item.parent.q.length;
   const count=item.leaf?item.amount:countAt(replyShape(item.parent,item.w),n+2,num)[0];
   $('popStory').textContent='白 '+cell(item.w)+' 这支有 '+fineNum.format(count)+(item.leaf?' 条棋序在本层成五。':' 条棋序经过本层。')+' 这里展示其中一条。';
 }
 $('popSeq').textContent=lineName(s,cut);drawMini(s,cut);
}
function preview(item,x,y,pin=false){
 pointAtBoard(item);
 const p=$('popup');
 if(!item){dismissTip();return}
 if(!tipItem||!eq(tipItem.s,item.s)||!!tipItem.cut!==!!item.cut||pin!==p.classList.contains('pinned')){
   popupInfo(item);p.classList.toggle('pinned',pin);p.querySelector('.popBtns').hidden=!pin;
   p.hidden=false;tipItem=item;
   item.width=p.offsetWidth;item.height=p.offsetHeight;
 }
 const w=tipItem.width,h=tipItem.height;
 const left=pin?(innerWidth-w)/2:(x+w+32<innerWidth?x+20:x-w-20);
 p.style.left=clamp(left,9,innerWidth-w-9)+'px';
 p.style.top=clamp(pin?(innerHeight-h)/2:y-h*.47,9,innerHeight-h-9)+'px';
}
function dismissTip(){
 const d=volume?.directory;
 if(spatial&&d?.pin&&d.current()&&d.anchor===state)pointAtBoard(childOf(state,d.w));
 else pointAtBoard(null);
 $('popup').hidden=true;$('popup').classList.remove('pinned');tipItem=null;
}
$('popCancel').onclick=dismissTip;
$('popGo').onclick=()=>{const t=tipItem;dismissTip();if(t)activate(t)};
document.addEventListener('pointerdown',e=>{if(tipItem&&!$('popup').contains(e.target))dismissTip()},true);
function audioTick(white){
  if(!sound)return;
  try{
    soundCtx??=new (window.AudioContext||window.webkitAudioContext)();
    const a=soundCtx,o=a.createOscillator(),g=a.createGain(),t=a.currentTime;
    o.type='sine';o.frequency.value=white?685:406;
    o.frequency.exponentialRampToValueAtTime(white?432:234,t+.07);
    g.gain.setValueAtTime(.0001,t);g.gain.exponentialRampToValueAtTime(.09,t+.002);g.gain.exponentialRampToValueAtTime(.0001,t+.105);
    o.connect(g);g.connect(a.destination);o.start(t);o.stop(t+.12);
  }catch{sound=false;btnState($('sound'),false)}
}
