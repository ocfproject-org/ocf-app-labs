#!/usr/bin/env node
/** CPU-side unit tests for the viewer. A recording graphics stub verifies draw calls. */
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const path=require('node:path'),crypto=require('node:crypto');
const root=path.dirname(__dirname);
const html=fs.readFileSync(path.join(root,'android/app/src/stillwater/assets/stillwater/index.html'),'utf8');
const assets=html.split('application/json">')[1].split('</script>')[0];
const script=html.split('<script>')[1].split('</script>')[0];
const index=JSON.parse(fs.readFileSync(path.join(root,'docs/third-party/stillwater/anchors.json'),'utf8'));
let bufferID=0,shaderID=0,programID=0,draws=0,tick,expected=0,record=[],deleted=0;
const movie=process.argv.includes('--movie');
const save=movie||process.argv.includes('--record');
const out=path.join(root,'build','draws');
if(save)fs.mkdirSync(out,{recursive:true});
function checkFinite(array){
  for(const x of array)if(!Number.isFinite(x))throw Error('Non-finite element');
}
const graphics={
  createProgram:()=>++programID,createShader:()=>++shaderID,createBuffer:()=>++bufferID,
  deleteBuffer(){deleted++;},getUniformLocation:(pid,name)=>name,getShaderParameter:()=>true,getProgramParameter:()=>true,
  shaderSource(id,source){if(save)fs.writeFileSync(path.join(out,id+'.glsl'),source);},
  bufferData(target,arr){
    checkFinite(arr);
    if(save){
      const fn='data-'+record.length+'-'+expected+'.bin';
      fs.writeFileSync(path.join(out,fn),Buffer.from(arr.buffer,arr.byteOffset,arr.byteLength));
      record.push(['bufferData',target,fn]);
    }
  }
};
const gl=new Proxy(graphics,{get(o,k){
  if(k in o)return o[k];
  if(k===k.toUpperCase())return k;
  return (...args)=>{
    if(k==='drawElements'||k==='drawArrays')draws++;
    for(const a of args)if(Array.isArray(a))checkFinite(a);
    if(save)record.push([k,...args]);
  };
}});
const names=Object.keys(index.bodyMap);
const elements={};
const element=()=>({clientWidth:910,clientHeight:820,children:[],dataset:{},style:{setProperty(){}},
  remove(){},replaceChildren(...a){this.children=a;},append(...a){this.children.push(...a);},
  addEventListener(){},attributes:{},setAttribute(k,v){this.attributes[k]=v;},focus(){},getContext:()=>gl,get childElementCount(){return this.children.length;}});
const get=id=>elements[id]??=element();
get('assets').textContent=assets;get('chakra').checked=true;get('stageSize').value=100;
get('error').hidden=true;get('showLabels').checked=true;
get('quality').options=['auto','full','balanced'].map(value=>({value}));
get('tint').options=['multi','white','lilac','gold','blue','green'].map(value=>({value}));
get('system').options=names.map(value=>({value}));
get('poses').children=['seated','standing','supine'].map(p=>({...element(),dataset:{p}}));
get('fields').children=['off','rebal','sphere'].map(f=>({...element(),dataset:{f}}));
const context={document:{getElementById:get,createElement:element,documentElement:{}},window:{devicePixelRatio:1},
  matchMedia:()=>({matches:true}),requestAnimationFrame:f=>{tick=f;},ResizeObserver:class{observe(){}},
  URL,Blob,TextDecoder,atob,console};
vm.runInNewContext(script,context);
const api=context.window.OCF;
function step(options,label){
  const before=draws;
  api.set({...options,play:false});api.seek(movie?expected/24:2.1);
  tick(300);
  assert(draws>=before+4);
  expected++;
  if(save){fs.writeFileSync(path.join(out,label+'.json'),JSON.stringify(record));record=[];}
}
for(const [pose,data] of Object.entries(index.poses)){
  const encoded=JSON.parse(assets)[pose];
  const receipt=JSON.parse(fs.readFileSync(path.join(root,'docs/third-party/stillwater/runtime-receipt.json'),'utf8'));
  assert.equal(crypto.createHash('sha256').update(Buffer.from(encoded,'base64')).digest('hex'),receipt.reviewed_source_sha256['models/'+pose+'.glb']);
  step({pose,field:'rebal',chakra:'all',system:'off',labels:false},pose);
  assert.equal(Object.keys(api.points()).length,63);
  for(const [key,p] of Object.entries(data.points)){
    assert.deepEqual(JSON.parse(JSON.stringify(api.points()[key])),p);
  }
  for(const system of names){
    step({field:'off',system,chakra:'off'},pose+'-'+system);
  }
  for(const id of Object.keys(data.points).filter(s=>s.startsWith('chakra-'))){
    step({field:'rebal',system:'off',chakra:id,labels:true},pose+'-'+id);
    assert.equal(get('labels').childElementCount,1);
  }
  for(const expansion of [0,.38,1]){
    step({field:'sphere',expansion,chakra:'all'},pose+'-ball-'+expansion);
    assert.equal(get('labels').childElementCount,7);
  }
  get('view').clientWidth=390;get('view').clientHeight=400;
  step({field:'off',system:'nerves',chakra:'all'},pose+'-compact');
  get('view').clientWidth=910;get('view').clientHeight=820;
}
assert(deleted>0,'Old pose GPU buffers must be released');
assert(api.status().ready);
const centers=Object.keys(index.poses.seated.points).filter(k=>k.startsWith('chakra-'))
  .map((id,i)=>({id,strength:i===3?1:0.3,color:i===3?'#44ff88':'#8899ff',elapsed_ms:i*350}));
api.frame({pose:'supine',position_ms:6500,field:'sphere',expansion:.42,overlay:true,
  selected:'chakra-heart',system:'combined',labels:true,region:'body-heart',
  centers,reducedMotion:false});tick(300);
assert.equal(api.status().clock,6.5);assert.equal(api.status().pose,'supine');
assert.equal(api.status().selected,'chakra-heart');assert.equal(api.status().field,'sphere');
assert.equal(api.snapshot().system,'combined');assert.equal(api.snapshot().region,'body-heart');
assert.equal(api.snapshot().overlay,true);assert.equal(api.snapshot().expansion,.42);
api.frame({pose:'supine',position_ms:6500,field:'sphere',expansion:.42,overlay:true,
  selected:'chakra-heart',system:'combined',labels:true,region:'body-heart',
  centers,reducedMotion:true});tick(300);
assert.equal(api.status().clock,0);
api.manual();assert.equal(api.status().playing,false);
api.set({pose:'standing',field:'rebal',chakra:'all',labels:true,speed:.75,quality:'balanced',tint:'lilac',
  clockwise:true,overlay:false,region:'all',system:'off',play:false});
tick(300);assert.equal(api.snapshot().quality,'balanced');assert.equal(api.snapshot().clockwise,true);
for(const lang of ['es','pt','fr','en']){api.locale(lang);tick(300);assert.equal(context.document.documentElement.lang,lang);}
// Exercise real in-page choice click handlers, not merely the native bridge.
// Platform select popups have no role in Android hybrid WebView controls.
function choose(id,value){
 const summary=get(id+'ChoiceButton'),list=get(id+'ChoiceList');
 summary.onclick();assert.equal(summary.attributes['aria-expanded'],'true');assert.equal(list.hidden,false);
 const option=list.children.find(b=>b.dataset.value===value);assert(option,`${id} option ${value}`);
 option.onclick();assert.equal(summary.attributes['aria-expanded'],'false');assert.equal(list.hidden,true);
 assert.equal(option.attributes['aria-pressed'],'true');
}
api.set({system:'nerves',chakra:'off',play:false});
for(const name of names){choose('system',name);assert.equal(api.snapshot().system,name);tick(300);}
choose('region','body-heart');assert.equal(api.snapshot().region,'body-heart');
choose('tint','gold');assert.equal(api.snapshot().tint,'gold');
choose('quality','full');assert.equal(api.snapshot().quality,'full');
get('qualityChoiceButton').onclick();get('qualityChoice').onkeydown({key:'Escape',preventDefault(){}});assert.equal(get('qualityChoiceList').hidden,true);
api.locale('fr');assert.match(get('tintChoiceButton').attributes['aria-label'],/Couleur du champ/);
console.log('Verified',expected,'supplied states and',draws,'draw calls; actual in-page choices, timed guide, labels, region, locale, palette, direction and GPU buffer retirement.');
