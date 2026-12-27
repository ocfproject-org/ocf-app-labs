// An alpine lake. The same angular coordinates drive both the night sky and
// its reflection, displaced below the horizon by longitudinal ripples.
const renderSky=(()=>{
 const use=program(quadVS,`
   in vec2 clip;
   out vec4 pixel;
   uniform float aspect,time,yaw,pitch,energy,prism;
   uniform vec3 tint;
   uniform sampler2D texField;
   vec3 rand3(vec2 p){
     vec3 q=fract(p.xyx*vec3(.1031,.1136,.0973));
     q+=dot(q,q.yzx+19.19);
     return fract((q.xxy+q.yzz)*q.zyx);
   }
   float stars(vec2 a,float s){
     vec2 q=s*a;
     vec3 n=rand3(floor(q));
     float d=length(fract(q)-(.15+.7*n.xy));
     float sparkle=.64+.34*cos(time*(.26+n.y)+n.x*45.);
     return smoothstep(.78,1.,n.z)*sparkle*(1.-smoothstep(0.,.018+.0014*s,d));
   }
   vec3 lights(vec2 q,float k){
     float t=time*.105+k*5.;
     float x=q.x*(1.+.25*k);
     float arch=.28+.1*k+.071*sin(x*6.4+t)+.044*sin(11.*x-t*.7)+.045*sin(x*4.+t*.8);
     float y=q.y-arch;
     float u=x-.19*y+.056*sin(x*12.+t)+.027*sin(21.*x-1.4*t);
     vec4 rays=texture(texField,vec2(u*.67+.054*t,y*.032-.05*t+.33*k));
     float filament=.19+.61*rays.r+.29*rays.g;
     float band=smoothstep(-.055,.048,y)*exp(-max(y,0.)*6.1);
     float sheen=exp(-abs(y)*9.)*.28;
     float weight=.54+.46*sin(x*5.5+t);
     vec3 base=mix(vec3(.04,1.,.64),vec3(.18,.49,1.),k);
     if(prism>.5)base=.54+.45*cos(4.3*x+vec3(.25,-1.84,2.34));
     else base=mix(base,tint,energy);
     vec3 col=mix(base,vec3(.64,.23,.92),smoothstep(.06,.30,y)*(.94-.53*energy));
     return col*(band*filament*filament*1.3+sheen)*(.43+.55*weight);
   }
   void main(){
     vec2 a=clip*vec2(aspect,1.)*.54*pow(min(aspect,1.),-.36);
     a+=vec2(yaw,pitch+.145);
     bool lake=a.y<0.;
     vec2 q=vec2(a.x,abs(a.y));
     vec4 ripple=texture(texField,vec2(q.x*.35,q.y*4.+time*.07));
     if(lake)q+=((ripple.ra-.5)*vec2(.064,.18)+.021*sin(q.y*433.+time*1.6))*smoothstep(.0,.37,q.y);
     vec4 neb=texture(texField,q*vec2(.43,.88)+time*.0003);
     vec3 c=mix(vec3(.29,.37,.62),vec3(.025,.036,.117),smoothstep(.0,.51,q.y));
     float belt=exp(-abs(q.y-.44-.29*q.x)*6.);
     c+=neb.r*neb.r*vec3(.34,.2,.45)*belt;
     c+=lights(q,1.)*.84+lights(q,0.);
     c+=(stars(q,38.)+stars(q,92.)*.72)*vec3(.97,1.,1.22);
     float m=length(q-vec2(-.17,.219));
     c+=vec3(.94,.95,.87)*(.006/(.028+m)+.78*(1.-smoothstep(.023,.025,m)));
     for(int i=0;i<3;i++){
       float k=float(i),x=q.x+.87*k;
       vec4 peaks=texture(texField,vec2(x*.51,.26*k+.21));
       float r=.028+.058*peaks.r+.043*peaks.b+(.19+.08*cos(15.*x))*abs(q.x);
       r*=1.-k*.25;
       vec3 rock=mix(vec3(.115,.172,.292),vec3(.012,.039,.096),k*.5);
       rock+=vec3(.17,.22,.32)*(1.-smoothstep(.0,.03,abs(q.y-r)))*smoothstep(.51,.87,neb.r);
       c=mix(c,rock,smoothstep(-.001,.002,r-q.y));
     }
     if(lake){
       c*=.61+.29*ripple.r;
       c+=vec3(.085,.166,.225)*smoothstep(.38,.92,ripple.g)*smoothstep(.03,.45,-a.y);
     }
     c+=vec3(.10,.11,.16)*exp(-abs(a.y)*56.);
     pixel=vec4(c*(1.-.135*dot(clip,clip)),1.);
   }`);
 return s=>{
   gl.disable(gl.DEPTH_TEST);gl.disable(gl.BLEND);gl.disable(gl.CULL_FACE);
   use({texField:0,aspect:s.aspect,time:s.t,yaw:s.yaw,pitch:s.pitch,tint:s.tint,energy:s.mix,prism:s.rainbow?1:0});
   screen();
 };
})();
