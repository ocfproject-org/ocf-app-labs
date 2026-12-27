#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Adapt the exact user-provided OCF Paths kit; preserve original scene code."""
import argparse,base64,hashlib,json,re
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
KIT_SHA='3c9b713979c14a807a3036d183b899c7515f48c61e404da391d372231f8ef5a7'
def sha(b):return hashlib.sha256(b).hexdigest()
def replace(s,a,b):
    if s.count(a)!=1:raise ValueError('Unexpected source marker '+a[:80])
    return s.replace(a,b)
def prepare(kit:Path,root=ROOT):
    if sha(kit.read_bytes())!=KIT_SHA:raise ValueError('Unexpected Paths kit')
    with ZipFile(kit) as z:
        names=z.namelist()
        if z.testzip() or len(names)!=len(set(names)):raise ValueError('Invalid kit ZIP')
        raw=z.read('OCF-Paths.html')
        payload=json.loads(re.search(rb'const data=(\{.*?\}), guide=',raw,re.S).group(1))
        if sha(base64.b64decode(payload['noise'],validate=True))!=sha(z.read('assets/fields.rgba')):raise ValueError('Noise mismatch')
        expected={f:sha(z.read('assets/'+f+'.jpg')) for f in payload['tiles']}
        if set(expected)!={'surf','beach','forest','meadow','cave','passage','falls','aurora'}:raise ValueError('Missing environment')
        for ident,digest in expected.items():
            if sha(base64.b64decode(payload['tiles'][ident],validate=True))!=digest:raise ValueError('Tile mismatch')
        evidence={'kit_sha256':KIT_SHA,'source_html_sha256':sha(raw),'tile_sha256':expected,
            'noise_sha256':sha(z.read('assets/fields.rgba')),
            'authored_source_sha256':{n:sha(z.read(n)) for n in ['src/core.js','src/falls.js','src/sea.js','src/woods.js','src/sky.js','src/settings.js','src/player.js','src/cues.json']}}
        docs=root/'docs/third-party/stillwater-paths'
        for name in ['OFL-Cormorant.txt','OFL-DM-Sans.txt']:
            docs.joinpath(name).write_text('\n'.join(line.rstrip() for line in z.read('assets/'+name).decode().splitlines())+'\n')
    text=raw.decode()
    text=replace(text,'<body>','<body class="host-pending">')
    text=replace(text,'</style>','\nhtml{height:100%;width:100%;overflow:hidden}\nbody{height:100vh;height:100dvh}\nbody.host-pending #scene,body.host-pending #veil,body.host-pending #ui,body.host-pending dialog{visibility:hidden!important;pointer-events:none!important}\n</style>')
    text=replace(text,'let cfg=loadMap(),mode=cfg.last','let cfg=defaults(),mode=cfg.last')
    text=replace(text,'let running=true,external=false','let running=false,external=false')
    start=text.index('  function save(){')
    end=text.index('  function note(text){',start)
    text=text[:start]+'  function save(){ /* Native private map is authoritative. */ }\n'+text[end:]
    # Mobile WebView backing budget is applied before its first shader frame.
    # Keep every authored shader/scene, quality only changes framebuffer size.
    text=replace(text,"const limit={eco:280000,normal:720000,high:1650000}[cfg.resolution];",
                 "const limit={eco:150000,normal:280000,high:420000}[cfg.resolution];")
    text=replace(text,"const scale=min(devicePixelRatio||1,Math.sqrt(limit/(w*h)),2400/max(w,h));",
                 "const scale=min(devicePixelRatio||1,1,Math.sqrt(limit/(w*h)),2400/max(w,h));")
    text=replace(text,"dirty=false;painted=true;paintKey=key;",
                 "dirty=false;if(!painted){gl.flush();painted=!gl.isContextLost()&&gl.getError()===gl.NO_ERROR;}paintKey=key;")
    text=replace(text,"  window.OCFPaths=Object.freeze({",
                 "  let hostStarted=false;\n  function startHost(){if(hostStarted)return true;hostStarted=true;size();draw();requestAnimationFrame(frame);return true;}\n  window.OCFPaths=Object.freeze({\n    startHost,")
    text=replace(text,"size();save();refresh();draw();requestAnimationFrame(frame);","size();save();refresh();")
    text=replace(text,"state:()=>({mode,slot,elapsed,meters,wind,yaw,pitch,external,running,",
                 "state:()=>({mode,slot,elapsed,meters,wind,yaw,pitch,external,running,painted,lost,")
    start=text.index("  $('save').onclick=()=>{")
    end=text.index("  $('play').onclick=",start)
    text=text[:start]+"  // Local file import/export is exclusively the Flutter SAF route.\n"+text[end:]
    # The WebView is only the renderer, never the document picker or controller.
    # Preserve actual canvas pan; no tap may reveal author standalone controls.
    text=replace(text,'if(!drag.moved)toggle();drag=null;','drag=null;')
    text=replace(text,"if(panel.open||e.altKey||e.metaKey||e.ctrlKey)return;","return; // Keyboard and transport are native owned.")
    text=replace(text,"window.dispatchEvent(new Event('ocfpathsready'));","window.dispatchEvent(new Event('ocfpathsready'));")
    text=replace(text,"  window.dispatchEvent(new Event('ocfpathsready'));\n})();",
                 "  window.dispatchEvent(new Event('ocfpathsready'));\n})();\n"+(root/'tools/paths/embedded.js').read_text())
    text=text.replace('fonts, including any derivative works, can be bundled, embedded, \n','fonts, including any derivative works, can be bundled, embedded,\n')
    out=root/'android/app/src/stillwater/assets/stillwater-paths/index.html'
    # Strip whitespace-only source lines; shader text and all geometry remain unchanged.
    text=re.sub(r'(?m)^[ \t]+$','',text)
    out.write_text(text)
    evidence['runtime_html_sha256']=sha(out.read_bytes())
    evidence['adapter_sha256']=sha((root/'tools/paths/embedded.js').read_bytes())
    (docs/'runtime-receipt.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('kit',type=Path);prepare(p.parse_args().kit)
