// One coastal world, with a seated outlook or forward travel along the strand.
// +X runs uphill from the water, +Z runs alongshore. Distances are in metres.
const renderSea=(()=>{
  const shared=`
uniform vec3 eye,front,rightDir,upDir,sunDir,tint;
uniform vec2 halfView;
uniform float clock,energy;
uniform sampler2D texField;
const vec3 zenith=vec3(.105,.355,.517);
const vec3 sandGlow=vec3(1.,.687,.414);
const vec3 marine=vec3(.136,.443,.516);
const vec3 horizon=vec3(.98,.754,.614);
float sat(float a){return clamp(a,0.,1.);}
float sq(float a){return a*a;}
vec3 aura(vec3 base,float w){
  return mix(base,(.13+1.12*tint)*(.2+.9*max(base.r,base.b)),energy*w);
}
vec4 at(vec2 uv){return textureLod(texField,uv,0.);}
vec4 projectPoint(vec3 world){
  vec3 p=world-eye;
  float z=dot(front,p);
  return vec4(vec2(dot(p,rightDir),dot(p,upDir))/halfView,z*1.00046-.32,z);
}
vec3 skyLight(vec3 ray){
  float h=max(0.,ray.y);
  float dist=length(ray-sunDir);
  float warmth=exp(-1.73*dist);
  vec3 edge=mix(vec3(.82,.68,.68),vec3(1.,.728,.389),warmth);
  vec3 color=mix(edge,vec3(.331,.572,.656),smoothstep(.025,.43,h));
  color=mix(color,zenith,smoothstep(.29,.87,h));
  color+=vec3(.18,.078,.007)*exp(-6.*h);
  color+=vec3(.186,.077,.028)*warmth;
  color+=vec3(.197,.232,.102)*exp(-8.*dist);
  return aura(color,.52+.25*warmth);
}`;
  const sky=program(quadVS,shared+`
in vec2 clip;
out vec4 frag;

// Scattered cirrus above the sun, and lower, more sharply lit cloud banks.
vec3 heavens(vec3 ray){
  vec3 c=skyLight(ray);
  float h=max(ray.y,0.);
  float sun=length(ray-sunDir);
  vec2 uv=ray.xz/(h+.145);
  vec2 wind=vec2(clock*.0025,.00031*clock);
  vec2 v=.145*uv+wind;
  vec4 base=at(v*.375+.1);
  vec4 m=at(v+vec2(.027,.05)*base.gr);
  vec4 p=at(v*2.31+.052*base.rg);
  vec4 fine=at(v*5.4+.025*m.rb);
  float field=.64*base.g+.78*m.r+.39*p.g+.13*fine.g;
  float cover=smoothstep(.92,1.42,field);
  cover*=smoothstep(-.04,.086,h)*(1.-smoothstep(.27,.55,h));
  vec3 glow=mix(vec3(.93,.59,.443),vec3(1.,.862,.57),exp(-sun*3.5));
  vec3 shade=mix(vec3(.432,.38,.46),vec3(.74,.518,.448),exp(-sun*2.8));
  vec3 clouds=mix(glow,shade,smoothstep(.85,1.33,field));
  clouds+=.056*(p.b+m.a-1.);
  c=mix(c,aura(clouds,.46),cover*.83);
  // Higher ribbons retain a cool shadow on the far side of the sky.
  vec2 high=vec2(v.x-.37*v.y,v.y*.77)+.25*base.rg+.63*wind;
  float whisp=.79*at(high*.46).b+.5*at(high*.81).r+.14*m.g;
  c=mix(c,aura(vec3(1.,.775,.677),.42),.48*smoothstep(.75,1.33,whisp)*smoothstep(.135,.45,h));
  c+=aura(vec3(.17,.073,.013),.61)*(1.-cover*.53)*exp(-sun*5.4);
  c+=vec3(.108,.116,.053)*exp(-sun*14.);
  c+=vec3(0.,.1,.44)*exp(-sun*38.);
  // Keep the solar disk luminous even when violet or deep red is selected.
  c=mix(c,mix(vec3(1.,.999,.9),vec3(1.),energy),
         1.-smoothstep(.027,.030,sun));
  return c;
}

float bird(vec2 p,float size,float seed){
  float wave=clock*1.95+seed;
  vec2 d=p/size;
  float r=abs(d.x);
  float roll=sin(.55*clock+seed);
  float arc=sin(min(1.,r)*2.66)*.25+(.12+.127*sin(wave))*r+d.x*roll*.17;
  
  return (1.-smoothstep(.035,.133,abs(d.y-arc)*(.78+.55*r)))*(1.-smoothstep(.68,1.,r));
}
void main(){
  vec3 ray=normalize(front+rightDir*clip.x*halfView.x+upDir*clip.y*halfView.y);
  vec3 skyColor=heavens(ray);
  float az=atan(ray.x,ray.z);
  // Two receding headlands and distant offshore rocks.
  float shore=smoothstep(-.128,.37,ray.x);
  float island=exp(-sq((az+2.215)/.197))*.064+
               exp(-sq((az+2.04)/.069))*.022+
               exp(-sq((az+.807)/.144))*.046;
  vec4 farN=at(vec2(az*.51,.067));
  vec4 nearN=at(vec2(az*.29,.33));
  float back=(.124*shore+island)*(.43+.43*farN.r+.175*farN.a);
  vec4 cliff=at(vec2(az*.574-.1*ray.y,ray.y*1.21));
  vec4 crag=at(vec2(az*2.2+ray.y*.8,ray.y*1.34));
  float rocks=(cliff.g+crag.a-.93);
  float banks=exp(-sq((az+2.138)/.086))*.035+exp(-sq((az+.724)/.09))*.027;
  back=max(back,banks);
  float head=shore*(.032+.028*nearN.r+.058*nearN.b-.012*nearN.a);
  head=max(head,banks*(.75+.24*nearN.r));
  float aa=max(.0007,fwidth(ray.y));
  vec3 color=mix(skyColor,aura(vec3(.61,.51,.505),.20)+.044*farN.b+.07*rocks+.086*exp(-abs(ray.y)*38.),
                 smoothstep(0.,aa,back-ray.y)*smoothstep(.001,.006,back));
  vec3 pine=mix(vec3(.409,.393,.40),vec3(.253,.315,.328),smoothstep(.01,.13,ray.y));
  pine+=.075*(nearN.a+nearN.r-.77)+.092*rocks+.086*exp(-abs(ray.y)*46.);
  color=mix(color,pine,smoothstep(0.,aa,head-ray.y)*smoothstep(.001,.007,head));
  // Slowly banking swifts glide over open water, beyond the line of surf.
  float side=atan(sunDir.x,sunDir.z);
  vec2 flight=vec2(az-side-.235-.53*sin(.039*clock-.21),ray.y-.199-.034*cos(.089*clock));
  if(abs(flight.x)<.20 && abs(flight.y)<.16){
    float wings=bird(flight,.025,.34);
    wings+=bird(flight+vec2(.066,-.043+.01*sin(.19*clock)),.018,2.6);
    wings+=bird(flight+vec2(.101,.013-.019*cos(.26*clock)),.014,1.65);
    color=mix(color,vec3(.132,.175,.205),sat(wings)*.83);
  }
  if(ray.y<.0009)color=mix(color,aura(vec3(.42,.536,.558),.27),smoothstep(-.0009,.0,-ray.y));
  frag=vec4(color,1.);
}`);

  // Screen-adaptive grid. A single height field joins sand and water, including
  // the stretched tongue of swash, so the advancing edge never reveals a seam.
  const surface=program(shared+`
layout(location=0) in vec2 coord;
out vec3 point;
out vec4 info;
out vec3 detail;
vec2 swell(vec2 p,float t,out float height,out float comb){
  vec2 q=p;
  vec4 f=at(.019*p+vec2(t*.0041,.17));
  float breaker=1.06*q.x-.14*q.y-t*1.15+1.34*f.b;
  float outer=.69*q.x+.22*q.y-.97*t+f.r;
  float wave=sin(breaker);
  float crest=pow(max(0.,.5+.5*wave),5.);
  float swellA=.142*wave+.109*crest+.061*sin(outer);
  float shortA=2.3*q.x+.35*q.y-1.89*t+f.r;
  float shortB=3.94*q.x-.9*q.y-2.14*t+f.g;
  float swellB=.033*sin(shortA)+.019*sin(shortB);
  height=swellA+swellB+.109*(f.g-.5);
  comb=crest;
  // Interpolate the slope, not face normals, as rows pass the camera.
  float steep=.142+.2725*sq(sq(.5+.5*wave));
  return vec2(1.06,-.14)*cos(breaker)*steep+vec2(.69,.22)*.061*cos(outer)
         +vec2(2.3,.35)*.033*cos(shortA)+vec2(3.94,-.9)*.019*cos(shortB);
}
void main(){
  vec3 along=normalize(vec3(front.x,0.,front.z));
  float depth=.54*exp(coord.y*6.97);
  vec2 p=eye.xz+depth*(along.xz+rightDir.xz*coord.x*halfView.x*(1.16+.96*abs(front.y)));
  vec4 w=at(p*.031);
  float shore=.67*sin(.42*p.y)+.288*sin(.933*p.y+.36)+.221*cos(1.7*p.y);
  float surge=sin(.725*clock+.204*p.y+.63*cos(.55*p.y));
  float line=shore*.45+.041+.837*surge+.259*sin(.875*p.y-.714*clock);
  float inundation=line-p.x;
  float h,crest;
  vec2 slope=swell(p,clock,h,crest);
  float mask=smoothstep(.24,4.,inundation);
  float base=.052*p.x;
  float dune=1.21+.33*sin(.195*p.y)+.19*sin(.63*p.y+.72)+.137*cos(.89*p.x+.72*p.y);
  float earth=base+dune*smoothstep(4.5,12.5,p.x)+.043*(w.g-.5)*smoothstep(.1,3.,p.x);
  float water=.056*line*exp(-max(inundation,0.)*.99)+h*mask*(1.-smoothstep(30.,86.,depth));
  point=vec3(p.x,mix(earth,water,smoothstep(-.045,.125,inundation)),p.y);
  info=vec4(inundation,mask,crest,slope.x);
  detail=vec3(shore,surge,slope.y);
  gl_Position=projectPoint(point);
}`,shared+`
in vec3 point;
in vec4 info;
in vec3 detail;
out vec4 frag;

vec3 sand(vec3 view,vec2 p,vec4 grain,float d,float sun,float wetLine){
  float windRows=sin(9.*p.x+2.57*p.y+5.3*grain.b);
  float angle=sat(-view.y);
  vec4 sandGrain=texture(texField,p*.72);
  float shade=.039*windRows*grain.a*(1.-smoothstep(4.,17.,d))+.109*(grain.b-.46)+.14*(sandGrain.a-.46);
  vec3 dry=vec3(.879,.686,.517)+shade+.074*grain.g;
  dry=mix(dry,vec3(.557,.328,.195)+.119*grain.r, .67*smoothstep(5.,10.,p.x));
  float damp=1.-smoothstep(.18,1.22,wetLine);
  vec3 wet=vec3(.583,.371,.249)+.073*(sandGrain.a+grain.r-1.);
  vec3 refl=skyLight(vec3(view.x,angle,view.z));
  float mirror=pow(1.-angle,2.5);
  wet=mix(wet,refl,.24+.64*mirror);
  wet+=.08*vec3(1.,.47,.28)*(.9-angle);
  float gloss=smoothstep(.0,.8,angle)*(.55+.46*grain.r);
  wet=mix(wet,vec3(.728,.51,.367)+.047*(sandGrain.r+grain.g-1.),gloss);
  wet+=vec3(.45,.308,.189)*sun*(.31+.55*grain.g);
  dry=mix(dry,wet,damp);
  dry*=1.-smoothstep(4.,10.,p.x)*(.41+.48*(grain.b-.29));
  // Fine dark shell fragments embedded in the strand.
  float fleck=smoothstep(.812,.973,sandGrain.a)*.52;
  return dry*(1.-fleck);
}
void main(){
  vec2 p=point.xz;
  vec3 diff=point-eye;
  float d=length(diff);
  vec3 view=diff/d;
  float t=clock;
  float sunAng=length(normalize(view.xz)-normalize(sunDir.xz));
  float path=exp(-sq(sunAng*6.5));
  float edgeWidth=clamp(length(fwidth(p))*.72,.001,.38);
  vec4 grain=texture(texField,.23*p);
  vec4 fine=texture(texField,.51*p);
  float chase=info.x+.145*(grain.g-.46)+.077*(fine.r-.51)+.18*(grain.b-.56);
  float wetLine=p.x-.49*detail.x-1.21+.165*(grain.g-.51);
  vec3 paint=sand(view,p,grain,d,path,wetLine);
  if(chase > -edgeWidth){
    vec2 uv=p*vec2(.082,.074);
    vec4 n=texture(texField,uv+vec2(-t*.027,t*.0021));
    vec4 ripple=texture(texField,uv*vec2(3.72,2.64)+vec2(-t*.048,t*.023)+.021*n.rg);
    vec4 tips=texture(texField,uv*vec2(7.1,5.49)+vec2(-t*.067,-t*.024)+.054*ripple.rg);
    float foamNoise=.64*ripple.a+.36*tips.a;
    float angle=sat(-view.y);
    float fade=1.-smoothstep(30.,81.,d);
    vec2 delta=mix(vec2(.039,0.),vec2(info.w,detail.z)*fade,info.y);
    vec3 normal=vec3(-delta.x,1.,-delta.y);
    vec2 chop=vec2(.339,.222)*(n.rg-.5)+vec2(.43,.36)*(ripple.ag-.5)+vec2(.164,.23)*(tips.ag-.5);
    normal=normalize(normal+vec3(chop.x,0.,chop.y)*(.42+.58*info.y));
    vec3 reflected=reflect(view,normal);
    float fresnel=.16+.80*pow(1.-sat(dot(-view,normal)),4.1);
    float shoal=(1.-smoothstep(1.5,30.,chase));
    vec3 depth=mix(vec3(.032,.191,.277),vec3(.028,.431,.453),shoal);
    depth+=vec3(.056,.161,.12)*(info.z+.67*(n.b-.51));
    vec3 light=skyLight(vec3(reflected.x,abs(reflected.y),reflected.z));
    vec3 sea=mix(depth,light,fresnel*.664);
    sea=mix(sea,marine,.55*smoothstep(18.,129.,d));
    float glare=length(reflected-sunDir);
    float sparkle=exp(-sq(glare*26.));
    float beam=.62*exp(-glare*6.2)+1.53*sparkle;
    vec3 liquidGold=aura(vec3(1.,.764,.39),.53);
    sea+=liquidGold*(beam+.148*path)+vec3(.48,.63,.99)*sparkle;
    // Wind-torn foam crests and the trailing lace of each breaker.
    float foamPeak=.95*info.z+.68*(n.g-.5)+.39*(ripple.r-.5);
    float crest=smoothstep(.835,1.18,foamPeak)*smoothstep(.15,2.6,chase)*(1.-smoothstep(12.,64.,chase));
    float veil=exp(-max(chase,0.)*(1.63-.78*detail.y));
    float cap=exp(-max(chase,0.)*16.);
    float foam=cap*1.2+.89*veil+crest+.047*info.y;
    float cell=abs(ripple.r-.52)+abs(tips.g-.51)*.41;
    float froth=smoothstep(.54,.91,foam+.88*(foamNoise-.46)+.41*cell);
    froth+=smoothstep(.35,.95,foam)*(1.-smoothstep(.015,.094,cell))*.83;
    float band=.28+.71*smoothstep(-.018,.09,chase);
    vec3 foamTint=mix(vec3(.694,.808,.808),vec3(1.,.95,.81),.36+.51*path);
    foamTint+=.12*(ripple.g-.49);
    sea=mix(sea,foamTint,sat(.57*veil+.42*crest+.89*froth)*band);
    paint=mix(paint,sea,smoothstep(-edgeWidth,edgeWidth,chase));
  }
  float haze=smoothstep(34.,216.,d);
  paint=mix(paint,aura(vec3(.41,.535,.579),.27)+vec3(.286,.159,.081)*path,haze);
  frag=vec4(paint,1.);
}`);

  // A perspective-adjusted radial grid puts the smallest facets by your feet.
  const lattice=gl.createVertexArray();
  gl.bindVertexArray(lattice);
  const nx=170,nz=188,uv=[],indices=[];
  for(let y=0;y<=nz;y++)for(let x=0;x<=nx;x++){
    uv.push(x*2/nx-1,y/nz);
    if(x<nx&&y<nz){
      const i=y*(nx+1)+x;
      indices.push(i,i+1,i+nx+1,i+1,i+nx+2,i+nx+1);
    }
  }
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(uv),gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(indices),gl.STATIC_DRAW);
  gl.bindVertexArray(null);
  gl.bindBuffer(gl.ARRAY_BUFFER,null);
  const flora=program(shared+`
layout(location=0) in vec3 position;
layout(location=1) in vec3 albedo;
layout(location=2) in float wind;
out vec3 paint;
void main(){
  vec3 w=position;
  float breeze=sin(.34*w.z+1.19*clock)+.49*sin(2.84*clock+.59*w.x);
  w+=wind*vec3(.057*breeze,-.041*breeze,.025*sin(clock*.87+w.z));
  float dist=length(eye-w);
  float haze=smoothstep(8.,112.,dist);
  w.y-=3.3*smoothstep(51.,63.,dist);
  w.y-=12.*smoothstep(83.,101.,dist);
  vec3 c=albedo*(1.+wind*breeze*.026);
  paint=mix(aura(c,.11),mix(vec3(.539,.494,.49),vec3(.66,.54,.492),haze),haze*.93);
  gl_Position=projectPoint(w);
}`,`
in vec3 paint;
out vec4 frag;
void main(){ frag=vec4(paint,1.); }`);

  // Geometry is regenerated from world-space seeds. There is no timed reset,
  // including when a user seeks backwards into a previously visited stretch.
  const groups=new Map(), segmentLength=21;
  function buildCoast(index){
    const rand=rng(Math.imul(index,43135837)^276978);
    const out=[],blobs=[];
    const floorAt=(x,z)=>.052*x+(1.21+.33*sin(.195*z)+.19*sin(.63*z+.72)+.137*cos(.89*x+.72*z))*ramp(4.5,12.5,x);
    const vertex=(v,col,l=1,w=0)=>out.push(...v,col[0]*l,col[1]*l,col[2]*l,w);
    const at=(x,z,y=0)=>[x,floorAt(x,z)+y,z];
    const shift=(v,x,y,z)=>[v[0]+x,v[1]+y,v[2]+z];
    const off=(v,a,r,h=0)=>shift(v,cos(a)*r,h,sin(a)*r);
    const mul=(c,s)=>c.map(i=>i*s);
    const bark=[.277,.192,.15],olive=[.241,.281,.145];
    const base=index*segmentLength;
    function strip(a,b,c,d,col,shade1,shade2,windA=0,windB=0){
      vertex(a,col,shade1,windA); vertex(b,col,shade1,windA); vertex(d,col,shade2,windB);
      vertex(d,col,shade2,windB); vertex(c,col,shade2,windB); vertex(a,col,shade1,windA);
    }
    function shade(x,z,r,d,s){
      // Directional patches are warped to meet the same dune as the plants.
      for(const i of [0,1,2,2,1,3]){
        const u=(i%2)*2-1,v=(i>>1)*2-1;
        const dz=v*d;
        blobs.push(x+u*r-.2*dz,z+dz,u,v,s);
      }
    }
    function palm(x,z,h){
      shade(x,z,.73,1.08,.69);
      shade(x+.23,z-1.43,.43,2.47,.59);
      const foot=at(x,z,-.24);
      const bend=h*(.089+.32*rand()),curve=h*(rand()-.53)*.35;
      const trunk=t=>shift(foot,-bend*sin(t*1.45),h*t,curve*t*t);
      const girth=t=>.096+.041*sqJS(t-1)+.122*Math.pow(1-t,10)+.023*Math.pow(t,7);
      const barkTint=mul(bark,.74+.43*rand());
      for(let i=0;i<25;i++){
        const k=i/25,j=(i+1)/25,root=trunk(k),tip=trunk(j);
        const scar=.77+.39*rand();
        for(let g=0;g<8;g++){
          const a=TAU*g/8,b=TAU*(g+1)/8;
          const shade=(.62+1.19*max(0,-cos(a))*max(.51,sin(a)*.43+.75))*scar;
          strip(off(root,a,girth(k)),off(root,b,girth(k)),off(tip,a,girth(j)),off(tip,b,girth(j)),
                barkTint,shade*.74,shade*1.2);
        }
      }
      const crown=trunk(1);
      for(let i=0;i<15;i++){
        const a=i*2.4+rand()*.18;
        const reach=(.69+.35*rand())*min(3.95,h*.53)*(1-.035*max(i-8,0));
        const arch=.49+rand()*.32;
        const lift=(i/14-.45)*1.29;
        const blade=t=>off(crown,a,reach*t,reach*(lift*t+arch*t*(1.-t)*1.64));
        const leaf=mul(i%4?[.133,.197,.127]:[.298,.284,.092],
                       .61+.49*rand()+.3*(i/15));
        for(let k=0;k<18;k++){
          const t=k/18,j=(k+1)/18;
          const root=blade(t),tip=blade(j);
          const w=.044*(1.-t)+.008;
          strip(off(root,a+PI*.5,w),off(root,a-PI*.5,w),off(tip,a+PI*.5,w*.9),off(tip,a-PI*.5,w*.9),
                leaf,.97,.97,t,j);
          if(k===0)continue;
          for(const sign of [-1,1]){
            const span=(.11+.56*sin(PI*Math.pow(t,.71)))*(.74+.33*rand());
            const v=off(blade(t+.093+.074*rand()),a+sign*1.48,span,-span*(.43+.44*rand()));
            const variation=.72+.55*rand();
            const e=blade(j+.015*rand());
            vertex(root,leaf,.59*variation,t);vertex(v,leaf,1.63*variation,j+.34);vertex(e,leaf,variation,j);
          }
        }
      }
    }
    function tuft(x,z,h,spread,blades,dune){
      shade(x+.021*h,z-.137*h,spread*.93,h*1.03,.57);
      const origin=at(x,z,-.089);
      let a=rand()*TAU;
      const col=dune?mul(olive,.7+rand()*.59):mul([.551,.462,.221],.55+rand()*.65);
      for(let i=0;i<blades;i++){
        a+=2.4;
        const r=spread*(.22+.73*rand()),height=(.47+.69*rand())*h;
        const foot=off(origin,a,r*.09),elbow=off(origin,a,r*.55,height*.72);
        const point=off(origin,a,r,height*(rand()*.35+.69));
        const w=h*(dune ? .081 : .039);
        const color=mul(col,.65+.56*rand());
        const left=off(elbow,a+1.57,w),right=off(elbow,a-1.57,w);
        vertex(foot,color,.28);vertex(left,color,1.12);vertex(right,color,.63);
        vertex(left,color,1.12);vertex(right,color,.63);vertex(point,color,1.57,.86*h);
      }
    }
    function stone(x,z,r,col){
      shade(x+.035*r,z-.25*r,1.54*r,2.12*r,r<.1 ? .41 : .77);
      const center=at(x,z,-.009);
      const sides=r>.21?9:6;
      const peak=shift(center,-.15*r,.66*r,-.12*r);
      const middle=[];
      for(let k=0;k<sides;k++){
        const a=TAU*k/sides,f=.62+.38*rand();
        middle.push(shift(center,r*f*cos(a),r*(.22+.25*rand()),1.12*r*f*sin(a)));
      }
      for(let k=0;k<sides;k++){
        const a=TAU*k/sides,b=TAU*(k+1)/sides;
        const p=middle[k],q=middle[(k+1)%sides];
        const l=.66-.33*cos(a)+.21*rand();
        strip(off(center,a,r,-.35*r),off(center,b,r,-.35*r),p,q,col,l*.48,l);
        vertex(p,col,l);vertex(q,col,l);vertex(peak,col,l*1.16+.24);
      }
    }
    function shell(x,z,r){
      shade(x,z,r*1.68,r*1.57,.38);
      const home=at(x,z,-.001),a=rand()*TAU;
      const color=rand()>.48?[.91,.626,.504]:[.967,.875,.764];
      const root=off(home,a+PI,r*.55,.12*r);
      for(let j=0;j<12;j++){
        const edge=k=>off(home,a+.181*(k-6),r*.89,r*(k%2===0 ? .34 : .08));
        vertex(root,color,.73);vertex(edge(j),color,1.22);vertex(edge(j+1),color,.87);
        vertex(edge(j),color,.71);vertex(edge(j+1),color,.52);vertex(home,color,.51);
      }
    }
    // Accent trees stand individually, backed by sparse palms on the dunes.
    const anchor=base+4+rand()*10;
    palm(6.27+rand()*3,anchor,6.2+3.07*rand());
    if(rand()>.33)palm(7.3+rand()*3,anchor+2.7,4.35+rand()*2);
    for(let i=0;i<2;i++)palm(11+7*rand(),base+rand()*segmentLength,6+rand()*5);
    const distant=out.length/7;
    for(let i=0;i<114;i++){
      const dune=i<77;
      const x=dune?7+9.9*rand():5.32+rand()*3;
      const z=base+rand()*segmentLength;
      const h=dune ? .52+1.06*rand() : .26+.58*rand();
      tuft(x,z,h,h*(dune ? .87 : .51),dune?16:12,dune);
    }
    for(let i=0;i<23;i++){
      const x=5.64+rand()*5,z=base+segmentLength*rand();
      stone(x,z,.18+rand()*.93,[.361,.278,.249]);
    }
    // Pebble belts, tiny separated cockles and occasional coral chips.
    for(let i=0;i<49;i++){
      const x=1.26+rand()*4.19,z=base+segmentLength*rand();
      if(i%4===0)shell(x,z,.031+.044*rand());
      else stone(x,z,.013+.038*rand(),[.692,.478,.351]);
    }
    const shadeVAO=gl.createVertexArray(),shadeVBO=gl.createBuffer();
    gl.bindVertexArray(shadeVAO);
    gl.bindBuffer(gl.ARRAY_BUFFER,shadeVBO);
    gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(blobs),gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0,2,gl.FLOAT,false,20,0);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1,3,gl.FLOAT,false,20,8);
    const vao=gl.createVertexArray(),vbo=gl.createBuffer();
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER,vbo);
    gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(out),gl.STATIC_DRAW);
    for(let i=0;i<3;i++){
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i,i===2?1:3,gl.FLOAT,false,28,i*12);
    }
    gl.bindBuffer(gl.ARRAY_BUFFER,null);
    return {vao,vbo,count:out.length/7,distant,shadeVAO,shadeVBO,patches:blobs.length/5};
  }
  function sqJS(x){return x*x;}
  const contact=program(shared+`
layout(location=0) in vec2 p;
layout(location=1) in vec3 patchUV;
out vec3 falloff;
void main(){
  float dune=1.21+.33*sin(.195*p.y)+.19*sin(.63*p.y+.72)+.137*cos(.89*p.x+.72*p.y);
  float land=.052*p.x+dune*smoothstep(4.5,12.5,p.x)+.043*(at(.031*p).g-.5)*smoothstep(.1,3.,p.x);
  gl_Position=projectPoint(vec3(p.x,land+.003,p.y));
  falloff=patchUV;
  falloff.z*=1.-smoothstep(24.,40.,length(p-eye.xz));
}`,`
in vec3 falloff;
out vec4 frag;
void main(){
  float opacity=.62*falloff.z*(1.-smoothstep(.18,1.,dot(falloff.xy,falloff.xy)));
  frag=vec4(1.-vec3(.833,.748,.628)*opacity,1.);
}`);
  function drawCoast(s,uniforms){
    const group=Math.floor(s.dist/segmentLength);
    const start=group-1,end=group+5;
    gl.disable(gl.DEPTH_TEST);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ZERO,gl.SRC_COLOR);
    contact(uniforms);
    for(let i=start;i<=group+2;i++){
      if(!groups.has(i))groups.set(i,buildCoast(i));
      const m=groups.get(i);
      gl.bindVertexArray(m.shadeVAO);
      gl.drawArrays(gl.TRIANGLES,0,m.patches);
    }
    gl.blendFunc(gl.ONE,gl.ZERO);
    gl.disable(gl.BLEND);
    gl.enable(gl.DEPTH_TEST);
    flora(uniforms);
    for(let i=start;i<=end;i++){
      if(!groups.has(i))groups.set(i,buildCoast(i));
      const m=groups.get(i);
      gl.bindVertexArray(m.vao);
      gl.drawArrays(gl.TRIANGLES,0,i>group+3?m.distant:m.count);
    }
    for(const [key,value] of groups){
      if(key>=start && key<=end)continue;
      gl.deleteVertexArray(value.vao);
      gl.deleteBuffer(value.vbo);
      gl.deleteVertexArray(value.shadeVAO);
      gl.deleteBuffer(value.shadeVBO);
      groups.delete(key);
    }
  }

  return s=>{
    const walk=s.id==='beach';
    const y=s.yaw+(walk?-.023:-PI*.5),p=s.pitch-(walk ? .131 : .103);
    const sun=walk?-.265:-1.70;
    const a=s.aspect;
    const f=Math.min(1.02,.536*Math.pow(Math.max(1.,1.32/a),.6));
    const uniforms={
      eye:[walk ? .923+s.sway : 3.3,1.595+s.bob,s.dist+(walk?0:s.sway)],
      rightDir:[cos(y),0,-sin(y)],
      front:[sin(y)*cos(p),sin(p),cos(y)*cos(p)],
      upDir:[-sin(y)*sin(p),cos(p),-cos(y)*sin(p)],
      halfView:[a*f,f],sunDir:[sin(sun)*cos(.129),sin(.129),cos(sun)*cos(.129)],
      texField:0,clock:s.t,tint:s.tint,energy:s.mix
    };
    gl.disable(gl.CULL_FACE);
    gl.disable(gl.BLEND);
    gl.disable(gl.DEPTH_TEST);
    gl.depthMask(true);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    sky(uniforms); screen();
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LESS);
    surface(uniforms);
    gl.bindVertexArray(lattice);
    gl.drawElements(gl.TRIANGLES,indices.length,gl.UNSIGNED_SHORT,0);
    if(walk)drawCoast(s,uniforms);
    gl.bindVertexArray(null);
    gl.disable(gl.DEPTH_TEST);
  };
})();
