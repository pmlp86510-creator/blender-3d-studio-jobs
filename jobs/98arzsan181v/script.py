import bpy
import math
from mathutils import Vector

# =========================================================
# Limpa a cena
# =========================================================
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

for block in list(bpy.data.meshes) + list(bpy.data.materials):
    bpy.data.batch_remove([block])

# =========================================================
# Funções auxiliares
# =========================================================
def sphere(name, radius, loc, seg=32, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=loc, segments=seg, ring_count=rings)
    obj = bpy.context.active_object
    obj.name = name
    return obj

def cylinder(name, radius, depth, loc, verts=20):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, location=loc, vertices=verts)
    obj = bpy.context.active_object
    obj.name = name
    return obj

def cone(name, r1, r2, depth, loc, verts=16):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=depth, location=loc, vertices=verts)
    obj = bpy.context.active_object
    obj.name = name
    return obj

def apply(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

def smooth(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth()
    for p in obj.data.polygons:
        p.use_smooth = True

def mat(name, color, rough=0.5, spec=0.3):
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    links = m.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def set_mat(obj, material):
    if obj.data.materials:
        obj.data.materials[0] = material
    else:
        obj.data.materials.append(material)

def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    return obj

# =========================================================
# Materiais
# =========================================================
fur      = mat("Fur",       (0.78, 0.42, 0.15), 0.55)
fur_dark = mat("FurDark",   (0.45, 0.22, 0.08), 0.55)
stripe   = mat("Stripe",    (0.10, 0.06, 0.03), 0.6)
belly    = mat("Belly",     (0.93, 0.86, 0.72), 0.5)
fang     = mat("Fang",      (0.96, 0.92, 0.80), 0.2, 0.7)
nose     = mat("Nose",      (0.12, 0.06, 0.04), 0.35)
eye      = mat("Eye",       (0.90, 0.70, 0.20), 0.12, 0.8)
pupil    = mat("Pupil",     (0.02, 0.02, 0.02), 0.15)
inner    = mat("InnerEar",  (0.80, 0.50, 0.38), 0.5)

parts = []

# =========================================================
# CORPO (alongado e muscular)
# =========================================================
body = sphere("Body", 0.95, (0, 0, 1.15), 36, 20)
body.scale = (1.55, 0.95, 0.85)
apply(body)
set_mat(body, fur)
parts.append(body)

chest = sphere("Chest", 0.80, (0, 0.55, 1.35), 28, 16)
chest.scale = (1.25, 0.90, 0.90)
apply(chest)
set_mat(chest, fur)
parts.append(chest)

hip = sphere("Hip", 0.75, (0, -0.70, 1.10), 28, 16)
hip.scale = (1.15, 0.95, 0.85)
apply(hip)
set_mat(hip, fur)
parts.append(hip)

belly_obj = sphere("Belly", 0.70, (0, 0.10, 0.85), 24, 14)
belly_obj.scale = (1.20, 0.90, 0.70)
apply(belly_obj)
set_mat(belly_obj, belly)
parts.append(belly_obj)

# =========================================================
# CABEÇA
# =========================================================
head = sphere("Head", 0.62, (0, 1.15, 1.85), 32, 18)
head.scale = (0.95, 1.05, 0.90)
apply(head)
set_mat(head, fur)
parts.append(head)

snout = sphere("Snout", 0.36, (0, 1.60, 1.65), 22, 12)
snout.scale = (0.85, 1.05, 0.75)
apply(snout)
set_mat(snout, fur)
parts.append(snout)

nose_obj = sphere("Nose", 0.11, (0, 1.90, 1.70), 14, 8)
nose_obj.scale = (1.15, 0.75, 0.70)
apply(nose_obj)
set_mat(nose_obj, nose)
parts.append(nose_obj)

jaw = sphere("Jaw", 0.28, (0, 1.45, 1.40), 18, 10)
jaw.scale = (0.90, 0.95, 0.55)
apply(jaw)
set_mat(jaw, fur)
parts.append(jaw)

# =========================================================
# DENTES DE SABRE
# =========================================================
fang_l = cone("Fang_L", 0.055, 0.008, 0.95, (-0.16, 1.70, 1.15), 14)
fang_l.rotation_euler = (math.radians(12), 0, math.radians(6))
apply(fang_l)
set_mat(fang_l, fang)
parts.append(fang_l)

fang_r = cone("Fang_R", 0.055, 0.008, 0.95, (0.16, 1.70, 1.15), 14)
fang_r.rotation_euler = (math.radians(12), 0, math.radians(-6))
apply(fang_r)
set_mat(fang_r, fang)
parts.append(fang_r)

# =========================================================
# ORELHAS
# =========================================================
ear_l = sphere("Ear_L", 0.18, (-0.48, 1.05, 2.25), 14, 8)
ear_l.scale = (0.40, 0.50, 0.85)
ear_l.rotation_euler = (0, 0, math.radians(20))
apply(ear_l)
set_mat(ear_l, fur)
parts.append(ear_l)

ear_r = sphere("Ear_R", 0.18, (0.48, 1.05, 2.25), 14, 8)
ear_r.scale = (0.40, 0.50, 0.85)
ear_r.rotation_euler = (0, 0, math.radians(-20))
apply(ear_r)
set_mat(ear_r, fur)
parts.append(ear_r)

ear_in_l = sphere("EarIn_L", 0.10, (-0.50, 1.10, 2.25), 10, 6)
ear_in_l.scale = (0.30, 0.35, 0.70)
apply(ear_in_l)
set_mat(ear_in_l, inner)
parts.append(ear_in_l)

ear_in_r = sphere("EarIn_R", 0.10, (0.50, 1.10, 2.25), 10, 6)
ear_in_r.scale = (0.30, 0.35, 0.70)
apply(ear_in_r)
set_mat(ear_in_r, inner)
parts.append(ear_in_r)

# =========================================================
# OLHOS
# =========================================================
eye_l = sphere("Eye_L", 0.09, (-0.24, 1.45, 1.95), 14, 8)
set_mat(eye_l, eye)
parts.append(eye_l)

eye_r = sphere("Eye_R", 0.09, (0.24, 1.45, 1.95), 14, 8)
set_mat(eye_r, eye)
parts.append(eye_r)

pupil_l = sphere("Pupil_L", 0.04, (-0.24, 1.52, 1.98), 10, 6)
set_mat(pupil_l, pupil)
parts.append(pupil_l)

pupil_r = sphere("Pupil_R", 0.04, (0.24, 1.52, 1.98), 10, 6)
set_mat(pupil_r, pupil)
parts.append(pupil_r)

# =========================================================
# LISTRAS
# =========================================================
stripes = [
    (-1.10,  0.20, 1.40, 0.07, 0.55, (0, 0, 0.15)),
    (-1.15, -0.25, 1.25, 0.06, 0.60, (0, 0, 0.05)),
    (-1.05, -0.60, 1.35, 0.06, 0.45, (0, 0, -0.12)),
    ( 1.10,  0.20, 1.40, 0.07, 0.55, (0, 0, -0.15)),
    ( 1.15, -0.25, 1.25, 0.06, 0.60, (0, 0, -0.05)),
    ( 1.05, -0.60, 1.35, 0.06, 0.45, (0, 0, 0.12)),
    ( 0.00, -0.85, 1.55, 0.08, 0.65, (1.57, 0, 0)),
    ( 0.30, -0.75, 1.40, 0.06, 0.50, (1.57, 0, 0.2)),
    (-0.30, -0.75, 1.40, 0.06, 0.50, (1.57, 0, -0.2)),
]

for i, (x, y, z, r, d, rot) in enumerate(stripes):
    s = cylinder(f"Stripe_{i}", r, d, (x, y, z), 12)
    s.rotation_euler = rot
    s.scale = (1.0, 0.30, 1.0)
    apply(s)
    set_mat(s, stripe)
    parts.append(s)

# =========================================================
# PERNAS DIANTEIRAS
# =========================================================
sh_l = sphere("Shoulder_L", 0.32, (-0.70, 0.65, 1.40), 18, 10)
set_mat(sh_l, fur)
parts.append(sh_l)

up_fl = cylinder("UpLeg_FL", 0.18, 0.75, (-0.75, 0.70, 0.90), 16)
up_fl.rotation_euler = (math.radians(10), 0, math.radians(6))
apply(up_fl)
set_mat(up_fl, fur)
parts.append(up_fl)

low_fl = cylinder("LowLeg_FL", 0.13, 0.65, (-0.80, 0.80, 0.30), 14)
low_fl.rotation_euler = (math.radians(-8), 0, 0)
apply(low_fl)
set_mat(low_fl, fur)
parts.append(low_fl)

paw_fl = sphere("Paw_FL", 0.18, (-0.80, 0.90, 0.02), 14, 8)
paw_fl.scale = (1.0, 1.35, 0.50)
apply(paw_fl)
set_mat(paw_fl, fur)
parts.append(paw_fl)

sh_r = sphere("Shoulder_R", 0.32, (0.70, 0.65, 1.40), 18, 10)
set_mat(sh_r, fur)
parts.append(sh_r)

up_fr = cylinder("UpLeg_FR", 0.18, 0.75, (0.75, 0.70, 0.90), 16)
up_fr.rotation_euler = (math.radians(10), 0, math.radians(-6))
apply(up_fr)
set_mat(up_fr, fur)
parts.append(up_fr)

low_fr = cylinder("LowLeg_FR", 0.13, 0.65, (0.80, 0.80, 0.30), 14)
low_fr.rotation_euler = (math.radians(-8), 0, 0)
apply(low_fr)
set_mat(low_fr, fur)
parts.append(low_fr)

paw_fr = sphere("Paw_FR", 0.18, (0.80, 0.90, 0.02), 14, 8)
paw_fr.scale = (1.0, 1.35, 0.50)
apply(paw_fr)
set_mat(paw_fr, fur)
parts.append(paw_fr)

# =========================================================
# PERNAS TRASEIRAS
# =========================================================
hip_l = sphere("Hip_L", 0.36, (-0.60, -0.65, 1.15), 18, 10)
set_mat(hip_l, fur)
parts.append(hip_l)

up_bl = cylinder("UpLeg_BL", 0.20, 0.70, (-0.65, -0.55, 0.65), 16)
up_bl.rotation_euler = (math.radians(-15), 0, math.radians(8))
apply(up_bl)
set_mat(up_bl, fur)
parts.append(up_bl)

low_bl = cylinder("LowLeg_BL", 0.14, 0.60, (-0.72, -0.35, 0.20), 14)
low_bl.rotation_euler = (math.radians(10), 0, 0)
apply(low_bl)
set_mat(low_bl, fur)
parts.append(low_bl)

paw_bl = sphere("Paw_BL", 0.19, (-0.75, -0.25, -0.05), 14, 8)
paw_bl.scale = (1.0, 1.35, 0.50)
apply(paw_bl)
set_mat(paw_bl, fur)
parts.append(paw_bl)

hip_r = sphere("Hip_R", 0.36, (0.60, -0.65, 1.15), 18, 10)
set_mat(hip_r, fur)
parts.append(hip_r)

up_br = cylinder("UpLeg_BR", 0.20, 0.70, (0.65, -0.55, 0.65), 16)
up_br.rotation_euler = (math.radians(-15), 0, math.radians(-8))
apply(up_br)
set_mat(up_br, fur)
parts.append(up_br)

low_br = cylinder("LowLeg_BR", 0.14, 0.60, (0.72, -0.35, 0.20), 14)
low_br.rotation_euler = (math.radians(10), 0, 0)
apply(low_br)
set_mat(low_br, fur)
parts.append(low_br)

paw_br = sphere("Paw_BR", 0.19, (0.75, -0.25, -0.05), 14, 8)
paw_br.scale = (1.0, 1.35, 0.50)
apply(paw_br)
set_mat(paw_br, fur)
parts.append(paw_br)

# =========================================================
# CAUDA CURTA
# =========================================================
tail1 = cylinder("Tail1", 0.11, 0.40, (0, -1.25, 1.05), 12)
tail1.rotation_euler = (math.radians(55), 0, 0)
apply(tail1)
set_mat(tail1, fur)
parts.append(tail1)

tail2 = cylinder("Tail2", 0.08, 0.30, (0, -1.48, 0.85), 10)
tail2.rotation_euler = (math.radians(35), 0, 0)
apply(tail2)
set_mat(tail2, fur)
parts.append(tail2)

tail_tip = sphere("TailTip", 0.09, (0, -1.60, 0.72), 10, 6)
set_mat(tail_tip, fur)
parts.append(tail_tip)

# =========================================================
# Finaliza
# =========================================================
smilodon = join(parts, "Smilodon")
smooth(smilodon)

bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')

min_z = min((smilodon.matrix_world @ Vector(v.co)).z for v in smilodon.data.vertices)
smilodon.location.z -= min_z
apply(smilodon)

bpy.ops.object.select_all(action='DESELECT')
smilodon.select_set(True)
bpy.context.view_layer.objects.active = smilodon
