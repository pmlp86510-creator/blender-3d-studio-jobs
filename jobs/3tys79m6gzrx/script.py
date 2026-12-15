import bpy
import math

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def make_mat(name, color, roughness=0.4):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat

mat_orange = make_mat("Orange", (0.95, 0.40, 0.08))
mat_white  = make_mat("White",  (0.97, 0.94, 0.90), 0.3)
mat_black  = make_mat("Black",  (0.03, 0.03, 0.03), 0.25)
mat_pink   = make_mat("Pink",   (0.92, 0.52, 0.52), 0.35)

# CORPO alongado
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.46, location=(0, 0, 0.70), segments=28, ring_count=18)
body = bpy.context.active_object
body.name = "Body"
body.scale = (1.40, 0.70, 0.80)
body.data.materials.append(mat_orange)

# CABEÇA
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.38, location=(0.68, 0, 1.20), segments=28, ring_count=18)
head = bpy.context.active_object
head.name = "Head"
head.scale = (1.08, 0.95, 0.92)
head.data.materials.append(mat_orange)

# FOCINHO
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.18, location=(1.02, 0, 1.05), segments=18, ring_count=14)
muzzle = bpy.context.active_object
muzzle.name = "Muzzle"
muzzle.scale = (1.30, 0.78, 0.62)
muzzle.data.materials.append(mat_white)

# NARIZ
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=(1.24, 0, 1.05), segments=12, ring_count=8)
nose = bpy.context.active_object
nose.name = "Nose"
nose.data.materials.append(mat_black)

# OLHOS
for side in [0.125, -0.125]:
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(0.88, side, 1.30), segments=12, ring_count=8)
    eye = bpy.context.active_object
    eye.data.materials.append(mat_black)
    
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.025, location=(0.94, side + 0.012, 1.33), segments=8, ring_count=6)
    shine = bpy.context.active_object
    shine.data.materials.append(mat_white)

# ORELHAS
for side, rot in [(0.18, 15), (-0.18, -15)]:
    bpy.ops.mesh.primitive_cone_add(radius1=0.14, depth=0.40, location=(0.52, side, 1.65), vertices=10)
    ear = bpy.context.active_object
    ear.rotation_euler = (math.radians(10 if side > 0 else -10), math.radians(rot), 0)
    ear.data.materials.append(mat_orange)
    
    bpy.ops.mesh.primitive_cone_add(radius1=0.07, depth=0.28, location=(0.55, side, 1.62), vertices=8)
    inner = bpy.context.active_object
    inner.rotation_euler = ear.rotation_euler
    inner.data.materials.append(mat_pink)

# BARRIGA
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.34, location=(0.18, 0, 0.52), segments=18, ring_count=14)
belly = bpy.context.active_object
belly.scale = (1.05, 0.65, 0.78)
belly.data.materials.append(mat_white)

# PATAS mais longas
for i, (x, y) in enumerate([(0.40, 0.24), (0.40, -0.24), (-0.35, 0.24), (-0.35, -0.24)]):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.08, depth=0.52, location=(x, y, 0.30), vertices=12)
    leg = bpy.context.active_object
    leg.data.materials.append(mat_orange)
    
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(x, y, 0.05), segments=10, ring_count=8)
    paw = bpy.context.active_object
    paw.scale = (1.15, 1.35, 0.5)
    paw.data.materials.append(mat_black)

# CAUDA + PONTA (com parent para ficar colada)
bpy.ops.mesh.primitive_cone_add(radius1=0.18, depth=0.90, location=(-0.82, 0, 0.82), vertices=14)
tail = bpy.context.active_object
tail.name = "Tail"
tail.rotation_euler = (0, math.radians(50), 0)
tail.data.materials.append(mat_orange)

# Cria a ponta no local do cone (antes de rotacionar) e parenta
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, location=(-0.82, 0, 0.82 - 0.50), segments=14, ring_count=10)
tip = bpy.context.active_object
tip.name = "TailTip"
tip.data.materials.append(mat_white)

# Parent: a ponta segue a rotação da cauda
tip.parent = tail
# Ajusta a posição local da ponta para a extremidade do cone
tip.location = (0, 0, -0.50)  # local space (eixo Z do cone)

# SUAVIZAR
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH':
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.shade_smooth()
        mod = obj.modifiers.new("Subdiv", 'SUBSURF')
        mod.levels = 1
        mod.render_levels = 1

# LUZ + CÂMERA
bpy.ops.object.light_add(type='SUN', location=(4, -3, 7))
bpy.context.active_object.data.energy = 3.8
bpy.ops.object.light_add(type='AREA', location=(-3, 4, 5))
bpy.context.active_object.data.energy = 250

bpy.ops.object.camera_add(location=(3.6, -3.1, 2.4))
cam = bpy.context.active_object
cam.rotation_euler = (math.radians(62), 0, math.radians(48))
bpy.context.scene.camera = cam

print("Raposa v3 - ponta da cauda parentada!")
