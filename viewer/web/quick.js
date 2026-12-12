// Optional VCF search in a dedicated worker. Positive witnesses are
// rechecked independently on the UI side. Failing to find one says nothing
// about the shortest possible win. No branch is substituted in the book.
const segments=[];
for(const i of R)for(const [a,e] of fives[i]){
 if(first(a)===i)segments.push([a,e]);
}
const occupied=(q,start)=>q.filter((_,i)=>i%2===start).reduce((v,k)=>v|bit[k],0n);
function endpoint(pair){return first(pair&-pair)}
const proximity=i=>Math.max(Math.abs(7-i%15),Math.abs(7-Math.floor(i/15)));
function attacks(B,W){
 // Collect distinct ways to create an exact four or finish immediately.
 const candidates=new Map();
 let threat=-1;
 for(const [v,e]of segments){
   if(!(v&B)&&only(v&~W)){
     const u=first(v&~W);
     if(threat<0)threat=u;else if(threat!==u)threat=225;
   }
   if(v&W||e&B)continue;
   const gap=v&~B;
   if(!gap)continue;
   const firstBit=gap&-gap,other=gap^firstBit;
   if(!other)return [[first(firstBit),0n]];
   if(!only(other))continue;
   const a=first(firstBit),b=first(other);
   candidates.set(a,(candidates.get(a)||0n)|other);
   candidates.set(b,(candidates.get(b)||0n)|firstBit);
 }
 if(threat>=0)return candidates.has(threat)?[[threat,candidates.get(threat)]]:[];
 return [...candidates].sort((a,b)=>Number(only(a[1]))-Number(only(b[1]))||proximity(a[0])-proximity(b[0])||a[0]-b[0]);
}
function candidates(prefix,black,white,limit,pins,quota){
 // Search only forcing fours. A non-blocking move will be tested by
 // verifying the implicit exact five. A double end finishes next turn.
 const stack=prefix.slice();
 const explore=(B,W,left)=>{
   if(--quota.value<0)return;
   const fixed=pins.get(colorKey(stack));
   for(const [b,ends]of attacks(B,W)){
     if(fixed!=null&&fixed!==b||!stack.some(x=>zone(b,x)))continue;
     const verdict=judge(B,W,b);
     if(verdict===1)return [b];
     if(left<3||verdict!==0||!ends)continue;
     const T=B|bit[b],block=endpoint(ends);
     // An opposing immediate five always takes priority over a forced block.
     // attacks already required Black to block every White winning point.
     if(!only(ends)){
       const finish=endpoint(ends&~bit[block]);
       return [b,block,finish];
     }
     if(left<5)continue;
     stack.push(b,block);
     const tail=explore(T,W|bit[block],left-2);
     stack.length-=2;
     if(tail)return [b,block,...tail];
     if(quota.value<0)break;
   }
 };
 // Odd horizons count both colours starting with the black response.
 for(let n=1;n<=limit&&quota.value>0;n+=2){
   const answer=explore(black,white,n);
   if(answer)return answer;
 }
}
function reviewPosition(m){
 const {q,ds}=m;
 const pins=new Map(Object.entries(m.pins).map(([h,b])=>[String.fromCharCode(...fromHex(h)),b]));
 const B=occupied(q,0),W=occupied(q,1),rows=[];
 let visited=0,short=0;
 for(const w of R)if(ds[w]){
   const p=q.concat(w),limit=Math.min(9,ds[w]-p.length-2);
   if(limit>=1&&q.length>=7){
     const quota={value:126};
     const line=candidates(p,B,W|bit[w],limit,pins,quota);
     visited+=126-quota.value;
     if(quota.value<0)short++;
     if(line)rows.push({w,line});
   }
 }
 return {rows,short,visited};
}
self.onmessage=({data})=>{
 const result=reviewPosition(data);
 postMessage(result);
};
