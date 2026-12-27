// OCF Android host adapter: the Flutter timeline is the only playback clock.
// No native JavaScriptInterface, remote navigation or browser file downloads.
let rendererStarted=false;
let bridgeCommand=null, bridgeBusy=false, manualRevision=0, savedSnapshot='', incoming='', incomingKind='', incomingResult='idle';
const bridgeModes=['trip','box'];
function requestHost(command){
  if(bridgeBusy||bridgeCommand!==null)return false;
  bridgeCommand=command;play(false);return true;
}
const localChoices=new Map(),hexFields=new Map();
function syncEmbeddedChoice(id){
  const pair=localChoices.get(id);if(!pair)return;
  const {source,summary,list}=pair;
  summary.textContent=source.selectedOptions[0]?.text||id;
  list.replaceChildren();
  for(const option of source.options){
    const b=document.createElement('button');
    b.type='button';b.textContent=option.text;b.disabled=option.disabled;
    b.setAttribute('aria-pressed',String(option.selected));
    b.onclick=()=>{source.value=option.value;source.dispatchEvent(new Event('change',{bubbles:true}));
      syncEmbeddedChoice(id);pair.details.open=false;};
    list.append(b);
  }
}
function installLocalChoice(id){
  if(localChoices.has(id))return;
  const source=$(id),details=document.createElement('details'),summary=document.createElement('summary'),
    list=document.createElement('div');
  details.className='host-choice';details.append(summary,list);source.after(details);
  // Android hybrid platform views can swallow select popups. Use in-document
  // controls with the same original option values and change handlers.
  source.hidden=true;localChoices.set(id,{source,details,summary,list});
  new MutationObserver(()=>syncEmbeddedChoice(id)).observe(source,{childList:true,subtree:true,attributes:true});
  source.addEventListener('change',()=>syncEmbeddedChoice(id));
  syncEmbeddedChoice(id);
}
function syncHex(id){
  const field=hexFields.get(id);if(field&&document.activeElement!==field)field.value=$(id).value;
}
function installHex(id){
  if(hexFields.has(id))return;
  const color=$(id),field=document.createElement('input');
  field.type='text';field.maxLength=7;field.className='host-hex';field.autocomplete='off';
  field.setAttribute('aria-label',tr(id==='inside'?'lining':id==='tint'?'symbol_color':id)+' '+tr('hex_label'));field.value=color.value;
  field.oninput=()=>{if(/^#[0-9a-f]{6}$/i.test(field.value)){color.value=field.value;color.dispatchEvent(new Event('input',{bubbles:true}));}};
  field.onblur=()=>syncHex(id);
  color.addEventListener('input',()=>syncHex(id));color.after(field);hexFields.set(id,field);
}
function embeddedSetup(initialMode,locale){
  applyVisualLocale(locale);
  document.body.classList.remove('host-pending');document.body.classList.add('embedded');
  setMode(initialMode); durations[mode]=600; repeats[mode]=true;transport();
  $('chooseSkin').onclick=()=>requestHost('texture');
  $('choosePicture').onclick=()=>requestHost('picture');
  $('save').onclick=()=>requestHost('save');
  $('load').onclick=()=>requestHost('restore');
  $('exportDesign').onclick=()=>requestHost('export');
  $('importDesignFile').onclick=()=>requestHost('import');
  $('skinUpload').disabled=$('picture').disabled=$('loadFile').disabled=true;
  // The source file chooser and file URL never enter the embedded origin.
  for(const id of ['skinUpload','picture','loadFile'])$(id).onchange=null;
  ['surface','object'].forEach(installLocalChoice);
  ['shell','metal','inside','tint'].forEach(installHex);
  $('problem').textContent=tr('problem');
  $('label').oninput=()=>{labelEdited=true;};
  window.addEventListener('resize',resize);
  resize();requestAnimationFrame(resize);
  if(!rendererStarted){rendererStarted=true;requestAnimationFrame(step);}
}
function embeddedStatus(){
  const bounds=canvas.getBoundingClientRect(),stage=$('stage').getBoundingClientRect();
  const visible=stage.width>1&&stage.height>1&&bounds.width>1&&bounds.height>1&&canvas.width>1&&canvas.height>1;
  const count=mode==='trip'?7:planned().length+2.5;
  const index=Math.min(Math.ceil(count)-1,Math.floor(u*count+1e-6));
  const label=mode==='trip'?tr('color_'+(15+Math.min(6,index))):(manual?$('boxCaption').textContent:sequence(u).caption);
  return {mode,playing,progress:u,seconds:durations[mode],loop:repeats[mode],reduced:reduce,
    level:mode==='trip'?Math.min(21,15+Math.floor(7*u)):null,ready:visible&&paintedFrame&&!gl.isContextLost(),manual,
    manualRevision,phaseIndex:index,phaseCount:Math.ceil(count),phaseLabel:String(label).slice(0,128),
    chosenCount:chosen.length};
}
function receiveStart(kind){
  if(!['texture','picture','design'].includes(kind))return false;
  incoming='';incomingKind=kind;incomingResult='pending';return true;
}
function receiveChunk(chunk){
  if(typeof chunk!=='string'||chunk.length>49152||incoming.length+chunk.length>16*1024*1024)return false;
  incoming+=chunk;return true;
}
function receiveFinish(){
  const data=incoming,kind=incomingKind;incoming='';incomingKind='';
  (async()=>{
    try{
      if(kind==='design')await importDesign(JSON.parse(data));
      else {
        const src=await decodeLocal(data,kind==='texture'?1024:320);
        if(kind==='texture')setPaint({...paint,grain:'custom',title:'Custom',image:src.image},src.picture);
        else setPreview(src);
      }
      incomingResult='ok';dirty=true;
    }catch(_){incomingResult='failed';notify(tr('local_load_failed'));}
  })();
  return true;
}
window.OCFLightBox=Object.freeze({
  init(initialMode,locale='en'){if(!bridgeModes.includes(initialMode))return false;embeddedSetup(initialMode,locale);return true;},
  status:embeddedStatus,
  duration,loop(value){repeats[mode]=value;dirty=true;transport();return true;},
  motion(value){reduce=value;manualQueue=[];change=null;lid=manualLid;dirty=true;return true;},
  position(seconds){return seek(seconds/durations[mode]);},
  play(){play(true);return true;},pause(){play(false);return true;},
  resetCamera(){resetView();return true;},
  step(dir){jump(dir);return true;},
  focus(level,fraction){return window.OCFVisual.focus(level,fraction);},
  presentationFullscreen(enabled){document.body.classList.toggle('host-fullscreen',enabled);resize();return true;},
  takeRequest(){const command=bridgeCommand;bridgeCommand=null;if(command!==null)bridgeBusy=true;return command;},
  operationDone(success,message){bridgeBusy=false;if(message)notify(tr(message));return true;},
  snapshotDesign(){savedSnapshot=JSON.stringify(design());return savedSnapshot.length;},
  designChunk(offset,size){return savedSnapshot.slice(offset,offset+size);},
  clearSnapshot(){savedSnapshot='';return true;},
  receiveStart,receiveChunk,receiveFinish,receiveResult(){return incomingResult;},
  // Explicitly exposed only to the immutable local host.
  request:requestHost
});
