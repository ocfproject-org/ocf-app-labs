#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Bake the fixed-view lights and compact mesh for Flutter's explicit Detailed 3D option."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import struct
import textwrap
import zlib

import numpy as np
from scipy.spatial import cKDTree


def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3-2*t)


def dot(normals,direction):
    return (normals@direction)/np.linalg.norm(direction)


def illuminate(normals,color,trim,pose):
    """Stillwater Opal broad key, soft velvet, amber and glacier edges."""
    x,y,z=normals.T
    pitch=.09 if pose=='seated' else .018
    if pose=='supine':
        n=np.c_[-z,x,y]
    else:
        n=np.c_[x,z*np.cos(pitch)-y*np.sin(pitch),y*np.cos(pitch)+z*np.sin(pitch)]
    sun=np.maximum(0,dot(n,[-.61,.74,.67]))
    sky=np.maximum(0,dot(n,[.78,.56,.3]))
    pearl=smooth(.075,.195,color[:,0])
    a=np.sqrt(color)
    rgb=a*(.49+.56*sun+.29*sky+.11*n[:,1])[:,None]
    def reflection(v,power,coeff,weight=1):
        intensity=(np.maximum(0,dot(n,v))**power)*weight
        return intensity[:,None]*coeff
    rgb+=reflection([-.38,.65,.74],11,[.13,.113,.228])
    rgb+=reflection([.44,.28,.86],24,[.13,.16,.185])
    rgb+=reflection([-.24,.44,.88],42,[.31,.27,.21],.24+.76*pearl)
    rgb+=reflection([-.73,.66,.06],8,[.865,.527,.202])
    rgb+=reflection([.90,.49,.02],6,[.117,.54,.88])
    fres=np.clip(1.-n[:,2],0,1)**2.45
    rgb+=(fres*(.80+.28*n[:,1]))[:,None]*([.286,.348,.602]+np.maximum(0,-n[:,0])[:,None]*[.28,.18,.03])
    if trim:
        rgb=.11*rgb+.89*(a*.87+[.026,.043,.08])
    mask=smooth(.016,.037,color[:,0]+.06*int(trim))[:,None]
    return np.rint(np.clip((1.-mask)*.72*a+rgb*mask,0,1)*255).astype('u1')


def prepare(source,topology,pose):
    raw=(source/(pose+'.glb')).read_bytes()
    n=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+n])
    axes=np.array([doc['nodes'][0]['extras'][k] for k in ('leftBody','frontBody','upBody')])
    points=json.loads((source/'anchors.json').read_text())['poses'][pose]['points']
    center=np.array(points['rebal-center']['position'])
    def store(local):
        # The shared Flutter supine decoder expects pre-posed coordinates.
        if pose=='supine':
            return local[...,[0,2,1]]*[1,-1,1]
        return local
    def buf(k):
        a=doc['accessors'][k]
        v=doc['bufferViews'][a['bufferView']]
        assert a['componentType']==5126 and a['type']=='VEC3'
        return np.frombuffer(raw,dtype='<f',count=a['count']*3,
            offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3)
    colors,positions,triangles=[],[],[]
    start=0
    for part, mesh in enumerate(doc['meshes']):
        data=np.load(topology/f'{pose}-{part}.npz')
        v,f=data['v'],data['f']
        p=mesh['primitives'][0]
        attrs=p['attributes']
        # Reproject the author's smoothed normal and color onto the reduced mesh.
        distance,index=cKDTree(buf(attrs['POSITION'])).query(v,k=4)
        weight=(.00000001+distance**2)**-1
        weight/=weight.sum(1)[:,None]
        def transfer(attr):
            return np.einsum('ij,ijk->ik',weight,buf(attrs[attr])[index])
        normals=transfer('NORMAL')@axes.T
        normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1.e-10)
        if 'COLOR_0' in attrs:
            tint=transfer('COLOR_0')
        else:
            tint=np.tile(doc['materials'][p['material']]['pbrMetallicRoughness']['baseColorFactor'][:3],(len(v),1))
        colors.append(illuminate(normals,tint,part in (1,2),pose))
        local=(v-center)@axes.T
        if part==3:
            local[:,1]+=.001
        positions.append(store(local))
        # The conversion to Flutter's right/front/up axes reverses winding.
        triangles.append(f[:,[0,2,1]].astype('i4')+start)
        start+=len(v)
    rgb,vertices,f=map(np.vstack,(colors,positions,triangles))
    assert len(vertices)<=20000 and len(f)<=50000 and 0<=f.min() and f.max()<len(vertices)
    assert np.isfinite(vertices).all() and np.abs(vertices).max()<2
    payload=struct.pack('<II',len(vertices),len(f))+np.rint(vertices*16000).astype('<i2').tobytes()+rgb.tobytes()+f.astype('<u2').tobytes()
    packed=zlib.compress(payload,9)
    data=base64.b64encode(packed).decode()
    prop='supineWorld' if pose=='supine' else pose
    def point(v):
        return 'EnergyPoint('+', '.join(f'{x:.7f}' for x in v)+')'
    def anchor(name,display=False):
        val=points[name]
        xyz=val.get('display',val['position']) if display else val['position']
        return point(store((np.array(xyz)-center)@axes.T))
    centers=['chakra-'+s for s in ('root','sacral','solar-plexus','heart','throat','third-eye','crown')]
    args=f'  {pose}Mesh: _{pose},\n'
    args+=f'  {prop}Feet: '+anchor('rebal-return')+',\n'
    for kind,dy in [('Anchors',True),('InnerSeeds',False)]:
        args+=f'  {prop}{kind}: [\n'+''.join('    '+anchor(key,dy)+',\n' for key in centers)+'  ],\n'
    args+=f'  {prop}BodyMap: {{\n'+''.join(f"    '{key[5:]}': "+anchor(key)+',\n' for key in points if key.startswith('body-'))+'  },\n'
    for bound,v in [('LowerBound',vertices.min(0)),('UpperBound',vertices.max(0))]:
        field=prop+bound if pose!='standing' else bound[:1].lower()+bound[1:]
        args+=f'  {field}: '+point(v)+',\n'
    comment=f"// {len(vertices)} vertices, {len(f)} triangles. GLB SHA-256 {hashlib.sha256(raw).hexdigest()}.\n"
    shape=comment+f'const _{pose} =\n'+'\n'.join("    '"+s+"'" for s in textwrap.wrap(data,112))+';\n'
    print(pose,len(vertices),len(f),len(packed),hashlib.sha256(packed).hexdigest())
    return args,shape


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('source',type=Path)
    cli.add_argument('topology',type=Path)
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    results=[prepare(args.source,args.topology,p) for p in ('seated','standing','supine')]
    args.out.write_text("""// SPDX-License-Identifier: Apache-2.0
// Generated from the original OCF Opal GLBs. Fixed-view vertex lighting
// replaces normals in this compact format. Vertices remain fully 3D.
import 'visual_energy_model.dart';

const opalEnergyHumanoid = EnergyHumanoidModel(
  id: 'ocf-opal-mobile-v1',
"""+''.join(s[0] for s in results)+');\n\n'+'\n'.join(s[1] for s in results))

