#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reproducible local envelope amendment to the reviewed Opal HTML.

Only host geometry/camera code changes. Model/anchor, lesson, shader and
attribution bytes are retained. Apply to the pinned pre-amendment runtime.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / 'android/app/src/stillwater/assets/stillwater/index.html'
RECEIPT = ROOT / 'docs/third-party/stillwater/runtime-receipt.json'
BASE = '7904228d02f0f0339b22180195d83ba508dd6298a567489062e1ee2fec1b8330'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Expected one geometry source match: ' + old[:100])
    return text.replace(old, new)

def amend(text):
    text = replace(text, '''  const meshes=doc.meshes.map(m=>{
    const p=m.primitives[0],a=p.attributes,f=get(p.indices);
    return {pos:upload(get(a.POSITION)),n:upload(get(a.NORMAL)),color:a.COLOR_0===undefined?null:upload(get(a.COLOR_0)),''',
'''  // Compute the actual furthest body vertex once per loaded pose. The
  // authored anchors and model buffers are unchanged; unlike the original
  // radius hint, this covers seated legs, hands, head and all camera angles.
  const sphereCenter=points['energy-ball-center'].position;
  let sphereBound=0;
  const meshes=doc.meshes.map(m=>{
    const p=m.primitives[0],a=p.attributes,f=get(p.indices),vertices=get(a.POSITION);
    for(let i=0;i<vertices.length;i+=3)
      sphereBound=max(sphereBound,hypot(vertices[i]-sphereCenter[0],vertices[i+1]-sphereCenter[1],vertices[i+2]-sphereCenter[2]));
    return {pos:upload(vertices),n:upload(get(a.NORMAL)),color:a.COLOR_0===undefined?null:upload(get(a.COLOR_0)),''')
    text = replace(text, 'return loaded[name]={meshes,points,frame:doc.nodes[0].extras};',
        'return loaded[name]={meshes,points,frame:doc.nodes[0].extras,sphereBound};')
    text = replace(text, '''  if(state.field==='sphere'){width=max(width,seated?1.49:2.24);height=max(height,seated?1.49:2.24);}''',
'''  if(state.field==='sphere'){
    center=spot('energy-ball-center');
    // At reset zoom, reserve the entire later-expanded sphere in every
    // orientation. The user's explicit pinch/orbit remains independent.
    const diameter=2*ballEnvelope(1).radius*1.08;
    width=max(width,diameter);height=max(height,diameter);
  }''')
    text = replace(text, '''function energyBall(time){
  // Guided frames supply exact radius, independent of the quantized
  // accessibility slider. In manual mode the slider remains authoritative.
  const t=state.guide?guidedExpansion:Number($('stageSize').value)/100;
  const density=.11+.89*t;
  const radius=(.041+t*(frame.sphereRadius-.041))*(1+.011*sin(time*.84));
  const origin=interp(spot('energy-ball-seed'),spot('energy-ball-center'),t);''',
'''// The first established around-body cue is 78% of the existing expansion
// contract. It is not 78% of the full-body coverage. Remaining progress
// enlarges the already complete shell, without changing its center.
function ballEnvelope(extent){
  const t=clamp(extent,0,1),around=.78,first=clamp(t/around,0,1);
  const bodyRadius=max(frame.sphereRadius,figure.sphereBound*1.10);
  const finalRadius=bodyRadius*1.18;
  const radius=t<=around?.041+first*(bodyRadius-.041):
    bodyRadius+(t-around)/(1-around)*(finalRadius-bodyRadius);
  return {radius,origin:interp(spot('energy-ball-seed'),spot('energy-ball-center'),first)};
}
function energyBall(time){
  // Guided frames supply exact extent, independent of the quantized
  // accessibility slider. In manual mode the slider remains authoritative.
  const t=state.guide?guidedExpansion:Number($('stageSize').value)/100;
  const density=.11+.89*t;
  const {radius,origin}=ballEnvelope(t);''')
    return text

if __name__ == '__main__':
    raw = RUNTIME.read_bytes()
    receipt = json.loads(RECEIPT.read_text())
    if digest(raw) != BASE or receipt['runtime_html_sha256'] != BASE:
        raise ValueError('Not the exact reviewed pre-amendment runtime')
    revised = amend(raw.decode('utf-8')).encode('utf-8')
    RUNTIME.write_bytes(revised)
    receipt.update(runtime_html_sha256=digest(revised),runtime_html_bytes=len(revised),
        energy_ball_geometry={'base_runtime_sha256':BASE,
          'adapter_sha256':digest(Path(__file__).read_bytes())})
    RECEIPT.write_text(json.dumps(receipt,indent=2)+'\n')
