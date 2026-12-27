#!/usr/bin/env python3
"""Rebuild the celestial conversion chest, in metres, as an editable scene and GLB.

From the project folder, run blender -b -t 3 -P src/box.py
All lid nodes are closed at rest. The hinge in Blender is (0,1.01,1.16).
After glTF's axis conversion, rotate by -105 degrees around X at (0,1.16,-1.01).
"""
from collections import defaultdict
from math import atan2, cos, sin, pi, radians
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "models"
OUT.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
TAU = 2 * pi
MATERIALS = {
    # Base colours are in sRGB. The GLB stores linear factors.
    'shell': ('11515A', 0.14, 0.29),
    'inset': ('09333D', 0.09, 0.34),
    'gold': ('EDBB6D', 0.79, 0.27),
    'gem': ('34E2CE', 0.24, 0.17),
    'lining': ('12243A', 0.0, 0.92),
    'shadow': ('422C20', 0.45, 0.44),
}
mats = {}
for key, (hex_colour, metal, rough) in MATERIALS.items():
    mat = mats[key] = bpy.data.materials.new(key)
    colour = [int(hex_colour[j:j+2], 16) / 255 for j in (0, 2, 4)]
    rgba = [((v+.055)/1.055)**2.4 if v>.04045 else v/12.92 for v in colour] + [1.]
    mat.diffuse_color = rgba
    mat.metallic = metal
    mat.roughness = rough
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs['Base Color'].default_value = rgba
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = rough

# A local drawing plane makes inlay reusable on the lid, base, and walls.
X, Y, Z = [Vector(axis) for axis in ((1,0,0), (0,1,0), (0,0,1))]
def plane(origin=(0,0,0), right=X, up=Y):
    o, n = Vector(origin), right.cross(up)
    return lambda u, v, w: o + u*right + v*up + w*n

top = plane()
group = 'Body'
parts = defaultdict(lambda: ([], []))

def section(mat, rows, cap=False, join=False, ring=True):
    """Loft CCW loops, including top/bottom caps or closed moulding profiles."""
    verts, faces = parts[group, mat]
    start = len(verts)
    n = len(rows[0])
    for row in rows:
        assert len(row) == n
        verts.extend(row)
    for i in range(len(rows) - int(not join)):
        a = start+i*n
        b = start+(i+1)%len(rows)*n
        for j in range(n - int(not ring)):
            k = (j+1)%n
            faces.append((a+j,a+k,b+k,b+j))
    if cap:
        faces.extend([tuple(reversed(range(start,start+n))),
                      tuple(range(len(verts)-n,len(verts)))])

def rect(w,h,r,segments=5):
    """2D filleted rectangle, wound counterclockwise."""
    for j, (a,b) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for i in range(segments+1):
            t = pi/2 * (j+i/segments)
            yield a*(w/2-r) + r*cos(t), b*(h/2-r) + r*sin(t)

def bevel(mat, f, x,y,w,h,r,profile,segments=5,closed=False):
    section(mat, [[f(x+u,y+v,z) for u,v in rect(
        w-2*inset, h-2*inset, max(.003,r-inset), segments)]
        for z,inset in profile],cap=not closed,join=closed)

def tile(mat,f,x,y,w,h,r,z,d,b,segments=4):
    assert 0 < b < d/2
    cuts = [(z,b), (z+.293*b,.293*b), (z+b,0), (z+d-b,0),
            (z+d-.293*b,.293*b), (z+d,b)]
    bevel(mat,f,x,y,w,h,r,cuts,segments)

def rim(mat,f,x,y,w,h,r,z,d,b):
    bevel(mat,f,x,y,w,h,r,[(z,0),(z+d*.6,0),(z+d,.2*b),
           (z+d,.8*b),(z+d*.6,b),(z,b)],4,True)

def disk(mat,f,x,y,profile,n=32,yscale=1):
    section(mat, [[f(x+r*cos(TAU*i/n),y+yscale*r*sin(TAU*i/n),z)
        for i in range(n)] for z,r in profile],cap=True)

def jewel(f,x,y,z,r,scale=1):
    disk('gold', f,x,y,[(z,r),(z+r*.22,r),(z+r*.38,r*.87)],16,scale)
    disk('gem', f,x,y,[(z+r*.33,r*.77),(z+r*.45,r*.77),
         (z+r*.78,r*.49),(z+r*.91,r*.12)],12,scale)

def cord(mat,f,path,z,r,k=6,close=False):
    """Round extruded wire in a planar curve."""
    rows = []
    for i,(x,y) in enumerate(path):
        a = path[i-1] if close or i else path[0]
        b = path[(i+1)%len(path)] if close or i<len(path)-1 else path[-1]
        t = atan2(b[1]-a[1], b[0]-a[0])
        rows.append([f(x-r*sin(t)*cos(j*TAU/k), y+r*cos(t)*cos(j*TAU/k),
                       z+r*sin(j*TAU/k)) for j in range(k)])
    section(mat,rows,cap=not close,join=close)

def halo(f,x,y,z,r,t,n=48,yscale=1):
    cord('gold',f,[(x+r*cos(i*TAU/n),y+r*yscale*sin(i*TAU/n))
         for i in range(n)],z,t,close=True)

def kite(f,x,y,z,angle,size,halfwidth,back,rise,mat='gold'):
    # Raised ridge down the middle of a polished four-sided facet.
    verts, faces = parts[group,mat]
    j = len(verts)
    for a,b,d in ((size,0,0),(0,halfwidth,0),(-back,0,0),(0,-halfwidth,0),(0,0,rise)):
        verts.append(f(x+a*cos(angle)-b*sin(angle),y+a*sin(angle)+b*cos(angle),z+d))
    for i in range(4):
        faces.append((j+i,j+(i+1)%4,j+4))
    faces.append((j+3,j+2,j+1,j))

def star(f,x,y,z,r):
    for j in range(4):
        angle = j*pi/2
        kite(f,x+.19*r*cos(angle),y+.19*r*sin(angle),z,
             angle,r*(.81 if j%2 else .56),r*.19,.19*r,r*.17)

def sun(f,x,y,z,R):
    """Ring of chapter marks, layered compass petals and turquoise cabochon."""
    for j in range(32):
        a = TAU*j/32
        reach = (.99 if j%4==0 else .89 if j%2==0 else .81)
        width = (.029 if j%4==0 else .015)
        kite(f,x+R*.74*cos(a),y+R*.74*sin(a),z-.002,a,
             (reach-.74)*R,width*R,.056*R,.031*R)
    for radius,line in ((.68,.012),(.615,.007),(.31,.011)):
        halo(f,x,y,z+.001,R*radius,R*line,64)
    for j in range(16):
        a = TAU*j/16
        if j%2:
            disk('gold',f,x+R*.464*cos(a),y+R*.464*sin(a),
                 [(z-.003,R*.024),(z+R*.02,R*.021)],8)
        else:
            kite(f,x+.282*R*cos(a),y+.282*R*sin(a),z+.002,a,
                 (.403 if j%4==0 else .307)*R,.077*R,R*.16,.055*R)
    disk('shadow',f,x,y,[(z-.004,.249*R),(z+.065*R,.232*R)],40)
    halo(f,x,y,z+R*.067,R*.224,.016*R,40)
    jewel(f,x,y,z+.065*R,R*.167)

# Actual cavity, raised rolled lip, beveled plinth, and quilted velvet lining.
bevel('shell',top,0,0,3.145,1.945,.14,[
    (.132,.064),(.155,.022),(.19,0),(1.1,0),(1.136,.028),
    (1.138,.117),(1.10,.153),(.29,.153),(.237,.21)],8)
bevel('lining',top,0,0,2.86,1.66,.10,[
    (.248,.048),(.277,.013),(.30,.002),(1.111,.002),
    (1.116,.033),(1.08,.058),(.340,.058),(.303,.105)],6)
tile('lining',top,0,0,2.739,1.539,.102,.25,.069,.023)
rim('gold',top,0,0,3.2,2,.155,1.091,.069,.198)
rim('shadow',top,0,0,3.106,1.906,.115,1.141,.02,.074)
rim('gold',top,0,0,3.205,2.005,.157,.157,.069,.115)
rim('shadow',top,0,0,3.165,1.965,.131,.213,.023,.112)
rim('gold',top,0,0,3.153,1.953,.142,.260,.014,.085)
rim('gold',top,0,0,3.153,1.953,.142,1.047,.014,.085)
# Corner feet and sculpted corner protectors, wrapped around the corners.
for sx in (-1,1):
    for sy in (-1,1):
        x,y = sx*1.337,sy*.756
        disk('shadow',top,x,y,[(0,.106),(.022,.122),(.039,.121)],24)
        disk('gold',top,x,y,[(.019,.116),(.034,.127),(.053,.126),
             (.069,.092),(.101,.086),(.126,.144),(.161,.18),(.187,.176)],24)
        tile('gold',top,sx*1.43,sy*.83,.317,.317,.14,.14,.184,.036)
        tile('gold',top,sx*1.47,sy*.87,.231,.231,.099,.997,.129,.021)
        tile('gold',top,sx*1.477,sy*.877,.204,.204,.092,.288,.741,.014)
# Face frames. Front and back get corresponding wing inlays and rosettes.
for s in (-1,1):
    f = plane((0,s*.9725,.66),-s*X,Z)
    tile('inset',f,0,0,2.745,.75,.096,-.022,.044,.014)
    rim('gold',f,0,0,2.742,.744,.093,.013,.015,.018)
    rim('gold',f,0,0,2.634,.649,.056,.018,.009,.009)
    for t in (-1,1):
        for k in (-1,1):
            kite(f,t*1.235,k*.241,.020,pi/4*t*k,.081,.031,.081,.022)
        for k in range(-1,2):
            path = [(t*.28,k*.17),(t*.55,k*.17),(t*.66,k*.059),
                    (t*.84,k*.059),(t*.893,k*.006)]
            if k==0:
                path = [(t*.29,0),(t*.83,0)]
            cord('gold',f,path,.023,.007)
        star(f,t*.994,0,.021,.124)
        disk('gold',f,t*1.192,0,[(.018,.022),(.030,.021)],10)
    # A deep set front boss makes the jewel a thumb catch.
    disk('shadow',f,0,0,[(.018,.371),(.039,.368),(.056,.359)],64)
    disk('gold',f,0,0,[(.047,.358),(.068,.36),(.081,.344)],64)
    disk('inset',f,0,0,[(.078,.334),(.09,.327),(.094,.316)],64)
    halo(f,0,0,.094,.312,.007)
    sun(f,0,0,.094,.307)
# Pair of side bails on cabochon mounts.
for s in (-1,1):
    f = plane((s*1.5725,0,.66),s*Y,Z)
    tile('inset',f,0,0,1.524,.747,.091,-.022,.044,.014)
    rim('gold',f,0,0,1.521,.745,.090,.013,.015,.02)
    rim('gold',f,0,0,1.401,.628,.056,.018,.009,.009)
    for t in (-1,1):
        disk('gold',f,t*.39,.103,[(.019,.105),(.049,.101),(.076,.065),(.110,.062)],24)
        disk('shadow',f,t*.39,.103,[(.108,.078),(.127,.077)],20)
        jewel(f,t*.39,.103,.117,.063)
    bail = [(.39*cos(j*pi/28),.103-.301*sin(j*pi/28)) for j in range(29)]
    cord('gold',f,bail,.088,.031,10)
    star(f,0,.075,.021,.122)
# Back hinges with two immobile knuckles and a rotating central barrel.
for lid in (False,True):
    group = 'Lid' if lid else 'Body'
    for s in (-1,1):
        x = s*1.02
        f = plane((x,1.01,1.16),Y,Z)
        for a,b in ([(-.1,.1)] if lid else [(-.213,-.103),(.103,.213)]):
            disk('gold',f,0,0,[(a,.056),(a+.006,.064),(b-.006,.064),(b,.056)],20)
        h = plane((x,.975,1.16),-X,Z)
        tile('gold',h,0,.074 if lid else -.078,.345,.108,.025,-.025,.088,.008)

# Lid with floating panel, receding shoulders and matching fillets.
bevel('shell',top,0,0,3.183,1.983,.149,
       [(1.17,.028),(1.191,0),(1.315,0),(1.365,.021),
        (1.431,.092),(1.459,.148),(1.467,.2)],8)
rim('gold',top,0,0,3.2,2,.153,1.163,.048,.148)
rim('gold',top,0,0,3.19,1.99,.15,1.306,.017,.059)
rim('gold',top,0,0,2.982,1.782,.111,1.425,.035,.063)
for inside in (False, True):
    f = plane((0,0,1.17),X,-Y) if inside else plane((0,0,1.467))
    tile('inset',f,0,0,2.746,1.546,.118,-.019,.046,.016)
    rim('gold',f,0,0,2.738,1.538,.114,.019,.019,.023)
    rim('gold',f,0,0,2.632,1.432,.081,.022,.011,.009)
    sun(f,0,0,.026,.682)
    # Long orbital arc crossings frame a single central sun.
    for s in (-1,1):
        for sign in (-1,1):
            star(f,s*1.189,sign*.592,.026,.069)
            star(f,s*.582,sign*.465,.026,.049)
            arc = [(s*(.331+.689*i/24),sign*(.645-.645*(i/24)**1.6)) for i in range(25)]
            cord('gold',f,arc,.028,.005)
        star(f,s*.799,0,.026,.122)
        jewel(f,s*1.02,0,.022,.043)
        cord('gold',f,[(s*1.056,0),(s*1.25,0)],.028,.006)
        for k in (-1,1):
            for j in range(3):
                x = s*(1.049-.131*j)
                y = k*(.249+.123*j)
                disk('gold',f,x,y,[(.025,.015),(.038,.013)],10)
    if inside:
        rim('lining',f,0,0,3.051,1.851,.121,-.007,.012,.118)

objects = []
for (group,material), (verts,faces) in parts.items():
    name = group + '_' + material
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.validate(verbose=True)
    for face in mesh.polygons:
        face.use_smooth = True
    mesh.set_sharp_from_angle(angle=radians(36))
    obj = bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(mats[material])
    objects.append(obj)
    if group == 'Lid':
        obj['pivot_blender'] = [0.,1.01,1.16]
    obj.select_set(True)
scene['hinge_axis'] = 'X'
scene['hinge_degrees'] = -105.
scene['hinge_point'] = [0.,1.01,1.16]
bpy.context.view_layer.objects.active = objects[0]
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.export_scene.gltf(filepath=str(OUT/'box.glb'), export_format='GLB',
    export_texcoords=False, export_normals=True, export_yup=True,
    export_extras=True, export_animations=False, export_materials='EXPORT')
print("Triangles", sum(len(o.data.loop_triangles) for o in objects))
# Export only the identity-transform geometry for the runtime. In the editable
# project provide practical skin UVs, a timeline hinge, lights, and a camera.
for obj in objects:
    if not obj.name.endswith(('_shell', '_inset')):
        continue
    mesh = obj.data
    uv = mesh.uv_layers.new(name='Panel')
    for face in mesh.polygons:
        cx, cy, cz = face.center
        for li in face.loop_indices:
            x, y, z = mesh.vertices[mesh.loops[li].vertex_index].co
            if obj.name == 'Lid_inset':
                # On opening the inner lid, near (-Y) becomes up.
                u = x/2.746
                v = (y if cz > 1.33 else -y)/1.546
            elif obj.name == 'Body_inset':
                u = ((y if cx>0 else -y)/1.524 if abs(cx)>1.46
                     else (x if cy<0 else -x)/2.745)
                v = (z-.66)/.75
            else:
                n = face.normal
                if abs(n.z) >= max(abs(n.x),abs(n.y)):
                    u, v = x/3.2, y/2.
                else:
                    u = ((x if cy<0 else -x)/3.2 if abs(n.y) > abs(n.x)
                         else (y if cx>0 else -y)/2.)
                    v = (z-.63)/1.16 if obj.name == 'Body_shell' else (z-1.32)/.36
            uv.data[li].uv = (u+.5, v+.5)

for key in ('shell','inset'):
    tree = mats[key].node_tree
    img = tree.nodes.new("ShaderNodeTexImage")
    img.name = 'Custom skin'
    img.label = 'Optional skin  /  Color to Base Color'
    img.location = (-630,260)

# Place the hinge physically where the two knuckles meet. Editing a single
# rotation or scrubbing the timeline now operates all six lid meshes together.
def empty(name, location):
    item = bpy.data.objects.new(name,None)
    scene.collection.objects.link(item)
    item.location = location
    item.empty_display_size = .2
    return item

hinge = empty('Hinge', (0,1.01,1.16))
target = empty('Studio aim', (0,0,.7))
bpy.context.view_layer.update()
for obj in objects:
    obj.select_set(False)
    if obj.name.startswith('Lid'):
        obj.parent = hinge
        obj.matrix_parent_inverse = hinge.matrix_world.inverted()
scene.frame_start, scene.frame_end = 1, 240
scene.render.fps = 24
for frame,angle,label in [(1,0,'Closed'),(90,-105,'Open'),
                          (151,-105,'Lower lid'),(240,0,'Closed')]:
    hinge.rotation_euler.x = radians(angle)
    hinge.keyframe_insert(data_path='rotation_euler', index=0, frame=frame)
    target.location.z = .71 if angle == 0 else 1.38
    target.keyframe_insert(data_path='location', index=2, frame=frame)
    scene.timeline_markers.new(label,frame=frame)
scene.frame_set(1)
scene.world = bpy.data.worlds.new('Twilight')
scene.world.color = (.025,.045,.08)
scene.cycles.samples = 72
scene.cycles.use_denoising = False
scene.render.resolution_x = scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
for name,pos,size,energy,col in [
        ('Key',(-.5,-4,5),4,420,(1,.97,.87)),
        ('Rim',(4,3,6),3,680,(.73,.93,1)),
        ('Cool edge',(-4,.5,2),3,430,(.2,.58,1)),
        ('Warm edge',(6,-1,2),2,170,(1,.67,.3))]:
    light = bpy.data.lights.new(name=name,type='AREA')
    light.color = col
    light.size = size
    light.energy = energy
    source = bpy.data.objects.new(name,light)
    scene.collection.objects.link(source)
    source.location = pos
    source.rotation_euler = (Vector((0,0,1))-source.location).to_track_quat('-Z','Y').to_euler()
camera = bpy.data.objects.new('Studio',bpy.data.cameras.new('Studio'))
scene.collection.objects.link(camera)
scene.camera = camera
camera.location = (2.65,-6.25,4.34)
camera.data.lens = 50
aim = camera.constraints.new('TRACK_TO')
aim.track_axis = 'TRACK_NEGATIVE_Z'
aim.up_axis = 'UP_Y'
aim.target = target
hinge.select_set(True)
bpy.context.view_layer.objects.active = hinge
for screen in bpy.data.screens:
    if screen.name == 'Layout':
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.region_3d.view_perspective = 'CAMERA'
                space.shading.color_type = 'MATERIAL'
                space.shading.show_cavity = True
                space.overlay.show_overlays = False

notes = bpy.data.texts.new('Start here')
notes.write("""STILLWATER  /  ENERGY CONVERSION BOX

Play or scrub frames 1 to 240 to open and close the lid. Pause on frame
100 for an open still. The Hinge object rotates the entire lid on X.
Press F12 to render from the supplied camera.

The shell material controls the body. The inset material controls panels.
For a custom skin, select a panel and switch to Shading. In the Custom
skin image node, open your artwork. Connect Color to the Base Color input
of the Principled BSDF shader. The ready-made Panel UV repeats artwork on
opposing faces. The aspect ratio of the main panels differs between the
front and the lid. Duplicate the material if you want separate skins.

The GLB supplied for the app uses unanimated meshes with identity
transforms. The app supplies its own hinge, camera, and material controls.
The Python generator exports the runtime GLB before adding studio animation.
""")
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'box.blend'), compress=True)
