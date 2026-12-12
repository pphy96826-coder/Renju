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
   stroke(c,n.path,flow.weights[n.w]*flow.unit*weight,hs(endHue(d.ds[n.w]),95,79));
   const l=9+5*strandRank(d.counts[n.w],d),[x,y]=n.p;
   const h=n.h;
   c.fillStyle=hs(h,85,55,.36);c.beginPath();
   for(const a of [-1,-.38,.38,1]){
     const dir=n.dir+a;
     const end=polar(n.p,dir,29+6*Math.sin(n.phase+a));
     c.moveTo(x,y);c.lineTo(...polar(n.p,dir-.42,17));c.lineTo(...end);
     c.lineTo(...polar(n.p,dir+.35,16));c.closePath();
   }
   c.fill();
   stroke(c,[polar(n.p,n.dir+Math.PI,17),n.p,polar(n.p,n.dir,12)],l*.34,hs(endHue(d.ds[n.w]),93,75));
 }
 c.beginPath();c.ellipse(600,818,308,29,0,0,TAU);
 c.strokeStyle='rgba(136,230,255,.55)';c.lineWidth=5;c.stroke();
 stroke(c,[[576,810],[624,810]],6,'#aaffee');
 return im;
}
