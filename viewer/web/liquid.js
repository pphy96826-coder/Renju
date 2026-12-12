// One immutable interval for each group of ordered physical histories.
// First partition by the next white coordinate, then by the actual last
// ply of the game. The interval width is an integer until projection.
const filamentPlans=new WeakMap();
function filamentPlan(s){
 const old=filamentPlans.get(s);
 if(old)return old;
 const n=s.q.length,total=terminalCount(boardShape(s)),rows=[],bands=[];
 const d=game.distribution(s),plan={s,n,total,rows,bands,byW:new Map()};
 filamentPlans.set(s,plan);
 if(s.term){bands.push({lo:0,hi:1,end:n});return plan}
 let index=0;
 for(const w of strandList(s)){
   const profile=replyShape(s,w),hist=profile[0],count=d.counts[w],start=index;
   const group={w,start,count,end:d.ds[w],profile,bands:[]};
   const forward=ringOrder(w)<0;
   for(let i=0;i<hist.length;i++){
     const j=forward?i:hist.length-1-i;
     if(!hist[j])continue;
     const bin={lo:index,hi:index+hist[j],end:n+2+2*j,w};
     bands.push(bin);group.bands.push(bin);index=bin.hi;
   }
   check(index-start===count,'白应线束根数不守恒');
   rows.push(group);plan.byW.set(w,group);
 }
 check(index===total,'分束时遗漏了棋序');
 return plan;
}
function originTitle(s){
 const op=s.q.length===3?openingName(s)?.[0]:'';
 return op?op+' · 白 '+cell(s.ws[0]):s.parent?'白 '+cell(s.ws.at(-1)):'全树';
}
// Orthographic projection of a single connected H8 tree. At a given
// magnification a physical history always has the same width. A bundle
// occupies one contiguous interval of that common trunk. Separating
// intervals changes their positions, never the count or the budget.
function worldPoint(v,x,z,k){
 const u=v.bx*x-v.ax*z,t=v.ax*x+v.bx*z;
 const dy=(k-v.centerPly)*v.rise;
 return [v.hx+v.a*(u-v.cx),v.hy+v.a*(v.by*t-v.ay*dy-v.cy),v.ay*t+v.by*dy];
}
// The palette is applied to physical lengths (black's exact last ply).
// Only subpixel samples mix colours. No "visible minimum width" is added.
const lightColour=[];
function filamentColour(k){
 if(lightColour[k])return lightColour[k];
 const angle=endHue(k)/30;
 const hsl=i=>{
   const t=(i+angle)%12;
   return .554-.433*Math.max(-1,Math.min(t-3,9-t,1));
 };
 return lightColour[k]=[hsl(0),hsl(8),hsl(4)];
}
function buildSections(row){
 // At any level the still-live intervals of a sorted group are adjacent.
 // Cache their coverage and first colour moment for subpixel projection.
 const sections=row.sections=[];
 for(let k=row.end;k>=1;k--){
   let lo=Infinity,hi=0,r=0,g=0,b=0;
   for(const band of row.bands)if(band.end>=k){
     const [a,x,y]=filamentColour(band.end),m=band.hi-band.lo;
     lo=Math.min(lo,band.lo);hi=Math.max(hi,band.hi);
     r+=a*m;g+=x*m;b+=y*m;
   }
   const n=hi-lo;
   sections[k]={n,dx:(lo+hi-row.count)/2-row.start,red:r/n,green:g/n,blue:b/n};
 }
}
class LightBuffer{
 begin(c){
   const W=c.canvas.width,H=c.canvas.height;
   if(W!==this.W||H!==this.H){
     this.W=W;this.H=H;
     this.image=c.createImageData(W,H);
     this.colour=new Uint32Array(this.image.data.buffer);
     this.values=new Float32Array(W*H*4);this.height=new Float32Array(W*H);
     this.used=new Uint32Array(W*H);this.length=0;
     this.x0=W;this.y0=H;this.x1=this.y1=0;
   }
   const {used,colour,values}=this;
   for(let i=0;i<this.length;i++){
     const index=used[i],j=index*4;
     values[j]=values[j+1]=values[j+2]=values[j+3]=0;colour[index]=0;this.height[index]=0;
   }
   this.length=0;
 }
 // Integrate the intersection of a sloping strip and the pixel rows
 // along its major axis. Its projected normal width is proportional to
 // the count even when it is much narrower than a single device pixel.
 segment(x0,y0,x1,y1,dx,width,r,g,b,k,dk){
   const {W,H,values,used}=this;
   x0+=dx;x1+=dx;
   if(Math.max(x0,x1)<-width||Math.min(x0,x1)>W+width||
      Math.max(y0,y1)<-width||Math.min(y0,y1)>H+width)return;
   const vertical=Math.abs(y1-y0)>=Math.abs(x1-x0);
   let u=vertical?y0:x0,v=vertical?x0:y0,z=vertical?y1:x1,w=vertical?x1:y1;
   if(z<u){k+=dk;dk=-dk;const tmp=u,q=v;u=z;v=w;z=tmp;w=q}
   if(z-u<.00001)return;
   const run=vertical?H:W,cross=vertical?W:H;
   const slope=(w-v)/(z-u),half=width*.5*Math.sqrt(1+slope*slope);
   const end=Math.min(run,Math.ceil(z)),start=Math.max(0,Math.floor(u));
   const increment=vertical?1:W;
   let count=this.length;
   for(let j=start;j<end;j++){
     const a=Math.max(u,j),d=Math.min(z,j+1),cap=d-a;
     const f=(a+d)*.5-u,p=v+f*slope,ply=k+dk*f/(z-u);
     const low=p-half,high=p+half;
     const i0=Math.max(0,Math.floor(low)),i1=Math.min(cross,Math.ceil(high));
     let q=vertical?j*W+i0:i0*W+j;
     for(let i=i0;i<i1;i++,q+=increment){
       const area=cap*(Math.min(high,i+1)-Math.max(low,i));
       if(area<=0)continue;
       const offset=q*4;
       if(!values[offset+3])used[count++]=q;
       values[offset]+=r*area;values[offset+1]+=g*area;
       values[offset+2]+=b*area;values[offset+3]+=area;this.height[q]+=ply*area;
     }
   }
   this.length=count;
 }
 paint(c,select,owner,glass=false){
   const {W,H,values,used,colour}=this;
   let x0=W,x1=0,y0=H,y1=0;
   let active;
   if(!owner.v.movingCamera&&owner.skip<0){
     active=owner.frame;
     if(!active||active.base.length<this.length){
       const n=Math.max(512,Math.ceil(this.length*1.28));
       active=owner.frame={base:new Uint32Array(n),points:new Uint32Array(n),heights:new Uint16Array(n),serial:0};
     }
     active.n=this.length;active.serial++;
   }
   for(let j=0;j<this.length;j++){
     const p=used[j],x=p%W,y=p/W|0,i=4*p,a=values[i+3];
     if(a<=0)continue;
     x0=Math.min(x0,x);x1=Math.max(x1,x);
     y0=Math.min(y0,y);y1=Math.max(y1,y);
     // A light-transmission curve for the glass, independent of the
     // geometric coverage stored in values. Tiny luminous lines remain
     // legible without inserting any extra geometry.
     const exposure=glass?0:select?22:8.5;
     const alpha=Math.min(1,(exposure+1)*a/(1+exposure*a));
     const sparkle=glass?0:Math.min(.35,Math.max(0,a-.42)*.21);
     const facet=glass?1.015:.89+.17*(x*0.61803398875%1);
     const t=255*facet/a;
     const r=Math.min(255,values[i]*t+sparkle*255);
     const g=Math.min(255,values[i+1]*t+sparkle*255);
     const b=Math.min(255,values[i+2]*t+sparkle*255);
     colour[p]=(r|0)|(g<<8)|(b<<16)|(Math.round(alpha*255)<<24);
     if(active){
       active.heights[j]=clamp(Math.round(32*(this.height[p]/a+(glass?this.phases[p]*.88:0))),0,36*32);
       active.points[j]=p;active.base[j]=colour[p];
     }
   }
   if(active)Object.assign(active,{x0,x1,y0,y1});
   c.setTransform(1,0,0,1,0,0);c.clearRect(0,0,W,H);
   if(x1>=x0&&y1>=y0)c.putImageData(this.image,0,0,x0,y0,x1-x0+1,y1-y0+1);
   if(active){
     const ratio=owner.v.px*(select?3.2:5.5);
     const w=Math.ceil(W/ratio),h=Math.ceil(H/ratio);
     if(!owner.halo||owner.halo.width!==w||owner.halo.height!==h)owner.halo=layer(w,h);
     const glint=owner.halo.getContext('2d');
     glint.clearRect(0,0,w,h);
     glint.imageSmoothingQuality='medium';
     glint.drawImage(c.canvas,0,0,w,h);
   }
 }
}
function sliceCurve(path,k,t){
 const a=path[k-1],b=path[k],p=path[Math.max(1,k-2)],q=path[Math.min(path.length-1,k+1)];
 const f=t*t,g=f*t;
 const u=1-2.5*f+1.5*g,v=.5*t+2*f-1.5*g,l=f-.5*t-.5*g,r=.5*(g-f);
 return [u*a[0]+v*b[0]+l*p[0]+r*q[0],u*a[1]+v*b[1]+l*p[1]+r*q[1]];
}
const pigment=new LightBuffer();
class TreeInk{
 constructor(){this.ends=new Float64Array(36);this.total=0;this.buffer=pigment}
 prepare(c,v,ys,plan,left,width,filter=-1,only=null,skip=-1){
   this.c=c;this.v=v;this.ys=ys;this.plan=plan;this.only=only;this.skip=skip;
   this.total=0;this.ends.fill(0);this.budget=trunkBudget(v,plan);this.paths=[];
   this.unit=this.budget/plan.total;
   for(const row of only?[only]:plan.rows){
     if(row.w===skip||filter>=0&&Math.floor(row.w/15)!==filter)continue;
     if(!row.sections)buildSections(row);
     this.total+=row.count;
     for(const band of row.bands)this.ends[band.end]+=band.hi-band.lo;
     const path=new Array(row.end+1);
     for(let k=1;k<=row.end;k++)path[k]=branchPosition(v,plan,row,k);
     this.paths.push({row,path});
   }
   return this;
 }
 render(amount=0){
   if(this.v.renderer.active)this.v.renderer.prepare(this,amount);
   if(!this.v.renderer.active)crystalScene(this,amount);
 }
}

// Store physical ply rather than screen height for each illuminated
// sample. Light therefore travels towards the tips even during a full
// orbit, at grazing incidence or when looking from underneath the board.
const wave=new Float32Array(36*32+1);
function lightSweep(c,source,v,time,strength=1){
 const img=c.canvas,W=img.width,H=img.height,frame=source.frame;
 c.setTransform(1,0,0,1,0,0);
 if(!motion||!frame||v.movingCamera){
   c.clearRect(0,0,W,H);c.drawImage(source.c.canvas,0,0);
 }else{
   const {n,points,base,heights,x0,y0,x1,y1}=frame;
   if(c._frame!==frame||c._stamp!==frame.serial||!c._result||
      c._result.width!==W||c._result.height!==H||c._previous!==source){
     if(!c._result||c._result.width!==W||c._result.height!==H){
       c._result=c.createImageData(W,H);
       c._packed=new Uint32Array(c._result.data.buffer);
     }else c._packed.fill(0);
     c.clearRect(0,0,W,H);
     c._frame=frame;c._stamp=frame.serial;c._previous=source;
   }
   const pixels=c._packed;
   const travel=time*.00042;
   for(let j=0;j<wave.length;j++){
     const t=(j/32-1)/9.24-travel;
     const h=t-Math.round(t);
     const tail=h<0?h*7.7:h*27;
     wave[j]=strength*(.052+.055*Math.sin(6.283*t+1.25)+.79/(1+tail*tail));
   }
   for(let i=0;i<n;i++){
     const value=base[i],a=value>>>24,r=value&255,g=(value>>>8)&255,b=(value>>>16)&255;
     const m=wave[heights[i]];
     pixels[points[i]]=(r+(255-r)*m|0)|((g+(255-g)*m)<<8)|((b+(255-b)*m)<<16)|
       (Math.min(255,a*(1+.72*m))<<24);
   }
   c.clearRect(0,0,W,H);
   if(x1>=x0&&y1>=y0)c.putImageData(c._result,0,0,x0,y0,x1-x0+1,y1-y0+1);
 }
 // Separate low-frequency light spill from the measured data mask.
 if(!v.movingCamera&&source.halo){
   c.save();c.globalCompositeOperation='destination-over';c.globalAlpha=source.only?.94:.72;
   c.drawImage(source.halo,0,0,W,H);c.restore();
 }
}

class Comb{
 constructor(v){
   this.v=v;
   this.sky=v.el.querySelector('.planes').getContext('2d');
   this.ctx=v.el.querySelector('.liquid').getContext('2d');
   this.skin=layer(1,1);this.ink=this.skin.getContext('2d');
   this.idle=new TreeInk();this.drawn=new TreeInk();
   this.context=layer(1,1);this.past=new TreeInk();
   this.last='';this.t=0;this.shift=0;this.velocity=0;
   this.pickKey='';this.meaning='';this.count=0;this.endMark=0;this.remembered=0;
   this.legendKey='';this.cap=null;
 }
 side(){return this.v.directory.enabled()}
 sideX(w,s=this.v.s){
   const p=filamentPlan(s),row=p.byW.get(w);
   return (branchPosition(this.v,p,row,row.end)[0]-this.v.hx)/this.v.a+this.v.cx;
 }
 setReadout(s,tag,w,number){
   const total=number??terminalCount(boardShape(s));
   const key=positionKey(s)+'/'+tag+'/'+total;
   if(this.meaning!==key){
     const node=$('lineRead');
     node.textContent=fineNum.format(total)+' 根';
     const parent=s.parent?terminalCount(boardShape(s.parent)):total;
     node.title=originTitle(s)+'，'+fineNum.format(total)+' 条终局棋序。'+
       (s.parent?'上一级共 '+fineNum.format(parent)+' 条。':'每条棋序对应一根等粗的线。');
     this.meaning=key;
   }
   this.count=total;
 }
 selected(){
   const v=this.v,d=v.directory;
   if(d.enabled()&&d.w>=0&&d.current())return {s:childOf(state,d.w).s,parent:state,w:d.w};
   if((state.term||half)&&state.parent&&eq(v.s,state.parent))
     return {s:state,parent:state.parent,w:state.ws.at(-1)};
   if(!half&&!state.term&&hoverBoard>=0&&game.distribution(state).ds[hoverBoard])
     return {s:childOf(state,hoverBoard).s,parent:state,w:hoverBoard};
   if(v.focus?.s)return {s:v.focus.s};
   return {s:v.s};
 }
 branchIndex(s,ink){
   const v=this.v,n=s.q.length,root=worldPoint(v,0,0,n);
   const rows=[],layout={s,n,root,rows,budget:ink.budget};
   v.frames.push(layout);
   if(v.movingCamera)return layout;
   for(const {row,path:lane} of ink.paths){
     const {w,start,count,bands,end}=row;
     const path=lane.slice(n),unit=ink.unit;
     const value={w,s,n,path,white:path[1],black:path[2],width:count*unit,lng:end,profile:row.profile,bands};
     rows.push(value);
     for(const b of bands){
       const dx=0;
       v.hits.push({parent:s,w,ply:b.end,leaf:true,aggregate:b.end>n+2,amount:b.hi-b.lo,x:lane[b.end][0]+dx,y:lane[b.end][1],rad:2.7});
     }
   }
   return layout;
 }
 background(){
   const v=this.v,dst=this.ctx.canvas;
   if(this.skin.width!==dst.width||this.skin.height!==dst.height){
     this.skin.width=dst.width;this.skin.height=dst.height;
   }
   const ys=this.ys=Array.from({length:36},(_,i)=>v.project(0,0,i)[1]);
   this.last='';this.backgroundKey='';
   v.anchors=v.tween?.type==='join'&&v.pose!=='sideways'?Array.from({length:36},(_,k)=>ownerAt(v,filamentPlan(v.s),k)):null;
   if(v.s.parent&&!v.movingCamera){
     const back=this.context;
     if(back.width!==dst.width||back.height!==dst.height){
       back.width=dst.width;back.height=dst.height;
     }

   }
   this.rest(v.s);
   this.worldPaths=this.idle.paths;
   return this.branchIndex(v.s,this.idle);
 }
 rest(s){
   const v=this.v;
   const row=eq(s,v.s)?v.row:-1;
   const key=positionKey(s)+'/'+row;
   if(this.backgroundKey!==key){
     this.idle.prepare(v.base,v,this.ys,filamentPlan(s),0,0,row).render();
     this.backgroundKey=key;
   }
 }
 // Intersect the viewing ray with the actual projected lines. At a
 // crossing pick a front-facing segment. Exclude every finished band.
 ray(x,y,radius=3.25,ply=0){
   const v=this.v,plan=filamentPlan(v.s);
   if(v.top){
     const x0=(x-v.hx)/v.a+v.cx,y0=(y-v.hy)/v.a+v.cy;
     const u=v.bx*x0+v.ax*y0,t=v.bx*y0-v.ax*x0;
     const a=Math.round(u),b=Math.round(t);
     if(Math.abs(a)>7||Math.abs(b)>7||Math.hypot(u-a,t-b)>.52)return;
     const row=plan.byW.get((b+7)*15+a+7);
     if(!row||v.row>=0&&v.row!==b+7)return;
     return {bin:row.bands.find(b=>b.end===row.end),k:plan.n+1,depth:0};
   }
   const flat=false;
   const unit=flat?trunkBudget(v,plan)/plan.total:0;
   let best,score=Infinity;
   for(const {row,path} of this.worldPaths||[]){
     const mid=row.start+row.count/2,edge=radius+(flat?unit*row.count*.5:v.a*.45);
     for(let j=ply||plan.n+1;j<=(ply||row.end);j++){
       if(j>row.end||j<=plan.n)continue;
       const a=path[ply?j:j-1],b=path[j];
       if(x<Math.min(a[0],b[0])-edge||x>Math.max(a[0],b[0])+edge)continue;
       if(!ply&&(y<Math.min(a[1],b[1])-edge||y>Math.max(a[1],b[1])+edge))continue;
       const dx=b[0]-a[0],dy=b[1]-a[1],den=dx*dx+dy*dy;
       for(const bin of row.bands){
         if(bin.end<j)continue;
         const offset=unit*((bin.hi+bin.lo)*.5-mid);
         const f=ply?1:clamp(((x-a[0]-offset)*dx+(y-a[1])*dy)/(den||1),0,1);
         const u=x-a[0]-dx*f-offset,t=ply?0:y-a[1]-dy*f;
         const d=Math.max(0,Math.hypot(u,t)-(flat?(bin.hi-bin.lo)*unit*.5:branchRadius(v,plan,row,j)));
         if(d>radius)continue;
         const depth=mix(a[2],b[2],f);
         const e=d-depth*.004+Math.abs(u)*.001;
         if(e<score){score=e;best={bin,k:ply||Math.max(plan.n+1,j-Number(f<.5)),depth}}
       }
     }
   }
   return best;
 }
 atThread(x,k,slop=0){return this.ray(x,0,slop,k)?.bin}

 // A label, separate from the data pixels, lets a reader inspect even
 // the rarest endings without artificially widening any thread.
 describe(source,stamp,prefer){
   const v=this.v,d=v.directory,ends=source.ends;
   if(this.legendKey!==stamp){
     this.legendKey=stamp;
     const controls=$('strandKey').children;
     for(let j=0;j<controls.length;j++){
       const e=9+2*j,el=controls[j],n=ends[e];
       const text='第 '+e+' 手成五，'+fineNum.format(n)+' 根';
       el.title=text;el.setAttribute('aria-label',text);el.classList.toggle('missing',!n);
     }
   }
   let end=this.endMark||this.remembered||(d.ply&&d.atEnd)||(d.trace&&d.w<0?d.trace.end:0);
   if(!end)for(let k=35;k>=9;k-=2)if(ends[k]){end=k;break}
   const count=ends[end]||0;
   const key=stamp+'/'+end+'/'+count;
   if(key!==this.cap?.key){
     const label=(end||prefer)+' 手 · '+fineNum.format(count)+' 根';
     this.cap={key,end,count,label};
   }
 }
 caption(c){
   if(!this.cap?.end||!this.side()||this.v.top)return;
   const v=this.v,d=v.directory,k=this.cap.end,y=this.ys[k];
   const on=this.endMark||this.remembered;
   if((y<0||y>v.h)&&!on)return;
   const tone=hs(endHue(k),98,77);
   c.save();c.font='550 11.5px -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif';
   const w=c.measureText(this.cap.label).width+31,h=22;
   const X=Math.max(34,Math.min(v.w-w-8,v.w>470?58:42));
   const yy=clamp(y-(d.ply&&Math.abs(this.ys[d.ply]-y)<28?32:0),14,v.h-14);
   if(y>0&&y<v.h){
     stroke(c,[[X-13,y],[X-5,y],[X,yy]],1.35,tone);
     if(on){
       c.setLineDash([3,5]);stroke(c,[[X+w,yy],[v.w-16,y]],.94,hs(endHue(k),96,78,.81));
       c.setLineDash([]);
     }
   }
   c.beginPath();c.roundRect(X,yy-h/2,w,h,8);
   c.fillStyle='#061225e6';c.fill();c.strokeStyle=hs(endHue(k),84,70,.54);c.lineWidth=.84;c.stroke();
   c.fillStyle=tone;c.fillRect(X+9,yy-4.6,2.7,9.2);
   c.textAlign='left';c.textBaseline='middle';c.fillText(this.cap.label,X+19,yy+.6);
   c.restore();
 }
 draw(time){
   const v=this.v,d=v.directory,{s,parent,w}=this.selected();
   if(!this.side()||!this.ys){
     this.setReadout(s,0);
     if(this.legendKey){
       this.legendKey='';this.cap=null;
       for(const el of $('strandKey').children){
         el.classList.remove('missing');el.title='最长至第 '+el.dataset.end+' 手';
         el.setAttribute('aria-label',el.title);
       }
     }
     v.base.canvas.style.opacity='';
     if(this.active){this.ctx.clearRect(0,0,this.ctx.canvas.width,this.ctx.canvas.height);this.active=false}
     return false;
   }
   this.active=true;
   const base=parent||s;
   this.rest(base);
   const row=parent?filamentPlan(parent).byW.get(w):null;
   const tag=d.ply||base.q.length;
   this.setReadout(s,tag,w,row?row.count:this.idle.total);
   const dt=clamp((time-this.t)*.001,0,.04);this.t=time;
   const ys=this.ys;
   if(!row){
     this.describe(this.idle,this.backgroundKey,base.finish);
     this.marker=null;
     this.pickKey='';
     this.velocity=this.shift=0;
     if(v.base.canvas.style.opacity!=='0')v.base.canvas.style.opacity='0';
     if(!v.renderer.paint(time,false))lightSweep(this.ctx,this.idle,v,time,.80);
     return true;
   }
   const k=parent.q.length+1;
   const key=positionKey(parent)+'/'+w;
   if(this.pickKey!==key){
     this.pickKey=key;this.shift=0;this.velocity=0;this.enter=time;
   }
   const om=32;
   if(!motion){this.shift=1;this.velocity=0}
   else{
     const a=this.shift-1,u=this.velocity+om*a,decay=Math.exp(-dt*om);
     this.shift=1+(a+dt*u)*decay;this.velocity=(this.velocity-om*dt*u)*decay;
     if(Math.abs(this.shift-1)<.003&&Math.abs(this.velocity)<.14){this.shift=1;this.velocity=0}
   }
   if(v.base.canvas.style.opacity!=='0.125')v.base.canvas.style.opacity='.125';
   const stamp=key+'|'+v.mark;
   if(this.last!==stamp){
     this.drawn.prepare(this.ink,v,ys,this.idle.plan,0,0,-1,row);
     this.last=stamp;this.drawKey='';
   }
   const p=Math.round(this.shift*500);
   this.describe(this.drawn,this.backgroundKey+'/'+w,s.finish);
   if(this.drawKey!==p){this.drawn.render(this.shift);this.drawKey=p}
   if(!v.renderer.paint(time,true))lightSweep(this.ctx,this.drawn,v,time);
   const picked=this.drawn.markerPath[k],plan=this.idle.plan;
   const ratio=gatherAt(plan,row,k,this.shift);
   const width=branchRadius(v,plan,row,k)*2*ratio;
   this.marker={x:picked[0],y:picked[1],w,width,count:row.count,k,ratio,total:plan.total,row};
   return true;
 }
}
