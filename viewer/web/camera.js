// One interaction surface for the artwork and the exact graph. Zoom keeps
// the world point under the cursor fixed, including during two-finger pans.
const views=[];
let frameId=0;
function invalidate(v){
 if(v)v.dirty=true;
 if(!frameId&&!document.hidden)frameId=requestAnimationFrame(updateScenes);
}
function requestRedraw(){
 for(const v of views)v.dirty=true;
 invalidate();
}
function updateScenes(t){
 frameId=0;
 if(document.hidden)return;
 let again=false;
 for(const v of views){
   if(!ready||!v.showing||v.el.hidden||!v.w||!v.h||v.lost)continue;
   const active=motion&&!$('modal').open&&!$('duel').open&&(!$('panel').classList.contains('bigger')||v!==front);
   if(v.tween)v.interpolate(t);
   if(v.anim){
     const a=v.anim,f=clamp((t-a.ts)/a.ms,0,1),q=f*f*(3-2*f);
     v.zoom(a.x,a.y,Math.pow(a.k,q-a.last));a.last=q;
     if(f===1)v.anim=null;
   }
   if((active&&v.moving)||v.dirty){
     v.dirty=false;
     const before=performance.now();
     v.draw(t);
     const cost=performance.now()-before;
     v.drawCost=v.drawCost*.94+.06*cost;
     if(v.drawCost>10)v.quality=0;
     if(v.drawCost<5)v.quality=1;
     v.updateBar();
   }
   again||=v.dirty||!!v.tween||!!v.anim||active&&v.moving;
 }
 if(again)invalidate();
}
document.addEventListener('visibilitychange',requestRedraw);
const observeScene=new IntersectionObserver(entries=>{
 for(const e of entries){
   const v=views.find(v=>v.el===e.target);
   if(!v)continue;
   v.showing=e.isIntersecting;
   if(v.showing)invalidate(v);
 }
});
function zoomBar(id,get){
 const bar=$(id);
 bar.innerHTML='<button class="less" aria-label="缩小" title="缩小">'+icon('minus')+'</button><button class="zText" aria-label="居中并恢复比例" title="恢复比例">100%</button><button class="more" aria-label="放大" title="放大">'+icon('plus')+'</button><button class="fit" aria-label="显示全树" title="显示全树">'+icon('fit')+'</button>';
 bar.querySelector('.less').onclick=()=>get().bump(1/1.64);
 bar.querySelector('.more').onclick=()=>get().bump(1.64);
 bar.querySelector('.zText').onclick=()=>get().locate();
 bar.querySelector('.fit').onclick=()=>get().fit();
}
class Camera {
 constructor(id,bar){
   this.id=id;this.el=$(id);this.bar=$(bar);this.touch=new Map();
   this.moving=true;this.showing=false;this.dirty=true;this.drawCost=0;this.quality=1;
   this.focus=null;this.selected=null;this.scoreKey='';this.hits=[];this.w=0;this.h=0;
   views.push(this);
   observeScene.observe(this.el);
   this.observer=new ResizeObserver(()=>this.resize());this.observer.observe(this.el);
   const el=this.el;
   const coords=e=>{const r=el.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]};
   const pinch=()=>{
     const [a,b]=Array.from(this.touch.values());
     return b?[...lerp(a,b,.5),Math.max(5,dist(a,b))]:a;
   };
   el.addEventListener('wheel',e=>{
     if(!ready)return;
     if(e.deltaY>0&&this.floor()&&!e.ctrlKey&&Math.abs(e.deltaX)<Math.abs(e.deltaY))return;
     e.preventDefault();this.drop();
     const [x,y]=coords(e),amount=e.deltaY*(e.deltaMode?16:1);
     this.zoom(x,y,Math.exp(clamp(-amount*(e.ctrlKey?.011:.0036),-1.1,1.1)));
     if(Math.abs(e.deltaX)>1)this.pan(-e.deltaX,0);
   },{passive:false});
   el.addEventListener('pointerdown',e=>{
     const panButton=!!this.directory&&(e.button===1||e.button===2);
     if(!ready||e.button!==0&&!panButton)return;
     if(panButton)e.preventDefault();
     const travelling=!!this.directory&&!!this.tween;
     if(!travelling)this.drop();
     this.touch.set(e.pointerId,coords(e));
     el.setPointerCapture(e.pointerId);
     if(this.touch.size===1){
       this.startPos=coords(e);this.drag=false;this.panButton=panButton;
       this.ignoreClick=travelling;
       const k=this.directory?.at(...this.startPos);
       this.pressed=panButton?null:k?{shelf:k,pointed:this.directory.pointed?{...this.directory.pointed,x:this.startPos[0],y:this.startPos[1]}:null}:
         this.directory?.enabled()?null:this.hit(...this.startPos);
     }else this.drag=true;
     invalidate(this);
   });
   el.addEventListener('pointermove',e=>{
     if(!ready)return;
     const xy=coords(e);
     if(this.touch.has(e.pointerId)){
       const old=pinch();this.touch.set(e.pointerId,xy);const now=pinch();
       const past=this.drag;
       if(past||dist(this.startPos,xy)>5){
         if(this.tween)this.drop();
         this.drag=true;el.classList.add('drag');
         if(!past&&this.directory&&!this.directory.pin)this.directory.close();
         if(this.touch.size>1)this.zoom(old[0],old[1],now[2]/old[2]);
         const xy0=past?old:this.startPos;if(this.rotate&&this.touch.size===1&&!this.dragPan&&!this.panButton&&!e.shiftKey)this.rotate(now[0]-xy0[0],now[1]-xy0[1]);
         else this.pan(now[0]-xy0[0],now[1]-xy0[1]);
       }
     }else if(e.pointerType!=='touch'&&!this.touch.size&&!$('popup').classList.contains('pinned')){
       if(this.directory?.over(...xy))return;
       const item=this.hit(...xy);
       this.focus=item;el.style.cursor=item?'pointer':'';
       if(item?.expand)dismissTip();else preview(item,e.clientX,e.clientY);
       invalidate(this);
     }
   });
   const end=e=>{
     if(!this.touch.delete(e.pointerId))return;
     if(!this.touch.size){
       this.el.classList.remove('drag');
       if(!this.drag&&!this.ignoreClick&&e.type==='pointerup'){
         const item=this.pressed;
         if(item?.shelf)this.directory.click(item.shelf,e.pointerType==='touch',item.pointed);
         else if(!item&&this.directory?.pin&&e.button===0)this.directory.close();
         else if(item?.expand)this.expand(item);
         else if(item){
           if(e.pointerType==='touch')preview(item,e.clientX,e.clientY,true);
           else activate(item);
         }
       }
       this.pressed=null;this.drag=false;this.panButton=false;
     }
     invalidate(this);
   };
   for(const key of ['pointercancel','pointerup','lostpointercapture'])el.addEventListener(key,end);
   el.addEventListener('pointerleave',()=>{
     if(this.directory&&!this.directory.pin)this.directory.close();
     this.focus=null;el.style.cursor='';
     if(!$('popup').classList.contains('pinned'))dismissTip();
     invalidate(this);
   });
   el.addEventListener('keydown',e=>{
     if(!ready)return;
     const map={ArrowLeft:[60,0],ArrowRight:[-60,0],ArrowUp:[0,60],ArrowDown:[0,-60]};
     if(e.key in map)this.pan(...map[e.key]);
     else if(['=','+','-'].includes(e.key))this.bump(e.key==='-'?1/1.64:1.64);
     else if(e.key==='0'||e.key==='Home')this.locate();
     else if(e.key==='Enter'&&this.focus)activate(this.focus);
     else return;
     e.preventDefault();e.stopPropagation();
   });
 }
 get pointerCount(){return this.touch.size}
 drop(){this.anim=null;this.tween=null;this.focus=null;this.el.style.cursor='';dismissTip()}
 resize(){
   const w=this.el.clientWidth,h=this.el.clientHeight;
   if(!w||!h)return;
   const px=Math.min(devicePixelRatio||1,2,Math.sqrt(2700000/w/h));
   if(w===this.w&&h===this.h&&px===this.px)return;
   this.w=w;this.h=h;this.px=px;
   for(const c of this.el.querySelectorAll('canvas')){c.width=Math.round(px*w);c.height=Math.round(px*h)}
   this.afterResize?.();
   invalidate(this);
 }
 scale(){return this.unit*this.z}
 proj(p){const a=this.scale();return [this.w/2+(p[0]-this.cx)*a,this.h/2+(p[1]-this.cy)*a]}
 pan(x,y){
   this.cx-=x/this.scale();this.cy-=y/this.scale();
   this.normalize();invalidate(this);
 }
 zoom(x,y,amount){
   const prior=this.scale();
   this.z=clamp(this.z*amount,this.low,this.high);
   const shift=1/prior-1/this.scale();
   this.cx+=(x-this.w/2)*shift;this.cy+=(y-this.h/2)*shift;
   this.normalize();invalidate(this);
 }
 bump(k){
   const [x,y]=this.anchor?.(k)||[this.w/2,this.h/2];this.drop();
   if(!motion)this.zoom(x,y,k);
   else this.anim={x,y,k,last:0,ms:216,ts:performance.now()};
   invalidate(this);
 }
 updateBar(){
   const s=this.zoomText();
   if(this.bar.dataset.scale!==s){
     this.bar.dataset.scale=s;this.bar.querySelector('.zText').textContent=s;
   }
   this.bar.querySelector('.less').disabled=this.floor();
   this.el.classList.toggle('zoomed',!this.floor()&&(this.z>1.05||this.frontier?.parent!=null));
 }
}
