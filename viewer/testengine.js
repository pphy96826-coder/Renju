// Run with Node. Compare first moves with the original book and emit a
// platform-independent opponent trace for a second replay by the C binary.
'use strict';
const fs=require('fs');
const meta=JSON.parse(fs.readFileSync('cache/meta.json'));
const game=new Strategy(meta,fs.readFileSync('cache/policy.bin'));
let hash=0x811c9dc5, total=0,checked=0, visits=0;
const mix=v=>hash=Math.imul(hash^v,0x01000193)>>>0;
const stats={};
let fd=fs.openSync('cache/lines.bin','w');
for(let w=0;w<225;w++)if(w!==112){
 const s=game.advance(game.root,w);
 const a=game.distribution(s);
 for(const x of a.xs){
  let u=game.advance(s,x),finish=u.finish;
  const expected=finish;
  stats[finish]=(stats[finish]||0)+1;
  while(!u.term){
    const dist=game.distribution(u);
    check(dist.max===expected,'depth');
    visits+=dist.xs.length;
    u=game.advance(u,dist.ordered[0]);
  }
  check(u.q.length===finish&&game.line(u).length>0,'actual finish');
  total++;checked+=u.ws.length;
  for(const x of u.q)mix(x);mix(255);
  fs.writeSync(fd,Buffer.from([u.q.length,...u.q]));
 }
}
fs.closeSync(fd);
console.log({total,checked,visits,stats,hash:hash.toString(16)});
console.log(game.follow(['G15','I15','H15','E11'].map(c=>R.find(x=>cell(x)===c))).q.map(cell));

check(total===49728&&checked===586036&&visits===102693864&&hash===0x33527ac1,'line regression');
