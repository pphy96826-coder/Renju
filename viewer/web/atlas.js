// Build-time artwork. Cropping and packing once keeps all textures in a
// single offline atlas; a frame contains only the moving transforms.
const placements={};
function makeAtlas(scale){
  const list=[];
  function add(key,box,detail,painter){
    let [x,y,w,h]=box;
    const patch=makePatch(...box,detail,painter),a=patch.im,c=a.getContext('2d');
    const rgba=c.getImageData(0,0,a.width,a.height).data;
    let left=a.width,right=0,top=a.height,bottom=0;
    for(let j=0,k=3;j<a.height;j++)for(let i=0;i<a.width;i++,k+=4)if(rgba[k]>2){
      left=Math.min(left,i);right=Math.max(right,i);top=Math.min(top,j);bottom=Math.max(bottom,j);
    }
    const w0=right-left+1,h0=bottom-top+1;
    if(w0<=0||h0<=0)throw Error('empty '+key);
    list.push({key,x:x+left/detail,y:y+top/detail,w:w0/detail,h:h0/detail,a,left,top,w0,h0});
  }
  const tree=model(game,game.root);
  for(const [j,ps]of limbPaths.entries()){
    const coords=ps.concat(...tree.twigs.filter(t=>t.j===j).map(t=>t.sprout));
    const xs=coords.map(x=>x[0]),ys=coords.map(x=>x[1]);
    let x=Math.min(...xs)-130,y=Math.min(...ys)-150;
    add('b'+j,[x,y,Math.max(...xs)+128-x,Math.max(...ys)+86-y],scale,c=>boughArt(c,j,tree));
  }
  add('roots',[140,410,920,474],scale,rootsArt);
  add('water',[0,735,1200,220],1,c=>waterArt(c,0));
  add('sky',[-24,-50,1248,980],.7,coldSky);
  for(const t of tree.twigs){
    add('s'+t.i,[-180,-180,360,360],scale,c=>{
      c.translate(-t.hinge[0],-t.hinge[1]);
      for(const n of t.nodes){

        const rnd=rng(n.seed*1178);
        for(let i=0;i<4;i++){
          const z=pointAlong(n.path,.42+rnd()*.53),a=n.dir+1.23*(i%2?1:-1);
          leaf(c,z,a,8+rnd()*13,rnd()*3+2,n.h,.34+rnd()*.4,.05);
        }
      }
    });
  }
  for(const n of tree.nodes)add('l'+n.id,[-70,-70,140,140],scale,c=>drawSpray(c,n));
  for(let i=0;i<60;i++){
    if(i%2===0)add('r'+i,[0,-16,256,32],1,c=>{
      const hue=i*6;
      let g=c.createLinearGradient(0,-16,0,16);
      for(const [k,s,l,a]of [[0,88,98,1],[.065,91,81,.97],[.13,95,45,.94],[.18,95,55,.91],[.37,77,19,.96],[.55,86,32,.81],[.7,91,58,.79],[.77,97,88,.85],[.84,96,52,.98],[.92,88,26,.98],[1,98,91,1]])g.addColorStop(k,hs(hue,s,l,a));
      c.fillStyle=g;c.fillRect(0,-16,256,32);
      for(let j=0;j<8;j++){
        const ps=Array.from({length:90},(_,k)=>[k/89*256,Math.cos(k/89*7.41+j*1.8)*(11.6+j*.22)]);
        stroke(c,ps,j%3?1.1:2.85,hs(hue+(j%2?25:-12),94,j%4?81:45,.41));
      }
      stroke(c,[[0,-14],[256,-14]],1.6,hs(hue,100,97,.96));
    });
    add('t'+i,[-20,-9,34,18],2.8,c=>tuft(c,i*6));
    add('g'+i,[-26,-26,52,52],1.1,c=>radiance(c,[0,0],25,i*6,1));
    add('f'+i,[-19,-19,38,38],1.25,c=>flare(c,[0,0],10,i*6));
  }
  add('source',[-52,-47,104,75],2.3,c=>{
    for(let i=-9;i<=9;i++){
      const path=cubic([i*.34,14],[i*1.7,1],[i*1.9,-11],[i*2.1-16,-43],12);
      stroke(c,path,i%2?.88:1.8,hs(178+(i+9)*3,98,83,.8));
    }
    for(let j=0;j<3;j++){
      c.beginPath();c.ellipse(0,14,25+j*11,2.6+j*2.5,0,0,TAU);
      c.strokeStyle=hs(177+j*18,98,88,.9-j*.2);c.lineWidth=1.41;c.stroke();
    }
  });
  add('ripple',[-215,-33,430,66],1.7,c=>{
    c.beginPath();c.ellipse(0,0,210,30,0,0,TAU);c.strokeStyle='rgba(140,234,255,.63)';c.lineWidth=1.36;c.stroke()
  });
  add('particle',[-8,-8,16,16],2,c=>{radiance(c,[0,0],7,195,1);disk(c,[0,0],1.32,'#faffff')});
  add('streak',[-21,-6,42,12],1.4,c=>{
    let grad=c.createLinearGradient(-20,0,20,0);
    grad.addColorStop(0,'rgba(135,226,255,0)');grad.addColorStop(.9,'rgba(221,255,255,.96)');
    grad.addColorStop(1,'rgba(255,255,255,0)');polygon(c,[[-20,0],[16,-1.3],[20,0],[16,1.3]],grad);
  });
  // Lowest skyline fit. A transparent apron prevents sampling adjacent sprites.
  list.sort((a,b)=>b.h0-a.h0);
  const width=4096,heights=new Int32Array(width/4);
  for(const o of list){
    const blocks=Math.ceil((o.w0+6)/4);let x=-1,y=1e7;
    for(let i=0;i<=heights.length-blocks;i++){
      let h=0;
      for(let j=i;j<i+blocks;j++){
        h=Math.max(h,heights[j]);
        if(h>=y){i=j;break}
      }
      if(h<y){x=i;y=h}
    }
    o.leftOut=4*x+3;o.topOut=y+3;
    for(let i=x;i<x+blocks;i++)heights[i]=y+o.h0+6;
    placements[o.key]=[o.leftOut,o.topOut,o.w0,o.h0,...[o.x,o.y,o.w,o.h].map(x=>+x.toFixed(3))];
  }
  const height=Math.max(...heights);
  console.log('atlas',scale,width,height,list.length);
  if(height>4096)return null;
  const im=layer(width,height),c=im.getContext('2d');
  for(const o of list){
    c.drawImage(o.a,o.left,o.top,o.w0,o.h0,o.leftOut,o.topOut,o.w0,o.h0);
    o.a.width=1;
  }
  return im;
}
