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
mat_pink   = make_mat("Pink",   (0.92, 0.55, 0.55), 0.4)

# ===== CORPO =====
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.58, location=(0, 0, 0.72), segments=32, ring_count=20)
body = bpy.context.active_object
body.name = "Body"
body.scale = (1.25, 0.78, 0.88)
body.data.materials.append(mat_orange)

# ===== CABEÇA =====
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.44, location=(0.62, 0, 1.22), segments=32, ring_count=20)
head = bpy.context.active_object
head.name = "Head"
head.scale = (1.05, 0.98, 0.92)
head.data.materials.append(mat_orange)

# ===== FOCINHO =====
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.24, location=(0.95, 0, 1.05), segments=24, ring_count=16)
muzzle = bpy.context.active_object
muzzle.name = "Muzzle"
muzzle.scale = (1.15, 0.88, 0.72)
muzzle.data.materials.append(mat_white)

# ===== NARIZ =====
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.065, location=(1.18, 0, 1.06), segments=16, ring_count=12)
nose = bpy.context.active_object
nose.name = "Nose"
nose.data.materials.append(mat_black)

# ===== OLHOS (melhor posicionados) =====
for side in [0.15, -0.15]:
    # Olho
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(0.82, side, 1.32), segments=16, ring_count=12)
    eye = bpy.context.active_object
    eye.name = f"Eye_{side}"
    eye.scale = (0.7, 1.0, 1.0)
    eye.data.materials.append(mat_black)
    
    # Brilho
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035, location=(0.87, side*0.85 + 0.025, 1.355), segments=12, ring_count=8)
    shine = bpy.context.active_object
    shine.data.materials.append(mat_white)

# ===== ORELHAS =====
for side in [0.24, -0.24]:
    bpy.ops.mesh.primitive_cone_add(radius1=0.15, depth=0.42, location=(0.48, side, 1.62), vertices=12)
    ear = bpy.context.active_object
    ear.name = f"Ear_{side}"
    ear.rotation_euler = (math.radians(12 if side > 0 else -12), math.radians(18), math.radians(side*8))
    ear.data.materials.append(mat_orange)
    
    # Interior
    bpy.ops.mesh.primitive_cone_add(radius1=0.085, depth=0.32, location=(0.51, side, 1.58), vertices=10)
    inner = bpy.context.active_object
    inner.rotation_euler = ear.rotation_euler
    inner.data.materials.append(mat_pink)

# ===== BARRIGA =====
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.40, location=(0.12, 0, 0.55), segments=24, ring_count=16)
belly = bpy.context.active_object
belly.name = "Belly"
belly.scale = (0.95, 0.72, 0.88)
belly.data.materials.append(mat_white)

# ===== PEScoço (conexão) =====
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.28, location=(0.32, 0, 1.0), segments=20, ring_count=14)
neck = bpy.context.active_object
neck.name = "Neck"
neck.scale = (1.1, 0.9, 0.85)
neck.data.materials.append(mat_orange)

# ===== PATAS =====
leg_data = [
    (0.38,  0.30, 0.28),
    (0.38, -0.30, 0.28),
    (-0.28, 0.30, 0.28),
    (-0.28,-0.30, 0.28),
]

for i, pos in enumerate(leg_data):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.095, depth=0.48, location=pos, vertices=14)
    leg = bpy.context.active_object
    leg.name = f"Leg_{i}"
    leg.data.materials.append(mat_orange)
    
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.105, location=(pos[0], pos[1], 0.06), segments=12, ring_count=10)
    paw = bpy.context.active_object
    paw.name = f"Paw_{i}"
    paw.scale = (1.15, 1.35, 0.55)
    paw.data.materials.append(mat_black)

# ===== CAUDA (mais volumosa) =====
bpy.ops.mesh.primitive_cone_add(radius1=0.26, depth=0.95, location=(-0.78, 0, 0.78), vertices=16)
tail = bpy.context.active_object
tail.name = "Tail"
tail.rotation_euler = (0, math.radians(48), 0)
tail.data.materials.append(mat_orange)

# Ponta branca
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.20, location=(-1.28, 0, 1.12), segments=16, ring_count=12)
tip = bpy.context.active_object
tip.name = "TailTip"
tip.data.materials.append(mat_white)

# ===== SUAVIZAR + SUBDIV =====
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH':
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.shade_smooth()
        mod = obj.modifiers.new("Subdiv", 'SUBSURF')
        mod.levels = 2
        mod.render_levels = 2

# ===== LUZ + CÂMERA =====
bpy.ops.object.light_add(type='SUN', location=(4, -3, 7))
bpy.context.active_object.data.energy = 3.8

bpy.ops.object.light_add(type='AREA', location=(-3, 4, 5))
bpy.context.active_object.data.energy = 250

bpy.ops.object.camera_add(location=(3.5, -3.0, 2.4))
cam = bpy.context.active_object
cam.rotation_euler = (math.radians(62), 0, math.radians(48))
bpy.context.scene.camera = cam

print("Raposa v2 criada!")
