'use strict';
const data=/*DATA*/, guide=/*GUIDE*/;
const $=id=>document.getElementById(id);
const PI=Math.PI,TAU=2*PI,{sin,cos,abs,max,min}=Math;
const clamp=(x,a=0,b=1)=>min(b,max(a,x));
const mix=(a,b,x)=>a+(b-a)*x;
const ease=t=>clamp(t)**2*(3-2*clamp(t));
const ramp=(a,b,t)=>ease((t-a)/(b-a));
const color=s=>s.match(/[a-f0-9]{2}/ig).map(c=>parseInt(c,16)/255);
const lerp=(a,b,t)=>a.map((x,i)=>mix(x,b[i],t));
function binary(str){
  const bin=atob(str),bytes=new Uint8Array(bin.length);
  for(let i=0;i<bin.length;i++)bytes[i]=bin.charCodeAt(i);
  return bytes;
}
function rng(seed){
  return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
}
// Column vectors, glTF convention. The camera looks down its local negative Z axis.
const identity=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];
function multiply(a,b){
  let out=[];
  for(let i=0;i<4;i++)for(let j=0;j<4;j++)
    out.push(a[j]*b[4*i]+a[j+4]*b[4*i+1]+a[j+8]*b[4*i+2]+a[j+12]*b[4*i+3]);
  return out;
}
const compose=(...ms)=>ms.reduce(multiply);
const pos=(x,y,z)=>[1,0,0,0,0,1,0,0,0,0,1,0,x,y,z,1];
const scale=(x,y=x,z=x)=>[x,0,0,0,0,y,0,0,0,0,z,0,0,0,0,1];
const tilt=a=>[1,0,0,0,0,cos(a),sin(a),0,0,-sin(a),cos(a),0,0,0,0,1];
const turn=a=>[cos(a),0,-sin(a),0,0,1,0,0,sin(a),0,cos(a),0,0,0,0,1];
const roll=a=>[cos(a),sin(a),0,0,-sin(a),cos(a),0,0,0,0,1,0,0,0,0,1];
const perspective=(f,ratio)=>[f/ratio,0,0,0,0,f,0,0,0,0,-1.005,-1,0,0,-.2005,0];
function shader(type,source){
  const s=gl.createShader(type);
  gl.shaderSource(s,'#version 300 es\nprecision highp float;\n'+source);
  gl.compileShader(s);
  if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(s));
  return s;
}
function program(vs,fs){
  const p=gl.createProgram();
  gl.attachShader(p,shader(gl.VERTEX_SHADER,vs));
  gl.attachShader(p,shader(gl.FRAGMENT_SHADER,fs));
  gl.linkProgram(p);
  if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw new Error(gl.getProgramInfoLog(p));
  const loc=new Map();
  return function(uniforms){
    gl.useProgram(p);
    for(const [k,v] of Object.entries(uniforms)){
      if(!loc.has(k))loc.set(k,gl.getUniformLocation(p,k));
      const l=loc.get(k);
      if(l===null)continue;
      if(k.startsWith('tex'))gl.uniform1i(l,v);
      else if(typeof v==='number')gl.uniform1f(l,v);
      else if(v.length===16)gl.uniformMatrix4fv(l,false,v);
      else gl['uniform'+v.length+'fv'](l,v);
    }
  };
}
function tex(unit,source=null){
  gl.activeTexture(gl.TEXTURE0+unit);
  const t=gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D,t);
  if(source instanceof Uint8Array)gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,512,512,0,gl.RGBA,gl.UNSIGNED_BYTE,source);
  else gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,source||document.createElement('canvas'));
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  return t;
}
const quadVS=`
out vec2 clip;
void main(){
  clip=vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.;
  gl_Position=vec4(clip,0.,1.);
}`;
const screen=()=>{gl.bindVertexArray(null);gl.drawArrays(gl.TRIANGLES,0,3);};
const canvas=$('scene');
const gl=canvas.getContext('webgl2',{alpha:false,antialias:location.hash!=="#film",preserveDrawingBuffer:true,powerPreference:'low-power'});
if(!gl){
  $('problem').hidden=false;
  throw new Error('This viewer needs WebGL 2.');
}
tex(0,binary(data.noise));
