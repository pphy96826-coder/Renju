// Coordinates use the distance between two neighbouring intersections.
// A whole child board (A through O plus two half stones) has exactly
// the diameter of the selected socket before expanding into local units.
const STONE=.90, BOARD_SPAN=14+STONE, CHILD_SCALE=STONE/BOARD_SPAN;
function carve(plan){
 if(plan.carved)return;
 let maximum=0;
 for(const row of plan.rows){
   const [x,z]=coord(row.w);
   row.x=x;row.z=z;
   maximum=Math.max(maximum,row.count);
 }
 plan.maximum=maximum;plan.final=maximum===1;
 plan.hasSingle=plan.rows.some(r=>r.count===1);
 plan.spread=Math.max(2,Math.min(13,...plan.bands.map(b=>b.end-plan.n)));
 plan.carved=true;
}
function trunkBudget(v,p=filamentPlan(v.s)){
 carve(p);
 return v.a*STONE;
}
function pitchAt(p,k){
 // One common coordinate transform for the entire ply keeps the row
 // and column spacings regular, including when a neighbour is selected.
 const unfold=ease3((k-p.n)/p.spread);
 return mix(CHILD_SCALE,1,unfold);
}
function branchRadius(v,p,row,k){return v.a*STONE*.5*pitchAt(p,k)}
function pillar(plan,row,k){
 const span=plan.spread;
 const u=clamp((k-plan.n)/span,0,1);
 const pitch=pitchAt(plan,k);
 const a=.085*Math.sin(TAU*u)*Math.sin(Math.PI*u);
 const co=Math.cos(a),si=Math.sin(a);
 const x=row.x,z=row.z;
 return [pitch*(x*co-z*si),pitch*(z*co+x*si)];
}
function positions(plan,row){
 if(row.points)return row.points;
 const end=row.end,points=new Float32Array((end+1)*2);
 for(let k=1;k<=end;k++){
   const [x,z]=pillar(plan,row,k);
   points[k*2]=x;points[k*2+1]=z;
 }
 row.points=points;
 return points;
}
function childCoordinates(plan,row,k,x,z){
 const [a,b]=pillar(plan,row,k);
 const scale=CHILD_SCALE*pitchAt(plan,k);
 return [a+x*scale,b+z*scale];
}
// Opening a branch starts with a micro-board inside the very cable the
// player just chose. All child centres are calculated from the current
// physical position, never a precomputed longest continuation.
function ownerAt(v,plan,k){
 const m=v.tween;
 if(m?.type!=='join'||!eq(v.s,plan.s))return null;
 const pos=pillar(m.plan,m.row,k);
 return [pos[0]*(1-m.progress),pos[1]*(1-m.progress),
    mix(CHILD_SCALE*pitchAt(m.plan,k),1,m.progress)];
}
function branchPosition(v,plan,row,k){
 carve(plan);
 const xy=positions(plan,row);
 const owner=v.anchors?.[k];
 if(owner)return worldPoint(v,owner[0]+owner[2]*xy[2*k],owner[1]+owner[2]*xy[2*k+1],k);
 return worldPoint(v,xy[2*k],xy[2*k+1],k);
}
const crystalPalette=[];
function opticalMaterial(end){
 if(crystalPalette[end])return crystalPalette[end];
 const tint=filamentColour(end),data=new Float32Array(129*3);
 const bell=(x,a)=>1/(1+x*x*a);
 for(let i=0;i<=128;i++){
   const x=i/64-1;
   const gleam=.78*bell(x+.41,170)+.62*bell(x-.82,420)+.26*bell(x-.21,39);
   const rim=.24*bell(x+.92,145)+.45*bell(x-.91,85);
   const light=.55+rim+.26*(1-x*x)-.19*x-.15*bell(x+.01,38);
   for(let t=0;t<3;t++)data[3*i+t]=Math.min(1,tint[t]*light+gleam*(t===0?.88:1));
 }
 return crystalPalette[end]=data;
}
// Rasterize at device resolution, retaining the depth of the front
// surface and the arclength coordinate for the travelling light. No
// shadow or bloom enters the diameter calculation.
class CrystalBuffer extends LightBuffer {
 begin(c,packed=false){
   super.begin(c,packed);
   if(!this.zs||this.zs.length!==this.W*this.H){
     this.zs=new Float32Array(this.W*this.H);
     this.phases=new Float32Array(this.W*this.H);
   }
 }
 glass(x0,y0,z0,x1,y1,z1,r0,r1,material,red,green,blue,ply,dp,phase){
   const {W,H,values,used,zs,height,phases}=this;
   const maxR=Math.max(r0,r1);
   if(Math.max(x0,x1)<-maxR-1||Math.min(x0,x1)>W+maxR+1||
      Math.max(y0,y1)<-maxR-1||Math.min(y0,y1)>H+maxR+1)return;
   const vertical=Math.abs(y1-y0)>=Math.abs(x1-x0);
   let u=vertical?y0:x0,v=vertical?x0:y0,z=vertical?y1:x1,w=vertical?x1:y1;
   if(z<u){ply+=dp;dp=-dp;const tmp=u,q=v,t=z0;u=z;v=w;z=tmp;w=q;z0=z1;z1=t;const h=r0;r0=r1;r1=h}
   const len=z-u;
   if(len<.00005)return;
   const run=vertical?H:W,girth=vertical?W:H;
   const slope=(w-v)/len,sc=Math.sqrt(1+slope*slope);
   const dr=(r1-r0)/len;
   const end=Math.min(run,Math.ceil(z)),start=Math.max(0,Math.floor(u));
   const increment=vertical?1:W;
   const dz=(z1-z0)/len,dk=dp/len;
   let count=this.length;
   // The analytic intersection is computed even below one device pixel.
   // Transmission is brighter on the silhouette of fine fibres.
   for(let j=start;j<end;j++){
     const a=Math.max(u,j),b=Math.min(z,j+1),cap=b-a;
     const f=(a+b)*.5-u,p=v+f*slope,t=ply+dk*f,d=z0+dz*f;
     const r=r0+dr*f,half=r*sc,far=1/Math.max(.00001,half);
     const low=p-half,high=p+half;
     const i0=Math.max(0,Math.floor(low)),i1=Math.min(girth,Math.ceil(high));
     let q=vertical?j*W+i0:i0*W+j;
     for(let i=i0;i<i1;i++,q+=increment){
       const cover=cap*(Math.min(high,i+1)-Math.max(low,i));
       if(cover<=0)continue;
       const off=4*q,old=values[off+3];
       const x=(i+.5-p)*far;
       const depth=d+r*Math.sqrt(Math.max(0,1-x*x));
       const front=!old||depth>=zs[q];
       if(!front&&old>.97)continue;
       let alpha=cover/(.225+.775*cover),rr=red,gg=green,bb=blue;
       if(half>.93){
         const idx=3*Math.max(0,Math.min(128,Math.round(64+64*x)));
         rr=material[idx];gg=material[idx+1];bb=material[idx+2];alpha*=.87;
       }else alpha*=.79;
       if(!old)used[count++]=q;
       const add=front?alpha:alpha*(1-old),rest=front?1-alpha:1;
       values[off]=values[off]*rest+rr*add;values[off+1]=values[off+1]*rest+gg*add;
       values[off+2]=values[off+2]*rest+bb*add;
       values[off+3]=old*rest+add;
       height[q]=height[q]*rest+t*add;
       if(front){zs[q]=depth;phases[q]=phase}
     }
   }
   this.length=count;
 }
}
// Draw a hairline into an analytical two-tap footprint. Its area can
// be smaller than one device pixel. Depth, light phase and real ply are
// retained so that rear strands stay behind the ones in front of them.
function fibre(b,x,y,z,X,Y,Z,k,K,red,green,blue,power,tag){
 const {W,H,values,used,zs,height}=b;
 if((x<0&&X<0)||(y<0&&Y<0)||(x>W&&X>W)||(y>H&&Y>H))return;
 const vert=Math.abs(Y-y)>=Math.abs(X-x);
 let u=vert?y:x,v=vert?x:y,e=vert?Y:X,w=vert?X:Y;
 if(e<u){
   const a=u,c=v,d=z,f=k;
   u=e;e=a;v=w;w=c;z=Z;Z=d;k=K;K=f;
 }
 const len=e-u;if(len<.00001)return;
 const low=Math.max(0,Math.ceil(u-.5)),high=Math.min(vert?H:W,Math.ceil(e-.5));
 if(low>=high)return;
 const cross=vert?W:H,inc=vert?1:W;
 const rate=(w-v)/len,dz=(Z-z)/len,dk=(K-k)/len;
 let n=b.length;
 let p=v+(low+.5-u)*rate-.5;
 z+=(low+.5-u)*dz;
 k+=(low+.5-u)*dk+tag;
 for(let j=low;j<high;j++,p+=rate,z+=dz,k+=dk){
   if(p<0||p>=cross-1)continue;
   const i=p|0,f=p-i;
   let q=vert?j*W+i:i*W+j;
   for(let t=0;t<2;t++,q+=inc){
     const o=q*4,old=values[o+3];
     const front=!old||z>=zs[q];
     if(!front&&old>.93)continue;
     const a=(t?f:1-f)*power;
     const add=front?a:a*(1-old),rest=front?1-a:1;
     if(a<=0)continue;
     if(!old)used[n++]=q;
     values[o]=values[o]*rest+red*add;
     values[o+1]=values[o+1]*rest+green*add;
     values[o+2]=values[o+2]*rest+blue*add;
     values[o+3]=old*rest+add;height[q]=height[q]*rest+k*add;
     if(front)zs[q]=z;
   }
 }
 b.length=n;
}
// For the last single history only, render the cross-section of the
// physical strand with the same diameter as an on-board stone.
function seal(b,x,y,z,r,depth,rgb,k){
 const {W,H,values,used,zs,height}=b;
 const h=r*Math.abs(depth);
 if(h<.28||r<.4||depth<0)return;
 const sy=Math.max(0,Math.floor(y-h)),ey=Math.min(H,Math.ceil(y+h));
 for(let j=sy;j<ey;j++){
   const v=(j+.5-y)/h;
   for(let i=Math.max(0,Math.floor(x-r));i<Math.min(W,Math.ceil(x+r));i++){
     const u=(i+.5-x)/r,t=Math.sqrt(u*u+v*v);
     if(t>1)continue;
     const q=j*W+i,offset=4*q;
     if(values[offset+3]&&zs[q]>z+r*1.12)continue;
     if(!values[offset+3])used[b.length++]=q;
     const f=t>.88?.93:.48+.17*u-.17*v;
     const shine=t>.83?.52:Math.max(0,.22-v*.2);
     values[offset]=Math.min(1,f*rgb[0]+shine);
     values[offset+1]=Math.min(1,f*rgb[1]+shine);
     values[offset+2]=Math.min(1,f*rgb[2]+shine);
     values[offset+3]=1;height[q]=k;zs[q]=z+v*r;b.phases[q]=0;
   }
 }
}
// The CPU plan view stamps each magnified filament at eighth-pixel
// precision. Precompute the very same lit glass profile as seal() once
// per physical size, instead of evaluating square roots for every pixel.
// The last physical strand still uses the full on-board stone geometry.
const endStamps=new Map();
function endStamp(size){
 const index=clamp(Math.round(24*size),12,52);
 if(endStamps.has(index))return endStamps.get(index);
 const radius=index/24;
 const area=36*64;
 const result={offset:new Int8Array(area*26),ink:new Uint32Array(area*26),length:new Uint8Array(area)};
 for(let end=9;end<=35;end+=2){
   const rgb=filamentColour(end);
   for(let f=0;f<64;f++){
     const bin=64*end+f;
     const ox=((f&7)+.5)*.125,oy=((f>>3)+.5)*.125;
     let k=0;
     for(let j=-2;j<=2;j++)for(let i=-2;i<=2;i++){
       const u=(i+.5-ox)/radius,v=(j+.5-oy)/radius,t=Math.sqrt(u*u+v*v);
       if(t>1)continue;
       const light=t>.88?.93:.48+.17*u-.17*v;
       const gleam=t>.83?.52:Math.max(0,.22-v*.2);
       const channel=i=>Math.min(255,258.825*(rgb[i]*light+gleam))|0;
       const id=26*bin+k++;
       result.offset[id]=((j+2)<<3)|(i+2);
       result.ink[id]=channel(0)|(channel(1)<<8)|(channel(2)<<16)|0xff000000;
     }
     result.length[bin]=k;
   }
 }
 endStamps.set(index,result);
 return result;
}
function markEnd(b,s,x,y,end,seq){
 const {W,H,colour,used,height}=b;
 const i=Math.floor(x),j=Math.floor(y);
 const bin=(end<<6)|(((y-j)*8|0)<<3)|((x-i)*8|0);
 const start=26*bin,last=start+s.length[bin];
 const phase=32*end+((seq*17)&15);
 let n=b.length;
 for(let m=start;m<last;m++){
   const off=s.offset[m],a=i+(off&7)-2,t=j+(off>>3)-2;
   if(a<0||t<0||a>=W||t>=H)continue;
   const q=t*W+a;
   if(!colour[q])used[n++]=q;
   else if(height[q]>phase)continue;
   colour[q]=s.ink[m];height[q]=phase;
 }
 b.length=n;
}

let crystalBuffer,travelBuffer;
function crystalScene(ink,amount){
 const {v,plan,only,c}=ink;
 if(only)ink.markerPath=ink.paths[0].path;
 const quick=v.movingCamera&&!only;
 // Limit the fallback's fill rate only while the camera is moving.
 // The normal pixel grid and interaction geometry are never rescaled.
 const target=quick?motionRaster(c,ink):c;
 const buffer=quick?(travelBuffer??=new CrystalBuffer()):(crystalBuffer??=new CrystalBuffer());
 const view=viewBasis(ink,amount,quick?1:2,target);
 const {basis,px}=view;
 const goal=resolutionFor(v,quick),top=capView(v);
 const packed=top&&!plan.hasSingle;
 buffer.begin(target,packed);
 if(!quick&&!only)ink.projected={view,goal};
 let physical=0;
 const caps=[];
 for(const {row} of ink.paths){
   const x0=row.x,z0=row.z;
   const single=row.count===1;
   if(top){
     const p=basis.at(-1);
     // At each terminal the pitch equals one. The camera axis is
     // parallel to the fibres, so the actual endpoint is visible.
     const R=p.diameter*.5;
     const head=single?R:clamp(Math.sqrt(R)*.37,.65,1.68)*px**.28;
     const stamp=packed?endStamp(head):null;
     visibleCaps(row,p,buffer.W,buffer.H,goal,(u,t,dx,dz,end,rgb,opacity,j)=>{
       if(stamp){
         markEnd(buffer,stamp,u,t,end,j);physical++;return;
       }
       const depth=(end-v.centerPly)*v.rise*v.a*px;
       seal(buffer,u,t,depth,head,1,rgb,end);
       physical++;
     });
     continue;
   }
   if(!only&&!inWindow(row,basis,buffer.W,buffer.H))continue;
   const samples=quick&&!single?travelRays(row):samplesFor(row,goal).list;
   for(const ray of samples){
     const {end,tag,opacity,rgb}=ray;
     const phase=(tag-.5)*1.29;
     const dx=ray.x*STONE*.5,dz=ray.z*STONE*.5;
     let X=0,Y=0,Z=0,R=0,k=1;
     const tint=.74+.23*tag,gleam=Math.pow(1-Math.abs(.44-tag)*1.46,8)*.31;
     const r=rgb[0]*tint+gleam,g=rgb[1]*tint+gleam,b=rgb[2]*tint+gleam;
     for(let j=0;j<basis.length;j++){
       const p=basis[j];
       if(p.k>end)break;
       const x=x0+dx*p.factor,z=z0+dz*p.factor;
       const u=p.x+p.xx*x+p.xz*z,t=p.y+p.yx*x+p.yz*z,d=p.z+p.zx*x+p.zz*z;
       const radius=.5*p.compact;
       if(j){
         if(single)buffer.glass(X,Y,Z,u,t,d,R,radius,opticalMaterial(end),r,g,b,k,p.k-k,phase);
         else{
           const a=opacity*Math.min(1,.26+p.diameter*1.21/samples.length)*p.transmission;
           fibre(buffer,X,Y,Z,u,t,d,k,p.k,r,g,b,a,phase);
         }
       }
       X=u;Y=t;Z=d;k=p.k;R=radius;
     }
     if(single)caps.push([X,Y,Z,R,v.by,rgb,end]);
     else if(v.by>.24){
       const head=Math.max(.61,Math.min(1.68,Math.sqrt(R)*.37))*px**.28;
       caps.push([X,Y,Z,head,v.by,rgb,end]);
     }
     physical++;
   }
 }
 for(const q of caps)seal(buffer,...q);
 buffer.paint(target,!!only,ink);
 if(target!==c){
   c.setTransform(1,0,0,1,0,0);
   c.clearRect(0,0,c.canvas.width,c.canvas.height);
   c.drawImage(target.canvas,0,0,c.canvas.width,c.canvas.height);
 }
 ink.sampleCount=physical;
}

function motionRaster(c,ink){
 const {width:w,height:h}=c.canvas;
 const q=Math.min(1,Math.sqrt(132000/(w*h)));
 if(q>.956)return c;
 const W=Math.round(w*q),H=Math.round(h*q);
 let image=ink.motionRaster;
 if(!image||image.width!==W||image.height!==H)image=ink.motionRaster=layer(W,H);
 return image.getContext('2d');
}
