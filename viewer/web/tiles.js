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
const openingCrowns=new Image();
let crownsReady=false;
function rememberTile(key,value){
 if(photos.size>=248){
   const oldest=photos.keys().next().value;
   photos.get(oldest).bitmap.close?.();photos.delete(oldest);
 }
 photos.set(key,value);
}
// Every tile is an exact picture of one physical opening. Recover its
// child mask from the uncompressed records, not the pixels on the page.
function openingTile(w){
 const slot=w>112?w-1:w;
 const [rep,k]=meta.physical[w],rows=meta.first[rep],inv=inverse[k];
 const depths=new Uint8Array(225);
 let end=0,choice=-1;
 for(let i=0;i<225;i++){
   const id=rows[inv[i]];
   if(!id)continue;
   depths[i]=4+game.depth(id);
   if(depths[i]>end){end=depths[i];choice=i}
 }
 return {bitmap:openingCrowns,rect:[(slot%16)*168,Math.floor(slot/16)*137,168,137],choice,end,depths};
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
 rememberTile(msg.key,msg);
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
   renderer.postMessage({init:true,meta,layers,bytes:game.u,positions:meta.positions});
 }catch{fallbackWorker()}
}
function askTile(v,s,n){
 const key=positionKey(s)+':'+n.w;
 let entry=photos.get(key);
 if(!entry&&!s.parent&&crownsReady){
   entry=openingTile(n.w);rememberTile(key,entry);
 }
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
