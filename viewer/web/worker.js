// Render exact low-resolution levels away from the input thread. One worker
// handles both canvases. The main thread sends a short white-move prefix.
let game,tree,prefix='',position,surface,high,image,motion=false;
const heatHue=(x,d)=>d.max===d.min?187:x===d.max?39:174+114*(x-d.min)/(d.max-d.min);
onmessage=async e=>{
 const m=e.data;
 if(m.picture){image=await createImageBitmap(m.picture);atlas=m.atlas;postMessage({artReady:true});return}
 if(m.init){
   game=new Strategy(m.meta,m.bytes);
   position=game.root;tree=model(game,game.root,m.positions);
   surface=new OffscreenCanvas(252,205);
   postMessage({start:true});return;
 }
 const {key,ws,w}=m;
 const parent=ws.join('.');
 if(prefix!==parent){position=game.follow(ws);prefix=parent}
 if(m.hi){
   const s=position,d=game.distribution(s);
   high??=new OffscreenCanvas(1050,848);
   const batch=new Batch(high,image,true);
   const v={w:1050,h:848,px:1,batch,tree,frontier:s,z:1,still:true,quality:1,levels:m.levels,
     flow:branchFlow(tree,s),activeNodes:tree.nodes.filter(n=>d.ds[n.w]),visibleNodes:[],
     scale:()=>.85,proj:([x,y])=>[.85*x+15,.85*y+28]};
   paintWorld(v,0);
   const bitmap=high.transferToImageBitmap();
   postMessage({key,hi:true,bitmap},[bitmap]);return;
 }
 const s=game.advance(position,w);
 const d=game.distribution(s);
 const bitmap=buildCrown(s,surface).transferToImageBitmap();
 postMessage({key,bitmap,choice:d.ordered[0],end:d.max,depths:d.ds},[bitmap]);
};
