// Nested coordinates. The next board's full 1,200-unit extent fits inside
// one branch tip's neighbourhood. Local coordinates are rebased as the lens moves.
// No floating-point coordinate products across all 17 pairs are necessary.
const NEST=levelRatio,MID=[600,452];
const pctText=z=>z>=10?Number(z.toFixed(1))+'×':Math.round(z*100)+'%';
const optics=new WeakMap();
function optical(s){
 let item=optics.get(s);
 if(!item){
   const d=game.distribution(s);
   item={flow:branchFlow(tree,s),activeNodes:tree.nodes.filter(n=>d.ds[n.w]),d};
   optics.set(s,item);
 }
 return item;
}
const crownCache=new Map();
const positionKey=s=>s.ws.join('.');
function childOf(s,w){
 // The cache retains neither all grandchildren nor their ancestors' siblings.
 const key=positionKey(s)+':'+w;
 let v=crownCache.get(key);
 if(v)crownCache.delete(key);
 else v={s:game.advance(s,w)};
 if(crownCache.size>282)crownCache.delete(crownCache.keys().next().value);
 crownCache.set(key,v);
 return v;
}
function tab(c,x,y,text,tone,back='#081627e8'){
 c.font='500 12px -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif';
 const w=c.measureText(text).width+18,h=23;
 c.beginPath();c.roundRect(x-w*.5,y-h*.5,w,h,10);
 c.fillStyle=back;c.fill();c.strokeStyle=tone+'88';c.lineWidth=.84;c.stroke();
 c.textBaseline='middle';c.textAlign='center';c.fillStyle=tone;c.fillText(text,x,y+.6);
}
function setSceneTree(){
 tree=model(game,game.root,meta.positions);
 for(const n of tree.nodes){
   n.flare=tex('f',n.h);n.leaf='l'+n.id;
 }
}
class Fractal extends Camera{
 constructor(id,bar){
   super(id,bar);
   this.wanted=new Set();this.isCover=id==='hero';this.frontier=game.root;
   this.ctx=this.el.querySelector('.glass').getContext('2d');
   this.low=.38;this.high=92;this.unit=1;this.z=1;
   this.cx=MID[0];this.cy=MID[1];
   this.readout=document.createElement('button');this.readout.className='pathChip';this.readout.hidden=true;
   this.readout.setAttribute('aria-label','回到上一级');
   this.readout.addEventListener('pointerdown',e=>e.stopPropagation());
   this.readout.addEventListener('click',()=>this.show(this.caption?.parent||game.root));
   this.el.append(this.readout);
   const canvas=this.el.querySelector('.world');
   const makeBatch=()=>{
     try{this.batch=new Batch(canvas,atlasImage)}
     catch(e){
       console.warn('使用二维绘制',e);
       const next=canvas.cloneNode(false);canvas.replaceWith(next);
       this.batch=new Batch(next,atlasImage,true);
     }
   };
   canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();this.lost=true});
   canvas.addEventListener('webglcontextrestored',()=>{makeBatch();this.lost=false;invalidate(this)});
   this.setup=makeBatch;this.resize();
 }
 afterResize(){this.unit=Math.min(this.w/1230,this.h/969)}
 floor(){return !this.frontier.parent&&this.z<=this.low+.001}
 zoomText(){
   const level=this.frontier.ws.length;
   return (level?'层'+(level+1)+' · ':'')+pctText(this.z);
 }
 bloom(){
   // Center the longest continuable branch. This is a camera move only.
   // When already inside a crown use that board as the next local root.
   const s=this.deepest?.parent&&this.z>=16?this.deepest:this.frontier;
   const d=game.distribution(s);
   const valid=w=>w!=null&&d.ds[w]>s.q.length+2;
   let w;
   if(state.q.length>s.q.length&&includesPath(s,state))w=state.q[s.q.length];
   if(!valid(w)&&this.z>=5&&s===this.frontier){
     let closest=Infinity;
     for(const n of tree.nodes)if(valid(n.w)){
       const dist=(n.p[0]-this.cx)**2+(n.p[1]-this.cy)**2;
       if(dist<closest){w=n.w;closest=dist}
     }
   }
   if(!valid(w))w=d.ordered.find(valid);
   if(!valid(w)){notify('本层每个白应之后黑棋都能立即成五');return}
   if(s!==this.frontier)this.show(s);
   const [tx,ty]=tree.byW.get(w).p;
   const end=this.z>=6&&Math.hypot(tx-this.cx,ty-this.cy)<32?NEST:8.6;
   this.drop();
   if(!motion){this.z=end;this.cx=tx;this.cy=ty;this.normalize()}
   else this.tween={x:this.cx,y:this.cy,a:this.z,tx,ty,end,ts:performance.now(),ms:680};
   invalidate(this);
 }
 interpolate(t){
   const p=this.tween,f=clamp((t-p.ts)/p.ms,0,1),u=f*f*(3-2*f);
   this.z=p.a*(p.end/p.a)**u;
   // Interpolate screen-space displacement, keeping the target on screen.
   this.cx=p.tx+(p.x-p.tx)*(1-u)*p.a/this.z;this.cy=p.ty+(p.y-p.ty)*(1-u)*p.a/this.z;
   if(f===1){this.tween=null;this.normalize()}
   this.dirty=true;
 }
 show(s){
   this.drop();
   this.frontier=s.term?s.parent:s;
   this.cx=MID[0];this.cy=MID[1];this.z=1;invalidate(this);
 }
 fit(){this.show(game.root)}
 locate(){
   if(this.isCover)this.fit();
   else this.show(state.term||half?state.parent:state);
 }
 anchor(k){
   if(k<1)return;
   const x=this.w/2,y=this.h/2;
   if(this.focus)return [this.focus.x,this.focus.y];
   let best=Infinity,p;
   for(const h of this.hits)if(h.n&&!h.terminal&&h.x>0&&h.x<this.w&&h.y>0&&h.y<this.h){
     const d=Math.hypot(h.x-x,h.y-y);
     if(d<best){best=d;p=[h.x,h.y]}
   }
   return p;
 }
 normalize(){
   // Moving out can cross more than one boundary on a single pinch.
   while(this.frontier.parent&&(this.z<1.13||this.cx< -6||this.cx>1206||this.cy< -33||this.cy>937)){
     const n=tree.byW.get(this.frontier.ws.at(-1));
     this.cx=n.p[0]+(this.cx-MID[0])/NEST;this.cy=n.p[1]+(this.cy-MID[1])/NEST;
     this.z*=NEST;this.frontier=this.frontier.parent;
     if(this.z>140)break;
   }
   if(this.z>=42){
     const s=this.frontier,d=game.distribution(s);
     let best=null,m=Infinity;
     for(const n of tree.nodes)if(d.ds[n.w]>s.q.length+2){
       const x=(this.cx-n.p[0])*NEST,y=(this.cy-n.p[1])*NEST;
       if(Math.abs(x)>600||y< -480||y>480)continue;
       const score=x*x+y*y;if(score<m){best=n;m=score}
     }
     if(best){
       this.cx=MID[0]+(this.cx-best.p[0])*NEST;
       this.cy=MID[1]+(this.cy-best.p[1])*NEST;
       this.frontier=childOf(s,best.w).s;this.z/=NEST;
     }else this.z=Math.min(this.z,69);
   }
   const edge=1;
   this.cx=clamp(this.cx,MID[0]*(1-edge),MID[0]*(1+edge));
   this.cy=clamp(this.cy,MID[1]*(1-edge),MID[1]*(1+edge));
 }
 hit(x,y){
   let best=null,m=Infinity;
   for(const a of this.hits){
     const dx=x-a.x,dy=y-a.y,r2=dx*dx+dy*dy;
     if(r2>a.rad*a.rad)continue;
     const score=r2/(a.rad*a.rad)+a.priority;
     if(score<m){m=score;best=a}
   }
   if(!best)return null;
   const parent=best.pair===undefined?best.s:childOf(best.s,best.pair).s;
   const s=best.n?childOf(parent,best.n.w).s:parent;
   return {...best,s,from:this};
 }
 draw(t){
   if(!this.batch)this.setup();
   const stamp=[this.frontier.ws.join('.'),this.z,this.cx,this.cy,this.px,this.w,this.h,numbers].join('|');
   this.samePaint=stamp===this.lastPaint;this.lastPaint=stamp;
   this.hits.length=0;if(!this.samePaint)this.wanted.clear();
   this.near=Infinity;this.deepest=this.frontier;this.t=motion?t*.001:0;
   const {w,h,px,ctx:c}=this;
   c.setTransform(px,0,0,px,0,0);c.clearRect(0,0,w,h);
   this.render(this.frontier,this.z,...this.proj(MID),true,widthLens(this.frontier,this.z,this.cx,this.cy,tree));
   scheduleTiles();
   if(this.isCover&&!$('poster').hidden){$('poster').hidden=true;$('waiting').hidden=true}
   const base=this.deepest;
   if(!this.isCover){
     const data=game.distribution(base);
     $('treePos').textContent=base.q.length===1?'黑 1 · H8':(openingName(base)?.[0]||'第 '+base.q.length+' 手')+' · '+movePair(base);
     $('branchInfo').textContent=data.xs.length+' 个白应';
   }
   const show=base.parent&&(this.isCover||!eq(state,base)||this.z>1.4);
   this.readout.hidden=!show;
   if(show&&this.caption!==base)this.readout.innerHTML=icon('undo')+'上一级 · '+(base.q.length-2)+' 手';
   this.caption=base;
   const btn=$(this.isCover?'bloom':'liveBloom');
   const caption=this.z>=6&&this.z<18?'看近景':'展开分支';
   if(btn.lastChild.textContent!==caption)btn.lastChild.textContent=caption;
 }
 render(s,z,x,y,first,strokeScale){
   const {w,h,batch,px,ctx:c}=this,a=this.unit*z;
   const o=optical(s),d=o.d;
   const focus=this.focus,chosen=state.q.length>s.q.length&&includesPath(s,state)?state.q[s.q.length]:-1;
   const candidate=hoverBoard>=0&&eq(s,state)&&!half?hoverBoard:-1;
   const hover=focus?.s.parent&&eq(focus.s.parent,s)?focus.s.ws.at(-1):candidate;
   const shade=clamp((z-4)/19,0,1);
   const v={...o,w,h,px,tree,batch,z,strokeScale,frontier:s,hover,chosen,noClear:!first,visibleNodes:[],
     levels:numbers&&!this.isCover,fade:(1-shade*(strokeScale>1?.997:.93))*(first?1:clamp((z*NEST-15.99)/5,0,1)),
     quality:z>.47?this.quality:0,pointerCount:this.touch.size,
     scale:()=>a,proj:p=>[x+(p[0]-MID[0])*a,y+(p[1]-MID[1])*a]};
   if(batch.gl)paintWorld(v,this.t*1000);
   else softwareScene(v,this);
   const away=Math.hypot((x-w/2)/a,(y-h/2)/a*1.22);
   if(!first&&z>=.55&&away<650&&away<this.near){this.deepest=s;this.near=away}
   const [x0,y0]=v.proj([0,0]);
   if(z<4.5&&(hover>=0||chosen>=0)){
     c.save();c.setTransform(px*a,0,0,px*a,x0*px,y0*px);
     if(chosen>=0)activeRay(v,tree.byW.get(chosen),c,this.t,true);
     if(hover>=0&&hover!==chosen)activeRay(v,tree.byW.get(hover),c,this.t,false);
     c.restore();
   }
   const [rx,ry]=v.proj(rootPoint);
   const current=!half&&eq(s,state);
   if(rx>-50&&rx<w+50&&ry>-100&&ry<h+50){
     this.hits.push({s,x:rx,y:ry,rad:clamp(a*34,7,48),priority:-.12});
     if(current||focus&&eq(focus.s,s)){
       stroke(c,[[rx-22*a,ry+11*a],[rx+22*a,ry+11*a]],1.6,current?'#ffe5a1':'#b1fff8');
     }
     if(z>=.69&&z<4.5&&ry+29*a+21<h)
       tab(c,rx,ry+34*a+16,'黑 '+s.q.length+'  ·  '+cell(s.q.at(-1)),current?'#ffe8ae':'#bbf7ff');
   }
   const nested=[];
   for(const n of v.visibleNodes){
     const [nx,ny]=v.proj(n.live);
     const terminal=d.ds[n.w]===s.q.length+2;
     if(nx< -23*a-12||nx>w+23*a+12||ny< -23*a-12||ny>h+23*a+12)continue;
     if(!terminal&&z>1.7)nested.push([n,nx,ny]);
     const hot=n.w===chosen||n.w===hover;
     if(z<11||terminal){
       const rad=clamp(a*(z>2.8?16:14),3.75,terminal?44:62);
       this.hits.push({s,n,x:nx,y:ny,rad,terminal,priority:0});
     }
     if(hot&&z<3.5&&z>.53){
       const text='白 '+cell(n.w)+'  ·  黑 '+cell(d.bs[n.w]);
       tab(c,clamp(nx,59,w-59),ny<46?ny+14+14*a:ny-14-14*a,text,n.w===chosen?'#ffedae':'#e1fffc');
     }else if(terminal&&z>3.1){
       tab(c,nx,ny,'白 '+cell(n.w)+' · 黑 '+cell(d.bs[n.w])+' 胜','#fff0cc');
     }
   }
   if(!nested.length)return;
   // Copy the projected centres first. Another level reuses the articulated
   // skeleton and must never alter an already rendered node's hit rectangle.
   nested.sort((a,b)=>(a[1]-w*.5)**2+(a[2]-h*.5)**2-(b[1]-w*.5)**2-(b[2]-h*.5)**2);
   const k=a/NEST;
   for(const [n,nx,ny]of nested){
     if(nx< -625*k||nx>w+625*k||ny< -530*k||ny>h+530*k)continue;
     
     const full=z>=16;
     const entry=z<21?askTile(this,s,n):null;
     if(entry){
       const alpha=clamp((z-1.5)/2.15,0,1)*clamp((21-z)/5,0,1);
       const swing=motion?.021*Math.sin(this.t*1.45+n.phase):0;
       c.save();c.translate(nx,ny);c.rotate(swing);c.globalAlpha=alpha;
       if(entry.rect)c.drawImage(entry.bitmap,...entry.rect,-600*k,-481*k,1200*k,978*k);
       else c.drawImage(entry.bitmap,-600*k,-481*k,1200*k,978*k);
       if(motion){
         const pt=pointAlong(tree.byW.get(entry.choice).branch,(this.t*.33+.1*n.id)%1);
         flare(c,[(pt[0]-600)*k,(pt[1]-452)*k],clamp(k*22,1,5),n.h);
       }
       c.restore();
       if(z>=10&&z<18.5){
         const ca=Math.cos(swing)*k,sa=Math.sin(swing)*k;
         for(const sub of tree.nodes)if(entry.depths[sub.w]){
           const dx=sub.p[0]-600,dy=sub.p[1]-452,x=nx+ca*dx-sa*dy,y=ny+sa*dx+ca*dy;
           if(x<0||x>w||y<0||y>h)continue;
           const close=focus?.s.parent&&focus.s.parent.ws.at(-1)===n.w&&focus.s.ws.at(-1)===sub.w&&focus.s.q.length===s.q.length+4;
           if(close&&includesPath(s,focus.s))flare(c,[x,y],9,sub.h);
           this.hits.push({s,n:sub,pair:n.w,x,y,rad:clamp(k*17.5,3,11),terminal:entry.depths[sub.w]===s.q.length+4,priority:-.1});
         }
       }
     }
     if(full)this.render(childOf(s,n.w).s,z/NEST,nx,ny,false,strokeScale*inheritedWidth(s,n.w));
     if(!entry&&!full){
       stroke(c,[[nx,ny],[nx,ny-10]],1.75,hs(endHue(d.ds[n.w]),90,73));
       if(z>=11)this.hits.push({s,n,x:nx,y:ny,rad:29,terminal:false,priority:0});
     }
     if(z>=3&&z<23&&!!(entry||full)){
       const rx=nx,ry=ny+351*k;
       const label=cell(n.w)+' · '+cell(d.bs[n.w]);
       const color=n.w===chosen?'#ffe19b':n.w===hover?'#ffffff':'#bdeafa';
       const ly=ry+(z<5?6:11);
       if(z>=5.6&&1200*k>=77||n.w===chosen||n.w===hover){
         tab(c,rx,ly,label,color);
         this.hits.push({s,n,x:rx,y:ly,rad:18,terminal:false,priority:-.04});
       }else if(z<10)stroke(c,[[rx-3,ry],[rx+3,ry]],1.45,color);
     }
   }
 }
}
