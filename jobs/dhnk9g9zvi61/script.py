import bpy
import math
from mathutils import Vector

# Limpar tudo
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def mat(name, rgb, rough=0.4):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    return m

orange = mat("Orange", (0.92, 0.38, 0.08))
cream  = mat("Cream",  (0.95, 0.90, 0.82), 0.35)
white  = mat("White",  (0.98, 0.97, 0.95), 0.3)
black  = mat("Black",  (0.03, 0.03, 0.03), 0.25)
pink   = mat("Pink",   (0.95, 0.60, 0.58), 0.4)

def sphere(r, loc, scale=(1,1,1), material=None, segs=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=segs, ring_count=segs//2)
    obj = bpy.context.active_object
    obj.scale = scale
    if material:
        obj.data.materials.append(material)
    return obj

def cone(r1, depth, loc, rot=(0,0,0), material=None, verts=16):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, depth=depth, location=loc, vertices=verts)
    obj = bpy.context.active_object
    obj.rotation_euler = rot
    if material:
        obj.data.materials.append(material)
    return obj

def cyl(r, depth, loc, material=None, verts=16):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, vertices=verts)
    obj = bpy.context.active_object
    if material:
        obj.data.materials.append(material)
    return obj

# ========== CORPO PRINCIPAL ==========
body = sphere(0.55, (0, 0, 0.75), scale=(1.4, 0.85, 0.95), material=orange, segs=40)

# ========== CABEÇA ==========
head = sphere(0.48, (0.72, 0, 1.35), scale=(1.05, 1.0, 0.95), material=orange, segs=40)

# ========== FOCINHO ==========
muzzle = sphere(0.26, (1.12, 0, 1.18), scale=(1.2, 0.95, 0.75), material=cream, segs=32)

# ========== NARIZ ==========
nose = sphere(0.07, (1.38, 0, 1.18), material=black, segs=16)

# ========== OLHOS ==========
for s in [1, -1]:
    # esclera branca pequena
    eye_white = sphere(0.11, (0.95, 0.18*s, 1.48), scale=(0.55, 1.0, 1.05), material=white, segs=20)
    # pupila
    pupil = sphere(0.075, (1.00, 0.18*s, 1.48), scale=(0.5, 1.0, 1.0), material=black, segs=16)
    # brilho
    shine = sphere(0.03, (1.04, 0.18*s + 0.03, 1.52), material=white, segs=12)

# ========== ORELHAS ==========
for s in [1, -1]:
    ear = cone(0.18, 0.45, (0.55, 0.28*s, 1.80), 
               rot=(math.radians(18*s), math.radians(22), math.radians(10*s)), 
               material=orange, verts=12)
    # interior rosa
    inner = cone(0.10, 0.32, (0.58, 0.28*s, 1.75),
                 rot=(math.radians(18*s), math.radians(22), math.radians(10*s)),
                 material=pink, verts=10)

# ========== BARRIGA / PEITO ==========
chest = sphere(0.42, (0.25, 0, 0.70), scale=(1.1, 0.85, 1.0), material=cream, segs=32)

# ========== PESCOÇO ==========
neck = sphere(0.32, (0.40, 0, 1.10), scale=(1.15, 0.95, 0.9), material=orange, segs=28)

# ========== PATAS ==========
# Frente
for s in [1, -1]:
    leg = cyl(0.10, 0.52, (0.45, 0.32*s, 0.32), material=orange, verts=14)
    paw = sphere(0.12, (0.45, 0.32*s, 0.06), scale=(1.2, 1.4, 0.55), material=black, segs=14)

# Traseiras
for s in [1, -1]:
    leg = cyl(0.11, 0.50, (-0.30, 0.32*s, 0.32), material=orange, verts=14)
    paw = sphere(0.13, (-0.30, 0.32*s, 0.06), scale=(1.25, 1.45, 0.55), material=black, segs=14)

# ========== CAUDA ==========
tail = cone(0.28, 1.05, (-0.85, 0, 0.85), 
            rot=(0, math.radians(42), 0), material=orange, verts=18)
# ponta branca bem colada
tip = sphere(0.22, (-1.40, 0, 1.25), material=white, segs=20)

# ========== Bochechas fofas ==========
for s in [1, -1]:
    cheek = sphere(0.18, (0.95, 0.32*s, 1.25), scale=(0.7, 1.0, 0.85), material=cream, segs=20)

# ========== SUAVIZAR ==========
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH':
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.shade_smooth()
        mod = obj.modifiers.new("Smooth", 'SUBSURF')
        mod.levels = 2
        mod.render_levels = 2

# ========== LUZES ==========
bpy.ops.object.light_add(type='SUN', location=(5, -4, 8))
bpy.context.active_object.data.energy = 4.0

bpy.ops.object.light_add(type='AREA', location=(-4, 5, 6))
bpy.context.active_object.data.energy = 300
bpy.context.active_object.data.size = 4

# ========== CÂMERA ==========
bpy.ops.object.camera_add(location=(4.0, -3.5, 2.6))
cam = bpy.context.active_object
cam.rotation_euler = (math.radians(60), 0, math.radians(48))
bpy.context.scene.camera = cam

print("Raposa v3 - versão bem melhorada")
