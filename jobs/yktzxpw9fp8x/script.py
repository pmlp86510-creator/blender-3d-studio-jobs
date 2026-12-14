import bpy
from mathutils import Euler
import math

# Limpa tudo
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

def sphere(r, loc, name, scale=(1,1,1), segments=24):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=segments, ring_count=max(12, segments//2))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.shade_smooth()
    return obj

def cylinder(r, depth, loc, name, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = rot
    bpy.ops.object.shade_smooth()
    return obj

# === MACACO ESTILIZADO MELHORADO ===

# Corpo (mais oval)
body = sphere(0.85, (0, 0, 1.0), "Body", scale=(0.9, 0.8, 1.15), segments=28)

# Cabeça
head = sphere(0.72, (0, 0, 2.25), "Head", segments=28)

# Focinho / boca
muzzle = sphere(0.28, (0, -0.52, 2.05), "Muzzle", scale=(1.0, 1.15, 0.8), segments=16)

# Orelhas grandes e características de macaco
ear_l = sphere(0.32, (-0.58, 0.05, 2.45), "Ear_L", scale=(0.3, 0.75, 0.95), segments=14)
ear_r = sphere(0.32, (0.58, 0.05, 2.45), "Ear_R", scale=(0.3, 0.75, 0.95), segments=14)

# Olhos
eye_l = sphere(0.11, (-0.23, -0.55, 2.35), "Eye_L", segments=12)
eye_r = sphere(0.11, (0.23, -0.55, 2.35), "Eye_R", segments=12)

# Braços (mais longos e posicionados)
arm_l = cylinder(0.14, 1.15, (-1.05, 0.05, 1.35), "Arm_L", rot=(0.2, 0, 1.1))
arm_r = cylinder(0.14, 1.15, (1.05, 0.05, 1.35), "Arm_R", rot=(0.2, 0, -1.1))

# Mãos
hand_l = sphere(0.18, (-1.55, 0.15, 0.95), "Hand_L", segments=12)
hand_r = sphere(0.18, (1.55, 0.15, 0.95), "Hand_R", segments=12)

# Pernas
leg_l = cylinder(0.16, 0.95, (-0.38, 0.05, 0.25), "Leg_L")
leg_r = cylinder(0.16, 0.95, (0.38, 0.05, 0.25), "Leg_R")

# Pés
foot_l = sphere(0.22, (-0.38, -0.15, -0.15), "Foot_L", scale=(1.0, 1.4, 0.6), segments=12)
foot_r = sphere(0.22, (0.38, -0.15, -0.15), "Foot_R", scale=(1.0, 1.4, 0.6), segments=12)

# Rabo curvado
tail = cylinder(0.08, 1.5, (0.15, 0.7, 0.85), "Tail", rot=(1.35, 0.4, 0.5))

# Junta tudo
parts = [body, head, muzzle, ear_l, ear_r, eye_l, eye_r,
         arm_l, arm_r, hand_l, hand_r, leg_l, leg_r, foot_l, foot_r, tail]

bpy.ops.object.select_all(action='DESELECT')
for p in parts:
    p.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()

monkey = bpy.context.active_object
monkey.name = "Macaco"

# Centraliza origem
bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
monkey.location = (0, 0, 0)

# Material principal (pelo marrom)
mat = bpy.data.materials.new("MonkeyMat")
mat.use_nodes = True
bsdf = mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.48, 0.30, 0.16, 1.0)
bsdf.inputs["Roughness"].default_value = 0.7
monkey.data.materials.append(mat)

# Suaviza + subdivisão leve
bpy.ops.object.shade_smooth()
sub = monkey.modifiers.new("Subdiv", type='SUBSURF')
sub.levels = 1
bpy.ops.object.modifier_apply(modifier="Subdiv")

print("Macaco estilizado v2 criado com sucesso!")
