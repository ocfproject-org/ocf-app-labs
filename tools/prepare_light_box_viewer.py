#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Pin the supplied Stillwater viewer and adapt only its Android host boundary."""
import argparse, base64, hashlib, json, re
from pathlib import Path
from zipfile import ZipFile
ZIP_SHA='6a9f773517931ed2f646de9c913b94bd993c5a37730b1779efd552ec59c7c32a'
ROOT=Path(__file__).resolve().parents[1]
PREFIX='Stillwater-Scenes/'
def sha(b):return hashlib.sha256(b).hexdigest()
def replace(text,old,new):
    if text.count(old)!=1:raise ValueError('Expected exactly one source match: '+old[:80])
    return text.replace(old,new)
def prepare(kit,root=ROOT):
    if sha(kit.read_bytes())!=ZIP_SHA:raise ValueError('Unexpected user-supplied ZIP')
    with ZipFile(kit) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or z.testzip() is not None:raise ValueError('Invalid archive')
        original=z.read(PREFIX+'OCF-Light-and-Box.html')
        manifest={name:digest for digest,name in (line.split(maxsplit=1) for line in z.read(PREFIX+'SHA256SUMS.txt').decode().splitlines())}
        for name,digest in manifest.items():
            if sha(z.read(PREFIX+name))!=digest:raise ValueError('Manifest mismatch: '+name)
        source_models={name:sha(z.read(PREFIX+'models/'+name+'.glb')) for name in ['box','tokens']}
        original_payload=re.search(rb'const data=(\{.*?\}), guide=',original,re.S)
        if not original_payload:raise ValueError('Missing exact embedded payload')
        payload=json.loads(original_payload.group(1))
        for name,digest in source_models.items():
            if sha(base64.b64decode(payload[name],validate=True))!=digest:raise ValueError('Model mismatch')
        license_dir=root/'docs/third-party/stillwater-light-box'
        for name in ['OFL-Cormorant.txt','OFL-DM-Sans.txt']:
            # Keep the license text/copyright verbatim; normalize only trailing
            # whitespace and line endings for the Git source.
            license_dir.joinpath(name).write_text('\n'.join(line.rstrip() for line in z.read(PREFIX+'assets/'+name).decode().splitlines())+'\n')
        receipt={'kit_sha256':ZIP_SHA,'source_html_sha256':sha(original),'source_models':source_models,
                 'fields_sha256':sha(base64.b64decode(payload['noise'],validate=True)),
                 'symbol_models':{}}
        receipt['symbol_models']={name[len(PREFIX):]:sha(z.read(name)) for name in names if name.startswith(PREFIX+'models/symbols/') and name.endswith('.glb')}
    text=original.decode()
    text=replace(text,'<body>','<body class="host-pending">')
    locales={language:{} for language in ('en','es','pt','fr','zh')}
    for line in (root/'tools/light-box/locales.tsv').read_text().splitlines():
        if not line or line.startswith('#'):continue
        key,*values=line.split('|')
        if len(values)!=len(locales) or key in locales['en'] or not all(values):raise ValueError('Invalid locale row '+key)
        for locale,value in zip(locales,values):locales[locale][key]=value
    localization='const localeCatalog='+json.dumps(locales,separators=(',',':'),ensure_ascii=False)+';\n'+(root/'tools/light-box/locale.js').read_text()
    text=replace(text,"<script>'use strict';","<script>'use strict';\n"+localization)

    text=replace(text,'</style>','\n'+(root/'tools/light-box/embedded.css').read_text()+'</style>')
    text=replace(text,'<button id="save">Save design</button><button id="load">Load design</button>',
                 '<button id="save">Save private design</button><button id="load">Restore private design</button></div><div class="row"><button id="exportDesign">Export design…</button><button id="importDesignFile">Import design…</button>')
    text=replace(text,'if(playing){\n    u+=delta/durations[mode];','if(playing&&!document.body.classList.contains("embedded")){\n    u+=delta/durations[mode];')
    text=replace(text,'function becomeManual(){\n  play(false);','function becomeManual(){\n  if(document.body.classList.contains("embedded"))manualRevision++;\n  play(false);')
    text=replace(text,'b.onclick=()=>seek(i/7);','b.onclick=()=>{if(document.body.classList.contains("embedded")){manualRevision++;play(false);}seek(i/7);};')
    # Embedded fullscreen is native-owned; ignore keyboard shortcuts that would start a second clock.
    text=replace(text,"if($('settings').open||['INPUT','SELECT','BUTTON'].includes(e.target.tagName))return;",
                 "if(document.body.classList.contains('embedded')||$('settings').open||['INPUT','SELECT','BUTTON'].includes(e.target.tagName))return;")
    # Keep private choices out of browser downloads entirely.
    text=replace(text,"a.href=URL.createObjectURL(new Blob([JSON.stringify(design())],{type:'application/json'}));",
                 "if(document.body.classList.contains('embedded'))return;\n  a.href=URL.createObjectURL(new Blob([JSON.stringify(design())],{type:'application/json'}));")
    # Add adapter to the original inline script before its single closing tag.
    marker="  setMode('trip');requestAnimationFrame(step);\n  if(location.hash==='#expectations'||location.pathname.endsWith('/OCF-Expectations.html')){\n    window.OCFVisual.box(['expectations'],.38);\n  }\n}\n"
    text=replace(text,marker,'}\n'+(root/'tools/light-box/embedded.js').read_text()+'\n')
    # Bound the Android backing buffer before *any* authored frame, including
    # its initial pre-host setup. Keep the shader/geometry/scene exact.
    text=replace(text,"const thumbCache=new Map(), durations={trip:300,box:90}, repeats={trip:false,box:false};",
                 "const thumbCache=new Map(), durations={trip:300,box:90}, repeats={trip:false,box:false};\nlet paintedFrame=false;")
    text=replace(text,"const scale=min(devicePixelRatio||1,2,Math.sqrt((mode==='trip'?1370000:1900000)/max(1,r.width*r.height)));",
                 "const scale=min(devicePixelRatio||1,1,Math.sqrt((mode==='trip'?280000:420000)/max(1,r.width*r.height)));")
    text=replace(text,"if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;gl.viewport(0,0,w,h);}",
                 "if(canvas.width!==w||canvas.height!==h){paintedFrame=false;canvas.width=w;canvas.height=h;gl.viewport(0,0,w,h);}")
    text=replace(text,"transport();dirty=false;","transport();dirty=false;\n  if(!paintedFrame&&canvas.width>1&&canvas.height>1&&!gl.isContextLost()){gl.flush();paintedFrame=gl.getError()===gl.NO_ERROR;}")
    # Stable dynamic strings. English keys preserve the upstream English text.
    changes={
       "const state=playing?'Pause':u>=1?'Replay':'Play';":"const state=playing?tr('pause'):u>=1?tr('replay'):tr('play');",
       "p<1?'Open the lid':segment<items.length?items[segment].label:":"p<1?tr('open_the_lid'):segment<items.length?itemLabel(items[segment]):",
       "openness>.01?'Close the lid':'Leave it here';":"openness>.01?tr('close_the_lid'):tr('leave_here');",
       "manualLid?'Choose what to set aside':'Leave it here';":"manualLid?tr('choose_aside'):tr('leave_here');",
       "caption=item.label;":"caption=itemLabel(item);",
       "caption=manualLid?'Opening':'Closing';":"caption=manualLid?tr('opening'):tr('closing');",
       "captions('which','Focus '+n);captions('tone',title);captions('prompt',word);":"captions('which',tr('focus')+' '+n);captions('tone',tr('color_'+n));captions('prompt',tr('cue_'+n));",
       "? 'Close lid':'Open lid'":"?tr('close_lid'):tr('open_lid')",
       "?'Close lid':'Open lid'":"?tr('close_lid'):tr('open_lid')",
       "document.createTextNode(item.label));b.title=item.label":"symbolName(itemLabel(item)));b.title=itemLabel(item)",
       "new Option('New object',-1)":"new Option(tr('new_object'),-1)",
       "new Option(it.label,i)":"new Option(itemLabel(it),i)",
       "$('label').value=it?.label||'';":"$('label').value=itemLabel(it);labelEdited=false;",
       "i<0?'Add object':'Save symbol'":"i<0?tr('add_object'):tr('save_symbol')",
       "i>=baseItems.length?'Remove':'Reset'":"i>=baseItems.length?tr('remove'):tr('reset')",
       "const label=$('label').value.trim()||cur?.label||'Personal '+(catalog.length-baseItems.length+1);":
           "const label=cur&&!labelEdited?cur.label:($('label').value.trim()||cur?.label||tr('personal_number')+' '+(catalog.length-baseItems.length+1));",
       "const item={id,label,color:$('recolor').checked?$('tint').value:null};":
           "const item={id,label,color:$('recolor').checked?$('tint').value:null,...(id!=='personal'&&(labelEdited||cur?.customLabel)?{customLabel:true}:{})};",
       "const next={id:it.id,label:it.label,color:it.color};":
           "const next={id:it.id,label:it.label,color:it.color,...(it.customLabel===true?{customLabel:true}:{})};",
    }
    # The upstream source uses the compact exact ternary without whitespace.
    del changes["? 'Close lid':'Open lid'"]
    for old,new in changes.items():text=replace(text,old,new)
    # Keep the artwork, slot indices and the original click handlers intact.
    # Selection gets a second, always-readable key beside the live canvas.
    text=replace(text,'<div id="tag" class="boxOnly">',
                 '<div id="chosenSymbols" class="boxOnly" role="group" hidden></div>\n'
                 '    <div id="tag" class="boxOnly">')
    text=replace(text,'b.append(image,document.createTextNode(spec.names[0]));',
                 'b.append(image,symbolName(spec.names[0]));')
    text=replace(text,"[...$('gallery').children].forEach((b,i)=>mark(b,chosen.includes(catalog[i])));",
                 'syncSymbolNames();')
    text=replace(text,'shapePictures();resize();render(performance.now());',
                 'shapePictures();fillChosenPictures();resize();render(performance.now());')
    text=replace(text,"captions('boxCaption',state.caption);",
                 "captions('boxCaption',state.caption);syncPlayingSymbol(state.items);")
    text=replace(text,"if(id==='custom')showObject();",
                 "if(id==='custom')showObject();\n  revealSelectedSymbol();")
    for sentence,key in [
       ('The tray holds 13 symbols. Tap one to remove it.','tray_full'),
       ('Remove a personal object to add another.','max_objects'),
       ('Symbol saved. Tap it to use it in the box.','symbol_saved'),
       ('Symbol list updated.','symbols_updated'),('Design loaded.','design_loaded'),
       ('Graphics paused. Reload the viewer to restart.','graphics_paused')]:
        text=replace(text,"notify('"+sentence+"')","notify(tr('"+key+"'))")
    # Mirror programmatic updates into in-document Android-safe controls.
    text=replace(text,"$('surface').options[3].disabled=!paint.image;$('surface').value=paint.grain;",
                 "$('surface').options[3].disabled=!paint.image;$('surface').value=paint.grain;\n  if(document.body.classList.contains('embedded')){syncEmbeddedChoice('surface');['shell','metal','inside'].forEach(syncHex);}")
    text=replace(text,"$('object').value=index;editor();",
                 "$('object').value=index;editor();if(document.body.classList.contains('embedded'))syncEmbeddedChoice('object');")
    text=replace(text,"$('tint').value=it?.color||'#3eafbf';",
                 "$('tint').value=it?.color||'#3eafbf';if(document.body.classList.contains('embedded'))syncHex('tint');")
    # Author's prior design title/glyph fields preserved; re-encoding remains local.
    text=replace(text,"title:'Saved design'},art?.picture);","title:typeof p.title==='string'&&p.title.length<=64?p.title:'Saved design'},art?.picture);")
    out=root/'android/app/src/stillwater/assets/stillwater-light-box/index.html'
    # Two font license paragraphs have trailing spaces in the supplied HTML.
    text=text.replace('fonts, including any derivative works, can be bundled, embedded, \n','fonts, including any derivative works, can be bundled, embedded,\n')
    out.write_text(text)
    receipt['runtime_html_sha256']=sha(out.read_bytes())
    receipt['embedded_js_sha256']=sha((root/'tools/light-box/embedded.js').read_bytes())
    receipt['embedded_css_sha256']=sha((root/'tools/light-box/embedded.css').read_bytes())
    receipt['locale_sha256']=sha((root/'tools/light-box/locales.tsv').read_bytes())
    receipt['locale_adapter_sha256']=sha((root/'tools/light-box/locale.js').read_bytes())
    (license_dir/'runtime-receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('kit',type=Path);args=p.parse_args();prepare(args.kit)
