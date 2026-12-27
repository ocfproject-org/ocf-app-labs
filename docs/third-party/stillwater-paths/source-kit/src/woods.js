// Two repeating, deterministic, first-person landscape walks.
// World units are metres. The trail runs along +Z, elevation along +Y.
// Both sets of plants share a small procedurally painted cutout atlas.
// Geometry is built once. A moving window of sections is drawn along the route.
const renderWoods = (() => {
  const length = 192;
  const wave = TAU / length;
  const section = 4;
  const landscapes = {};
  let sheet, surface, horizon, glow, motes, alphaCut;

  // The botanical cutouts are drawn locally. Every flower cluster, pine,
  // branch and grass tuft occupies its own plane in the scene.
  function paintAtlas() {
    const image=document.createElement('canvas');
    const n=384;
    image.width=image.height=n*4;
    const ctx=image.getContext('2d',{willReadFrequently:true});
    const random=rng(25055);
    const pick=arr=>arr[Math.floor(random()*arr.length)];
    const dot=(x,y,a,b,c,angle=0)=>{
      ctx.fillStyle=c;
      ctx.beginPath();
      ctx.ellipse(x,y,a,b,angle,0,TAU);
      ctx.fill();
    };
    function twig(x,y,u,v,w,c){
      ctx.strokeStyle=c;
      ctx.lineWidth=w;
      ctx.beginPath();
      ctx.moveTo(x,y);
      ctx.lineTo(u,v);
      ctx.stroke();
    }
    function blade(x,y,u,v,w,c,bow=0){
      ctx.fillStyle=c;
      ctx.beginPath();
      ctx.moveTo(x-w,y);
      ctx.quadraticCurveTo((x+u)/2+bow,(y+v)/2-abs(bow),u,v);
      ctx.quadraticCurveTo((x+u)/2+bow+w,(y+v)/2-abs(bow),x+w,y);
      ctx.fill();
    }
    function tile(i,draw){
      ctx.save();
      ctx.translate((i%4)*n,Math.floor(i/4)*n);
      ctx.scale(n/400,n/400);
      ctx.beginPath();
      ctx.rect(5,5,390,390);
      ctx.clip();
      // Leave room for leaf tips around the outer branches.
      if(i===8||i===9){ctx.translate(200,392);ctx.scale(.665,.862);ctx.translate(-200,-392);}
      if(i===12||i===13){ctx.translate(200,392);ctx.scale(.758,.982);ctx.translate(-200,-392);}
      draw();
      ctx.restore();
    }
    // Two kinds of grass, a fern and small, round woodland leaves.
    for(let id=0;id<2;id++)tile(id,()=>{
      for(let i=0;i<110;i++){
        let x=200+(random()-.5)*244, dx=(x-200)*.66+random()*114-57;
        let y=42+random()*247+abs(dx)*.6;
        const shade=id?['#b69e34','#ffef88','#ffc74c','#f5da61','#e8e670']
                      :['#71973c','#406e37','#68902c','#a7c344','#97be60','#8eaa35'];
        blade(x,397,x+dx,y,1.5+random()*5,pick(shade),-dx*.29);
        if(id&&random()<.17)blade(x+dx,y,x+dx+dx*.2,y-62,4.5,'#ffe694',1);
      }
    });
    tile(2,()=>{
      for(let k=-4;k<=4;k++){
        let off=k*40+random()*16;
        let reach=350-abs(off)*.97-random()*55;
        let prevX=200, prevY=397;
        for(let j=1;j<=22;j++){
          let t=j/22, x=200+off*t, y=397-reach*(1-(1-t)**1.6);
          twig(prevX,prevY,x,y,3.7-t*2,'#8fbc42');
          if(j>3)for(let side of [-1,1]){
            let size=6+24*sin(PI*t)**.7;
            blade(x,y,x+off*.083+side*size,y-19-side*size*min(1.2,off/132)*-.54,
                  4.6,side===1?'#a3d64c':pick(['#559249','#79ac45']),side*3);
          }
          prevX=x;prevY=y;
        }
      }
    });
    tile(3,()=>{
      for(let i=0;i<17;i++){
        let dx=random()*310-155,y=70+random()*170;
        twig(200,397,200+dx,y,3.5,'#609343');
        for(let j=1;j<=4;j++){
          const side=j%2?-1:1;
          dot(200+dx*j/4+side*15,397+(y-397)*j/4,25,13,
              pick(['#467938','#77aa3f','#99c35c','#b6cc59']),side*.69);
        }
      }
    });
    // Poppies, daisies, lupines and yellow buttercups.
    for(let id=4;id<=7;id++)tile(id,()=>{
      for(let i=0;i<(id===6?5:9);i++){
        const x=65+random()*270,y=76+random()*162;
        twig(200+(x-200)*.64,397,x,y,3.9,'#669343');
        for(let j=0;j<3;j++){
          const side=j%2?-1:1,t=.3+j*.22;
          blade(mix(x,200+(x-200)*.64,t),mix(y,397,t),x+side*36,mix(y,397,t)-44,8.5,'#89b34a');
        }
        if(id===6){
          for(let j=0;j<15;j++){
            const dx=(j%2-.5)*(19-j);
            dot(x+dx,y+39-j*7,10-j*.36,9-j*.28,
                pick(j<8?['#7454ff','#9f69f4','#6645c8']:['#c79fff','#ece0ff']));
          }
        }else{
          const r=13+random()*10;
          const petals=id===4?6:11;
          const petal=id===4?pick(['#ff564b','#ff3846','#fc5744']):id===5?'#fffef5':'#ffdb32';
          for(let j=0;j<petals;j++){
            let a=TAU*j/petals;
            dot(x+.68*r*cos(a),y+.62*r*sin(a),r*.68,r*(petals===6?.51:.25),petal,a);
          }
          dot(x,y,r*.47,r*.4,id===4?'#451e34':'#ffa22e');
        }
      }
    });
    function foliage(x,y,a,size,level,tones){
      let u=x+size*sin(a),v=y-size*cos(a);
      twig(x,y,u,v,max(1.6,size*.097),'#52432f');
      if(level){
        for(let k=0;k<3;k++){
          foliage(u,v,a+(k-1)*.83+random()*.43-.22,size*(.58+random()*.24),level-1,tones);
        }
      }else{
        for(let k=0;k<18;k++){
          const dx=(random()-.5)*53,dy=(random()-.5)*43;
          dot(u+dx,v+dy,5+random()*7,3+random()*4,tones[dy<-13?2:dy>7?0:1],random()*PI);
        }
      }
    }
    for(const id of [8,9])tile(id,()=>{
      for(let i=0;i<3;i++)foliage(201,392,(i-1)*.57+random()*.25,103,3,
        id===8?['#215242','#437535','#7ea937']:['#4a782d','#87af42','#c2da5c']);
    });
    // Silhouetted spruce sprays. Use an uneven live edge and bark visible
    // through the inner canopy so distant trees do not read as solid cones.
    for(const id of [10,11])tile(id,()=>{
      blade(200,397,195,9,15,'#554337');
      const colors=id===10?['#133935','#1a4739','#24543e','#42704c']
                          :['#2a503e','#3c6a41','#4f7b35','#83a549'];
      for(let j=0;j<77;j++){
        const t=(j+1)/78;
        let side=random()<.5?-1:1;
        const s=(1-t*.92)*(.38+random()*.62);
        const y=344-t*313;
        const w=side*s*159;
        let c=pick(colors);
        twig(198,y,198+w,y+35*s,3.2,c);
        for(let k=1;k<=16;k++){
          let f=k/16,u=198+w*f,v=y+37*s*f+sin(f*PI)*6;
          for(let d=0;d<3;d++){
            blade(u,v,u+side*(7+random()*21)*(1-.56*t),v+random()*33-15,4.6,c);
          }
        }
      }
    });
    for(const id of [12,13])tile(id,()=>{
      blade(201,395,192,74,17,'#5a4338');
      for(let k=0;k<5;k++){
        foliage(201,299+13*cos(k),(k-2)*.393,72+random()*16,3,
            id===12?['#345b2e','#6a903a','#adc84a']:['#716828','#ba8d2e','#ffc048']);
      }
    });
    // A small cluster of scarlet woodland mushrooms.
    tile(14,()=>{
      for(let [x,y,r] of [[240,102,110],[128,184,81],[294,253,55]]){
        blade(x,398,x,y,25,'#eedaa5');
        dot(x,y+31,r,26,'#ffc376');
        ctx.fillStyle='#ec4930';
        ctx.beginPath();
        ctx.ellipse(x,y+27,r,r*.82,0,PI,TAU);
        ctx.fill();
        for(let j=0;j<9;j++){
          dot(x+chooseSpot()*r,y+r*chooseSpot()*.39,r*.061,r*.049,'#ffe4b8');
        }
      }
      function chooseSpot(){return (random()-.5)*1.18;}
    });
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);
    const obj=tex(7,image);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);
    return obj;
  }

  // All terrain and planting coordinates are periodic. At the seam both
  // position and camera direction agree, even when scrubbing backwards.
  function center(z){
    return 4.5*sin(wave*z*2)+1.44*sin(wave*z*5+.5)+.58*sin(wave*z*9+2.8);
  }
  function grade(z){
    return .59*sin(wave*z*3+.5)+.89*cos(wave*z);
  }
  function elevation(z,x,field){
    const u=abs(x),t=wave*z;
    return grade(z)+ramp(.72,4,u)*(.31+.18*cos(x*1.9+t*12)+.11*sin(x*2.4-t*31))
        +ramp(2,13,u)*(.7+.53*cos(t*4+x*.48)+.56*sin(t*7+x*.35))
        +ramp(5,55,u)*(field?1.65:2.9)*(1.52+sin(t*2+x*.16)+.41*cos(x*.13+t*6));
  }
  function bake(field){
    const random=rng(field?24570:62349);
    const choose=(a,b)=>a+random()*(b-a);
    const sign=()=>random()>.5?1:-1;
    const point=(z,x)=>[center(z)+x,elevation(z,x,field),z];
    // Interleaved position, local coordinates, type, tint, wind factor.
    let dst,current;
    const chunks=[[],[],[]];
    function tri(p,a,b,kind,c,wind=0){
      dst.push(p[0],p[1],p[2],a,b,kind,c[0],wind);
    }
    function plant(p,w,h,id,shade,angle=0,sway=.1,tip=0){
      let [x,y,z]=p;
      // Impostors at the far tree line face the walker. In this case the
      // last vertex channel holds the full card width instead of wind.
      const turnToTrail=id>=10;
      let dx=turnToTrail?0:cos(angle)*w*.5,dz=turnToTrail?0:sin(angle)*w*.5;
      const base=turnToTrail?w:0;
      if(turnToTrail)sway=w;
      let l=[x-dx,y,z-dz],r=[x+dx,y,z+dz];
      let u=[x-dx+tip,y+h,z-dz],v=[x+dx+tip,y+h,z+dz];
      let c=[shade,shade,shade];
      tri(l,0,1,id,c,base);tri(r,1,1,id,c,base);tri(u,0,0,id,c,sway);
      tri(u,0,0,id,c,sway);tri(r,1,1,id,c,base);tri(v,1,0,id,c,sway);
    }
    function link(start,end,r1,r2,n,kind,shade){
      let [x,y,z]=start,[u,v,w]=end;
      for(let j=0;j<n;j++){
        let a=TAU*j/n,b=TAU*(j+1)/n;
        const bottom=t=>[x+cos(t)*r1,y,z+sin(t)*r1];
        const top=t=>[u+cos(t)*r2,v,w+sin(t)*r2];
        const col=t=>{
          let q=shade*(.65+.35*cos(t-1.35));
          return [q,q,q];
        };
        let c=col(a),d=col(b);
        tri(bottom(a),a,y,kind,c); tri(bottom(b),b,y,kind,d);tri(top(a),a,v,kind,c);
        tri(top(a),a,v,kind,c);tri(bottom(b),b,y,kind,d);tri(top(b),b,v,kind,d);
      }
    }
    function trunk(p,r,h){
      const [x,y,z]=p;
      const dx=choose(-.62,.62),dz=choose(-.62,.62);
      link([x,y-.28,z],[x,y+.51,z],r*1.6,r,10,-2,1);
      link([x,y+.51,z],[x+dx,y+h,z+dz],r,r*.45,10,-2,1);
      for(let j=0;j<5;j++){
        let a=TAU*j/5,l=choose(1.74,3.04)*r;
        const tx=x+l*cos(a),tz=z+l*sin(a);
        const floor=elevation(tz,tx-center(tz),field);
        link([tx,floor-.29,tz],[x+.69*r*cos(a),y+.63,z+.69*r*sin(a)],r*.48,r*.29,5,-2,.83);
      }
      for(let j=0;j<8;j++){
        let a=j*2.4;
        const d=choose(1.1,2.3),u=x+dx*.6+d*cos(a),w=z+dz*.6+d*sin(a);
        const hh=y+h*(.39+.065*j)+choose(-.15,.3);
        link([x+dx*.5,hh-.56,z+dz*.5],[u,hh+.45,w],.146,.043,5,-2,.91);
        let leaf=random()<.72?8:9;
        plant([u,hh+.28,w],choose(3.55,6.03),choose(2.43,4.13),leaf,choose(.8,1.18),choose(-.63,.63),.16,cos(a)*.89);
      }
    }
    function stone(p,r){
      let [x,y,z]=p;
      let h=r*choose(.65,1.32),d=r*.26;
      const angle=choose(0,TAU),shade=choose(.5,.92);
      function pt(i,s,u){
        let a=TAU*i/7+angle;
        return [x+s*r*cos(a)+d*u,y+u*h+sin(4*a)*h*.155,z+s*r*.78*sin(a)];
      }
      for(let i=0;i<7;i++){
        let a=pt(i,1,-.26),b=pt(i+1,1,-.26),c=pt(i,.69,.58),d=pt(i+1,.69,.58);
        let s=shade*choose(.5,.84),k=[s,s,s],m=[shade,shade,shade];
        tri(a,0,0,-3,k);tri(b,0,0,-3,k);tri(c,0,0,-3,m);
        tri(c,0,0,-3,m);tri(b,0,0,-3,k);tri(d,0,0,-3,m);
        tri(c,0,0,-3,m);tri(d,0,0,-3,m);tri([x,y+h*.83,z],0,0,-3,[1,1,1]);
      }
    }
    function add(level){
      if(dst)chunks[current].push(new Float32Array(dst));
      dst=[];current=level;
    }
    for(let base=0;base<length;base+=section){
      add(0);
      const xs=[-108,-64,-39,-27,-18,-13,-9,-7,-5,-4,-3,-2,-1.5,-1,-.5,0,.5,1,1.5,2,3,4,5,7,9,13,18,27,39,64,108];
      function floor(z,x){tri(point(z,x),x,z,-1,[1,1,1]);}
      for(let z=base;z<base+section;z+=.5){
        for(let j=1;j<xs.length;j++){
          let x=xs[j-1],u=xs[j];
          floor(z,x);floor(z,u);floor(z+.5,x);
          floor(z+.5,x);floor(z,u);floor(z+.5,u);
        }
      }
      const localZ=()=>base+section*random();
      for(const side of [-1,1]){
        for(let j=0;j<(field?11:28);j++){
          let z=localZ(),x=side*(field?choose(24,61):choose(6,34));
          const h=field?choose(4,11):choose(8,16);
          let p=point(z,x);p[1]-=1.25;
          const width=h*choose(.34,.66),species=random()<.64?10:11;
          const shade=choose(.58,1.06),angle=choose(-.47,.47);
          if(field||j%2===0)plant(p,width,h,species,shade,angle,.14);
        }
        if(field&&random()<.5){
          let p=point(localZ(),side*choose(10,27)),h=choose(4.25,8);
          p[1]-=.31;
          plant(p,h*.86,h,random()<.88?12:13,.95,choose(-.23,.23),.12);
        }
      }
      add(1);
      for(const side of [-1,1]){
        if(!field){
          trunk(point(localZ(),side*choose(2.35,4.71)),choose(.21,.54),choose(8.5,13));
          trunk(point(localZ(),side*choose(5.38,9.22)),choose(.18,.47),choose(9,16));
        }
        for(let j=0;j<57;j++){
          let z=localZ(),x=side*choose(1.95,field?21:12),p=point(z,x);
          p[1]-=.13;
          let h=choose(.61,1.175);
          const id=field?(random()<.35?1:0):(random()<.6?3:0);
          plant(p,h*1.96,h,id,choose(.68,1.09),choose(-1.34,1.34),.06);
        }
        for(let j=0;j<(field?1:5);j++){
          const p=point(localZ(),side*choose(1.37,7.4));
          stone(p,choose(.13,field?.38:.81));
        }
        if(!field){
          for(let j=0;j<5;j++){
            let p=point(localZ(),side*choose(3,12)),h=choose(1.39,3.48);
            p[1]-=.49;
            plant(p,h*1.26,h,random()<.5?8:9,choose(.68,.99),choose(-.56,.56),.132);
          }
        }
      }
      add(2);
      for(const side of [-1,1]){
        for(let j=0;j<130;j++){
          let z=localZ(),u=random(),x=side*(.84+3.74*u*u+.071*sin(wave*z*21));
          let h=(field?.14:.092)+choose(.145,.429)*(.47+.94*u);
          let p=point(z,x);p[1]-=.055;
          const id=field?(random()<.31?1:0):(random()<.73?0:3);
          plant(p,h*choose(1.73,3.05),h,id,choose(.65,1.14),choose(-1.38,1.38),h*.118);
        }
        for(let j=0;j<(field?60:22);j++){
          let z=localZ(),x=side*choose(1.13,field?8:5),h=choose(.362,.907);
          let p=point(z,x);p[1]-=.071;
          const type=field?4+Math.floor(random()*4):random()<.79?2:random()<.44?5:6;
          plant(p,h*(field?.94:1.16),h,type,choose(.82,1.21),choose(-1.04,1.04),.08);
        }
        if(!field && (base/section+(side>0?1:0))%3===0){
          const p=point(base+1.51,side*1.216);
          p[1]-=.035;
          plant(p,.421,.356,14,1.07,-side*.29,.006);
        }
        for(let j=0;j<10;j++){
          let x=side*choose(.02,1.21);
          stone(point(localZ(),x),choose(.012,.047));
        }
      }
    }
    add(0);
    return chunks.map((array,i)=>{
      const size=array.reduce((a,b)=>a+b.length,0);
      let bytes=new Float32Array(size),offset=0,offsets=[];
      for(let a of array){offsets.push(offset/8);bytes.set(a,offset);offset+=a.length;}
      offsets.push(offset/8);
      const vao=gl.createVertexArray();
      gl.bindVertexArray(vao);
      const vbo=gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER,vbo);
      gl.bufferData(gl.ARRAY_BUFFER,bytes,gl.STATIC_DRAW);
      for(let [slot,n,off] of [[0,3,0],[1,3,3],[2,2,6]]){
        gl.enableVertexAttribArray(slot);
        gl.vertexAttribPointer(slot,n,gl.FLOAT,false,32,4*off);
      }
      gl.bindVertexArray(null);gl.bindBuffer(gl.ARRAY_BUFFER,null);
      return {vao,offsets,range:[field?123:67,45,18][i],near:[20,12,4][i]};
    });
  }

  // All passes share the same camera and directional source. A slow sky layer
  // combines analytic scattering with multiple ridgelines at the far horizon.
  const atmosphere=`
    uniform float field,clock,aspect,focus,energy;
    uniform vec3 eye,tint;
    uniform vec4 head;
    uniform sampler2D texNoise;
    vec3 viewRay(vec2 uv){
      vec3 d=vec3(uv.x*aspect,uv.y,focus);
      d.yz=mat2(head.w,-head.z,head.z,head.w)*d.yz;
      d.xz=mat2(head.y,-head.x,head.x,head.y)*d.xz;
      return normalize(d);
    }
    vec3 sun(){return normalize(mix(vec3(.33,.47,1.),vec3(.25,.312,1.),field));}
    vec3 hue(vec3 c,float amount){
      float lum=dot(c,vec3(.29,.57,.14));
      vec3 target=(tint*1.12+.13)*(.29+lum*.85);
      return mix(c,target,clamp(energy*amount,0.,.9));
    }
    vec3 mist(vec3 ray){
      float aura=pow(max(dot(ray,sun()),0.),8.);
      return mix(mix(vec3(.306,.515,.484),vec3(.92,.914,.618),aura),
                 mix(vec3(.824,.757,.64),vec3(1.,.889,.661),aura),field);
    }
  `;
  function compile(){
    sheet=paintAtlas();
    alphaCut=gl.getParameter(gl.SAMPLES)>0?.06:.56;
    horizon=program(quadVS,atmosphere+`
      in vec2 clip; out vec4 frag;
      float ridge(float a,float f,float seed){
        vec2 p=vec2(a*f,seed);
        return texture(texNoise,p).r*.57 +texture(texNoise,p*2.43).g*.28+
                texture(texNoise,p*4.71).a*.15;
      }
      void main(){
        vec3 ray=viewRay(clip),sunDir=sun();
        float h=ray.y;
        float distanceToSun=length(ray-sunDir);
        vec3 haze=mist(ray);
        vec3 sky=mix(haze,mix(vec3(.088,.391,.478),vec3(.16,.526,.713),field),
                     smoothstep(-.071,.79,h));
        vec2 uv=ray.xz/max(.06,h+.07)*vec2(.063,.098)+vec2(.00032*clock,0);
        vec4 a=texture(texNoise,uv);
        vec4 b=texture(texNoise,uv*2.813);
        float cloud=a.r*.71+b.r*.22+b.a*.07;
        float opacity=smoothstep(.486,.727,cloud)*smoothstep(.06,.38,h);
        sky=mix(sky,mix(vec3(1.,.878,.766),vec3(.83,.847,.879),
          smoothstep(.54,.93,cloud)),opacity*.8);
        sky+=vec3(1.,.573,.22)*(.57*exp(-6.*distanceToSun)+
            .24*exp(-17.*distanceToSun))+.58*(1.-smoothstep(.043,.047,distanceToSun));
        float az=atan(ray.x,ray.z);
        float height=.055+.155*ridge(az,.203,.282)-.086*cos(az*6.17);
        height+=.057*ridge(az,.081,.545)+.068*abs(sin(az*7.61-.247));
        float range2=.032+.139*ridge(az,.419,.55)+.041*sin(az*8.5-.1);
        vec3 hills=mix(vec3(.319,.414,.506),haze,.37);
        hills+=.069*texture(texNoise,vec2(az*.62,h*.33)).r;
        hills+=vec3(.22,.19,.159)*smoothstep(.164,.216,h+.028*b.g+.059*ridge(az,.238,.328)-.081);
        sky=mix(sky,hills,1.-smoothstep(height-.0015,height+.0015,h));
        sky=mix(sky,mix(haze,vec3(.135,.286,.304),.42),
                 1.-smoothstep(range2-.0015,range2+.0015,h));
        sky=mix(haze,sky,smoothstep(-.05,.103,h));
        frag=vec4(hue(sky,.81),1.);
      }`);
    surface=program(atmosphere+`
      layout(location=0) in vec3 point;
      layout(location=1) in vec3 info;
      layout(location=2) in vec2 paint;
      uniform float offset,range;
      out vec3 coords;
      out vec3 infoOut;
      out vec3 shade;
      out vec3 ray;
      out float fade;
      void main(){
        vec3 p=point;
        float phase=p.z*1.07992247+p.x*1.76;
        float wind=paint.y;
        if(info.z>=10.){
          vec2 delta=p.xz-eye.xz+vec2(0.,offset);
          p.xz+=normalize(vec2(delta.y,-delta.x))*(info.x-.5)*paint.y;
          wind=(1.-info.y)*(info.z<13.5?.12:.006);
        }
        p.x+=wind*(.64*sin(clock*1.72+phase)+.36*sin(clock*.78+p.z*.5563237));
        coords=p;
        infoOut=info;
        shade=vec3(paint.x);
        vec3 d=p-eye; d.z+=offset;
        ray=d;
        fade=1.-smoothstep(range*.70,range,length(d.xz));
        d.xz=mat2(head.y,head.x,-head.x,head.y)*d.xz;
        d.yz=mat2(head.w,head.z,-head.z,head.w)*d.yz;
        gl_Position=vec4(d.x*focus/aspect,d.y*focus,1.00074*d.z-.11,d.z);
      }`,atmosphere+`
      uniform sampler2D texPlant;
      uniform float alphaCut;
      in vec3 coords,infoOut,shade,ray;
      in float fade;
      out vec4 frag;
      void main(){
        float id=floor(infoOut.z+.5);
        float kind=infoOut.z;
        vec2 uv=infoOut.xy;
        vec3 p=coords;
        vec3 dir=normalize(ray);
        float dist=length(ray);
        vec3 base;
        float cover=1.;
        if(kind>-.5){
          vec2 tile=vec2(mod(id,4.),floor(id/4.));
          vec4 plant=texture(texPlant,(tile+uv)*.25,-.42);
          cover=smoothstep(.17,.61,plant.a)*fade;
          if(cover<alphaCut)discard;
          float foot=1.-uv.y;
          base=(plant.rgb/max(plant.a,.24))*shade*(.57+.58*smoothstep(0.,.73,foot));
          if(kind>9.5 && kind<13.5)base*=.83;
          if(kind>3.5 && kind<7.5)base*=1.05;
        } else if(kind> -1.5){
          vec2 q=p.xz*vec2(.165,.1666667);
          vec4 sand=texture(texNoise,q);
          vec4 detail=texture(texNoise,q*8.);
          vec4 grains=texture(texNoise,q*28.);
          float drift=texture(texNoise,q*.28125).g;
          float track=abs(uv.x)+.59*(sand.g-.5)+.21*(detail.r-.5)+.32*(drift-.5);
          float dirt=1.-smoothstep(.655,1.103,track);
          vec3 soil=mix(vec3(.284,.182,.121),vec3(.733,.554,.345),sand.g*.42+.24*detail.r+.17*grains.a+field*.18);
          soil+=vec3(.091,.072,.049)*smoothstep(.04,.57,abs(uv.x));
          soil*=.828+detail.a*.225+grains.g*.095;
          soil+=vec3(.111,.086,.052)*smoothstep(.717,.79,sand.r+.07*grains.g);
          vec3 moss=mix(vec3(.084,.196,.139),vec3(.414,.551,.209),
                        .64*sand.r+.36*detail.g);
          vec3 grass=mix(vec3(.164,.316,.126),vec3(.758,.678,.22),.44*drift+.38*sand.r+.18*detail.g);
          base=mix(mix(moss,grass,field),soil,dirt);
          base*=.836+.264*grains.r;
        } else if(kind> -2.5){
          vec4 bark=texture(texNoise,vec2(uv.x*.31831,uv.y*.093));
          vec4 grain=texture(texNoise,vec2(uv.x*1.11408,uv.y*.173));
          float streak=grain.r*.38+.62*bark.g;
          base=mix(vec3(.097,.056,.045),vec3(.56,.329,.184),streak)*shade;
          base+=vec3(.067,.056,.038)*smoothstep(.59,.64,streak);
          base=mix(base,vec3(.17,.269,.09)*shade,(1.-smoothstep(.11,.94,uv.y+grain.r))*.664);
        } else {
          vec4 grit=texture(texNoise,p.xz*.494+p.y*.12);
          base=mix(vec3(.158,.165,.137),vec3(.54,.499,.397),grit.r)*shade;
          base=mix(base,vec3(.25,.353,.114),smoothstep(.57,.79,grit.g)*shade.r);
          cover=fade;
          if(cover<alphaCut)discard;
        }
        // The same projection falls across plants, trunks and soil.
        vec2 shadow=(p.xz-p.y*vec2(.66,1.83))*vec2(.067,13./192.);
        vec4 branches=texture(texNoise,shadow);
        float sunlit=smoothstep(.41,.615,branches.r*.65+.35*texture(texNoise,shadow*3.).g);
        float cloudShadow=texture(texNoise,shadow*(3./13.)+clock*.00083).b;
        vec3 diffuse=mix(mix(vec3(.388,.526,.576),vec3(1.28,1.16,.717),sunlit),
                         mix(vec3(.637,.707,.692),vec3(1.128,1.036,.86),
                         smoothstep(.126,.769,cloudShadow)),field);
        vec3 lit=base*diffuse;
        lit+=vec3(.016,.037,.042)*(1.-field);
        float k=mix(.039,.011,field);
        float fog=1.-exp(-k*max(0.,dist-1.));
        fog=max(fog,smoothstep(mix(42.,84.,field),mix(65.,120.,field),dist));
        vec3 scene=mix(lit,mist(dir),fog);
        frag=vec4(hue(scene,.328+.413*fog),cover);
      }`);
    // Motes drift in world space and pass behind solid plants and stone.
    // A modulo distance recycle is hidden by the far fade on the particles.
    motes=program(atmosphere+`
      uniform float pixels;
      out float amount;
      float hash(float n){return fract(sin(n*47.03)*32767.1);}
      void main(){
        float key=float(gl_VertexID)+1.;
        float z=192.*hash(key);
        float k=6.28318530718*z/192.;
        float x=4.5*sin(2.*k)+1.44*sin(5.*k+.5)+.58*sin(9.*k+2.8);
        float y=.59*sin(3.*k+.5)+.89*cos(k);
        x+=6.*hash(key+8.1)-3.+.319*sin(clock*.529+key*.77);
        y+=.46+3.98*hash(key+17.)+.28*sin(clock*.611+key*1.32);
        vec3 d=vec3(x-eye.x,y-eye.y,mod(z-eye.z+23.,192.)-23.);
        float r=length(d);
        amount=(.49+.369*sin(clock*.91+key))*
          smoothstep(.51,2.1,r)*(1.-smoothstep(5.,12.,r));
        d.xz=mat2(head.y,head.x,-head.x,head.y)*d.xz;
        d.yz=mat2(head.w,head.z,-head.z,head.w)*d.yz;
        gl_Position=vec4(d.x*focus/aspect,d.y*focus,1.00074*d.z-.11,d.z);
        gl_PointSize=clamp(.040*pixels*focus/max(.1,r),2.5,18.);
      }`,atmosphere+`
      in float amount;
      out vec4 frag;
      void main(){
        float d=length(gl_PointCoord-.5);
        float strength=exp(-14.*d)*1.86+exp(-7.*d)*.31;
        frag=vec4(mix(vec3(1.,.94,.53),tint,energy*.7)*amount*strength,1.);
      }`);
    glow=program(quadVS,atmosphere+`
      in vec2 clip;
      out vec4 frag;
      void main(){
        vec3 dir=viewRay(clip);
        vec3 light=sun();
        float d=length(dir-light);
        float halo=.13*exp(-1.87*d)+.26*exp(-8.*d)+.22*exp(-38.*d);
        float slope=(dir.x-light.x)/(max(.064,light.y-dir.y));
        float rays=texture(texNoise,vec2(slope*.041+clock*.00073,.68)).g;
        rays*=texture(texNoise,vec2(slope*.089-clock*.00041,.276)).r;
        rays*=.35*(1.-field)*smoothstep(-.35,.18,dir.y)*(1.-smoothstep(.27,.75,dir.y));
        rays*=1.-smoothstep(.21,.64,abs(dir.x-light.x));
        vec3 scatter=mix(vec3(.98,.921,.57),vec3(1.,.707,.296),field);
        frag=vec4(mix(scatter,tint,energy*.73)*(halo+rays),1.);
      }`);
  }
  return function renderWoods(s){
    const field=s.id==='meadow'?1:0;
    if(!sheet)compile();
    const batches=landscapes[field]??(landscapes[field]=bake(field));
    let z=(s.dist%length+length)%length;
    const yaw=s.yaw+Math.atan((center(z+7)-center(z-1))/8);
    const pitch=s.pitch-.104+Math.atan((grade(z+4)-grade(z-1))/5);
    const u={
      texPlant:7,texNoise:0,field,alphaCut,aspect:s.aspect,
      energy:s.mix||0,tint:s.tint||[1,1,1],clock:s.t,
      head:[sin(yaw),cos(yaw),sin(pitch),cos(pitch)],
      eye:[center(z)+s.sway,grade(z)+1.56+s.bob,z],
      focus:clamp(1.37*Math.sqrt(s.aspect/1.27),.84,1.715)
    };
    gl.activeTexture(gl.TEXTURE7);gl.bindTexture(gl.TEXTURE_2D,sheet);
    gl.activeTexture(gl.TEXTURE0);
    gl.disable(gl.BLEND);
    gl.disable(gl.CULL_FACE);
    gl.disable(gl.DEPTH_TEST);
    gl.depthMask(true);gl.clearDepth(1);gl.clear(gl.DEPTH_BUFFER_BIT);
    horizon(u);screen();
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LESS);
    gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE);
    const limit=Math.abs(yaw)+Math.atan(s.aspect/(u.focus*Math.cos(pitch)-abs(sin(pitch))));
    const behind=limit>=Math.PI/2?Math.sin(min(Math.PI/2,limit-Math.PI/2)):0;
    for(const {vao,offsets,range,near} of batches){
      gl.bindVertexArray(vao);
      for(const offset of [-length,0,length]){
        let start=max(0,Math.floor((z-offset-max(near,4+range*behind))/section));
        let end=min(length/section,Math.ceil((z-offset+range)/section));
        if(end<=start)continue;
        surface({...u,offset,range});
        gl.drawArrays(gl.TRIANGLES,offsets[start],offsets[end]-offsets[start]);
      }
    }
    gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE);
    gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);
    gl.depthMask(false);
    gl.bindVertexArray(null);
    motes({...u,pixels:canvas.height});
    gl.drawArrays(gl.POINTS,0,field?960:1430);
    gl.depthMask(true);
    gl.disable(gl.DEPTH_TEST);
    glow(u);screen();
    gl.disable(gl.BLEND);
    gl.blendFunc(gl.ONE,gl.ZERO);
  };
})();
