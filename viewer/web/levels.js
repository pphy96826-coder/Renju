// At a black node, slot j is a terminal exactly 2*j plies later.
// The first vector counts ordered histories. The next is the fraction of each length.
// The cache key includes the real ply. One compressed record may be
// reachable at different plies with different numbers of empty squares.
let layers;
const leafShape=[[1],[1],[0]];
const shapeCache=new Map();
async function layerData(local){
 const packed=local?cacheBytes('layers'):new Uint8Array(await (await fetch('layers.h8')).arrayBuffer());
 if(globalThis.crypto?.subtle){
   const value=await crypto.subtle.digest('SHA-256',packed);
   const hex=Array.from(new Uint8Array(value),b=>b.toString(16).padStart(2,'0')).join('');
   check(hex===meta.layerDigest,'终局层索引校验失败，请重新下载。');
 }
 const raw=await new Response(new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
 const values=JSON.parse(new TextDecoder().decode(raw));
 check(values[1][0].length===18&&values[1][0].reduce((a,b)=>a+b,0)===7376459620884,'层数索引不完整');
 for(const layer of [values[1],...Object.values(values[3]),...Object.values(values[5])]){
   const [counts,mass]=layer,total=counts.reduce((a,b)=>a+b,0);
   check(mass.every((p,i)=>Math.abs(p-counts[i]/total)<1e-12),'线束索引与棋谱版本不匹配');
 }
 return values;
}
function shapeAt(id,n){
 if(!id||game.depth(id)===1)return leafShape;
 if(n===5){const s=layers[5][id];check(s!==undefined,'五手索引');return s}
 const key=id*36+n;
 if(shapeCache.has(key))return shapeCache.get(key);
 const k=game.off[id],r=game.u[k+2],m=(game.depth(id)+1)/2;
 const counts=new Float64Array(m),mass=new Float64Array(m);
 let norm=0,best=Infinity,principal;
 for(let j=k+3;j<k+7+5*r;j+=5){
   const multiplicity=j===k+3?225-n-r:1;
   const identity=game.u32(j),next=shapeAt(identity,n+2);
   const a=next[0];
   if(a.length===m-1&&identity<best){principal=next;best=identity}
   for(let i=0;i<a.length;i++){counts[i+1]+=multiplicity*a[i];norm+=multiplicity*a[i]}
 }
 for(let i=1;i<m;i++)mass[i]=counts[i]/norm;
 check(counts[m-1]>0&&Number.isSafeInteger(norm),'叶层计数错误');
 if(shapeCache.size>56000)shapeCache.clear();
 const common=new Uint8Array(m);
 for(let j=0;j<m-1;j++)if(principal[0][j])common[j+1]=1+principal[2][j];
 const result=[counts,mass,common];shapeCache.set(key,result);
 return result;
}
function boardShape(s){
 const n=s.q.length;
 if(n===1)return layers[1];
 if(n===3)return layers[3][s.rep];
 return shapeAt(s.id,n);
}
function replyShape(s,w){
 if(!s.parent)return layers[3][meta.physical[w][0]];
 return shapeAt(game.distribution(s).kids[w],s.q.length+2);
}
// Count all physical paths arriving at one selected ply, including those
// ending there. The last ply has zero nonterminal nodes by definition.
function countAt(shape,n,ply){
 let live=1,leaves=0;
 for(let j=0;j<shape[0].length;j++){
   const k=n+j*2;
   leaves=shape[0][j];
   if(k===ply)return [live,leaves];
   live=(live-leaves)*(225-k);
   if(k+1===ply)return [live,0];
 }
 return [0,0];
}
// Select a real witness for a picked collapsed bundle. A leaf marker must
// resolve to a line ending on that exact ply, not only a longest prefix.
function reachPly(parent,w,ply,isLeaf,preferred){
 let s=childOf(parent,w).s;
 while(s.q.length<ply){
   const d=game.distribution(s),n=s.q.length;
   const ok=x=>d.ds[x]>=ply&&(!isLeaf||replyShape(s,x)[0][(ply-n-2)/2]>0);
   let x;
   for(const y of d.ordered){
     if(x!==undefined&&d.ds[y]<d.ds[x])break;
     if((x===undefined||d.kids[y]<d.kids[x])&&ok(y))x=y;
   }
   check(x!==undefined,'该层没有真实棋序');
   s=childOf(s,x).s;
 }
 if(isLeaf)check(s.term&&s.q.length===ply,'末端层与棋谱不符');
 return {s,cut:s.q.length>ply};
}
