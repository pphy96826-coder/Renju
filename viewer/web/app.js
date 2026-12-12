function switchTree(art){
 artView=art;
 $('live').hidden=!art;$('graph').hidden=art;
 btnState($('artMode'),art);btnState($('graphMode'),!art);
 const v=art?live:graph;
 v.resize();v.locate();invalidate(v);
}
function goToGame(mode){
 if(mode)switchTree(mode==='art');
 $('play').scrollIntoView({behavior:motion?'smooth':'instant',block:'start'});
}
function expandPanel(){
 const big=$('panel').classList.toggle('bigger');
 $('expand').innerHTML=icon(big?'close':'expand');
 $('expand').title=big?'退出放大':'放大树视图';
 btnState($('expand'),big);
 requestRedraw();
}
function bindPage(){
 $('wind').onclick=()=>{
   motion=!motion;btnState($('wind'),motion);$('wind').title=motion?'暂停风动与流光':'开启风动与流光';requestRedraw();
 };
 btnState($('wind'),motion);
 $('sound').onclick=()=>{
   sound=!sound;btnState($('sound'),sound);$('sound').innerHTML=icon(sound?'sound':'mute');
   $('sound').title=sound?'关闭落子音效':'开启落子音效';
   if(sound)audioTick(true);
 };
 $('help').onclick=()=>dialog(false);
 $('dismiss').onclick=()=>$('modal').close();
 $('modal').addEventListener('close',requestRedraw);
 $('modal').onclick=e=>{if(e.target===$('modal')){
   const r=$('modal').getBoundingClientRect();
   if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)$('modal').close();
 }};
 $('start').onclick=()=>goToGame('art');
 $('explore').onclick=()=>goToGame('graph');
 for(const b of document.querySelectorAll('[data-open]')){
   const p=parseMove(b.dataset.open);
   b.onclick=()=>{newPosition(childOf(game.root,p).s);goToGame('art')};
   b.onpointerenter=e=>{
     if(!ready||e.pointerType==='touch')return;
     const n=childOf(game.root,p).s;
     front.focus={s:n};invalidate(front);
     const r=b.getBoundingClientRect();preview({s:n},r.right,r.top);
   };
   b.onpointerleave=()=>{dismissTip();if(front){front.focus=null;invalidate(front)}};
 }
 $('artMode').onclick=()=>switchTree(true);$('graphMode').onclick=()=>switchTree(false);
 $('locate').onclick=()=>(artView?live:graph).locate();
 $('overview').onclick=()=>(artView?live:graph).fit();
 $('expand').onclick=expandPanel;
 document.addEventListener('keydown',e=>{
   if(!ready||$('modal').open||e.ctrlKey||e.metaKey||e.altKey)return;
   if(e.key==='Escape'){
     if(tipItem)dismissTip();
     else if($('panel').classList.contains('bigger'))expandPanel();
     else stopDemo();
     return;
   }
   if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
     e.preventDefault();$(e.key==='ArrowLeft'?'undo':'redo').click();
   }
 });
 const nav=Array.from(document.querySelectorAll('nav a')),hdr=document.querySelector('header');
 let changed=-1;
 const onScroll=()=>{
   const base=innerHeight*.43;
   const index=$('proof').getBoundingClientRect().top<base||window.scrollY+innerHeight>=document.body.scrollHeight-4?2:$('play').getBoundingClientRect().top<base?1:0;
   hdr.classList.toggle('frost',window.scrollY>20);
   if(index!==changed){changed=index;nav.forEach((a,i)=>a.classList.toggle('on',i===index))}
   if(!$('popup').classList.contains('pinned'))dismissTip();
 };
 addEventListener('scroll',onScroll,{passive:true});
 let resizeId;
 addEventListener('resize',()=>{clearTimeout(resizeId);resizeId=setTimeout(()=>{onScroll();starfield();for(const v of views)v.resize()},120)});
 onScroll();
}
const disabledAtStart=[...controls,...['artMode','graphMode','locate','overview','expand','numbers','copy','import','undo','redo','demo','reset'].map($)];
async function strategyBytes(offline){
 let buf;
 if(offline)buf=cacheBytes('book');
 else{
   const r=await fetch('strategy.h8');
   check(r.ok,'棋谱下载失败，请检查连接后重试。');
   buf=new Uint8Array(await r.arrayBuffer());
 }
 check(typeof DecompressionStream!=='undefined','请使用支持 gzip 解压的新版 Chrome、Safari、Edge 或 Firefox。');
 const raw=new Uint8Array(await new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
 check(raw.length===meta.size,'棋谱长度不符。');
 if(globalThis.crypto?.subtle){
   const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),x=>x.toString(16).padStart(2,'0')).join('');
   check(hash===meta.digest,'棋谱校验不通过，请重新下载。');
 }
 return raw;
}
async function initialise(){
 bindPage();
 const single=!!$('book');
 for(const b of disabledAtStart)b.disabled=true;
 if(single){$('download').href=location.href.split('#')[0];$('download').innerHTML=icon('download')+'保存离线副本'}
 atlasImage=new Image();
 atlasImage.src=single?'data:image/webp;base64,'+$('texture').textContent.trim():'canopy.webp';
 const imageReady=atlasImage.decode();
 const load=strategyBytes(single);
 const drawStars=()=>{if(!document.hidden)starfield()};
 if(window.requestIdleCallback)requestIdleCallback(drawStars,{timeout:2200});else setTimeout(drawStars,600);
 const [,raw]=await Promise.all([imageReady,load]);
 game=new Strategy(meta,raw);
 state=game.root;historyLine=[state];
 setSceneTree();
 stampGrid();bindBoard();
 zoomBar('heroZoom',()=>front);zoomBar('liveZoom',()=>artView?live:graph);
 front=new Fractal('hero','heroZoom');live=new Fractal('live','liveZoom');
 graph=new ExactGraph();
 for(const b of disabledAtStart)b.disabled=false;
 ready=true;renderBoard();
 if(!front.showing&&$('hero').getBoundingClientRect().bottom<0)$('waiting').hidden=true;
 if(window.requestIdleCallback)requestIdleCallback(()=>{if(window.Worker)startTiles()},{timeout:1250});
 const s=new URLSearchParams(location.search).get('moves');
 if(s)try{const [g,cut]=parseLine(s);newPosition(g,cut);goToGame()}catch(e){notify(e.message)}
 requestRedraw();
}
document.addEventListener('DOMContentLoaded',()=>{
 initialise().catch(e=>{
   console.error(e);
   $('waiting').hidden=false;$('waiting').classList.add('bad');
   $('waiting').querySelector('span').textContent='加载未完成。'+e.message;
   $('notice').textContent='棋谱暂未就绪，请重新加载。';
 });
},{once:true});
