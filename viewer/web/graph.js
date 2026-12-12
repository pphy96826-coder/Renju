// The unbundled graph. Rows are allocated to real physical replies, never
// sampled moves. Closed subtrees retain their exact move count and can be
// expanded independently. Layout stores coordinates, not 49,728 full boards.
const STEP=292,ROW=49;
class ExactGraph extends Camera {
 constructor(){
   super('graph','liveZoom');this.ctx=this.el.querySelector('canvas').getContext('2d');
   this.expanded=new Set();this.home=game.root;
   this.back=document.createElement('button');this.back.className='pathChip';this.back.hidden=true;
   this.back.innerHTML=icon('undo')+'上一级';this.el.append(this.back);
   this.back.onpointerdown=e=>e.stopPropagation();
   this.back.onclick=()=>{
     if(!this.home.parent)return;
     this.expanded.add(positionKey(this.home));this.home=this.home.parent;this.layout();this.cy=this.head.y;
   };
   this.unit=1;this.z=1;this.low=.015;this.high=8;
   this.lines=[];this.cx=260;this.cy=0;this.resize();this.locate();
 }
 floor(){return this.z<=this.low+.0001}
 zoomText(){return this.z<.01?(this.z*100).toFixed(2)+'%':pctText(this.z)}
 afterResize(){if(this.delayed)this.locate()}
 normalize(){
   const padding=Math.min(this.w/this.z*.35,350);
   this.cx=clamp(this.cx,10,this.far+padding);
   this.cy=clamp(this.cy,this.minY,this.maxY);
 }
 hit(x,y){
   let best=null,min=Number.POSITIVE_INFINITY;
   for(const p of this.hits){
     const dx=Math.abs(p.x-x),dy=Math.abs(p.y-y);
     if(dx<=p.w&&dy<=p.h&&dx*dx+dy*dy<min){best=p;min=dx*dx+dy*dy}
   }
   if(!best)return;
   return {...best,s:best.reply===undefined?best.s:childOf(best.s,best.reply).s,from:this};
 }
 layout(){
   const arr=this.lines=[];this.back.hidden=!this.home.parent;
   let far=0,focus=null,first=null;
   // Pack contours column by column. Opening one branch must not force
   // its unexpanded siblings hundreds of rows below the viewport.
   const visit=(s,x,budget)=>{
     const d=game.distribution(s),f=shares(s),key=positionKey(s),rows=[];
     const e={s,rows,x,y:0,d,budget,key};arr.push(e);
     far=Math.max(far,x+STEP+87);
     const lo=[],hi=[];
     let target=null;
     for(const w of d.ordered){
       const k=key?key+'.'+w:String(w),term=d.ds[w]===s.q.length+2;
       const r={w,k,term,y:0,width:budget*f[w]};
       if(!term&&this.expanded.has(k))r.child=visit(childOf(s,w).s,x+STEP,r.width);
       const lower=r.child?.lo||[0],upper=r.child?.hi||[0];
       let off=0;
       for(let j=0;j<Math.min(lower.length,hi.length);j++)off=Math.max(off,hi[j]+ROW-lower[j]);
       for(let j=0;j<lower.length;j++){
         lo[j]=Math.min(lo[j]??Infinity,off+lower[j]);
         hi[j]=Math.max(hi[j]??-Infinity,off+upper[j]);
       }
       r.y=off;rows.push(r);
       if(s.q.length<state.q.length&&includesPath(s,state)&&state.q[s.q.length]===w)target=r;
       if(s.q.length+2===state.q.length&&target===r)focus=r;
     }
     const mid=(target||rows.find(r=>r.child)||rows[Math.min(3,rows.length-1)])?.y||0;
     for(const r of rows)r.y-=mid;
     e.lo=[0,...lo.map(y=>y-mid)];e.hi=[0,...hi.map(y=>y-mid)];
     if(eq(s,state))first=e;
     return e;
   };
   const place=(e,y)=>{
     e.y=y;
     for(const r of e.rows){
       r.y+=y;
       if(r.child)place(r.child,r.y);
     }
   };
   this.head=visit(this.home,0,240);place(this.head,0);
   this.far=far;this.focusY=focus?.y??first?.y??this.head.y;
   this.minY=Math.min(...this.head.lo);this.maxY=Math.max(...this.head.hi);
   this.low=Math.min(.13,(this.w||600)/(far+100),(this.h||470)/(this.maxY-this.minY+72));
   invalidate(this);
 }
 expand(hit){
   const key=positionKey(hit.s);
   const closed=this.expanded.has(key);
   if(closed)this.expanded.delete(key);else this.expanded.add(key);
   this.layout();
   const where=this.lines.find(e=>eq(e.s,hit.s.parent)),row=where?.rows.find(r=>r.k===key);
   if(row)this.cy=row.y-(hit.y-this.h*.5)/this.z;
   if(!closed&&hit.x>this.w-212)this.cx+=Math.min(STEP,(hit.x-this.w*.29)/this.z);
   this.normalize();this.drop();invalidate(this);
 }
 locate(){
   this.drop();
   this.delayed=!this.w;
   this.home=state.parent||game.root;
   this.expanded=new Set();
   if(!state.term&&state.parent)this.expanded.add(positionKey(state));
   if(!state.parent)this.expanded.add('97');
   this.layout();
   this.z=clamp(this.w/724,.44,1.24);
   this.cx=state.term?STEP/2:STEP+9;
   this.cy=this.focusY+(this.minY>=this.focusY?Math.min(ROW*4,this.h*.29/this.z):0);
   invalidate(this);
 }
 fit(){
   this.drop();this.home=game.root;this.expanded=new Set(state.ws.map((_,i)=>state.ws.slice(0,i+1).join('.')));
   this.layout();
   this.z=this.low;this.cx=this.far*.5;this.cy=(this.minY+this.maxY)*.5;invalidate(this);
 }
 draw(t){
   const {ctx:c,w,h,px,home,z}=this,sec=motion?t*.001:0;
   this.hits.length=0;
   c.setTransform(px,0,0,px,0,0);c.clearRect(0,0,w,h);
   c.lineCap='round';c.lineJoin='round';c.textAlign='center';c.textBaseline='middle';
   const X=x=>w/2+(x-this.cx)*z,Y=y=>h/2+(y-this.cy)*z;
   const focus=this.focus,vs=[],buttons=[],dots=[];
   let top=home,count=0;
   const edge=(a,b,k,hue,bright)=>{
     const [x,y]=a,[tx,ty]=b;
     c.beginPath();c.moveTo(x,y);
     c.bezierCurveTo(mix(x,tx,.46),y,mix(x,tx,.49),ty,tx,ty);
     // A translucent guide is independent of the conserved central ribbon.
     c.lineWidth=bright?5:1.2;c.strokeStyle=bright?'#ffe1a840':hs(hue,76,67,z<.1?.07:.17);c.stroke();
     c.lineWidth=k*z;c.strokeStyle=bright?'#ffdc8d':hs(hue,89,74,.8);c.stroke();
     if(bright){
       const u=sec*.52%1,v=1-u;
       const p=[v**3*x+3*v*v*u*mix(x,tx,.46)+3*v*u*u*mix(x,tx,.49)+u**3*tx,y+(ty-y)*u*u*(3-2*u)];
       dots.push(p);
     }
   };
   const node=(x,y,s,reply,cut,label,sub,active,hue,fraction)=>{
     if(x< -80||x>w+80||y< -26||y>h+26)return;
     const scale=clamp(z,.59,1.8),wd=42*scale,ht=17.5*scale;
     const hovered=focus&&!focus.expand&&!!focus.cut===cut&&(reply===undefined?eq(focus.s,s):focus.s.parent&&eq(focus.s.parent,s)&&focus.s.ws.at(-1)===reply);
     const hot=active||hovered;
     this.hits.push({s,reply,cut,x,y,w:z<.44?6:wd,h:z<.44?6:ht});
     if(z<.44){
       const l=clamp(26*z,2,11);stroke(c,[[x-l,y],[x+l,y]],hot?2.5:clamp(8*z,.64,3.5),hot?'#ffe091':hs(hue,89,76,.94));return;
     }
     c.save();c.translate(x,y);c.scale(scale,scale);
     const glow=active?'#ffe19f':hovered?'#c2ffff':hs(hue,85,76,.55);
     if(hot)radiance(c,[0,0],52,active?44:182,.5);
     c.beginPath();c.roundRect(-42,-17.5,84,35,11);
     const grad=c.createLinearGradient(-29,-20,27,23);
     grad.addColorStop(0,active?'#544533':cut?'#d5eaf4':'#1e3853');
     grad.addColorStop(1,active?'#312a31':cut?'#8cbbd9':'#0c1c32');
     c.fillStyle=grad;c.fill();c.lineWidth=hot?1.65:1;c.strokeStyle=glow;c.stroke();
     const ink=active?'#ffecbf':cut?'#0d2337':'#e4f7ff';
     c.fillStyle=ink;c.font='600 13px -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif';
     c.fillText(label,0,-5.3);
     c.fillStyle=active?'#ffd489':cut?'#244760':'#94c9de';c.font='10.2px -apple-system,sans-serif';
     c.fillText(sub,0,8);c.restore();
   };
   vs.push([X(0),Y(this.head.y),home,undefined,false,'黑 '+cell(home.q.at(-1)),(225-home.q.length)+' 白应',!half&&eq(home,state),192]);
   for(const e of this.lines){
     const x=X(e.x),wx=X(e.x+145),bx=X(e.x+STEP),y0=Y(e.y);
     if(bx< -90||x>w+90)continue;
     if(x<=w*.5)top=e.s;
     for(const r of e.rows){
       const y=Y(r.y);
       const white=r.w,black=e.d.bs[white],d=e.d.ds[white];
       const path=e.s.q.length<state.q.length&&includesPath(e.s,state)&&state.q[e.s.q.length]===white;
       const target=path&&state.q.length===e.s.q.length+2;
       const peek=focus?.s.parent&&eq(focus.s.parent,e.s)&&focus.s.ws.at(-1)===white;
       const bright=path||peek||hoverBoard===white&&eq(state,e.s);
       if((y< -32||y>h+32)&&!bright)continue;
       const hue=endHue(e.d.ds[white]);
       if(wx>0&&x<w)edge([x,y0],[wx,y],r.width,hue,bright);
       if(y< -32||y>h+32)continue;
       count++;
       edge([wx,y],[bx,y],r.width,hue,bright&&(!half||!target));
       vs.push([wx,y,e.s,white,true,'白 '+cell(white),'最长 '+d+' 手',target&&half,hue]);
       vs.push([bx,y,e.s,white,false,'黑 '+cell(black),r.term?'成五':(223-e.s.q.length)+' 白应',target&&!half,hue]);
       if(!r.term&&z>=.44&&bx>-66&&bx<w){
         buttons.push({s:e.s,reply:white,x:bx+56*clamp(z,.59,1.8),y,w:12,h:13,expand:true,open:!!r.child});
       }
     }
   }
   for(const p of dots)flare(c,p,5,44);
   for(const row of vs)node(...row);
   for(const p of buttons){
     disk(c,[p.x,p.y],9,'#14324b');c.lineWidth=1;c.strokeStyle='#85cde3';c.stroke();
     c.strokeStyle='#c1f1fd';c.lineWidth=1.3;
     stroke(c,[[p.x-4,p.y],[p.x+4,p.y]],1.25,'#dcffff');
     if(!p.open)stroke(c,[[p.x,p.y-4],[p.x,p.y+4]],1.25,'#dcffff');
     this.hits.unshift(p);
   }
   if(!count&&z>.25)tab(c,w/2,h/2,'拖动查看相邻分支，或点击定位','#b8eefe');
   $('treePos').textContent='黑 '+top.q.length+' · '+cell(top.q.at(-1));
   $('branchInfo').textContent=(225-top.q.length)+' 个白应 · 已展开 '+this.lines.length+' 处';
 }
}
