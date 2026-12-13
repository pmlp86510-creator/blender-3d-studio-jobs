import bpy
import math
from mathutils import Vector, Matrix

# =========================================================
# Limpa completamente a cena
# =========================================================
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

for block in list(bpy.data.meshes) + list(bpy.data.materials) + list(bpy.data.curves):
    bpy.data.batch_remove([block])

# =========================================================
# Funções auxiliares
# =========================================================
def create_sphere(name, radius, location, segments=32, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=radius, location=location,
        segments=segments, ring_count=rings
    )
    obj = bpy.context.active_object
    obj.name = name
    return obj

def create_cylinder(name, radius, depth, location, vertices=24):
    bpy.ops.mesh.primitive_cylinder_add(
        radius=radius, depth=depth,
        location=location, vertices=vertices
    )
    obj = bpy.context.active_object
    obj.name = name
    return obj

def create_cone(name, radius1, radius2, depth, location, vertices=24):
    bpy.ops.mesh.primitive_cone_add(
        radius1=radius1, radius2=radius2, depth=depth,
        location=location, vertices=vertices
    )
    obj = bpy.context.active_object
    obj.name = name
    return obj

def create_torus(name, major, minor, location, major_seg=24, minor_seg=12):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major, minor_radius=minor,
        major_segments=major_seg, minor_segments=minor_seg,
        location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    return obj

def apply_transforms(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

def smooth_object(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth()
    for p in obj.data.polygons:
        p.use_smooth = True

def create_material(name, color, roughness=0.45, specular=0.3):
    """Cria material sólido (sem textura procedural nem imagem)"""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    output = nodes.new("ShaderNodeOutputMaterial")
    output.location = (300, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    else:
        bsdf.inputs["Specular"].default_value = specular

    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    return mat

def assign_material(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)

def join_objects(objects, final_name):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        if obj:
            obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = final_name
    return joined

# =========================================================
# Materiais (cores sólidas baseadas na referência)
# =========================================================
mat_fur        = create_material("Fur_Orange",     (0.72, 0.38, 0.12), roughness=0.55)
mat_fur_dark   = create_material("Fur_Dark",       (0.35, 0.18, 0.06), roughness=0.55)
mat_stripe     = create_material("Stripe",         (0.12, 0.07, 0.04), roughness=0.6)
mat_belly      = create_material("Belly",          (0.92, 0.85, 0.72), roughness=0.5)
mat_fang       = create_material("Fang",           (0.95, 0.90, 0.78), roughness=0.25, specular=0.6)
mat_nose       = create_material("Nose",           (0.15, 0.08, 0.05), roughness=0.4)
mat_eye        = create_material("Eye",            (0.85, 0.65, 0.15), roughness=0.15, specular=0.8)
mat_pupil      = create_material("Pupil",          (0.02, 0.02, 0.02), roughness=0.2)
mat_pad        = create_material("Pad",            (0.25, 0.12, 0.08), roughness=0.5)
mat_inner_ear  = create_material("InnerEar",       (0.75, 0.45, 0.35), roughness=0.5)

# =========================================================
# CONSTRUÇÃO DO SMILODON
# =========================================================
parts = []

# ---------- CORPO PRINCIPAL ----------
body = create_sphere("Body", 1.15, (0, 0, 1.35), segments=40, rings=24)
body.scale = (1.35, 0.85, 0.95)
apply_transforms(body)
assign_material(body, mat_fur)
parts.append(body)

# Peito / ombros mais musculosos
chest = create_sphere("Chest", 0.95, (0, 0.35, 1.55), segments=32, rings=18)
chest.scale = (1.15, 0.9, 0.85)
apply_transforms(chest)
assign_material(chest, mat_fur)
parts.append(chest)

# Traseira
hind = create_sphere("Hind", 0.95, (0, -0.55, 1.25), segments=32, rings=18)
hind.scale = (1.05, 0.95, 0.9)
apply_transforms(hind)
assign_material(hind, mat_fur)
parts.append(hind)

# ---------- BARRIGA (clara) ----------
belly = create_sphere("Belly", 0.85, (0, 0.15, 1.05), segments=28, rings=16)
belly.scale = (1.0, 0.85, 0.75)
apply_transforms(belly)
assign_material(belly, mat_belly)
parts.append(belly)

# ---------- CABEÇA ----------
head = create_sphere("Head", 0.78, (0, 0.95, 2.05), segments=36, rings=20)
head.scale = (0.95, 1.05, 0.9)
apply_transforms(head)
assign_material(head, mat_fur)
parts.append(head)

# Focinho
snout = create_sphere("Snout", 0.42, (0, 1.45, 1.85), segments=24, rings=14)
snout.scale = (0.85, 1.0, 0.75)
apply_transforms(snout)
assign_material(snout, mat_fur)
parts.append(snout)

# Nariz
nose = create_sphere("Nose", 0.14, (0, 1.78, 1.92), segments=16, rings=10)
nose.scale = (1.1, 0.8, 0.7)
apply_transforms(nose)
assign_material(nose, mat_nose)
parts.append(nose)

# Mandíbula inferior
jaw = create_sphere("Jaw", 0.32, (0, 1.35, 1.55), segments=20, rings=12)
jaw.scale = (0.9, 1.0, 0.55)
apply_transforms(jaw)
assign_material(jaw, mat_fur)
parts.append(jaw)

# ---------- DENTES DE SABRE (características principais) ----------
# Canino esquerdo
fang_l = create_cone("Fang_L", 0.07, 0.012, 0.85, (-0.18, 1.55, 1.35), vertices=16)
fang_l.rotation_euler = (math.radians(15), 0, math.radians(8))
apply_transforms(fang_l)
assign_material(fang_l, mat_fang)
parts.append(fang_l)

# Canino direito
fang_r = create_cone("Fang_R", 0.07, 0.012, 0.85, (0.18, 1.55, 1.35), vertices=16)
fang_r.rotation_euler = (math.radians(15), 0, math.radians(-8))
apply_transforms(fang_r)
assign_material(fang_r, mat_fang)
parts.append(fang_r)

# Dentes inferiores menores
for side, x in [(-1, -0.12), (1, 0.12)]:
    tooth = create_cone(f"Tooth_{side}", 0.035, 0.008, 0.22, (x, 1.48, 1.42), vertices=12)
    tooth.rotation_euler = (math.radians(-10), 0, 0)
    apply_transforms(tooth)
    assign_material(tooth, mat_fang)
    parts.append(tooth)

# ---------- ORELHAS ----------
ear_l = create_sphere("Ear_L", 0.22, (-0.55, 0.85, 2.45), segments=16, rings=10)
ear_l.scale = (0.45, 0.55, 0.9)
ear_l.rotation_euler = (0, 0, math.radians(25))
apply_transforms(ear_l)
assign_material(ear_l, mat_fur)
parts.append(ear_l)

ear_r = create_sphere("Ear_R", 0.22, (0.55, 0.85, 2.45), segments=16, rings=10)
ear_r.scale = (0.45, 0.55, 0.9)
ear_r.rotation_euler = (0, 0, math.radians(-25))
apply_transforms(ear_r)
assign_material(ear_r, mat_fur)
parts.append(ear_r)

# Interior orelha
ear_in_l = create_sphere("EarIn_L", 0.12, (-0.58, 0.90, 2.45), segments=12, rings=8)
ear_in_l.scale = (0.35, 0.4, 0.75)
apply_transforms(ear_in_l)
assign_material(ear_in_l, mat_inner_ear)
parts.append(ear_in_l)

ear_in_r = create_sphere("EarIn_R", 0.12, (0.58, 0.90, 2.45), segments=12, rings=8)
ear_in_r.scale = (0.35, 0.4, 0.75)
apply_transforms(ear_in_r)
assign_material(ear_in_r, mat_inner_ear)
parts.append(ear_in_r)

# ---------- OLHOS ----------
eye_l = create_sphere("Eye_L", 0.11, (-0.28, 1.35, 2.15), segments=16, rings=10)
assign_material(eye_l, mat_eye)
parts.append(eye_l)

eye_r = create_sphere("Eye_R", 0.11, (0.28, 1.35, 2.15), segments=16, rings=10)
assign_material(eye_r, mat_eye)
parts.append(eye_r)

pupil_l = create_sphere("Pupil_L", 0.05, (-0.28, 1.43, 2.18), segments=12, rings=8)
assign_material(pupil_l, mat_pupil)
parts.append(pupil_l)

pupil_r = create_sphere("Pupil_R", 0.05, (0.28, 1.43, 2.18), segments=12, rings=8)
assign_material(pupil_r, mat_pupil)
parts.append(pupil_r)

# ---------- LISTRAS (geometria simples em vez de textura procedural) ----------
stripe_positions = [
    # Lado esquerdo do corpo
    (-0.95,  0.10, 1.70, 0.08, 0.55, (0, 0, math.radians(10))),
    (-1.05, -0.15, 1.45, 0.07, 0.60, (0, 0, math.radians(5))),
    (-0.95, -0.45, 1.55, 0.07, 0.50, (0, 0, math.radians(-8))),
    (-0.85,  0.40, 1.85, 0.06, 0.40, (0, 0, math.radians(15))),
    # Lado direito
    ( 0.95,  0.10, 1.70, 0.08, 0.55, (0, 0, math.radians(-10))),
    ( 1.05, -0.15, 1.45, 0.07, 0.60, (0, 0, math.radians(-5))),
    ( 0.95, -0.45, 1.55, 0.07, 0.50, (0, 0, math.radians(8))),
    ( 0.85,  0.40, 1.85, 0.06, 0.40, (0, 0, math.radians(-15))),
    # Costas
    ( 0.00, -0.70, 1.80, 0.09, 0.70, (math.radians(90), 0, 0)),
    ( 0.25, -0.60, 1.65, 0.07, 0.55, (math.radians(90), 0, math.radians(12))),
    (-0.25, -0.60, 1.65, 0.07, 0.55, (math.radians(90), 0, math.radians(-12))),
]

for i, (x, y, z, r, d, rot) in enumerate(stripe_positions):
    s = create_cylinder(f"Stripe_{i}", r, d, (x, y, z), vertices=12)
    s.rotation_euler = rot
    s.scale = (1.0, 0.35, 1.0)
    apply_transforms(s)
    assign_material(s, mat_stripe)
    parts.append(s)

# ---------- PERNAS DIANTEIRAS ----------
# Esquerda
shoulder_l = create_sphere("Shoulder_L", 0.38, (-0.75, 0.55, 1.55), segments=20, rings=12)
assign_material(shoulder_l, mat_fur)
parts.append(shoulder_l)

upper_leg_fl = create_cylinder("UpperLeg_FL", 0.22, 0.70, (-0.80, 0.60, 1.05), vertices=18)
upper_leg_fl.rotation_euler = (math.radians(8), 0, math.radians(5))
apply_transforms(upper_leg_fl)
assign_material(upper_leg_fl, mat_fur)
parts.append(upper_leg_fl)

lower_leg_fl = create_cylinder("LowerLeg_FL", 0.16, 0.60, (-0.85, 0.70, 0.45), vertices=16)
lower_leg_fl.rotation_euler = (math.radians(-5), 0, 0)
apply_transforms(lower_leg_fl)
assign_material(lower_leg_fl, mat_fur)
parts.append(lower_leg_fl)

paw_fl = create_sphere("Paw_FL", 0.22, (-0.85, 0.80, 0.12), segments=16, rings=10)
paw_fl.scale = (1.0, 1.25, 0.55)
apply_transforms(paw_fl)
assign_material(paw_fl, mat_fur)
parts.append(paw_fl)

# Direita
shoulder_r = create_sphere("Shoulder_R", 0.38, (0.75, 0.55, 1.55), segments=20, rings=12)
assign_material(shoulder_r, mat_fur)
parts.append(shoulder_r)

upper_leg_fr = create_cylinder("UpperLeg_FR", 0.22, 0.70, (0.80, 0.60, 1.05), vertices=18)
upper_leg_fr.rotation_euler = (math.radians(8), 0, math.radians(-5))
apply_transforms(upper_leg_fr)
assign_material(upper_leg_fr, mat_fur)
parts.append(upper_leg_fr)

lower_leg_fr = create_cylinder("LowerLeg_FR", 0.16, 0.60, (0.85, 0.70, 0.45), vertices=16)
lower_leg_fr.rotation_euler = (math.radians(-5), 0, 0)
apply_transforms(lower_leg_fr)
assign_material(lower_leg_fr, mat_fur)
parts.append(lower_leg_fr)

paw_fr = create_sphere("Paw_FR", 0.22, (0.85, 0.80, 0.12), segments=16, rings=10)
paw_fr.scale = (1.0, 1.25, 0.55)
apply_transforms(paw_fr)
assign_material(paw_fr, mat_fur)
parts.append(paw_fr)

# ---------- PERNAS TRASEIRAS ----------
# Esquerda
hip_l = create_sphere("Hip_L", 0.42, (-0.65, -0.55, 1.25), segments=20, rings=12)
assign_material(hip_l, mat_fur)
parts.append(hip_l)

upper_leg_bl = create_cylinder("UpperLeg_BL", 0.24, 0.65, (-0.70, -0.50, 0.75), vertices=18)
upper_leg_bl.rotation_euler = (math.radians(-12), 0, math.radians(8))
apply_transforms(upper_leg_bl)
assign_material(upper_leg_bl, mat_fur)
parts.append(upper_leg_bl)

lower_leg_bl = create_cylinder("LowerLeg_BL", 0.17, 0.55, (-0.78, -0.35, 0.25), vertices=16)
lower_leg_bl.rotation_euler = (math.radians(8), 0, 0)
apply_transforms(lower_leg_bl)
assign_material(lower_leg_bl, mat_fur)
parts.append(lower_leg_bl)

paw_bl = create_sphere("Paw_BL", 0.23, (-0.80, -0.25, 0.0), segments=16, rings=10)
paw_bl.scale = (1.0, 1.3, 0.55)
apply_transforms(paw_bl)
assign_material(paw_bl, mat_fur)
parts.append(paw_bl)

# Direita
hip_r = create_sphere("Hip_R", 0.42, (0.65, -0.55, 1.25), segments=20, rings=12)
assign_material(hip_r, mat_fur)
parts.append(hip_r)

upper_leg_br = create_cylinder("UpperLeg_BR", 0.24, 0.65, (0.70, -0.50, 0.75), vertices=18)
upper_leg_br.rotation_euler = (math.radians(-12), 0, math.radians(-8))
apply_transforms(upper_leg_br)
assign_material(upper_leg_br, mat_fur)
parts.append(upper_leg_br)

lower_leg_br = create_cylinder("LowerLeg_BR", 0.17, 0.55, (0.78, -0.35, 0.25), vertices=16)
lower_leg_br.rotation_euler = (math.radians(8), 0, 0)
apply_transforms(lower_leg_br)
assign_material(lower_leg_br, mat_fur)
parts.append(lower_leg_br)

paw_br = create_sphere("Paw_BR", 0.23, (0.80, -0.25, 0.0), segments=16, rings=10)
paw_br.scale = (1.0, 1.3, 0.55)
apply_transforms(paw_br)
assign_material(paw_br, mat_fur)
parts.append(paw_br)

# ---------- CAUDA (curta, característica do Smilodon) ----------
tail1 = create_cylinder("Tail1", 0.14, 0.45, (0, -1.15, 1.15), vertices=14)
tail1.rotation_euler = (math.radians(60), 0, 0)
apply_transforms(tail1)
assign_material(tail1, mat_fur)
parts.append(tail1)

tail2 = create_cylinder("Tail2", 0.11, 0.35, (0, -1.40, 0.90), vertices=12)
tail2.rotation_euler = (math.radians(40), 0, 0)
apply_transforms(tail2)
assign_material(tail2, mat_fur)
parts.append(tail2)

tail3 = create_sphere("TailTip", 0.12, (0, -1.55, 0.72), segments=12, rings=8)
assign_material(tail3, mat_fur)
parts.append(tail3)

# =========================================================
# Junta tudo
# =========================================================
smilodon = join_objects(parts, "Smilodon")

# Suaviza
smooth_object(smilodon)

# Origem no centro geométrico
bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')

# Apoia no chão
min_z = min((smilodon.matrix_world @ Vector(v.co)).z for v in smilodon.data.vertices)
smilodon.location.z -= min_z
apply_transforms(smilodon)

# Seleciona o resultado
bpy.ops.object.select_all(action='DESELECT')
smilodon.select_set(True)
bpy.context.view_layer.objects.active = smilodon
