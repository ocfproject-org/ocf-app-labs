// Sea caves and the waterfall grotto share one local-coordinate rock and water renderer.
// Positive Z points along the path. Every primitive has its own wrap origin, so
// triangles stay intact when scenery recycles behind the camera.
const renderFalls=(()=>{
 const vsrc=`
 layout(location=0)in vec3 a;
 layout(location=1)in vec3 tint;
 layout(location=2)in vec4 meta;
 layout(location=3)in vec2 uv;
 out vec3 p,base;
 out vec2 st;
 out float kind,light;
 uniform float travel,time,aspect,yaw,pitch,fov,walk,camH,camX,wrap;
 void main(){
   vec3 q=a;
   float dz=mod(meta.y-travel+9.,64.)-9.;
   if(wrap>.5)q.z+=dz-meta.y;
   if(meta.x==2.)q.x+=.032*sin(a.y*2.6+a.z+time*1.22);
   if(meta.x==3.)q.z+=.063*sin(uv.y*6.-time*4.+uv.x*4.);
   vec3 v=q-vec3(camX,camH,0.);
   float c=cos(yaw),s=sin(yaw);
   v.xz=mat2(c,s,-s,c)*v.xz;
   c=cos(pitch);s=sin(pitch);
   v.yz=mat2(c,s,-s,c)*v.yz;
   gl_Position=vec4(v.x*fov/aspect,v.y*fov,v.z*1.002-.1,v.z);
   p=vec3(q.xy,q.z+travel);base=tint;st=uv;kind=meta.x;light=meta.z;
 }`;
 const common=`
 uniform sampler2D texCloud;
 uniform float time,aspect,yaw,pitch,fov,walk,travel,camH,camX,prism,amount,theme,crossing;
 uniform vec3 dye;
 const float kTau=6.283185307;
 vec3 rainbow(float k){
   vec3 bands=clamp(abs(mod(6.*k+vec3(0.,4.,2.),6.)-3.)-1.,0.,1.);
   return mix(vec3(.12),vec3(1.),bands);
 }
 vec3 tone(float x){
   if(prism>.5)return rainbow(.825*clamp(x,0.,1.));
   return mix(vec3(.28,.91,1.),dye,amount);
 }
 float hash(vec2 p){
   vec3 q=fract(p.xyx*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);
 }
 vec3 fog(){
   return mix(vec3(.48,.83,.82),vec3(.064,.215,.26),walk);
 }
 float path(float z){return .65*sin(z*.09817477)+.54*sin(z*.19634954);}
 `;
 const backdrop=program(quadVS,common+`
 in vec2 clip;out vec4 frag;
 void main(){
   vec3 ray=normalize(vec3(clip.x*aspect,clip.y,fov));
   ray.yz=mat2(cos(pitch),-sin(pitch),sin(pitch),cos(pitch))*ray.yz;
   ray.xz=mat2(cos(yaw),-sin(yaw),sin(yaw),cos(yaw))*ray.xz;
   vec2 q=ray.xy;
   vec4 n=texture(texCloud,q*.24+vec2(time*.001,.38));
   vec3 c=mix(vec3(.96,1.,.84),vec3(.12,.60,.76),smoothstep(.06,.71,q.y));
   c=mix(c,vec3(1.,.99,.94),smoothstep(.4,.95,n.r)*.6);
   float d=length(q-vec2(.21,.46));
   c+=vec3(1.,.73,.38)*.06/(.04+d);
   c=mix(c,fog()*(1.35+.32*n.b-.85*length(q)),walk);
   frag=vec4(c,1.);
 }`);
 const opaque=program(vsrc,common+`
 in vec3 p,base;in vec2 st;in float kind,light;
 out vec4 frag;
 float sat(float x){return clamp(x,0.,1.);}
 void main(){
   vec3 eye=vec3(camX,camH,travel);
   vec3 rel=p-eye;
   float dep=length(rel),z=p.z;
   vec3 dir=rel/dep;
   vec3 N=normalize(cross(dFdx(p),dFdy(p)));
   if(dot(N,dir)>0.)N=-N;
   vec3 c=base;
   float caustic=.5+.5*sin(z*.785398+1.);
   vec3 cyan=prism>.5?vec3(.41,.76,.98):tone(.5);
   if(kind<.5){
     vec2 uv=(abs(N.y)>.68?p.xz:abs(N.x)>.7?p.zy:p.xy)*.25;
     vec4 n=texture(texCloud,uv);
     vec4 grain=texture(texCloud,uv*2.+.05*n.zx);
     float stone=.75+.23*n.r+.19*grain.a;
     float vein=sin(19.*p.y+10.*n.b+4.*grain.g);
     stone+=.038*vein;
     float l=.49+.39*max(0.,dot(N,normalize(vec3(.43,1.,.55))))+.21*N.y;
     float moss=smoothstep(.28,.65,N.y*.57+n.r*.52+grain.g*.23-.32);
     vec3 plant=mix(vec3(.33,.53,.16),vec3(.035,.221,.169),walk);
     c=mix(c,plant*(.7+.35*n.a),moss);
     c*=l*stone;
     float bounce=exp(-1.2*abs(p.y))*max(0.,.6-N.y);
     c+=cyan*bounce*.18;
     if(walk>.5){
       float wet=.5+.5*sin(8.*n.r+14.*grain.r+time*.85);
       c*=.67+.37*caustic;
       c+=cyan*(.04+.15*wet*wet*wet)*max(0.,1.-abs(p.y)*.68);
       c+=vec3(.18,.31,.31)*caustic*max(.0,N.y)*smoothstep(.3,.86,grain.r);
     }else{
       c+=vec3(.27,.31,.11)*smoothstep(2.,8.,p.y)*n.b;
       c*=.65+.35*smoothstep(.0,.6,p.y);
     }
   }else if(kind<1.5){
     // The stone ribbon through the cave is continuous across the 64 m wrap.
     float x=abs(p.x-path(p.z));
     vec4 n=texture(texCloud,p.xz*.25);
     vec4 d=texture(texCloud,p.xz*1.00);
     float lightwell=.5+.45*cos(z*.392699-.4)+.13*n.g;
     float wet=.18*pow(n.r,3.);
     float rim=smoothstep(.76,1.38,x+.19*n.r);
     float stepLine=smoothstep(.45,.498,abs(fract(z*.875+n.r*.105)-.5));
     c=mix(vec3(.245,.31,.32),vec3(.048,.13,.145),rim);
     c*=(.50+.55*n.r+.19*d.a-.18*stepLine)*(.50+.72*lightwell);
     c+=cyan*(wet+.053)*lightwell+vec3(.12,.11,.08)*pow(d.a,3.);
   }else if(kind<2.5){
     float upper=smoothstep(.1,8.,p.y);
     c*=.53+.46*light+.27*upper;
     c+=vec3(.17,.2,.035)*smoothstep(.94,1.,light)*upper;
     c*=1.-.23*walk;
   }else if(kind<3.5){
     // Long filament bundles split and fall, then fan outward near impact.
     float x=st.x;
     float y=clamp(st.y,.0001,1.);
     
     vec2 uv=vec2(x*2.6+.015*sin(y*6.4+time*1.5)+.007*cos(31.*x-y*6.+time*2.),y);
     float v=sqrt(max(y,.0001))-.425*time;
     vec4 n=texture(texCloud,vec2(x*.88+.012*sin(y*8.+time),.053*v));
     vec4 l=texture(texCloud,vec2(uv.x+.032*n.r,v*.22));
     vec4 w=texture(texCloud,vec2(x*.38,.33*v));
     float edge=min(x,1.-x);
     float foam=pow(smoothstep(.70,1.0,y),2.);
     float mass=smoothstep(.03,.13,edge+.085*(n.g-.5));
     float stripe=.065+.63*l.g+.53*n.r+.097*sin(uv.x*194.+n.b+x*66.);
     stripe+=.17*sin(18.*l.b+v*23.+x*8.)*smoothstep(.19,.85,l.g);
     vec3 stream=tone(walk>.5?x:.5+p.x/6.0);
     float sparkle=smoothstep(.67,.93,l.r*.51+l.g*.45+n.r*.26);
     c=stream*(.46+.64*stripe+.16*w.g)+.21*stripe;
     c=mix(c,vec3(.9,1.,1.),.62*sparkle+.32*foam+.22*smoothstep(.73,.97,n.r));
     float density=mass*(.22+.66*stripe+.34*foam+.18*w.g);
     float beyond=1.-smoothstep(19.,42.,dep);
     frag=vec4(c,sat(density*light)*beyond*smoothstep(.06,.92,dep));return;
   }else if(kind<4.5){
     // Perspective ripples, shallow stones, the reflected curtain and splash rings.
     vec2 xz=p.xz;
     vec4 n=texture(texCloud,xz*.125+vec2(.02,.035)*time);
     vec4 r=texture(texCloud,xz*vec2(.34,.875)+n.rg*.12+vec2(-.041,.072)*time);
     float rip=sin(11.*n.r+r.g*5.+n.g*5.);
     float foot=walk>.5?mod(p.z+8.,16.)-8.:p.z-10.3;
     float waver=(n.r-.5)*1.05+(r.g-.5)*.65;
     float fallX=crossing>.5?path(p.z):walk>.5?3.56:0.;
     float u=(p.x-fallX+waver)/(walk>.5?3.9:7.4)+.5;
     vec3 reflected=tone(u);
     float spread=1.-smoothstep(.41,.61,abs(u-.5));
     float loss=walk>.5?exp(-abs(foot)*.38):exp(-abs(foot)*.2);
     float crest=pow(.5+.5*rip,9.);
     c=mix(vec3(.015,.32,.32),vec3(.015,.055,.12),walk);
     c+=cyan*(.09+.12*n.r+.10*r.g)*(.8-.35*walk);
     c+=reflected*spread*loss*(.22+.58*r.r+.29*crest);
     float fres=pow(1.-sat(abs(dir.y)),4.);
     c+=mix(vec3(.42,.55,.53),vec3(.05,.095,.12),walk)*fres*r.g;
     c+=vec3(.52,.8,.8)*smoothstep(.59,.87,r.g)*crest;
     float pool=length(vec2(max(0.,abs(u-.5)-.31)*5.,foot))+.36*waver;
     c=mix(c,vec3(.88,1.,.98),.87*(1.-smoothstep(.1,1.3,pool))*(.64+.65*r.r));
     c+=vec3(.23,.45,.44)*smoothstep(.55,.98,sin(pool*15.-time*3.+1.4*n.r))*exp(-1.05*pool);
   }else if(kind<5.5){
     float glint=pow(.5+.5*sin(dot(N,vec3(15.,28.,12.))+time*.50),4.);
     c=mix(base,cyan,.55)*(.24+.43*abs(N.y)+.54*light+.14*N.x)+.025;
     c+=vec3(.17,.30,.31)*glint+.23*cyan*smoothstep(.57,.94,p.y);
   }else{
     vec2 xy=st*2.-1.;
     float glow=exp(-3.32*dot(xy,xy))*(1.-smoothstep(.64,1.,length(xy)));
     frag=vec4(base*glow*light,1.);return;
   }
   float haze=1.-exp(-max(0.,dep-1.)*(.024+.023*walk));
   haze=max(haze,smoothstep(29.,46.,dep));
   c=mix(c,fog(),haze);
   float bloom=pow(max(0.,dot(dir,normalize(vec3(.21,.41,1.)))),12.);
   c+=mix(vec3(.29,.21,.095),vec3(.035,.056,.052),walk)*bloom;
   frag=vec4(c,1.);
 }`);

 const trail=z=>.65*sin(z*PI/32)+.54*sin(z*PI/16);
 function build(id){
   const cave=id!=='falls',cross=id==='passage';
   const rnd=rng(cave?2776:8723),j=()=>rnd()-.5;
   const layer=[[],[],[]];
   let list=layer[0],style;
   function set(code,center,c,brightness=1){
     list=layer[code===3?1:code===6?2:0];
     style=[...c,code,center,brightness,0];
   }
   function v(a,u=0,w=0){list.push(...a,...style,u,w);}
   function tri(a,b,c){v(a);v(b);v(c);}
   function quad(a,b,c,d,l=0,t=0,r=1,h=1){
     v(a,l,t);v(b,r,t);v(c,r,h);v(c,r,h);v(d,l,h);v(a,l,t);
   }
   function rock(x,y,z,rx,ry,rz,c,crystal=false,slant=0){
     set(crystal&&ry>0?5:0,z,c,rnd());
     let prev;
     const cuts=crystal?5:7,angle=rnd()*TAU;
     const radii=Array.from({length:cuts},()=>1+.31*j());
     for(const [f,r] of (crystal?[[-1,.5],[.57,.88],[1,0]]:[[-1,.64],[-.36,1],[.53,.91],[.9,.62],[1,0]])){
       const row=radii.map((b,i)=>{
         let a=i*TAU/cuts+angle+.15*f;
         return [x+rx*r*b*cos(a)+slant*f,y+ry*(f+.19*r*j()),z+rz*r*b*sin(a)];
       });
       if(prev)for(let i=0;i<cuts;i++){
         const k=(i+1)%cuts;
         tri(prev[i],prev[k],row[k]);if(r>0)tri(prev[i],row[k],row[i]);
       }
       prev=row;
     }
   }
   function growth(x,y,z,size,count,drop=false){
     const a0=rnd()*TAU;
     for(let n=0;n<count;n++){
       const h=size*(.6+.8*rnd()),az=a0+2.39*n;
       const a=[x,y,z],b=[x+cos(az)*h*.55,y+h*.54,z+h*sin(az)*.44];
       const w=h*(.052+.099*rnd()),e=[b[0]+h*.32*cos(az),y+h*(.34+.55*rnd()),b[2]+.28*h*sin(az)];
       if(drop){
         b[1]=y-h*.44;e[1]=y-h*1.4;
       }
       const l=[b[0]+w*sin(az),b[1],b[2]-w*cos(az)];
       const r=[b[0]-w*sin(az),b[1],b[2]+w*cos(az)];
       const peak=[b[0],b[1]+.064*h,b[2]];
       const val=rnd();
       set(2,z,cave?[.03+.08*val,.31+.25*val,.26+.17*val]:[.109+.35*val,.36+.38*val,.125+.105*val],val);
       tri(a,l,peak);tri(l,e,peak);style[5]*=.48;tri(a,r,peak);tri(r,e,peak);
     }
   }
   function veil(x,top,z,width,depth,alpha){
     const segment=(i,k)=>{
       const u=i/36,f=k/8;
       return [x+(u-.5)*width*(.86+.18*f)+.038*sin(60*u)*f,
         top-(top+.16)*f,z+depth+.59*Math.sqrt(f)+.16*sin(17*u)+.033*cos(59*u)];
     };
     set(3,z,[1,1,1],alpha);
     for(let i=0;i<36;i++)for(let k=0;k<8;k++)
       quad(segment(i,k),segment(i+1,k),segment(i+1,k+1),segment(i,k+1),i/36,k/8,(i+1)/36,(k+1)/8);
     // Small clouds of mist over the impact line.
     for(let i=0;i<30;i++){
       let a=x+j()*width,b=.02+rnd()*.37,c=z+.42+.7*j();
       let w=.54+rnd()*.86;
       set(6,z,[.52,.84,.95],.104);
       quad([a-w,b-.4*w,c],[a+w,b-.4*w,c],[a+w,b+.53*w,c],[a-w,b+.53*w,c]);
     }
   }
   if(cave){
     for(let i=0;i<64;i++){
       const z=i+.5;
       const pathPt=(a,k)=>[trail(a)+k*(1.31+.11*cos(a*PI/8)+.05*sin(a*PI)),.15+.052*sin(a*PI/8)-.105*(k**4),a];
       for(let t=0;t<4;t++){
         const a=i+t*.25,b=a+.25;
         set(1,z,[.3,.36,.37]);
         for(let h=-1;h<1;h+=.25)quad(pathPt(a,h),pathPt(b,h),pathPt(b,h+.25),pathPt(a,h+.25));
         for(const f of [-1,1])quad(pathPt(a,f),pathPt(b,f),[pathPt(b,f)[0],-.13,b],[pathPt(a,f)[0],-.13,a]);
       }
       set(4,z,[0,0,0]);
       quad([-11,0,i],[11,0,i],[11,0,i+1],[-11,0,i+1]);
       for(const sign of [-1,1]){
         const x=trail(z)+(4.84+.46*sin(z*.981748)+rnd())*sign;
         const shade=()=>[.106+.064*rnd(),.184+.116*rnd(),.238+.117*rnd()];
         rock(x,2.72,z,1.64+rnd(),3.4,2.02,shade(),false,.46*sign);
         if(sign===-1||cross)rock(x*.75,.44,z,1.04,1.47*rnd(),1.36,shade());
         rock(x*.36,6.45,z,4.26,1.4+rnd(),2.37,shade());
         rock(trail(z)+sign*(.69+rnd()*2.5),5.39,z,.24+rnd()*.52,-(1.8*rnd()+.63),.33+rnd()*.37,shade(),true);
         if(i%2===0){
           const px=trail(z)+sign*(1.9+.54*rnd());
           rock(px,.015,z,.58,.44,.47,shade());
           for(let k=0;k<4;k++)rock(px+.43*j(),.34,z+.31*j(),.08+.12*rnd(),.22+.61*rnd(),.148,[.055,.4+.33*rnd(),.71],true,.24*j());
           growth(px,.26,z,.44,12);
         }
         if(sign<0||cross)growth(x*.71,3.88,z,1.18,5,true);
         for(let k=0;k<5;k++){
           let px=trail(z)+sign*(1.19+.19*rnd());
           let d=.035+.06*rnd();
           rock(px,.069,z+j(),d,.12*rnd(),d,shade());
         }
       }
     }
     for(let z=0;z<64;z+=16){
       const center=cross?trail(z):3.17;
       if(cross){
         rock(center,4.96,z,3.99,1.04,1.08,[.079,.18,.23]);
         for(const f of [-1,1])rock(center+f*2.68,2.14,z,1.08,3.03,.89,[.15,.24,.29]);
       }
       veil(center,4.69,z,cross?4.07:2.47,0,cross?.85:.92);
     }
   }else{
     set(4,7,[0,0,0]);quad([-33,0,-6],[33,0,-6],[33,0,36],[-33,0,36]);
     const shale=()=>lerp([.095,.18,.23],[.355,.426,.39],rnd());
     // A stepped horseshoe of dark basalt backed by a second tree line.
     for(let k=0;k<58;k++){
       let x=-17+.595*k,z=11.42+1.46*rnd();
       const high=6.1+.35*j()+max(0,abs(x)-3.08)*.76;
       rock(x,high/2-.38,z,1.58,high/2+.45,.95+rnd()*.62,shale(),false,-.14*x);
       for(let h=0;h<4;h++)growth(x,high-.18,z+j(),1.1+rnd(),14);
       if(abs(x)>3.1){
         for(let h=0;h<3;h++){
           let a=x+.58*j(),b=high-.45-rnd()*2.5;
           rock(a,b*.5,z-1.2,1.18,b*.64,1.32,shale());
           growth(a,b,z-2,1.45,12,true);growth(a,b+.095,z-1.71,.95,11);
         }
       }
     }
     for(const f of [-1,1]){
       for(let k=0;k<26;k++){
         const z=-1+k*.43,x=f*(2.83+.086*z+1.16*rnd());
         let h=.72+1.65*rnd();
         rock(x,.16,z,.52+.72*rnd(),h,.87,shale());
         rock(x+f*2,2.94,z,1.72,3.41,1.26,shale());
         growth(x,h*.95,z,.78,13);growth(x-f*.44,.59,z,.9,16);
         growth(x+f*.31,5.6,z,1.16,9,true);
         for(let i=0;i<3;i++){
           let a=x-f*(1.2*rnd()+.45);
           rock(a,.02,z,.16+.34*rnd(),.39*rnd(),.39,shale());
           if(i===0)growth(a,.1,z,.44,7);
         }
       }
     }
     veil(.05,6.36,10.74,6.98,.03,.93);
     veil(-.4,6.32,10.05,5.55,-.06,.9);
     veil(-2.7,5.37,9.33,1.67,.1,.76);
     veil(2.68,4.9,9.68,1.56,-.05,.87);
   }
   return layer.map(arr=>{
     const vao=gl.createVertexArray();gl.bindVertexArray(vao);
     const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);
     gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(arr),gl.STATIC_DRAW);
     let offset=0;
     [3,3,4,2].forEach((sz,i)=>{gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,sz,gl.FLOAT,false,48,offset);offset+=sz*4;});
     gl.bindVertexArray(null);
     return {vao,count:arr.length/12};
   });
 }
 const store={};
 return s=>{
   const cave=s.id!=='falls';
   const batch=store[s.id]??=build(s.id);
   const z=cave?(s.dist%64)+4:0;
   const yaw=s.yaw+(cave?Math.atan((trail(z+5)-trail(z))/5):0);
   const args={travel:z,time:s.t,yaw,pitch:(cave?-.057:.079)+s.pitch,
     fov:(cave?1.36:1.73)*Math.min(1,Math.pow(s.aspect,.71)),aspect:s.aspect,
     walk:cave?1:0,wrap:cave?1:0,camH:1.61+s.bob,camX:(cave?trail(z):0)+s.sway,
     dye:s.tint,prism:s.rainbow?1:0,amount:s.mix,crossing:s.id==='passage'?1:0,texCloud:0};
   gl.disable(gl.CULL_FACE);gl.disable(gl.DEPTH_TEST);gl.disable(gl.BLEND);
   backdrop(args);screen();
   gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LESS);gl.depthMask(true);gl.clear(gl.DEPTH_BUFFER_BIT);
   opaque(args);
   batch.forEach(({vao,count},i)=>{
     if(i>0){
       gl.enable(gl.BLEND);gl.depthMask(false);
       gl.blendFunc(i===2?gl.ONE:gl.SRC_ALPHA,i===2?gl.ONE:gl.ONE_MINUS_SRC_ALPHA);
     }
     gl.bindVertexArray(vao);gl.drawArrays(gl.TRIANGLES,0,count);
   });
   gl.bindVertexArray(null);gl.depthMask(true);gl.disable(gl.DEPTH_TEST);gl.disable(gl.BLEND);
 };
})();
