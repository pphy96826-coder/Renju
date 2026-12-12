// Software fallback. Keep the exact background for a stationary camera.
// Lightweight articulated moving leaves and root-to-leaf lights are drawn
// separately so panning on devices without WebGL does not re-rasterize the
// entire 4096px optical atlas on each frame.
const planarCache=new Map();
function savePlanar(key,img){
 if(planarCache.size>=8){
   const key=planarCache.keys().next().value;
   planarCache.get(key).close?.();planarCache.delete(key);
 }
 planarCache.set(key,img);
}
function planarArt(v,view){
 const s=v.frontier, key='high/'+positionKey(s)+'/'+v.levels;
 if(planarCache.has(key)){
   const old=planarCache.get(key);planarCache.delete(key);planarCache.set(key,old);return old;
 }
 if(s.q.length===1&&!v.levels&&$('poster').naturalWidth>0)return $('poster');
 if(capable){
   view.wanted.add(key);
   if(!jobs.has(key))jobs.set(key,{ws:s.ws,key,hi:true,levels:v.levels});
   if(s.parent){
     const entry=photos.get(positionKey(s.parent)+':'+s.ws.at(-1));
     if(entry&&!entry.rect)return entry.bitmap;
     if(entry?.rect){
       if(!entry.small){
         const im=entry.small=layer(168,137);
         im.getContext('2d').drawImage(entry.bitmap,...entry.rect,0,0,168,137);
       }
       return entry.small;
     }
   }
   return buildCrown(s,layer(192,157));
 }
 const img=layer(864,700),batch=new Batch(img,atlasImage,true);
 const q={...v,batch,z:1,noClear:false,fade:1,still:true,quality:0,
   visibleNodes:[],scale:()=>.70,proj:([x,y])=>[.70*x+12,.70*y+23],
   w:864,h:700,px:1};
 paintWorld(q,0);
 savePlanar(key,img);return img;
}
function softwareScene(v,view){
 const {ctx:glass,t}=view;
 const {batch:c,activeNodes:ns,tree,z,flow,frontier:s,px}=v;
 const a=v.scale(),[ax,ay]=v.proj([0,0]),o=c.ctx;
 const angle=motion?Math.sin(t*1.11)*.0068*clamp((4-z)/2.6,0,1):0;
 const waves=Array(9).fill(angle);v.waves=waves;
 if(!view.samePaint){
   // Children below 1:1 are already represented by their exact cached tiles.
   const im=z<5?planarArt(v,view):null;
   c.start(v);
   if(im){
     o.globalAlpha=v.fade*clamp((5-z)/3,.06,1);
     o.setTransform(px*a,0,0,px*a,px*ax,px*ay);
     if(im===$('poster'))o.drawImage(im,-15,-32.5,1230,969);
     else if(im.width<360)o.drawImage(im,0,-29,1200,978);
     else o.drawImage(im,-17.65,-32.94,1235.29,997.65);
   }
   if(z>2){
     o.setTransform(px*a,0,0,px*a,px*ax,px*ay);
     o.globalAlpha=clamp((z-2)/2,0,1)*v.fade;
     const tones=[173,181,199,203,257,268,315,329,18];
     for(const [j,b]of flow.limbs.entries())for(const seg of b)stroke(o,seg.ps,seg.weight*v.strokeScale,hs(tones[j],89,60,.34));
     for(const u of tree.twigs)if(flow.sprays[u.i])stroke(o,u.sprout,flow.sprays[u.i]*v.strokeScale,hs(u.h,77,65,.35));
     for(const n of ns)if(c.visible(...n.p,144)){
       const term=v.d.ds[n.w]===s.q.length+2;
       stroke(o,term?n.path:n.link,v.flow.unit*v.flow.weights[n.w]*v.strokeScale,hs(endHue(v.d.ds[n.w]),92,73,.66));
       if(term)stroke(o,n.path.slice(-3),.51,hs(endHue(v.d.ds[n.w]),98,87,.9));
     }
   }
   o.globalAlpha=1;
 }
 const [x,y]=v.proj(rootPoint);
 if(!v.noClear){
   const el=c.canvas;
   el.style.transformOrigin=x+'px '+y+'px';el.style.transform='rotate('+angle+'rad)';
 }
 for(const u of tree.twigs)u.spin=0;
 c.rect=[-ax/a,-ay/a,(v.w-ax)/a,(v.h-ay)/a];
 for(const n of ns){
   n.live=v.noClear?n.p:spin(n.p,rootPoint,angle);
   if(c.visible(...n.live,56))v.visibleNodes.push(n);
 }
 if(!motion||z>=4||!v.visibleNodes.length)return;
 glass.save();glass.setTransform(px*a,0,0,px*a,px*ax,px*ay);
 glass.globalAlpha=v.fade*clamp((4-z)/2,.15,1);
 for(let j=0;j<(z<.62?4:14);j++){
   const k=(.31*t+j*.614)%1,n=ns[(j*37+Math.floor(.31*t+j*.614)*11)%ns.length];
   const p=track(n,tree,k,waves);
   if(!c.visible(...p,16))continue;
   const tail=track(n,tree,Math.max(0,k-.027),waves);
   stroke(glass,[p,tail],1.8,hs(n.h,93,84,.72));flare(glass,p,5.6,n.h);
 }
 if(z>.6)for(const n of v.visibleNodes)if(n.id%13===0){
   const [x,y]=n.live,phase=n.phase;
   const theta=.42*Math.sin(t*2+phase)+n.dir;
   leaf(glass,[x,y],theta,25,4.4,n.h,.86,.11);
   const glow=Math.cos(t*1.63+phase);
   if(glow>.75)flare(glass,n.live,9*glow,n.h);
 }
 glass.restore();
}
