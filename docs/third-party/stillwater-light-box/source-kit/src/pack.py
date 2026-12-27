#!/usr/bin/env python3
"""Build the offline player with its meshes, shaders, fonts and scalar fields inline."""
import base64
import json
from pathlib import Path

def encode(name):
    return base64.b64encode(Path(name).read_bytes()).decode('ascii')

payload = {n:encode('models/'+n+'.glb') for n in ['box','tokens'] if Path('models/'+n+'.glb').exists()}
payload['noise'] = encode('assets/fields.rgba')
html = Path('src/index.html').read_text().replace('/*STYLES*/',Path('src/style.css').read_text())
for font in ['DMSans_400Regular','CormorantGaramond_700Bold']:
    html = html.replace('@'+font+'@',encode('assets/'+font+'.ttf'))
parts = ['core','cosmos','chest','player']
js = '\n'.join(Path(f'src/{n}.js').read_text() for n in parts)
html = html.replace('/*SCRIPTS*/',js)
html = html.replace('/*DATA*/',json.dumps(payload, separators=(',',':')))
html = html.replace('/*GUIDE*/',Path('src/cues.json').read_text())
for name in ['DM-Sans','Cormorant']:
    html = html.replace('</body>','<script type="text/plain">'+Path('assets/OFL-'+name+'.txt').read_text()+'</script></body>')
Path('OCF-Light-and-Box.html').write_text(html)
