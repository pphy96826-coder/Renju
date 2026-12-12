// A crown is an exact, small projection of the NEXT board. Decorative
// reflections can be omitted, but the move mask and widths cannot.
function buildCrown(s,im,weight=s.parent?inheritedWidth(s.parent,s.ws.at(-1)):1){
 const c=im.getContext('2d'),k=im.width/1200;
 c.setTransform(k,0,0,k,0,29*k);c.clearRect(0,-29,1200,978);
 c.lineJoin='round';c.lineCap='round';
 const d=game.distribution(s),flow=branchFlow(tree,s);
 for(const [j,segments]of flow.limbs.entries()){
   const hue=[173,181,199,203,257,268,315,329,18][j];
   for(const b of segments){
     stroke(c,b.ps,b.weight,hs(hue,95,55,.18));
     stroke(c,b.ps,b.weight*weight,hs(hue,91,75,.97));
     stroke(c,b.ps,b.weight*weight*.34,hs(hue,97,94,.88));
   }
 }
 for(const t of tree.twigs)if(flow.sprays[t.i])stroke(c,t.sprout,flow.sprays[t.i]*weight,hs(t.h,90,72));
 for(const n of tree.nodes){
   if(!d.ds[n.w])continue;
   stroke(c,n.path,flow.weights[n.w]*flow.unit*weight,hs(n.h,95,79));
   const l=9+5*(d.ds[n.w]-d.min)/(d.max-d.min||1),[x,y]=n.p;
   const h=n.h;
   c.fillStyle=hs(h,85,55,.36);c.beginPath();
   for(const a of [-1,-.38,.38,1]){
     const dir=n.dir+a;
     const end=polar(n.p,dir,29+6*Math.sin(n.phase+a));
     c.moveTo(x,y);c.lineTo(...polar(n.p,dir-.42,17));c.lineTo(...end);
     c.lineTo(...polar(n.p,dir+.35,16));c.closePath();
   }
   c.fill();
   disk(c,n.p,l*1.18,hs(h,96,58,.7));disk(c,n.p,l*.8,hs(h,98,78));
   c.fillStyle='white';c.fillRect(x-l*.45,y-l*.64,5,5);
 }
 c.beginPath();c.ellipse(600,818,308,29,0,0,TAU);
 c.strokeStyle='rgba(136,230,255,.55)';c.lineWidth=5;c.stroke();
 disk(c,rootPoint,27,'#aaffee');
 return im;
}
