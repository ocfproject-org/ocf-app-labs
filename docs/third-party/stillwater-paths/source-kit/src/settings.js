// Stable host slots are deliberately independent of display text.
const steps=guide.steps.map(s=>s[0]);
const focus=Array.from({length:49},(_,i)=>'focus.'+(i+1));
const route=focus.slice(14,21);
const slots=['free',...steps,...focus];
const modes=[...slots,'prep','journey'];
const names={free:'Open practice',prep:'Full preparation',journey:'Focus 15 → 21'};
guide.steps.forEach(([id,name])=>names[id]=name);
focus.forEach((k,i)=>names[k]='Focus '+(i+1));
const availableLight=['falls','passage','cave','aurora'];
const swatches=Object.keys(guide.colors);
const isColor=c=>typeof c==='string'&&/^#[\da-fA-F]{6}$/.test(c);
const styleKey='org.ocf.paths.v1';
const defaultWeights=()=>guide.steps.map(s=>s[2]);
function recipe(key){
  const n=focus.indexOf(key)+1;
  const id=n?guide.defaults[n]||['surf','forest','aurora','meadow','beach','cave'][n%6]:'surf';
  return {id,speed:.75,flow:1,light:n?'follow':'natural',hex:'#23dfbf'};
}
function defaults(){
  return {version:1,last:'free',duration:1200,loop:true,sway:false,
    reduced:matchMedia('(prefers-reduced-motion: reduce)').matches,
    guide:true,resolution:'normal',weights:defaultWeights(),
    pins:{prep:null,focus:null},views:{}};
}
// Import a closed schema. Rebuild the map from known keys only. No HTML,
// arbitrary URLs, audio references or script data are accepted as settings.
function validated(input){
  const valid=(x,a,b)=>Number.isFinite(x)&&x>=a&&x<=b;
  function check(ok){if(!ok)throw new Error('Invalid Paths map');}
  function view(v){
    check(v&&Object.hasOwn(guide.scenes,v.id)&&typeof v.id==='string'&&isColor(v.hex));
    check(valid(v.speed,0,1.6)&&valid(v.flow,0,1.5));
    check(['natural','follow','custom','rainbow',...swatches].includes(v.light));
    check(v.light!=='rainbow'||availableLight.includes(v.id));
    return {id:v.id,speed:v.speed,flow:v.flow,light:v.light,hex:v.hex};
  }
  check(input?.version===1&&modes.includes(input.last)&&valid(input.duration,15,10800));
  check(['normal','eco','high'].includes(input.resolution));
  const out=defaults();
  for(const f of ['loop','sway','guide','reduced']){
    check(typeof input[f]==='boolean');out[f]=input[f];
  }
  for(const f of ['duration','last','resolution'])out[f]=input[f];
  check(Array.isArray(input.weights)&&input.weights.length===steps.length);
  out.weights=Array.from(input.weights,x=>{check(Number.isInteger(x)&&valid(x,1,999));return x;});
  check(input.views&&typeof input.views==='object'&&!Array.isArray(input.views));
  for(const [key,v] of Object.entries(input.views)){
    check(slots.includes(key));out.views[key]=view(v);
  }
  for(const key of ['prep','focus'])out.pins[key]=input.pins[key]===null?null:view(input.pins[key]);
  return out;
}
function loadMap(){
  try{return validated(JSON.parse(localStorage.getItem(styleKey)));}catch{return defaults();}
}
function groupFor(k){return steps.includes(k)?'prep':focus.includes(k)?'focus':null;}
function activeSlot(mode,phase,weights){
  if(mode==='journey')return route[clamp(Math.floor(phase*route.length),0,route.length-1)];
  if(mode!=='prep')return mode;
  const target=phase*weights.reduce((a,b)=>a+b,0);
  let total=0;
  for(const [i,w] of weights.entries()){
    total+=w;
    if(target<total)return steps[i];
  }
  return steps.at(-1);
}
function focusShade(key){
  const n=focus.indexOf(key)+1;
  return guide.arrival[n]||({1:'gold',3:'aqua',10:'blue',11:'green',12:'indigo',23:'aqua',
    25:'violet',27:'gold',34:'aqua',35:'blue',42:'rose',49:'white'})[n]||swatches[n%swatches.length];
}
function lightFor(v,key){
  const name=v.light==='follow'?(focus.includes(key)?focusShade(key):'natural'):v.light;
  const hex=name==='custom'?v.hex:guide.colors[name]||'#76d9ff';
  return {tint:color(hex),mix:name==='natural'?0:1,rainbow:name==='rainbow',name,hex};
}
