'use strict';
// Strategy playback in physical coordinates. Colour sets determine only which
// row to read. Each upper decision keeps its original White-four volume.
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
const hashCode=Array.from({length:450},(_,i)=>{let v=Math.imul(0x9e3779b9,i+1);v=Math.imul(v^(v>>>16),0x85ebca6b);v=Math.imul(v^(v>>>13),0xc2b2ae35);return v^(v>>>16)});
const nib=new Int16Array(256).fill(-1);
for(let i=0;i<16;i++)nib[i.toString(16).charCodeAt(0)]=i;
const pageSize=1<<20, text=new TextDecoder();
// Segmented arena. Only retain rows whose colour sets contain the four
// selected stones. Open addressing compares every point on hash collisions.
class Index{
  constructor(v,q){
    this.pages=[]; this.page=new Uint8Array(pageSize);this.pages.push(this.page);this.pos=1;
    this.slots=new Uint32Array(1<<Math.ceil(Math.log2(8+v.count*1.5)));this.mask=this.slots.length-1;
    this.mirror=v.mirror;this.restrict=q;this.count=0;this.kept=0;
    this.q=new Uint8Array(36);
  }
  row(s,start,end,tail,stop){
    const n=(end-start)>>1,q=this.q, p=n-(n%2), root=this.restrict;
    this.count++;
    let hash=0,mark=0;
    for(let i=0,j=start;i<n;i++,j+=2){
      let x=nib[s.charCodeAt(j)]*16+nib[s.charCodeAt(j+1)];
      q[i]=x;
      if(i>=p)break;
      hash^=hashCode[x+225*(i%2)];
      if(i%2){if(x===root[1])mark|=1;else if(x===root[3])mark|=2}
      else if(x===root[2])mark|=4;
    }
    if(mark!==7&&!this.mirror)return;
    check(n>=4&&n<=35&&((n%2===1)===(s.charCodeAt(tail)===110)),'证书行长度错误');
    const len=n%2?0:stop-tail;
    check(len+5+n<pageSize,'单条策略超过读取上限');
    if(this.pos+5+n+len>pageSize){this.page=new Uint8Array(pageSize);this.pages.push(this.page);this.pos=0}
    let a=this.page,z=this.pos,k=hash&this.mask;
    while(this.slots[k])k=(k+1)&this.mask;
    this.slots[k]=(this.pages.length-1)*pageSize+z;
    a[z++]=n;
    for(let i=0;i<n;i++)a[z++]=q[i];
    if(len){
      a[z++]=len&255;a[z++]=len>>8&255;a[z++]=len>>16;
      for(let j=tail;j<stop;j++)a[z++]=s.charCodeAt(j);
    }
    this.pos=z;this.kept++;
  }
  get(q){
    const side=new Uint8Array(225);
    let hash=0;
    for(let i=0;i<q.length;i++){const x=q[i];side[x]=1+(i%2);hash^=hashCode[x+225*(i%2)]}
    for(let j=hash&this.mask;this.slots[j];j=(j+1)&this.mask){
      const offset=this.slots[j],a=this.pages[Math.floor(offset/pageSize)];
      let z=offset&(pageSize-1),n=a[z++];
      if(n-n%2!==q.length)continue;
      let same=true,i=0;
      for(;i<q.length;i++){
        if(side[a[z+i]]!==1+(i%2))break;
        if(a[z+i]!==q[i])same=false;
      }
      if(i!==q.length)continue;
      z+=i;
      if(n%2)return {b:a[z],same};
      const size=a[z]|a[z+1]<<8|a[z+2]<<16;
      return {rows:JSON.parse(text.decode(a.subarray(z+3,z+3+size))),same};
    }
    return null;
  }
}
async function load(v,bytes,claim,progress){
  const h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),c=>c.toString(16).padStart(2,'0')).join('');
  check(h===v.hash,'证书摘要不匹配，请选择配套的完整证明包。');
  const index=new Index(v,claim),decoder=new TextDecoder();
  const src=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip')).getReader();
  let buf='',head=false,pct=-1;
  const row=/\[\s*"(70[0-9a-f]{6,68})"\s*,\s*(null|\[[\[\],\s0-9-]+\])\s*,\s*"(?:[^"\\]|\\.)*"\s*\]/g;
  while(true){
    const {done,value}=await src.read();
    buf+=decoder.decode(value,{stream:!done});
    if(!head){
      const marker=/"proofs"\s*:\s*\[/.exec(buf);
      if(marker){buf=buf.slice(marker.index+marker[0].length);head=true}
    }
    if(head){
      let m,used=0;
      row.lastIndex=0;
      while((m=row.exec(buf))){
        const a=buf.indexOf('"',m.index)+1,b=a+m[1].length;
        let c=buf.indexOf(',',b)+1;
        while(buf.charCodeAt(c)<=32)c++;
        index.row(buf,a,b,c,c+m[2].length);
        used=row.lastIndex;
      }
      buf=buf.slice(used);
      const p=Math.floor(index.count*100/v.count);
      if(p>pct){progress(p);pct=p}
    }
    check(buf.length<33554432,'无法解析证书记录');
    if(done)break;
  }
  check(index.count===v.count&&index.kept>0,'证书行数不一致');
  return index;
}
let data,locks,cache;
function config(m){
  data=m;locks=new Map(Object.entries(data.pins).map(([h,b])=>[String.fromCharCode(...fromHex(h)),b]));
  cache=null;
}
function prefix(w){
  const [rep,k,third,n]=data.physical[w[0]];
  const map=D[k],inv=inverse[k],base=[112,rep,inv[third],inv[w[1]]];
  const info=data.claims[rep][base[3]];
  return {rep,k,third,n,map,inv,base,info};
}
function follow(whites,table){
  const {map,inv,base,k,rep,third,info}=prefix(whites);
  const q=[112],notes=['中心开局'];let B=bit[112],W=0n,rows=null,idx=-1,reflected=false,terminal=false;
  let bound=info[1],later=bound,focus=[],lastKind='',force=[];
  function put(b,why,terminalClaim){
    check(Number.isInteger(b)&&b>=0&&b<225&&!q.includes(b),'黑着已被占用');
    const pin=locks.get(colorKey(q));
    check(pin==null||pin===b,'与实际固定黑着冲突');
    check(q.some(x=>zone(b,x)),'黑着超出生成区');
    const verdict=judge(B,W,b);
    check(verdict===0||verdict===1,'证书出现禁手');
    terminal=verdict===1;
    if(terminalClaim!=null)check(terminal===terminalClaim,'成五位置不匹配');
    q.push(b);B|=bit[b];
    notes.push((pin==null?'':'锁定 · ')+why);
    check(q.length<=later&&q.length<=35,'超过证书手数上界');
  }
  for(let i=0;i<whites.length;i++){
    const w=whites[i];
    check(!terminal&&Number.isInteger(w)&&w>=0&&w<225&&!q.includes(w),'白着无效');
    q.push(w);W|=bit[w];
    check(!fives[w].some(([s])=>(W&s)===s),'白方已成五，证书异常');
    if(!i){put(third,'开局应对',false);continue}
    if(rows){
      const a=rows[idx],v=reflected?D[6][inv[w]]:inv[w],f=a[2];
      if(f===-1||(f>=0&&f!==v)){
        const available=wins(B,W,q.filter((_,j)=>!(j%2)));
        const pin=locks.get(colorKey(q));
        const b=pin??(f>=0?map[reflected?D[6][f]:f]:available[0]);
        check(available.includes(b),'缺少合法成五点');
        put(b,'即时成五',true);continue;
      }
      idx=a[3];
      if(f===-3)for(let j=4;j<a.length;j+=2)if(a[j]===v){idx=a[j+1];break}
      check(f===-3||f===v,'战术分支不匹配');
      lastKind=f>=0?'冲四续着':'战术应对';
    }else{
      const source=q.map(x=>inv[x]),old=locks.get(colorKey(source));
      if(i>=2){
        const available=wins(B,W,q.filter((_,j)=>!(j%2)));
        if(available.length&&(old==null||available.includes(map[old]))){
          const b=locks.get(colorKey(q))??(old==null?available[0]:map[old]);
          check(available.includes(b),'固定点无法成五');put(b,'即时成五',true);continue;
        }
      }
      let rec=table.get(source);reflected=false;
      if(!rec&&table.mirror){rec=table.get(source.map(x=>D[6][x]));reflected=true}
      check(rec,'缺少当前盘面的决策');
      const mode=(reflected?'对角镜像 · ':'')+(!rec.same?'同色换序 · ':'');
      if(!rec.rows){put(map[reflected?D[6][rec.b]:rec.b],mode+'上层策略');continue}
      rows=rec.rows;idx=rows.length-1;lastKind=mode+'战术子树';
    }
    const r=rows[idx];
    later=Math.min(later,q.length+r[1]);
    put(map[reflected?D[6][r[0]]:r[0]],lastKind,r[2]===-2);
  }
  if(!terminal){
    force=wins(B,W,q.filter((_,j)=>!(j%2)));
    if(force.length)focus=force;
    else if(rows){
      const r=rows[idx];
      if(r[2]===-3){
        for(let j=4;j<r.length;j+=2)focus.push(map[reflected?D[6][r[j]]:r[j]]);
        focus.sort((x,y)=>{
          const h=v=>{let j=r.indexOf(reflected?D[6][inv[v]]:inv[v],4);
            while(j>=0&&j%2)j=r.indexOf(reflected?D[6][inv[v]]:inv[v],j+1);return rows[r[j+1]][1]};
          return h(y)-h(x);
        });
      }
    }
  }
  return {q,notes,bound,later,terminal,force,focus,rep,k,volume:info[0]};
}
self.onmessage=async({data:msg})=>{
  if(msg.init){config(msg.init);return}
  const {id,whites,bytes}=msg;
  try{
    const {base,info}=prefix(whites);
    check(info,'该白四尚未闭合');
    const v=data.volumes[info[0]],token=base.join('.');
    if(cache?.token!==token){
      cache=null;check(bytes,'分卷未就绪');
      cache={token,index:await load(v,bytes,base,p=>self.postMessage({id,progress:p}))};
    }
    self.postMessage({id,view:follow(whites,cache.index)});
  }catch(e){self.postMessage({id,error:e.message})}
};
