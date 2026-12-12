const fs=require('fs');config(JSON.parse(fs.readFileSync('meta.json')));
let seed=1;
const rand=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n};
const sample=async()=>{
 const cases=new Map();
 for(const [p,claims]of Object.entries(data.claims))for(const [x,[id]]of Object.entries(claims)){
  if(!cases.has(id))cases.set(id,[]);
  cases.get(id).push([+p,+x]);
 }
 let count=0;
 for(const [id,trials]of cases){
  const v=data.volumes[id];
  if(process.argv.length>2&&!process.argv.slice(2).some(s=>v.path.includes(s)))continue;
  const start=Date.now(),table=await load({...v,mirror:true},fs.readFileSync(id+'.gz'),[112,0,0,0],()=>{});
  table.mirror=v.mirror;console.log('indexed',id,v.path,trials.length,Date.now()-start,table.count);
  for(const [p,x]of trials){
    const actuals=R.filter(w=>data.physical[w]?.[0]===p);
    for(const w of [p,actuals[rand(actuals.length)]]){
      const k=data.physical[w][1],whites=[w,D[k][x]];
      let state;
      try{
        for(;;){
          state=follow(whites,table);
          if(state.terminal)break;
          const empty=R.filter(i=>!state.q.includes(i));
          whites.push(state.force[0]??state.focus[0]??empty[rand(empty.length)]);
        }
      }catch(e){console.log('bad',whites.map(cell),state,e);throw e}
      count++;
    }
  }
  console.log('played',count,Date.now()-start);
 }
 console.log('PASS',count);
};
sample().catch(e=>{console.log(e);process.exitCode=1});
