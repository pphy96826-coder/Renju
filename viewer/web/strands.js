// Optical sampling only. The histogram, hit test, next move and area
// calculation always see the original integer counts. A rendered ray
// covers a disjoint integer interval, never a fabricated continuation.
const GOLDEN=2.399963229728653;
function resolutionFor(v,quick=false){
 const d=v.a*STONE*v.px;
 // The orthographic plan projects each vertical run to its own cap.
 // Its detail depends on *area*. Projecting the side instead samples
 // across the width. Neither changes a single game or its height.
 if(capView(v)){
   const q=Math.max(1,d/(quick?8:4.4));
   return clamp(2**Math.ceil(Math.log2(q)*2),quick?8:36,quick?8192:2097152);
 }
 if(quick)return 3;
 return clamp(2**Math.ceil(Math.log2(Math.max(4,d)/1.48)),10,192);
}
function capView(v){
 return v.by>0&&Math.abs(v.ay)<1e-7&&v.tween?.type!=='join';
}
// Each physical length gets a contiguous integer interval and at least
// one optical representative. This allocation is shared by both views.
function divideDisk(row,goal){
 if(row.disk?.goal===goal)return row.disk;
 const howMany=row.count,spans=[];
 const minimum=row.bands.length;
 let length=0;
 const rest=Math.max(0,goal-minimum);
 for(const bin of row.bands){
   const n=bin.hi-bin.lo;
   const size=Math.min(n,1+Math.round(rest*n/howMany));
   const start=length;length+=size;
   spans.push({bin,size,start});
 }
 for(const part of spans){
   const density=(part.bin.hi-part.bin.lo)*length/(howMany*part.size);
   part.opacity=.25+.69*Math.min(1,Math.pow(density,.23));
 }
 return row.disk={goal,spans,length};
}
function samplesFor(row,goal){
 if(row.rays?.goal===goal)return row.rays;
 const a=[],{spans,length}=divideDisk(row,goal);
 const phase=row.w*1.48257;
 for(const {bin,size,start,opacity} of spans){
   const n=bin.hi-bin.lo;
   const stride=Math.floor(n/size),rest=n%size;
   for(let i=0;i<size;i++){
     const j=i+start;
     // Quotient and remainder avoid forming n * sampleIndex past 2^53.
     const lo=bin.lo+stride*i+Math.floor(rest*i/size);
     const hi=bin.lo+stride*(i+1)+Math.floor(rest*(i+1)/size);
     // Area-uniform phyllotaxis inside a round socket. Terminal classes
     // are stratified so that even a rare length reaches its true tip.
     const theta=phase+GOLDEN*j;
     const r=length===1?0:Math.sqrt((j+.49)/length)*.987;
     const end=bin.end;
     const tag=(j*.61803398875+row.w*.73107+end*.10919)%1;
     const rgb=filamentColour(end);
     a.push({x:r*Math.cos(theta),z:r*Math.sin(theta),tag,end,bin,lo,hi,opacity,rgb});
   }
 }
 return row.rays={goal,list:a};
}
// Orthographic plan. Visit the same sunflower disk without constructing
// an array of hidden rays. Arbitrary angles keep using the full 3D view.
// Outward rounding also retains endcaps which straddle an edge pixel.
const capCos=Math.cos(GOLDEN),capSin=Math.sin(GOLDEN);
function visibleCaps(row,p,W,H,goal,visit){
 const x=p.x+p.xx*row.x+p.xz*row.z,y=p.y+p.yx*row.x+p.yz*row.z;
 const dx=Math.max(0,-x,x-W),dy=Math.max(0,-y,y-H),R=p.diameter*.5;
 if(dx*dx+dy*dy>(R+5)*(R+5))return;
 const {spans,length}=divideDisk(row,goal);
 const radius=STONE*.5,phase=row.w*1.48257;
 const du=p.xx*radius,dv=p.xz*radius,eu=p.yx*radius,ev=p.yz*radius;
 let from=0,to=length;
 if(length>512){
   const nearest=Math.max(0,Math.hypot(dx,dy)-5),far=Math.hypot(Math.max(x,W-x),Math.max(y,H-y))+5;
   const minR=.987*radius*Math.hypot(p.yx,p.yz),maxR=.987*radius*Math.hypot(p.xx,p.xz);
   from=Math.max(0,Math.floor(length*(nearest/Math.max(minR,maxR))**2)-2);
   to=Math.min(length,Math.ceil(length*(far/Math.min(minR,maxR))**2)+2);
 }
 const norm=length===1?0:.987/Math.sqrt(length);
 for(const {bin,size,start,opacity} of spans){
   const begin=Math.max(start,from),stop=Math.min(start+size,to);
   if(begin>=stop)continue;
   const end=bin.end,rgb=filamentColour(end);
   const angle=phase+GOLDEN*begin;
   let a=Math.cos(angle)*norm,b=Math.sin(angle)*norm;
   for(let j=begin;j<stop;j++){
     const r=Math.sqrt(j+.49),u=r*a,v=r*b;
     const t=capCos*a-capSin*b;
     b=capSin*a+capCos*b;a=t;
     const U=x+u*du+v*dv,V=y+u*eu+v*ev;
     if(length>1&&(U< -4||U>W+4||V< -4||V>H+4))continue;
     visit(U,V,u,v,end,rgb,opacity,j,length);
   }
 }
}
// Invert the same disk used for rendering. Find the closest endcap in
// the board plane without expanding an entire high-zoom branch. Since
// radius is monotone in the sample index, once the radial difference
// exceeds the best 2D distance there is no better candidate on that side.
function capBand(row,goal,x,z){
 if(row.bands.length===1)return row.bands[0];
 const {length,spans}=divideDisk(row,goal);
 const scale=Math.sqrt(length)/.987;
 const u=x*scale,t=z*scale,d=Math.hypot(u,t);
 const middle=clamp(Math.round(d*d-.49),0,length-1);
 let best=Infinity,hit=middle;
 const phase=row.w*1.48257;
 const probe=j=>{
   const r=Math.sqrt(j+.49);
   if((r-d)**2>best)return false;
   const a=phase+j*GOLDEN;
   const s=(u-r*Math.cos(a))**2+(t-r*Math.sin(a))**2;
   if(s<best){best=s;hit=j}
   return true;
 };
 for(let i=middle;i>=0&&probe(i);i--){}
 for(let i=middle+1;i<length&&probe(i);i++){}
 return spans.find(b=>hit<b.start+b.size).bin;
}
// New local samples are generated only after the player chooses a reply.
// A disk at depth 17 never allocates its theoretical 16^17 parent grid.
// Only the active white section is gathered. Both adjacent black
// planes are fixed, including the tangent. No displacement propagates
// into a prior or subsequent ply. The square of the waist diameter is
// its exact fraction of the parent game count.
function gatherAt(plan,row,ply,amount=1){
 if(!row||amount===0||ply<=plan.n||ply>=plan.n+2)return 1;
 const d=1-Math.abs(ply-(plan.n+1));
 return mix(1,Math.sqrt(row.count/plan.total),ease3(d)*amount);
}
function viewBasis(ink,amount,steps=2,target=ink.c){
 const {v,plan,only}=ink,px=target.canvas.width/v.w,py=target.canvas.height/v.h;
 const by=v.by,ay=v.ay,bx=v.bx,ax=v.ax;
 const end=plan.s.finish;
 const basis=[];
 const span=end-plan.n,n=plan.n;
 const slices=Math.max(steps,Math.ceil(steps*35/span));
 const put=k=>{
   const u=clamp((k-n)/plan.spread,0,1);
   const rot=.085*Math.sin(TAU*u)*Math.sin(Math.PI*u);
   const co=Math.cos(rot),si=Math.sin(rot);
   const a=bx*co-ax*si,b=bx*si+ax*co;
   const owner=ownerAt(v,plan,k);
   const origin=worldPoint(v,owner?owner[0]:0,owner?owner[1]:0,k);
   const r=pitchAt(plan,k)*v.a*(owner?owner[2]:1);
   const size=STONE*r*px;
   const factor=gatherAt(plan,only,k,amount);
   basis.push({k,x:origin[0]*px,y:origin[1]*py,z:origin[2]*v.a*px,
     xx:r*a*px,xz:-r*b*px,yx:r*b*by*py,yz:r*a*by*py,zx:r*b*ay*px,zz:r*a*ay*px,
     diameter:size,compact:size*factor,factor,transmission:1-ease3((by-.79)/.21)*(1-ease3((u-.96)/.04))});
 };
 put(1);
 for(let k=1;k<end;k++){
   const N=k<n?1:Math.min(48,Math.max(k<n+2&&only?12:1,slices));
   for(let i=1;i<=N;i++)put(k+i/N);
 }
 return {basis,px,py};
}
function travelRays(row){
 if(row.travel)return row.travel;
 return row.travel=[-.68,0,.68].map((x,i)=>{
   const band=row.bands.find(b=>b.hi>=row.start+row.count*(i+.5)/3);
   const end=i===1?row.end:band.end;
   return {x,z:i===1?.52:-.31,end,tag:.15+.33*i,opacity:.97,rgb:filamentColour(end)};
 });
}

// The projected disk fits in the square of side diameter. If all
// vertices stay on the same side of the screen, no segment intersects.
function inWindow(row,basis,W,H){
 let sides=15;
 for(const p of basis){
   if(p.k>row.end)break;
   const x=p.x+p.xx*row.x+p.xz*row.z,y=p.y+p.yx*row.x+p.yz*row.z;
   const r=p.diameter*.52+4;
   sides&=(x<-r?1:x>W+r?2:0)|(y<-r?4:y>H+r?8:0);
   if(!sides)return true;
 }
 return false;
}
function nearestEnd(ink,row,k,mx,my){
 const record=ink.projected;
 if(!record||row.bands.length===1)return row.bands[0];
 const {basis,px,py}=record.view;
 const radius=.5*STONE;
 let closest=Infinity,bin=null;
 for(const f of samplesFor(row,record.goal).list){
   if(f.end<k-.55)continue;
   const x=row.x+f.x*radius,z=row.z+f.z*radius;
   let u,t;
   for(const a of basis){
     if(a.k<k-1.75)continue;
     if(a.k>k+1.75||a.k>f.end)break;
     const s=(a.x+a.xx*x+a.xz*z)/px-mx,b=(a.y+a.yx*x+a.yz*z)/py-my;
     if(u!==undefined){
       const dx=s-u,dy=b-t;
       const q=clamp(-(u*dx+t*dy)/(dx*dx+dy*dy||1),0,1);
       const d=(u+q*dx)**2+(t+q*dy)**2;
       if(d<closest){closest=d;bin=f.bin}
     }
     u=s;t=b;
   }
 }
 return bin;
}
