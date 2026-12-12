// Differential replay using the v80 reader from before the DAG compiler.
const fs=require('fs');global.self=global;
const original=(()=>{ /* INSERT_V80_READER */
return {config,load,follow,prefix};
})();
const data=JSON.parse(fs.readFileSync('cache/manifest.json'));
original.config(data);
const game=new Strategy(JSON.parse(fs.readFileSync('cache/meta.json')),fs.readFileSync('cache/policy.bin'));
async function test(){
  const cases=new Map();
  for(const [p,claims] of Object.entries(data.claims))for(const [x,[i]]of Object.entries(claims)){
    if(!cases.has(i))cases.set(i,[]);cases.get(i).push([+p,+x]);
  }
  let n=0,seed=1;
  const rnd=max=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%max};
  for(const [i,q]of cases){
    const v=data.volumes[i],book=await original.load({...v,mirror:true},fs.readFileSync('cache/vol'+i+'.gz'),[112,0,0,0],()=>{});
    book.mirror=v.mirror;
    for(const [w,x]of q){
      const real=R.filter(y=>data.physical[y]?.[0]===w);
      for(const y of real){
        const k=data.physical[y][1];let s=game.follow([y,D[k][x]]);
        for(const kind of ['longest','mix']){
          let r=s;
          while(!r.term){
            const a=game.distribution(r);
            const choice=kind==='longest'||rnd(10)<7?a.ordered[0]:a.xs[rnd(a.xs.length)];
            r=game.advance(r,choice);
          }
          const ref=original.follow(r.ws,book);
          check(ref.terminal&&String(ref.q)===String(r.q),'different: '+i+' '+ref.q.map(cell)+' <> '+r.q.map(cell));
          n++;
        }
      }
    }
    console.log(i,n);
  }
  console.log('PASS physical v80 lines',n);
}
test().catch(e=>{console.error(e);process.exitCode=1});
