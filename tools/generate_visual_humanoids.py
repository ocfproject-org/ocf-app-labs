#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Original, non-gendered stylized humanoid meshes for private Visual Labs.

No asset downloads. Implicit ellipsoids and tapered limbs blend into one
continuous surface. Quantized vertices and smooth gradient normals are
embedded in Dart so ordinary variants can tree-shake the entire renderer.
Requires numpy only when regenerating; no runtime Python/ML dependency.
"""
import base64, pathlib, struct, zlib
import numpy as np

# Coordinates: x right, y front, z up in a body-local coordinate system.
def ell(p, c, r):
    q = p - np.array(c)
    r = np.array(r)
    k0 = np.linalg.norm(q/r, axis=-1)
    k1 = np.linalg.norm(q/(r*r), axis=-1)
    return np.where(k1 > 1e-7, k0*(k0-1)/np.maximum(k1, 1e-7), -min(r))

def limb(p, a, b, r0, r1, flatten=1):
    a,b = np.array(a), np.array(b)
    q=p-a; v=b-a
    t=np.clip(np.sum(q*v, axis=-1)/np.dot(v,v),0,1)
    vq=q-t[...,None]*v
    vq[...,1] /= flatten
    return np.linalg.norm(vq,axis=-1) - (r0+t*(r1-r0))

def smooth(a,b,k=.045):
    h=np.maximum(k-np.abs(a-b),0)/k
    return np.minimum(a,b)-h*h*k*.25

def shape(p, pose):
    # Torso from connected pelvis, waist, ribcage, collar region and neck.
    seated = pose == 'seated'
    parts = [
        ell(p,(0,0,-.43 if seated else -.34),(.205,.145,.185)),
        ell(p,(0,-.005,-.12),(.195,.132,.265)),
        ell(p,(0,.007,.19),(.233,.146,.305)),
        ell(p,(0,-.015,.438),(.267,.119,.115)),
        ell(p,(0,-.013,.508),(.166,.105,.105)),
        limb(p,(0,0,.46),(0,0,.67),.093,.087,.97),
        ell(p,(0,.018,.799),(.136,.126,.160)),
        ell(p,(0,.040,.723),(.111,.099,.101)), # jaw
        ell(p,(0,.139,.801),(.032,.040,.051)), # subtle nose
    ]
    for s in (-1,1):
        # Subtle brow, ears and cheek contours make a real stylized face.
        parts += [ell(p,(s*.060,.111,.829),(.047,.029,.021)),
                  ell(p,(s*.057,.105,.762),(.052,.036,.045)),
                  ell(p,(s*.129,.018,.791),(.021,.035,.049)),
                  ell(p,(s*.244,-.014,.405),(.098,.105,.115))]
        shoulder=(s*.244,-.010,.394)
        if pose == 'seated':
            elbow=(s*.362,.015,.016); wrist=(s*.425,.26,-.479)
            hand=(s*.459,.304,-.527)
            hip=(s*.131,0,-.452); knee=(s*.493,.263,-.673)
            ankle=(-s*.072,.426+(.043 if s>0 else -.025),-.753); foot=(-s*.176,.46+(.043 if s>0 else -.025),-.747)
        else:
            elbow=(s*.328,.009,.038); wrist=(s*.357,.032,-.285)
            hand=(s*.363,.046,-.356)
            hip=(s*.119,0,-.37); knee=(s*.131,.027,-.731)
            ankle=(s*.141,-.018,-1.062); foot=(s*.141,.068,-1.082)
        parts += [
            limb(p,shoulder,elbow,.090,.060,.91),
            limb(p,elbow,wrist,.064,.039,.89),
            ell(p,hand,(.045,.029,.067) if pose != 'seated' else (.071,.051,.028)),
            ell(p,(hand[0]-s*.026,hand[1]+.024,hand[2]+.014),(.023,.026,.041)),
            limb(p,hip,knee,.125 if seated else .112,.079,.92),
            limb(p,knee,ankle,.078,.043,.89),
            ell(p,foot,(.059,.111,.045) if pose != 'seated' else (.089,.059,.044)),
        ]
    d=parts[0]
    for part in parts[1:]:
        d=smooth(d,part,.036)
    return d

# consistent 6-tetra subdivision, with a shared global segment cache
CORNERS=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]])
TETS=((0,5,1,6),(0,1,2,6),(0,2,3,6),(0,3,7,6),(0,7,4,6),(0,4,5,6))

def mesh(pose):
    spacing=.033
    axes=[np.arange(lo,hi+spacing,spacing) for lo,hi in [(-.7,.7),(-.22,.61),(-1.17,1.02)]]
    grid=np.stack(np.meshgrid(*axes,indexing='ij'),axis=-1)
    field=shape(grid,pose)
    signs=np.stack([(field[i:field.shape[0]-1+i,j:field.shape[1]-1+j,k:field.shape[2]-1+k]<0) for i,j,k in CORNERS])
    cubes=np.argwhere(signs.any(axis=0)&~signs.all(axis=0))
    verts=[];faces=[];edge_cache={}
    for cube in cubes:
        xyz=cube+CORNERS; d=np.array([field[tuple(v)] for v in xyz]); ps=np.array([grid[tuple(v)] for v in xyz])
        def edge(a,b):
            ids=tuple(sorted((tuple(xyz[a]),tuple(xyz[b]))))
            if ids not in edge_cache:
                edge_cache[ids]=len(verts)
                verts.append(ps[a]+(ps[b]-ps[a])*d[a]/(d[a]-d[b]))
            return edge_cache[ids]
        for tet in TETS:
            neg=[v for v in tet if d[v]<0]; pos=[v for v in tet if d[v]>=0]
            if not neg or not pos: continue
            if len(neg)==1: faces.append([edge(neg[0],v) for v in pos])
            elif len(pos)==1: faces.append([edge(pos[0],v) for v in neg])
            else:
                a,b,c,e = edge(neg[0],pos[0]),edge(neg[0],pos[1]),edge(neg[1],pos[0]),edge(neg[1],pos[1])
                faces += [[a,b,c],[b,e,c]]
    v=np.array(verts); f=np.array(faces)
    diff=.001
    normal=np.stack([(shape(v+np.eye(3)[i]*diff,pose)-shape(v-np.eye(3)[i]*diff,pose))/(2*diff) for i in range(3)],axis=-1)
    normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-8)
    # Ensure winding outward according to the smooth implicit gradient.
    a,b,c=(v[f[:,i]] for i in range(3))
    n=normal[f].mean(axis=1)
    flip=np.sum(np.cross(b-a,c-a)*n,axis=1)<0
    f[flip]=f[flip][:,[0,2,1]]
    # Quantized contiguous indices; deterministic little-endian.
    assert len(v)<65536
    payload=struct.pack('<II',len(v),len(f))+np.rint(v*16000).astype('<i2').tobytes()+np.rint(normal*127).astype('i1').tobytes()+f.astype('<u2').tobytes()
    print(pose,len(v),len(f),len(payload))
    return base64.b64encode(zlib.compress(payload,9)).decode()

out=pathlib.Path(__file__).resolve().parents[1]/'lib/visual_humanoid_mesh_data.dart'
rows=['// SPDX-License-Identifier: Apache-2.0','// Generated by tools/generate_visual_humanoids.py. Original procedural geometry.','// Do not edit generated data by hand.','']
# Supine uses the same full standing mesh rotated in 3D, not a flat bitmap.
for pose in ('standing','seated'):
    data=mesh(pose)
    rows += [f'const {pose}HumanoidMesh =', *["    '"+data[i:i+100]+"'" for i in range(0,len(data),100)], ';','']
out.write_text('\n'.join(rows))
