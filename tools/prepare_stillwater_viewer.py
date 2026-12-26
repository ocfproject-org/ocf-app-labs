#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Adapt the exact authorized Stillwater kit into an offline Android Labs asset.

Input source is a specifically supplied ZIP (not a URL). Verify ZIP and
component SHA-256 before making any change. The three embedded GLB byte
strings and all rendering shaders/body-map effect code are retained.
"""
import argparse
import base64
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile

ZIP_SHA='0caf3d09139c3c92433e6ba69e35036e1907144eb74197d17df83d330e4432e4'
ORIGINAL={
 'source/viewer.html':'0a942da942b895d33524901910f93dc7cdad0cd4e16f4f0dc4e128e66fe4f84b',
 'source/viewer.js':'67d14548c2f471b8e2d2364d4849371b614090e8155c3c5c368826d544d894d9',
 'source/systems.js':'f5eff8273e22d281f1b363a2f296f623c0438c45056cccfe8922bb882be6a273',
 'models/anchors.json':'c54dcb6b59145918fe6132274b08863f2c00a0740768ed35ab24d62662d441a8',
 'models/seated.glb':'481a539197b425c1abc8622dcddba81e212c19d834aa276663ad636340c55bec',
 'models/standing.glb':'b87d74df3cbef07f51afb8e98c72b5a017af4e9ad6e9821e1b00bc911a2a3f85',
 'models/supine.glb':'ce4d5234ee7372870003340a31dd8023dcc5c4a8ae7997e24f1252615508c365',
}
def sha(b):return hashlib.sha256(b).hexdigest()
def replace(s,a,b):
    if s.count(a)!=1:raise ValueError('Expected exact one source match: '+a[:80])
    return s.replace(a,b)

def prepare(kit:Path,out:Path,receipt:Path):
    if sha(kit.read_bytes())!=ZIP_SHA:raise ValueError('Unexpected user ZIP digest')
    with ZipFile(kit) as z:
        manifest=dict((name,digest) for digest,name in (row.split() for row in z.read('Stillwater/SHA256SUMS.txt').decode().splitlines()))
        raw={k:z.read('Stillwater/'+k) for k in ORIGINAL}
        # Compare exact source hashes and the supplied SHA manifest. ZIP itself
        # pins the source. The HTML template digest is read from its authoritative manifest.
        for k,v in raw.items():
            if sha(v)!=manifest[k]:raise ValueError(k+' differs from user manifest')
            if sha(v)!=ORIGINAL[k]:raise ValueError(k+' differs from reviewed source')
        assets={p:base64.b64encode(raw['models/'+p+'.glb']).decode('ascii') for p in ('seated','standing','supine')}
        html=raw['source/viewer.html'].decode()
        js=raw['source/viewer.js'].decode()
        systems=raw['source/systems.js'].decode()
    html=replace(html,'<meta charset="utf-8">','''<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'none'; img-src data:; media-src 'none'; worker-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'">''')
    html=replace(html,'<span class="quiet header-note">','<span id="touchHint" class="quiet header-note">')
    html=replace(html,'<div class="group"><h2>Posture</h2>','<div class="group"><h2 id="postureHeading">Posture</h2>')
    html=replace(html,'<div class="group"><h2>Energy field</h2>','<div class="group"><h2 id="fieldHeading">Energy field</h2>')
    html=replace(html,'</div></div>\n<div class="group"><label class="row">Chakras','''</div>
<label class="row" style="margin-top:12px"><span id="overlayLabel">REBAL overlay</span><input type="checkbox" id="overlay"></label>
<label class="row"><span id="directionLabel">Right to left</span><input type="checkbox" id="direction" checked></label>
<label class="row" style="margin-top:10px"><span id="speedLabel">Flow speed</span><input type="range" id="speed" min=".5" max="1.5" step=".25" value="1"></label>
<select id="tint" aria-label="Field color"><option value="multi">Original palette</option><option value="white">White</option><option value="lilac">Lilac</option><option value="gold">Gold</option><option value="blue">Blue</option><option value="green">Green</option></select>
</div>
<div class="group"><label class="row">Chakras''')
    html=replace(html,'</select></div>\n<div class="group"><p class="quiet" id="notes"></p><a id="download">Save pose as GLB ↓</a></div>','''</select>
<select id="region" aria-label="Body region" hidden><option value="all">All regions</option></select></div>
<div class="group"><h2 id="qualityHeading">Rendering quality</h2><select id="quality" aria-label="Rendering quality"><option value="auto">Auto</option><option value="full">Detailed 3D</option><option value="balanced">Balanced</option></select><p class="quiet" id="qualityStatus"></p></div>
<div class="group"><p class="quiet" id="notes"></p><p class="quiet" id="credit">Stillwater original OCF model kit · symbolic visualization · no sound</p></div>''')
    html=replace(html,'<input id="showLabels" type="checkbox">','<input id="showLabels" type="checkbox" checked>')
    # Flutter hybrid-composition WebView can swallow the platform select popup
    # (observed on API 36). Preserve the original closed values/handlers as
    # hidden data-only selects; normal DOM buttons own the visible accessible
    # disclosure and option list. No Android popup window is required.
    for ident in ('tint','system','region','quality'):
        pattern=rf'(<select id="{ident}"[^>]*>.*?</select>)'
        def wrap(m):
            return m.group(1)+f'<div id="{ident}Choice" class="local-choice"><button type="button" id="{ident}ChoiceButton" class="choice-summary" aria-expanded="false" aria-controls="{ident}ChoiceList"></button><div id="{ident}ChoiceList" class="choice-list" hidden role="group"></div></div>'
        html,n=re.subn(pattern,wrap,html,count=1,flags=re.S)
        if n!=1:raise ValueError('Missing exact choice field '+ident)

    # CSS in an Android WebView: let the entire viewer scroll natively while
    # reserving touch-action:none only to the actual orbit canvas.
    html=replace(html,'</style>', '''#stage{touch-action:none}#error{pointer-events:none}html,body{overscroll-behavior:contain}
#tint,#system,#region,#quality{display:none!important}
.local-choice{margin-top:11px}.choice-summary{display:flex;align-items:center;justify-content:space-between;width:100%;min-height:44px;text-align:left;font-size:14px;gap:8px}
.choice-summary::after{content:'▾';flex:none}.choice-summary[aria-expanded=true]::after{content:'▴'}
.choice-list{display:grid;grid-template-columns:1fr;gap:5px;margin-top:7px;padding:6px;border:1px solid var(--line);border-radius:9px}
.choice-list button{min-height:44px;text-align:left;white-space:normal;overflow-wrap:anywhere}.choice-list button[aria-pressed=true]::before{content:'✓ ';font-weight:bold}
#regionChoiceList{max-height:38dvh;overflow-y:auto;overscroll-behavior:contain;grid-template-columns:repeat(auto-fit,minmax(115px,1fr))}
</style>''')
    js=replace(js,"clock:0,run:!matchMedia('(prefers-reduced-motion: reduce)').matches,turn:false};",
               "clock:0,run:false,turn:false,overlay:false,clockwise:false,speed:1,tint:'multi',quality:'auto',level:'full',slow:false,region:'all',locale:'en',guide:null};")
    # Keep only the active posed model's GPU buffers. Embedded GLBs remain exact.
    js=replace(js,'  const url=URL.createObjectURL(new Blob([bytes],{type:\'model/gltf-binary\'}));\n  return loaded[name]={meshes,points,frame:doc.nodes[0].extras,url};',
               '  return loaded[name]={meshes,points,frame:doc.nodes[0].extras};')
    js=replace(js,'  state.pose=name;figure=loadPose(name);','''  if(figure && state.pose!==name){
    for(const m of figure.meshes)for(const b of [m.pos,m.n,m.color,m.indices])if(b)gl.deleteBuffer(b);
    delete loaded[state.pose];
  }
  state.pose=name;figure=loadPose(name);''')
    js=replace(js,"  $('download').href=figure.url;$('download').download=name+'.glb';","  // Exporting raw model files is not part of the in-app viewer.\n  updateRegionOptions();")
    js=replace(js,"if(state.field==='rebal'){","if(state.field==='rebal'||state.overlay){")
    js=replace(js,"if(state.field==='sphere')width=height=seated?1.49:2.24;","if(state.field==='sphere'){width=max(width,seated?1.49:2.24);height=max(height,seated?1.49:2.24);}")
    # Direction choice changes angular winding only; forward time keeps the
    # supplied 15/75/90% crown-down-feet-central return progression.
    js=replace(js,'  for(let i=0;i<144;i++){','  const strands=state.level===\'balanced\'?72:144,steps=state.level===\'balanced\'?76:106;\n  for(let i=0;i<strands;i++){')
    js=replace(js,'const angle=tau*(i/144+phase);','const angle=tau*(i/strands+(state.clockwise?phase:-phase));')
    js=replace(js,'const side=i%9===0?gold:i%4===0?pearl:i%3===0?cyan:blue;',
               "const original=i%9===0?gold:i%4===0?pearl:i%3===0?cyan:blue;\n    const side=tintColor(original);")
    js=replace(js,'const theta=angle+.43*u+.07*sin(9*u+6*k);','const theta=angle+(state.clockwise?1:-1)*(.43*u+.07*sin(9*u+6*k));')
    js=replace(js,'for(let j=1;j<=106;j++){\n      const u=.9*j/106,','for(let j=1;j<=steps;j++){\n      const u=.9*j/steps,')
    js=replace(js,'line(p,q,end<.08?gold:side,','line(p,q,end<.08?tintColor(gold):side,')
    js=replace(js,'for(let j=0;j<8;j++){','for(let j=0;j<(state.level===\'balanced\'?4:8);j++){')
    js=replace(js,'glow(q,near?gold:j%3?pearl:side,','glow(q,near?tintColor(gold):j%3?tintColor(pearl):side,')
    js=replace(js,"glow(spot('rebal-crown'),gold,.18,.38);glow(spot('rebal-return'),gold,.13,.29);",
               "glow(spot('rebal-crown'),tintColor(gold),.18,.38);glow(spot('rebal-return'),tintColor(gold),.13,.29);")
    js=replace(js,'for(let i=0;i<88;i++){','const strands=state.level===\'balanced\'?48:88,steps=state.level===\'balanced\'?76:108;\n  for(let i=0;i<strands;i++){')
    js=replace(js,'for(let j=1;j<=108;j++){','for(let j=1;j<=steps;j++){')
    js=replace(js,'const q=point(j*tau/108);','const q=point(j*tau/steps);')
    js=replace(js,'line(p,q,i%4?cyan:gold,','line(p,q,tintColor(i%4?cyan:gold),')
    # Region marker uses actual named BodyMap point, independent of system palette.
    js=replace(js,'let i=0;\n  for(const {p,color,size,alpha} of art.lights)glow(p,color,size,alpha*(.83+.17*cos(i++*.28+time*1.4)));',
        '''let i=0;
  for(const {p,color,size,alpha} of art.lights)glow(p,color,size,alpha*(.83+.17*cos(i++*.28+time*1.4)));
  if(state.region!=='all'&&bodyPoints[state.region]){
    glow(bodyPoints[state.region].position,pearl,.095,.75);
  }''')
    # Exact supplied spiral math; host adds independently controlled strength/color/phase.
    js=replace(js,"if(state.focus!=='all'&&state.focus!==id)continue;\n    const c=bodyPoints[id],p=c.display,color=rgb(c.color);\n    const solo=state.focus===id;",
        """const g=state.guide&&state.guide[id];
    if(g&&g.strength<=0)continue;
    if(!state.guide&&state.focus!=='all'&&state.focus!==id)continue;
    const c=bodyPoints[id],p=c.display,color=rgb(g?g.color:c.color);
    const solo=state.focus===id;
    const strength=g?g.strength:1, motionTime=g?g.elapsed_ms/1000:time;""")
    js=replace(js,'*(1+.052*sin(time*1.75));','*(1+.052*sin(motionTime*1.75));')
    js=replace(js,'angle=i*tau/13+time*.79-4.4*t;','angle=i*tau/13+motionTime*.79-4.4*t;')
    js=replace(js,'line(prev,q,color,(.16+.46*(1-t))*(1-pow(t,4)));prev=q;','line(prev,q,color,strength*(.16+.46*(1-t))*(1-pow(t,4)));prev=q;')
    js=replace(js,'if(j===24&&i%3===0)glow(q,color,.012,.5);','if(j===24&&i%3===0)glow(q,color,.012,.5*strength);')
    js=replace(js,'glow(p,color,size*4.5,.39);glow(p,color,size*2.32,.62);glow(p,pearl,size*.66,.79);',
        'glow(p,color,size*4.5,.39*strength);glow(p,color,size*2.32,.62*strength);glow(p,pearl,size*.66,.79*strength);')
    js=replace(js,"const chosen=chakraIDs.filter(id=>state.focus==='all'||id===state.focus);",
               "const chosen=chakraIDs.filter(id=>state.focus==='all'||id===state.focus);")
    js=replace(js,'d.textContent=bodyPoints[id].label;','d.textContent=centerLabel(id);')
    js=replace(js,"if(state.field==='rebal')rebal(state.clock);","if(state.field==='rebal'||state.overlay)rebal(state.clock);")
    # Explicit local control handlers for newly integrated options.
    js=replace(js,"  $('system').hidden=!$('map').checked;$('chakraMenu').hidden=!$('chakra').checked;",
        "  $('system').hidden=!$('map').checked;$('region').hidden=!$('map').checked;$('chakraMenu').hidden=!$('chakra').checked;")
    js=replace(js,"  $('play').textContent=state.run?'Pause':'Play';toggle($('turn'),state.turn);","  $('play').textContent=t(state.run?'Pause':'Play');toggle($('turn'),state.turn);")
    js=replace(js,"  $('zoom').value=state.zoom;\n  $('notes').textContent=",'''  $('zoom').value=state.zoom;
  $('overlay').checked=state.overlay;$('direction').checked=!state.clockwise;
  $('speed').value=state.speed;$('tint').value=state.tint;
  $('quality').value=state.quality;$('region').value=state.region;
  $('qualityStatus').textContent=state.slow?t('Graphics slow. Use the lightweight view if needed.'):state.quality==='auto'?t(state.level==='balanced'?'Auto: balanced':'Auto: detailed'):'';
  syncChoices();
  $('notes').textContent=''')
    js=replace(js,"'The colored paths are symbolic illustrations for guided visualization.':","t('The colored paths are symbolic illustrations for guided visualization.'):")
    js=replace(js,"'Follow the current from the crown, around the body and back up through its center.':","t('Follow the current from the crown, around the body and back up through its center.'):")
    js=replace(js,"'Move the slider to expand the sphere from the heart or bring it back in.':","t('Move the slider to expand the sphere from the heart or bring it back in.'):")
    js=replace(js,"'Select a center to see its vortex from the side. Drag the figure to change your view.':","t('Select a center to see its vortex from the side. Drag the figure to change your view.'):")
    js=replace(js,"'The unlit guides are stored as named points in each 3D file.';","t('The unlit guides are stored as named points in each 3D file.');")
    js=replace(js,"el.append(dot,id==='all'?'All centers':bodyPoints[id].label);","el.append(dot,id==='all'?t('All centers'):centerLabel(id));")
    js=replace(js,"$('reset').onclick=reset;","""$('reset').onclick=reset;
$('overlay').oninput=()=>{state.overlay=$('overlay').checked;sync();};
$('direction').oninput=()=>{state.clockwise=!$('direction').checked;sync();};
$('speed').oninput=()=>{state.speed=clamp(Number($('speed').value),.5,1.5);sync();};
$('tint').onchange=()=>{state.tint=$('tint').value;sync();};
$('quality').onchange=()=>{state.quality=$('quality').value;state.level=state.quality==='balanced'?'balanced':'full';state.slow=false;recent=[];sync();};
$('region').onchange=()=>{state.region=$('region').value;sync();};""")
    # Strict local context recovery: no reload/navigation, offer Flutter fallback.
    js=replace(js,"canvas.addEventListener('webglcontextrestored',()=>location.reload());",
               "canvas.addEventListener('webglcontextrestored',()=>{state.run=false;state.slow=true;failure('Graphics interrupted. Reopen Stillwater or use the lightweight view.');});")
    js=replace(js,"if(opts.pose&&Object.hasOwn(encoded,opts.pose))pose(opts.pose);","if(opts.pose&&Object.hasOwn(encoded,opts.pose)&&opts.pose!==state.pose)pose(opts.pose);")
    js=replace(js,"    if(typeof opts.play==='boolean')state.run=opts.play;\n    sync();","""    if(typeof opts.play==='boolean')state.run=opts.play;
    if(typeof opts.overlay==='boolean')state.overlay=opts.overlay;
    if(typeof opts.clockwise==='boolean')state.clockwise=opts.clockwise;
    if(Number.isFinite(opts.speed))state.speed=clamp(opts.speed,.5,1.5);
    if(['multi','white','lilac','gold','blue','green'].includes(opts.tint))state.tint=opts.tint;
    if(['auto','full','balanced'].includes(opts.quality)){
      state.quality=opts.quality;state.level=state.quality==='balanced'?'balanced':'full';
    }
    if(opts.region==='all'||(typeof opts.region==='string'&&opts.region.startsWith('body-')&&bodyPoints[opts.region]))state.region=opts.region;
    sync();""")
    js=replace(js,"  points(){return JSON.parse(JSON.stringify(bodyPoints));}","""  points(){return JSON.parse(JSON.stringify(bodyPoints));},
  snapshot(){return {pose:state.pose,field:state.field,expansion:Number($('stageSize').value)/100,
    chakra:$('chakra').checked?state.focus:'off',system:$('map').checked?$('system').value:'off',
    labels:$('showLabels').checked,overlay:state.overlay,clockwise:state.clockwise,
    speed:state.speed,tint:state.tint,quality:state.quality,region:state.region};},
  status(){return {ready:$('error').hidden,slow:state.slow,pose:state.pose,level:state.level,
    clock:state.clock,playing:state.run,selected:$('chakra').checked?state.focus:'off',
    system:$('map').checked?$('system').value:'off',field:state.field,expansion:Number($('stageSize').value)/100,
    labelCount:$('labels').childElementCount};},
  locale(lang){state.locale=['en','es','pt','fr'].includes(lang)?lang:'en';localize();pose(state.pose);},
  manual(){state.guide=null;state.run=false;sync();},
  frame(opts){
    state.guide=Object.fromEntries(opts.centers.map(c=>[c.id,{strength:c.strength,color:c.color,elapsed_ms:c.elapsed_ms}]));
    this.set({pose:opts.pose,field:opts.field,expansion:opts.expansion,chakra:opts.selected,
      system:opts.system,labels:opts.labels,overlay:opts.overlay,region:opts.region,play:false});
    this.seek(opts.reducedMotion?0:opts.position_ms/1000);
  }""")
    # A non-repeating, per-view local frame-time budget. No device identity
    # or timings leave the app; detailed geometry remains available.
    js=replace(js,'let previous=0;','let previous=0,recent=[];')
    js=replace(js,'    const dt=min(.1,(now-previous)*.001);\n    if(state.run){state.clock+=dt;if(state.turn)state.yaw+=dt*.22;}',
        '''    const dt=min(.1,max(0,(now-previous)*.001));
    if(state.run&&previous>0&&state.quality==='auto'){
      recent.push(now-previous);if(recent.length>12)recent.shift();
      if(recent.length===12&&recent.filter(v=>v>40).length>=8){
        if(state.level==='full'){state.level='balanced';recent=[];sync();}
        else {state.slow=true;state.run=false;sync();recent=[];}
      }
    }
    if(state.run){state.clock+=dt*state.speed;if(state.turn)state.yaw+=dt*.22;}''')
    # Insert locale and tint helpers inside the audited viewer closure before
    # any UI event or WebGL render occurs. No user-supplied HTML/code input.
    helpers=r"""
const lex={
 es:{'Field color':'Color del campo','Body region':'Región del cuerpo','Pause':'Pausa','Play':'Iniciar','Orbit':'Órbita','Reset view':'Restablecer vista','Posture':'Postura','Seated':'Sentado','Standing':'De pie','Lying down':'Acostado','Energy field':'Campo de energía','Off':'Ninguno','Energy Ball':'Esfera de energía','REBAL overlay':'Campo REBAL','Right to left':'De derecha a izquierda','Flow speed':'Velocidad del flujo','Original palette':'Paleta original','White':'Blanco','Lilac':'Lila','Gold':'Dorado','Blue':'Azul','Green':'Verde','Chakras':'Chakras','Show labels':'Mostrar nombres','Living Body Map':'Mapa del cuerpo vivo','All regions':'Todas las regiones','Rendering quality':'Calidad de imagen','Auto':'Auto','Detailed 3D':'3D detallado','Balanced':'Equilibrado','All centers':'Todos los centros','Root':'Raíz','Sacral':'Sacro','Solar plexus':'Plexo solar','Heart':'Corazón','Throat':'Garganta','Third eye':'Tercer ojo','Crown':'Corona','Nerves · Blue':'Nervios · Azul','Circulation · Red':'Circulación · Rojo','Muscles & bones · Orange':'Músculos y huesos · Naranja','Organs & glands · Yellow':'Órganos y glándulas · amarillo','Combined · White':'Combinado · Blanco','Expansion':'Expansión','Zoom':'Zoom'},
 pt:{'Field color':'Cor do campo','Body region':'Região do corpo','Pause':'Pausa','Play':'Iniciar','Orbit':'Órbita','Reset view':'Redefinir vista','Posture':'Postura','Seated':'Sentado','Standing':'Em pé','Lying down':'Deitado','Energy field':'Campo de energia','Off':'Nenhum','Energy Ball':'Esfera de energia','REBAL overlay':'Campo REBAL','Right to left':'Da direita para a esquerda','Flow speed':'Velocidade do fluxo','Original palette':'Paleta original','White':'Branco','Lilac':'Lilás','Gold':'Dourado','Blue':'Azul','Green':'Verde','Chakras':'Chakras','Show labels':'Mostrar nomes','Living Body Map':'Mapa do corpo vivo','All regions':'Todas as regiões','Rendering quality':'Qualidade da imagem','Auto':'Auto','Detailed 3D':'3D detalhado','Balanced':'Equilibrado','All centers':'Todos os centros','Root':'Raiz','Sacral':'Sacral','Solar plexus':'Plexo solar','Heart':'Coração','Throat':'Garganta','Third eye':'Terceiro olho','Crown':'Coroa','Nerves · Blue':'Nervos · Azul','Circulation · Red':'Circulação · Vermelho','Muscles & bones · Orange':'Músculos e ossos · Laranja','Organs & glands · Yellow':'Órgãos e glândulas · Amarelo','Combined · White':'Combinado · Branco','Expansion':'Expansão','Zoom':'Zoom'},
 fr:{'Field color':'Couleur du champ','Body region':'Région du corps','Pause':'Pause','Play':'Démarrer','Orbit':'Orbite','Reset view':'Réinitialiser la vue','Posture':'Posture','Seated':'Assis','Standing':'Debout','Lying down':'Allongé','Energy field':'Champ énergétique','Off':'Aucun','Energy Ball':'Boule d’énergie','REBAL overlay':'Champ REBAL','Right to left':'De droite à gauche','Flow speed':'Vitesse du flux','Original palette':'Palette originale','White':'Blanc','Lilac':'Lilas','Gold':'Doré','Blue':'Bleu','Green':'Vert','Chakras':'Chakras','Show labels':'Afficher les noms','Living Body Map':'Carte du corps vivant','All regions':'Toutes les régions','Rendering quality':'Qualité de rendu','Auto':'Auto','Detailed 3D':'3D détaillée','Balanced':'Équilibrée','All centers':'Tous les centres','Root':'Racine','Sacral':'Sacré','Solar plexus':'Plexus solaire','Heart':'Cœur','Throat':'Gorge','Third eye':'Troisième œil','Crown':'Couronne','Nerves · Blue':'Nerfs · Bleu','Circulation · Red':'Circulation · Rouge','Muscles & bones · Orange':'Muscles et os · Orange','Organs & glands · Yellow':'Organes et glandes · Jaune','Combined · White':'Combiné · Blanc','Expansion':'Expansion','Zoom':'Zoom'}
};
function t(s){return lex[state.locale]?.[s]||s;}
function centerLabel(id){return t(bodyPoints[id].label);}
const choiceIDs=['tint','system','region','quality'];
const choiceNames={tint:'Field color',system:'Living Body Map',region:'Body region',quality:'Rendering quality'};
let openChoice=null;
function syncChoices(){
  for(const id of choiceIDs){
    const source=$(id),wrap=$(id+'Choice'),summary=$(id+'ChoiceButton'),list=$(id+'ChoiceList');
    wrap.hidden=source.hidden===true;
    if(wrap.hidden&&openChoice===id)openChoice=null;
    const options=Array.from(source.options||source.children),name=t(choiceNames[id]);
    const signature=JSON.stringify(options.map(o=>[o.value,o.textContent]));
    if(list.dataset.signature!==signature){
      list.replaceChildren();list.dataset.signature=signature;
      for(const option of options){
        const button=document.createElement('button');button.type='button';button.dataset.value=option.value;button.textContent=option.textContent;
        button.onclick=()=>{source.value=option.value;openChoice=null;source.onchange();summary.focus?.();};
        list.append(button);
      }
    }
    const selected=options.find(o=>o.value===source.value)||options[0];
    summary.textContent=selected?.textContent||name;
    summary.setAttribute('aria-label',name+': '+summary.textContent);
    summary.setAttribute('aria-expanded',String(openChoice===id));
    list.setAttribute('aria-label',name);list.hidden=openChoice!==id;
    summary.onclick=()=>{openChoice=openChoice===id?null:id;syncChoices();};
    wrap.onkeydown=e=>{if(e.key==='Escape'&&openChoice===id){openChoice=null;syncChoices();summary.focus?.();e.preventDefault();}};
    for(const button of list.children)button.setAttribute('aria-pressed',String(button.dataset.value===source.value));
  }
}

function tintColor(fallback){
  const c={white:'#f4f3ff',lilac:'#c997ff',gold:'#ffbf62',blue:'#63baff',green:'#70ecbf'}[state.tint];
  return c?rgb(c):fallback;
}
function updateRegionOptions(){
  const el=$('region');if(!el)return;
  el.replaceChildren();
  for(const id of ['all',...Object.keys(bodyPoints).filter(k=>k.startsWith('body-'))]){
    const row=document.createElement('option');row.value=id;
    row.textContent=id==='all'?t('All regions'):id.slice(5).replace(/-/g,' ');
    el.append(row);
  }
  if(!bodyPoints[state.region]&&state.region!=='all')state.region='all';
  el.value=state.region;
}
function localize(){
  document.documentElement.lang=state.locale;
  const texts={postureHeading:'Posture',fieldHeading:'Energy field',overlayLabel:'REBAL overlay',
    directionLabel:'Right to left',speedLabel:'Flow speed',qualityHeading:'Rendering quality',reset:'Reset view',turn:'Orbit'};
  for(const [id,key] of Object.entries(texts))$(id).textContent=t(key);
  const poseText={seated:'Seated',standing:'Standing',supine:'Lying down'};
  const fieldText={off:'Off',rebal:'REBAL',sphere:'Energy Ball'};
  for(const el of $('poses').children)el.textContent=t(poseText[el.dataset.p]);
  for(const el of $('fields').children)el.textContent=t(fieldText[el.dataset.f]);
  const systemText={nerves:'Nerves · Blue',circulation:'Circulation · Red','muscles-bones':'Muscles & bones · Orange','organs-glands':'Organs & glands · Yellow',combined:'Combined · White'};
  for(const option of $('system').options)option.textContent=t(systemText[option.value]);
  const qualityText={auto:'Auto',full:'Detailed 3D',balanced:'Balanced'};
  for(const option of $('quality').options)option.textContent=t(qualityText[option.value]);
  const tintText={multi:'Original palette',white:'White',lilac:'Lilac',gold:'Gold',blue:'Blue',green:'Green'};
  for(const option of $('tint').options)option.textContent=t(tintText[option.value]);
  for(const [id,key] of [['chakra','Chakras'],['map','Living Body Map'],['showLabels','Show labels']]){
    const el=$(id);if(el.parentNode&&el.parentNode.firstChild)el.parentNode.firstChild.nodeValue=t(key)+' ';
  }
}
"""
    js=replace(js,'let figure,bodyPoints,frame,chakraIDs,art,renderNeeded=true,scale,center,eye,right,above;',helpers+'\nlet figure,bodyPoints,frame,chakraIDs,art,renderNeeded=true,scale,center,eye,right,above;')
    html=replace(html,'application/json"></script>','application/json">'+json.dumps(assets)+'</script>')
    html=replace(html,'/* OCF_LOGIC */',systems+'\n'+js)
    # Actual JS source with 3 exact model bytes; no external resource or dynamic script loader.
    html_bytes=html.encode()
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_bytes(html_bytes)
    receipt.write_text(json.dumps({'schema':1,'input_zip_sha256':ZIP_SHA,
      'runtime_html_sha256':sha(html_bytes),'runtime_html_bytes':len(html_bytes),
      'reviewed_source_sha256':{k:sha(v) for k,v in raw.items()},
      'license':'User-confirmed redistributable under existing OCF Labs project license',
      'packaged_path':'assets/stillwater/index.html'},indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('kit',type=Path);p.add_argument('output',type=Path);p.add_argument('receipt',type=Path)
    a=p.parse_args();prepare(a.kit,a.output,a.receipt)
