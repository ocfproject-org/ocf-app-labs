// Decoder for the static, indexed, identity-node meshes exported by the supplied Blender scripts.
function unpack(source){
  const data=binary(source),view=new DataView(data.buffer),size=view.getUint32(12,true);
  const doc=JSON.parse(new TextDecoder().decode(data.subarray(20,20+size)));
  const base=28+size;
  function attr(i){
    const a=doc.accessors[i],v=doc.bufferViews[a.bufferView];
    const Type={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType];
    return new Type(data.buffer,base+(v.byteOffset||0)+(a.byteOffset||0),a.count*(a.type==='VEC3'?3:1));
  }
  return doc.nodes.filter(n=>n.mesh!==undefined).map(node=>{
    const lo=[1e4,1e4,1e4],hi=lo.map(x=>-x);
    const parts=doc.meshes[node.mesh].primitives.map(part=>{
      const pos=attr(part.attributes.POSITION);
      for(let i=0;i<pos.length;i++){
        lo[i%3]=min(lo[i%3],pos[i]);hi[i%3]=max(hi[i%3],pos[i]);
      }
      const mat=doc.materials[part.material];
      const rgb=mat.pbrMetallicRoughness.baseColorFactor.slice(0,3).map(x=>x**(1/2.2));
      return geometry(pos,attr(part.attributes.NORMAL),attr(part.indices),mat.name,rgb);
    });
    const center=lo.map((n,i)=>.5*(n+hi[i]));
    const extent=hi.map((n,i)=>n-lo[i]);
    return {id:node.name,parts,center,extent};
  });
}
function geometry(vertices,normals,indices,name,rgb){
  const vao=gl.createVertexArray();
  gl.bindVertexArray(vao);
  for(const [i,arr] of [vertices,normals].entries()){
    gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER,arr,gl.STATIC_DRAW);
    gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,3,gl.FLOAT,false,0,0);
  }
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,indices,gl.STATIC_DRAW);gl.bindVertexArray(null);
  return {vertices,vao,name,rgb,len:indices.length,type:indices instanceof Uint16Array?gl.UNSIGNED_SHORT:gl.UNSIGNED_INT};
}
const boxMeshes=unpack(data.box),miniatures=Object.fromEntries(unpack(data.tokens).map(m=>[m.id,m]));
const stageProgram=program(quadVS,`
uniform float aspect;
uniform vec3 tint;
uniform sampler2D texCloud;
in vec2 clip;
out vec4 frag;
void main(){
  vec2 q=vec2(clip.x*aspect,clip.y-.27);
  vec2 p=.14*q+.33;
  vec4 a=texture(texCloud,p);
  vec4 b=texture(texCloud,p*1.65+.081*a.rb);
  float glow=exp(-1.54*length(q));
  float mist=glow*(.18+.48*a.r+.5*b.r+.1*b.g);
  vec3 c=vec3(.021,.037,.062)+mist*(vec3(.12,.32,.42)+tint*.17);
  c+=.018*a.b*vec3(.65,.85,1.);
  frag=vec4(c,1.);
}`);
const modelVS=`
layout(location=0) in vec3 point;
layout(location=1) in vec3 normal;
uniform mat4 object,camera,sun;
out vec3 wPos,n,local,sh,panelNormal;
void main(){
  vec4 p=object*vec4(point,1.);
  gl_Position=camera*p;
  wPos=p.xyz;local=point;panelNormal=normal;
  n=normalize(mat3(object)*normal);
  sh=.5+.5*(sun*p).xyz;
}`;
const depthProgram=program(modelVS,'void main(){}');
const modelProgram=program(modelVS,`
in vec3 wPos,n,local,sh,panelNormal;
uniform mat4 object;
uniform vec3 base,eye,metal,lining,accent,orbCenter;
uniform float kind,pattern,inside,useShadows,stamp,seal;
uniform sampler2D texCloud,texSkin,texShadow,texIcon;
out vec4 frag;
float shadow(){
  if(useShadows<.5||max(abs(sh.x-.5),abs(sh.y-.5))>.49)return 1.;
  float vis=0.;
  for(int x=-1;x<=1;x++) for(int y=-1;y<=1;y++){
    float dep=texture(texShadow,sh.xy+vec2(x,y)*.00135).r;
    vis+=smoothstep(-.001,.0006,dep-sh.z+.0015);
  }
  return vis/9.;
}
vec3 finish(vec3 albedo){
  vec3 nn=abs(normalize(panelNormal));
  vec2 v=nn.y>.62?local.xz:nn.x>.68?local.zy:local.xy;
  if(pattern>2.5){
    vec2 uv=nn.y>.62?vec2(local.x/3.14,sign(panelNormal.y)*local.z/1.94):vec2(v.x/3.14,-(v.y-.63));
    if(nn.x>.68)uv.x=v.x/1.94;
    vec4 sampleColor=texture(texSkin,uv+.5);
    return mix(albedo,sampleColor.rgb,sampleColor.a);
  }
  vec4 f=texture(texCloud,v*.234+.29);
  vec4 g=texture(texCloud,v*.41+.07*f.rb);
  if(pattern<.5){
    float lapis=pow(abs(f.r-.52)*1.89,2.);
    float star=smoothstep(.91,.985,g.a+.024*f.g);
    return albedo*(.68+.65*f.g+.41*lapis)+star*metal*.49;
  }
  if(pattern<1.5){
    vec2 grain=vec2(v.x*.04,v.y*.71+.035*f.r+.067*f.b+.013*g.r);
    vec4 a=texture(texCloud,grain);
    float ring=sin(grain.y*139.+a.g*5.+g.b*2.);
    return albedo*(.6+a.r*.67+a.a*.21+.094*ring)+.026*f.r;
  }
  float vein=abs(sin(3.6*v.x+v.y*4.+f.b*4.+g.r*2.2+.3*f.a));
  return albedo*(.73+.44*f.r+.19*g.r)+.23*metal*exp(-vein*12.);
}
void main(){
  vec3 N=normalize(n),V=normalize(eye-wPos);
  vec3 L=normalize(vec3(-.53,.83,.54));
  float shadowVal=shadow();
  // Ground with fine inlaid rings and a soft contact shadow.
  if(kind==9.){
    float d=length(wPos.xz);
    vec2 b=max(abs(wPos.xz)-vec2(1.4,.8),vec2(0.));
    float ao=1.-.79*exp(-5.*length(b));
    vec4 stone=texture(texCloud,wPos.xz*.129);
    float ring=exp(-abs(d-2.13)*237.)+.38*exp(-abs(d-2.19)*153.);
    vec3 floorCol=vec3(.05,.118,.16)*(.68+.34*stone.r)+accent*.085;
    floorCol+=ring*metal*.36;
    floorCol+=exp(-1.65*d)*accent*.28+exp(-2.8*abs(wPos.x))*vec3(.04,.047,.05);
    frag=vec4(floorCol*ao*(.7+.3*shadowVal),1.-smoothstep(2.18,4.75,d));return;
  }
  float nl=max(0.,dot(N,L)),nv=max(0.,dot(N,V));
  float rim=pow(1.-min(nv,1.),3.);
  vec3 R=reflect(-V,N);
  vec3 albedo=base;
  if(kind==1.||kind==2.)albedo=finish(base)*(kind==2.?.78:1.);
  if(kind==3.)albedo=lining;
  if(kind==8.){
    vec4 img=texture(texIcon,local.xy*vec2(1.,-1.)+.5);
    albedo=mix(base,img.rgb,img.a);
  }
  float gloss=pow(max(dot(N,normalize(L+V)),0.),63.)*shadowVal;
  vec3 reflection=vec3(.55,.81,1.)*pow(max(dot(R,normalize(vec3(1.,.55,-.7))),0.),14.);
  float strip=smoothstep(.78,.95,cos(7.*R.x+1.3*R.y))*smoothstep(-.5,.52,R.y);
  // Project the glow onto the glyph plane in token-local coordinates.
  // This avoids a full-screen postprocessing pass for a single miniature.
  if(kind==10.||kind==11.){
    vec3 p=local-orbCenter;
    vec3 toEye=normalize(V*mat3(object));
    vec2 q=p.xy+toEye.xy*(.305-p.z)/max(.16,toEye.z);
    float halo=0.;
    if(toEye.z>.16&&abs(q.x)<.78&&abs(q.y)<.80){
      float d=length(q-vec2(-.014,-.278))-.096;
      vec2 a=vec2(-.245,.343);
      for(int i=1;i<=12;i++){
        float h=float(i)/6.;
        float t=min(h,1.),s=1.-t;
        vec2 b=a;
        if(i<=6){
          b=s*s*s*vec2(-.245,.343)+3.*s*s*t*vec2(-.244,.63)
            +3.*s*t*t*vec2(.261,.628)+t*t*t*vec2(.261,.342);
        }else{
          t=h-1.;s=1.-t;
          b=s*s*s*vec2(.261,.342)+3.*s*s*t*vec2(.261,.115)
            +3.*s*t*t*vec2(-.014,.153)+t*t*t*vec2(-.014,-.042);
        }
        vec2 line=b-a;
        float along=clamp(dot(q-a,line)/dot(line,line),0.,1.);
        d=min(d,length(q-a-line*along)-.081);
        a=b;
      }
      halo=exp(-max(d,0.)*15.)*smoothstep(.16,.61,toEye.z);
    }
    if(kind==10.){
      vec2 xy=p.xy;
      vec4 n1=texture(texCloud,.50*xy+vec2(.15,.56));
      vec4 n2=texture(texCloud,.94*xy+.13*n1.rg);
      float mist=smoothstep(.15,.81,n1.r*.38+n2.r*.62);
      float dust=smoothstep(.86,.97,n2.a);
      float caustic=exp(-16.*abs(length(xy-vec2(-.07,.19))-.69));
      vec3 glass=base*(.24+.69*mist+.23*nl);
      glass+=vec3(.03,.19,.25)*smoothstep(.32,.75,length(xy));
      glass+=vec3(.03,.53,.72)*caustic*(.18+.8*mist);
      glass+=vec3(.9,.8,1.)*dust*.7+vec3(1.,.58,.12)*halo*.82;
      frag=vec4(glass,1.);return;
    }
    float r=pow(1.-min(nv,1.),1.75);
    float sun=pow(max(0.,dot(R,normalize(vec3(-.74,.68,-.37)))),28.);
    float small=pow(max(0.,dot(R,normalize(vec3(-.51,.80,-.14)))),90.);
    float band=pow(max(0.,dot(R,normalize(vec3(.9,-.27,-.9)))),9.);
    vec3 shine=vec3(.9,.98,1.)*(.74*sun+.46*small);
    shine+=base*(.2*strip*r+.55*band+.53*r)+vec3(.17,.64,.91)*r*r;
    shine+=vec3(.9,.52,.16)*halo*.16;
    // Premultiplied reflections. Keep the center transparent at phone sizes.
    frag=vec4(shine+.042*base,clamp(.035+.57*r+.6*sun,0.,.95));return;
  }
  if(kind==12.||kind==13.){
    vec3 emission=kind==12.?vec3(1.,.79,.26):vec3(.4,.91,1.);
    frag=vec4(mix(emission,vec3(1.,1.,.96),.70*nv+.15*nl),1.);return;
  }
  vec3 c=albedo*(.46+.18*N.y+.67*nl*shadowVal+.16*max(N.x,0.));
  c+=reflection*.32+vec3(.98,.9,.79)*gloss*.58;
  c+=rim*vec3(.14,.21,.28)+vec3(.065,.078,.094)*strip;
  if(kind==4.||kind==5.){
    vec3 M=kind==4.?metal:base;
    float belt=.15+.86*smoothstep(.04,.32,R.y)+.52*exp(-abs(R.y+.29)*10.);
    float env=.32+.43*nl*shadowVal+.29*belt+.37*strip+.32*rim;
    c=M*env*vec3(1.,.95,.85)+vec3(1.,.96,.87)*(gloss*.85+rim*.15);
    c+=reflection*.48+vec3(.34,.28,.17)*pow(max(0.,R.y),18.);
    c+=M*.08*(texture(texCloud,local.xy*vec2(.8,4.)).a-.5);
  }
  if(kind==6.)c=albedo*(.67+.62*nl)+vec3(.14,.6,.58)*(.4+rim+.36*seal)+gloss;
  if(kind==3.)c=albedo*(.37+.54*shadowVal+.32*nl)+.08*rim;
  if(kind==7.||kind==5.||kind==8.){
    c=c*.82+base*.09;
    c-=max(c-.78,vec3(0.))*.35;
  }
  if(kind==8.)c=mix(c,albedo,.62);
  // A subtle pool of light under the latch as the lid seals.
  float charge=exp(-4.8*length(wPos-vec3(0.,.65,1.04)));
  c+=seal*charge*vec3(.05,.40,.39);
  c+=inside*exp(-length((wPos-vec3(0.,1.04,.0))*vec3(.91,1.9,1.)))*vec3(.10,.19,.16);
  frag=vec4(c,1.);
}`);
const ground=geometry(new Float32Array([-6,0,-6,6,0,-6,6,0,6,-6,0,6]),new Float32Array([0,1,0,0,1,0,0,1,0,0,1,0]),new Uint16Array([0,1,2,2,3,0]),'floor',[0,0,0]);
const shadowFB=gl.createFramebuffer();
gl.bindFramebuffer(gl.FRAMEBUFFER,shadowFB);
gl.activeTexture(gl.TEXTURE2);
gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
gl.texImage2D(gl.TEXTURE_2D,0,gl.DEPTH_COMPONENT24,1024,1024,0,gl.DEPTH_COMPONENT,gl.UNSIGNED_INT,null);
for(const p of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,p,gl.NEAREST);
gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,gl.getParameter(gl.TEXTURE_BINDING_2D),0);
gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE);
if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Depth target failed');
gl.bindFramebuffer(gl.FRAMEBUFFER,null);
let surfaceTex=tex(1);
const blank=tex(3);
const solar=compose(scale(.355,.355,-.23),tilt(.83),turn(.776),pos(0,-1.3,0));
function drawPart(part){
  gl.bindVertexArray(part.vao);gl.drawElements(gl.TRIANGLES,part.len,part.type,0);
}
function skin(i){
  const [title,shell,metal,inside,grain]=guide.skins[i];
  return {title,shell,metal,inside,grain,image:''};
}
function frameCamera(ratio,yaw,pitch,dist,height,focal){
  const eye=[-sin(yaw)*dist*cos(pitch),height+sin(pitch)*dist,cos(yaw)*dist*cos(pitch)];
  return {eye,camera:compose(perspective(focal,ratio),pos(0,0,-dist),tilt(pitch),turn(yaw),pos(0,-height,0))};
}
const oracleKinds={'Midnight opal':10,'Oracle glass':11,'Question light':12,'Starlight':13};
function tokenParts(item,where,quat,size,stamp=0){
  const m=modelFor(item),parts=[];
  const factor=size/max(...m.extent);
  const matrix=compose(pos(...where),quat,scale(factor),pos(...m.center.map(v=>-v)));
  for(const part of m.parts){
    const isMetal=part.name.includes('gold');
    const base=item.color&&!isMetal&&part.name!=='Ink'?lerp(part.rgb,color(item.color),item.id==='personal'?1:.78):part.rgb;
    parts.push({part,object:matrix,base,kind:oracleKinds[part.name]??(part.name==='stamp'?8:isMetal?5:7),stamp,personal:part.name==='stamp'?item:null});
  }
  return parts;
}
// A minted medallion for a personal image or a short glyph.
function makeCoin(){
  const verts=[],norms=[],faces=[],discs=[],sides=[],sideNormals=[];
  for(let i=0;i<=64;i++){
    const a=i*TAU/64,c=cos(a),s=sin(a);
    verts.push(.475*c,.475*s,.083);norms.push(0,0,1);
    if(i>1)faces.push(0,i-1,i);
    const rings=[[0,-.085,0,-1],[.46,-.085,.1,-1],[.5,-.05,.8,-.55],
      [.5,.053,1,.3],[.477,.093,.57,.86],[.45,.093,0,1],[.45,.08,-.7,.9]];
    for(const [j,[r,z,rad,nz]] of rings.entries()){
      sides.push(r*c,r*s,z);sideNormals.push(rad*c,rad*s,nz);
      if(i&&j){const a=i*rings.length+j,b=a-rings.length;discs.push(a-1,b-1,b,a-1,b,a);}
    }
  }
  function part(v,n,f,id,rgb){
    return geometry(new Float32Array(v),new Float32Array(n),new Uint16Array(f),id,rgb);
  }
  return {id:'personal',center:[0,0,0],extent:[1,1,.18],
    parts:[part(verts,norms,faces,'stamp',[.12,.3,.4]),part(sides,sideNormals,discs,'Coin gold',[.99,.75,.34])]};
}
miniatures.personal=makeCoin();
const prints=new Map();
function discardStamps(){for(const t of prints.values())gl.deleteTexture(t);prints.clear();}
function chamber({lid=1,items=[],paint=skin(0),yaw=-.36,pitch=.47,zoom=1,clock=0,soft=false,solo=null,lift=0,soloYaw=null,soloPitch=.16}={}){
  const ratio=canvas.width/canvas.height;
  const hinge=compose(pos(0,1.16,-1.01),tilt(-lid*105*PI/180),pos(0,-1.16,1.01));
  const accents=color(paint.shell),lining=color(paint.inside),metal=color(paint.metal);
  const style=['lapis','wood','marble','custom'].indexOf(paint.grain);
  const tray=[];
  let camera;
  if(solo){
    tray.push(...tokenParts(solo,[0,0,0],turn(soloYaw??(solo.id==='expectations'?-.065:-.27)),1.36));
    camera=frameCamera(ratio,0,soloPitch,4,0,4.55*min(1,ratio));
  }else{
    const here=1.-(1.-lid)**2;
    const dist=max(7.05/ratio,5.65+here*1.22)/zoom;
    camera=frameCamera(ratio,yaw,pitch,dist,1.0+.47*here+lift,2.79);
    for(const node of boxMeshes){
      for(const part of node.parts){
        const kind={shell:1,inset:2,lining:3,gold:4,gem:6}[part.name]||0;
        tray.push({part,object:node.id.startsWith('Lid')?hinge:identity,
          base:kind===1||kind===2?accents:part.rgb,kind});
      }
    }
    // A padded insert sits just inside the velvet walls.
    tray.push({part:ground,object:compose(pos(0,.496,0),scale(.232,1,.132)),kind:3,base:lining});
    // A grid keeps even the largest set of symbols below the closed lid.
    for(const [i,item] of items.entries()){
      const t=item.progress??1;
      if(t<=0)continue;
      const x=i<8?[-.31,.31,-.93,.93][i%4]:[-.54,.54,-1.08,1.08,0][i-8];
      const z=i<4?-.48:i<8?0:.48;
      const fly=soft?1:ramp(.40,1,t);
      const size=mix(.87,.381,fly)*(soft?1:ramp(0,.24,t));
      const piece=modelFor(item);
      if(!piece.rest){
        let lowest=1e5;
        for(const {vertices:v} of piece.parts)for(let j=1;j<v.length;j+=3){
          lowest=min(lowest,cos(.65)*(v[j]-piece.center[1])+sin(.65)*(v[j+1]-piece.center[2]));
        }
        piece.rest=.498-.381*lowest/max(...piece.extent);
      }
      const xyz=[x*fly,mix(1.93,piece.rest,fly)+.09*sin(fly*PI),mix(.37,z,fly)];
      const rot=compose(turn(-yaw*(1-fly)-.34*sin(TAU*t)*(1-fly)),tilt(-.23-.42*fly));
      tray.push(...tokenParts(item,xyz,rot,max(.0001,size),1-fly));
    }
  }
  gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND);gl.depthMask(true);
  if(!solo){
    gl.bindFramebuffer(gl.FRAMEBUFFER,shadowFB);gl.viewport(0,0,1024,1024);gl.clear(gl.DEPTH_BUFFER_BIT);
    depthProgram({camera:solar});
    for(const {part,object} of tray){depthProgram({object});drawPart(part);}
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
  }
  gl.viewport(0,0,canvas.width,canvas.height);
  gl.disable(gl.DEPTH_TEST);gl.clearColor(.035,.09,.137,1);gl.clear(gl.DEPTH_BUFFER_BIT|gl.COLOR_BUFFER_BIT);
  if(!solo){
    stageProgram({aspect:ratio,tint:accents,texCloud:0});screen();
    dust({aspect:ratio,depth:soft?0:clock*.24,speed:0,origin:[.02,.04],hue:accents},1);
  }
  gl.enable(gl.DEPTH_TEST);
  modelProgram({...camera,sun:solar,accent:accents,metal,lining,pattern:style,texCloud:0,
    texSkin:1,texShadow:2,texIcon:3,inside:solo?0:lid*(.34+min(1,items.length*.16)),
    orbCenter:[miniatures.expectations.center[0],miniatures.expectations.center[1]+.03175,miniatures.expectations.center[2]],
    stamp:0,seal:solo?0:1.-ramp(0,.43,lid),useShadows:solo?0:1});
  if(!solo){
    gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
    modelProgram({kind:9,object:identity,base:accents});drawPart(ground);
    gl.disable(gl.BLEND);
  }
  // Draw the shell after every opaque surface, including the lid.
  const shells=[];
  for(const {part,object,kind,base,stamp=0,personal} of tray){
    if(kind===11){shells.push({part,object,kind,base});continue;}
    if(personal)stampFor(personal);
    modelProgram({kind,object,base,stamp});drawPart(part);
  }
  if(shells.length){
    gl.enable(gl.CULL_FACE);gl.cullFace(gl.BACK);
    gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);
    for(const {part,object,kind,base} of shells){
      modelProgram({kind,object,base});drawPart(part);
    }
    gl.depthMask(true);gl.disable(gl.BLEND);gl.disable(gl.CULL_FACE);
  }
  gl.bindVertexArray(null);
}
