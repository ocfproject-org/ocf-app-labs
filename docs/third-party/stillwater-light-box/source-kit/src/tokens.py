#!/usr/bin/env python3
"""Build the thirteen original miniatures in Blender 4.3+.

Run from the project root with
    blender --background --factory-startup --python-exit-code 1 --python src/tokens.py

Dimensions in this file are presentation units. A host should fit each
miniature by its own bounds. All vertices are baked in Blender world space.
The positive glTF Z axis faces the front of the icons.
"""
from math import cos, pi, sin, tau
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'models'
OUT.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.context.preferences.filepaths.save_version = 0


def material(label, rgb, metal=0.14, roughness=0.27):
    """Set sRGB swatches in linear space for the glTF factors."""
    col = [int(rgb[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgba = tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
                 for x in col) + (1.0, )
    mat = bpy.data.materials.new(label)
    mat.use_nodes = True
    mat.diffuse_color = rgba
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = rgba
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = roughness
    return mat


gold = material('Champagne gold', 'FFD48B', 0.67)
bronze = material('Honey gold', 'D28A30', 0.54)
white = material('Pearl enamel', 'F5F5FF')
ink = material('Ink', '16203F')
blue = material('Lapis', '3653A8')
cyan = material('Ice', '9AEAFF')
teal = material('Lagoon', '22BDBA')
red = material('Coral', 'FF595E')
pink = material('Rose', 'FF93B3')
lilac = material('Wisteria', 'B29AFA')
leather = material('Cognac', 'A44A32', 0.04, 0.37)
amber = material('Saffron', 'FFAE38')
ruby = material('Ruby', 'CD204B')

# Build each object's disconnected pieces in one mesh so picking by ID is simple.
objects = []
vertices = []
faces = []
materials = []
attributes = []
transform = Matrix.Identity(4)


def face(indices, mat, smooth=True):
    if mat not in materials:
        materials.append(mat)
    faces.append(indices)
    attributes.append((materials.index(mat), smooth))


def vertex(xyz):
    vertices.append(transform @ Vector(xyz))
    return len(vertices) - 1


def finish(name):
    global transform
    low = Vector([min(v[i] for v in vertices) for i in range(3)])
    high = Vector([max(v[i] for v in vertices) for i in range(3)])
    offset = Vector((2.45 * (len(objects) % 4 - 1.5), 0,
                     2.35 * (1 - len(objects) // 4))) - (low + high) / 2
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([p + offset for p in vertices], [], faces)
    for mat in materials:
        mesh.materials.append(mat)
    for p, (m, smooth) in zip(mesh.polygons, attributes):
        p.material_index = m
        p.use_smooth = smooth
    assert not mesh.validate(), name
    mesh.update()
    edit = bmesh.new()
    edit.from_mesh(mesh)
    bmesh.ops.triangulate(edit, faces=edit.faces[:])
    bmesh.ops.recalc_face_normals(edit, faces=edit.faces[:])
    assert all(e.is_manifold for e in edit.edges), name
    edit.to_mesh(mesh)
    edit.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    objects.append(obj)
    print(name, len(mesh.polygons), 'triangles, size', tuple(round(n, 2) for n in high - low))
    for a in [vertices, faces, materials, attributes]:
        a.clear()
    transform = Matrix.Identity(4)


def polar(n):
    return [tau * i / n for i in range(n)]


def connect(a, b, mat, smooth=True):
    for j in range(len(a)):
        face([a[j-1], a[j], b[j], b[j-1]], mat, smooth)


def lathe(center, profile, mat, n=32, wave=0):
    """Stack rings defined by (height, x radius, optional y radius)."""
    x, y, z = center
    first = last = None
    for k, (h, r, *ry) in enumerate(profile):
        row = [vertex((x + r * cos(a), y + (ry[0] if ry else r) * sin(a),
                       z + h + wave * cos(6*a) * max(0, 1-k/4))) for a in polar(n)]
        if k:
            connect(last, row, mat)
        else:
            first = row
        last = row
    face(first[::-1], mat, False)
    face(last, mat, False)


def ball(pos, radius, mat, n=16, rings=9):
    rx, ry, rz = (radius, ) * 3 if isinstance(radius, (int, float)) else radius
    profile = [(rz*sin(a), rx*cos(a), ry*cos(a))
               for a in [(i / rings - 0.5) * 3.02 for i in range(rings+1)]]
    lathe(pos, profile, mat, n)


def disc(pos, r, depth, mat, n=28, edge=0.022):
    half = depth / 2
    f = min(half * 0.85, r / 3, edge)
    lathe(pos, [(-half, r-f), (-half+f, r), (half-f, r), (half, r-f)], mat, n)


def prism(outline, y, depth, mat, bevel=0.035, segments=3):
    """Bevel an XZ silhouette and retain flat shading on its broad faces."""
    edit = bmesh.new()
    front = [edit.verts.new((x, y-depth/2, z)) for x, z in outline]
    back = [edit.verts.new((x, y+depth/2, z)) for x, z in outline]
    edit.faces.new(front)
    edit.faces.new(back[::-1])
    for i in range(len(front)):
        edit.faces.new([front[i], front[i-1], back[i-1], back[i]])
    bmesh.ops.recalc_face_normals(edit, faces=edit.faces[:])
    bmesh.ops.bevel(edit, geom=edit.edges[:] + edit.verts[:], offset=bevel,
                    segments=segments, profile=0.5, affect='EDGES', clamp_overlap=True)
    bmesh.ops.triangulate(edit, faces=edit.faces[:])
    edit.normal_update()
    ids = {p:vertex(p.co) for p in edit.verts}
    for f in edit.faces:
        face([ids[p] for p in f.verts], mat, max(map(abs, f.normal)) < 0.999)
    edit.free()


def box(center, dims, mat, bevel=0.04):
    x, y, z = center
    w, d, h = dims
    prism([(x + i*w/2, z+j*h/2) for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]],
          y, d, mat, bevel)


def tube(path, radius, mat, sides=10, loop=False, caps=True):
    pts = [Vector(p) for p in path]
    rows = []
    for k, p in enumerate(pts):
        t = (pts[(k+1) % len(pts) if loop else min(k+1, len(pts)-1)] -
             pts[k-1 if loop else max(k-1, 0)]).normalized()
        axis = Vector((0, 1, 0)) if abs(t.y) < 0.999 else Vector((1, 0, 0))
        u = t.cross(axis).normalized()
        v = t.cross(u)
        rows.append([vertex(p + radius * (u*cos(a) + v*sin(a))) for a in polar(sides)])
    for i in range(0 if loop else 1, len(rows)):
        connect(rows[i-1], rows[i], mat)
    if not loop:
        face(rows[0][::-1], mat, False)
        face(rows[-1], mat, False)
        if caps:
            for end in [pts[0], pts[-1]]:
                ball(end, radius, mat, 12, 6)


def ring(center, r, width, mat, horizontal=False, n=36):
    x, y, z = center
    if horizontal:
        rows = [[vertex((x + cos(a)*(r+width*cos(t)), y + sin(a)*(r+width*cos(t)),
                         z + width*sin(t))) for t in polar(8)] for a in polar(n)]
        for i, row in enumerate(rows):
            connect(rows[i-1], row, mat)
        return
    tube([(x + r*cos(a), y, z+r*sin(a)) for a in polar(n)], width, mat, 8, loop=True)


def bezier(seq, y, radius, mat):
    path = []
    for i in range(0, len(seq)-1, 3):
        p, q, r, s = [Vector(v) for v in seq[i:i+4]]
        for j in range(12):
            t = j/12
            x, z = (1-t)**3*p + 3*t*(1-t)**2*q + 3*t*t*(1-t)*r + t**3*s
            path.append((x, y, z))
    tube(path + [(seq[-1][0], y, seq[-1][1])], radius, mat, 14)


def glint(x, y, z, r, mat):
    prism([(x + sin(a)*r*(0.33 if i%2 else 1), z + cos(a)*r*(0.4 if i%2 else 1.24))
           for i, a in enumerate(polar(8))], y, r*0.45, mat, r*0.065, 2)


# Thought cloud with a descending line of bubbles.
ball((-0.49, 0, 0.1), (0.45, 0.38, 0.4), white, 22, 14)
ball((0.5, 0, 0.14), (0.45, 0.38, 0.44), white, 22, 14)
ball((0, 0.03, 0.33), (0.57, 0.47, 0.56), white, 24, 16)
ball((0, -0.02, 0.01), (0.67, 0.39, 0.34), white, 20, 12)
for i in range(3):
    ball((-0.24-i*0.22, 0, -0.42-i*0.208), 0.155-i*0.039, [cyan, teal, gold][i])
glint(0.81, -0.18, 0.73, 0.15, gold)
finish('thought')

# Curved question mark with a metallic core at the dot.
curve = [(-0.45, 0.44), (-0.41, 1.04), (0.49, 1.04), (0.45, 0.38),
         (0.43, 0.06), (0, 0.1), (0, -0.29)]
bezier(curve, 0, 0.15, lilac)
ball((0, 0, -0.78), 0.19, gold, 24, 14)
ring((0, 0, -0.27), 0.155, 0.026, gold, True)
finish('concern')

# Phone with a raised, bright notification.
transform = Matrix.Rotation(-0.16, 4, 'Y')
box((0, 0, 0), (1.09, 0.245, 1.92), gold, 0.119)
box((0, -0.073, 0), (1.02, 0.177, 1.85), ink, 0.087)
box((0, -0.142, 0), (0.917, 0.093, 1.55), blue, 0.046)
box((0, -0.167, 0.84), (0.36, 0.032, 0.046), blue, 0.014)
box((0, -0.171, -0.866), (0.32, 0.032, 0.04), white, 0.013)
for i in range(2):
    box((-0.02-i*0.09, -0.209, -0.25-i*0.2), (0.69-i*0.17, 0.055, 0.093), cyan, 0.027)
box((0.23, -0.235, 0.42), (1.07, 0.28, 0.61), red, 0.139)
prism([(-0.16, 0.17), (0.13, 0.17), (-0.16, -0.04)], -0.225, 0.2, red, 0.02)
for i in range(3):
    ball((-0.024+0.249*i, -0.39, 0.42), 0.073, white)
finish('distraction')

# Lightning bolt.
bolt = [(0.02, 1), (0.65, 1), (0.14, 0.18), (0.7, 0.18), (-0.37, -1.02),
        (-0.145, -0.13), (-0.66, -0.13)]
prism(bolt, 0, 0.34, bronze, 0.048)
prism([(x*0.89, z*0.88+0.045) for x, z in bolt], -0.14, 0.155, amber, 0.028)
glint(-0.54, -0.02, 0.65, 0.17, gold)
glint(0.52, -0.03, -0.59, 0.145, gold)
finish('pain')

# Small human bust on a gilded plinth.
disc((0, 0, -0.87), 0.64, 0.135, gold)
disc((0, 0, -0.76), 0.55, 0.12, ink)
lathe((0, 0, 0), [(-0.72, 0.54, 0.3), (-0.65, 0.68, 0.35), (-0.56, 0.77, 0.37), (-0.43, 0.78, 0.36),
    (-0.31, 0.72, 0.335), (-0.24, 0.59, 0.295), (-0.14, 0.3, 0.23), (-0.08, 0.24, 0.21),
    (0.02, 0.216, 0.204), (0.215, 0.22, 0.21)], teal)
lathe((0, 0, 0), [(0.03, 0.093, 0.16), (0.068, 0.177, 0.233), (0.15, 0.264, 0.288), (0.3, 0.342, 0.36),
    (0.52, 0.39, 0.365), (0.68, 0.373, 0.348), (0.806, 0.296, 0.288), (0.897, 0.17, 0.16), (0.93, 0.052, 0.06)], cyan)
for side in [-1, 1]:
    ball((0.35*side, 0.01, 0.393), (0.065, 0.09, 0.123), cyan)
glint(0, -0.373, -0.44, 0.178, gold)
finish('physical')

# A short stack with a minted front coin. The face bears a raised dollar.
for k in range(5):
    x = -0.285+0.045*sin(1.32*k)
    z = -0.565 + k*0.254
    disc((x, 0.16, z), 0.673, 0.246, bronze)
    for s in (-1, 1):
        disc((x, 0.16, z+0.093*s), 0.68, 0.058, gold, 28, 0.013)
transform = (Matrix.Translation((0.432, -0.735, -0.014)) @ Matrix.Rotation(0.101, 4, 'Z')
             @ Matrix.Rotation(-0.17, 4, 'X'))
transform = transform @ Matrix.Rotation(pi/2, 4, 'X')
disc((0, 0, 0), 0.72, 0.189, gold, 36)
disc((0, 0, 0.099), 0.619, 0.035, bronze)
transform = transform @ Matrix.Rotation(-pi/2, 4, 'X')
ring((0, -0.107, 0), 0.637, 0.038, gold)
bezier([(0.2, 0.24), (0.025, 0.41), (-0.227, 0.30), (-0.217, 0.16),
        (-0.215, -0.015), (0.207, 0.03), (0.217, -0.155),
        (0.225, -0.307), (-0.002, -0.421), (-0.206, -0.24)], -0.154, 0.067, gold)
tube([(0, -0.134, -0.425), (0, -0.134, 0.425)], 0.043, gold)
finish('money')

# Leather briefcase with handle, two buckle straps and a keyhole.
box((0, 0.01, -0.149), (1.95, 0.6, 1.265), leather, 0.14)
box((0, -0.201, 0.169), (1.956, 0.324, 0.666), leather, 0.127)
box((0, -0.341, -0.111), (1.916, 0.058, 0.059), bronze, 0.024)
for s in [-1, 1]:
    x = 0.59*s
    box((x, -0.287, -0.42), (0.182, 0.114, 0.657), ink, 0.048)
    box((x, -0.337, 0.168), (0.182, 0.105, 0.699), ink, 0.046)
    box((x, -0.402, -0.135), (0.238, 0.087, 0.276), gold, 0.04)
    box((x, -0.453, -0.128), (0.133, 0.035, 0.136), bronze, 0.016)
    ball((x, -0.458, -0.128), 0.058, gold, 12, 6)
    box((0.299*s, 0, 0.513), (0.17, 0.241, 0.171), gold, 0.06)
bezier([(-0.30, 0.542), (-0.30, 0.835), (-0.268, 0.83), (0, 0.83),
        (0.268, 0.83), (0.30, 0.835), (0.30, 0.542)], 0, 0.085, ink)
box((0, -0.388, -0.10), (0.311, 0.123, 0.36), gold, 0.058)
ball((0, -0.451, -0.062), (0.053, 0.018, 0.055), ink)
box((0, -0.452, -0.124), (0.04, 0.019, 0.089), ink, 0.009)
finish('work')

# A trefoil casting, lined with a finer strand of gold.
def trefoil(t):
    return Vector((0.296*(sin(t)+2*sin(2*t)), -0.32*sin(3*t),
                   0.296*(cos(t)-2*cos(2*t))))


cord = []
thread = []
for t in polar(156):
    p = trefoil(t)
    tangent = (trefoil(t+0.001) - trefoil(t-0.001)).normalized()
    u = tangent.cross(Vector((0, 1, 0))).normalized()
    v = tangent.cross(u)
    cord.append(p)
    thread.append(p + 0.141 * (cos(9*t)*u + sin(9*t)*v))
tube(cord, 0.158, red, 14, True)
tube(thread, 0.031, gold, 8, True)
finish('stress')

# Friendly little ghost with a scalloped skirt and a shy smile.
lathe((0, 0, 0), [(-0.74, 0.717, 0.485), (-0.718, 0.798, 0.545), (-0.642, 0.798, 0.551),
    (-0.355, 0.673, 0.478), (-0.114, 0.628, 0.436), (0.255, 0.641, 0.459),
    (0.44, 0.62, 0.454), (0.63, 0.541, 0.408), (0.78, 0.404, 0.316), (0.876, 0.207, 0.176),
    (0.9, 0.052, 0.04)], white, 48, 0.144)
for s in [-1, 1]:
    ball((s*0.239, -0.428, 0.264), (0.096, 0.073, 0.16), ink)
    ball((s*0.239-0.026, -0.488, 0.328), 0.034, white, 10, 6)
    ball((s*0.415, -0.356, 0.052), (0.099, 0.035, 0.059), pink, 12, 7)
    transform = Matrix.Rotation(0.79*s, 4, 'Y')
    ball((s*0.423, 0, 0.612), (0.167, 0.209, 0.384), white)
    transform = Matrix.Identity(4)
bezier([(-0.116, 0.036), (-0.079, -0.071), (0.079, -0.071), (0.116, 0.036)], -0.444, 0.031, ink)
glint(0.688, 0, 0.827, 0.131, gold)
finish('fear')

# Sand timer with slim turned columns, a turquoise glazed bowl and a thread of sand.
for s in [-1, 1]:
    disc((0, 0, 0.846*s), 0.665, 0.15, gold)
    disc((0, 0, 0.738*s), 0.599, 0.092, bronze)
    for x in [-0.516, 0.516]:
        disc((x, 0, 0.622*s), 0.093, 0.146, gold, 18)
        disc((x, 0, 0.526*s), 0.084, 0.046, bronze, 18)
for x in [-0.516, 0.516]:
    disc((x, 0, 0), 0.057, 1.139, gold, 18)
lathe((0, 0, 0), [(0.416, 0.366), (0.546, 0.406), (0.694, 0.406)], teal)
lathe((0, 0, 0), [(0.095, 0.051), (0.178, 0.133), (0.401, 0.37), (0.432, 0.376)], amber)
disc((0, 0, 0.434), 0.375, 0.03, gold, 26, 0.012)
tube([(0, 0, -0.36), (0, 0, 0.148)], 0.031, gold, 10, False, False)
lathe((0, 0, 0), [(-0.699, 0.401), (-0.579, 0.401), (-0.5, 0.357), (-0.44, 0.244), (-0.307, 0.058)], amber)
for s in [-1, 1]:
    bezier([(0.018*s, 0.12), (0.015*s, -0.078), (0.463*s, -0.289), (0.401*s, -0.648)], 0, 0.024, cyan)
finish('time')

# Inflated ceramic heart with a contrasting raised seam and a glint.
def heart_outline(a):
    return (sin(a)**3, (13*cos(a)-5*cos(2*a)-2*cos(3*a)-cos(4*a))/16)


# Ring origin lies in the kernel of the heart outline.
def heart():
    shape = [heart_outline(a) for a in polar(64)]
    rings = []
    for j in range(19):
        a = -1.514 + 3.028*j/18
        # Ease the cleft toward the surface to avoid a crease on the face.
        profile = []
        for j2, (x, z) in enumerate(shape):
            t = tau*j2/len(shape)
            w = 1-cos(a)**3
            dx = (1-w)*x + w*sin(t)*0.765
            dz = (1-w)*z + w*(0.534*cos(t)-0.226)
            profile.append(vertex((dx*cos(a), 0.467*sin(a), -0.059+(dz+0.059)*cos(a))))
        rings.append(profile)
    for k in range(1, len(rings)):
        connect(rings[k-1], rings[k], ruby)
    face(rings[0][::-1], ruby, False)
    face(rings[-1], ruby, False)
    tube([(x, 0, z) for x, z in shape], 0.03, gold, 8, True)


heart()
glint(0.479, -0.367, 0.363, 0.174, gold)
glint(0.256, -0.435, 0.196, 0.073, white)
finish('relationship')

# A keepsake key with a sapphire bezel and a ward.
transform = Matrix.Rotation(-0.617, 4, 'Y')
ring((0, 0, 0.518), 0.403, 0.10, gold)
ring((0, 0, 0.518), 0.297, 0.031, bronze)
ring((0, 0, 0.518), 0.154, 0.044, gold)
ball((0, 0, 0.518), (0.131, 0.101, 0.131), teal)
for s in [-1, 1]:
    for j in [-1, 1]:
        tube([(0.1*s, 0, 0.518+0.1*j), (0.241*s, 0, 0.518+0.241*j)], 0.033, gold, 8, False, False)
disc((0, 0, -0.44), 0.101, 1.199, gold, 20)
for h, r in [(-0.131, 0.146), (-0.216, 0.144), (-0.935, 0.118)]:
    disc((0, 0, h), r, 0.066, bronze, 20, 0.016)
prism([(0, -0.512), (0.401, -0.512), (0.401, -0.697), (0.281, -0.697),
       (0.281, -0.811), (0.4, -0.811), (0.4, -0.953), (0, -0.953)], 0, 0.147, gold, 0.017)
finish('memory')


# Expectations. Positive Z is up in Blender. The front of the miniature
# faces -Y. An opaque opal backing and a thin shell keep the luminous
# question mark legible in standard glTF viewers without post-processing.
opal = material('Midnight opal', '452896', 0.24, 0.19)
crystal = material('Oracle glass', '55B6FF', 0.15, 0.09)
crystal.surface_render_method = 'BLENDED'
crystal.use_backface_culling = True
crystal.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value = 0.24
fire = material('Question light', 'FFF4C4', 0.03, 0.19)
spark = material('Starlight', 'B3F6FF', 0.04, 0.22)
for mat, emission in [(fire, (1.0, 0.72, 0.28, 1)), (spark, (0.4, 0.87, 1.0, 1))]:
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Emission Color'].default_value = emission
    shader.inputs['Emission Strength'].default_value = 1.0

# A turned midnight-blue foot, stepped gilded rims, and a scalloped collar.
disc((0, 0, -.886), .618, .115, bronze, 36)
disc((0, 0, -.854), .629, .05, gold, 36)
lathe((0, 0, 0), [(-.841,.589),(-.787,.546),(-.73,.414),
                   (-.692,.399),(-.622,.487),(-.575,.511)], ink, 36)
ring((0, 0, -.739), .435, .032, gold, True, 32)
lathe((0, 0, -.492), [(0,.633),(-.062,.592),(-.137,.462),(-.192,.402)],
      gold, 36, wave=.053)
for i in range(8):
    a = i*tau/8
    ball((.487*sin(a), -.487*cos(a), -.634), .046, teal, 7, 3)
disc((0, 0, -.685), .439, .049, gold, 24)
glint(0,-.569,-.622,.087,spark)

# The shallow front leaves room for a raised, hand-drawn question and
# suspended stars inside the sphere. The back follows the outer curvature.
transform = Matrix.Translation((0, 0, .088)) @ Matrix.Rotation(pi/2, 4, 'X')
lathe((0,0,0), [(-.754,.045),(-.72,.237),(-.64,.398),(-.50,.569),
                 (-.32,.681),(-.11,.749),(0,.756),(.070,.735),(.136,.556),
                 (.17,.32),(.18,.042)], opal, 36)
transform = Matrix.Identity(4)
bezier([(-.245,.343),(-.244,.63),(.261,.628),(.261,.342),
        (.261,.115),(-.014,.153),(-.014,-.042)], -.305, .081, fire)
ball((-.014,-.305,-.278),.097,fire,16,9)
for x,h,r in [(-.484,.069,.083),(.432,.23,.063),(.34,-.165,.089),
              (-.344,-.196,.039),(.02,.722,.049)]:
    glint(x,-.27,h,r,spark)
ball((0,0,.088),.792,crystal,40,22)
finish('expectations')


assert len(objects) == 13
assert all(len(obj.data.polygons) < 8000 for obj in objects)
for obj in objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = objects[0]
# The editable Blender file opens on the front of the full miniature tray.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.region_3d.view_perspective = 'ORTHO'
            space.region_3d.view_rotation = Quaternion((1, 0, 0), 1.44)
            space.region_3d.view_location = (0, 0, -1.175)
            space.region_3d.view_distance = 12.7
            space.overlay.show_overlays = False
            space.shading.type = 'SOLID'
            space.shading.color_type = 'MATERIAL'
            space.shading.show_cavity = True
            space.shading.cavity_type = 'WORLD'

bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'tokens.blend'))
bpy.ops.export_scene.gltf(
    filepath=str(OUT / 'tokens.glb'),
    export_format='GLB',
    export_texcoords=False,
    export_normals=True,
    export_yup=True,
    export_materials='EXPORT',
    use_selection=True,
    export_animations=False,
    export_cameras=False,
    export_lights=False,
)
