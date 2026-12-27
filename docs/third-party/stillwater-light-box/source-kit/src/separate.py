#!/usr/bin/env python3
"""Make each symbol a self-contained glTF, centered on its X/Z footprint at Y=0."""
import copy
import json
import struct
from pathlib import Path

def chunk(kind, data):
    pad = b' ' if kind == b'JSON' else b'\0'
    data += pad * (-len(data) % 4)
    return struct.pack('<I4s',len(data),kind) + data

def split(src, target):
    target.mkdir(exist_ok=True, parents=True)
    raw=src.read_bytes()
    size=struct.unpack_from('<I',raw,12)[0]
    source=json.loads(raw[20:20+size])
    buf=raw[28+size:]
    for node in source['nodes']:
        name=node['name']
        mesh=copy.deepcopy(source['meshes'][node['mesh']])
        access=[source['accessors'][part['attributes']['POSITION']] for part in mesh['primitives']]
        low=[min(v['min'][i] for v in access) for i in range(3)]
        high=[max(v['max'][i] for v in access) for i in range(3)]
        pivot=[(low[0]+high[0])/2,low[1],(low[2]+high[2])/2]
        model={'asset':source['asset'],'nodes':[{'mesh':0,'name':name}], 'scene':0,
               'scenes':[{'nodes':[0]}], 'meshes':[mesh], 'accessors':[],
               'materials':[], 'bufferViews':[]}
        payload=bytearray()
        def attr(index, is_pos=False):
            a=copy.deepcopy(source['accessors'][index])
            v=copy.deepcopy(source['bufferViews'][a['bufferView']])
            start=v.get('byteOffset',0)
            data=bytearray(buf[start:start+v['byteLength']])
            if is_pos:
                assert a['componentType']==5126 and 'byteStride' not in v
                for k in range(a['count']):
                    off=a.get('byteOffset',0)+k*12
                    xyz=struct.unpack_from('<fff',data,off)
                    struct.pack_into('<fff',data,off,*(x-p for x,p in zip(xyz,pivot)))
                for key in ['min','max']:
                    a[key]=[x-p for x,p in zip(a[key],pivot)]
            payload.extend(bytes(-len(payload)%4))
            v['byteOffset']=len(payload)
            payload.extend(data)
            a['bufferView']=len(model['bufferViews'])
            model['bufferViews'].append(v)
            model['accessors'].append(a)
            return len(model['accessors'])-1
        for part in mesh['primitives']:
            mat=source['materials'][part['material']]
            if mat not in model['materials']:
                model['materials'].append(mat)
            part['material']=model['materials'].index(mat)
            part['indices']=attr(part['indices'])
            for key,index in part['attributes'].items():
                part['attributes'][key]=attr(index,key=='POSITION')
        model['buffers']=[{'byteLength':len(payload)}]
        content=chunk(b'JSON',json.dumps(model,separators=(',',':')).encode()) + chunk(b'BIN\0',bytes(payload))
        (target/(name+'.glb')).write_bytes(struct.pack('<4sII',b'glTF',2,len(content)+12)+content)

if __name__=='__main__':
    split(Path('models/tokens.glb'),Path('models/symbols'))
