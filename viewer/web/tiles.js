// Visible tasks take priority. No pool is created until it is needed, and
// only a bounded set of bitmaps survives an arbitrary pan through the DAG.
const photos=new Map(),jobs=new Map();
let renderer=null,capable=!!(window.Worker&&window.OffscreenCanvas&&OffscreenCanvas.prototype.transferToImageBitmap),writing=0,primed=false;
let wakeTimer=0,assisting=false,material=false;
function askForArt(){
 if(!capable||!renderer||assisting)return;
 assisting=true;
 const source=$('texture')?Promise.resolve(new Blob([cacheBytes('texture')],{type:'image/webp'})):fetch('canopy.webp').then(r=>r.blob());
 source.then(picture=>{renderer?.postMessage({picture,atlas})}).catch(fallbackWorker);
}
function releaseJob(msg){
 const path=jobs.get(msg.key);
 if(!path){msg.bitmap.close?.();return}
 writing--;jobs.delete(msg.key);
 if(msg.hi){
   savePlanar(msg.key,msg.bitmap);
   for(const v of views)if(v.wanted?.has(msg.key)){v.lastPaint='';invalidate(v)}
   scheduleTiles();return;
 }
 if(photos.size>=248){
   const oldest=photos.keys().next().value;
   photos.get(oldest).bitmap.close?.();photos.delete(oldest);
 }
 photos.set(msg.key,msg);
 for(const v of views)if(v.wanted?.has(msg.key))invalidate(v);
 scheduleTiles();
}
function fallbackWorker(){
 if(renderer)renderer.terminate();
 renderer=null;capable=false;writing=0;primed=true;
 for(const job of jobs.values())job.sent=false;
 scheduleTiles();
}
function startTiles(){
 if(renderer||primed||!capable)return;
 try{
   const url=URL.createObjectURL(new Blob([$('worker').textContent],{type:'text/javascript'}));
   renderer=new Worker(url);URL.revokeObjectURL(url);
   renderer.onmessage=e=>{
     if(e.data.start){primed=true;if(front.batch&&!front.batch.gl)askForArt();scheduleTiles();return}
     if(e.data.artReady){material=true;scheduleTiles();return}
     releaseJob(e.data);
   };
   renderer.onerror=e=>{console.warn('小树使用分时绘制',e.message);fallbackWorker()};
   // The packed bytes stay read-only in both readers.
   renderer.postMessage({init:true,meta,bytes:game.u,positions:meta.positions});
 }catch{fallbackWorker()}
}
function askTile(v,s,n){
 const key=positionKey(s)+':'+n.w;
 const entry=photos.get(key);
 v.wanted.add(key);
 if(!entry&&!jobs.has(key))jobs.set(key,{ws:s.ws,w:n.w,key});
 return entry;
}
function scheduleTiles(){
 if(document.hidden||!jobs.size)return;
 if(capable&&!primed){startTiles();return}
 for(const [key,job]of jobs){
   if(job.sent)continue;
   if(!views.some(v=>v.showing&&!v.el.hidden&&v.wanted?.has(key))){
     jobs.delete(key);continue;
   }
   if(capable){
     if(job.hi&&!material){askForArt();continue}
     if(writing>=3)continue;
     job.sent=true;writing++;renderer.postMessage(job);
   }else{
     if(job.hi){jobs.delete(key);continue}
     if(wakeTimer)continue;
     const run=()=>{
       wakeTimer=0;
       if(!jobs.has(key))return scheduleTiles();
       job.sent=true;writing++;
       const s=game.follow(job.ws.concat(job.w)),d=game.distribution(s);
       releaseJob({key,bitmap:buildCrown(s,layer(168,137)),choice:d.ordered[0],end:d.max,depths:d.ds});
     };
     wakeTimer=window.requestIdleCallback?requestIdleCallback(run,{timeout:124}):setTimeout(run,30);
   }
 }
}
