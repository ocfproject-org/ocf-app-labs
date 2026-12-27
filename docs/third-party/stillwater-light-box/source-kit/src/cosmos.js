// A continuous camera path through perspective layers of turbulent ribbons.
const spaceProgram=program(quadVS,`
in vec2 clip;
out vec4 frag;
uniform sampler2D texCloud;
uniform float aspect,depth,passage,arrival,cycle;
uniform vec2 origin;
uniform vec3 hue,edge;
mat2 rot(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
void main(){
  vec2 p=(clip-origin)*vec2(aspect,1.)/min(1.,aspect);
  float r=length(p);
  vec2 w=p/max(r,.00001);
  float t=depth;
  vec2 v=rot(.35+.018*t)*p;
  vec2 m=v*vec2(.09,.16);
  vec4 n=texture(texCloud,m+vec2(.0021*t,.72));
  vec4 fil=texture(texCloud,m*1.82+.075*n.rb);
  float band=exp(-2.6*abs(v.y-.24*sin(2.5*v.x)+.37*(n.x-.5)));
  float a=pow(max(.01,n.g*.46+fil.r*.82-.21),2.3);
  vec3 fog=(.03+.8*band)*a*mix(edge,hue,n.z);
  vec3 col=vec3(.005,.009,.027)+.55*fog;
  col+=hue*(.011+.05*n.x*n.x);
  float mist=0.,fire=0.,ink=0.;
  // Overlapping fixed axial slices avoid a visual jump when seeking.
  for(int i=0;i<12;i++){
    float k=floor(t)+float(i)+1.;
    float z=k-t;
    float f=smoothstep(.2,1.25,z)*(1.-smoothstep(8.,12.,z));
    vec2 q=p*(.39*z)+vec2(.34*sin(.24*k),.28*cos(.22*k))*(1.-exp(-r*3.));
    q=rot(k*.122+.14*z)*q;
    vec4 coarse=texture(texCloud,q*.072+vec2(.015*k,.019*k));
    q=rot(.31*coarse.b+.20*length(q))*q;
    vec4 curl=texture(texCloud,q*.113+vec2(.33+.007*k,.311)+.059*coarse.rb);
    vec2 uv=q*.11+vec2(.26,.63+.014*k)+.08*coarse.rb+.021*curl.bg;
    vec4 fine=texture(texCloud,uv);
    float d=length(q)-1.57+.66*coarse.b+.40*curl.r+.29*fine.r;
    float wall=exp(-5.6*abs(d));
    float line=exp(-34.*abs(d+.075*curl.g));
    float bri=pow(max(.001,.25*coarse.r+.57*curl.b+.46*fine.x-.33),2.);
    float stripe=.58+.37*cos(3.*atan(q.y,q.x)+.53*k+4.*curl.r+coarse.g);
    float strength=f*(.25+.75*stripe);
    mist+=strength*(wall*1.72+.12*exp(-abs(d)))*bri;
    fire+=strength*(line*.75+.36*wall)*bri*bri;
    ink+=strength*wall*max(0.,.59-fine.g)*curl.b;
  }
  vec3 flow=mix(edge,hue,.35+.63*fil.b);
  col*=exp(-1.6*ink);
  col+=mist*(.95+passage*.54)*flow+fire*(hue*1.38+vec3(.67,.61,.52));
  col+=smoothstep(.17,.9,r)*.057*edge*fil.b;
  // Expand into the white horizon at the end of the arc.
  float radius=.06+arrival*.33;
  col+=mix(hue,vec3(1.),.29)*(.44+arrival*.46)*exp(-r/(radius*2.22));
  col+=(.43+.48*passage)*hue*exp(-r/.51);
  col+=vec3(.86,.96,1.)*(1.4*exp(-r/(.046+arrival*.21))+.012/(r+.002));
  float flare=exp(-abs(p.y)*82.)*exp(-abs(p.x)*3.6);
  col+=mix(hue,vec3(1.),.55)*flare*.43;
  col+=hue*pow(max(0.,1.-abs(w.y)*2.),7.)*.041*exp(-r*2.);
  col+=passage*.084*hue*exp(-.26*r);
  col+=arrival*.24*vec3(.84,.9,1.)*exp(-r*.66);
  // A curtain of fine strands meets the camera once per color.
  float waves=0., halo=0.;
  float angle=atan(p.y,p.x);
  float rad=.11+1.94*pow(cycle,2.6);
  float gate=smoothstep(.0,.23,cycle)*(1.-smoothstep(.74,1.,cycle))*(1.-arrival);
  for(int j=0;j<4;j++){
    float h=float(j);
    float bend=sin(3.*angle+.18*depth+h*.46)*.127+sin(6.*angle-.12*depth+.43*h)*.045;
    float trail=r-rad*(1.+bend+.036*h);
    float spread=.016+rad*.024;
    float strength=.46+.39*sin(2.*angle+h*.6+.29*t);
    float beam=exp(-abs(trail)/spread);
    waves+=strength*beam*(.27+.23*sin(trail/max(fwidth(trail)*1.8,.003)));
    halo+=strength*exp(-abs(trail)/(.096+.16*rad));
  }
  col+=gate*(halo*.21*flow+waves*mix(hue,vec3(1.),.48));
  col*=1.-.40*smoothstep(.74,2.35,r);
  col=pow(1.-exp(-max(col,vec3(0.))*1.47),vec3(1.52));
  float grain=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
  frag=vec4(col+(grain-.5)/255.,1.);
}`);
const particleProgram=program(`
layout(location=0) in vec4 datum;
uniform float depth,aspect,pixels,speed,still;
uniform vec2 origin;
out vec3 params;
out vec2 ray;
void main(){
  float a=datum.x+depth*.008;
  float z=mod(datum.z-depth,32.)+.04;
  float radius=datum.y;
  vec2 w=vec2(cos(a),sin(a));
  vec2 p=w*(radius/z);
  if(still>.5)p=w*radius*.22;
  vec2 fit=min(1.,aspect)/vec2(aspect,1.);
  vec2 c=origin+p*fit;
  float k=datum.w;
  float mag=pow(k,12.);
  float px=(.39+mag*1.4)*pixels*(.77+min(1.,3./z));
  if(still>.5)px=(.48+mag*1.75)*pixels;
  float streak=min(23.,length(p)*speed*17./z);
  float size=px*7.+streak;
  gl_Position=vec4(c,0.,1.);
  gl_PointSize=size;
  float brightness=(.074+k*k*.41)*smoothstep(.15,2.,z)*(1.-smoothstep(25.,32.,z));
  params=vec3(brightness,px/size,streak/size);
  ray=w;
}`,`
in vec3 params;
in vec2 ray;
uniform vec3 hue;
uniform float still;
out vec4 frag;
void main(){
  vec2 p=(gl_PointCoord.xy-.5)*vec2(1.,-1.);
  vec2 local=vec2(dot(p,ray),dot(p,vec2(ray.y,-ray.x)));
  float along=max(0.,abs(local.x)-params.z*.38);
  float d=length(vec2(along,local.y))/params.y;
  vec3 tint=mix(hue,vec3(.96,.98,1.),.71);
  if(still>.5)tint=vec3(1.,.76,.44);
  frag=vec4(tint*params.x*(exp(-d*d*2.5)+.28*exp(-1.18*d)),1.);
}`);
const points=gl.createVertexArray();
gl.bindVertexArray(points);
const starRandom=rng(2115),stars=[];
for(let i=0;i<12000;i++){
  stars.push(TAU*starRandom(),.14+Math.sqrt(starRandom())*13.,32*starRandom(),starRandom());
}
gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(stars),gl.STATIC_DRAW);
gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,4,gl.FLOAT,false,0,0);
gl.bindVertexArray(null);
function dust(params,still=0){
  gl.disable(gl.DEPTH_TEST);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);
  particleProgram({...params,pixels:clamp(min(canvas.width,canvas.height)/690,.66,2),still});
  gl.bindVertexArray(points);
  gl.drawArrays(gl.POINTS,0,still?180:stars.length/4);
  gl.bindVertexArray(null);gl.disable(gl.BLEND);
}
function travel(u,calm=false,offset=[0,0],loop=false){
  const step=clamp(u)*7,idx=min(6,Math.floor(step)),phase=step-idx;
  // Repeating practice eases out of white, then re-enters blue.
  const reset=loop?ramp(6.64,7,step):0;
  const arrival=ramp(6,loop?6.54:6.82,step)*(1-reset),departure=idx<6?ramp(.79,1,phase):reset;
  const at=(i)=>guide.levels[min(6,i)];
  const hueAt=j=>lerp(color(at(idx)[j]),color(at(idx===6?0:idx+1)[j]),departure);
  const depth=calm||reset===1?9:9+8*(min(6,step)+(step>6?phase-.5*phase*phase:0));
  const passage=calm?0:sin(PI*phase)**4*(1-arrival)*(1-reset);
  const aspect=canvas.width/canvas.height;
  const origin=[(.075*sin(depth*.135)+offset[0])*min(1,1/aspect),
    (.055*cos(depth*.16)+offset[1])*min(1,aspect)];
  const params={depth,aspect,origin,passage,hue:hueAt(2),edge:hueAt(3),arrival,texCloud:0,cycle:calm?.28:phase};
  gl.disable(gl.DEPTH_TEST);gl.disable(gl.BLEND);
  spaceProgram(params);screen();
  dust({...params,speed:calm?0:(1-arrival)*(.44+passage*.65)});
  return idx;
}
