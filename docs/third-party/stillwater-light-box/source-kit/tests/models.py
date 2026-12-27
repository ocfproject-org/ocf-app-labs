#!/usr/bin/env python3
"""Check the static model contract, bounded geometry, GLB chunks and flight timing."""
import json
import struct
from pathlib import Path

import numpy as np

guide=json.loads(Path('src/cues.json').read_text())

def validate(path):
    raw=path.read_bytes()
    assert struct.unpack('<4sII',raw[:12])==(b'glTF',2,len(raw))
    size,kind=struct.unpack('<I4s',raw[12:20])
    assert kind==b'JSON'
    d=json.loads(raw[20:20+size])
    bl,kind=struct.unpack('<I4s',raw[20+size:28+size])
    buf=raw[28+size:]
    assert bl==len(buf) and kind==b'BIN\0' and 0<=bl-d['buffers'][0]['byteLength']<=3
    for v in d['bufferViews']:
        assert v['byteLength']+v.get('byteOffset',0)<=len(buf)
    assert all('uri' not in o for o in d['buffers']+d.get('images',[]))
    def access(i):
        a=d['accessors'][i]
        v=d['bufferViews'][a['bufferView']]
        assert 'byteStride' not in v
        n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        dtype={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        off=v.get('byteOffset',0)+a.get('byteOffset',0)
        x=np.frombuffer(buf,dtype=dtype,count=a['count']*n,offset=off).reshape((-1,n))
        assert np.isfinite(x).all()
        assert x.nbytes+a.get('byteOffset',0)<=v['byteLength']
        return x
    names={o['name'] for o in d['nodes']}
    count=0
    coords=[]
    for mesh in d['meshes']:
        for part in mesh['primitives']:
            assert part.get('mode',4)==4
            xyz=access(part['attributes']['POSITION'])
            ix=access(part['indices']).ravel()
            assert ix.size%3==0 and ix.max()<len(xyz)
            count+=ix.size//3
            assert part['material']<len(d['materials'])
            if path.stem!='flight':
                normals=access(part['attributes']['NORMAL'])
                assert len(normals)==len(xyz)
                assert np.isclose(np.linalg.norm(normals,axis=1),1.,atol=.002).all()
            coords.append(xyz)
    xyz=np.concatenate(coords)
    if path.stem=='flight':
        anim=d['animations'][0]
        assert any('camera' in n for n in d['nodes'])
        for channel in anim['channels']:
            sampler=anim['samplers'][channel['sampler']]
            times=access(sampler['input']).ravel()
            assert np.all(np.diff(times)>0) and np.isclose(times[0],0) and np.isclose(times[-1],28)
            assert len(access(sampler['output']))==len(times)
        for number,name,*_ in guide['levels']:
            assert any(s.startswith(f'{number} {name}') for s in names)
    elif path.stem=='box':
        assert all(n.startswith(('Body_','Lid_')) for n in names) and len(names)==12
        assert {m['name'] for m in d['materials']}=={'shell','inset','lining','gold','shadow','gem'}
    elif path.stem=='tokens':
        assert names==set(guide['symbols'])
    else:
        assert names=={path.stem}
        if path.stem=='expectations':
            assert count<8000
            mats={m['name']:m for m in d['materials']}
            assert mats['Oracle glass']['alphaMode']=='BLEND'
            assert 0<mats['Oracle glass']['pbrMetallicRoughness']['baseColorFactor'][3]<.5
            assert max(mats['Question light']['emissiveFactor'])>=.95
            assert max(mats['Starlight']['emissiveFactor'])>=.95
        assert abs(xyz.min(axis=0)[1])<.00001
        assert (abs((xyz.min(axis=0)+xyz.max(axis=0))[[0,2]])<.00001).all()
    print(path, count, 'triangles')
    return count

for main in ('box','flight','tokens'):
    validate(Path('models',main+'.glb'))
total=sum(validate(Path('models/symbols',s+'.glb')) for s in guide['symbols'])
assert total==validate(Path('models/tokens.glb'))
print('Validated three main GLBs and thirteen individual assets.')

