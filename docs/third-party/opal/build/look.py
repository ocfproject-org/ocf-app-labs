#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Bake the reviewed meshes, look and view defaults into the final Labs runtime."""
import base64
import hashlib
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RUNTIME=Path('android/app/src/stillwater/assets/stillwater/index.html')
DOCS=Path('docs/third-party/stillwater/runtime-receipt.json')
MODELS=ROOT/'models'
BASE='8ba51135ff5c5b7cc3ca2454cdb49d1a95b7cf9d6a5352acab2ef4ee3c3cab35'
SHADER=(ROOT/'build/opal.glsl').read_text()
def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def style(html):
    marker='<script id="assets" type="application/json">'
    begin=html.index(marker)+len(marker)
    end=html.index('</script>',begin)
    bodies={k:base64.b64encode((MODELS/f'{k}.glb').read_bytes()).decode()
            for k in ('seated','standing','supine')}
    html=html[:begin]+json.dumps(bodies)+html[end:]
    i=html.index('  vec3 n=normalize(N);',html.index('const body=program('))
    android='  vec3 segment=lightTo-lightFrom;' in html[i:i+1900]
    j=html.index('  vec3 segment=lightTo-lightFrom;' if android else '  gl_FragColor=vec4(color*dim,1.);',i)
    html=html[:i]+SHADER+html[j:]
    if not android:
        html=html.replace('varying vec3 N,C;', 'varying vec3 N,C,P;').replace('N=camera*normal;C=col;', 'N=camera*normal;C=col;P=pos;')
        html=html.replace('Stillwater · OCF model viewer','Opal · OCF model viewer').replace('class="word">Stillwater','class="word">Opal')
    html=html.replace('#143450 0%,#091c30 55%,#030a14 100%','#263966 0%,#10203d 55%,#050d1e 100%')
    html=html.replace("state.pose==='supine'?.58:state.pose==='seated'?.075:.028",
                      "state.pose==='supine'?1.21:state.pose==='seated'?.155:.028")
    html=html.replace('let width=seated?1.045:1.04,height=seated?1.12:1.96;',
                      'let width=seated?1.12:1.04,height=seated?1.245:2.10;')
    html=html.replace('center=plus(center,frame.frontBody,.105);','center=plus(center,frame.frontBody,.16);')
    # Retain the original 3D funnel when selected individually. In the group
    # view, leave enough separation for the face and neck to read on a phone.
    html=html.replace("solo?.099:id==='chakra-third-eye'?.039:.053",
                      "solo?.061:id==='chakra-third-eye'?.024:.032")
    i=html.index('    // Actual spiral funnels',html.index('function drawChakras'))
    branch="""    if(!solo){
      const radius=size*.61;
      const strengthHere="""+('strength' if android else '1')+""";
      const localTime="""+('motionTime' if android else 'time')+""";
      const angle=localTime*.2;
      glow(p,color,size*5.6,.48*strengthHere);
      glow(p,color,size*2.4,.49*strengthHere);
      glow(p,pearl,size*.85,.68*strengthHere);
      let prior;
      for(let j=0;j<=40;j++){
        const a=tau*j/40+angle;
        const k=radius*(.91+.09*cos(a*8.-angle*8.));
        const next=plus(plus(p,right,cos(a)*k),above,sin(a)*k);
        if(prior)line(prior,next,color,strengthHere*.48);
        prior=next;
      }
      continue;
    }
"""
    html=html[:i]+branch+html[i:]
    html=html.replace('const original=i%9===0?gold:i%4===0?pearl:i%3===0?cyan:blue;',
                      'const original=i%9===0?pearl:i%4===0?cyan:i%3===0?[.25,.92,.85]:[.25,.55,.93];')
    html=html.replace("strands=state.level==='balanced'?72:144","strands=state.level==='balanced'?22:42")
    html=html.replace('for(let i=0;i<144;i++){','for(let i=0;i<42;i++){').replace('tau*(i/144+phase)','tau*(i/42+phase)')
    html=html.replace('(.097+.20*k)*','(.194+.27*k)*')
    html=html.replace('const rise=.136+.102*t;','const rise=.159+.050*t;')
    html=html.replace('frame.fieldRadius*(.76+.24*t)','frame.fieldRadius*(.886+.114*t)')
    html=html.replace("const tint=tintColor(i%4?cyan:gold);","const tint=tintColor(i%4?[1.,.73,.34]:pearl);")
    return html

def main():
    original=(ROOT/'base'/RUNTIME).read_bytes()
    assert sha(original)==BASE
    receipt=json.loads((ROOT/'base'/DOCS).read_text())
    html=style(original.decode()).encode()
    dest=ROOT/'update'/RUNTIME
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(html)
    receipt['opal']={'upstream_runtime_sha256':BASE,'shader_sha256':sha(SHADER.encode()),
        'source_glb_sha256':{k:v for k,v in receipt['reviewed_source_sha256'].items()
                             if k.endswith('.glb')}}
    for k in receipt['opal']['source_glb_sha256']:
        receipt['reviewed_source_sha256'][k]=sha((ROOT/k).read_bytes())
    receipt.update(runtime_html_sha256=sha(html),runtime_html_bytes=len(html))
    doc=ROOT/'update'/DOCS
    doc.parent.mkdir(parents=True,exist_ok=True)
    doc.write_text(json.dumps(receipt,indent=2)+'\n')
    standalone=(ROOT/'kit/Stillwater/OCF-Body-Viewer.html').read_text()
    (ROOT/'OCF-Opal-3D.html').write_text(style(standalone))
if __name__=='__main__':
    main()
