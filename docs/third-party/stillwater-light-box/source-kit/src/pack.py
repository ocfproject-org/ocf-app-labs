#!/usr/bin/env python3
"""Build the offline player with its meshes, shaders, fonts and scalar fields inline."""
import base64
import json
import re
from pathlib import Path

def encode(name):
    return base64.b64encode(Path(name).read_bytes()).decode('ascii')

payload = {n:encode('models/'+n+'.glb') for n in ['box','tokens'] if Path('models/'+n+'.glb').exists()}
payload['noise'] = encode('assets/fields.rgba')
html = Path('src/index.html').read_text().replace('/*STYLES*/',Path('src/style.css').read_text())
for font in ['DMSans_400Regular','CormorantGaramond_700Bold']:
    html = html.replace('@'+font+'@',encode('assets/'+font+'.ttf'))
parts = ['core','cosmos','chest','objects','object-editor','player']
js = '\n'.join(Path(f'src/{n}.js').read_text() for n in parts)
html = html.replace('/*SCRIPTS*/',js)
html = html.replace('/*DATA*/',json.dumps(payload, separators=(',',':')))
guide = json.loads(Path('src/cues.json').read_text())
guide['objects'] = objects = json.loads(Path('src/templates.json').read_text())
ids = set()
def translations(names):
    assert len(names)==5 and all(isinstance(s,str) and 0<len(s.encode('utf-16-le'))<=64 and not re.search(r'[\x00-\x1f]',s) for s in names)
for spec in objects['shapes']:
    translations(spec['names'])
    key=spec['id']
    assert re.fullmatch(r'[a-z][a-z0-9_-]{0,31}',key) and key not in ids
    ids.add(key)
    assert re.fullmatch(r'#[0-9a-fA-F]{6}',spec['color'])
    x,y,w,h=spec['label']
    assert 0<w<=1-2*abs(x) and 0<h<=1-2*abs(y)
    assert spec['body'] in ('rect','oval','coin','polygon')
    assert (spec['body']=='coin')==(key=='coin')
    if key!='coin':
        assert 0<spec['depth']<=1
        assert all(0<spec.get(dim,1)<=1 for dim in ('width','height'))
    if spec['body']=='rect':
        assert 0<spec['round']<min(spec.get('width',1),spec.get('height',1))/2
    if spec['body']=='polygon':
        path=spec['outline']
        assert 3<=len(path)<=512
        assert all(abs(x)<=.5 and abs(y)<=.5 for x,y in path)
        assert all(a*d>b*c for (a,b),(c,d) in zip(path,path[1:]+path[:1])),key
assert {'coin','card'}<=ids
for key,*names in objects['suggestions']:
    assert key in ids
    translations(names)
html = html.replace('/*GUIDE*/',json.dumps(guide,ensure_ascii=False).replace('<',r'\u003c'))
for name in ['DM-Sans','Cormorant']:
    html = html.replace('</body>','<script type="text/plain">'+Path('assets/OFL-'+name+'.txt').read_text()+'</script></body>')
Path('OCF-Light-and-Box.html').write_text(html)
