// WebGL 2 implementation of the same world-space samples as the CPU
// renderer. Each instance is a true 3-D centreline. Only the subpixel
// antialiasing footprint is screen aligned. A depth buffer compares rays
// before compositing them. We retain ply and phase separately from RGB.
const fibreVertex=`#version 300 es
precision highp float;
precision highp int;
layout(location=0) in vec4 origin;
layout(location=1) in vec4 material;
layout(location=2) in vec4 pigment;
uniform highp sampler2D planes;
uniform vec2 screen;
uniform vec3 view;
uniform bool tips;
out vec4 luminous;
out vec4 stats;
out vec3 transverse;

vec3 sampleAt(int i,out vec4 aux) {
 vec4 a=texelFetch(planes,ivec2(0,i),0);
 vec4 b=texelFetch(planes,ivec2(1,i),0);
 vec4 c=texelFetch(planes,ivec2(2,i),0);
 vec4 d=texelFetch(planes,ivec2(3,i),0);
 aux=vec4(a.w,b.w,c.w,d.x);
 return a.xyz+mat2x3(b.xyz,c.xyz)*(origin.xy+origin.zw*b.w);
}
void main(){
 int last=int(material.x);
 int k=tips?last:min(gl_VertexID>>1,last);
 vec4 aux,past,next;
 vec3 p=sampleAt(k,aux);
 float width=aux.z;
 float core=material.w>0.5 ? width*.5*aux.y : clamp(view.y*.34,.37,.93);
 float extent=core+1.0;
 vec2 offset;
 float power=aux.w;
 if(tips){
   vec2 v=vec2((gl_VertexID&1)==0?-1.:1.,(gl_VertexID&2)==0?-1.:1.);
   float h=material.w>.5 ? core : min(2.4,max(.6,view.y*sqrt(width*.17)*.49));
   // Keep the round tips optically separate in a face-on view.
   // Neighbour spacing in a filled disk scales as D / sqrt(N).
   if(material.w<.5&&view.x>.99999){
     float spacing=width*inversesqrt(max(1.,pigment.w));
     h=min(h,max(.65,spacing*.418));
   }
   extent=h+1.;
   offset=v*extent*vec2(1.,max(.07,view.x));
   transverse=vec3(v*extent,h);
   power*=smoothstep(.07,.35,view.x);
 }else{
   vec3 before=sampleAt(max(0,k-1),past);
   vec3 after=sampleAt(min(last,k+1),next);
   vec2 normal=vec2(before.y-after.y,after.x-before.x);
   float d=length(normal);
   normal=d>.0001?normal/d:vec2(1.,0.);
   float side=(gl_VertexID&1)==0?-1.:1.;
   offset=normal*extent*side;
   transverse=vec3(extent*side,0.,core);
 }
 vec2 xy=(p.xy+offset)*screen;
 gl_Position=vec4(xy.x-1.,1.-xy.y,clamp(-p.z*view.z,-.9999,.9999),1.);
 // In a dense group, integrate many samples per pixel instead of
 // accumulating an opaque white patch.
 float density=min(1.,.21+1.36*width/pigment.w);
 if(tips)density=max(density,.68);
 if(material.w>.5)density=1.;
 luminous=vec4(pigment.rgb,power*material.z*density);
 stats=vec4(aux.x/36.,material.y,material.w,p.z*view.z);
}`;
const fibreFragment=`#version 300 es
precision highp float;
in vec4 luminous;
in vec4 stats;
in vec3 transverse;
uniform bool tips;
layout(location=0) out vec4 light;
layout(location=1) out vec4 timing;
float band(float x,float k){return 1./(1.+x*x*k);}
void main(){
 float edge=length(transverse.xy),r=transverse.z;
 float cov=clamp(r+.58-edge,0.,1.);
 if(cov<.005||luminous.a<.005)discard;
 float alpha=min(1.,cov*luminous.a);
 float grain=stats.y;
 float rim=.71+.24*grain+.16*stats.w;
 vec3 rgb=luminous.rgb*rim+vec3(.85,.94,1.)*.27*band(grain-.73,168.);
 if(stats.z>.5){
   vec2 w=transverse.xy/max(.01,r);
   float x=w.x;
   float sheen=.72*band(x+.41,190.)+.50*band(x-.78,340.)+.22*band(x-.25,29.);
   float d=1.-smoothstep(.96,1.,abs(x));
   float facets=.056*sin(53.*x+grain*6.28)+.027*cos(103.*x);
   rgb=luminous.rgb*(.36+.25*d-.13*x+.48*band(abs(x)-.91,121.)+facets);
   rgb+=vec3(sheen*.87,sheen*.98,sheen);
   if(tips)rgb=luminous.rgb*(.41+.33*w.y)+vec3(.14+.74*band(length(w)-.87,135.));
   alpha=clamp(.95*cov,0.,1.);
 }else if(tips){
   rgb+=.5*vec3(.82,.94,1.)*band(edge/r,12.);
   alpha=min(1.,alpha*1.16);
 }
 light=vec4(clamp(rgb,0.,1.)*alpha,alpha);
 timing=vec4(stats.xyz*alpha,alpha);
}`;
const lightVertex=`#version 300 es
precision highp float;
out vec2 uv;
void main(){
 uv=vec2(float(gl_VertexID&2),float((gl_VertexID<<1)&2));
 gl_Position=vec4(uv*2.-1.,0.,1.);
}`;
const lightFragment=`#version 300 es
precision highp float;
uniform highp sampler2D lightMap;
uniform highp sampler2D positionMap;
uniform vec4 sweep;
uniform vec2 size;
in vec2 uv;
out vec4 pixel;
void main(){
 vec4 col=textureLod(lightMap,uv,0.);
 vec4 data=textureLod(positionMap,uv,0.);
 vec3 sampleData=data.rgb/max(data.a,.002);
 float phase=(sampleData.x*36.-1.)/9.35-sweep.x+.26*(sampleData.y-.5);
 float travel=fract(phase+.5)-.5;
 float width=travel<0.?8.2:31.;
 float wave=sweep.y*(.055+.046*sin(phase*6.283+1.25)+.81/(1.+travel*travel*width*width));
 float intensity=wave*(.68+.3*sampleData.y);
 vec3 hot=mix(col.rgb,col.a*vec3(.91,.99,1.),intensity);
 vec4 glow=textureLod(lightMap,uv,2.1)*.41+textureLod(lightMap,uv,4.25)*.365;
 vec3 rgb=hot+glow.rgb*(.43+.6*wave)*(1.-col.a*.7);
 float a=clamp(col.a*(1.+.4*intensity)+.64*glow.a*(1.-col.a),0.,1.);
 pixel=vec4(min(rgb,vec3(a)),a)*sweep.z;
}`;
function linkFibreProgram(g,vs,fs){
 const program=g.createProgram();
 for(const [kind,source]of [[g.VERTEX_SHADER,vs],[g.FRAGMENT_SHADER,fs]]){
   const shader=g.createShader(kind);
   g.shaderSource(shader,source);g.compileShader(shader);
   if(!g.getShaderParameter(shader,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(shader));
   g.attachShader(program,shader);g.deleteShader(shader);
 }
 g.linkProgram(program);
 if(!g.getProgramParameter(program,g.LINK_STATUS))throw Error(g.getProgramInfoLog(program));
 return program;
}

class FilamentRenderer{
 constructor(v){
   this.v=v;
   const surface=this.surface=v.el.querySelector('.fibreGL');
   surface.hidden=true;
   this.active=false;
   this.disabled=false;
   surface.addEventListener('webglcontextlost',e=>{e.preventDefault();this.fallback()});
   surface.addEventListener('webglcontextrestored',()=>{this.disabled=false;this.setup()});
 }
 setup(){
   if(this.active||this.disabled)return;
   try{
     const g=this.gl=this.surface.getContext('webgl2',{alpha:true,depth:false,stencil:false,
       antialias:false,premultipliedAlpha:true,powerPreference:'low-power',failIfMajorPerformanceCaveat:true});
     if(!g){this.disabled=true;return}
     this.needle=linkFibreProgram(g,fibreVertex,fibreFragment);
     this.finish=linkFibreProgram(g,lightVertex,lightFragment);
     const uniforms=(p,names)=>Object.fromEntries(names.map(name=>[name,g.getUniformLocation(p,name)]));
     this.a=uniforms(this.needle,['planes','screen','view','tips']);
     this.b=uniforms(this.finish,['lightMap','positionMap','sweep']);
     this.axes=g.createTexture();g.bindTexture(g.TEXTURE_2D,this.axes);
     g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.NEAREST);
     g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.NEAREST);
     this.planeData=new Float32Array(512*16);
     g.texStorage2D(g.TEXTURE_2D,1,g.RGBA32F,4,512);
     this.vertex=g.createBuffer();this.geometry=g.createVertexArray();
     this.rays=new Float32Array(4096*12);
     g.bindVertexArray(this.geometry);g.bindBuffer(g.ARRAY_BUFFER,this.vertex);
     for(let i=0;i<3;i++){
       g.enableVertexAttribArray(i);g.vertexAttribPointer(i,4,g.FLOAT,false,48,i*16);
       g.vertexAttribDivisor(i,1);
     }
     g.bindVertexArray(null);
     this.frames=[];this.w=this.h=0;this.active=true;
     this.surface.hidden=false;
     this.v.mark='';invalidate(this.v);
   }catch(e){this.fallback(e)}
 }
 fallback(e){
   this.active=false;this.disabled=true;this.surface.hidden=true;
   this.v.mark='';this.v.comb.last='';this.v.comb.backgroundKey='';
   this.v.base.canvas.style.opacity='';invalidate(this.v);
   if(e)console.warn('WebGL unavailable, using CPU rasterizer',e.message);
 }
 target(slot){
   const g=this.gl,W=this.surface.width,H=this.surface.height;
   if(W!==this.w||H!==this.h){
     for(const f of this.frames)if(f){
       g.deleteTexture(f.rgb);g.deleteTexture(f.stats);g.deleteFramebuffer(f.fb);
     }
     this.frames=[];this.w=W;this.h=H;
     if(this.depth)g.deleteRenderbuffer(this.depth);
     this.depth=g.createRenderbuffer();g.bindRenderbuffer(g.RENDERBUFFER,this.depth);
     g.renderbufferStorage(g.RENDERBUFFER,g.DEPTH_COMPONENT16,W,H);
   }
   if(this.frames[slot])return this.frames[slot];
   const fb=g.createFramebuffer();g.bindFramebuffer(g.FRAMEBUFFER,fb);
   function attachment(attachment,levels){
     const texture=g.createTexture();g.bindTexture(g.TEXTURE_2D,texture);
     g.texStorage2D(g.TEXTURE_2D,levels,g.RGBA8,W,H);
     g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,levels>1?g.LINEAR_MIPMAP_LINEAR:g.LINEAR);
     g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.LINEAR);
     for(const k of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T])g.texParameteri(g.TEXTURE_2D,k,g.CLAMP_TO_EDGE);
     g.framebufferTexture2D(g.FRAMEBUFFER,attachment,g.TEXTURE_2D,texture,0);
     return texture;
   }
   const rgb=attachment(g.COLOR_ATTACHMENT0,Math.min(6,1+Math.floor(Math.log2(Math.max(W,H)))));
   const stats=attachment(g.COLOR_ATTACHMENT1,1);
   g.framebufferRenderbuffer(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.RENDERBUFFER,this.depth);
   g.drawBuffers([g.COLOR_ATTACHMENT0,g.COLOR_ATTACHMENT1]);
   if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error('Incomplete fibre attachments');
   return this.frames[slot]={fb,rgb,stats};
 }
 prepare(ink,amount){
   if(ink.only)ink.markerPath=ink.paths[0].path;
   try{this.project(ink,amount)}
   catch(e){this.fallback(e)}
 }
 project(ink,amount){
   const {v,gl:g,a}=this;
   const selected=!!ink.only,slot=Number(selected);
   const target=this.target(slot);
   const quick=v.movingCamera&&!selected;
   const view=viewBasis(ink,amount,quick?1:2);
   const {basis,px}=view;
   if(basis.length>512)throw Error('Basis table overflow');
   const last=new Int32Array(36);
   let horizon=1;
   for(let j=0;j<basis.length;j++){
     const p=basis[j],i=j*16;
     this.planeData.set([p.x,p.y,p.z,p.k,p.xx,p.yx,p.zx,p.factor,
       p.xz,p.yz,p.zz,p.diameter,p.transmission,0,0,0],i);
     if(Number.isInteger(p.k))last[p.k]=j;
     horizon=Math.max(horizon,Math.abs(p.z)+10.6*(Math.abs(p.zx)+Math.abs(p.zz)));
   }
   const top=capView(v);
   const goal=top?resolutionFor(v,quick):quick?12:Math.min(320,Math.max(36,resolutionFor(v)*2));
   if(!quick&&!selected)ink.projected={view,goal};
   let arr=this.rays,len=0,count=0;
   const order=ink.paths.slice().sort((a,b)=>
     v.ay*((a.row.x-b.row.x)*v.ax+(a.row.z-b.row.z)*v.bx));
   for(const {row} of order){
     const push=(x,z,end,tag,opacity,rgb,size)=>{
       if(len+12>arr.length){
         const bigger=new Float32Array(arr.length*2+12);bigger.set(arr);arr=this.rays=bigger;
       }
       arr[len++]=row.x;arr[len++]=row.z;arr[len++]=x*STONE*.5;arr[len++]=z*STONE*.5;
       arr[len++]=last[end];arr[len++]=tag;arr[len++]=opacity;arr[len++]=row.count===1?1:0;
       arr[len++]=rgb[0];arr[len++]=rgb[1];arr[len++]=rgb[2];arr[len++]=size;
       count++;
     };
     if(top){
       visibleCaps(row,basis.at(-1),this.w,this.h,goal,(U,V,x,z,end,rgb,opacity,j,length)=>{
         push(x,z,end,(j*.61803398875+row.w*.73107+end*.10919)%1,opacity,rgb,length);
       });
       continue;
     }
     if(!selected&&!inWindow(row,basis,this.w,this.h))continue;
     const samples=samplesFor(row,goal).list;
     for(const s of samples)push(s.x,s.z,s.end,s.tag,s.opacity,s.rgb,samples.length);
   }
   ink.sampleCount=count;
   g.bindFramebuffer(g.FRAMEBUFFER,target.fb);g.viewport(0,0,this.w,this.h);
   g.clearColor(0,0,0,0);g.clearDepth(1);g.depthMask(true);
   g.clear(g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT);
   g.enable(g.DEPTH_TEST);g.depthFunc(g.LEQUAL);
   g.enable(g.BLEND);g.blendFunc(g.ONE,g.ONE_MINUS_SRC_ALPHA);
   g.activeTexture(g.TEXTURE0);g.bindTexture(g.TEXTURE_2D,this.axes);
   g.texSubImage2D(g.TEXTURE_2D,0,0,0,4,basis.length,g.RGBA,g.FLOAT,this.planeData);
   g.useProgram(this.needle);
   g.uniform2f(a.screen,2/this.w,2/this.h);
   g.uniform3f(a.view,v.by,px,1/horizon);
   g.uniform1i(a.planes,0);
   g.bindVertexArray(this.geometry);g.bindBuffer(g.ARRAY_BUFFER,this.vertex);
   if(len)g.bufferData(g.ARRAY_BUFFER,arr,g.DYNAMIC_DRAW,0,len);
   g.uniform1i(a.tips,0);
   if(count&&!top)g.drawArraysInstanced(g.TRIANGLE_STRIP,0,basis.length*2,count);
   if(count&&v.by>.065){
     g.uniform1i(a.tips,1);
     g.drawArraysInstanced(g.TRIANGLE_STRIP,0,4,count);
   }
   g.bindVertexArray(null);g.bindFramebuffer(g.FRAMEBUFFER,null);
   g.bindTexture(g.TEXTURE_2D,target.rgb);g.generateMipmap(g.TEXTURE_2D);
 }
 paint(time,selected){
   if(!this.active)return false;
   const {gl:g,b}=this;
   g.bindFramebuffer(g.FRAMEBUFFER,null);g.viewport(0,0,this.w,this.h);
   g.clearColor(0,0,0,0);g.clear(g.COLOR_BUFFER_BIT);
   g.useProgram(this.finish);g.disable(g.DEPTH_TEST);g.enable(g.BLEND);
   g.blendFunc(g.ONE,g.ONE_MINUS_SRC_ALPHA);
   g.uniform1i(b.lightMap,0);g.uniform1i(b.positionMap,1);
   for(let slot=0;slot<=(selected?1:0);slot++){
     const frame=this.frames[slot];
     if(!frame)continue;
     g.activeTexture(g.TEXTURE0);g.bindTexture(g.TEXTURE_2D,frame.rgb);
     g.activeTexture(g.TEXTURE1);g.bindTexture(g.TEXTURE_2D,frame.stats);
     g.uniform4f(b.sweep,time*.00044%1,motion?(slot?1:.82):0,selected&&!slot?.123:1,0);
     g.drawArrays(g.TRIANGLES,0,3);
   }
   return true;
 }
}
