'use strict';
// A single atlas holds the optical textures. All the moving parts are
// positioned from the articulated skeleton (also used by pointer hit tests).
let atlas=typeof document!=='undefined'?JSON.parse(document.getElementById('atlas').textContent):null;
const tex=(tag,h)=>tag+((Math.round((h+360)/6)%60+60)%60);
const PAGE_WIDTH=1200;
class Batch {
  constructor(canvas,img,prefer2D=false){
    this.canvas=canvas;this.img=img;
    let gl=null;
    if(!prefer2D&&window.WebGL2RenderingContext){
      gl=canvas.getContext('webgl2',{depth:false,stencil:false,alpha:true,antialias:false,powerPreference:'low-power',failIfMajorPerformanceCaveat:true});
    }
    if(!gl){this.ctx=canvas.getContext('2d');return}
    this.gl=gl;
    const shader=(t,s)=>{
      const u=gl.createShader(t);gl.shaderSource(u,s);gl.compileShader(u);
      if(!gl.getShaderParameter(u,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(u));
      return u;
    };
    const vs=shader(gl.VERTEX_SHADER,`#version 300 es
      precision highp float;
      layout(location=0) in vec4 pos;
      layout(location=1) in vec4 uv;
      layout(location=2) in vec4 attr;
      layout(location=3) in vec2 bend; uniform vec4 camera;
      out vec2 vUV; out float opacity; out float bloom;
      void main(){
        vec2 corner=vec2(float(gl_VertexID&1),float(gl_VertexID>>1));
        vec2 point=pos.xy+pos.zw*corner.x+attr.xy*corner.y+bend*corner.x*corner.y;
        gl_Position=vec4(point*camera.xy+camera.zw,0.,1.);
        vUV=uv.xy+uv.zw*corner;opacity=attr.z;bloom=attr.w;
      }`);
    const fs=shader(gl.FRAGMENT_SHADER,`#version 300 es
      precision highp float;
      in vec2 vUV; in float opacity; in float bloom;
      uniform sampler2D sprite;out vec4 frag;
      void main(){
        vec4 col=texture(sprite,vUV)*opacity;
        frag=vec4(col.rgb,col.a*(1.-bloom));
      }`);
    const program=gl.createProgram();gl.attachShader(program,vs);gl.attachShader(program,fs);gl.linkProgram(program);
    if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    this.camera=gl.getUniformLocation(program,'camera');
    this.array=new Float32Array(7200*14);
    this.buffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,this.buffer);
    gl.bufferData(gl.ARRAY_BUFFER,this.array.byteLength,gl.DYNAMIC_DRAW);
    for(let i=0;i<4;i++){
      gl.vertexAttribPointer(i,i===3?2:4,gl.FLOAT,false,56,i*16);gl.vertexAttribDivisor(i,1);gl.enableVertexAttribArray(i);
    }
    const texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,texture);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_NEAREST);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
  }
  start(v){
    const {w,h,px}=v,[x,y]=v.proj([0,0]),s=v.scale();
    this.x=x*px;this.y=y*px;this.s=s*px;
    this.rect=[-x/s,-y/s,(w-x)/s,(h-y)/s];
    this.count=0;this.fade=v.fade??1;this.strokeScale=v.strokeScale??1;
    if(this.gl){
      const g=this.gl;g.viewport(0,0,this.canvas.width,this.canvas.height);
      if(!v.noClear)g.clear(g.COLOR_BUFFER_BIT);g.uniform4f(this.camera,2*s/w,-2*s/h,2*x/w-1,1-2*y/h);
    }else{
      const c=this.ctx;
      c.setTransform(1,0,0,1,0,0);if(!v.noClear)c.clearRect(0,0,this.canvas.width,this.canvas.height);
      c.globalCompositeOperation='source-over';this.add=false;
    }
  }
  visible(x,y,r){
    const m=this.rect;
    return x>=m[0]-r&&x<=m[2]+r&&y>=m[1]-r&&y<=m[3]+r;
  }
  stamp(key,x=0,y=0,rot=0,scale=1,alpha=1,add=false,sq=1){
    alpha*=this.fade;const idx=atlas[key];if(!idx||alpha<=0)return;
    const [u,v,w,h,l,t,sw,sh]=idx;
    const a=Math.cos(rot)*scale,b=Math.sin(rot)*scale,dy=a*sq,dx=-b*sq;
    if(this.gl){
      const buf=this.array;
      let i=this.count++*14;
      buf[i++]=x+l*a+t*dx;buf[i++]=y+l*b+t*dy;
      buf[i++]=a*sw;buf[i++]=b*sw;
      buf[i++]=u/this.img.width;buf[i++]=v/this.img.height;
      buf[i++]=w/this.img.width;buf[i++]=h/this.img.height;
      buf[i++]=dx*sh;buf[i++]=dy*sh;buf[i++]=alpha;buf[i++]=add?1:0;buf[i++]=0;buf[i++]=0;
    }else{
      const s=this.s,c=this.ctx;
      if(this.add!==add){this.add=add;c.globalCompositeOperation=add?'lighter':'source-over'}
      c.setTransform(a*s,b*s,dx*s,dy*s,x*s+this.x,y*s+this.y);
      c.globalAlpha=alpha;c.drawImage(this.img,u,v,w,h,l,t,sw,sh);
    }
  }
  end(){
    const g=this.gl;
    if(!g)return;
    check(this.count*14<=this.array.length,"场景超出缓冲区");
    g.bufferSubData(g.ARRAY_BUFFER,0,this.array,0,this.count*14);
    g.drawArraysInstanced(g.TRIANGLE_STRIP,0,4,this.count);
  }
}
function paintWorld(v,time){
  const {batch:c,tree,hover,chosen,activeNodes:active}=v;
  const t=motion&&!v.still?time/1000:0,zoom=v.z,d=game.distribution(v.frontier);
  c.start(v);
  const lite=v.quality===0;
  const waves=setWind(tree,t,motion&&!v.still?limit((4-zoom)/2.6,0,1):0);
  v.waves=waves;
  const level=limit((zoom-1.56)*.29,0,1);
  if(zoom<6)c.stamp('sky');
  if(c.rect[3]>723){
    c.stamp('water');
    for(let i=0;i<3;i++){
      const k=(t*.137+i/3)%1;
      c.stamp('ripple',600,822,0,.19+k*1.89,.7*(1-k),true);
    }
  }
  for(const j of [4,0,8,2,6,1,7,3,5]){
    const o=spin([0,0],rootPoint,waves[j]);
    const hue=[173,181,199,203,257,268,315,329,378][j];
    for(const seg of v.flow.limbs[j])beam(c,seg.ps,seg.weight,mix(206,hue,seg.start*1.2),rootPoint,waves[j],1-level*.65,seg.start,seg.end-seg.start);
    for(const twig of tree.twigs)if(twig.j===j)beam(c,twig.sprout,v.flow.sprays[twig.i],twig.h,rootPoint,waves[j],1-level*.6);
    if(zoom<7)c.stamp('b'+j,o[0],o[1],waves[j],1,1-level*.61);
  }
  if(zoom<9&&c.rect[3]>418)c.stamp('roots',0,0,0,1,1-.8*level);
  for(const twig of tree.twigs){
    const [x,y]=spin(twig.hinge,rootPoint,waves[twig.j]);
    if(zoom<6&&c.visible(x,y,184))c.stamp('s'+twig.i,x,y,twig.spin+waves[twig.j],1,1-level*.66);
  }
  const visible=v.visibleNodes;visible.length=0;
  for(const n of active){
    const [x,y]=n.live;
    if(!c.visible(x,y,56))continue;
    visible.push(n);
    const twig=n.twig;
    const path=zoom>=3.7&&d.ds[n.w]>v.frontier.q.length+2?n.link:n.path;
    beam(c,path,v.flow.weights[n.w]*v.flow.unit,n.h,twig.hinge,twig.spin,1-level*.57,0,1,waves[twig.j]);
    if(!lite&&zoom<5)c.stamp(n.glow,x,y,0,2.43,.21+.069*Math.sin(t*1.52+n.phase),true);
  }
  for(const n of visible){
    const [x,y]=n.live;
    if(zoom<9)c.stamp(n.leaf,x,y,n.dir+n.wave+n.twig.spin,1,(1-level*.89)*limit((9-zoom)/5,0,1));
  }
  if(zoom<4&&motion&&!v.still){
    for(let i=0;i<(lite?18:55);i++){
      const q=(.35*t+i*.538)%1;
      const n=active[(i*37+Math.floor(.35*t+i*.538)*11)%active.length];if(!n)continue;
      const p=track(n,tree,q,waves);
      if(!c.visible(p[0],p[1],20))continue;
      const last=track(n,tree,Math.max(0,q-.033),waves),mid=lerp(p,last,.5);
      c.stamp('streak',mid[0],mid[1],angle(last,p),Math.max(.18,dist(last,p)/39),.8,true);
      c.stamp(n.glow,p[0],p[1],0,.52,.84,true);
      c.stamp('particle',p[0],p[1],0,1.29,.96,true);
    }
    if(!lite)for(let i=0;i<85;i++){
      const a=(i*.07313+t*.043)%1;
      c.stamp('particle',590+537*Math.sin(i*7.857+Math.sin(t*.54+i)*.044),834-a*762,0,.52+i%7*.137,.52*Math.sin(a*Math.PI),true);
    }
  }
  for(const n of visible){
    const [x,y]=n.live;
    const ratio=(d.ds[n.w]-d.min)/(d.max-d.min||1);
    const r=(.69+ratio*.25)*(1-.77*level);
    if(zoom<6||d.ds[n.w]===v.frontier.q.length+2)c.stamp(v.levels?tex('j',heatHue(d.ds[n.w],d)):n.gem,x,y,0,r,d.ds[n.w]===v.frontier.q.length+2?1:1-level*.84);
    if(!lite&&n.id%7===0&&zoom<3){
      const breath=Math.sin(t*2.13+n.seed);
      if(breath>0)c.stamp(n.flare,x-3,y-4,0,1.25,.89*breath,true);
    }
  }
  if(c.visible(600,803,100)){
    c.stamp('g31',600,803,0,4.1,.57,true);
    c.stamp('pearl',600,803,0,1+.053*Math.sin(2.56*t));
  }
  c.end();
}
function activeRay(v,n,c,t,bright){
  const color=bright?46:n.h;
  const path=[];
  for(let i=0;i<46;i++)path.push(track(n,v.tree,i/45,v.waves));
  const width=limit(1/v.scale(),.7,2);
  stroke(c,path,width*9,hs(color,98,68,.22));
  stroke(c,path,width*3.5,hs(color,98,70,.87));
  stroke(c,path,width*1.42,hs(color,100,96));
  for(let i=0;i<3;i++){
    const p=pointAlong(path,(t*.53+i/3)%1);
    flare(c,p,width*6,color);
  }
  const r=v.z<3?13:5.2;
  radiance(c,n.live,r*4.5,color,.82);jewel(c,n.live,r,color);
  c.beginPath();c.arc(...n.live,r*1.47+.83*Math.sin(t*3),0,TAU);c.strokeStyle='#fff';c.lineWidth=width*1.47;c.stroke();
}
