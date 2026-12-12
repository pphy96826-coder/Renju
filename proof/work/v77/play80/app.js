'use strict';
const $=s=>document.getElementById(s),books=JSON.parse($('manifest').textContent);
const range=Array.from({length:225},(_,i)=>i),fmt=n=>n.toLocaleString('en-US');
const coord=i=>String.fromCharCode(65+i%15)+(15-Math.floor(i/15));
function point(s){if(!/^[A-O]([1-9]|1[0-5])$/.test(s))throw Error('坐标应在 A1 至 O15 之间。');return s.charCodeAt(0)-65+(15-Number(s.slice(1)))*15}
const rotate=Array.from({length:8},(_,k)=>range.map(i=>{
  const x=i%15-7,y=Math.floor(i/15)-7;
  const [u,v]=[[x,y],[-y,x],[-x,-y],[y,-x],[-x,y],[x,-y],[y,x],[-y,-x]][k];
  return 112+u+15*v;
}));
let engine,token='',request=0,answer=null,busy=false,white=[],zip=null,jumpTo;
const cells=[],root={q:[112],notes:['中心开局'],force:[],focus:[]};
let state=root;
function error(message=''){$('err').hidden=!message;$('err').textContent=message}
function worker(){
  if(engine)engine.terminate();
  token='';
  const url=URL.createObjectURL(new Blob([$('engine').textContent],{type:'text/javascript'}));
  engine=new Worker(url);URL.revokeObjectURL(url);
  engine.onerror=e=>{if(answer){answer.reject(Error(e.message||'无法读取证书。请用新版浏览器打开。'));answer=null}};
  engine.onmessage=({data:d})=>{
    if(!answer||answer.id!==d.id)return;
    if(d.progress!=null){$('progress').value=d.progress;$('notice').textContent='正在读取所选分卷 · '+d.progress+'%';return}
    if(d.error)answer.reject(Error(d.error));else answer.resolve(d.view);
    answer=null;
  };
  engine.postMessage({init:books});
}
async function directory(file){
  // Read only the ZIP directory and the compressed member selected by White 4.
  const read=async(a,n)=>new DataView(await file.slice(a,a+n).arrayBuffer());
  const a=Math.max(0,file.size-65557),end=await read(a,file.size-a);
  let k=end.byteLength-22;
  while(k>=0&&end.getUint32(k,true)!==0x06054b50)k--;
  if(k<0)throw Error('未找到 ZIP 目录。');
  const size=end.getUint32(k+12,true),offset=end.getUint32(k+16,true);
  if(size>16*1024*1024||offset+size>file.size)throw Error('ZIP 目录无效。');
  const d=await read(offset,size),map=new Map();
  for(let i=0;i<d.byteLength;){
    if(d.getUint32(i,true)!==0x02014b50)throw Error('ZIP 记录损坏。');
    const n=d.getUint16(i+28,true),path=new TextDecoder().decode(new Uint8Array(d.buffer,i+46,n));
    map.set(path,[d.getUint32(i+42,true),d.getUint16(i+10,true),d.getUint32(i+20,true),d.getUint32(i+24,true)]);
    i+=46+n+d.getUint16(i+30,true)+d.getUint16(i+32,true);
  }
  for(const v of books.volumes)if(map.get(v.path)?.[3]!==v.size)throw Error('请选择本页对应的完整证书 ZIP。');
  return async v=>{
    const [start,method,size]=map.get(v.path),h=await read(start,30);
    if(h.getUint32(0,true)!==0x04034b50||![0,8].includes(method))throw Error('不支持该 ZIP 格式。');
    const j=start+30+h.getUint16(26,true)+h.getUint16(28,true);
    const blob=file.slice(j,j+size);
    return method===0?blob.arrayBuffer():new Response(blob.stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer();
  };
}
async function volume(i){
  if(books.light){
    if(!zip)throw Error('请先选择配套的证明包。');
    return zip(books.volumes[i]);
  }
  const enc=$('vol'+i).textContent,bytes=new Uint8Array(books.volumes[i].size);
  if(Uint8Array.fromBase64)return Uint8Array.fromBase64(enc).buffer;
  let off=0;
  for(let j=0;j<enc.length;j+=1<<20){
    const part=atob(enc.slice(j,j+(1<<20)));
    for(let k=0;k<part.length;k++)bytes[off++]=part.charCodeAt(k);
  }
  return bytes.buffer;
}
function route(w2,w4){
  const [rep,k]=books.physical[w2];
  return books.claims[rep][rotate[k].indexOf(w4)];
}
function opening(ws){
  if(!ws.length)return root;
  const [rep,k,b]=books.physical[ws[0]]||[];
  if(rep==null)throw Error('白二不能占用 H8。');
  const q=[112,ws[0],b];
  if(ws.length>1){
    if(q.includes(ws[1]))throw Error('白四落点已占用。');
    if(!route(...ws)){
      if(ws.length>2)throw Error('此白四尚未有完整证书，无法继续。');
      q.push(ws[1]);
    }else return null;
  }
  return {q,rep,k,notes:['中心开局','开局应对'],gap:q.length===4,force:[],focus:[]};
}
async function show(ws,full=null){
  if(busy)return;
  error();let next;
  try{
    if(books.light&&!zip)throw Error('请先选择配套的完整证明包。');
    next=opening(ws);
    if(!next){
      if(!globalThis.DecompressionStream||!crypto.subtle)throw Error('当前浏览器缺少离线解压或摘要校验功能，请使用新版浏览器。');
      const id=++request,key=ws.slice(0,2).join('.'),vol=route(...ws)[0];
      busy=true;render();
      if(token!==key)worker();
      const bytes=token===key?null:await volume(vol);
      if(id!==request)return;
      next=await new Promise((resolve,reject)=>{
        answer={id,resolve,reject};engine.postMessage({id,whites:ws,bytes},bytes?[bytes]:[]);
      });
      if(id!==request)return;
      token=key;
    }
    if(!next||!Array.isArray(next.q))throw Error('重放失败。');
    if(full){
      const i=full.findIndex((x,j)=>x!==next.q[j]);
      if(i!==-1)throw Error('第 '+(i+1)+' 手 '+coord(full[i])+' 与本证书不符。仅输入白着可使用证书中的黑应。');
    }
    if(ws.length===0&&engine){engine.terminate();engine=null;token=''}
    state=next;white=ws;busy=false;render();
  }catch(e){busy=false;render();error(e.message)}
}
function abort(){
  request++;
  if(answer){answer.resolve(null);answer=null}
  if(engine)engine.terminate();
  engine=null;token='';busy=false;render();error();
}
function move(i){
  if(!busy&&!state.gap&&!state.terminal&&!state.q.includes(i))show([...white,i]);
}
function formatStatus(){
  const s=state,q=s.q,N=q.length,rec=books.physical[white[0]];
  $('turn').textContent=s.terminal?'黑方第 '+N+' 手成五':s.gap?'白四 '+coord(q[3])+' · 待补':'白 '+(N+1)+' 落子';
  $('stage').textContent=busy?'读取中':s.terminal?'黑胜':s.gap?'尚未闭合':N===1?'开局':N===3?'选择路线':'已证路线';
  $('stage').className=s.gap?'warn':'';
  $('representative').textContent=rec?coord(rec[0]):'—';
  $('sym').textContent=rec?books.names[rec[1]]:'—';
  $('covered').textContent=rec?rec[3]+' / 222':'—';
  $('bound').textContent=s.terminal?'第 '+N+' 手结束':s.later?'第 '+s.later+' 手':'—';
  $('notice').className=s.gap?'warn':'';
  $('notice').textContent=busy?'正在准备证书…':s.terminal?'黑 '+coord(q[N-1])+' 恰好连成五子。':s.gap?'本路线缺少完整证书，须回到白四选择其他落点。':
    N===1?'黑一固定 H8，请任意选择白二。':N===3?'黑三 '+coord(q[2])+'。选择白四后将按需读取证书。':
    s.force.length>1?'黑方有多个成五点。白走任一点后，黑均可成五。':
    s.force.length?'白方只有挡在 '+coord(s.force[0])+' 才能避免黑下一手成五。':'黑 '+coord(q[N-1])+'。白可任选空点继续。';
  $('reason').textContent=N===1?'白二决定全局采用的代表方向。进入白四后，沿同一证书查找每一步黑应。':
    s.gap?'尚未证明此路线，不能据此判断胜负。':N===3?'实际白二 '+coord(q[1])+'，对应代表 '+coord(rec[0])+'；黑三取 '+coord(q[2])+'。':
    '黑 '+N+' · '+coord(q[N-1])+'　'+s.notes.at(-1)+(s.bound?'。白四路线原上界为第 '+s.bound+' 手。':'');
  $('meta').textContent=s.volume!=null?'分卷　'+books.volumes[s.volume].path.split('/').pop():'预先固定黑三，再处理每个白四。';
  $('progress').hidden=!busy;$('progress').value=0;
  $('pending').hidden=!cells.some(c=>c.classList.contains('gap'));
  $('guide').textContent=s.force.length?'末手与成五点':s.focus.length?'末手与关键白应':'末手';
}
function render(){
  const s=state,q=s.q,N=q.length,isPick=!busy&&!s.terminal&&!s.gap&&(!books.light||!!zip);
  $('board').classList.toggle('opening',N===1);
  const candidates=[];
  for(const [x,c]of cells.entries()){
    const i=q.indexOf(x),used=i!==-1,missing=!used&&((N===1&&books.physical[x][3]<222)||(N===3&&!route(q[1],x)));
    let desc=used?(i%2?'白':'黑')+(i+1):missing?'待补':'';
    c.className=used?((i%2?'white':'black')+(i===N-1?' last':'')+(s.terminal&&i===N-1?' win':'')):
      missing?'gap':s.focus.includes(x)?'defend':[48,56,112,168,176].includes(x)?'star':'';
    c.disabled=used||!isPick;c.textContent=used?i+1:'';
    if(!used&&N===1)desc=books.physical[x][3]+' / 222';
    if(!used&&N===3&&!missing)desc='最晚第 '+route(q[1],x)[1]+' 手';
    if(!used&&s.focus.includes(x))desc=s.force.length?'成五点':'关键白应';
    c.title=(coord(x)+' '+desc).trim();c.setAttribute('aria-label',c.title);
    if(!used&&isPick)candidates.push(x);
  }
  const win=s.force.length>0;
  const score=x=>N===1?(books.physical[x][3]===222?1000:0):N===3?(route(q[1],x)?.[1]||-1000):s.focus.includes(x)?1000-s.focus.indexOf(x):0;
  const dist=x=>Math.abs(x%15-7)+Math.abs(Math.floor(x/15)-7);
  candidates.sort((a,b)=>score(b)-score(a)||dist(a)-dist(b)||a-b);
  jumpTo=candidates[0];$('pick').replaceChildren();
  for(const x of candidates)$('pick').add(new Option(cells[x].title,x));
  $('hint').hidden=!isPick;$('hint').textContent=(win?'挡在 ':'试走 ')+coord(jumpTo??0);
  $('pick').disabled=!isPick;$('play').disabled=!isPick;
  $('back').disabled=busy||!white.length;$('reset').disabled=!busy&&!white.length;
  $('reset').textContent=busy?'取消读取':'重开';
  $('return').disabled=busy||white.length<2;
  $('input').disabled=busy;$('jump').querySelector('button').disabled=busy;
  $('path').replaceChildren();
  q.forEach((x,i)=>{
    const li=document.createElement('li'),b=document.createElement('button'),n=document.createElement('b');
    n.textContent=i+1;b.append(n,coord(x));b.title=(i%2?'白着':s.notes[i/2])+' · 回到这一回合';b.disabled=busy;
    b.onclick=()=>show(white.slice(0,Math.ceil(i/2)));li.append(b);$('path').append(li);
  });
  $('input').value=white.map(coord).join(' ');
  formatStatus();
}
for(let y=-1;y<15;y++)for(let x=-1;x<15;x++){
  const i=y*15+x,axis=x<0||y<0,c=document.createElement(axis?'span':'button');
  if(axis){c.className='axis';c.textContent=y>=0?15-y:x>=0?String.fromCharCode(65+x):''}
  else {c.dataset.cell=coord(i);c.onclick=()=>move(i);cells.push(c)}
  $('board').append(c);
}
$('roots').textContent=books.full+' / 224';
$('routes').textContent=fmt(books.total)+' / 49,728';
$('play').onclick=()=>move(+$('pick').value);
$('hint').onclick=()=>move(jumpTo);
$('reset').onclick=()=>busy?abort():show([]);
$('back').onclick=()=>show(white.slice(0,-1));
$('return').onclick=()=>show(white.slice(0,1));
$('copy').onclick=async()=>{
  const line=state.q.map(coord).join(' ');
  try{await navigator.clipboard.writeText(line);$('copy').textContent='已复制';setTimeout(()=>$('copy').textContent='复制棋序',1400)}
  catch{window.prompt('复制实战棋序',line)}
};
$('jump').onsubmit=e=>{e.preventDefault();try{
  const v=$('input').value.trim().toUpperCase(),moves=v?v.split(/[\s，,、]+/).map(point):[];
  const full=moves[0]===112,ws=full?moves.filter((_,i)=>i%2):moves;
  if(ws.length>17)throw Error('白方最多 17 手。');
  show(ws,full?moves:null);
}catch(e){error(e.message)}};
$('picker').hidden=!books.light;
$('file').onchange=async()=>{
  const file=$('file').files[0];if(!file)return;
  try{zip=await directory(file);$('zipinfo').textContent='已连接本机证明包　'+file.name;error();render()}
  catch(e){error(e.message)}
};
render();
