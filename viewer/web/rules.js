'use strict';
// v80 rule kernel. Same physical board, exact-five precedence and recursive true threes.
const R=Array.from({length:225},(_,i)=>i),check=(x,s)=>{if(!x)throw Error(s)};
const D=Array.from({length:8},(_,k)=>R.map(i=>{
  let x=i%15-7,y=Math.floor(i/15)-7;
  const [u,v]=[[x,y],[-y,x],[-x,-y],[y,-x],[-x,y],[x,-y],[y,x],[-y,-x]][k];
  return 112+u+15*v;
}));
const inverse=D.map(m=>R.map(i=>m.indexOf(i)));
const fromHex=h=>Array.from(h.match(/../g),p=>parseInt(p,16));
const cell=i=>String.fromCharCode(65+i%15)+(15-Math.floor(i/15));
const colorKey=q=>String.fromCharCode(...q.filter((_,i)=>i%2===0).sort((a,b)=>a-b),255,...q.filter((_,i)=>i%2).sort((a,b)=>a-b));
const zone=(b,x)=>{let dx=Math.abs(b%15-x%15),dy=Math.abs(Math.floor(b/15)-Math.floor(x/15));return Math.max(dx,dy)<=3||(Math.max(dx,dy)===4&&(!dx||!dy||dx===dy))};
const bit=R.map(i=>1n<<BigInt(i));
const only=m=>m!==0n&&!(m&(m-1n));
const first=m=>{let i=0;while(m>0xffffffffn&&(m&0xffffffffn)===0n){m>>=32n;i+=32}return i+31-Math.clz32(Number(m&(-m)&0xffffffffn))};
const fives=R.map(()=>[]),sixes=R.map(()=>[]),threes=R.map(()=>[]);
for(const i of R)for(const [dx,dy] of [[1,0],[0,1],[1,1],[1,-1]]){
  const pt=j=>{const x=i%15+dx*j,y=Math.floor(i/15)+dy*j;return x>=0&&x<15&&y>=0&&y<15?15*y+x:-1};
  const at=j=>bit[pt(j)]||0n;
  if(!at(4))continue;
  const line=at(0)|at(1)|at(2)|at(3)|at(4), ends=at(-1)|at(5);
  for(let j=0;j<5;j++)fives[pt(j)].push([line,ends]);
  if(!at(5))continue;
  for(let j=0;j<6;j++)sixes[pt(j)].push(line|at(5));
  for(let j=1;j<5;j++)threes[pt(j)].push([line^at(0),at(0)|at(5),at(-1)|at(6)]);
}
function judge(B,W,p){
  const T=B|bit[p];
  for(const [s,e]of fives[p])if(!(e&T)&&(T&s)===s)return 1;
  if(sixes[p].some(s=>(T&s)===s))return 2;
  let four=new Set();
  for(const [s,e]of fives[p]){
    if((e&T)||(s&W))continue;
    if(only(s&~T))four.add(s&T);
  }
  if(four.size>1)return 3;
  const maybe=new Map();
  for(const [s,e,l]of threes[p]){
    if((T&(e|l))||(W&(s|e))||!only(s&~T))continue;
    if(!maybe.has(s&T))maybe.set(s&T,[]);
    maybe.get(s&T).push(first(s&~T));
  }
  if(maybe.size>1){
    let n=0;
    for(const xs of maybe.values())if(xs.some(x=>judge(T,W,x)===0)&&++n>1)return 4;
  }
  return 0;
}
function wins(B,W,blacks){
  const result=new Set();
  for(const b of blacks)for(const [s,e]of fives[b]){
    if(!(e&B)&&!(W&s)&&only(s&~B))result.add(first(s&~B));
  }
  return [...result].sort((a,b)=>a-b);
}
