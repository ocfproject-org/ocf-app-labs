#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Integrate the reviewed exact Energy Bar kernel into the admitted Labs viewer.
Usage: python tools/prepare_energy_bar_lesson.py BASE_HTML USER_KIT_ZIP ROOT
BASE_HTML is the original .14 runtime, produced by prepare_stillwater_viewer.py.
"""
import hashlib, json, sys, zipfile
from pathlib import Path
base, kit, root = map(Path,sys.argv[1:])
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(base.read_bytes())=='04d9b2e630fd351b01099a7532dc12a8c7cee9d0a4497a892e98e2cbf94fda06'
assert sha(kit.read_bytes())=='ac3d6ef1a8b25f2c019c96e2bb52b4f8c2c93a059f28840a0009858e6b9183b1'
s=base.read_text()
docs=root/'docs/third-party/energy-bar'
with zipfile.ZipFile(kit) as z:
    def item(name):
        matches=[n for n in z.namelist() if n.endswith('/'+name)]
        assert len(matches)==1,name
        return z.read(matches[0])
    kernel=item('source/energy-bar.js')
    lesson=item('lesson.json')
    viewer=item('source/viewer.js').decode()
    for name in ('energy-bar.js','lesson.json'):
        assert (docs/name).read_bytes()==(kernel if name.endswith('.js') else lesson)
    receipt_path=root/'docs/third-party/stillwater/runtime-receipt.json'
    receipt=json.loads(receipt_path.read_text())
    for name,digest in receipt['reviewed_source_sha256'].items():
        if name.startswith('models/'): assert sha(item(name))==digest,name
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b,1)
def part(a,b):return viewer[viewer.index(a):viewer.index(b,viewer.index(a))]
replace('</style>', '#ebLesson{padding:12px 16px;background:#091c30}#ebCaption{min-height:3em;line-height:1.5}#ebProgress{width:100%;min-height:28px}.ebControls{display:flex;gap:8px;flex-wrap:wrap}.ebControls button{min-height:44px}#ebLesson label{margin:12px 0;min-height:38px}#ebTime{display:block}#ebChapter{display:none!important}#ebChapterChoiceList{max-height:38dvh;overflow-y:auto;overscroll-behavior:contain}#ebLesson h2{font-size:17px}</style>')
replace('<div class="toolbar">','''<div id="ebLesson" hidden>
<h2 id="ebTitle">Learn Energy Bar Tool · Focus 10</h2>
<strong id="ebCue"></strong><p id="ebCaption"></p>
<label for="ebProgress" id="ebPosition">Lesson position</label><input id="ebProgress" type="range" min="0" max="80" step=".1" value="0"><output id="ebTime">0:00 / 1:20</output>
<div class="ebControls"><button id="ebPrior">Previous step</button><button id="ebNext">Next step</button><button id="ebReplay">Restart</button></div>
<label for="ebChapter" id="ebStep">Lesson step</label><select id="ebChapter"></select><div id="ebChapterChoice" class="local-choice"><button type="button" id="ebChapterChoiceButton" class="choice-summary" aria-expanded="false" aria-controls="ebChapterChoiceList"></button><div id="ebChapterChoiceList" class="choice-list" hidden role="group"></div></div>
<label class="row"><span id="ebHand">Left hand</span><input type="checkbox" id="ebLeft"></label>
<label class="row"><span id="ebFollowLabel">Follow the bar (close-up)</span><input type="checkbox" id="ebFollow" checked></label>
<label class="row"><span id="ebReduceLabel">Reduced motion</span><input type="checkbox" id="ebReduce"></label>
<p id="ebNote" class="quiet">Symbolic visual practice. Audio and Focus-bed selection are independent.</p>
</div><div class="toolbar">''')
toolbar=s[s.index('<div class="toolbar">'):s.index('</section>',s.index('<div class="toolbar">'))]
s=s.replace(toolbar,'',1).replace('<div id="ebLesson" hidden>',toolbar+'<div id="ebLesson" hidden>',1)
replace("const choiceIDs=['tint','system','region','quality'];","const choiceIDs=['tint','system','region','quality','ebChapter'];")
replace("const choiceNames={tint:","const choiceNames={ebChapter:'Lesson step',tint:")
replace("wrap.hidden=source.hidden===true;","wrap.hidden=source.hidden===true||(id==='ebChapter'&&(!ebMode||ebGuided));")
replace("name=t(choiceNames[id]);","name=id==='ebChapter'?$('ebStep').textContent:t(choiceNames[id]);")
replace('const state={pose:',  '/* ENERGY_BAR_KERNEL_BEGIN */\n'+kernel.decode()+'/* ENERGY_BAR_KERNEL_END */\nconst ebOriginal=/* ENERGY_BAR_LESSON_BEGIN */'+lesson.decode()+'/* ENERGY_BAR_LESSON_END */;\nconst ebTranslations='+json.dumps(json.loads((docs/'translations.json').read_text()),ensure_ascii=False,separators=(',',':'))+';\nlet ebLesson=createEnergyBar(ebOriginal),ebMode=false,bar=null,systemReduce=false,ebGuided=false;\nlet ebVisual=null,ebRequested=null,ebGain=1,ebPhase="steady",ebQuiet=0,ebDt=0,ebReset=false;\nconst state={pose:')
a=s[s.index('const body=program'):s.index('const light=program')]
replace(a,part('const body=program','const light=program'))
replace('function camera(){',part('const rod=program','function camera()').replace('lesson.', 'ebLesson.')+'function camera(){')
replace('const {yaw:a,pitch:b,zoom}=state;','''let {yaw:a,pitch:b,zoom}=state;
  const focus=bar&&$('ebFollow').checked&&!$('ebReduce').checked?bar.cameraMix:0;
  if(focus){
    a+=focus*(flat?-.55:bar.side*(.43+.18*sin(.17*bar.t)));
    b=clamp(b+focus*(flat?.49:seated?.33:.14),-1.52,1.52);
  }''')
replace('scale=min(canvas.width/width,canvas.height/height)*zoom;','''if(bar&&state.field==='off'){width*=1.10;height*=1.10;if(flat)height=max(height,1.26);}
  scale=min(canvas.width/width,canvas.height/height)*zoom;
  if(focus){
    const pulse=sin(Math.PI*clamp((bar.t-55)/14,0,1));
    const close=min(canvas.width/.497,canvas.height/.43)*zoom*(1+.16*pulse*pulse);
    const mixScale=scale*(1-focus)+close*focus;
    center=plus(center,sub(bar.center,center),focus*close/mixScale);scale=mixScale;
  }''')
replace("gl.uniform1f(body.dim,$('map').checked?.57:1);",'''const zero=[0,0,0];
  gl.uniform3fv(body.lightFrom,bar?bar.start:zero);
  gl.uniform3fv(body.lightTo,bar?bar.end:zero);
  gl.uniform3fv(body.lightColor,bar?bar.color.map(c=>c*bar.power):zero);
  gl.uniform1f(body.dim,$('map').checked?.57:1);''')
replace('camera();renderBody();','''if(ebMode&&$('stage').hidden){ebUpdate();return;}
  if(ebMode){
    const candidate=ebLesson.sample(state.clock,bodyPoints,frame,$('ebLeft').checked?'left':'right',$('ebReduce').checked);
    const handOrPose=ebRequested&&(state.pose!==ebRequested.pose||candidate.hand!==ebRequested.hand);
    const discontinuity=ebReset||handOrPose||(ebRequested&&Math.abs(state.clock-ebRequested.clock)>.30);
    ebRequested={clock:state.clock,pose:state.pose,hand:candidate.hand};ebReset=false;
    // Bounded brightness envelope for discontinuous seeks, repeated step
    // selection and view resets. Preserve the original timing/energy kernel
    // for normal contiguous playback. A burst of selections stays dim
    // until the last one settles, rather than flashing the full-strength rod.
    if(discontinuity&&ebVisual){
      ebQuiet=.35;
      if(handOrPose){ebGain=Math.min(ebGain,.12);ebPhase='hold';ebVisual=candidate;}
      else if(ebPhase!=='out'&&ebPhase!=='hold'){ebPhase='out';}
    }
    if(ebPhase==='out'){
      ebGain=Math.max(0,ebGain-ebDt/.40);
      if(ebGain===0){ebPhase='hold';ebVisual=candidate;}
    }else if(ebPhase==='hold'){
      ebVisual=candidate;ebQuiet=Math.max(0,ebQuiet-ebDt);
      if(ebQuiet===0)ebPhase='in';
    }else if(ebPhase==='in'){
      ebVisual=candidate;ebGain=Math.min(1,ebGain+ebDt/.65);
      if(ebGain===1)ebPhase='steady';
    }else {ebVisual=candidate;ebGain=1;}
    bar={...ebVisual,power:ebVisual.power*ebGain};
  }else bar=null;
  camera();renderBody();if(bar)renderRod(bar);''')
replace('gl.blendFunc(gl.ONE,gl.ONE);\n  if(state.field', 'gl.blendFunc(gl.ONE,gl.ONE);\n  if(bar){ebLesson.filaments(bar,(p,q,c,a)=>line(p,q,c,a*ebGain),(p,c,d,a)=>glow(p,c,d,a*ebGain));flush();}\n  if(state.field')
replace('flush();labelPositions();','flush();labelPositions();if(ebMode)ebUpdate();')
replace("function sync(){\n  for(const el of $('poses')",'''function sync(){
  if(ebMode)ebUpdate();
  for(const el of $('poses')''')
replace("$('play').onclick=()=>{state.run=!state.run;sync();};","$('play').onclick=()=>{if(ebMode&&state.clock>=ebLesson.lesson.duration)state.clock=0;state.run=!state.run;sync();};")
replace("if(state.turn)state.run=true;","if(state.turn&&!ebMode)state.run=true;if(ebMode&&$('ebReduce').checked)state.turn=false;")
replace('if(state.run||renderNeeded){','if(state.run||renderNeeded||(ebMode&&ebPhase!=="steady")){')
replace('const dt=min(.1,max(0,(now-previous)*.001));','const dt=min(.1,max(0,(now-previous)*.001));ebDt=dt;')
replace("$('reset').onclick=reset;","$('reset').onclick=()=>{if(ebMode)ebReset=true;reset();};")
replace('state.clock+=dt*state.speed;if(state.turn)state.yaw+=dt*.22;', '''state.clock+=dt*(ebMode?1:state.speed);
      if(ebMode&&state.clock>=ebLesson.lesson.duration){state.clock=ebLesson.lesson.duration;state.run=false;sync();}
      if(state.turn&&(!ebMode||!$('ebReduce').checked))state.yaw+=dt*.22;''')
replace('window.OCF={','''const ebLabels={
 es:['Aprende la barra de energía · Focus 10','Posición de la lección','Paso anterior','Paso siguiente','Reiniciar','Paso','Mano izquierda','Seguir la barra (primer plano)','Movimiento reducido','Práctica visual simbólica. El audio y Focus son independientes.'],
 pt:['Aprenda a barra de energia · Focus 10','Posição da lição','Etapa anterior','Próxima etapa','Reiniciar','Etapa','Mão esquerda','Seguir a barra (close)','Movimento reduzido','Prática visual simbólica. O áudio e Focus são independentes.'],
 fr:['Apprendre la barre d’énergie · Focus 10','Position de la leçon','Étape précédente','Étape suivante','Recommencer','Étape','Main gauche','Suivre la barre (gros plan)','Mouvement réduit','Pratique visuelle symbolique. Le son et Focus sont indépendants.']};
const ebDefaultLabels=['Learn Energy Bar Tool · Focus 10','Lesson position','Previous step','Next step','Restart','Lesson step','Left hand','Follow the bar (close-up)','Reduced motion','Symbolic visual practice. Audio and Focus-bed selection are independent.'];
function ebLocalize(){
  ['ebTitle','ebPosition','ebPrior','ebNext','ebReplay','ebStep','ebHand','ebFollowLabel','ebReduceLabel','ebNote'].forEach((id,i)=>$(id).textContent=(ebLabels[state.locale]||ebDefaultLabels)[i]);
  $('ebChapter').replaceChildren();
  ebLesson.lesson.cues.forEach((c,i)=>{const el=document.createElement('option');el.value=String(i);el.textContent=(i+1)+' · '+(ebTranslations[state.locale]?.[c.id]?.[0]||c.title);$('ebChapter').append(el);});
}
function ebUpdate(){
  const i=ebLesson.cueIndex(state.clock),c=ebLesson.lesson.cues[i],translated=ebTranslations[state.locale]?.[c.id];
  if($('ebCue').textContent!==(translated?.[0]||c.title))$('ebCue').textContent=translated?.[0]||c.title;
  if($('ebCaption').textContent!==(translated?.[1]||c.text))$('ebCaption').textContent=translated?.[1]||c.text;
  $('ebChapter').value=String(i);$('ebProgress').value=String(state.clock);$('ebProgress').max=String(ebLesson.lesson.duration);
  const fmt=t=>Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0');
  $('ebTime').textContent=fmt(state.clock)+' / '+fmt(ebLesson.lesson.duration);
  $('ebPrior').disabled=i===0;$('ebNext').disabled=i===ebLesson.lesson.cues.length-1;syncChoices();
}
function ebSeek(seconds){if(Number.isFinite(seconds)){state.clock=clamp(seconds,0,ebLesson.lesson.duration);state.run=false;sync();}}
function ebJump(i){
  const cues=ebLesson.lesson.cues;
  i=clamp(i,0,cues.length-1);const c=cues[i],span=(cues[i+1]?.start||ebLesson.lesson.duration)-c.start;
  ebSeek(c.start+span*(i===0?0:c.color?.34:c.id==='switch'?.16:.62));
}
$('ebPrior').onclick=()=>ebJump(ebLesson.cueIndex(state.clock)-1);
$('ebNext').onclick=()=>ebJump(ebLesson.cueIndex(state.clock)+1);
$('ebReplay').onclick=()=>ebSeek(0);
$('ebProgress').oninput=()=>ebSeek(Number($('ebProgress').value));
$('ebChapter').onchange=()=>ebJump(Number($('ebChapter').value));
$('ebLeft').oninput=sync;$('ebFollow').oninput=()=>{ebReset=true;sync();};
$('ebReduce').oninput=()=>{if($('ebReduce').checked)state.turn=false;sync();};
document.addEventListener('visibilitychange',()=>{if(document.hidden&&ebMode){state.run=false;sync();}});
window.OCF={
  energyBarMode(){if(ebMode)return;ebMode=true;state.field='off';state.overlay=false;$('chakra').checked=false;$('map').checked=false;state.run=false;state.turn=false;state.clock=0;$('ebLesson').hidden=false;ebLocalize();sync();},
  lessonGuided(value){if(!ebMode||typeof value!=='boolean')return false;
    ebGuided=value;state.run=false;state.turn=false;
    for(const id of ['play','turn','ebPosition','ebProgress','ebPrior','ebNext','ebReplay','ebStep','ebChapterChoice'])$(id).hidden=value;
    sync();return true;
  },
  lessonOptions(data){
    if(!ebMode||!data||Object.keys(data).sort().join(',')!=='closeup,hidden,left,reduce'||Object.values(data).some(v=>typeof v!=='boolean'))return false;
    $('ebLeft').checked=data.left;$('ebFollow').checked=data.closeup;$('ebReduce').checked=systemReduce||data.reduce;
    $('stage').hidden=data.hidden;if(data.hidden){state.run=false;state.turn=false;}if($('ebReduce').checked)state.turn=false;sync();return true;
  },
  lessonPosition(ms){if(!ebMode||!Number.isFinite(ms)||ms<0||ms>ebLesson.lesson.duration*1000)return false;ebSeek(ms/1000);return true;},
  lessonReducedMotion(value){if(!ebMode||typeof value!=='boolean')return false;systemReduce=value;$('ebReduce').disabled=value;if(value){$('ebReduce').checked=true;state.turn=false;}sync();return true;},
  lessonTiming(data){
    if(!ebMode||!data||Object.keys(data).sort().join(',')!=='duration,resets,starts'||!Number.isFinite(data.duration)||data.duration>3600||data.duration<16||!Array.isArray(data.starts)||data.starts.length!==16||!Array.isArray(data.resets)||data.resets.length!==5)return false;
    const valid=(n)=>typeof n==='number'&&Number.isFinite(n);
    if(data.starts[0]!==0||data.starts.some((v,i)=>!valid(v)||v<0||(data.starts[i+1]??data.duration)-v<(i===11?9:i===12?8:1))||data.resets.some((v,i)=>!valid(v)||v-data.starts[i+6]<.4||data.starts[i+7]-v<.4))return false;
    const clone=JSON.parse(JSON.stringify(ebOriginal));clone.duration=data.duration;
    clone.cues.forEach((c,i)=>{c.start=data.starts[i];if(c.color)c.reset=data.resets[i-6];});
    try{ebLesson=createEnergyBar(clone);}catch(_){return false;}ebSeek(0);ebLocalize();sync();return true;
  },''')
replace('state.clock=max(0,seconds);renderNeeded=true;', 'state.clock=ebMode?clamp(seconds,0,ebLesson.lesson.duration):max(0,seconds);renderNeeded=true;if(ebMode)ebUpdate();')
replace("labelCount:$('labels').childElementCount",'''labelCount:$('labels').childElementCount,energyBar:ebMode,lessonGuided:ebGuided,lessonStep:ebMode?ebLesson.lesson.cues[ebLesson.cueIndex(state.clock)].id:null,hand:$('ebLeft').checked?'left':'right',reducedMotion:$('ebReduce').checked,closeup:$('ebFollow').checked,imageryHidden:$('stage').hidden,lessonColor:bar?bar.color:null,lessonPower:bar?bar.power:null,lessonBrightness:ebGain,lessonSettling:ebPhase!=="steady"''')
replace('localize();pose(state.pose);','localize();if(ebMode)ebLocalize();pose(state.pose);')
output=root/'android/app/src/stillwater/assets/stillwater/index.html'
output.write_text(s)
receipt['energy_bar']={'kit_sha256':sha(kit.read_bytes()),'kernel_sha256':sha(kernel),'lesson_sha256':sha(lesson),'base_html_sha256':sha(base.read_bytes()),'viewer_source_sha256':sha(viewer.encode()),'translations_sha256':sha((docs/'translations.json').read_bytes()),'redistribution':'User confirmed public redistribution under existing OCF Labs project license (2026-12-26)'}
receipt['runtime_html_sha256']=sha(output.read_bytes())
receipt['runtime_html_bytes']=output.stat().st_size
receipt_path.write_text(json.dumps(receipt,indent=2)+'\n')
