import bpy
import math

# Limpar cena
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# ========== MATERIAIS ==========
def make_mat(name, color, roughness=0.45):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat

mat_orange = make_mat("Orange", (0.95, 0.45, 0.12))
mat_white  = make_mat("White",  (0.95, 0.92, 0.88), 0.35)
mat_black  = make_mat("Black",  (0.05, 0.05, 0.05), 0.3)
mat_pink   = make_mat("Pink",   (0.9, 0.55, 0.55), 0.4)

# ========== CORPO ==========
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.55, location=(0, 0, 0.7), segments=24, ring_count=16)
body = bpy.context.active_object
body.name = "Body"
body.scale = (1.15, 0.75, 0.85)
body.data.materials.append(mat_orange)

# ========== CABEÇA ==========
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.42, location=(0.55, 0, 1.15), segments=24, ring_count=16)
head = bpy.context.active_object
head.name = "Head"
head.scale = (1.0, 0.95, 0.9)
head.data.materials.append(mat_orange)

# ========== FOCINHO (branco) ==========
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.22, location=(0.85, 0, 1.0), segments=16, ring_count=12)
muzzle = bpy.context.active_object
muzzle.name = "Muzzle"
muzzle.scale = (1.1, 0.85, 0.7)
muzzle.data.materials.append(mat_white)

# ========== NARIZ ==========
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(1.05, 0, 1.02), segments=12, ring_count=8)
nose = bpy.context.active_object
nose.name = "Nose"
nose.data.materials.append(mat_black)

# ========== OLHOS ==========
for side in [0.12, -0.12]:
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.08, location=(0.75, side, 1.25), segments=12, ring_count=8)
    eye = bpy.context.active_object
    eye.name = f"Eye_{side}"
    eye.data.materials.append(mat_black)
    
    # Brilho do olho
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.03, location=(0.81, side + 0.02, 1.28), segments=8, ring_count=6)
    shine = bpy.context.active_object
    shine.data.materials.append(mat_white)

# ========== ORELHAS ==========
for side in [0.22, -0.22]:
    bpy.ops.mesh.primitive_cone_add(radius1=0.16, depth=0.38, location=(0.45, side, 1.55), vertices=8)
    ear = bpy.context.active_object
    ear.name = f"Ear_{side}"
    ear.rotation_euler = (math.radians(15 if side > 0 else -15), math.radians(20), 0)
    ear.data.materials.append(mat_orange)
    
    # Interior rosa da orelha
    bpy.ops.mesh.primitive_cone_add(radius1=0.09, depth=0.28, location=(0.48, side, 1.52), vertices=8)
    inner = bpy.context.active_object
    inner.rotation_euler = ear.rotation_euler
    inner.data.materials.append(mat_pink)

# ========== BARRIGA BRANCA ==========
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.38, location=(0.1, 0, 0.55), segments=16, ring_count=12)
belly = bpy.context.active_object
belly.name = "Belly"
belly.scale = (0.9, 0.7, 0.85)
belly.data.materials.append(mat_white)

# ========== PATAS ==========
leg_positions = [
    (0.35,  0.28, 0.25),
    (0.35, -0.28, 0.25),
    (-0.25, 0.28, 0.25),
    (-0.25,-0.28, 0.25),
]

for i, pos in enumerate(leg_positions):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.09, depth=0.45, location=pos, vertices=12)
    leg = bpy.context.active_object
    leg.name = f"Leg_{i}"
    leg.data.materials.append(mat_orange)
    
    # Ponta preta da pata
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.1, location=(pos[0], pos[1], 0.05), segments=10, ring_count=8)
    paw = bpy.context.active_object
    paw.name = f"Paw_{i}"
    paw.scale = (1.1, 1.3, 0.6)
    paw.data.materials.append(mat_black)

# ========== CAUDA ==========
bpy.ops.mesh.primitive_cone_add(radius1=0.22, depth=0.85, location=(-0.7, 0, 0.75), vertices=12)
tail = bpy.context.active_object
tail.name = "Tail"
tail.rotation_euler = (0, math.radians(55), 0)
tail.data.materials.append(mat_orange)

# Ponta branca da cauda
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.18, location=(-1.15, 0, 1.05), segments=12, ring_count=8)
tip = bpy.context.active_object
tip.name = "TailTip"
tip.data.materials.append(mat_white)

# ========== SUAVIZAR TUDO ==========
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH':
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.shade_smooth()
        mod = obj.modifiers.new("Subdiv", 'SUBSURF')
        mod.levels = 1
        mod.render_levels = 1

# ========== LUZ E CÂMERA ==========
bpy.ops.object.light_add(type='SUN', location=(3, -2, 6))
sun = bpy.context.active_object
sun.data.energy = 3.5

bpy.ops.object.light_add(type='AREA', location=(-2, 3, 4))
area = bpy.context.active_object
area.data.energy = 200

bpy.ops.object.camera_add(location=(3.2, -2.8, 2.2))
cam = bpy.context.active_object
cam.rotation_euler = (math.radians(65), 0, math.radians(50))
bpy.context.scene.camera = cam

print("Raposa laranja criada com sucesso!")
