'use strict';
// All distances below are in tree coordinates. The world is anchored to the
// spring at (600,805). Joints are for bundling edges; only beads are positions.
const TAU=Math.PI*2;
const limit=(x,a,b)=>Math.max(a,Math.min(b,x));
const mix=(a,b,t)=>a+(b-a)*t;
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const lerp=(a,b,t)=>[mix(a[0],b[0],t),mix(a[1],b[1],t)];
const polar=(p,a,r)=>[p[0]+Math.cos(a)*r,p[1]+Math.sin(a)*r];
const delta=(p,x,y)=>[p[0]+x,p[1]+y];
const angle=(a,b)=>Math.atan2(b[1]-a[1],b[0]-a[0]);
const rng=s=>()=>{s=(Math.imul(1664525,s)+1013904223)>>>0;return s/4294967296};
const hs=(h,s,l,a=1)=>'hsla('+h+','+s+'%,'+l+'%,'+a+')';
const pointAlong=(p,t)=>{t=limit(t,0,1)*(p.length-1);let i=Math.min(p.length-2,t|0);return lerp(p[i],p[i+1],t-i)};
function cubic(p,a,b,q,n=20) {
  const out=[];
  for(let i=0;i<=n;i++){
    const t=i/n,u=1-t;
    out.push([0,1].map(j=>p[j]*u**3+3*a[j]*u*u*t+3*b[j]*t*t*u+q[j]*t**3));
  }
  return out;
}
function curve(...pairs){
  let pts=[pairs[0]];
  for(let j=1;j<pairs.length;j+=3)pts.push(...cubic(pairs[j-1],pairs[j],pairs[j+1],pairs[j+2],18).slice(1));
  return pts;
}
function drawPath(c,path){
  c.beginPath();c.moveTo(...path[0]);
  for(let i=1;i<path.length;i++)c.lineTo(...path[i]);
}
function disk(c,p,r,fill){
  c.beginPath();c.arc(...p,r,0,TAU);c.fillStyle=fill;c.fill();
}
function stroke(c,ps,w,color){
  drawPath(c,ps);c.lineWidth=w;c.strokeStyle=color;c.stroke();
}
function polygon(c,p,fill,edge,width=.6){
  drawPath(c,p);c.closePath();c.fillStyle=fill;c.fill();
  if(edge){c.lineWidth=width;c.strokeStyle=edge;c.stroke()}
}
function layer(w,h){
  const a=document.createElement('canvas');a.width=Math.ceil(w);a.height=Math.ceil(h);return a;
}
const radiants=new Map();
function radiance(c,p,r,h,alpha){
  const k=Math.round(h/6)*6;
  if(!radiants.has(k)){
    const a=layer(128,128),g=a.getContext('2d'),f=g.createRadialGradient(64,64,0,64,64,64);
    f.addColorStop(0,hs(k,100,85,.97));f.addColorStop(.12,hs(k,98,69,.68));
    f.addColorStop(.34,hs(k,93,57,.29));f.addColorStop(.68,hs(k,88,54,.075));f.addColorStop(1,hs(k,86,54,0));
    g.fillStyle=f;g.fillRect(0,0,128,128);radiants.set(k,a);
  }
  const old=c.globalAlpha;c.globalAlpha=old*alpha;
  c.drawImage(radiants.get(k),p[0]-r,p[1]-r,r*2,r*2);c.globalAlpha=old;
}
// Bent glass ribbons with a darker inner volume, two bright rims and
// caustic filaments twisting inside. Thickness is measured normal to the path.
function ribbon(c,ps,r1,r2,h,seed,shine=1){
  const rnd=rng(seed),last=ps.length-1,phase=rnd()*6.28;
  const frames=ps.map((p,i)=>{
    const a=ps[Math.max(0,i-1)],b=ps[Math.min(last,i+1)],u=i/last;
    const k=mix(r1,r2,Math.pow(u,.76))*(1+.09*Math.sin(u*8+phase))/Math.max(1,dist(a,b));
    return [p,k*(a[1]-b[1]),k*(b[0]-a[0]),u];
  });
  const side=(off,twist=0,phase1=0,period=1)=>frames.map(([p,dx,dy,u])=>{
    const v=off+twist*Math.sin(u*TAU*period+phase1);
    return [p[0]+dx*v,p[1]+dy*v];
  });
  const shade=(a,b,d,e,f)=>{
    const linear=c.createLinearGradient(...ps[0],...ps[last]);
    linear.addColorStop(0,hs(212,86,a,d));linear.addColorStop(.42,hs((h+200)/2,75,b,e));linear.addColorStop(1,hs(h,98,f,.94));
    return linear;
  };
  const outline=side(1).concat(side(-1).reverse());
  polygon(c,outline,shade(10,21,.96,.82,32));
  const twist=1.2+rnd()*.48;
  const center=side(-.11,.72,phase,twist);
  polygon(c,center.concat(side(1).reverse()),shade(38,49,.38,.36,58));
  const wide=r1>8;
  if(wide){
    for(let j=0;j<12;j++){
      const ph=phase+.24*j;
      const v=side((rnd()-.5)*.17,.5+rnd()*.38,ph,twist+rnd()*.23);
      stroke(c,v,.4+rnd()*r1*.082,hs(j%4?h:178,83,j%3?66:24,.24*shine));
    }
    stroke(c,side(.03,.86,phase+2.2,twist),r1*.11,shade(86,73,.56,.67,76));
    stroke(c,side(-.1,.75,phase-.23,twist),1.35,'rgba(230,253,255,.8)');
    stroke(c,side(.02,.85,phase+2.4,twist),1.1,hs(190,96,92,.71));
    stroke(c,side(0,.85,phase+3.14,twist),1.4,hs(275,99,83,.78));
  }
  stroke(c,side(-.98),Math.max(.7,r1*.07),shade(67,84,.88,.85,93));
  stroke(c,side(.93),Math.max(.65,r1*.04),hs(h,97,82,.82*shine));
  stroke(c,center,Math.max(.56,.05*r1),hs(h,92,94,.8*shine));
}
// Branch paths are shared by all moves in the same spray. Terminal branch
// counts come from the current legal moves, never from random decoration.
const rootPoint=[600,803];
const limbPaths=[
  curve(rootPoint,[517,699],[583,660],[429,596],[300,545],[277,475],[185,508]),
  curve(rootPoint,[572,695],[536,550],[378,490],[324,465],[277,351],[170,377]),
  curve(rootPoint,[511,714],[653,546],[459,418],[378,365],[400,238],[283,238]),
  curve(rootPoint,[525,693],[677,565],[543,391],[492,314],[553,200],[459,157]),
  curve(rootPoint,[558,698],[555,661],[615,517],[678,376],[533,320],[611,140]),
  curve(rootPoint,[493,665],[706,578],[660,415],[633,301],[761,276],[784,163]),
  curve(rootPoint,[584,660],[609,599],[724,480],[851,364],[805,262],[936,242]),
  curve(rootPoint,[621,665],[511,665],[816,499],[899,457],[942,367],[1045,379]),
  curve(rootPoint,[509,686],[681,599],[813,580],[955,554],[944,476],[1042,509])
];
const clusters=[
  // x, y, main bough, junction parameter, radius, wavelength hue
  [102,526,0,.96,66,168],[194,600,0,.84,62,180],[298,565,0,.69,72,168],[419,618,0,.46,69,191],
  [135,390,1,.95,85,185],[251,436,1,.81,78,167],[370,467,1,.51,71,198],[226,294,1,.83,70,184],
  [331,329,2,.75,81,202],[319,198,2,.96,80,184],[467,396,2,.5,72,194],[455,294,2,.63,72,221],
  [450,137,3,.98,77,207],[555,222,3,.78,70,233],[539,97,3,.9,65,194],[523,473,3,.36,48,201],
  [646,88,4,.98,78,253],[644,221,4,.77,72,272],[568,344,4,.59,71,243],
  [748,122,5,.94,82,261],[797,239,5,.80,79,288],[691,332,5,.57,68,300],[758,418,5,.38,75,271],
  [895,187,6,.95,73,313],[874,333,6,.72,85,319],[999,278,6,.89,84,332],[1038,384,7,.94,78,340],
  [932,428,7,.73,75,328],[831,514,7,.53,66,305],[1081,490,8,.93,70,17],[971,552,8,.76,85,349],
  [1072,602,8,.9,62,27],[876,619,8,.57,61,20],[751,607,8,.36,62,329],[716,513,7,.34,55,302]
];
function colorAt(h,variation){
  return (h+variation+360)%360;
}
// Every white-two symmetry orbit owns a spray at the opening. Later sprays
// bundle nearby choices with equal black replies. No artificial game states.
function groupsFor(game,s){
  const d=game.distribution(s),groups=[];
  const slots=clusters.map((a,i)=>i).sort((l,r)=>clusters[r][4]-clusters[l][4]||l-r);
  if(s.q.length===1){
    const orbits=new Map();
    for(const w of d.xs){
      const key=game.meta.physical[w][0];
      if(!orbits.has(key))orbits.set(key,[]);
      orbits.get(key).push(w);
    }
    const blocks=[...orbits.values()].sort((a,b)=>b.length-a.length||d.ds[b[0]]-d.ds[a[0]]||a[0]-b[0]);
    blocks.forEach((a,i)=>groups[slots[i]]=a);
  }else{
    let k=0;
    const seq=d.xs.slice().sort((x,y)=>d.bs[x]-d.bs[y]||d.ds[x]-d.ds[y]||x-y);
    for(const [i,id]of slots.entries()){
      const count=Math.round(seq.length*(i+1)/slots.length+Math.sin(Math.PI*(i+1)/slots.length)*7);
      groups[id]=seq.slice(k,count);k=count;
    }
  }
  return groups;
}
function model(game,s,positions=null){
  const d=game.distribution(s), groups=groupsFor(game,s), nodes=[],twigs=[];
  for(let i=0;i<clusters.length;i++){
    const [x,y,j,t,r,h]=clusters[i],order=groups[i],rand=rng(1227+i*439);
    const fork=pointAlong(limbPaths[j],t);
    const center=[x,y],a=angle(fork,center),hinge=polar(center,a+Math.PI,Math.min(r*.48,dist(fork,center)*.35));
    const sprout=cubic(fork,lerp(fork,delta(hinge,(j-4)*-9,45),.35),polar(hinge,a+Math.PI+.4,25),hinge,14);
    const twig={j,i,h,fork,hinge,sprout,t,nodes:[]};twigs.push(twig);
    for(let z=0;z<order.length;z++){
      const w=order[z],phase=z*2.39996+i*1.87+(rand()-.5)*.5;
      const p=polar(center,phase,r*Math.sqrt((z+.55)/order.length)*(.74+rand()*.39));
      const tone=colorAt(h,(rand()-.5)*35);
      const node={p,home:p.slice(),w,b:d.bs[w],end:d.ds[w],h:tone,id:nodes.length,twig,phase,seed:rand()*19000|0};
      twig.nodes.push(node);nodes.push(node);
    }
  }
  // Give every gem an individual hit target, preserving the silhouette.
  if(positions){
    check(positions.length===nodes.length,'几何数据不完整');
    nodes.forEach((n,i)=>{
      const [w,x,y]=positions[i];
      check(w===n.w,'几何与开局映射不符');n.p=[x,y];
    });
  }else for(let k=0;k<40;k++){
    for(let i=0;i<nodes.length;i++){
      const x=nodes[i],a=x.p;
      a[0]=limit(mix(a[0],x.home[0],.012),39,1161);
      a[1]=limit(mix(a[1],x.home[1],.012),39,683);
      for(let j=0;j<i;j++){
        const b=nodes[j].p,l=dist(a,b);
        if(l>=39)continue;
        const v=(39-l)/(l+.001)*.48;
        const u=(a[0]-b[0])*v,w=(a[1]-b[1])*v;
        a[0]+=u;a[1]+=w;b[0]-=u;b[1]-=w;
      }
    }
  }
  for(const n of nodes){
    const f=n.twig.hinge,v=angle(f,n.p),len=dist(f,n.p);
    const bow=(n.seed%2?1:-1)*Math.min(22,len*.32);
    const c1=polar(lerp(f,n.p,.39),v+Math.PI/2,bow);
    const c2=polar(lerp(f,n.p,.8),v+Math.PI/2,bow*.54);
    n.path=cubic(f,c1,c2,n.p,10);
    n.dir=angle(c2,n.p);
    n.link=n.path.map((p,i)=>[p[0],p[1]+(351/34)*(i/10)**2]);
    n.radius=7.1+limit((n.end-d.min)/(d.max-d.min||1),0,1)*3.4;
    n.branch=limbPaths[n.twig.j].slice(0,1+Math.floor(n.twig.t*(limbPaths[n.twig.j].length-1))).concat(n.twig.sprout,n.path);
  }
  return {s,twigs,nodes,byW:new Map(nodes.map(n=>[n.w,n])),d};
}
// Pointed, individually faceted leaves. Coordinates are local to a twig tip.
function leaf(c,o,a,len,width,h,light,curveSide){
  const tip=polar(o,a,len),m=polar(lerp(o,tip,.51),a+Math.PI/2,width*curveSide);
  const l=polar(m,a-Math.PI/2,width),r=polar(m,a+Math.PI/2,width);
  const v=polar(lerp(m,tip,.28),a+.5,1);
  const bright=hs(h,92,79,.85*light);
  c.beginPath();c.moveTo(...o);c.quadraticCurveTo(...polar(l,a-Math.PI/2,width*.72),...tip);
  c.quadraticCurveTo(...polar(r,a+Math.PI/2,width*.65),...o);c.closePath();
  c.fillStyle=hs(h,82,38,.45*light);c.fill();
  c.strokeStyle=hs(h,96,80,.85*light);c.lineWidth=.72;c.stroke();
  polygon(c,[o,l,v],hs(h,93,64,.74*light));
  polygon(c,[v,l,tip],hs(h-7,97,83,.85*light));
  polygon(c,[tip,r,v],hs(h+16,98,52,.86*light));
  polygon(c,[r,o,v],hs(h-13,91,47,.66*light));
  stroke(c,[o,v,tip],.78,bright);
  stroke(c,[v,l,tip],.62,hs(h+6,92,97,.85*light));
}
function jewel(c,p,r,h,hot=1){
  const [x,y]=p,f=c.createRadialGradient(x-r*.29,y-r*.36,0,x,y,r);
  f.addColorStop(0,hs(h,99,98));f.addColorStop(.24,hs(h,97,83));f.addColorStop(.43,hs(h,95,65));
  f.addColorStop(.68,hs(h+6,85,40));f.addColorStop(.82,hs(h-3,85,29));f.addColorStop(1,hs(h,98,78));
  disk(c,p,r,f);c.strokeStyle=hs(h,96,87,.91);c.lineWidth=.95;c.stroke();
  c.beginPath();c.arc(x,y,r*.78,Math.PI*.95,Math.PI*1.65);c.strokeStyle='rgba(247,255,255,.92)';c.lineWidth=r*.095;c.stroke();
  c.beginPath();c.arc(x,y,r*.83,.14,1.38);c.strokeStyle=hs(h,93,86,.86);c.lineWidth=r*.12;c.stroke();
  disk(c,[x-r*.31,y-r*.42],r*.21,'#f9ffff');
  disk(c,[x+r*.47,y+r*.39],r*.124,hs(h+23,95,84,.9));
  if(hot>1)radiance(c,p,r*2.25,h,.45);
}
function flare(c,[x,y],r,h){
  radiance(c,[x,y],r*1.65,h,.9);
  polygon(c,[[x-r,y],[x-r*.1,y-r*.1],[x,y-r*1.45],[x+r*.1,y-r*.1],[x+r,y],[x+r*.1,y+r*.1],[x,y+r*1.45],[x-r*.1,y+r*.1]],hs(h,100,95,.82));
  disk(c,[x,y],r*.15,'#f8ffff');
}
function drawSpray(c,n){
  const rand=rng(n.seed+123),h=n.h;
  const count=4+Math.floor(rand()*6);
  const start=[-6,0];
  for(let i=0;i<count;i++){
    const a=(i*.5|0)*.53*(i%2?1:-1)+(rand()-.5)*.57;
    const o=polar(start,a,4+rand()*14);
    const hue=h+(rand()-.5)*27;
    const l=11+rand()*24;
    const ch=polar(o,a,l*.2);
    stroke(c,[start,ch],.8,hs(hue,89,83,.68));
    leaf(c,o,a,l,l*(.134+rand()*.125),hue,.4+rand()*.58,(rand()-.5)*.87);
    if(rand()<.36){
      const r=polar(o,a+.19,5+rand()*38);
      disk(c,r,rand()*1.9+.45,hs(hue,98,82,.93));
    }
  }
}
function boughArt(c,j,tree){
  const ps=limbPaths[j];
  const h=[173,181,199,203,257,268,315,329,378][j];
  const rand=rng(971+j*763);
  rand();
  for(const twig of tree.twigs)if(twig.j===j){
    const {sprout,h:color}=twig;
    rand();
    // Smaller lateral twigs, set back from the bright interactive jewels.
    for(let k=0;k<9;k++){
      const x=pointAlong(sprout,.14+rand()*.81),a=angle(x,twig.hinge)+(rand()-.5)*2.65;
      const y=polar(x,a,30+rand()*67);
      const trail=cubic(x,polar(x,a-.5,20),polar(y,a+2.55,20),y,9);
      stroke(c,trail,.8+rand(),hs(color,89,68,.38));
      for(let q=0;q<6;q++){
        const o=pointAlong(trail,.32+rand()*.66);
        const l=10+rand()*20;
        leaf(c,o,a+(q%2?1:-1)*(.3+rand()*.68),l,l*.19,color+(rand()-.5)*35,.15+rand()*.36,.2);
      }
    }
  }
  // Fine threads on the inside of each bough.
  for(let i=0;i<4;i++){
    const v=pointAlong(ps,.27+rand()*.4),a=angle(v,ps.at(-1))+(rand()-.5)*1.8;
    const l=polar(v,a,80+rand()*96);
    const sap=cubic(v,polar(v,a+.45,62),polar(l,a+2.56,60),l);
    stroke(c,sap,1,hs(h,95,80,.47));
    for(let k=0;k<7;k++){
      const x=pointAlong(sap,.34+.64*rand());
      leaf(c,x,a+(k%2?1:-1)*rand(),12+rand()*20,3+rand()*2,h,.35,.02);
    }
  }
}
function rootsArt(c){
  const rand=rng(568);
  for(let j=0;j<25;j++){
    const sign=j%2?1:-1;
    const x=sign*(80+rand()*306),t=[600+x,818+(rand()-.5)*42];
    const h=sign<0?160+rand()*52:224+rand()*92;
    const path=curve([570+rand()*62,708+rand()*67],[600+sign*(18+rand()*48),801],[600+x*.18,798],
      [600+x*.39,802+rand()*18],[600+x*.6,825],[600+x*.78,803+rand()*22],t);
    c.globalAlpha=.35+rand()*.58;
    ribbon(c,path,2.3+rand()*13,.22,h,j*19+441);
    c.globalAlpha=1;
  }
  for(let i=0;i<62;i++){
    const s=i%2?1:-1,d=s*(rand()*325+89);
    const p=[600+d,809+rand()*44],a=pointAlong(limbPaths[s>0?7:1],rand()*.16);
    const trail=cubic(a,[600+d*.29,816],[600+d*.6,797+rand()*47],p,28);
    stroke(c,trail,.35+rand()*.79,hs(i%3?184:260,91,79,.2+rand()*.42));
  }
  const spine=curve([588,812],[624,750],[528,715],[591,612],[647,521],[624,501],[598,453]);
  ribbon(c,spine,24,2.5,197,17193);
  const caustic=curve([622,818],[538,726],[546,667],[637,606],[707,564],[647,517],[772,437]);
  ribbon(c,caustic,13,1.25,268,747);
}
function waterArt(c,t){
  const grad=c.createRadialGradient(600,820,5,600,820,510);
  grad.addColorStop(0,'rgba(119,240,247,.24)');grad.addColorStop(.41,'rgba(90,162,252,.08)');grad.addColorStop(1,'rgba(90,162,252,0)');
  c.save();c.translate(600,821);c.scale(1,.2);c.translate(-600,-821);c.fillStyle=grad;c.fillRect(0,214,1200,1200);c.restore();
  const rand=rng(9328);
  for(let i=0;i<46;i++){
    const a=rand()*TAU,m=rand()*510+68,h=194+rand()*84;
    c.beginPath();c.ellipse(600,824,m,m*.105,0,a,a+rand()*3);
    c.lineWidth=.3+rand()*1.35;c.strokeStyle=hs(h,86,77,.05+.14*rand());c.stroke();
  }
  for(let j=0;j<3;j++){
    const a=(t*.13+j/3)%1,w=55+a*393;
    c.beginPath();c.ellipse(600,822,w,w*.152,0,0,TAU);c.strokeStyle=hs(196+j*9,95,78,.46*(1-a));c.lineWidth=1.7;c.stroke();
  }
  for(let i=0;i<170;i++){
    const x=rand()*2-1,p=[600+x*506,829+Math.pow(rand(),1.8)*133*(1-Math.abs(x)**1.65)];
    const h=x<0?184:256, len=rand()*12+.5;
    stroke(c,[delta(p,-len*.4,0),delta(p,len*.7,.2)],rand()*1.9+.3,hs(h,89,78,.05+rand()*.14));
  }
}
function makePatch(x,y,w,h,scale,draw){
  const im=layer(w*scale,h*scale),c=im.getContext('2d');
  c.scale(scale,scale);c.translate(-x,-y);c.lineCap='round';c.lineJoin='round';
  draw(c);return {im,x,y,w,h};
}
function stamp(c,z){c.drawImage(z.im,z.x,z.y,z.w,z.h)}
function spin(p,origin,a){
  const dx=p[0]-origin[0],dy=p[1]-origin[1];
  return [origin[0]+dx*Math.cos(a)-dy*Math.sin(a),origin[1]+dy*Math.cos(a)+dx*Math.sin(a)];
}
function turnAbout(c,o,a){c.translate(...o);c.rotate(a);c.translate(-o[0],-o[1])}
function setWind(tree,t,on){
  const waves=limbPaths.map((_,i)=>on*(.008*Math.sin(t*1.13-i*.45)+.005*Math.cos(t*.77+i*.2)));
  for(const twig of tree.twigs){
    const breeze=on*(.074*Math.sin(1.39*t-twig.hinge[0]/147+twig.i*.33)+.04*Math.cos(t*2.02-twig.hinge[1]/96));
    twig.spin=breeze;
    for(const n of twig.nodes){
      n.wave=on*(.168*Math.sin(t*2.32+n.phase)+.097*Math.sin(t*1.61-n.p[0]/100));
      n.live=spin(spin(n.p,twig.hinge,breeze),rootPoint,waves[twig.j]);
    }
  }
  return waves;
}
// Follow the articulated skeleton. Particles travel from the roots along
// a real candidate's own trunk, branch, twig and leaf, in that order.
function track(n,tree,t,waves){
  const {j,hinge,spin:wind,sprout}=n.twig;
  if(t<=.62)return spin(pointAlong(limbPaths[j],n.twig.t*t/.62),rootPoint,waves[j]);
  if(t<=.81)return spin(pointAlong(sprout,(t-.62)/.19),rootPoint,waves[j]);
  return spin(spin(pointAlong(n.path,(t-.81)/.19),hinge,wind),rootPoint,waves[j]);
}
function coldSky(c){
  const rand=rng(224);
  for(const [x,y,r,h,a]of [[310,336,418,179,.31],[766,298,456,262,.28],[938,430,380,328,.26],[596,714,294,194,.21],[634,408,354,215,.24],[1094,497,201,16,.18]])
    radiance(c,[x,y],r,h,a);
  for(let i=0;i<1580;i++){
    let a=TAU*rand(),r=Math.sqrt(rand()),p=[590+Math.cos(a)*r*601,393+Math.sin(a)*r*389];
    let h=186+rand()*95;
    disk(c,p,.32+rand()**5*1.42,hs(h,92,82,.08+rand()**3*.64));
  }
}
