const pi2=Math.PI/2;
const coord=w=>[w%15-7,Math.floor(w/15)-7];
const circle=(c,p,r,w,color)=>{c.beginPath();c.arc(p[0],p[1],r,0,TAU);c.strokeStyle=color;c.lineWidth=w;c.stroke()};
function type3(c,p,text,size,color,weight=500){
 c.font=weight+' '+size+'px -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif';
 c.textAlign='center';c.textBaseline='middle';c.fillStyle=color;c.fillText(text,p[0],p[1]);
}
function displayLegend(s){
 const tag=$('strandKey');
 if(tag.childElementCount)return;
 const items=[];
 for(let end=9;end<=35;end+=2){
   const it=document.createElement('button'),bar=document.createElement('i');
   it.dataset.end=end;
   const mark=value=>{
     if(!volume?.comb)return;
     volume.comb.endMark=value;invalidate(volume);
   };
   it.onpointerenter=e=>{if(e.pointerType!=='touch')mark(end)};
   it.onpointerleave=()=>mark(0);
   it.onfocus=()=>{if(it.matches(':focus-visible'))mark(end)};
   it.onblur=()=>mark(0);
   it.onclick=()=>{
     if(!volume?.comb.side())return;
     const c=volume.comb;
     c.remembered=c.remembered===end?0:end;
     for(const el of tag.children)btnState(el,+el.dataset.end===c.remembered);
     mark(0);
   };
   it.style.setProperty('--tone',hs(endHue(end),92,69));
   it.append(bar);it.title='第 '+end+' 手成五';
   it.setAttribute('aria-label',it.title);
   items.push(it);
 }
 tag.replaceChildren(...items);
}
// All three controls are camera poses over one fixed set of 3D fibres.
// The small yaw in side view separates otherwise coincident columns.
const presets3={overhead:[0,0],oblique:[-.556,1.34],sideways:[Math.atan(1/15),pi2]};
const fineNum=new Intl.NumberFormat('zh-CN');
const ease3=a=>{a=clamp(a,0,1);return a*a*(3-2*a)};
const arraySum=a=>a.reduce((x,y)=>x+y,0);
class DepthView extends Camera{
 constructor(){
   super('volume','liveZoom');
   this.base=this.el.querySelector('.structure').getContext('2d');
   this.light=this.el.querySelector('.glints').getContext('2d');
   this.z=1;this.cx=this.cy=0;this.unit=1;this.low=.45;this.high=96;
   this.centerPly=18;this.vZoom=1;this.lens=null;this.row=-1;this.plane=0;this.pose='oblique';
   [this.yaw,this.tilt]=presets3.oblique;
   this.dragPan=false;this.nodes=[];this.mark='';this.s=game.root;
   this.frames=[];this.savedCameras=new Map();
   for(let r=0;r<15;r++)$('rowCut').add(new Option('第 '+(15-r)+' 行',String(r)));
   $('rowCut').onchange=()=>{this.row=+$('rowCut').value;this.refresh()};
   for(const p of Object.keys(presets3))$(p).onclick=()=>this.orient(p);
   $('dragMode').onclick=()=>{
     this.dragPan=!this.dragPan;btnState($('dragMode'),this.dragPan);
     $('dragMode').lastChild.textContent=this.dragPan?'平移':'旋转';
   };
   for(const button of [$('upLayer'),$('resumeHere')]){
     for(const e of ['pointerdown','pointermove'])button.addEventListener(e,evt=>evt.stopPropagation());
   }
   $('resumeHere').onclick=()=>{this.locate();this.el.focus({preventScroll:true})};
   $('upLayer').onclick=()=>{if(this.s.parent)this.show(this.s.parent,true)};
   this.el.addEventListener('wheel',e=>{
     this.busy=true;clearTimeout(this.busyTimer);
     this.busyTimer=setTimeout(()=>{this.busy=false;invalidate(this)},94);
     if(!e.altKey)return;
     e.preventDefault();e.stopImmediatePropagation();
     const y=e.clientY-this.el.getBoundingClientRect().top-this.h/2;
     const z=this.vZoom;this.vZoom=clamp(z*Math.exp(-e.deltaY*.004),.52,9);
     this.cy+=(y/(this.scale()*this.depthXY)+this.cy)*(this.vZoom/z-1);
     this.drop();invalidate(this);
   },{passive:false,capture:true});
   this.directory=new PlyDirectory(this);this.comb=new Comb(this);this.renderer=new FilamentRenderer(this);
   this.el.addEventListener('contextmenu',e=>{if(this.directory.enabled())e.preventDefault()});
   this.resize();this.refresh();
   this.scaleWatch=new ResizeObserver(()=>{this.measure();this.mark='';invalidate(this)});
   this.scaleWatch.observe($('board'));
   this.measure();
   $('sameScale').onclick=()=>{
     this.drop();this.camera();
     this.cx=this.cy=0;this.vZoom=1;this.centerPly=this.homePly();
     this.z=this.stone/STONE/this.unit;
     this.mark='';invalidate(this);
   };
 }
 floor(){return this.z<=this.low+.001}
 measure(){
   // Both quantities are CSS pixels. DPR only affects the raster grid.
   const ink=grid[112]?.firstElementChild;
   const measured=ink?.getBoundingClientRect().width;
   this.stone=measured||$('board').clientWidth/16*STONE;
 }
 homePly(s=this.s){return (s.q.length+s.finish)*.5}
 focusDepth(){
   this.centerPly=this.homePly();this.vZoom=1;
 }

 fit(){this.show(game.root)}
 locate(){
   const s=state.term||half?state.parent:state;
   this.show(s);
 }
 remember(){
   if(!this.s||!this.directory.enabled())return;
   const key=positionKey(this.s);
   const {yaw,tilt,cx,cy,z,centerPly,vZoom,pose,row}=this;
   this.savedCameras.delete(key);
   if(this.savedCameras.size>=42)this.savedCameras.delete(this.savedCameras.keys().next().value);
   this.savedCameras.set(key,{yaw,tilt,cx,cy,z,centerPly,vZoom,pose,row});
 }
 show(s,recall=false){
   const target=s.term?s.parent:s;
   const prior=this.s;
   const join=motion&&!recall&&this.directory.enabled()&&target.parent&&eq(target.parent,prior)
      &&this.showing&&this.z<=3&&this.w>0;
   const before=join?{cx:this.cx,cy:this.cy,z:this.z,centerPly:this.centerPly,rise:this.rise,unit:this.unit}:null;
   if(this.s&&!eq(this.s,target))this.remember();
   const stored=recall&&this.directory.enabled()&&this.savedCameras.get(positionKey(target));
   this.directory.close();this.drop();this.s=target;
   this.focusDepth();this.z=1;
   this.cx=this.cy=0;this.plane=0;this.row=-1;this.lens=null;
   if(stored){Object.assign(this,stored);this.directory.setMode()}
   if(join){
     const plan=filamentPlan(prior),w=target.ws.at(-1);
     carve(plan);
     const row=plan.byW.get(w);
     this.tween={type:'join',ts:performance.now(),ms:485,plan,row,before,
       local:CHILD_SCALE,progress:0};
   }
   this.refresh();
 }
 sync(){
   this.directory?.close();
   if(spatial&&!half&&state!==this.s&&!state.term)this.show(state,includesPath(state,this.s));
   else if(this.top&&!half&&!state.term&&state.q.length!==this.s.q.length&&this.z<1.3)this.show(state);
   else if((half||state.term)&&state.parent&&!eq(state.parent,this.s))this.show(state.parent,true);
   else if(this.s.parent&&!includesPath(this.s,state))this.fit();
   // A board move changes only the active path. Camera, expanded
   // neighbours and world coordinates are independent of board history.
   this.refresh();
 }
 zoomText(){return (this.s.parent&&this.w>=480?'层'+this.s.q.length+' · ':'')+pctText(this.z)}
 refresh(){
   this.mark='';this.focus=null;
   $('rowCut').value=String(this.row);
   for(const p of Object.keys(presets3))btnState($(p),this.pose===p||this.pose==='free'&&p==='oblique');
   const browsing=!eq(this.s,state.term||half?state.parent:state);
   $('resumeHere').hidden=!browsing;
   if(browsing)$('resumeHere').lastElementChild.textContent=state.term?'回到终局':half?'回到当前手':'回到本局选点';
   $('upLayer').hidden=!this.s.parent;
   if(this.s.parent){
     $('upLayer').innerHTML=icon('undo')+'上一级<span> · '+(this.s.q.length-2)+' 手</span>';
     $('upLayer').title='回看第 '+(this.s.q.length-2)+' 手，保留当前棋序';
   }
   invalidate(this);
 }
 orient(pose){
   this.drop();this.pose=pose;this.directory.setMode();
   const [a,b]=presets3[pose];
   const delta=Math.atan2(Math.sin(a-this.yaw),Math.cos(a-this.yaw));
   const deltaPitch=Math.atan2(Math.sin(b-this.tilt),Math.cos(b-this.tilt));
   if(motion)this.tween={type:'view',x:a-delta,y:b-deltaPitch,a,b,l:this.cx,t:this.cy,z:this.z,ts:performance.now(),ms:460};
   else{this.yaw=a;this.tilt=b;this.cx=this.cy=0;this.z=1}
   this.focusDepth();this.lens=null;this.refresh();
 }
 interpolate(t){
   const m=this.tween,k=clamp((t-m.ts)/m.ms,0,1),f=ease3(k);
   if(m.type==='join'){
     m.progress=f;
     m.local=mix(CHILD_SCALE,1,f);
     if(k===1)this.tween=null;
     this.dirty=true;return;
   }
     this.yaw=mix(m.x,m.a,f);this.tilt=mix(m.y,m.b,f);
     this.z=mix(m.z,1,f);this.cx=m.l*(1-f);this.cy=m.t*(1-f);
   if(k===1)this.tween=null;
   this.dirty=true;
 }
 rotate(dx,dy){
   this.tween=null;
   this.yaw=(this.yaw+dx*.008)%TAU;
   this.tilt=(this.tilt-dy*.007)%TAU;
   if(this.directory.ply&&!this.directory.pin)this.directory.close();
   if(this.pose!=='free'){
     this.pose='free';this.directory.setMode();
     for(const p of Object.keys(presets3))btnState($(p),p==='oblique');
   }
   invalidate(this);
 }
 camera(){
   this.ax=Math.sin(this.yaw);this.bx=Math.cos(this.yaw);
   this.ay=Math.sin(this.tilt);this.by=Math.cos(this.tilt);
   {
     // The model has three physical axes. Every orbit rotates both the
     // board planes and the fibres about the active subtree. Pan is in
     // screen coordinates and the zoom factor is uniform in all axes.
     this.top=Math.abs(this.ay)<.012&&this.by>0;this.side=this.pose==='sideways';this.depthXY=1;
     const room=this.w-(this.w<470?70:102);
     const plan=filamentPlan(this.s);carve(plan);
     const pitch=Math.max(1,Math.min(room/24.95,(this.h-45)/24));
     const aerial=ease3((this.by-.60)/.4);
     // Reserve the axis labels and a fixed confirmation strip even
     // before a move is pinned. A click never shifts its own target.
     const square=Math.max(1,Math.min((this.w-45)/16.45,(this.h-108)/16.2));
     this.unit=plan.final?this.stone/STONE:mix(pitch,square,aerial);
     this.a=this.scale();this.hx=this.w*.5+7;this.hy=this.h*.5-16*aerial;
     const span=Math.max(2,(this.h-62-this.unit*4.32)/(this.s.finish-this.s.q.length));
     this.rise=span*this.vZoom/this.unit;
     if(this.tween?.type==='join'){
       const {before:b,progress:t}=this.tween;
       // Interpolate an actual 3D camera, including its previous pan.
       const a=b.z*b.unit,z=mix(a,this.a,t);
       const origin=mix(b.centerPly,this.centerPly,t);
       const r=mix(b.rise*a,this.rise*this.a,t)/z;
       this.hx-=b.cx*a*(1-t);
       this.hy-=(b.cy*a)*(1-t)+(this.centerPly-origin)*r*z*this.ay;
       this.rise=r;this.a=z;
     }
     this.step=this.ay*this.a*this.rise;
     return;
   }
 }
 normalize(){
   this.camera();
   this.cx=clamp(this.cx,-25,25);this.cy=clamp(this.cy,-42,42);
 }
 project(x,y,ply){
   return [this.hx+this.a*(x-this.cx),this.hy+this.a*this.depthXY*(y-this.cy)+(this.centerPly-ply)*this.step];
 }
 anchor(){return [this.hx,this.hy]}
 zoom(x,y,k){
   this.camera();
   if(this.directory.ply&&!this.directory.pin)this.directory.close();
   const prev=this.scale();
   this.z=clamp(this.z*k,this.low,this.high);
   const shift=1/prev-1/this.scale();
   this.cx+=(x-this.hx)*shift;
   this.cy+=(y-this.hy)*shift;
   this.normalize();invalidate(this);
 }
 pan(dx,dy){
   this.lens=null;
   if(this.directory.ply&&!this.directory.pin)this.directory.close();
   super.pan(dx,dy/this.depthXY);
 }
 hit(x,y){
   const bin=this.comb.ray(x,y)?.bin;
   if(!bin)return;
   return {from:this,parent:this.s,w:bin.w,ply:this.s.q.length+2,s:childOf(this.s,bin.w).s};
 }
 grid(c){
   const {w,h,top,side,step,a}=this;
   const at=(u,v,z)=>this.project(u,v,z);
   if(top){
     if(this.pose==='overhead'){
       for(let i=-7;i<=7;i++){
         type3(c,at(i,7.97,1),String.fromCharCode(72+i),12,'#d2ecff');
         type3(c,at(-8.0,i,1),8-i,12,'#add5f0');
       }
     }
     return;
   }
   const x0=w<440?25:36;
   if(Math.abs(this.ay)>.2){
     c.save();
     const bl=at(0,0,1)[1],hh=at(0,0,35)[1];
     c.globalAlpha=.85*clamp((Math.abs(this.ay)-.14)*2,0,1);
     stroke(c,[[x0,bl],[x0,hh]],.85,'#80c1df61');
     for(let k=1;k<=35;k++){
       const y=at(0,0,k)[1],tag=k===this.plane;
       if(y<4||y>h-3||k>this.s.finish)continue;
       const coloured=k%2&&k>=9;
       const bold=tag||k===this.s.q.length||k===this.s.finish||k===1||k===35||(k%4===1&&k<33)||coloured&&Math.abs(step)>6.4;
       const r=tag?7:bold?4:2.1;
       const tone=tag?'#ffe6a1':coloured?hs(endHue(k),95,75):k%2?'#70dbedbb':'#d9f1ff88';
       stroke(c,[[x0-r,y],[x0+r,y]],tag?1.8:.99,tone);
       if(bold&&(tag||k===1||k===35||Math.abs(step)>=5&&(!this.plane||Math.abs(k-this.plane)*step>10))){
         type3(c,[x0-13,y],k,tag?12:10.5,tag?'#ffe89c':coloured?tone:'#acd5eb',tag?750:500);
       }
       if(tag||bold&&Math.abs(step)>5){
         if(!tag)c.setLineDash([2,5]);
         stroke(c,[[x0+7,y],[w-12,y]],tag?1:.72,tag?'#ffd78591':'#a0dcf423');
         c.setLineDash([]);
       }
     }
     c.restore();
   }
 }
 inView(p,r=16){return p[0]>=-r&&p[0]<=this.w+r&&p[1]>=-r&&p[1]<=this.h+r}
 rebuild(){
   const {w,h,base:c,px}=this;
   this.camera();this.pulses=[];this.hits=[];this.frames=[];
   this.threads=[];this.stem=[];this.slabs=null;this.hitKey=null;
   c.setTransform(px,0,0,px,0,0);c.clearRect(0,0,w,h);
   c.globalAlpha=1;c.lineJoin='round';c.lineCap='butt';
   const bg=this.comb.sky;
   bg.setTransform(px,0,0,px,0,0);bg.clearRect(0,0,w,h);
   rackBack(this,bg);this.grid(bg);
   this.layout=this.comb.background();
   this.nodes=this.layout.rows;
   if(this.directory.enabled()){
     const mm=Math.abs(this.a*STONE-this.stone)<.04;
     btnState($('sameScale'),mm);
     $('sameScale').title='棋盘棋子直径 '+this.stone.toFixed(1)+' 像素，当前完整棋位直径 '+(this.a*STONE).toFixed(1)+' 像素';
   }
   $('sameScale').hidden=!this.directory.enabled()||this.side;
   this.visibleByCell=new Map(this.nodes.map(o=>[o.w,o]));
   const n=this.s.q.length,d=game.distribution(this.s);
   const name=openingName(this.s)?.[0];
   $('treePos').textContent=this.s.parent?(name||'第 '+n+' 手')+' · '+movePair(this.s):'黑 1 · H8';
   $('branchInfo').textContent=this.row<0?d.xs.length+' 个白应':
      d.xs.filter(w=>Math.floor(w/15)===this.row).length+' / '+d.xs.length+' 个白应';
   $('heightKey').textContent=!$('resumeHere').hidden?'回看中 · 定位后继续':matchMedia('(pointer:coarse)').matches?'轻点预览 · 再点进入':'单击预览 · 双击进入';
   displayLegend(this.s);
 }
 draw(time){
   const {w,h,px,s,light:c}=this;
   if(!this.renderer.disabled&&!this.renderer.active)this.renderer.setup();
   this.movingCamera=!!(this.tween||this.anim||this.drag||this.busy);
   const stamp=[s.ws.join('.'),this.tween?.progress,this.row,this.plane,this.tilt,this.yaw,this.z,this.centerPly,this.vZoom,this.cx,this.cy,w,h,px,numbers,remaining,this.movingCamera].join('|');
   if(this.mark!==stamp){this.rebuild();this.mark=stamp}
   c.setTransform(px,0,0,px,0,0);c.clearRect(0,0,w,h);c.lineCap='butt';c.lineJoin='round';
   this.comb.draw(time);
   rackFront(this,c,time);this.comb.caption(c);
 }
}
