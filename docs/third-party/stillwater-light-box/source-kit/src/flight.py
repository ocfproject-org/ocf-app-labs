#!/usr/bin/env python3
"""Editable emissive flight counterpart to Cosmos. Run blender -b -P src/flight.py."""
import json
from math import cos, sin, pi, tau
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'models'
OUT.mkdir(exist_ok=True)
levels = json.loads((ROOT/'src'/'cues.json').read_text())['levels']
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.name='Flight'
s.world = bpy.data.worlds.new('Deep space')
s.world.color = (.001,.002,.009)
s.frame_start, s.frame_end = 0,672
s.render.fps = 24
s.render.resolution_x, s.render.resolution_y = 960,720
s.render.resolution_percentage=100
s.render.engine='CYCLES'
s.cycles.use_denoising=False
s.cycles.samples=32
s.cycles.transparent_max_bounces=14
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
bpy.context.preferences.filepaths.save_version=0

def rgb(value):
    return np.array([int(value[i:i+2],16)/255 for i in [1,3,5]])**2.2

def grid(width, height):
    return np.meshgrid(np.linspace(-1,1,width),np.linspace(-1,1,height))

def fractal(x,y,seed):
    # Procedural turbulence for the shared cloud sheet.
    rnd = np.random.default_rng(seed)
    result=0
    for octave in range(7):
        tab = np.pad(rnd.random((128,128)),((0,1),(0,1)),mode='wrap')
        u,v = (2**octave)*x,(2**octave)*y
        i,j = np.floor(u).astype(int),np.floor(v).astype(int)
        a,b = u-i,v-j
        a *= a*(3-2*a)
        b *= b*(3-2*b)
        i,j = i%128,j%128
        n = (1-a)*((1-b)*tab[i,j]+b*tab[i,j+1])+a*((1-b)*tab[i+1,j]+b*tab[i+1,j+1])
        result += (n-.5)*.61**octave
    return result

def image(name,colors,alpha):
    h,w = alpha.shape
    im = bpy.data.images.new(name,width=w,height=h,alpha=True)
    im.alpha_mode='STRAIGHT'
    raw = np.dstack((colors,alpha)).clip(0,1)
    im.pixels.foreach_set(raw.astype('float32').ravel())
    im.update()
    im.pack()
    return im

def material(name,colour=None,brightness=1,tex=None):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    tree=mat.node_tree
    bsdf=tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value=(0,0,0,1)
    bsdf.inputs['Roughness'].default_value=1
    bsdf.inputs['Specular IOR Level'].default_value=0.
    bsdf.inputs['Emission Strength'].default_value=brightness
    bsdf.inputs['Emission Color'].default_value=(*(colour if colour is not None else (1,1,1)),1)
    if tex is not None:
        mat.surface_render_method='BLENDED'
        inp=tree.nodes.new('ShaderNodeTexImage')
        inp.location=(-560,250)
        inp.image=tex
        tree.links.new(inp.outputs['Color'],bsdf.inputs['Emission Color'])
        tree.links.new(inp.outputs['Alpha'],bsdf.inputs['Alpha'])
    return mat

def mesh(name,verts,faces,mat,uv=None):
    geo=bpy.data.meshes.new(name)
    geo.from_pydata(verts,[],faces)
    geo.update()
    if uv:
        coords=geo.uv_layers.new(name='Surface')
        for loop in geo.loops:
            coords.data[loop.index].uv=uv[loop.vertex_index]
    obj=bpy.data.objects.new(name,geo)
    geo.materials.append(mat)
    s.collection.objects.link(obj)
    return obj

def panel(name,depth,radius,mat):
    obj=mesh(name,[(-radius,0,-radius),(radius,0,-radius),
                   (radius,0,radius),(-radius,0,radius)],
             [(0,1,2,3)],mat,[(0,0),(1,0),(1,1),(0,1)])
    obj.location.y=depth
    return obj

def cloud(hue,edge,seed):
    x,z=grid(336,336)
    r=np.hypot(x,z)
    a,b=fractal(x*3,z*3,seed),fractal(x*8,z*8,seed+17)
    fog=fractal(x*6+a*.74,z*6+b*.72,seed+4)
    arm=z-.28*x-.063*np.sin(12*x)-.107*a
    filaments=(.49+.62*fog+.36*a+.26*b).clip(.07,1.2)**2.2
    field=(.29+.8*np.exp(-abs(arm)*8)) * filaments
    tint=np.clip(.65+.55*a,0,1)[...,None]
    colour=(edge*(1-tint)+hue*tint)
    light=(.015+.40*field+1.16*np.exp(-r*9.5)+
           .85*np.exp(-np.abs(r-.123-.032*a-.013*b)*32)*filaments)
    nebula=light[...,None]*colour + (.002,.005,.012)
    # The transparent throat opens gradually when the camera approaches.
    dots=np.random.default_rng(seed+2411)
    for _ in range(2800):
        theta=dots.random()*tau
        radius=dots.random()**1.32*146
        i,j=int(168+radius*cos(theta)),int(168+radius*sin(theta))
        nebula[j,i] += (.042+.65*dots.random()**4)*(.3+.5*hue)
    op=np.clip((r-.007)/.054,0,1)
    return image('Cloud '+str(seed),nebula,op*op*(3-2*op))

def ribbon(hue,edge,seed):
    # Fading longitudinal bands overlap the actual nonplanar ring meshes.
    x,z=grid(192,48)
    t=x*pi
    fall=(.76+.23*np.cos(4*t+seed)+.11*np.cos(11*t-seed))
    core = np.exp(-abs(z)*18)
    alpha=(.82*core+.54*np.exp(-abs(z)*4)+.22*np.exp(-abs(z)*2))*(1-z*z)
    glow=hue*(.68+.19*np.cos(3*t)[...,None])+edge*.19+.46*core[...,None]
    return image('Silk '+str(seed),glow,alpha*fall)

def gate(name,idx,depth,mat):
    pts,polys,uv=[],[],[]
    # Four undulating strips with phase differences and true depth.
    for strand in range(4):
        n=116
        for j in range(n+1):
            a=tau*j/n
            bend=1+.113*sin(3*a+idx+.39*strand)+.049*sin(6*a-idx*.4+.45*strand)
            wave=.061*sin(2*a+.65*strand+idx)
            for side in (-1,1):
                r=1.24*bend*(1+strand*.057+wave+.185*side)
                pts.append((r*cos(a),.13*sin(4*a+strand)+.106*strand,r*sin(a)))
                uv.append((j/n,(side+1)/2))
            k=len(pts)-4
            if j:polys.append((k,k+1,k+3,k+2))
    obj=mesh(name,pts,polys,mat,uv)
    obj.location.y=depth
    for p in obj.data.polygons:
        p.use_smooth=True
    for frame,angle in [(0,-.4*idx),(672,2.35-.4*idx)]:
        obj.rotation_euler.y=angle
        obj.keyframe_insert(data_path='rotation_euler',index=1,frame=frame)
    return obj

for idx,(level,label,base,tone,_) in enumerate(levels):
    name=f'{level} {label}'
    hue,edge=rgb(base),rgb(tone)
    haze=material(name+' nebula',brightness=1.43,tex=cloud(hue,edge,10+idx))
    silk=material(name+' silk',brightness=2.8,tex=ribbon(hue,edge,idx))
    panel(name+' cloud',10*(idx+1)+.95,13,haze)
    ring=gate(name+' ribbons',idx,10*(idx+1)-.54,silk)
    ring['focus']=level
    ring['seconds']=4*idx
    s.timeline_markers.new('Focus '+name,frame=96*idx)

# Perspective dust is real geometry and remains independent of camera motion.
rng=np.random.default_rng(1234)
for group,(n,col,energy) in enumerate([(7300,(.7,.87,1),3.8),(1840,(1.,.82,.61),7)]):
    verts,faces=[],[]
    for _ in range(n):
        a=rng.random()*tau
        r=.12+rng.random()**1.26*4.86
        y=rng.uniform(0,81)
        x,z=r*cos(a),r*sin(a)
        d=(.0015+.0045*rng.random()**6)*min(1,.21+r*.86)
        k=len(verts)
        verts.extend([(x-d,y,z),(x,y,z-d),(x+d,y,z),(x,y,z+d)])
        faces.append((k,k+1,k+2,k+3))
    mesh('Stardust '+str(group),verts,faces,material('Starlight '+str(group),col,energy))

# A camera-facing beacon expands into white as the journey concludes.
x,z=grid(320,320)
r=np.hypot(x,z)
peak=(np.exp(-r*10.)+.91*np.exp(-r*44)+
      .49*np.exp(-abs(z)*205-abs(x)*3))*(1-np.minimum(1,r)**2)
sun=image('Beacon',np.ones_like(x)[...,None]*(.77,.906,1.),peak)
beacon=panel('Beacon',.68,.156,material('Radiance',brightness=6,tex=sun))

# Camera points along Blender +Y, converted to glTF -Z with a fixed horizon.
cam=bpy.data.objects.new('Ascent', bpy.data.cameras.new('Ascent'))
s.collection.objects.link(cam)
s.camera=cam
cam.rotation_euler=(pi/2,0,0)
cam.data.lens=23
cam.data.clip_start=.018
cam.data.clip_end=170
cam.location=(0,0,0)
beacon.parent=cam
beacon.location=(0,0,-.68)
beacon.rotation_euler=(-pi/2,0,0)
for f in range(0,673,12):
    t=f/96
    cam.location=(.082*sin(t*2.4),10*t,.064*sin(t*3))
    cam.keyframe_insert(data_path='location',frame=f)
    arrival=max(0,(f-600)/72)
    beacon.scale=(1+22*arrival**3,)*3
    beacon.keyframe_insert(data_path='scale',frame=f)
for item in s.objects:
    if item.animation_data:
        for curve in item.animation_data.action.fcurves:
            for frame in curve.keyframe_points:
                frame.interpolation='LINEAR'
s.frame_set(0)
bpy.context.view_layer.update()
for screen in bpy.data.screens:
    if screen.name=='Layout':
        for area in screen.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active
                view.region_3d.view_perspective='CAMERA'
                view.overlay.show_overlays=False
                view.shading.type='MATERIAL'
notes=bpy.data.texts.new('Start here')
notes.write("""Focus 15 to 21  /  Flight
An editable companion to the procedural viewer. The Ascent camera looks
along +Y in Blender and travels through seven rotating ribbon sculptures.
Each chapter is four seconds. For a movie render frames 0 to 671 at 24 fps.
Frame 672 marks the 28-second endpoint. F12 renders a still.
Use the embedded camera and play the Flight animation in a glTF viewer.
A dark environment and blended transparency are recommended.
""")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'flight.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(OUT/'flight.glb'),export_format='GLB',
    export_normals=False,export_materials='EXPORT',export_yup=True,export_cameras=True,
    export_animations=True,export_animation_mode='SCENE',export_anim_scene_split_object=False,export_extras=True,
    export_frame_range=True,export_frame_step=4,export_force_sampling=True)
