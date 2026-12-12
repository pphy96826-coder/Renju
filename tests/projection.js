(async()=>{
 const v=volume,d=v.directory,root=game.root,save=motion;
 const draw=()=>{v.draw(performance.now());v.updateBar()};
 let checks=0;
 const ok=(a,text)=>{if(!a)throw Error('projection: '+text);checks++};
 const near=(a,b,label)=>ok(Math.abs(a-b)<1e-7*Math.max(1,Math.abs(a),Math.abs(b)),label+' '+a+'/'+b);
 const expected=[73062808,497566670236,380384187908,1101685561124,2259846491632,1175658256772,
   947895180756,551206645672,276460025648,94180048468,57588768668,23482574796,9547512540,884633856];
 motion=false;stopDemo();resetGame();switchTree('volume');v.orient('oblique');
 $('play').scrollIntoView({behavior:'instant',block:'start'});
 await waitFrame();await waitFrame();draw();
 const plan=filamentPlan(root);
 ok(plan.total===7376459620884&&plan.rows.length===224,'complete ordered games');
 ok(plan.bands.length===3000,'root groups');
 ok(new Set(plan.rows.map(r=>ringOrder(r.w))).size===224,'unique radial order');
 const inner=plan.rows.slice(108,116);
 for(const row of inner){
   const [x,y]=coord(row.w);
   ok(Math.max(Math.abs(x),Math.abs(y))===1,'inner ring');
   const k=openingName(childOf(root,row.w).s)[0];
   ok(k===(x*y?'浦月':'花月'),'opening type');
   ok(row.count===(x*y?90837170097:118722980009),'opening history count');
 }
 const heights=new Float64Array(36);
 let prev=0;
 for(const b of plan.bands){
   ok(b.lo===prev&&b.lo<b.hi&&Number.isSafeInteger(b.hi),'no gaps between strands');
   ok(b.end>=9&&b.end<=35&&(b.end&1),'legal terminal layer');
   heights[b.end]+=b.hi-b.lo;prev=b.hi;
 }
 ok(prev===plan.total,'lost histories');
 for(let j=0;j<14;j++){
   const end=j*2+9;
   ok(heights[end]===expected[j]&&v.comb.idle.ends[end]===expected[j],'exact length '+end);
   const button=$('strandKey').children[j];
   button.click();draw();ok(v.comb.cap.end===end&&v.comb.cap.count===expected[j],'legend '+end);
   button.click();
 }
 const sockets=(s,all=false)=>{
   const p=filamentPlan(s);carve(p);
   let budget=0,measure=0;
   const n=p.n;
   for(const row of p.rows){
     const {x,z}=row;
     const [u,t]=pillar(p,row,row.end);
     near(u,x,'tip x');near(t,z,'tip z');
     const factor=gatherAt(p,row,n+1);
     near(factor*factor,row.count/p.total,'area fraction');budget+=factor*factor;
     near(gatherAt(p,row,n),1,'fixed entry');
     near(gatherAt(p,row,n+2),1,'fixed exit');
     near(gatherAt(p,row,n+1,0),1,'at rest');
     near(gatherAt(p,row,n+1.5),gatherAt(p,row,n+.5),'symmetric local deformation');
     const a=childCoordinates(p,row,row.end,-BOARD_SPAN*.5,0);
     const b=childCoordinates(p,row,row.end,BOARD_SPAN*.5,0);
     near(b[0]-a[0],STONE,'nested board span');
     near(.5*(b[0]+a[0]),u,'nested centre');
     const rays=samplesFor(row,64).list;
     let last=row.start,xx=0,xz=0,zz=0;
     for(const f of rays){
       ok(f.lo===last&&f.hi>f.lo&&f.lo>=f.bin.lo&&f.hi<=f.bin.hi,'optical interval');
       last=f.hi;measure+=f.hi-f.lo;
       ok(f.x*f.x+f.z*f.z<=1,'disk');
       xx+=f.x*f.x;xz+=f.x*f.z;zz+=f.z*f.z;
     }
     if(rays.length>4)ok(xx*zz-xz*xz>.001,'non-planar filament packing');
     ok(last===row.start+row.count,'complete count');
     if(all){
       for(let k=1;k<=row.end;k++){
         const section=row.sections[k],count=row.bands.reduce((a,b)=>a+(b.end>=k?b.hi-b.lo:0),0);
         ok(section.n===count,'unbroken cross-section at '+k);
         if(k>=n+2)near(gatherAt(p,row,k),1,'no movement above this white layer');
       }
     }
   }
   near(budget,1,'all contracted areas sum to parent');
   ok(measure===p.total,'integer histories accounted for');
 };
 sockets(root,true);
 ok(!document.querySelector('#panel input[type=range],#sheet'),'no random access layer picker');
 ok(v.comb.cap.count===heights[35],'default cap');
 const turn=v.yaw,tilt=v.tilt;
 v.rotate(175,-81);draw();
 ok(v.pose==='free'&&v.yaw!==turn&&v.tilt!==tilt,'free orbit');
 const p=worldPoint(v,-3,4,23);v.pan(24,-36);draw();
 const q=worldPoint(v,-3,4,23);
 near(q[0]-p[0],24,'pan X');near(q[1]-p[1],-36,'pan Y');
 v.zoom(q[0],q[1],1.67);draw();
 const z=worldPoint(v,-3,4,23);
 near(z[0],q[0],'zoom X');near(z[1],q[1],'zoom Y');
 ok(state===root&&stepIndex===0,'camera changed board');
 const pose=()=>[v.yaw,v.tilt,v.cx,v.cy,v.z,v.centerPly,v.vZoom];
 const held=pose();
 d.hover(97);draw();
 ok(v.comb.count===118722980009&&v.comb.marker.w===97,'pulled H9');
 ok(v.comb.cap.count===195016704&&v.comb.cap.end===35,'H9 endpoint count');
 const pulled=v.comb.drawn.markerPath,src=v.comb.drawn.paths[0].path;
 near(pulled[1][0],src[1][0],'attached X');near(pulled[1][1],src[1][1],'attached Y');
 d.close();grid[97].click();
 ok(half&&stepIndex===1,'only white two');
 while(half)await waitFrame();
 draw();ok(eq(v.s,state)&&state.ws.join()==='97'&&!d.pin,'chosen H9');
 sockets(state);
 const pos=positionKey(v.s);
 v.rotate(527,327);draw();v.pan(-26,8);draw();v.zoom(v.hx,v.hy,2.4);draw();
 ok(positionKey(state)===pos&&positionKey(v.s)===pos,'subtree camera isolation');
 const sub=v.comb.idle;
 const tip=worldPoint(v,0,0,1);
 ok(sub.paths.length===222&&Number.isFinite(tip[1]),'222 connected replies');
 $('upLayer').click();draw();
 ok(v.s===game.root&&state.q.length===3,'view parent without undo');
 pose().forEach((x,j)=>near(x,held[j],'restore parent view '+j));
 resetGame();v.fit();v.orient('oblique');draw();
 const i9=childOf(game.root,parseMove('I9')).s;
 newPosition(i9);draw();
 const i7=parseMove('I7');
 hoverCell(i7);draw();
 ok(v.comb.count===18368542491&&v.comb.marker.k===4,'I7 ply and count');
 const picked=v.comb.drawn;
 const neutral=viewBasis(picked,0).basis;
 const active=viewBasis(picked,1).basis;
 const waist=active.find(p=>p.k===4);
 near(waist.factor,.4496820484556959,'I7 contracted diameter');
 near(waist.factor**2,.20221394470331086,'I7 contracted area');
 for(let i=0;i<active.length;i++){
   if(active[i].k<=3||active[i].k>=5){
     ok(JSON.stringify(active[i])===JSON.stringify(neutral[i]),'unexpected motion at '+active[i].k);
   }
 }
 hoverCell(-1);resetGame();v.orient('sideways');draw();
 for(const {row,path} of v.comb.idle.paths){
   for(let k=1;k<path.length;k++)near(path[k][1],v.project(0,0,k)[1],'side projection');
 }
 v.row=6;v.refresh();draw();
 ok(v.comb.count===plan.rows.filter(r=>Math.floor(r.w/15)===6).reduce((x,r)=>x+r.count,0),'row filter');
 v.row=-1;v.fit();v.orient('overhead');draw();
 // Compare the culled top projection to the full 3D sampler. Check
 // disks fully visible, extending past the frame, and far off centre.
 const base=viewBasis(v.comb.idle,0).basis.at(-1),seed=plan.byW.get(parseMove('I9'));
 const r=STONE*.5;
 for(const [scale,offset,goal] of [[1,0,64],[9,12,2048],[65,365,32768]]){
   const p={...base};
   for(const key of ['xx','xz','yx','yz','diameter'])p[key]*=scale;
   p.x=320-offset-p.xx*seed.x-p.xz*seed.z;
   p.y=210-p.yx*seed.x-p.yz*seed.z;
   const full=samplesFor(seed,goal).list,seen=new Set();
   visibleCaps(seed,p,640,420,goal,(u,t,x,z,end,rgb,opacity,j,length)=>{
     const f=full[j];
     ok(!seen.has(j)&&length===full.length&&f.end===end,'endcap interval');
     near(f.x,x,'endcap x');near(f.z,z,'endcap z');
     ok(capBand(seed,goal,x,z)===f.bin,'picked the rendered terminal length');
     seen.add(j);
   });
   ok(seen.size>0,'no endcaps in view');
   for(let j=0;j<full.length;j++){
     const f=full[j],x=seed.x+r*f.x,z=seed.z+r*f.z;
     const u=p.x+p.xx*x+p.xz*z,t=p.y+p.yx*x+p.yz*z;
     if(u>=0&&t>=0&&u<=640&&t<=420)ok(seen.has(j),'visible ray culled');
   }
   if(goal===64)for(let i=0;i<91;i++){
     const x=Math.sin(7*i)*.8,z=Math.cos(i*13)*.78;
     const dist=f=>(f.x-x)**2+(f.z-z)**2;
     const nearest=full.reduce((a,b)=>dist(a)<dist(b)?a:b);
     ok(capBand(seed,goal,x,z)===nearest.bin,'wrong terminal in gap');
   }
   delete seed.rays;
 }
 for(const scale of [1,8,15,96]){
   const [x,z]=coord(seed.w),[u,t]=worldPoint(v,x,z,plan.n);
   v.zoom(u,t,scale/v.z);draw();
   const p=viewBasis(v.comb.idle,0).basis.at(-1);
   const count=resolutionFor(v),px=v.comb.idle.c.canvas.width/v.w,py=v.comb.idle.c.canvas.height/v.h;
   let probes=0;
   visibleCaps(seed,p,v.w*px,v.h*py,count,(a,b,x,z,end)=>{
     if(probes>=12||a<4||b<4||a>v.w*px-4||b>v.h*py-4)return;
     const pick=v.comb.ray(a/px,b/py);
     ok(pick?.bin.w===seed.w&&pick.bin.end===end,'zoom selected wrong branch or colour '+scale);
     probes++;
   });
   ok(probes>0&&(!seed.rays||seed.rays.goal<4096),'oversized picking array');
   const ctx=v.base,bin=seed.bands.find(b=>b.end!==seed.end);
   d.hover(seed.w,bin,true);draw();
   const m=v.comb.marker,black=game.distribution(state).bs[seed.w];
   for(const w of [274,299,380,406,581,592,712]){
     const a=planLabel(ctx,{w,directory:d},m,black,3);
     ok(a.text.includes('此线 '+bin.end+' 手')&&a.text.includes('I9'),'missing end on plan');
     const h=ctx.measureText(a.text).width*.5+9;
     ok(a.x>h&&a.x+h<=w-(w<400?84:152),'plan caption overlaps controls');
   }
   d.close();d.previewMove(seed.w);draw();
   ok(!planLabel(ctx,v,v.comb.marker,black,1).text.includes('此线'),'preview must not invent a terminal');
   d.close();
 }
 v.fit();v.orient('oblique');draw();
 motion=save;requestRedraw();
 return {checks,groups:plan.bands.length,total:plan.total,ends:[...heights].filter(Boolean),waist:waist.factor};
})()
