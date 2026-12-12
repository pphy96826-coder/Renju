(async()=>{
 const answer={}, v=volume, r=v.directory;
 const saved=motion;
 const ok=(x,m)=>{if(!x)throw Error(m)};
 const settle=async()=>{await waitFrame();await waitFrame();await waitFrame()};
 const rect=id=>$(id).getBoundingClientRect();
 motion=false;resetGame();switchTree('volume');
 $('panel').scrollIntoView({behavior:'instant',block:'center'});
 v.orient('overhead');await settle();v.draw(performance.now());
 const b=rect('volume');
 const hits=[];
 for(const w of game.distribution(state).xs){
   const [x,y]=worldPoint(v,...coord(w),state.finish);
   const hit=r.at(x,y);
   if(hit!==2||r.pointed?.bin.w!==w||x<0||x>v.w||y<0||y>v.h)hits.push(cell(w));
 }
 answer.width=innerWidth;
 answer.board=[b.width,b.height];
 answer.missed=hits;
 answer.n=224-hits.length;
 answer.panelOver=$('panel').scrollWidth-$('panel').clientWidth;
 const overlap=(i,j)=>{
   const a=rect(i),b=rect(j);
   return Math.min(a.right,b.right)-Math.max(a.left,b.left)>1&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1;
 };
 answer.collision=[];
 const testButtons=()=>{
   const visible=['overview','sameScale','dragMode','liveZoom','branchAction','resumeHere','upLayer','branchInfo','lineRead','locate','heightKey','rowCut','strandKey','overhead','sideways','oblique','expand','artMode','volumeMode','graphMode']
       .filter(id=>rect(id).width>1);
   for(let i=0;i<visible.length;i++){
     const id=visible[i],box=rect(id),p=rect('panel');
     if(box.left<p.left-.5||box.right>p.right+.5)answer.collision.push(id+' overflow');
     for(const j of visible.slice(i+1))if(overlap(id,j))answer.collision.push(id+'/'+j);
   }
 };
 for(const cellName of ['A1','O1','O15','A15','I9']){
   r.close();const w=parseMove(cellName),[x,y]=worldPoint(v,...coord(w),35);
   const hit=r.at(x,y);
   if(!hit)continue;
   r.click(hit,true,{...r.pointed,x,y});v.draw(performance.now());
   ok(r.pin&&r.w===w&&state===game.root,'wrong pin '+cellName);
   const go=rect('branchGo');
   if(y+b.y>=go.top&&y+b.y<=go.bottom&&x+b.x>=go.left&&x+b.x<=go.right)answer.collision.push('covered '+cellName);
   if(cellName==='I9')testButtons();
 }
 answer.axisClearance=+(rect('branchAction').top-b.y-v.project(0,7.97,1)[1]).toFixed(1);
 if(!r.pin)r.previewMove(parseMove('I9'));
 if(!r.pin)return answer;
 $('branchGo').click();
 while(half)await waitFrame();
 await settle();
 ok(lineName(state)==='H8 I9 G9','advance first pair');
 r.previewMove(parseMove('I7'));v.draw(performance.now());testButtons();
 const cc=rect('branchGo');
 answer.confirm=[cc.x,cc.y,cc.width,cc.height];
 answer.collision=[...new Set(answer.collision)];
 answer.scroll=document.documentElement.scrollWidth-innerWidth;
 motion=saved;
 return answer;
})()
