async z=>{
          longlist.length=0;pts.length=0;front.show(game.root);
          if(z!==1&&z!==0){let n=tree.byW.get(97);front.z=z;front.cx=n.p[0];front.cy=n.p[1];front.normalize();invalidate(front)}
          const begin=performance.now();
          for(let i=0;i<160;i++){
            if(z===0){front.zoom(front.w*.5,front.h*.5,Math.exp(.076));front.cx=tree.byW.get(97).p[0];front.cy=tree.byW.get(97).p[1]}
            await waitFrame();
            if(performance.now()-begin>1950||z===0&&i>=49)break;
          }
          const v=pts.map(row=>row[1]).sort((a,b)=>a-b),dt=pts.slice(1).map((row,i)=>row[2]-pts[i][2]).sort((a,b)=>a-b),ms=pts.at(-1)?.[2]-pts[0]?.[2];
          const fmt=a=>[0,.5,.95,1].map(q=>+a[Math.floor((a.length-1)*q)]?.toFixed(2));
          return [z,+(1000*(pts.length-1)/ms).toFixed(2),fmt(v),fmt(dt),pts.length,longlist.length,front.hits.length,photos.size,front.quality,capable]
        }