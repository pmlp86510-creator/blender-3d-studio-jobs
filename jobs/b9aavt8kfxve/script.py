import bpy
import math

# Limpar cena
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def make_mat(name, color, roughness=0.4):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat

mat_orange = make_mat("Orange", (0.95, 0.42, 0.10))
mat_white  = make_mat("White",  (0.96, 0.93, 0.90), 0.3)
mat_black  = make_mat("Black",  (0.04, 0.04, 0.04), 0.25)
mat_pink   = make_mat("Pink",   (0.92, 0.55, 0.55), 0.35)

# ========== CORPO (mais alongado) ==========
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.48, location=(0, 0, 0.72), segments=28, ring_count=18)
body = bpy.context.active_object
body.name = "Body"
body.scale = (1.35, 0.72, 0.82)
body.data.materials.append(mat_orange)

# ========== CABEÇA ==========
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.40, location=(0.62, 0, 1.22), segments=28, ring_count=18)
head = bpy.context.active_object
head.name = "Head"
head.scale = (1.05, 0.95, 0.92)
head.data.materials.append(mat_orange)

# ========== FOCINHO ==========
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.20, location=(0.95, 0, 1.05), segments=18, ring_count=14)
muzzle = bpy.context.active_object
muzzle.name = "Muzzle"
muzzle.scale = (1.25, 0.80, 0.65)
muzzle.data.materials.append(mat_white)

# ========== NARIZ ==========
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.065, location=(1.18, 0, 1.06), segments=12, ring_count=8)
nose = bpy.context.active_object
nose.name = "Nose"
nose.data.materials.append(mat_black)

# ========== OLHOS ==========
for side in [0.13, -0.13]:
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.075, location=(0.82, side, 1.32), segments=12, ring_count=8)
    eye = bpy.context.active_object
    eye.name = f"Eye_{side}"
    eye.data.materials.append(mat_black)
    
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.028, location=(0.88, side + 0.015, 1.35), segments=8, ring_count=6)
    shine = bpy.context.active_object
    shine.data.materials.append(mat_white)

# ========== ORELHAS (mais altas e inclinadas) ==========
for side, rot_y in [(0.20, 18), (-0.20, -18)]:
    bpy.ops.mesh.primitive_cone_add(radius1=0.15, depth=0.42, location=(0.48, side, 1.68), vertices=10)
    ear = bpy.context.active_object
    ear.name = f"Ear_{side}"
    ear.rotation_euler = (math.radians(12 if side > 0 else -12), math.radians(rot_y), 0)
    ear.data.materials.append(mat_orange)
    
    bpy.ops.mesh.primitive_cone_add(radius1=0.08, depth=0.30, location=(0.51, side, 1.64), vertices=8)
    inner = bpy.context.active_object
    inner.rotation_euler = ear.rotation_euler
    inner.data.materials.append(mat_pink)

# ========== BARRIGA ==========
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.36, location=(0.15, 0, 0.55), segments=18, ring_count=14)
belly = bpy.context.active_object
belly.name = "Belly"
belly.scale = (1.0, 0.68, 0.80)
belly.data.materials.append(mat_white)

# ========== PATAS (mais longas) ==========
leg_data = [
    (0.38,  0.26, 0.32, 0.48),  # frente
    (0.38, -0.26, 0.32, 0.48),
    (-0.32, 0.26, 0.32, 0.48),  # traseira
    (-0.32,-0.26, 0.32, 0.48),
]

for i, (x, y, z, depth) in enumerate(leg_data):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.085, depth=depth, location=(x, y, z), vertices=12)
    leg = bpy.context.active_object
    leg.name = f"Leg_{i}"
    leg.data.materials.append(mat_orange)
    
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.095, location=(x, y, 0.06), segments=10, ring_count=8)
    paw = bpy.context.active_object
    paw.name = f"Paw_{i}"
    paw.scale = (1.15, 1.35, 0.55)
    paw.data.materials.append(mat_black)

# ========== CAUDA (melhor posicionada + ponta colada) ==========
bpy.ops.mesh.primitive_cone_add(radius1=0.20, depth=0.95, location=(-0.78, 0, 0.85), vertices=14)
tail = bpy.context.active_object
tail.name = "Tail"
tail.rotation_euler = (0, math.radians(48), 0)
tail.data.materials.append(mat_orange)

# Ponta branca — posição calculada no eixo da cauda
tip_x = -0.78 - math.sin(math.radians(48)) * 0.55
tip_z = 0.85 + math.cos(math.radians(48)) * 0.55
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.17, location=(tip_x, 0, tip_z), segments=14, ring_count=10)
tip = bpy.context.active_object
tip.name = "TailTip"
tip.data.materials.append(mat_white)

# ========== SUAVIZAR ==========
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH':
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.shade_smooth()
        mod = obj.modifiers.new("Subdiv", 'SUBSURF')
        mod.levels = 1
        mod.render_levels = 1

# ========== LUZ + CÂMERA ==========
bpy.ops.object.light_add(type='SUN', location=(4, -3, 7))
bpy.context.active_object.data.energy = 3.8

bpy.ops.object.light_add(type='AREA', location=(-3, 4, 5))
bpy.context.active_object.data.energy = 250

bpy.ops.object.camera_add(location=(3.5, -3.0, 2.3))
cam = bpy.context.active_object
cam.rotation_euler = (math.radians(62), 0, math.radians(48))
bpy.context.scene.camera = cam

print("Raposa v2 pronta!")
