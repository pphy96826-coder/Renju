// The tree can preview a single reply. There is one permanent board,
// with the same intersections for mouse, touch and keyboard input.
class PlyDirectory{
 constructor(view){
   this.v=view;this.ply=0;this.w=-1;this.pin=false;this.trace=null;this.grid=grid;
   const panel=$('branchAction');
   for(const event of ['pointerdown','pointermove','dblclick','wheel'])panel.addEventListener(event,e=>e.stopPropagation());
   panel.addEventListener('keydown',e=>{
     e.stopPropagation();
     if(e.key==='Escape'){e.preventDefault();this.close();view.el.focus({preventScroll:true})}
   });
   $('branchGo').onclick=()=>this.commit();
   $('branchClear').onclick=()=>{this.close();view.el.focus({preventScroll:true})};
   view.el.addEventListener('keydown',e=>{
     if(e.target===view.el&&e.key==='Enter'&&this.pin&&this.enabled()){
       e.preventDefault();e.stopImmediatePropagation();this.commit();
     }
   },true);
 }
 enabled(){return spatial}
 nextPly(){return state.term&&!half?state.q.length:stepIndex+2}
 current(){return !half&&!state.term&&!replyTimer&&eq(this.v.s,state)}
 setMode(){
   $('panel').classList.toggle('stack',this.enabled());
   if(!this.enabled())this.close();
   this.attach();
 }
 attach(){
   const panel=$('panel'),desk=$('match').parentElement;
   desk.classList.toggle('enlarged',spatial&&panel.classList.contains('bigger'));
 }
 close(){
   $('branchAction').hidden=true;this.anchor=null;this.v.el.style.cursor='';
   this.want=0;this.pointed=null;this.trace=null;this.w=-1;this.atEnd=this.tipEnd=0;
   if(!this.ply)return;
   this.ply=0;this.pin=false;this.v.focus=null;
   pointAtBoard(null);invalidate(this.v);
 }
 at(x,y){
   const v=this.v;
   this.pointed=null;
   if(!this.enabled()||v.tween||v.busy||!this.current()||x<(v.top?1:31)||x>v.w-1)return 0;
   this.pointed=v.comb.ray(x,y,3.65);
   // Even the very tip of a bundle only identifies the immediate reply.
   return this.pointed?this.nextPly():0;
 }
 over(x,y){
   if(!this.enabled())return false;
   if(this.pin||this.v.touch.size||automatic!==null||replyTimer)return true;
   this.want=[x,y];
   if(!this.frame)this.frame=requestAnimationFrame(()=>{
     this.frame=0;
     if(!this.want||!this.enabled()||this.pin||this.v.drag||this.v.tween||this.v.busy)return;
     const [u,t]=this.want;
     if(this.at(u,t))this.hover(this.pointed.bin.w,this.pointed.bin,true);
     else this.close();
   });
   return true;
 }
 previewMove(w){
   if(!this.enabled()||!this.current())return false;
   const row=filamentPlan(state).byW.get(w);
   if(!row||this.v.row>=0&&this.v.row!==Math.floor(w/15))return false;
   if(this.pin&&this.w===w)return true;
   this.click(this.nextPly(),false,{bin:row.bands.find(b=>b.end===row.end)});
   return this.pin&&this.w===w;
 }
 click(k,touch,hit){
   if(!hit||k!==this.nextPly()||!this.current())return;
   if(!hit.bin||!filamentPlan(state).byW.get(hit.bin.w)?.bands.includes(hit.bin))return;
   if(this.pin&&this.w===hit.bin.w){this.commit();return}
   this.hover(hit.bin.w,hit.bin,Number.isFinite(hit.x));
   this.pin=true;this.anchor=state;
   const d=game.distribution(state),b=d.bs[this.w];
   $('branchName').textContent='白 '+cell(this.w)+' → 黑 '+cell(b);
   $('branchGo').querySelector('b').textContent=d.ds[this.w]===state.q.length+2?'落子至终局':'进入下一层';
   $('branchGo').setAttribute('aria-label',$('branchName').textContent+'，'+$('branchGo').querySelector('b').textContent);
   $('branchAction').classList.toggle('high',hit.y>this.v.h-63);
   $('branchAction').hidden=false;
   $('pickerPrompt').textContent='已选中，确认后落子';
   this.v.el.style.cursor='pointer';
   this.v.el.focus({preventScroll:true});invalidate(this.v);
 }
 commit(){
   if(!this.pin||this.anchor!==state||!this.enabled()||!this.current()||this.ply!==this.nextPly())return;
   const w=this.w;
   if(!game.distribution(state).ds[w])return;
   const inButton=$('branchAction').contains(document.activeElement);
   this.close();playWhite(w);
   if(inButton)this.v.el.focus({preventScroll:true});
 }
 hover(w,bin=null,fromPointer=false){
   if(!this.current()||!game.distribution(state).ds[w]){this.close();return}
   this.v.el.style.cursor='pointer';
   this.ply=this.nextPly();this.w=w;this.trace=bin;this.atEnd=bin?.end||0;
   // A shared URL or a board preview identifies the whole branch.
   // Only a pointer on the tree identifies an individual colour too.
   this.tipEnd=fromPointer?this.atEnd:0;
   pointAtBoard(childOf(state,w));
   invalidate(this.v);
 }
}

// These are guides engraved into the glass plinth. All rings are in the
// XZ plane and have a real near and far side when the view is rotated.
function orbitLine(c,v,k,r,from,to,width,tone,lift=0){
 const steps=Math.max(10,Math.ceil(Math.abs(to-from)*18));
 c.beginPath();
 for(let i=0;i<=steps;i++){
   const a=mix(from,to,i/steps);
   const [u,t]=worldPoint(v,r*Math.cos(a),r*Math.sin(a),k+lift);
   if(i)c.lineTo(u,t);else c.moveTo(u,t);
 }
 c.strokeStyle=tone;c.lineWidth=width;c.stroke();
}
function rackBack(v,c){
 if(!v.directory.enabled())return;
 const {w,h,s}=v,n=s.q.length;
 const origin=worldPoint(v,0,0,n),start=worldPoint(v,0,0,1);
 const p=(x,z)=>worldPoint(v,x,z,n);
 const halo=(a,r,g,t)=>{
   const fill=c.createRadialGradient(a[0],a[1],0,a[0],a[1],r);
   fill.addColorStop(0,g);fill.addColorStop(.42,t);fill.addColorStop(1,'#06132900');
   c.fillStyle=fill;c.fillRect(a[0]-r,a[1]-r,2*r,2*r);
 };
 c.save();
 if(!v.movingCamera){
   const limit=Math.max(w,h);
   halo(p(0,0),Math.min(limit,v.a*9.2),'#51e7e245','#06587847');
   halo(worldPoint(v,0,0,n+.51*(s.finish-n)),Math.min(limit,v.a*12.9),'#3253cc4f','#31399c34');
   halo(worldPoint(v,0,0,n+.78*(s.finish-n)),Math.min(limit,v.a*9.8),'#bf61e225','#61268216');
 }
 const L=7.4;
 if(Math.abs(v.by)>.035){
   const corners=[p(-L,-L),p(L,-L),p(L,L),p(-L,L)];
   const g=c.createLinearGradient(corners[0][0],corners[0][1],corners[2][0],corners[2][1]);
   g.addColorStop(0,'#55f4f226');g.addColorStop(.48,'#16435785');g.addColorStop(.84,'#34488842');g.addColorStop(1,'#a4a7ff45');
   for(let i=0;i<4;i++){
     const a=corners[i],b=corners[(i+1)%4];
     if(a[2]+b[2]<origin[2]*2)continue;
     polygon(c,[a,b,delta(b,0,3),delta(a,0,3)],'#195c7352','#80fff858',.7);
   }
   polygon(c,corners,g,'#9feef387',.95);
   const lines=new Path2D();
   for(let j=-7;j<=7;j++)for(const [a,b]of [[p(-7,j),p(7,j)],[p(j,-7),p(j,7)]]){
     lines.moveTo(a[0],a[1]);lines.lineTo(b[0],b[1]);
   }
   c.lineWidth=.68;c.strokeStyle='#a4f9fb3e';c.stroke(lines);
   if(!v.movingCamera){
     for(const i of [0,1,2,3]){
       const a=corners[i],b=corners[(i+1)%4],t=corners[(i+3)%4];
       stroke(c,[lerp(a,b,.054),a,lerp(a,t,.054)],1.5,'#c4fffcbf');
     }
     for(let j=0;j<4;j++)orbitLine(c,v,n,1.83+j*.62,0,TAU,1,'#65f6fd3a');
     c.setLineDash([1,6]);orbitLine(c,v,n,5.28,0,TAU,1.7,'#a2fcfa6a');c.setLineDash([]);
   }
 }
 if(v.inView(origin,v.a*3)){
   const r=trunkBudget(v)/(2*v.a);
   for(let j=0;j<4;j++)orbitLine(c,v,n,r*(1.03+.25*j),0,TAU,j===0?2:1,j===0?'#d4ffffad':'#6cf7fe70');
 }
 if(n>1&&v.inView(start,9))orbitLine(c,v,1,.6,0,TAU,1.55,'#d3fffbab');
 c.restore();
}
function rackFront(v,c,time){
 if(!v.directory.enabled())return;
 const n=v.s.q.length,root=worldPoint(v,0,0,n);
 const f=motion?time*.00054:0;
 c.save();
 if(v.top){
   const d=game.distribution(v.s);
   const size=STONE*v.a*.5;
   for(let i=0;i<n;i++){
     const pt=worldPoint(v,...coord(v.s.q[i]),n);
     if(!v.inView(pt,size))continue;
     const r=size*.91;
     disk(c,pt.slice(0,2),r,i%2?'#eef7ff':'#050d18');
     circle(c,pt,r,.9,i===n-1?'#8dffe9':'#94d9ef7a');
     if(r>6.8)type3(c,pt,i+1,clamp(r,9,18),i%2?'#0a1428':'#ecf6ff',600);
   }
   if(numbers&&size>7){
     for(const w of d.xs){
       if(v.row>=0&&Math.floor(w/15)!==v.row)continue;
       const pt=worldPoint(v,...coord(w),n);
       if(!v.inView(pt,size))continue;
       c.font='650 '+clamp(size*.92,10,19)+'px -apple-system,sans-serif';
       c.textAlign='center';c.textBaseline='middle';
       c.strokeStyle='#061326dc';c.lineWidth=3;
       c.strokeText(showEnd(d.ds[w],v.s),pt[0],pt[1]);c.fillStyle='#fff';
       c.fillText(showEnd(d.ds[w],v.s),pt[0],pt[1]);
     }
   }
 }
 if(!v.top&&v.inView(root,20)){
   const r=trunkBudget(v)/(2*v.a);
   const [,y]=root;
   if(!v.movingCamera){
     const first=v.ay>=0?-v.yaw:Math.PI-v.yaw;
     orbitLine(c,v,n,r*1.02,first,first+Math.PI,1.75,'#caffffcd');
     if(Math.abs(v.by)>.04){
       for(let j=0;j<3;j++)orbitLine(c,v,n,r*1.62,j*TAU/3+f,j*TAU/3+f+.88,1.35,'#a5fffeab');
       for(let j=0;j<2;j++)orbitLine(c,v,n,r*2.56,j*Math.PI-f,j*Math.PI-f+1.65,.95,'#80dbe490');
     }
   }
   const title='黑 '+n+' · '+cell(v.s.q.at(-1));
   const yy=y+Math.sign(v.ay||1)*Math.min(37,18+Math.abs(v.by)*v.a*r);
   if(y>5&&y<v.h-4)tab(c,clamp(root[0],48,v.w-53),clamp(yy,14,v.h-14),title,'#b6fff9');
 }
 const m=v.comb.marker;
 if(m&&v.top){
   const b=game.distribution(v.s).bs[m.w];
   const pt=worldPoint(v,...coord(m.w),n),black=worldPoint(v,...coord(b),n);
   const r=STONE*v.a*.5;
   circle(c,pt,r,1.7,'#ffe891');
   circle(c,pt,r+2,.8,'#ffe891a8');
   c.setLineDash([3,3]);circle(c,black,r,.98,'#95fff2');c.setLineDash([]);
   // Leave the board, its coordinates and the centre stone unobscured.
   // This view already shows the full disk in the actual board plane.
   const label=planLabel(c,v,m,b,n);
   tab(c,label.x,22,label.text,'#ffedb9');
 }else if(m)waistDetail(c,v,m,time);
 c.restore();
}

function planLabel(c,v,m,b,n){
 const reserved=n>1?(v.w<400?84:152):0;
 const x=v.w>590?v.w*.5:(v.w-reserved)*.5;
 const room=2*Math.min(x,v.w-reserved-x)-30;
 const w=cell(m.w),black=cell(b),share=shareLabel(m);
 const pair='白 '+w+' → 黑 '+black,short=w+'→'+black;
 const end=v.directory.w===m.w&&v.directory.tipEnd;
 const tip=end?' · 此线 '+end+' 手':'';
 const choices=[pair+tip+'   ·   截面 '+share,pair+tip+' · '+share,
   short+tip+' · '+share,pair+tip,short+tip];
 c.font='500 12px -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif';
 return {x,text:choices.find(s=>c.measureText(s).width<=room)||short+tip};
}
function shareLabel(m){
 const pct=m.count/m.total*100;
 return pct<.001?pct.toExponential(1)+'%':(Math.round(pct*10000)/10000).toLocaleString('zh-CN',{maximumFractionDigits:pct<1?4:2})+'%';
}
// A local section at the next white ply. The incoming and outgoing
// diameters are shown in socket units (one full stone each), so the
// small change is measurable even at the full-tree camera distance.
function waistDetail(c,v,m,time){
 if(v.w<310||v.h<246||v.movingCamera)return;
 const small=v.w<490;
 const w=small?140:184,h=small?126:154;
 const left=m.x<v.w*.5?v.w-w-11:(small?7:44);
 const top=clamp(m.y-1.04*h,52,v.h-h-(v.directory.pin&&small?68:14));
 const x=left+w*.29,cy=top+h*.51,r=w*.168,d=h*.27;
 const right=left+w*.74;
 const fraction=shareLabel(m);
 const label='白 '+m.k+' · '+cell(m.w);
 c.save();
 c.lineCap='round';
 if(!v.top&&v.inView([m.x,m.y],2)){
   const join=left>m.x?left:left+w;
   c.setLineDash([3,5]);
   stroke(c,[[m.x,m.y],[mix(join,m.x,.24),cy],[join,cy]],.85,'#a4fbf187');
   c.setLineDash([]);
   circle(c,[m.x,m.y],5,1.1,'#ffeaad');
 }
 const glass=c.createLinearGradient(left,top,left+w,top+h);
 glass.addColorStop(0,'#19344aec');glass.addColorStop(.46,'#081a30f5');glass.addColorStop(1,'#0f1d37f8');
 c.beginPath();c.roundRect(left,top,w,h,16);c.fillStyle=glass;c.fill();
 c.lineWidth=.85;c.strokeStyle='#97ecf96b';c.stroke();
 type3(c,[x,top+16],label,small?10:12,'#f0fcff',630);
 type3(c,[right,top+16],fraction,small?10:12,'#96ffed',620);
 const wireRadius=m.ratio*r;
 c.setLineDash([2,3]);
 stroke(c,[[x-r-3,cy],[x+r+3,cy]],.85,'#eafaff84');
 circle(c,[right,cy],r,.9,'#aaeaff71');
 c.setLineDash([]);
 const phase=motion?time*.00056:0;
 const bg=c.createRadialGradient(right,cy,0,right,cy,Math.max(1,wireRadius));
 bg.addColorStop(0,'#92e1ff47');bg.addColorStop(1,'#53ede718');
 disk(c,[right,cy],Math.max(.05,wireRadius),bg);
 const row=m.row;
 if(!row.detail)row.detail=samplesFor(row,107).list.slice().sort((a,b)=>a.z-b.z);
 for(const a of row.detail){
   const t=a.x*r,q=t*m.ratio;
   const tone=endHue(a.end);
   const tag=(phase+a.tag)%1;
   const alpha=(.38+.26*a.z+.20*Math.pow(1-Math.abs(2*tag-1),5))*a.opacity;
   const ray=hs(tone,95,71,Math.max(.12,alpha));
   const px=x+t,slot=x+q;
   c.beginPath();c.moveTo(px,cy+d);
   c.bezierCurveTo(px,cy+.57*d,slot,cy+.38*d,slot,cy);
   c.bezierCurveTo(slot,cy-.38*d,px,cy-.57*d,px,cy-d);
   c.lineWidth=row.count===1?Math.max(.7,1.7*m.ratio):.8;c.strokeStyle=ray;c.stroke();
   if(wireRadius>1){
     c.fillStyle=hs(tone,96,72,.79);
     c.fillRect(right+q-.48,cy+a.z*wireRadius-.48,1.05,1.05);
   }
 }
 circle(c,[right,cy],wireRadius,.96,'#b6fffae0');
 type3(c,[x,top+h-14],(m.k-1)+' → '+m.k+' → '+(m.k+1),small?9:10.5,'#accaeb');
 type3(c,[right,top+h-14],'截面积占比',small?9:10.5,'#accaeb');
 c.restore();
}
