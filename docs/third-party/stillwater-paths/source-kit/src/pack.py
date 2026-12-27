#!/usr/bin/env python3
"""Build the offline player with its meshes, shaders, fonts and scalar fields inline."""
import base64
import json
from pathlib import Path

def encode(name):
    return base64.b64encode(Path(name).read_bytes()).decode('ascii')

payload={}
payload['noise'] = encode('assets/fields.rgba')
payload['tiles'] = {p.stem:encode(p) for p in sorted(Path('assets').glob('*.jpg'))}
html = Path('src/index.html').read_text().replace('/*STYLES*/',Path('src/style.css').read_text())
for font in ['DMSans_400Regular','CormorantGaramond_700Bold']:
    html = html.replace('@'+font+'@',encode('assets/'+font+'.ttf'))
parts = ['core','falls','sea','woods','sky','settings','player']
js = '\n'.join(Path(f'src/{n}.js').read_text() for n in parts)
html = html.replace('/*SCRIPTS*/',js)
html = html.replace('/*DATA*/',json.dumps(payload, separators=(',',':')))
html = html.replace('/*GUIDE*/',Path('src/cues.json').read_text())
for name in ['DM-Sans','Cormorant']:
    html = html.replace('</body>','<script type="text/plain">'+Path('assets/OFL-'+name+'.txt').read_text()+'</script></body>')
Path('OCF-Paths.html').write_text(html)
