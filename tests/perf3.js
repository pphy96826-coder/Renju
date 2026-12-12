(async()=>{
 const v=volume,g=v.directory;
 const modes=['still','hover','next','rotate','zoom','plan'];
 const out=[];
 const initial=motion;motion=false;resetGame();switchTree('volume');
 $('play').scrollIntoView({behavior:'instant',block:'start'});
 const f=v.draw.bind(v),tm=[];
 v.draw=t=>{const a=performance.now();f(t);tm.push(performance.now()-a)};
 const fmt=t=>+t.toFixed(2),median=(a,k=.5)=>fmt(a.slice().sort((a,b)=>a-b)[Math.floor((a.length-1)*k)]||0);
 for(const m of modes){
   g.close();motion=false;v.drag=false;v.fit();
   v.orient(m==='plan'?'overhead':'oblique');
   motion=true;invalidate(v);
   for(let i=0;i<8;i++)await waitFrame();
   tm.length=0;
   const times=[],prep=[];
   for(let i=0;i<74;i++){
     const b=performance.now();
     if(m==='hover')hoverCell(game.distribution(state).xs[(i*39)%224]);
     if(m==='next'&&i%7===0){
       if(!half&&!state.term)playWhite(game.distribution(state).ordered[0]);
     }
     if(m==='rotate'){v.drag=true;v.rotate(2.5,0)}
     if(m==='zoom'||m==='plan'){v.busy=true;v.zoom(v.hx,v.hy,i<37?1.068:1/1.068)}
     prep.push(performance.now()-b);
     times.push(await waitFrame());
     if(times.at(-1)-times[0]>4200)break;
   }
   const dt=times.slice(1).map((t,i)=>t-times[i]);
   out.push([m,fmt(1000*(times.length-1)/(times.at(-1)-times[0]||1)),median(dt,.95),median(tm),median(tm,.95),median(prep,.95),dt.filter(x=>x>40).length,tm.length]);
   v.busy=false;v.drag=false;motion=false;resetGame();
 }
 v.draw=f;v.fit();v.orient('sideways');motion=initial;requestRedraw();
 return out
})()
