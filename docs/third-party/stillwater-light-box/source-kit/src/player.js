// Scene state is in memory. A design file is the only persistent user data.
const baseItems=Object.entries(guide.symbols).map(([id,label])=>({id,label}));
const trayCapacity=13,personalCapacity=12;
const legacyCount=12;
let catalog=structuredClone(baseItems),chosen=[],paint=skin(0),manualLid=1;
const thumbCache=new Map(), durations={trip:300,box:90}, repeats={trip:false,box:false};
const firstView=()=>({yaw:-.36,pitch:.47,zoom:.9});
let view=firstView(),offset=[0,0],mode='trip',u=0,playing=false,immersed=false,manual=true;
let reduce=matchMedia('(prefers-reduced-motion: reduce)').matches,dirty=true;
let last=0,lid=1,change=null,manualQueue=[],messageTimer,clock=0,preview=null,thumbVersion=0;
const mark=(e,on)=>e.setAttribute('aria-pressed',String(on));
const captions=(id,t)=>{if($(id).textContent!==t)$(id).textContent=t;};
const timeLabel=t=>Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0');
function notify(text){
  $('toast').textContent=text;$('toast').hidden=false;
  clearTimeout(messageTimer);messageTimer=setTimeout(()=>$('toast').hidden=true,3200);
}
function resize(){
  if(location.hash==='#film')return;
  const r=canvas.getBoundingClientRect();
  const scale=min(devicePixelRatio||1,2,Math.sqrt((mode==='trip'?1370000:1900000)/max(1,r.width*r.height)));
  const w=max(1,Math.round(r.width*scale)),h=max(1,Math.round(r.height*scale));
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;gl.viewport(0,0,w,h);}
  const fh=document.querySelector('footer').offsetHeight;
  if(fh)document.documentElement.style.setProperty('--foot',fh+'px');
  dirty=true;
}
function transport(){
  const seconds=durations[mode];
  $('scrub').value=Math.round(u*10000);
  $('scrub').style.setProperty('--percent',100*u+'%');
  captions('elapsed',timeLabel(u*seconds));captions('total',timeLabel(seconds));
  captions('pace',seconds%60===0?seconds/60+' min':timeLabel(seconds));
  mark($('loop'),repeats[mode]);
  const state=playing?'Pause':u>=1?'Replay':'Play';
  if($('play').title!==state){
    $('play').title=state;$('play').setAttribute('aria-label',state);
    $('playPath').setAttribute('d',playing?'M6 5h4v14H6ZM14 5h4v14h-4Z':'M7 4 20 12 7 20Z');
  }
}
function play(on){
  if(on&&u>=1)u=0;
  if(on&&mode==='box'){editingObject=false;manual=false;manualQueue=[];change=null;}
  playing=on;last=performance.now();dirty=true;transport();
}
function seek(progress){
  if(!Number.isFinite(progress))return false;
  editingObject=false;u=clamp(progress);clock=u*42;manual=false;change=null;manualQueue=[];dirty=true;
  transport();return true;
}
function planned(){
  return chosen.length?chosen:[0,2,5,7].map(i=>catalog[i]);
}
function sequence(fraction){
  const items=planned(),span=items.length+2.5;
  const p=fraction*span;
  let openness=ease(p)*(1-ease(p-items.length-1.15));
  if(reduce)openness=openness>.5?1:0;
  const segment=Math.floor(p)-1;
  const caption=p<1?'Open the lid':segment<items.length?items[segment].label:
    openness>.01?'Close the lid':'Leave it here';
  const contents=items.map((it,i)=>({...it,progress:clamp(p-1-i)}));
  return {items:contents,lid:openness,caption};
}
function manualState(now){
  if(change){
    lid=mix(change.from,manualLid,ramp(change.time,change.time+change.duration,now));
    if(now>=change.time+change.duration)change=null;
  }
  let caption=manualLid?'Choose what to set aside':'Leave it here';
  const items=chosen.map(item=>{
    const q=manualQueue.find(e=>e.item===item);
    if(!q)return item;
    const progress=clamp((now-q.start)/q.duration);
    if(progress>0&&progress<1)caption=item.label;
    return {...item,progress};
  });
  manualQueue=manualQueue.filter(e=>now<e.start+e.duration);
  if(change)caption=manualLid?'Opening':'Closing';
  return {items,lid,caption};
}
function render(now){
  const inspecting=mode==='box'&&editingObject&&!playing&&!$('custom').hidden;
  $('tag').hidden=inspecting;
  if(mode==='trip'){
    const idx=travel(u,reduce,offset,repeats.trip);
    const [n,title,,,word]=guide.levels[idx];
    captions('which','Focus '+n);captions('tone',title);captions('prompt',word);
    for(const [i,b] of [...$('levels').children].entries())mark(b,i===idx);
  }else if(inspecting){
    chamber({solo:draft(),soloYaw:objectYaw,soloPitch:objectPitch});
  }else{
    const state=manual?manualState(now):sequence(u);
    if(!manual)lid=state.lid;
    chamber({...state,paint,...view,clock,soft:reduce});
    captions('boxCaption',state.caption);
    captions('lid',(manual?manualLid:state.lid>.5)?'Close lid':'Open lid');
  }
  transport();dirty=false;
}
// Bound sustained GPU use on high-refresh phones. Always honor a seek immediately.
function step(now){
  const active=playing||(mode==='box'&&manual&&(change||manualQueue.length));
  if(!dirty&&(!active||now-last<31)){requestAnimationFrame(step);return;}
  const delta=max(0,(now-last)/1000);last=now;
  if(playing){
    u+=delta/durations[mode];
    if(u>=1){
      if(repeats[mode])u%=1;
      else{playing=false;u=1;}
    }
    clock=u*42;
  }
  render(now);
  requestAnimationFrame(step);
}
function becomeManual(){
  play(false);
  if(!manual){manualQueue=[];manualLid=lid>.5?1:0;manual=true;change=null;}
  u=0;transport();
}
function setLid(open){
  editingObject=false;becomeManual();manualLid=open?1:0;
  if(!open)manualQueue=[];
  const duration=reduce?0:abs(manualLid-lid)*1050;
  change=duration?{time:performance.now(),from:lid,duration}:null;
  if(!change)lid=manualLid;
  dirty=true;
}
function place(item){
  becomeManual();
  if(chosen.includes(item)){
    chosen=chosen.filter(x=>x!==item);
    manualQueue=manualQueue.filter(e=>e.item!==item);
    setLid(true);
  }else{
    if(chosen.length>=trayCapacity){notify('The tray holds 13 symbols. Tap one to remove it.');return false;}
    if(manualLid===0||lid<1&&!change)setLid(true);
    chosen.push(item);
    if(!reduce)manualQueue.push({item,duration:1700,
      start:max(performance.now(),change?change.time+change.duration:0,...manualQueue.map(q=>q.start+q.duration))});
  }
  updateSelection();dirty=true;return true;
}
function empty(){chosen=[];manualQueue=[];setLid(true);updateSelection();}
function updateSelection(){
  captions('count',chosen.length+' / '+trayCapacity);
  $('clear').disabled=!chosen.length;
  [...$('gallery').children].forEach((b,i)=>mark(b,chosen.includes(catalog[i])));
}
function thumbnails(){
  const rev=++thumbVersion;
  $('gallery').replaceChildren();
  for(const item of catalog){
    const b=document.createElement('button'),im=new Image();
    im.alt='';b.append(im,document.createTextNode(item.label));b.title=item.label;
    b.onclick=()=>place(item);$('gallery').append(b);
    if(thumbCache.has(item))im.src=thumbCache.get(item);
  }
  updateSelection();
  // Draw thumbnails with the same geometry and lighting as the interactive scene.
  requestAnimationFrame(()=>{
    if(rev!==thumbVersion)return;
    canvas.width=124;canvas.height=124;
    for(const [i,item] of catalog.entries()){
      if(thumbCache.has(item))continue;
      chamber({solo:item});
      const url=canvas.toDataURL('image/png');
      thumbCache.set(item,url);$('gallery').children[i].firstChild.src=url;
    }
    shapePictures();resize();render(performance.now());
  });
}
function setMode(next){
  if(!['box','trip'].includes(next))return false;
  editingObject=false;refreshWords();play(false);mode=next;u=0;clock=0;manual=true;manualQueue=[];change=null;lid=manualLid;
  document.body.classList.toggle('box',mode==='box');
  mark($('coffer'),mode==='box');mark($('trip'),mode==='trip');
  if(mode==='box'&&!$('gallery').childElementCount)thumbnails();
  resize();transport();return true;
}
function selectPanel(id){
  for(const b of $('tabs').children){
    mark(b,b.dataset.tab===id);$(b.dataset.tab).hidden=b.dataset.tab!==id;
  }
  $('scroll').scrollTop=0;
  editingObject=false;dirty=true;
  $('objectActions').hidden=id!=='custom';
  if(id==='custom')showObject();
}
function duration(seconds){
  if(!Number.isFinite(seconds)||seconds<15||seconds>3600)return false;
  durations[mode]=seconds;dirty=true;transport();return true;
}
function jump(dir){
  const count=mode==='trip'?7:planned().length+2.5;
  const target=(Math.floor(u*count+1e-6)+dir)/count;
  seek(clamp(target));
}
function setupPlayback(){
  $('trip').onclick=()=>setMode('trip');$('coffer').onclick=()=>setMode('box');
  $('play').onclick=()=>play(!playing);
  $('prev').onclick=()=>jump(-1);$('next').onclick=()=>jump(1);
  $('loop').onclick=()=>{repeats[mode]=!repeats[mode];transport();dirty=true;};
  $('scrub').oninput=e=>seek(e.target.valueAsNumber/10000);
  $('lid').onclick=()=>setLid(!(manual?manualLid:lid>.5));
  $('clear').onclick=empty;
  for(const b of $('tabs').children)b.onclick=()=>selectPanel(b.dataset.tab);
  for(const [i,[n,name,c]] of guide.levels.entries()){
    const b=document.createElement('button');b.textContent=n;b.title='Focus '+n+' · '+name;
    b.setAttribute('aria-label',b.title);b.style.setProperty('--sw',c);b.onclick=()=>seek(i/7);
    $('levels').append(b);
  }
  for(const [s,text] of [[28,'28 seconds · preview'],[60,'1 minute'],[90,'1 minute 30 seconds'],[180,'3 minutes'],
    [300,'5 minutes'],[600,'10 minutes'],[900,'15 minutes'],[1200,'20 minutes'],[1800,'30 minutes'],[0,'Custom duration']])
    $('length').add(new Option(text,s));
  $('length').onchange=()=>{$('manual').hidden=+($('length').value)!==0;};
  $('tune').onclick=$('pace').onclick=()=>{
    const seconds=durations[mode];
    $('length').value=[...$('length').options].some(o=>+o.value===seconds)?seconds:0;
    $('mins').value=seconds/60;$('length').onchange();
    $('repeat').checked=repeats[mode];$('reduce').checked=reduce;
    $('settings').showModal();
  };
  $('apply').onclick=$('done').onclick=()=>{
    let sec=+$('length').value||$('mins').valueAsNumber*60;
    if(!duration(sec)){$('mins').reportValidity();return;}
    repeats[mode]=$('repeat').checked;reduce=$('reduce').checked;
    if(reduce){manualQueue=[];change=null;lid=manualLid;}
    document.body.classList.toggle('quiet',!$('words').checked);
    $('settings').close();transport();dirty=true;
  };
  document.addEventListener('visibilitychange',()=>{if(document.hidden)play(false);});
  document.addEventListener('keydown',e=>{
    if($('settings').open||['INPUT','SELECT','BUTTON'].includes(e.target.tagName))return;
    if(e.code==='Space'){e.preventDefault();play(!playing);}
    if(e.key==='ArrowRight')jump(1);
    if(e.key==='ArrowLeft')jump(-1);
    if(e.key==='Escape'&&immersed)exitWide();
  });
}
function exitWide(){
  immersed=false;document.body.classList.remove('immersed');$('immersion').hidden=true;
  if(document.fullscreenElement)document.exitFullscreen().catch(()=>{});
  resize();
}
function resetView(){objectYaw=-.15;objectPitch=.1;view=firstView();offset=[0,0];dirty=true;}
function setupPointer(){
  $('home').onclick=resetView;
  $('wide').onclick=async()=>{
    immersed=true;document.body.classList.add('immersed');
    $('immersion').hidden=false;setTimeout(()=>$('immersion').hidden=true,1900);
    resize();
    if(document.documentElement.requestFullscreen)try{await document.documentElement.requestFullscreen();}catch{}
  };
  document.addEventListener('fullscreenchange',()=>{
    if(!document.fullscreenElement)exitWide();
    else if(!immersed)document.exitFullscreen().catch(()=>{});
  });
  const pointers=new Map();let moved=false,prevTap=0;
  function pinch(){
    const [a,b]=pointers.values();return Math.hypot(a.x-b.x,a.y-b.y);
  }
  canvas.onpointerdown=e=>{
    canvas.setPointerCapture(e.pointerId);
    if(!pointers.size)moved=false;
    pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
  };
  canvas.onpointermove=e=>{
    if(!pointers.has(e.pointerId))return;
    const a=pointers.get(e.pointerId),dx=e.clientX-a.x,dy=e.clientY-a.y;
    if(!moved&&Math.hypot(dx,dy)<4)return;
    const old=pointers.size===2?pinch():1;moved=true;
    pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
    if(mode==='trip'){
      offset=[clamp(offset[0]+dx*.003,-.67,.67),clamp(offset[1]-dy*.003,-.67,.67)];
    }else if(editingObject){
      objectYaw+=dx*.009;objectPitch=clamp(objectPitch+dy*.008,-1.48,1.48);
    }else if(pointers.size===2)view.zoom=clamp(view.zoom*pinch()/max(old,1),.6,1.9);
    else{view.yaw+=dx*.009;view.pitch=clamp(view.pitch+dy*.008,.06,1.48);}
    dirty=true;
  };
  canvas.onpointerup=e=>{
    pointers.delete(e.pointerId);
    if(!moved){
      if(immersed)exitWide();
      else if(performance.now()-prevTap<340)resetView();
      prevTap=performance.now();
    }
  };
  canvas.onpointercancel=e=>pointers.delete(e.pointerId);
  canvas.onwheel=e=>{
    if(mode==='box'){
      e.preventDefault();view.zoom=clamp(view.zoom*Math.exp(-e.deltaY*.001),.6,1.9);dirty=true;
    }
  };
  new ResizeObserver(resize).observe($('stage'));
}
// Limit imported data to bounded, locally decoded PNG, JPEG and WebP images.
// Saving re-encodes pixels so camera metadata is never included in the design.
async function photo(file,width){
  if(!file||file.size>12582912||!['image/jpeg','image/png','image/webp'].includes(file.type))throw Error('Choose a PNG, JPEG or WebP up to 12 MB.');
  const src=await createImageBitmap(file);
  const factor=min(1,width/max(src.width,src.height));
  const c=document.createElement('canvas');c.width=max(1,Math.round(src.width*factor));c.height=max(1,Math.round(src.height*factor));
  c.getContext('2d').drawImage(src,0,0,c.width,c.height);src.close();
  const image=c.toDataURL('image/webp',.9);
  return {picture:c,image};
}
async function decodeLocal(data,width){
  if(typeof data!=='string'||data.length>5000000||!/^data:image\/(webp|png);base64,[a-z0-9+/]+=*$/i.test(data))throw Error('Unsupported image.');
  const bytes=binary(data.split(',')[1]);
  return photo(new Blob([bytes],{type:data.split(';')[0].slice(5)}),width);
}
function setPaint(value,picture){
  paint=value;
  if(picture){gl.deleteTexture(surfaceTex);surfaceTex=tex(1,picture);}
  for(const id of ['shell','metal','inside'])$(id).value=paint[id];
  $('surface').options[3].disabled=!paint.image;$('surface').value=paint.grain;
  for(const [i,b] of [...$('swatches').children].entries())mark(b,paint.title===guide.skins[i][0]);
  dirty=true;
}
function objects(index=-1){
  $('object').replaceChildren(new Option('New object',-1));
  catalog.forEach((it,i)=>$('object').add(new Option(it.label,i)));
  $('object').value=index;editor();
}
function setPreview(picture){
  preview=picture;
  if(picture)$('sample').src=picture.image;else $('sample').removeAttribute('src');
  $('sample').hidden=$('noPicture').hidden=!picture;
  $('glyph').disabled=!!picture;dirty=true;
}
function editor(){
  const i=+$('object').value,it=catalog[i];
  $('label').value=it?.label||'';$('tint').value=it?.color||'#3eafbf';
  $('recolor').checked=!!it?.color;
  $('glyph').value=it?.glyph||'';
  $('coin').hidden=$('objectEditor').hidden=$('copyRow').hidden=!!it&&it.id!=='personal';
  $('duplicate').hidden=i<baseItems.length;
  $('inscription').value=it?.inscription||'';
  $('prompts').open=false;
  if($('coin').hidden){editingObject=false;dirty=true;}
  else setShape(it?.shape||'coin');
  setPreview(it?.picture?{picture:it.picture,image:it.image}:null);
  captions('make',i<0?'Add object':'Save symbol');
  $('remove').hidden=i<0;captions('remove',i>=baseItems.length?'Remove':'Reset');
}
function commitSymbol(){
  const i=+$('object').value;
  if(i<0&&catalog.length>=baseItems.length+personalCapacity){notify('Remove a personal object to add another.');return;}
  const cur=catalog[i],id=cur?.id||'personal';
  const label=$('label').value.trim()||cur?.label||'Personal '+(catalog.length-baseItems.length+1);
  const item={id,label,color:$('recolor').checked?$('tint').value:null};
  if(id==='personal'){
    Object.assign(item,draft());
    if(item.inscription.length>32||/[\x00-\x1f]/.test(item.inscription)||item.glyph.length>4||item.label.length>32){
      $('inscription').focus();return;
    }
    if(!$('label').value.trim()&&item.inscription)item.label=item.inscription;
  }
  if(!cur)catalog.push(item);
  else{
    const j=chosen.indexOf(cur);
    if(j>=0)chosen[j]=item;
    catalog[i]=item;thumbCache.delete(cur);
  }
  manualQueue=[];discardStamps();objects();thumbnails();selectPanel('symbols');
  if(!cur&&chosen.length<trayCapacity)place(item);
  else notify('Symbol saved. Tap it to use it in the box.');
  $('gallery').children[catalog.indexOf(item)].scrollIntoView({block:'nearest'});
  dirty=true;
}
function removeSymbol(){
  const i=+$('object').value,it=catalog[i];
  if(!it)return;
  chosen=chosen.filter(x=>x!==it);thumbCache.delete(it);
  if(i<baseItems.length)catalog[i]={...baseItems[i]};else catalog.splice(i,1);
  discardStamps();objects();thumbnails();manualQueue=[];dirty=true;notify('Symbol list updated.');
}
function design(){
  return {version:2,paint:{...paint},catalog:catalog.map(({picture,...item})=>item),chosen:chosen.map(item=>catalog.indexOf(item))};
}
function saveDesign(){
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([JSON.stringify(design())],{type:'application/json'}));
  a.download='My-Conversion-Box.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
}
function validate(ok){if(!ok)throw Error('This design is incomplete or unsupported.');}
async function importDesign(spec){
  const {version,paint:p,catalog:list,chosen:indices}=spec;
  const validColor=s=>typeof s==='string'&&/^#[\da-f]{6}$/i.test(s);
  // Validate the original order and indices before translating a v1 design.
  // Slot 12 used to be the first personal medallion. Do not let it silently
  // become the new Expectations model, even in a completely full catalog.
  const builtins=version===1?legacyCount:baseItems.length;
  validate((version===1||version===2)&&p&&Array.isArray(list)&&list.length>=builtins&&list.length<=builtins+personalCapacity);
  validate([p.shell,p.metal,p.inside].every(validColor)&&['lapis','wood','marble','custom'].includes(p.grain));
  validate(Array.isArray(indices)&&indices.length<=(version===1?legacyCount:trayCapacity)&&indices.every(n=>Number.isInteger(n)&&n>=0&&n<list.length)&&new Set(indices).size===indices.length);
  const personal=[];
  for(const [i,it] of list.entries()){
    validate(it&&it.id===(i<builtins?baseItems[i].id:'personal')&&typeof it.label==='string'&&it.label.length>0&&it.label.length<=32);
    validate(it.color==null||validColor(it.color));
    const next={id:it.id,label:it.label,color:it.color};
    if('shape' in it||'inscription' in it){
      validate(version===2&&i>=builtins);
      if('shape' in it){
        validate(typeof it.shape==='string'&&/^[a-z][a-z0-9_-]{0,31}$/.test(it.shape));
        next.shape=it.shape;
      }
      if('inscription' in it){
        validate(typeof it.inscription==='string'&&it.inscription.length<=32&&!/[\x00-\x1f]/.test(it.inscription));
        next.inscription=it.inscription;
      }
    }
    if(i>=builtins){
      validate(typeof it.glyph==='string'&&it.glyph.length<=4);
      next.glyph=it.glyph;
      if(it.image)Object.assign(next,await decodeLocal(it.image,320));
    }
    personal.push(next);
  }
  if(version===1)personal.splice(legacyCount,0,...baseItems.slice(legacyCount).map(it=>({...it})));
  const mapped=indices.map(i=>i<builtins?i:i+baseItems.length-builtins);
  const art=p.image?await decodeLocal(p.image,1024):null;
  validate(art||p.grain!=='custom');
  setPaint({shell:p.shell,metal:p.metal,inside:p.inside,grain:p.grain,image:art?.image||'',title:'Saved design'},art?.picture);
  catalog=personal;chosen=mapped.map(i=>catalog[i]);manualQueue=[];discardStamps();thumbCache.clear();
  setLid(true);objects();thumbnails();selectPanel('symbols');notify('Design loaded.');
}
function setupEditor(){
  for(const [i,[title,shell,metal]] of guide.skins.entries()){
    const b=document.createElement('button'),s=document.createElement('i');
    b.append(s,document.createTextNode(title));s.style.setProperty('--ink',shell);s.style.setProperty('--rim',metal);
    b.onclick=()=>setPaint(skin(i));$('swatches').append(b);
  }
  for(const id of ['shell','metal','inside'])$(id).oninput=e=>setPaint({...paint,[id]:e.target.value,title:'Custom'});
  $('surface').onchange=e=>setPaint({...paint,grain:e.target.value,title:'Custom'});
  setPaint(paint);
  $('chooseSkin').onclick=()=>$('skinUpload').click();$('choosePicture').onclick=()=>$('picture').click();
  $('noPicture').onclick=()=>{setPreview(null);showObject();};
  $('tint').oninput=()=>{$('recolor').checked=true;showObject();};
  for(const id of ['skinUpload','picture','loadFile'])$(id).onchange=async e=>{
    const file=e.target.files[0];e.target.value='';if(!file)return;
    try{
      if(id==='loadFile'){
        validate(file.size<16*1024*1024);await importDesign(JSON.parse(await file.text()));
      }else if(id==='skinUpload'){
        const src=await photo(file,1024);
        setPaint({...paint,grain:'custom',title:'Custom',image:src.image},src.picture);
      }else setPreview(await photo(file,320));
    }catch(err){notify('Could not open that file. '+err.message.slice(0,75));}
  };
  setupObjects();$('object').onchange=editor;objects();
  $('make').onclick=commitSymbol;$('remove').onclick=removeSymbol;
  $('save').onclick=saveDesign;$('load').onclick=()=>$('loadFile').click();
}
// Public host adapter. Positions are deterministic and do not mutate audio playback.
if(location.hash!=='#film'){
  setupPlayback();setupPointer();setupEditor();
  window.OCFVisual=Object.freeze({
    scene:setMode,play:()=>play(true),pause:()=>play(false),duration,
    position(s){return seek(s/durations[mode]);},
    focus(level,progress=0){
      if(!Number.isInteger(level)||level<15||level>21||!Number.isFinite(progress))return false;
      if(mode!=='trip')setMode('trip');
      play(false);return seek((level-15+clamp(progress))/7);
    },
    box(ids,progress=0){
      const items=ids instanceof Array?ids.map(id=>catalog.find(e=>e.id===id)):null;
      if(!items||!items.length||items.length>trayCapacity||items.some(x=>!x)||new Set(items).size!==items.length||!Number.isFinite(progress))return false;
      if(mode!=='box')setMode('box');
      play(false);chosen=items;updateSelection();return seek(progress);
    },
    progress:seek,loop(value){repeats[mode]=!!value;transport();dirty=true;},
    motion(value){reduce=!!value;manualQueue=[];change=null;lid=manualLid;dirty=true;},
    status(){return {mode,playing,progress:u,seconds:durations[mode],loop:repeats[mode],reduced:reduce,level:mode==='trip'?min(21,15+Math.floor(7*u)):null};},
    templates(){return [...forms.values()].map(s=>({id:s.id,name:s.names[objectLocale()]}));},
    resetCamera:resetView,design,importDesign
  });
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();play(false);notify('Graphics paused. Reload the viewer to restart.');});
  setMode('trip');requestAnimationFrame(step);
  if(location.hash==='#expectations'||location.pathname.endsWith('/OCF-Expectations.html')){
    window.OCFVisual.box(['expectations'],.38);
  }
}
