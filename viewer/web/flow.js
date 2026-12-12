// A unit of width is a single ordered, physical game ending in Black's
// legal five. Real white replies that happen to share a DAG record still
// contribute separately. Integers remain below 2^53 all the way to H8.
function terminalCount(profile){
 if(profile.total===undefined){
   let value=0;
   for(const count of profile[0])value+=count;
   check(value>0&&Number.isSafeInteger(value),'终局棋序计数超出范围');
   profile.total=value;
 }
 return profile.total;
}
function shares(s){
 const d=game.distribution(s);
 if(d.weights)return d.weights;
 const weights=new Float64Array(225),counts=new Float64Array(225);
 const total=terminalCount(boardShape(s));
 let lo=Infinity,hi=0,sum=0;
 for(const w of d.xs){
   const count=terminalCount(replyShape(s,w));
   counts[w]=count;sum+=count;weights[w]=count/total;
   if(count<lo)lo=count;
   if(count>hi)hi=count;
 }
 check((s.term&&total===1&&!sum)||sum===total,'子线束的根数与父束不一致');
 Object.assign(d,{weights,counts,lo,hi,sum:total});
 return weights;
}
// A consistent absolute scale across every game, projection and zoom.
// Endings are black moves 9,11,...,35. A collapsed white reply uses
// the same colour as its longest continuation, as does its board label.
const finishHues=[154,162,175,189,207,238,262,282,306,330,354,378,391,402];
function endHue(ply){return finishHues[Math.max(0,Math.min(13,(ply-9)>>1))]}
// Only decorative guides (outside the proportional side view) use
// this relative emphasis. No exponent is applied to the widths.
function strandRank(count,d){
 if(d.hi<=d.lo)return 0;
 return limit(Math.log(count/d.lo)/Math.log(d.hi/d.lo),0,1);
}
// Left to right in the side view, pull successive Chebyshev rings away
// from H8. A 180-degree rotation moves a half-ring onto the opposite
// side. The plan view always uses the exact intersections.
function ringOrder(w){
 const x=w%15-7,y=Math.floor(w/15)-7,r=Math.max(Math.abs(x),Math.abs(y));
 if(!r)return 0;
 const side=x>0||x===0&&y>0?1:-1;
 const u=x*side,v=y*side;
 const along=v===r?u:u===r?2*r-v:4*r-u;
 // 2r(r-1) places in all inner semi-rings. The four straight
 // neighbours occupy the innermost slots, followed by four diagonals.
 const slot=r===1?[0,2,1,3][along]:along;
 return side*(2*r*(r-1)+slot+.5);
}
function strandList(s){
 const d=game.distribution(s);shares(s);
 if(d.sequence)return d.sequence;
 const sequence=d.xs.slice().sort((a,b)=>ringOrder(a)-ringOrder(b));
 let cumulative=0;
 d.centres=new Float64Array(225);d.slots=new Float64Array(225);
 for(let j=0;j<sequence.length;j++){
   const w=sequence[j];
   d.centres[w]=(cumulative+d.counts[w]*.5)/d.sum-.5;
   d.slots[w]=(j+.5)/sequence.length-.5;
   cumulative+=d.counts[w];
 }
 check(cumulative===d.sum,'排序时丢失了路径');
 return d.sequence=sequence;
}
// Width is conserved through every botanical fork. An orbit spray is an
// edge bundle, not a game node. A new focus normalizes its incoming width.
function branchFlow(tree,s){
  const weights=shares(s),unit=254;
  const sprays=tree.twigs.map(t=>t.nodes.reduce((a,n)=>a+weights[n.w]*unit,0));
  const limbs=limbPaths.map((p,j)=>{
    const cuts=tree.twigs.filter(t=>t.j===j).sort((a,b)=>a.t-b.t);
    let left=cuts.reduce((v,t)=>v+sprays[t.i],0),prev=0;
    const result=[];
    for(const t of cuts){
      const end=t.t*(p.length-1);
      if(left>1e-10&&end>prev){
        const ps=[pointAlong(p,prev/(p.length-1))];
        for(let i=Math.floor(prev)+1;i<end;i++)ps.push(p[i]);
        ps.push(pointAlong(p,t.t));
        result.push({ps,weight:left,start:prev/(p.length-1),end:t.t});
      }
      left-=sprays[t.i];prev=end;
    }
    check(Math.abs(left)<1e-8,'分枝流量不守恒');
    return result;
  });
  check(Math.abs(sprays.reduce((a,b)=>a+b,0)-unit)<1e-8,'树根流量不守恒');
  return {limbs,sprays,unit,weights};
}
function beam(c,path,width,h,anchor,rotation,alpha,phase=0,extent=1,sway=0){
  if(!width||width<0)return;
  alpha*=c.fade;width*=c.strokeScale;
  const key='r'+((Math.round(h/12)*2+60)%60);
  const end=path.length-1,co=Math.cos(rotation+sway),si=Math.sin(rotation+sway);
  const target=sway?spin(anchor,rootPoint,sway):anchor;
  const dx=target[0]-anchor[0]*co+anchor[1]*si,dy=target[1]-anchor[1]*co-anchor[0]*si;
  if(!c.gl){
    const v=c.ctx;
    v.setTransform(c.s*co,c.s*si,-c.s*si,c.s*co,c.x+c.s*dx,c.y+c.s*dy);
    v.globalAlpha=alpha;
    if(c.add){v.globalCompositeOperation='source-over';c.add=false}
    if(width<2){stroke(v,path,width,hs(h,88,78,.91));return}
    stroke(v,path,width,hs(h,91,78,.98));
    stroke(v,path,width*.85,hs(h,74,26,.89));
    stroke(v,path,width*.45,hs(h,90,59,.79));
    stroke(v,path,width*.12,hs(h,98,94));
    return;
  }
  const [u,v,tw,th]=atlas[key],iw=1/c.img.width,ih=1/c.img.height;
  let ax=0,ay=0,bx=0,by=0;
  const buf=c.array,du=(tw-2)*extent*iw/end;
  const sx=(u+1+(tw-2)*phase)*iw,sy=(v+1)*ih,sh=(th-2)*ih;
  for(let i=0;i<=end;i++){
    const [x,y]=path[i],p=path[Math.max(0,i-1)],q=path[Math.min(end,i+1)];
    const vx=q[0]-p[0],vy=q[1]-p[1],z=width*.5/(Math.sqrt(vx*vx+vy*vy)||1);
    const tx=(co*vx-si*vy)*z,ty=(si*vx+co*vy)*z;
    const x1=co*x-si*y+dx,y1=si*x+co*y+dy;
    const cx=x1-ty,cy=y1+tx,ex=x1+ty,ey=y1-tx;
    if(i){
      let k=c.count++*14;
      buf[k++]=ax;buf[k++]=ay;buf[k++]=cx-ax;buf[k++]=cy-ay;
      buf[k++]=sx+du*(i-1);buf[k++]=sy;buf[k++]=du;buf[k++]=sh;
      buf[k++]=bx-ax;buf[k++]=by-ay;buf[k++]=alpha;buf[k++]=0;
      buf[k++]=(ex-cx)-(bx-ax);buf[k++]=(ey-cy)-(by-ay);
    }
    ax=cx;ay=cy;bx=ex;by=ey;
  }
}
// A child coordinate unit is 1/K of a parent's. Convert a split width
// to child units before scaling any renderer. Thus k_parent*w_in equals
// k_child*sum(w_out) even while a parent and many children share a frame.
const levelRatio=34;
function inheritedWidth(s,w){return levelRatio*shares(s)[w]}
function widthLens(s,z,cx,cy,tree){
 if(z<=17)return 1;
 const d=game.distribution(s);
 let near=Infinity,ref=1;
 for(const n of tree.nodes)if(d.ds[n.w]>s.q.length+2){
   const dist=(n.p[0]-cx)**2+(n.p[1]-cy)**2;
   if(dist<near){near=dist;ref=inheritedWidth(s,n.w)}
 }
 if(near>65*65)return 1;
 const t=limit((z-17)/15,0,1);
 // A single magnification for all contemporaneous edges, including the parent.
 return mix(1,1/ref,t*t*(3-2*t));
}

// A travelling highlight is a short section of the very same polyline.
function strokeRun(c,path,u,v,width,tone){
 if(path.length<2||v<=u)return;
 const n=path.length-1,start=(Math.max(u,0)*n|0)+1,end=Math.min(v,1)*n;
 c.beginPath();c.moveTo(...pointAlong(path,u));
 for(let j=start;j<end;j++)c.lineTo(...path[j]);
 c.lineTo(...pointAlong(path,v));c.lineWidth=width;c.strokeStyle=tone;c.stroke();
}
function sight(c,p,r,color){
 const [x,y]=p,half=r*.48;
 c.save();c.lineCap='square';c.beginPath();
 for(const a of [-1,1])for(const b of [-1,1]){
   c.moveTo(x+a*r,y+b*half);c.lineTo(x+a*r,y+b*r);c.lineTo(x+a*half,y+b*r);
 }
 c.lineWidth=1.6;c.strokeStyle=color;c.stroke();c.restore();
}
