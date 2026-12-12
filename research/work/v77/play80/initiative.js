const fs=require('fs');config(JSON.parse(fs.readFileSync('meta.json')));
async function initiative(){
  const tasks=new Map(),out=[];
  for(const [w,x,b] of JSON.parse(fs.readFileSync('roots.json'))){
    const [id]=prefix([w,x]).info;
    if(!tasks.has(id))tasks.set(id,[]);
    tasks.get(id).push([w,x,b]);
  }
  for(const [id,trials]of tasks){
    const v=data.volumes[id];
    const table=await load({...v,mirror:true},fs.readFileSync(id+'.gz'),[112,0,0,0],()=>{});
    table.mirror=v.mirror;
    for(const [w,x,b]of trials){
      const q=follow([w,x],table).q;
      check(q[4]===b && q.length===5,'Black 5');
      const B=bit[112]|bit[q[2]]|bit[b];
      for(const y of R)if(!q.includes(y)){
        const W=bit[w]|bit[x]|bit[y];
        const open=threes[y].some(([s,e])=>(s&W)===W&&!((s|e)&B));
        const simple=fives[y].some(([s])=>(s&W)===W&&!(s&B));
        const z=follow([w,x,y],table);
        check(z.q.length===7 && !z.terminal,'Black 7');
        if(z.force.length>1)for(const block of z.force){
          const end=follow([w,x,y,block],table);
          check(end.terminal&&end.q.length===9,'expected exact five');
        }
        out.push([...z.q.map(cell),open?'活三':simple?'其他三子同处无黑子的五格线':'未形成无阻三子线',z.force.length,z.force.map(cell).join(' '),[w,x,y].map(cell).join(' ')]);
      }
    }
  }
  fs.writeFileSync('out.json',JSON.stringify(out));
}
initiative().catch(e=>{console.error(e);process.exitCode=1});
