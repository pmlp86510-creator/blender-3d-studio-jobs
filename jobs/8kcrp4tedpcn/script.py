import bpy
import math

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def mat(name, rgb, rough=0.4):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes["Principled BSDF"]
    n.inputs["Base Color"].default_value = (*rgb, 1)
    n.inputs["Roughness"].default_value = rough
    return m

o = mat("Orange", (0.95, 0.40, 0.08))
c = mat("Cream",  (0.96, 0.91, 0.84), 0.35)
w = mat("White",  (0.98, 0.97, 0.95), 0.3)
k = mat("Black",  (0.05, 0.05, 0.05), 0.25)
p = mat("Pink",   (0.95, 0.58, 0.55), 0.4)

def sph(r, loc, sc=(1,1,1), m=None, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=max(8, seg//2))
    obj = bpy.context.active_object
    obj.scale = sc
    if m: obj.data.materials.append(m)
    return obj

def con(r, d, loc, rot=(0,0,0), m=None, v=12):
    bpy.ops.mesh.primitive_cone_add(radius1=r, depth=d, location=loc, vertices=v)
    obj = bpy.context.active_object
    obj.rotation_euler = rot
    if m: obj.data.materials.append(m)
    return obj

# ===== CORPO (sentada, mais redonda) =====
body = sph(0.70, (0, 0, 0.65), sc=(1.15, 1.05, 0.95), m=o, seg=40)

# ===== CABEÇA GRANDE (estilo chibi) =====
head = sph(0.58, (0.15, 0, 1.55), sc=(1.05, 1.0, 0.95), m=o, seg=40)

# ===== FOCINHO =====
muzzle = sph(0.28, (0.55, 0, 1.35), sc=(1.1, 0.95, 0.8), m=c, seg=28)

# ===== NARIZ =====
nose = sph(0.08, (0.80, 0, 1.35), m=k, seg=16)

# ===== OLHOS GRANDES E FOFO =====
for s in [1, -1]:
    # branco do olho
    sph(0.14, (0.40, 0.22*s, 1.68), sc=(0.55, 1.05, 1.1), m=w, seg=20)
    # pupila preta
    sph(0.09, (0.46, 0.22*s, 1.68), sc=(0.5, 1.0, 1.0), m=k, seg=16)
    # brilho
    sph(0.035, (0.50, 0.22*s + 0.04, 1.73), m=w, seg=12)

# ===== ORELHAS GRANDES =====
for s in [1, -1]:
    con(0.20, 0.50, (0.05, 0.32*s, 2.05),
        rot=(math.radians(15*s), math.radians(15), math.radians(8*s)), m=o, v=12)
    con(0.11, 0.35, (0.08, 0.32*s, 2.00),
        rot=(math.radians(15*s), math.radians(15), math.radians(8*s)), m=p, v=10)

# ===== BARRIGA =====
sph(0.48, (0.15, 0, 0.55), sc=(1.05, 0.95, 0.9), m=c, seg=32)

# ===== BOCHECHAS =====
for s in [1, -1]:
    sph(0.18, (0.40, 0.38*s, 1.40), sc=(0.7, 1.0, 0.85), m=c, seg=20)

# ===== PATAS FRENTE (sentada) =====
for s in [1, -1]:
    sph(0.16, (0.45, 0.35*s, 0.35), sc=(1.0, 1.0, 0.7), m=o, seg=16)
    sph(0.13, (0.55, 0.35*s, 0.18), sc=(1.2, 1.3, 0.6), m=k, seg=14)

# ===== PATAS TRÁS (sentada, mais laterais) =====
for s in [1, -1]:
    sph(0.22, (-0.15, 0.48*s, 0.40), sc=(1.1, 1.2, 0.85), m=o, seg=18)
    sph(0.14, (-0.05, 0.55*s, 0.18), sc=(1.2, 1.3, 0.55), m=k, seg=14)

# ===== CAUDA FOFA =====
con(0.32, 0.90, (-0.55, 0, 0.75),
    rot=(0, math.radians(35), 0), m=o, v=16)
sph(0.26, (-1.00, 0, 1.15), m=w, seg=20)

# ===== SUAVIZAR =====
for obj in list(bpy.context.scene.objects):
    if obj.type == 'MESH':
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.shade_smooth()
        mod = obj.modifiers.new("S", 'SUBSURF')
        mod.levels = 2
        mod.render_levels = 2

# ===== LUZ =====
bpy.ops.object.light_add(type='SUN', location=(4, -3, 7))
bpy.context.active_object.data.energy = 3.8
bpy.ops.object.light_add(type='AREA', location=(-3, 4, 5))
bpy.context.active_object.data.energy = 280

# ===== CÂMERA =====
bpy.ops.object.camera_add(location=(3.2, -3.0, 2.4))
cam = bpy.context.active_object
cam.rotation_euler = (math.radians(62), 0, math.radians(45))
bpy.context.scene.camera = cam

print("Raposa chibi sentada v4")
