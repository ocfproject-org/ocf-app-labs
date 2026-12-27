#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Use Blender 4.3 in background mode to build reduced topology from Opal GLBs."""
import json
from pathlib import Path
import struct
import sys
import bpy
import numpy as np

source, output = map(Path,sys.argv[sys.argv.index('--')+1:])
output.mkdir(exist_ok=True,parents=True)
for pose in ('seated','standing','supine'):
    raw=(source/(pose+'.glb')).read_bytes()
    n=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+n])
    def buf(k):
        a=doc['accessors'][k]
        v=doc['bufferViews'][a['bufferView']]
        return np.frombuffer(raw,dtype={5123:'<u2',5126:'<f'}[a['componentType']],
            count=a['count']*(1 if a['type']=='SCALAR' else 3),
            offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3)
    for part, mesh in enumerate(doc['meshes']):
        p=mesh['primitives'][0]
        vertices,faces=buf(p['attributes']['POSITION']),buf(p['indices'])
        if part<3:
            data=bpy.data.meshes.new('Source')
            data.from_pydata(vertices.tolist(), [],faces.tolist())
            data.update()
            obj=bpy.data.objects.new('Source',data)
            bpy.context.collection.objects.link(obj)
            obj.select_set(True)
            bpy.context.view_layer.objects.active=obj
            d=obj.modifiers.new('Mobile',type='DECIMATE')
            d.ratio=.32 if part==0 else .25
            d.use_collapse_triangulate=True
            bpy.ops.object.modifier_apply(modifier=d.name)
            vertices=np.array([v.co[:] for v in obj.data.vertices],dtype='f')
            faces=np.array([p.vertices[:] for p in obj.data.polygons],dtype='<u2')
            bpy.data.objects.remove(obj,do_unlink=True)
        print(pose,part,len(vertices),len(faces))
        np.savez(output/f'{pose}-{part}.npz',v=vertices,f=faces)
