// The released strategy is a DAG, not a position score. Every edge first
// adds one physical white stone, then exactly one forced strategy response.
class Strategy {
  constructor(meta,raw) {
    this.meta=meta; this.u=raw;
    this.off=new Uint32Array(meta.count);
    this.pins=new Map(Object.entries(meta.pins).map(([h,b])=>[String.fromCharCode(...fromHex(h)),b]));
    this.pinWhite=new Set(Object.keys(meta.pins).flatMap(h=>fromHex(h.split('ff')[1])));
    let k=0,i=0;
    for(;k<raw.length;i++){
      this.off[i]=k;
      k+=7+5*raw[k+2];
    }
    check(k===raw.length&&i===meta.count&&raw[0]===255,'策略文件不完整');
    this.open=new Map();
    let total=0;
    for(const [p,list]of Object.entries(meta.first)){
      const a=new Int16Array(225);
      for(let x=0;x<225;x++)if(list[x]){
        const d=4+this.depth(list[x]); a[x]=d;
        check(d<=35&&d%2===1,'开局深度错误');
      }
      this.open.set(+p,Math.max(...a));
      total+=a.filter(x=>x).length;
    }
    check(total===7770&&Object.keys(meta.physical).length===224,'开局不完整');
    this.root={q:[112],ws:[],rep:null,k:0,id:-1,finish:35,term:false,B:bit[112],W:0n,force:[],parent:null};
  }
  u32(k){const a=this.u;return (a[k]|a[k+1]<<8|a[k+2]<<16|a[k+3]<<24)>>>0}
  b(id){return this.u[this.off[id]]}
  depth(id){return this.u[this.off[id]+1]}
  distribution(s) {
    if(s.dist)return s.dist;
    const ds=new Uint8Array(225), bs=new Int16Array(225).fill(-1), kids=new Int32Array(225).fill(-1);
    const xs=[];
    let max=0,min=36;
    if(!s.term){
      const n=s.q.length, mat=this.meta, map=D[s.k], inv=inverse[s.k];
      if(n===3) {
        for(let w=0;w<225;w++)kids[w]=mat.first[s.rep][inv[w]];
      }else if(n>=5) {
        const pos=this.off[s.id],l=pos+7+this.u[pos+2]*5;
        kids.fill(this.u32(pos+3));
        for(let j=pos+7;j<l;j+=5)kids[map[this.u[j]]]=this.u32(j+1);
      }
      const occ=s.B|s.W;
      for(let w=0;w<225;w++)if(!(occ&bit[w])){
        let b,d;
        if(n===1){
          const [rep,,third]=mat.physical[w];b=third; d=this.open.get(rep);
        }else{
          const id=kids[w];
          check(id>=0&&id<this.off.length,'坐标没有匹配的分支');
          if(id===0){
            // The only omitted edges win immediately on the *actual* board.
            const force=s.force;
            b=force[0]===w?force[1]:force[0];
            if(s.mayPin&&this.pinWhite.has(w)){
              const pin=this.pins.get(colorKey(s.q.concat(w)));if(pin!=null)b=pin;
            }
            check(b!=null&&force.includes(b),'缺少即时成五点');
          }else b=map[this.b(id)];
          d=n+1+this.depth(id);
        }
        check(d<=35&&d>=n+2&&d%2===1&&b!==w&&b<225&&!(occ&bit[b]),'分支手数或落点错误');
        ds[w]=d;bs[w]=b;xs.push(w);
        min=Math.min(min,d);max=Math.max(max,d);
      }
      check(max===s.finish&&xs.length===225-s.q.length,'最长路线与应点表不一致');
    }
    const dist=i=>Math.max(Math.abs(i%15-7),Math.abs(Math.floor(i/15)-7));
    const ordered=xs.slice().sort((a,b)=>ds[b]-ds[a]||dist(a)-dist(b)||Math.abs(a-97)-Math.abs(b-97)||a-b);
    return s.dist={ds,bs,kids,min,max,xs,ordered};
  }
  advance(s,w) {
    check(Number.isInteger(w)&&w>=0&&w<225,'坐标应在 A1 至 O15 之间');
    check(!s.term,'黑方已成五，请从终局前继续');
    const {ds,bs,kids}=this.distribution(s);
    check(ds[w],cell(w)+' 已有棋子');
    const b=bs[w], W=s.W|bit[w], B=s.B|bit[b], q=s.q.concat(w,b),ws=s.ws.concat(w);
    const [rep,k]=this.meta.physical[ws[0]], id=kids[w];
    const pin=this.pins.get(colorKey(q.slice(0,-1)));
    check(pin==null||pin===b,'固定黑着不符');
    check(!fives[w].some(([m])=>(W&m)===m),'白棋已成五，证书异常');
    check(q.slice(0,-1).some(x=>zone(b,x)),'黑棋超出生成区');
    const verdict=judge(s.B,W,b), term=verdict===1;
    check(verdict===0||term,'黑着出现禁手');
    check(term===(ds[w]===q.length),'终局手数不符');
    const force=term?[]:wins(B,W,q.filter((_,i)=>!(i%2)));
    const mayPin=q.length<34&&(s.mayPin??true)&&this.pinWhite.has(w);
    return {q,ws,id,rep,k,parent:s,finish:ds[w],term,B,W,force,mayPin};
  }
  follow(ws){
    let s=this.root;
    for(const x of ws)s=this.advance(s,x);
    return s;
  }
  path(s){
    const a=[];
    while(s){a.push(s);s=s.parent}
    return a.reverse();
  }
  line(s){
    if(!s.term)return [];
    const b=s.q[s.q.length-1], out=[];
    for(const [m,e]of fives[b])if(!(s.B&e)&&(s.B&m)===m){
      out.push(R.filter(x=>m&bit[x]));
    }
    return out;
  }
}
