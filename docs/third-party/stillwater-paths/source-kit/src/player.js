function render(s){
  gl.viewport(0,0,canvas.width,canvas.height);
  if(['forest','meadow'].includes(s.id))renderWoods(s);
  else if(['surf','beach'].includes(s.id))renderSea(s);
  else if(s.id==='aurora')renderSky(s);
  else renderFalls(s);
}

if(location.hash!=='#film') (()=>{
  let cfg=loadMap(),mode=cfg.last,slot=activeSlot(mode,0,cfg.weights);
  let elapsed=0,meters=0,wind=0,yaw=0,pitch=0;
  let running=true,external=false,dirty=true,painted=false,lost=false;
  let last=0,lastPaint=0,page='view',fade,noticeTimer,paintKey,canMove=false;
  const panel=$('panel'),veil=$('veil');
  const all=sel=>document.querySelectorAll(sel);
  const press=(el,on)=>el.setAttribute('aria-pressed',String(!!on));
  const view=(k=slot)=>cfg.pins[groupFor(k)]||cfg.views[k]||recipe(k);
  const clock=t=>Math.floor(t/60)+':'+String(Math.floor(t)%60).padStart(2,'0');
  const title=s=>s[0].toUpperCase()+s.substring(1);
  const img=id=>'data:image/jpeg;base64,'+data.tiles[id];
  const make=(tag,parent,text)=>{
    const el=document.createElement(tag);if(text)el.textContent=text;parent.append(el);return el;
  };
  function save(){
    try{
      localStorage.setItem(styleKey,JSON.stringify(cfg));
      $('saved').textContent='Changes are saved in this browser. Export a copy to use on another device.';
    }catch{
      $('saved').textContent='Local saving is unavailable. Export your map to keep it.';
    }
  }
  function note(text){
    if(panel.open){$('feedback').textContent=text;return;}
    $('notice').textContent=text;$('notice').hidden=false;
    clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>$('notice').hidden=true,2600);
  }
  function changed(){
    save();refresh();dirty=true;
    window.dispatchEvent(new CustomEvent('ocfpathschange',{detail:validated(cfg)}));
  }
  function update(patch){
    const group=groupFor(slot),next={...view(),...patch};
    if(cfg.pins[group])cfg.pins[group]=next;
    else cfg.views[slot]=next;
    changed();
  }
  function select(id){
    const v=view();
    if(id===v.id)return;
    let light=v.light;
    if(light==='rainbow'&&!availableLight.includes(id))light='natural';
    if(['passage','falls'].includes(id)&&light==='natural')light='rainbow';
    yaw=pitch=0;update({id,light});
  }
  function choose(next){
    if(!modes.includes(next))throw Error('Unknown Paths cue');
    external=false;cfg.last=mode=next;
    elapsed=0;slot=activeSlot(mode,0,cfg.weights);
    // Switching cues never resets the walk or the phase of the moving water.
    last=0;changed();
  }
  function tick(seconds){
    if(!running||!seconds)return;
    const dt=external||cfg.loop?seconds:min(seconds,max(0,cfg.duration-elapsed));
    if(!cfg.reduced){
      const v=view();
      if(guide.scenes[v.id][2])meters+=dt*v.speed;
      wind+=dt*v.flow;
    }
    elapsed+=dt;
    if(!external){
      if(elapsed>=cfg.duration){
        if(cfg.loop)elapsed%=cfg.duration;
        else{elapsed=cfg.duration;running=false;transport();}
      }
      const key=activeSlot(mode,elapsed/cfg.duration,cfg.weights);
      if(slot!==key){slot=key;refresh();dirty=true;}
    }
  }
  function seek(seconds){
    if(!Number.isFinite(seconds))throw TypeError('Expected seconds');
    elapsed=clamp(seconds,0,external?1e7:cfg.duration);
    slot=activeSlot(mode,elapsed/cfg.duration,cfg.weights);
    meters=cfg.reduced?0:elapsed*view().speed;
    wind=cfg.reduced?0:elapsed*view().flow;
    last=0;dirty=true;refresh();
  }
  function play(active){
    if(active&&!external&&elapsed>=cfg.duration)seek(0);
    last=0;running=!!active;transport();
  }
  // Host updates always carry absolute session time, including after lifecycle
  // pauses. The same cue and clock give the same image after a host seek.
  function sync(key,seconds,playing=false){
    if(Number.isInteger(key))key='focus.'+key;
    if(!slots.includes(key)||!Number.isFinite(seconds)||seconds<0||seconds>1e7)throw Error('Invalid cue or clock');
    const swap=mode!==key||!external||!!playing!==running;
    external=true;mode=slot=key;elapsed=seconds;last=0;
    running=!!playing;dirty=true;
    const v=view();
    meters=cfg.reduced?0:elapsed*v.speed;
    wind=cfg.reduced?0:elapsed*v.flow;
    if(swap)refresh();else progress();
  }
  function size(){
    const w=innerWidth||1,h=innerHeight||1;
    const limit={eco:280000,normal:720000,high:1650000}[cfg.resolution];
    const scale=min(devicePixelRatio||1,Math.sqrt(limit/(w*h)),2400/max(w,h));
    const a=max(1,Math.round(w*scale)),b=max(1,Math.round(h*scale));
    if(canvas.width!==a||canvas.height!==b){
      canvas.width=a;canvas.height=b;painted=false;dirty=true;veil.hidden=true;
    }
  }
  function blend(){
    if(cfg.reduced||!painted||document.hidden)return;
    veil.width=canvas.width;veil.height=canvas.height;
    veil.getContext('2d').drawImage(canvas,0,0);veil.hidden=false;
    fade?.cancel();
    fade=veil.animate([{opacity:1},{opacity:0}],{duration:850,easing:'ease-in-out'});
    fade.onfinish=()=>{veil.hidden=true;veil.width=veil.height=1;};
  }
  function draw(){
    const v=view(),walking=guide.scenes[v.id][2];
    canMove=v.flow>0||(walking&&v.speed>0);
    const moving=walking&&!cfg.reduced&&cfg.sway&&v.speed>0;
    const light=lightFor(v,slot);
    const key=v.id+'|'+light.name+(light.name==='custom'?'':light.hex);
    if(paintKey!==key)blend();
    const d=walking?meters:0;
    render({id:v.id,dist:d,t:wind,yaw,pitch,aspect:canvas.width/canvas.height,
      sway:moving?.019*sin(d*4.5):0,bob:moving?.011*sin(d*9):0,...light});
    dirty=false;painted=true;paintKey=key;
  }
  function frame(now){
    if(!document.hidden&&!lost){
      const delta=last?max(0,now-last)/1000:0;
      last=now;tick(delta);
      if(dirty||(running&&canMove&&!cfg.reduced&&now-lastPaint>=(cfg.resolution==='eco'?49:32))){
        draw();lastPaint=now;
      }
      progress();
    }
    requestAnimationFrame(frame);
  }
  document.addEventListener('visibilitychange',()=>{last=0;dirty=true;});
  window.addEventListener('resize',size);
  canvas.addEventListener('webglcontextlost',event=>{
    event.preventDefault();lost=true;$('problem').textContent='Restoring the landscape…';$('problem').hidden=false;
  });
  canvas.addEventListener('webglcontextrestored',()=>location.reload());

  const icons={
    play:'M6 4v16l13-8z',pause:'M8 5v14 M16 5v14',
    restart:'M4 4v6h6 M4 10a8 8 0 1 1 1 7',
    loop:'M4 11V9q0-3 3-3h13l-3-3 M20 6l-3 3 M20 13v2q0 3-3 3H4l3 3 M4 18l3-3',
    center:'M12 2v5 M12 17v5 M2 12h5 M17 12h5 M12 4a8 8 0 1 1-.01 0',
    hide:'M2 12q10-15 20 0-10 15-20 0z M12 9a3 3 0 1 0 .01 0',
    full:'M4 9V4h5 M15 4h5v5 M20 15v5h-5 M9 20H4v-5',
    shrink:'M4 9h5V4 M15 4v5h5 M20 15h-5v5 M9 20v-5H4',
    editIcon:'M3 7h4 M12 7h9 M3 17h9 M17 17h4 M9.5 4.5a2.5 2.5 0 1 1-.01 0 M14.5 14.5a2.5 2.5 0 1 1-.01 0'
  };
  function icon(id,name=id){
    $(id).innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+icons[name]+'"/></svg>';
  }
  for(const id of ['center','hide','full','editIcon','loop','restart'])icon(id);
  function progress(){
    if($('ui').hidden)return;
    const value=clock(elapsed);
    if($('elapsed').textContent!==value)$('elapsed').textContent=value;
    if(!external&&Math.abs($('seek').valueAsNumber-elapsed)>.001)$('seek').value=elapsed;
  }
  function transport(){
    icon('play',running?'pause':'play');$('play').setAttribute('aria-label',running?'Pause':'Play');
    $('length').textContent=external?'Linked':clock(cfg.duration);
    $('seek').max=cfg.duration;
    for(const id of ['seek','loop','restart','length','play'])$(id).disabled=external;
    press($('loop'),cfg.loop);progress();
  }
  function refresh(){
    const v=view(),[name,,walking,hint]=guide.scenes[v.id],light=lightFor(v,slot);
    for(const id of ['cue','mapCue'])$(id).value=mode;
    const index=steps.indexOf(slot);
    const phase=index>=0?(index+1)+' / 6  ·  '+names[slot]:
        slot==='free'?(walking&&v.speed>0&&!cfg.reduced?'Walking meditation':'Still meditation'):names[slot];
    $('kicker').textContent=phase+(light.name==='natural'?'':'  ·  '+title(light.name));
    $('title').textContent=name;
    $('prompt').hidden=!cfg.guide;
    $('prompt').textContent=index>=0?guide.steps[index][3]:hint;
    all('[data-id]').forEach(b=>press(b,b.dataset.id===v.id));
    const thumb=$('scenes').querySelector('[aria-pressed=true]');
    if(thumb&&$('scenes').clientWidth){
      const row=$('scenes'),x=thumb.offsetLeft-row.offsetLeft;
      if(x<row.scrollLeft||x+thumb.offsetWidth>row.scrollLeft+row.clientWidth)
        row.scrollLeft=x-(row.clientWidth-thumb.offsetWidth)/2;
    }
    transport();
    if(panel.open)fill();
  }
  function fill(){
    const v=view(),shade=lightFor(v,slot),group=groupFor(slot);
    $('scope').textContent=cfg.pins[group]?(group==='prep'?'All preparation steps':'All Focus levels'):names[slot];
    $('lightTitle').textContent=['falls','cave','passage'].includes(v.id)?'Water color':'Light';
    $('lightValue').textContent=shade.name==='custom'?v.hex.toUpperCase():title(shade.name);
    $('follow').hidden=group!=='focus';$('rainbow').hidden=!availableLight.includes(v.id);
    for(const id of ['natural','rainbow','follow'])press($(id),v.light===id);
    all('[data-shade]').forEach(b=>press(b,b.dataset.shade===v.light));
    $('custom').value=v.hex;$('hex').value=v.hex;
    $('walking').hidden=!guide.scenes[v.id][2];
    for(const id of ['speed','flow']){
      $(id).value=v[id];$(id+'Text').value=v[id].toFixed(2)+(id==='speed'?' m/s':'×');
    }
    press($('stand'),!v.speed);press($('walk'),v.speed>0);
    $('applyPrep').textContent=group==='prep'&&cfg.pins.prep?'Return to individual prep views':'Use this view for all six prep steps';
    $('undo').textContent=cfg.pins[group]?'Unpin this view':'Restore this background';
    for(const id of ['sway','reduced','guide'])$(id).checked=cfg[id];
    $('resolution').value=cfg.resolution;$('repeat').checked=cfg.loop;
    $('mins').value=cfg.duration/60;
    all('[data-time]').forEach(b=>press(b,+b.dataset.time===cfg.duration));
    all('[data-weight]').forEach((el,i)=>el.value=cfg.weights[i]);
    $('pinPrep').checked=!!cfg.pins.prep;$('pinFocus').checked=!!cfg.pins.focus;
    if(page==='map')assignments();
  }
  function assignments(){
    const list=$('assignments');list.replaceChildren();
    const items=[...steps,...guide.featured.map(n=>'focus.'+n)];
    if(focus.includes(slot)&&!items.includes(slot))items.push(slot);
    for(const key of items){
      const v=view(key),b=make('button',list),pic=make('img',b);
      pic.src=img(v.id);pic.alt='';b.append(names[key]);
      make('span',b,guide.scenes[v.id][1]+' · '+title(lightFor(v,key).name));
      b.onclick=()=>{choose(key);tab('view');};
    }
  }
  function tab(name){
    page=name;
    all('[data-page]').forEach(b=>{
      press(b,b.dataset.page===name);$(b.dataset.page).hidden=b.dataset.page!==name;
    });
    $('feedback').textContent='';$('scroll').scrollTop=0;
    fill();
  }
  function openPanel(name){
    if(!panel.open)panel.showModal();
    tab(name);
  }
  function options(select){
    const add=(where,key)=>where.append(new Option(names[key],key));
    add(select,'free');add(select,'prep');add(select,'journey');
    const group=(label,keys)=>{
      const g=make('optgroup',select);g.label=label;
      keys.forEach(k=>add(g,k));
    };
    group('Preparation steps',steps);
    group('Focus levels',guide.featured.map(n=>'focus.'+n));
    group('More custom slots',focus.filter((_,i)=>!guide.featured.includes(i+1)));
  }
  for(const id of ['cue','mapCue']){
    options($(id));
    $(id).onchange=e=>{choose(e.target.value);if(id==='mapCue')tab('view');};
  }
  for(const id of Object.keys(guide.scenes)){
    for(const parent of ['tiles','scenes']){
      const b=make('button',$(parent)),pic=make('img',b);
      b.className='tile';b.dataset.id=id;pic.src=img(id);pic.alt='';
      make('span',b,guide.scenes[id][1]);b.onclick=()=>select(id);
    }
  }
  for(const k of [...swatches,'custom']){
    const b=make('button',$('swatches'));
    b.title=title(k);b.setAttribute('aria-label',title(k));b.dataset.shade=k;
    if(k!=='custom')b.style.setProperty('--shade',guide.colors[k]);
    b.onclick=()=>update({light:k});
  }
  for(const id of ['natural','follow','rainbow'])$(id).onclick=()=>update({light:id});
  for(const id of ['hex','custom'])$(id).onchange=e=>{
    let hex=e.target.value.trim();
    if(!hex.startsWith('#'))hex='#'+hex;
    if(isColor(hex))update({hex:hex.toLowerCase(),light:'custom'});
    else{fill();note('Enter six color digits, such as #0DBED0.');}
  };
  for(const id of ['speed','flow'])$(id).oninput=e=>update({[id]:Number(e.target.value)});
  $('stand').onclick=()=>update({speed:0});$('walk').onclick=()=>update({speed:view().speed||.75});
  $('applyPrep').onclick=()=>{
    if(steps.includes(slot)&&cfg.pins.prep){cfg.pins.prep=null;changed();note('Using individual preparation backgrounds.');}
    else{cfg.pins.prep={...view(),light:view().light==='follow'?focusShade(slot):view().light};changed();note('Pinned for all six steps. Choose Full preparation to preview.');}
  };
  $('undo').onclick=()=>{
    if(cfg.pins[groupFor(slot)])cfg.pins[groupFor(slot)]=null;
    else delete cfg.views[slot];
    changed();
  };
  function duration(seconds){
    if(!Number.isFinite(seconds)||seconds<15||seconds>10800){fill();note('Choose a time from 0.25 to 180 minutes.');return;}
    if(!external)elapsed*=seconds/cfg.duration;
    cfg.duration=seconds;changed();
  }
  [15,60,300,600,900,1200,1800,3600].forEach(s=>{
    const b=make('button',$('times'),s<60?s+' sec':s/60+' min');
    b.dataset.time=s;b.onclick=()=>duration(s);
  });
  $('mins').onchange=e=>duration(Math.round(+e.target.value*4)*15);
  for(const id of ['sway','guide','reduced','repeat','resolution']){
    $(id).onchange=e=>{
      cfg[id==='repeat'?'loop':id]=id==='resolution'?e.target.value:e.target.checked;
      if(id==='resolution')size();
      if(cfg.reduced){fade?.cancel();veil.hidden=true;}
      changed();
    };
  }
  function retime(){
    slot=activeSlot(mode,elapsed/cfg.duration,cfg.weights);
    changed();
  }
  steps.forEach((k,i)=>{
    const label=make('label',$('weights'),names[k]);label.className='row';
    const box=make('input',label);
    box.dataset.weight=i;box.type='number';box.min=1;box.max=999;box.inputMode='numeric';
    box.onchange=()=>{cfg.weights[i]=clamp(Math.round(+box.value),1,999);retime();};
  });
  $('resetTiming').onclick=()=>{cfg.weights=defaultWeights();retime();};
  $('startOver').onclick=()=>{if(external)choose(slot);seek(0);play(true);panel.close();};
  for(const k of ['prep','focus']){
    $('pin'+title(k)).onchange=e=>{
      cfg.pins[k]=e.target.checked?{...view()}:null;
      if(k==='prep'&&cfg.pins.prep?.light==='follow')cfg.pins.prep.light=focusShade(slot);
      changed();
    };
    $('run'+title(k)).onclick=()=>{choose(k==='prep'?'prep':'journey');play(true);panel.close();};
  }
  function restore(source){
    const next=validated(source);cfg=next;size();choose(cfg.last);seek(0);
  }
  $('save').onclick=()=>{
    const link=document.createElement('a');
    link.href=URL.createObjectURL(new Blob([JSON.stringify(cfg,null,2)],{type:'application/json'}));
    link.download='OCF-Paths-map.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),30000);
  };
  $('load').onclick=()=>$('file').click();
  $('file').onchange=async e=>{
    const file=e.target.files[0];if(!file)return;
    try{
      if(file.size>65536)throw Error();
      restore(JSON.parse(await file.text()));note('Map imported.');
    }catch{note('Could not import this Paths map. Your choices were kept.');}
    e.target.value='';
  };
  $('play').onclick=()=>play(!running);
  $('seek').oninput=e=>seek(+e.target.value);
  $('restart').onclick=()=>seek(0);
  $('loop').onclick=()=>{cfg.loop=!cfg.loop;changed();};
  $('edit').onclick=()=>openPanel('view');
  $('length').onclick=()=>openPanel('pace');
  all('[data-page]').forEach(b=>b.onclick=()=>tab(b.dataset.page));
  $('done').onclick=()=>panel.close();
  panel.onclick=e=>{
    const r=panel.getBoundingClientRect();
    if(e.target===panel&&(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom))panel.close();
  };
  function toggle(show=$('ui').hidden){$('ui').hidden=!show;if(show)refresh();}
  $('hide').onclick=()=>toggle(false);
  $('center').onclick=()=>{yaw=pitch=0;dirty=true;};
  $('homeView').onclick=()=>{$('center').click();panel.close();};
  $('full').onclick=async()=>{
    try{
      if(document.fullscreenElement)await document.exitFullscreen();
      else{await document.documentElement.requestFullscreen();toggle(false);}
    }catch{toggle(false);note('Tap the view to restore controls.');}
  };
  document.addEventListener('fullscreenchange',()=>{
    const full=!!document.fullscreenElement;icon('full',full?'shrink':'full');
    $('full').setAttribute('aria-label',full?'Exit full screen':'Full screen');
    if(!full)toggle(true);
  });
  let drag;
  canvas.onpointerdown=e=>{
    if(!e.isPrimary)return;
    canvas.setPointerCapture(e.pointerId);
    drag={x:e.clientX,y:e.clientY,yaw,pitch,moved:false};
  };
  canvas.onpointermove=e=>{
    if(!drag||!e.isPrimary)return;
    const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
    if(!drag.moved&&Math.hypot(dx,dy)<6)return;
    drag.moved=true;
    yaw=clamp(drag.yaw-dx/innerWidth*1.35,-.55,.55);
    pitch=clamp(drag.pitch+dy/innerHeight*1.11,-.30,.30);
    dirty=true;
  };
  canvas.onpointerup=e=>{
    if(!drag||!e.isPrimary)return;
    if(!drag.moved)toggle();drag=null;
  };
  canvas.onpointercancel=()=>{drag=null;};
  document.addEventListener('keydown',e=>{
    if(panel.open||e.altKey||e.metaKey||e.ctrlKey)return;
    if(e.key==='Escape'){toggle(true);return;}
    if(/BUTTON|INPUT|SELECT/.test(e.target.tagName))return;
    if(e.key===' '&&!external){e.preventDefault();play(!running);}
    if(e.key==='h')toggle();
    if(e.key==='c')$('center').click();
  });
  window.OCFPaths=Object.freeze({
    sync,choose,seek,play:()=>play(true),pause:()=>play(false),controls:show=>toggle(!!show),
    getMap:()=>validated(cfg),setMap:restore,
    state:()=>({mode,slot,elapsed,meters,wind,yaw,pitch,external,running,
      view:{...view()},light:lightFor(view(),slot).name})
  });
  size();save();refresh();draw();requestAnimationFrame(frame);
  window.dispatchEvent(new Event('ocfpathsready'));
})();
