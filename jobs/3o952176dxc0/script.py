import bpy
import bmesh
from mathutils import Vector, Euler
import math

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

def add_sphere(radius, loc, name, scale=(1,1,1), seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=loc, segments=seg, ring_count=seg//2)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.shade_smooth()
    return obj

def add_cylinder(radius, depth, loc, name, rot=(0,0,0), seg=24):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, location=loc, vertices=seg)
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = rot
    bpy.ops.object.shade_smooth()
    return obj

# ====================== MACACO MAIS REALISTA ======================

# Tronco / torso (mais alongado e largo nos ombros)
torso = add_sphere(0.95, (0, 0, 1.15), "Torso", scale=(0.95, 0.75, 1.25), seg=36)

# Barriga / lower torso
belly = add_sphere(0.75, (0, 0.05, 0.65), "Belly", scale=(0.9, 0.8, 0.85), seg=28)

# Cabeça (mais achatada e projetada para frente - estilo chimpanzé)
head = add_sphere(0.68, (0, -0.15, 2.35), "Head", scale=(0.95, 1.05, 0.9), seg=36)

# Face / focinho proeminente
face = add_sphere(0.38, (0, -0.55, 2.15), "Face", scale=(0.95, 1.1, 0.85), seg=24)

# Testa
brow = add_sphere(0.35, (0, -0.35, 2.55), "Brow", scale=(1.1, 0.7, 0.45), seg=20)

# Orelhas
ear_l = add_sphere(0.22, (-0.62, -0.05, 2.4), "Ear_L", scale=(0.35, 0.7, 0.9), seg=16)
ear_r = add_sphere(0.22, (0.62, -0.05, 2.4), "Ear_R", scale=(0.35, 0.7, 0.9), seg=16)

# Olhos
eye_l = add_sphere(0.09, (-0.22, -0.62, 2.32), "Eye_L", seg=12)
eye_r = add_sphere(0.09, (0.22, -0.62, 2.32), "Eye_R", seg=12)

# Nariz
nose = add_sphere(0.08, (0, -0.72, 2.12), "Nose", scale=(1.3, 0.8, 0.7), seg=12)

# Braços longos (característica de primata)
upper_arm_l = add_cylinder(0.15, 0.7, (-0.85, 0.05, 1.55), "UpperArm_L", rot=(0.3, 0, 1.0))
upper_arm_r = add_cylinder(0.15, 0.7, (0.85, 0.05, 1.55), "UpperArm_R", rot=(0.3, 0, -1.0))

forearm_l = add_cylinder(0.13, 0.75, (-1.45, 0.15, 1.05), "Forearm_L", rot=(0.6, 0, 0.9))
forearm_r = add_cylinder(0.13, 0.75, (1.45, 0.15, 1.05), "Forearm_R", rot=(0.6, 0, -0.9))

hand_l = add_sphere(0.16, (-1.85, 0.25, 0.7), "Hand_L", scale=(1.1, 0.8, 0.6), seg=14)
hand_r = add_sphere(0.16, (1.85, 0.25, 0.7), "Hand_R", scale=(1.1, 0.8, 0.6), seg=14)

# Pernas
thigh_l = add_cylinder(0.17, 0.7, (-0.35, 0.05, 0.35), "Thigh_L", rot=(0.15, 0, 0))
thigh_r = add_cylinder(0.17, 0.7, (0.35, 0.05, 0.35), "Thigh_R", rot=(0.15, 0, 0))

shin_l = add_cylinder(0.13, 0.65, (-0.38, 0.1, -0.25), "Shin_L")
shin_r = add_cylinder(0.13, 0.65, (0.38, 0.1, -0.25), "Shin_R")

foot_l = add_sphere(0.2, (-0.4, -0.15, -0.55), "Foot_L", scale=(0.9, 1.5, 0.55), seg=14)
foot_r = add_sphere(0.2, (0.4, -0.15, -0.55), "Foot_R", scale=(0.9, 1.5, 0.55), seg=14)

# Rabo curto (chimpanzé quase não tem, mas vamos deixar um vestigial pequeno)
# ou rabo de macaco mais clássico
tail = add_cylinder(0.07, 1.3, (0.1, 0.55, 0.7), "Tail", rot=(1.4, 0.5, 0.6))

# Junta tudo
parts = [torso, belly, head, face, brow, ear_l, ear_r, eye_l, eye_r, nose,
         upper_arm_l, upper_arm_r, forearm_l, forearm_r, hand_l, hand_r,
         thigh_l, thigh_r, shin_l, shin_r, foot_l, foot_r, tail]

bpy.ops.object.select_all(action='DESELECT')
for p in parts:
    p.select_set(True)
bpy.context.view_layer.objects.active = torso
bpy.ops.object.join()

monkey = bpy.context.active_object
monkey.name = "MacacoRealista"

bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
monkey.location = (0, 0, 0)

# Material mais realista
mat = bpy.data.materials.new("FurMat")
mat.use_nodes = True
nodes = mat.node_tree.nodes
bsdf = nodes["Principled BSDF"]

bsdf.inputs["Base Color"].default_value = (0.38, 0.25, 0.15, 1.0)
bsdf.inputs["Roughness"].default_value = 0.75
bsdf.inputs["Specular IOR Level"].default_value = 0.25
bsdf.inputs["Subsurface Weight"].default_value = 0.08
bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.4, 0.2)

monkey.data.materials.append(mat)

# Suavização + subdivisão
bpy.ops.object.shade_smooth()
sub = monkey.modifiers.new("Subdiv", 'SUBSURF')
sub.levels = 1
bpy.ops.object.modifier_apply(modifier="Subdiv")

print("Macaco mais realista criado!")
