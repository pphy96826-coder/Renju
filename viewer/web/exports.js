// Browser-side, build-time only. Spell out all 224 physical positions;
// each tile's 222 buds are obtained from its own 4-ply lookup.
function exportOpeningCrowns(){
 const a=layer(168*16,137*14),ctx=a.getContext('2d');
 const tile=layer(168,137);let count=0;
 for(const w of R){
   if(w===112)continue;
   const s=game.advance(game.root,w),d=game.distribution(s);
   check(d.xs.length===222,'incomplete crown');
   buildCrown(s,tile);
   ctx.drawImage(tile,count%16*168,Math.floor(count/16)*137);
   ++count;
 }
 check(count===224,'incomplete atlas');
 return a.toDataURL('image/webp',.8).split(',')[1];
}
function exportPoster(){
 const save=motion;motion=false;
 const c=layer(1476,1163),batch=new Batch(c,atlasImage,true);
 const opt=optical(game.root);
 const v={...opt,tree,batch,frontier:game.root,w:1230,h:969,px:1.2,z:1,still:true,
   visibleNodes:[],quality:1,scale:()=>1,proj:([x,y])=>[x+15,y+32.5]};
 paintWorld(v,0);motion=save;requestRedraw();
 return c.toDataURL('image/webp',.82).split(',')[1];
}
