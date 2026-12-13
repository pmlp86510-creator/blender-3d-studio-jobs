import bpy
import math
from mathutils import Vector

# =========================================================
# Limpa a cena completamente
# =========================================================
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

for block in (bpy.data.meshes, bpy.data.materials, bpy.data.curves):
    for item in list(block):
        block.remove(item)

# =========================================================
# Funções auxiliares
# =========================================================
def create_sphere(name, radius, location, segments=32, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=radius,
        location=location,
        segments=segments,
        ring_count=rings
    )
    obj = bpy.context.active_object
    obj.name = name
    return obj

def create_cylinder(name, radius, depth, location, vertices=24):
    bpy.ops.mesh.primitive_cylinder_add(
        radius=radius,
        depth=depth,
        location=location,
        vertices=vertices
    )
    obj = bpy.context.active_object
    obj.name = name
    return obj

def create_torus(name, major, minor, location, major_seg=32, minor_seg=12):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major,
        minor_radius=minor,
        major_segments=major_seg,
        minor_segments=minor_seg,
        location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    return obj

def smooth_object(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth()
    for poly in obj.data.polygons:
        poly.use_smooth = True

def join_objects(objects, final_name):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = final_name
    return joined

def apply_transforms(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# =========================================================
# Construção do macaco (estilo cartoon detalhado)
# =========================================================
parts = []

# ---------- CORPO ----------
body = create_sphere("Corpo", 0.85, (0, 0, 1.1), segments=40, rings=24)
body.scale = (0.85, 0.75, 1.15)
apply_transforms(body)
parts.append(body)

# Barriga um pouco mais proeminente
belly = create_sphere("Barriga", 0.55, (0, 0.25, 0.95), segments=28, rings=16)
belly.scale = (0.9, 0.85, 1.0)
apply_transforms(belly)
parts.append(belly)

# ---------- CABEÇA ----------
head = create_sphere("Cabeca", 0.72, (0, 0.15, 2.35), segments=40, rings=24)
parts.append(head)

# ---------- FOCINHO ----------
snout = create_sphere("Focinho", 0.32, (0, 0.55, 2.15), segments=24, rings=14)
snout.scale = (1.15, 1.0, 0.85)
apply_transforms(snout)
parts.append(snout)

# Nariz
nose = create_sphere("Nariz", 0.09, (0, 0.78, 2.22), segments=16, rings=10)
parts.append(nose)

# ---------- ORELHAS ----------
ear_l = create_sphere("Orelha_E", 0.28, (-0.62, 0.05, 2.55), segments=20, rings=12)
ear_l.scale = (0.55, 0.35, 1.0)
apply_transforms(ear_l)
parts.append(ear_l)

ear_r = create_sphere("Orelha_D", 0.28, (0.62, 0.05, 2.55), segments=20, rings=12)
ear_r.scale = (0.55, 0.35, 1.0)
apply_transforms(ear_r)
parts.append(ear_r)

# Interior das orelhas
ear_in_l = create_sphere("Orelha_In_E", 0.16, (-0.68, 0.08, 2.55), segments=16, rings=10)
ear_in_l.scale = (0.4, 0.25, 0.85)
apply_transforms(ear_in_l)
parts.append(ear_in_l)

ear_in_r = create_sphere("Orelha_In_D", 0.16, (0.68, 0.08, 2.55), segments=16, rings=10)
ear_in_r.scale = (0.4, 0.25, 0.85)
apply_transforms(ear_in_r)
parts.append(ear_in_r)

# ---------- OLHOS (apenas geometria) ----------
eye_l = create_sphere("Olho_E", 0.13, (-0.22, 0.62, 2.48), segments=16, rings=10)
parts.append(eye_l)

eye_r = create_sphere("Olho_D", 0.13, (0.22, 0.62, 2.48), segments=16, rings=10)
parts.append(eye_r)

# Pupilas
pupil_l = create_sphere("Pupila_E", 0.06, (-0.22, 0.72, 2.50), segments=12, rings=8)
parts.append(pupil_l)

pupil_r = create_sphere("Pupila_D", 0.06, (0.22, 0.72, 2.50), segments=12, rings=8)
parts.append(pupil_r)

# ---------- BOCA ----------
mouth = create_torus("Boca", 0.18, 0.035, (0, 0.70, 2.00), major_seg=24, minor_seg=10)
mouth.rotation_euler = (math.radians(75), 0, 0)
apply_transforms(mouth)
parts.append(mouth)

# ---------- BRAÇOS ----------
# Esquerdo
upper_arm_l = create_cylinder("Braco_Sup_E", 0.16, 0.85, (-0.95, 0.1, 1.55), vertices=20)
upper_arm_l.rotation_euler = (math.radians(25), 0, math.radians(35))
apply_transforms(upper_arm_l)
parts.append(upper_arm_l)

forearm_l = create_cylinder("Antebraco_E", 0.13, 0.75, (-1.35, 0.35, 1.05), vertices=18)
forearm_l.rotation_euler = (math.radians(55), 0, math.radians(20))
apply_transforms(forearm_l)
parts.append(forearm_l)

hand_l = create_sphere("Mao_E", 0.18, (-1.55, 0.55, 0.70), segments=16, rings=10)
hand_l.scale = (1.1, 0.85, 0.7)
apply_transforms(hand_l)
parts.append(hand_l)

# Direito
upper_arm_r = create_cylinder("Braco_Sup_D", 0.16, 0.85, (0.95, 0.1, 1.55), vertices=20)
upper_arm_r.rotation_euler = (math.radians(25), 0, math.radians(-35))
apply_transforms(upper_arm_r)
parts.append(upper_arm_r)

forearm_r = create_cylinder("Antebraco_D", 0.13, 0.75, (1.35, 0.35, 1.05), vertices=18)
forearm_r.rotation_euler = (math.radians(55), 0, math.radians(-20))
apply_transforms(forearm_r)
parts.append(forearm_r)

hand_r = create_sphere("Mao_D", 0.18, (1.55, 0.55, 0.70), segments=16, rings=10)
hand_r.scale = (1.1, 0.85, 0.7)
apply_transforms(hand_r)
parts.append(hand_r)

# ---------- PERNAS ----------
# Esquerda
thigh_l = create_cylinder("Coxa_E", 0.20, 0.90, (-0.40, 0.05, 0.35), vertices=20)
thigh_l.rotation_euler = (math.radians(10), 0, math.radians(8))
apply_transforms(thigh_l)
parts.append(thigh_l)

shin_l = create_cylinder("Canela_E", 0.15, 0.80, (-0.48, 0.15, -0.40), vertices=18)
shin_l.rotation_euler = (math.radians(-8), 0, math.radians(5))
apply_transforms(shin_l)
parts.append(shin_l)

foot_l = create_sphere("Pe_E", 0.22, (-0.50, 0.35, -0.85), segments=16, rings=10)
foot_l.scale = (0.85, 1.35, 0.55)
apply_transforms(foot_l)
parts.append(foot_l)

# Direita
thigh_r = create_cylinder("Coxa_D", 0.20, 0.90, (0.40, 0.05, 0.35), vertices=20)
thigh_r.rotation_euler = (math.radians(10), 0, math.radians(-8))
apply_transforms(thigh_r)
parts.append(thigh_r)

shin_r = create_cylinder("Canela_D", 0.15, 0.80, (0.48, 0.15, -0.40), vertices=18)
shin_r.rotation_euler = (math.radians(-8), 0, math.radians(-5))
apply_transforms(shin_r)
parts.append(shin_r)

foot_r = create_sphere("Pe_D", 0.22, (0.50, 0.35, -0.85), segments=16, rings=10)
foot_r.scale = (0.85, 1.35, 0.55)
apply_transforms(foot_r)
parts.append(foot_r)

# ---------- CAUDA (vários segmentos curvos) ----------
tail_data = [
    (0.0, -0.55, 0.70, 0.14, 0.35, (math.radians(70), 0, 0)),
    (0.0, -0.85, 0.45, 0.12, 0.35, (math.radians(50), 0, 0)),
    (0.0, -1.05, 0.15, 0.10, 0.32, (math.radians(25), 0, 0)),
    (0.0, -1.15, -0.15, 0.08, 0.30, (math.radians(-10), 0, 0)),
    (0.0, -1.10, -0.42, 0.07, 0.28, (math.radians(-40), 0, 0)),
]

for i, (x, y, z, r, d, rot) in enumerate(tail_data):
    seg = create_cylinder(f"Cauda_{i}", r, d, (x, y, z), vertices=14)
    seg.rotation_euler = rot
    apply_transforms(seg)
    parts.append(seg)

# Ponta da cauda
tail_tip = create_sphere("Ponta_Cauda", 0.09, (0.0, -1.02, -0.58), segments=12, rings=8)
parts.append(tail_tip)

# ---------- SOBRANCELHAS ----------
brow_l = create_sphere("Sobrancelha_E", 0.10, (-0.25, 0.68, 2.68), segments=12, rings=8)
brow_l.scale = (1.4, 0.4, 0.5)
apply_transforms(brow_l)
parts.append(brow_l)

brow_r = create_sphere("Sobrancelha_D", 0.10, (0.25, 0.68, 2.68), segments=12, rings=8)
brow_r.scale = (1.4, 0.4, 0.5)
apply_transforms(brow_r)
parts.append(brow_r)

# =========================================================
# Junta tudo em um único objeto
# =========================================================
monkey = join_objects(parts, "Macaco")

# Suaviza o sombreamento
smooth_object(monkey)

# Centraliza a origem
bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')

# Apoia o modelo no chão (base em Z = 0)
min_z = min((monkey.matrix_world @ Vector(v.co)).z for v in monkey.data.vertices)
monkey.location.z -= min_z
apply_transforms(monkey)

# Seleciona o resultado final
bpy.ops.object.select_all(action='DESELECT')
monkey.select_set(True)
bpy.context.view_layer.objects.active = monkey
