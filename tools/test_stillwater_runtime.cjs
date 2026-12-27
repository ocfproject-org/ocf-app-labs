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
let captureMotion=false,geometry=[];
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
    if(captureMotion)geometry.push(crypto.createHash('sha256').update(Buffer.from(arr.buffer,arr.byteOffset,arr.byteLength)).digest('hex'));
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
const context={document:{addEventListener(){},getElementById:get,createElement:element,documentElement:{}},window:{devicePixelRatio:1},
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

// Advance the actual renderer between sparse native samples. Its cue clock
// deliberately covers only 26 s, whereas the field phase must use real time.
// The geometry upload hashes prove motion with no REBAL overlay, not just
// a changing JS status value. Test both detailed and balanced geometry.
captureMotion=true;
let motionNow=1000;
function motionTick(){
  geometry=[];tick(motionNow+=1000/60);
  return geometry.join(':');
}
const fieldSample=(field,overlay,motionMs,playing,extra={})=>({
  pose:'seated',position_ms:5000,field,expansion:.75,overlay,
  selected:'chakra-heart',system:'off',labels:false,region:'all',
  centers:centers.map(c=>({...c,strength:0})),reducedMotion:false,
  motion_ms:motionMs,playing,...extra
});
// Regression: geometry must change with expansion, not merely with the
// circulation/rotation clock. Keep position, motion and pose fixed, supply
// authoritative radius samples, and check actual uploaded WebGL geometry.
for(const overlay of [false,true]){
  api.manual();api.set({field:'sphere',overlay:false,expansion:.37,quality:'balanced',play:false});
  const samples=[0,.25,.5,1,.5,.25,0];
  const shapes=[];
  for(const expansion of samples){
    api.frame(fieldSample('sphere',overlay,1000,false,{expansion}));
    shapes.push(motionTick());
    assert.equal(api.status().expansion,expansion);
    assert.equal(Number(get('stageSize').value),Math.round(expansion*100));
    assert.equal(get('stageSize').disabled,true);
    assert.equal(get('play').disabled,true);
    assert.equal(api.status().field,'sphere');
  }
  assert.notEqual(shapes[0],shapes[1]);
  assert.notEqual(shapes[1],shapes[2]);
  assert.notEqual(shapes[2],shapes[3]);
  assert.equal(shapes[2],shapes[4],'Contraction returns to identical geometry at the same extent');
  assert.equal(shapes[0],shapes[6],'Cycle returns to the initial radius');
  api.manual();
  assert.equal(api.snapshot().expansion,.37,'Manual radius must be restored, not overwritten by guide');
  assert.equal(get('stageSize').disabled,false);
  get('stageSize').value=63;get('stageSize').oninput();
  assert.equal(api.status().expansion,.63,'Manual slider remains authoritative');
}
for(const quality of ['full','balanced','auto']){
  api.manual();api.set({quality,pose:'seated',field:'sphere',overlay:false,play:false,expansion:.75});
  get('play').onclick(); // Actual in-page Play control.
  const manualSphere=motionTick();
  assert.notEqual(motionTick(),manualSphere,'Manual sphere only must animate');
  get('overlay').checked=true;get('overlay').oninput();
  const manualCombined=motionTick();
  assert.notEqual(motionTick(),manualCombined,'Manual sphere and overlay must animate');
  get('overlay').checked=false;get('overlay').oninput();
  get('fields').children.find(el=>el.dataset.f==='rebal').onclick();
  const manualRebal=motionTick();
  assert.notEqual(motionTick(),manualRebal,'Manual REBAL must animate');
  get('play').onclick();motionTick();
  const stopped=api.status().clock;motionTick();assert.equal(api.status().clock,stopped);
  get('play').onclick();motionTick();assert.ok(api.status().clock>stopped);
  for(const minutes of [20,30])for(const [field,overlay] of [['sphere',false],['sphere',true],['rebal',false]]){
    api.manual();api.set({quality});
    const real=minutes*60*1000*5000/26000;
    api.frame(fieldSample(field,overlay,real,true));
    const first=motionTick(),phase=api.status().motionClock;
    let last=first;
    for(let i=0;i<9;i++)last=motionTick();
    assert.equal(api.status().clock,5,'Cue position remains normalized');
    assert.ok(api.status().motionClock>phase+.14,'Real phase advances at RAF rate');
    assert.notEqual(last,first,field+' with overlay '+overlay+' must animate between native samples');
    // Snap on actual seek, freeze on pause, and respect reduced motion.
    api.frame(fieldSample(field,overlay,real+6000,false));
    motionTick();assert.equal(api.status().motionClock,(real+6000)/1000);
    const before=api.status().motionClock;
    motionTick();assert.equal(api.status().motionClock,before);
    api.frame(fieldSample(field,overlay,real+6000,true));
    motionTick();assert.ok(api.status().motionClock>before);
    api.frame(fieldSample(field,overlay,0,true,{position_ms:0}));
    motionTick();assert.ok(api.status().motionClock<.1,'Loop/seek to beginning reanchors motion');
    api.frame(fieldSample(field,overlay,real,true,{reducedMotion:true}));
    motionTick();assert.equal(api.status().motionClock,0);
    motionTick();assert.equal(api.status().motionClock,0);
  }
}
// A slow compositor must not silently stop or slow the field clock.
api.manual();api.set({quality:'auto',field:'rebal',speed:1,play:true});
const beforeSlow=api.status().clock;
for(let i=0;i<30;i++)tick(motionNow+=120);
assert.equal(api.status().playing,true);
assert.ok(Math.abs(api.status().clock-beforeSlow-3.6)<.01);
api.manual();captureMotion=false;
console.log('Live motion regression: manual sphere alone/overlay and REBAL plus 18 timed field/overlay/duration/quality combinations; independent cue/phase clocks, changing geometry between native samples, pause/resume/loop/seek and reduced motion.');

assert.equal(api.status().energyBar,false);
api.energyBarMode();tick(300);assert.equal(api.status().energyBar,true);assert.equal(api.status().field,'off');
assert.equal(api.status().playing,false);
for(const pose of ['seated','standing','supine']){
  api.set({pose});for(const left of [false,true]){
    get('ebLeft').checked=left;get('ebLeft').oninput();
    assert.equal(api.status().hand,left?'left':'right');
    for(const t of [0,4.75,10.5,13.75,17.2,24.35,26.8,29.5,31.8,34.5,36.8,39,41.8,44.7,46.8,49.5,60.3,66,71.6,79.9]){
      const before=draws;assert(api.lessonPosition(t*1000));tick(300);
      assert.equal(api.status().clock,t);assert(draws>before);
    }
  }
}
assert.equal(api.lessonPosition(-1),false);assert.equal(api.lessonPosition(80001),false);
assert(api.lessonPosition(24350));tick(300);assert.equal(api.status().lessonStep,'orange');
get('ebChapterChoiceButton').onclick();assert.equal(get('ebChapterChoiceList').hidden,false);
assert.equal(get('ebChapterChoiceList').children.length,16);
get('ebChapterChoiceList').children[7].onclick();tick(300);assert.equal(api.status().lessonStep,'yellow');
assert.equal(get('ebChapterChoiceList').hidden,true);
assert(api.lessonReducedMotion(true));assert.equal(api.status().reducedMotion,true);
assert.equal(get('ebReduce').disabled,true);assert(api.lessonReducedMotion(false));
for(const lang of ['es','pt','fr','en']){api.locale(lang);tick(300);assert(get('ebCaption').textContent.length>0);}
const source=JSON.parse(fs.readFileSync(path.join(root,'docs/third-party/energy-bar/lesson.json'),'utf8'));
const starts=source.cues.map(c=>2*c.start),resets=source.cues.filter(c=>c.color).map(c=>2*c.reset);
assert(api.lessonTiming({duration:160,starts,resets}));assert(api.lessonPosition(120600));tick(300);
assert.equal(api.status().lessonStep,'charge');assert.equal(api.lessonPosition(160001),false);
assert.equal(api.lessonTiming({duration:160,starts,resets:[1,2,3,4,5]}),false);
// Actual bundled native runtime accepts the longer practice phase table and
// applies each absolute host position, including a loop's explicit reset.
for (const duration of [120, 1200, 1800, 3600]) {
  const scale=duration/80;
  assert(api.lessonTiming({duration,starts:source.cues.map(c=>c.start*scale),resets:source.cues.filter(c=>c.color).map(c=>c.reset*scale)}));
  assert(api.lessonGuided(true));
  for (const [t,id] of [[3.5,'point'],[8,'line'],[24,'orange'],[27,'orange'],[60,'charge'],[79,'float']]) {
    assert(api.lessonPosition(t*scale*1000));tick(300);
    assert.equal(api.status().lessonStep,id);
    assert.equal(api.status().clock,t*scale);
  }
  assert(api.lessonPosition(0));tick(300);
  assert.equal(api.status().lessonStep,'arrive');
  assert.equal(api.status().clock,0);
  assert.equal(api.lessonPosition(duration*1000+1),false);
}

console.log('Energy Bar integrated runtime: 120 pose/hand/seek states, 16-step in-page chooser, captions, reduced motion, retiming, bounded data.');
// High-glow seek/close-up resets use the bounded adapter envelope, not
// instant repeated full-strength changes. Not photosensitivity certification.
let now=300;
const advance=(ms)=>{for(let t=0;t<ms;t+=50){now+=50;tick(now);}};
api.lessonTiming({duration:80,starts:source.cues.map(c=>c.start),resets:source.cues.filter(c=>c.color).map(c=>c.reset)});
api.lessonPosition(66200);advance(1600);
assert.equal(api.status().lessonSettling,false);
assert.equal(api.status().lessonBrightness,1);
let powers=[];
for(const t of [4.2,60,0,66,50,24,28,65,0,67,25,60]){
  api.lessonPosition(t*1000);advance(100);
  powers.push(api.status().lessonBrightness);
}
assert(powers.slice(-6).every(v=>v<=.2),'Repeated rapid seeks must not repeatedly restore high brightness');
advance(1800);
assert.equal(api.status().lessonBrightness,1);
get('reset').onclick();advance(100);assert(api.status().lessonBrightness<1);
advance(1600);assert.equal(api.status().lessonBrightness,1);
api.lessonGuided(true);assert.equal(api.status().lessonGuided,true);
assert.equal(get('play').hidden,true);
assert(api.lessonPosition(26100));advance(1200);
assert.equal(api.status().lessonStep,'orange');
assert(api.lessonOptions({left:true,closeup:false,reduce:true,hidden:true}));
advance(100);assert.equal(api.status().imageryHidden,true);
assert(api.lessonOptions({left:false,closeup:true,reduce:false,hidden:false}));
advance(1200);assert.equal(api.status().imageryHidden,false);
assert.equal(api.status().clock,26.1);
api.lessonGuided(false);assert.equal(get('play').hidden,false);
console.log('Bounded high-glow seek/reset envelope and host-guided position/no-imagery controls verified.');
