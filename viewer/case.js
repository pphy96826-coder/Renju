// Differential replay using the v80 reader from before the DAG compiler.
const fs=require('fs');global.self=global;
const original=(()=>{ /* INSERT_V80_READER */
return {config,load,follow,prefix};
})();
const data=JSON.parse(fs.readFileSync('cache/manifest.json'));
original.config(data);
const game=new Strategy(JSON.parse(fs.readFileSync('cache/meta.json')),fs.readFileSync('cache/policy.bin'));
async function audit(){
 const move=w=>R.find(i=>cell(i)===w);
 const path='I9 I7 G8 H9 J12 I10 F8 D10'.split(' ').map(move);
 const origin=game.follow(path),d=game.distribution(origin);
 const {info}=original.prefix(path),v=data.volumes[info[0]];
 const book=await original.load({...v,mirror:true},fs.readFileSync('cache/vol'+info[0]+'.gz'),[112,0,0,0],()=>{});
 book.mirror=v.mirror;
 const lines=[],hist={};
 for(const w of d.xs){
   let s=game.advance(origin,w);
   while(!s.term)s=game.advance(s,game.distribution(s).ordered[0]);
   const ref=original.follow(s.ws,book);
   check(ref.terminal&&String(s.q)===String(ref.q)&&s.q.length===d.ds[w],'wrong longest line '+cell(w));
   hist[s.q.length]=(hist[s.q.length]||0)+1;
   lines.push([cell(w),cell(d.bs[w]),s.q.length,s.q.map(cell).join(' ')]);
 }
 console.log(origin.q.map(cell),lines.length,hist,lines.find(x=>x[0]==='O10'));
 const saved=JSON.parse(fs.readFileSync('../examples/ply18/book.json'));
 check(lines.length===208&&JSON.stringify(lines)===JSON.stringify(saved),'ply 18 trace mismatch');
 console.log('PASS 208 original continuations compared through both readers');
}
audit().catch(e=>{console.error(e);process.exitCode=1});
