import bpy
import bmesh
from mathutils import Vector, Matrix
import math

# Limpa a cena
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

def create_smooth_sphere(radius, location, name, segments=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=location, segments=segments, ring_count=segments//2)
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_smooth()
    return obj

def create_capsule(radius, depth, location, name, rotation=(0,0,0)):
    # Cylinder + two spheres for simple capsule look
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, location=location)
    cyl = bpy.context.active_object
    cyl.name = name
    cyl.rotation_euler = rotation
    bpy.ops.object.shade_smooth()
    return cyl

# === MACACO ESTILIZADO ===

# Corpo
body = create_smooth_sphere(0.9, (0, 0, 1.1), "Body", 24)
body.scale = (0.85, 0.75, 1.0)

# Cabeça
head = create_smooth_sphere(0.75, (0, 0, 2.35), "Head", 28)

# Focinho
muzzle = create_smooth_sphere(0.32, (0, -0.55, 2.15), "Muzzle", 16)
muzzle.scale = (0.9, 1.1, 0.75)

# Orelhas
ear_l = create_smooth_sphere(0.28, (-0.55, 0.1, 2.55), "Ear_L", 12)
ear_l.scale = (0.35, 0.8, 0.9)
ear_r = create_smooth_sphere(0.28, (0.55, 0.1, 2.55), "Ear_R", 12)
ear_r.scale = (0.35, 0.8, 0.9)

# Olhos (esferas pretas)
eye_l = create_smooth_sphere(0.12, (-0.22, -0.58, 2.4), "Eye_L", 12)
eye_r = create_smooth_sphere(0.12, (0.22, -0.58, 2.4), "Eye_R", 12)

# Braços
arm_l = create_capsule(0.16, 1.1, (-0.95, 0, 1.4), "Arm_L", rotation=(0, 0, 0.9))
arm_r = create_capsule(0.16, 1.1, (0.95, 0, 1.4), "Arm_R", rotation=(0, 0, -0.9))

# Pernas
leg_l = create_capsule(0.18, 1.0, (-0.35, 0, 0.35), "Leg_L")
leg_r = create_capsule(0.18, 1.0, (0.35, 0, 0.35), "Leg_R")

# Rabo (curva simples com cilindro torto)
bpy.ops.mesh.primitive_cylinder_add(radius=0.09, depth=1.6, location=(0.1, 0.6, 0.9))
tail = bpy.context.active_object
tail.name = "Tail"
tail.rotation_euler = (1.2, 0.3, 0.4)
bpy.ops.object.shade_smooth()

# Junta tudo em um único objeto
bpy.ops.object.select_all(action='DESELECT')
for obj in [body, head, muzzle, ear_l, ear_r, eye_l, eye_r, arm_l, arm_r, leg_l, leg_r, tail]:
    obj.select_set(True)

bpy.context.view_layer.objects.active = body
bpy.ops.object.join()

monkey = bpy.context.active_object
monkey.name = "Macaco"

# Centraliza
bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
monkey.location = (0, 0, 0)

# Material de macaco
mat = bpy.data.materials.new(name="MonkeyFur")
mat.use_nodes = True
bsdf = mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.45, 0.28, 0.15, 1.0)  # marrom
bsdf.inputs["Roughness"].default_value = 0.65
bsdf.inputs["Specular IOR Level"].default_value = 0.3

# Material preto para os olhos
mat_eye = bpy.data.materials.new(name="EyeBlack")
mat_eye.use_nodes = True
bsdf_eye = mat_eye.node_tree.nodes["Principled BSDF"]
bsdf_eye.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1.0)
bsdf_eye.inputs["Roughness"].default_value = 0.3

monkey.data.materials.append(mat)

# Suaviza tudo
bpy.ops.object.shade_smooth()

# Subdivision leve
sub = monkey.modifiers.new("Subdiv", 'SUBSURF')
sub.levels = 1
bpy.ops.object.modifier_apply(modifier="Subdiv")

print("Macaco estilizado criado!")
