import bpy
from mathutils import Vector

# CACHORRO 3D ORGANICO ANIMADO - Blender 4.2+

# Limpar cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# Materiais
def material(nome, cor, rugosidade=0.65):
    mat = bpy.data.materials.new(nome)
    mat.diffuse_color = (*cor, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*cor, 1)
    bsdf.inputs["Roughness"].default_value = rugosidade
    return mat

pelo = material("Pelagem caramelo", (0.48, 0.23, 0.095))
escuro = material("Olhos e nariz", (0.025, 0.012, 0.009), 0.3)
creme = material("Regiao clara do focinho", (0.78, 0.57, 0.34))

# Corpo continuo com metaballs
mb = bpy.data.metaballs.new("Cachorro_Organico")
mb.resolution = 0.055
mb.render_resolution = 0.035
mb.threshold = 0.62
body = bpy.data.objects.new("Corpo_Organico", mb)
bpy.context.collection.objects.link(body)

def forma(pos, dimensoes):
    e = mb.elements.new()
    e.type = "ELLIPSOID"
    e.co = pos
    maior = max(dimensoes)
    e.radius = maior
    e.size_x = dimensoes[0] / maior
    e.size_y = dimensoes[1] / maior
    e.size_z = dimensoes[2] / maior
    return e

# Tronco, peito e pescoco
forma((0.00, 0, 1.43), (1.12, 0.39, 0.43))
forma((-0.62, 0, 1.43), (0.56, 0.40, 0.45))
forma((0.55, 0, 1.48), (0.56, 0.41, 0.49))
forma((0.62, 0, 1.61), (0.42, 0.34, 0.48))
forma((0.91, 0, 1.78), (0.34, 0.30, 0.42))

# Cabeca, bochechas, focinho e orelhas
forma((1.15, 0, 1.98), (0.39, 0.33, 0.36))
forma((1.32, 0, 1.88), (0.31, 0.29, 0.27))
forma((1.53, 0, 1.79), (0.34, 0.235, 0.18))
forma((1.48, 0, 1.69), (0.23, 0.20, 0.105))
for lado in (-1, 1):
    forma((1.20, lado * 0.20, 1.79), (0.20, 0.15, 0.19))
    forma((1.02, lado * 0.235, 2.25), (0.15, 0.125, 0.30))

# Patas
for x, traseira in ((0.66, False), (-0.68, True)):
    for lado in (-1, 1):
        y = lado * 0.27
        if traseira:
            forma((x - 0.04, y, 0.94), (0.23, 0.18, 0.34))
        forma((x, y, 0.83), (0.16, 0.145, 0.43))
        forma((x, y, 0.43), (0.125, 0.12, 0.29))
        forma((x + 0.055, y, 0.145), (0.21, 0.17, 0.14))

# Cauda
forma((-1.00, 0, 1.58), (0.27, 0.19, 0.19))
forma((-1.22, 0, 1.48), (0.23, 0.15, 0.16))
forma((-1.39, 0, 1.32), (0.19, 0.12, 0.14))
forma((-1.48, 0, 1.13), (0.13, 0.105, 0.13))

# Converter e unir a malha
bpy.context.view_layer.objects.active = body
body.select_set(True)
bpy.ops.object.convert(target="MESH")
dog = bpy.context.object
dog.name = "CACHORRO_3D"

remesh = dog.modifiers.new("Uniao_Organica", "REMESH")
remesh.mode = "VOXEL"
remesh.voxel_size = 0.035
bpy.context.view_layer.objects.active = dog
bpy.ops.object.modifier_apply(modifier=remesh.name)

smooth = dog.modifiers.new("Suavizacao", "SMOOTH")
smooth.factor = 1.25
smooth.iterations = 5
bpy.ops.object.modifier_apply(modifier=smooth.name)

for face in dog.data.polygons:
    face.use_smooth = True

dog.data.materials.append(pelo)
dog.data.materials.append(escuro)
dog.data.materials.append(creme)

def distancia(a, b):
    return (Vector(a) - Vector(b)).length

olhos = [(1.34, -0.276, 2.045), (1.34, 0.276, 2.045)]
for face in dog.data.polygons:
    p = face.center
    face.material_index = 0
    if any(distancia(p, olho) < 0.065 for olho in olhos):
        face.material_index = 1
    if distancia(p, (1.79, 0, 1.81)) < 0.09:
        face.material_index = 1
    if distancia(p, (1.53, 0, 1.70)) < 0.08:
        face.material_index = 2

# Esqueleto
arm_data = bpy.data.armatures.new("Esqueleto_Cachorro")
arm = bpy.data.objects.new("RIG_CACHORRO", arm_data)
bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
dog.select_set(False)
bpy.ops.object.mode_set(mode="EDIT")

def osso(nome, inicio, fim, pai=None):
    b = arm_data.edit_bones.new(nome)
    b.head = inicio
    b.tail = fim
    if pai:
        b.parent = arm_data.edit_bones.get(pai)
    return b

osso("Root", (0, 0, 0.65), (0, 0, 1.15))
osso("Spine", (-0.85, 0, 1.43), (0.65, 0, 1.48), "Root")
osso("Neck", (0.55, 0, 1.49), (1.00, 0, 1.82), "Spine")
osso("Head", (1.00, 0, 1.82), (1.48, 0, 1.88), "Neck")
osso("Tail", (-0.90, 0, 1.52), (-1.48, 0, 1.15), "Spine")

for nome, x, y in (
    ("Front_L", 0.66, -0.27), ("Front_R", 0.66, 0.27),
    ("Back_L", -0.68, -0.27), ("Back_R", -0.68, 0.27)
):
    osso(nome, (x, y, 1.20), (x, y, 0.13), "Spine")

bpy.ops.object.mode_set(mode="OBJECT")

# Pesos automaticos
dog.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type="ARMATURE_AUTO")

# Animacao de caminhada em ciclo
arm.animation_data_create()
for pb in arm.pose.bones:
    pb.rotation_mode = "XYZ"

passos = [(1, 0.28), (7, -0.28), (13, 0.28), (19, -0.28), (25, 0.28)]
grupos = {"Front_L": 1, "Back_R": 1, "Front_R": -1, "Back_L": -1}

for nome, fase in grupos.items():
    pb = arm.pose.bones.get(nome)
    if pb:
        for frame, angulo in passos:
            pb.rotation_euler[1] = angulo * fase
            pb.keyframe_insert(data_path="rotation_euler", frame=frame, group="Caminhada")

spine = arm.pose.bones.get("Spine")
if spine:
    for frame, altura in ((1, 0.0), (7, 0.035), (13, 0.0), (19, 0.035), (25, 0.0)):
        spine.location.z = altura
        spine.keyframe_insert(data_path="location", frame=frame, group="Corpo")

if arm.animation_data and arm.animation_data.action:
    for fc in arm.animation_data.action.fcurves:
        for key in fc.keyframe_points:
            key.interpolation = "BEZIER"
        fc.modifiers.new("CYCLES")

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 24
scene.render.fps = 24
scene.frame_set(1)

bpy.ops.object.select_all(action="DESELECT")
dog.select_set(True)
bpy.context.view_layer.objects.active = dog

print("CACHORRO 3D CRIADO - malha organica, materiais, rig e caminhada.")
