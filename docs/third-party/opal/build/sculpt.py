#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Sculpt the original Stillwater kit in its anatomical axes and preserve the topology."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import numpy as np

ORIGINAL = {
    "seated": "481a539197b425c1abc8622dcddba81e212c19d834aa276663ad636340c55bec",
    "standing": "b87d74df3cbef07f51afb8e98c72b5a017af4e9ad6e9821e1b00bc911a2a3f85",
    "supine": "ce4d5234ee7372870003340a31dd8023dcc5c4a8ae7997e24f1252615508c365",
}

def bell(x):
    return np.exp(-x*x)

def ramp(lo,hi,x):
    t=np.clip((x-lo)/(hi-lo),0.,1.)
    return t*t*(3.-2.*t)

def morph(vertices, pose):
    """Millimetres relative to the local left, crown and anterior axes."""
    x,y,z = vertices.T*1000
    u=np.abs(x)
    h=y-1500.
    face=ramp(12,72,z)
    cheeks=bell((u-39)/25)*bell((h-108)/26)
    eyelid=h-133.-.010*(u-29)**2-.045*(u-29)
    seam=h-76.-.004*x*x-.46*bell((u-6)/4.3)
    lips=np.exp(-(x/22.)**4)
    # Rounder temples and cheeks, softened jaw and ears.
    width=1+.099*bell((h-146)/95)+.054*bell((h-70)/38)
    width-=.06*bell((h-128)/31)*bell((z+1)/23)
    depth=2.4*cheeks+2.4*bell((u-29)/22)*bell((h-137)/11)
    depth-=4.*bell(x/12)*bell((h-106)/12)
    depth+=1.9*bell(x/18)*bell((h-55)/11)
    depth+=1.85*lips*bell((seam+4)/4)+1.7*lips*bell((seam-2.7)/3.2)
    # A fuller high-collared upper body and more rounded seated folds.
    width+=.066*bell((y-1338)/127)*ramp(175,132,h)
    width+=.041*bell((y-1150)/132)*bell(u/168)
    depth+=8*bell((y-1309)/95)*bell((u-61)/74)
    depth+=3*bell((y-1192)/161)*bell(u/100)
    if pose=='seated':
        lap=ramp(65,211,z)*ramp(1042,953,y)
        y=y+19*lap*bell((y-961)/61)+9*lap*bell((y-914)/108)
        width+=.035*lap*bell((u-314)/104)
        z=z+11*lap*bell((u-277)/152)
    else:
        width+=.051*bell((y-740)/145)*bell((u-161)/120)
    y=y+face*(2.1*bell((u-21)/9)*bell(seam/8)-1.35*bell(x/12)*bell(seam/9))
    v=np.c_[x*width,y,z+depth*face]/1000
    # Linear vertex colors carry through to external glTF viewers.
    if pose=='seated':
        palm=ramp(280,325,u)*ramp(1045,996,y)*ramp(970,1018,y)*ramp(378,311,z)
    else:
        palm=ramp(286,318,u)*ramp(867,821,y)
    mask=np.maximum(ramp(1508,1515,y),palm)
    cloth=np.array([.039,.046,.182])*(.85+.20*bell((y-1370)/130)+.12*bell((y-920)/95))[:,None]
    pearl=np.tile([.249,.299,.635],(len(x),1))
    pearl+=(.028*cheeks*face)[:,None]*[1.,.16,.4]
    brow=h-151+.012*(u-30)**2
    shadow=.52*bell(brow/3.4)*bell((u-30)/17)+.67*bell(eyelid/2.2)*bell((u-30)/17)
    shadow+=.74*bell((h-98)/2.4)*bell((u-9)/4)+.68*lips*bell(seam/2.35)
    pearl*=(1-face*shadow)[:,None]
    pearl*=1-(face*lips*bell(seam/7))[:,None]*[.14,.43,.28]
    tint=cloth*(1-mask[:,None])+pearl*mask[:,None]
    band=.63*bell((y-1508)/4)+.37*bell((y-1500)/2)
    tint+=band[:,None]*[.055,.084,.198]
    return v,np.clip(tint,.001,1.)

def normals(vertices, triangles):
    a,b,c=vertices[triangles].transpose(1,0,2)
    face=np.cross(b-a,c-a)
    norm=np.zeros_like(vertices)
    for ids in triangles.T:
        np.add.at(norm,ids,face)
    return norm/np.maximum(np.linalg.norm(norm,axis=1)[:,None],1.e-12)

def sculpt(source,out,pose):
    raw=(source/(pose+'.glb')).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==ORIGINAL[pose]
    ln=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+ln])
    binary=bytearray(raw[28+ln:])
    frame=doc['nodes'][0]['extras']
    shift=np.array(frame['originBody'])
    axes=np.array([frame[k] for k in ('leftBody','upBody','frontBody')])
    doc['asset']['generator']='OCF Stillwater • Opal 1'
    def view(i):
        a=doc['accessors'][i]
        b=doc['bufferViews'][a['bufferView']]
        return np.frombuffer(binary,dtype='<f4' if a['type']=='VEC3' else '<u2',
                             count=a['count']*(3 if a['type']=='VEC3' else 1),
                             offset=b['byteOffset']).reshape(-1,3)
    def put(i,values):
        target=view(i)
        target[:]=values
        assert np.isfinite(target).all()
        a=doc['accessors'][i]
        a['min'],a['max']=target.min(0).tolist(),target.max(0).tolist()
    for mesh in doc['meshes']:
        p=mesh['primitives'][0]
        attr=p['attributes']
        v=view(attr['POSITION']).astype(float)
        local=(v-shift)@axes.T
        shaped,colors=morph(local,pose)
        new=shaped@axes+shift
        put(attr['POSITION'],new)
        f=view(p['indices'])
        assert f.max()<len(v)
        material=doc['materials'][p['material']]
        mat=material['pbrMetallicRoughness']
        if 'COLOR_0' in attr:
            old=view(attr['NORMAL']).copy()
            n=normals(new,f)
            assert np.mean(np.sum(n*old,axis=1))>.95
            put(attr['NORMAL'],n)
            put(attr['COLOR_0'],colors)
            material['name']='Indigo satin and blue opal'
            mesh['name']=material['name']
            mat.update(metallicFactor=.26,roughnessFactor=.37)
        else:
            # Inverse-transpose for the small raised inlays and eyelids.
            jac=np.stack([(morph(local+axis*.00001,pose)[0]-shaped)/.00001 for axis in np.eye(3)],axis=2)
            n=view(attr['NORMAL'])@axes.T
            normal=np.linalg.solve(jac.transpose(0,2,1),n[:,:,None])[:,:,0]@axes
            put(attr['NORMAL'],normal/np.linalg.norm(normal,axis=1)[:,None])
            mat['baseColorFactor']={'Champagne':[.055,.070,.243,1],
                'Glacier':[.075,.115,.275,1],'Eyelids':[.009,.012,.044,1]}[mesh['name']]
            mat.update(metallicFactor=.24,roughnessFactor=.46)
    js=json.dumps(doc,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
    js+=b' '*(-len(js)%4)
    dest=out/(pose+'.glb')
    dest.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(binary),len(js),b'JSON')+
                     js+struct.pack('<I4s',len(binary),b'BIN\0')+binary)
    return hashlib.sha256(dest.read_bytes()).hexdigest()

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('source',type=Path)
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    for pose in ORIGINAL:
        print(pose,sculpt(args.source,args.out,pose))
    (args.out/'anchors.json').write_bytes((args.source/'anchors.json').read_bytes())
