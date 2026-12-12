// Flow at a black position with n stones. Each outgoing edge counts the
// remaining plies, INCLUDING that edge's white move, so even a two-ply
// immediate finish retains positive width. No per-edge lower bound.
function shares(s){
  const d=game.distribution(s);
  if(!d.weights){
    const weights=new Float64Array(225);
    let sum=0;
    for(const w of d.xs)sum+=d.ds[w]-s.q.length;
    for(const w of d.xs)weights[w]=(d.ds[w]-s.q.length)/sum;
    d.weights=weights;d.sum=sum;
  }
  return d.weights;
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
