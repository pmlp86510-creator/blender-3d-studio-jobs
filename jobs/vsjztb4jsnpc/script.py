import bpy
import math
from mathutils import Vector

# RAPOSA LARANJA 3D - Script gerador para Blender (bpy)
# Cria um personagem quadrupede com volumes principais fundidos por voxel remesh,
# detalhes faciais, cauda volumosa, pelos em tufos e iluminacao de estudio.
# Inclui armature e ciclo de caminhada com pecas vinculadas aos ossos.
# Nota: tronco e cranio agora possuem superficies fundidas e suaves. Patas, rosto,
# cauda e detalhes ainda usam pecas separadas parentadas aos ossos; nao e skinning
# completo por pesos, nem substitui retopologia e pintura de pesos manual.
# O script NAO salva nem exporta arquivos: o site pode gerar BLEND/GLB/FBX/OBJ.

# ------------------------------------------------------------
# 1. LIMPAR A CENA
# ------------------------------------------------------------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                   bpy.data.cameras, bpy.data.lights):
    # Remove datablocks sem usuarios para deixar a cena limpa.
    for datablock in list(datablocks):
        if datablock.users == 0:
            datablocks.remove(datablock)

# ------------------------------------------------------------
# 2. CONFIGURACAO GERAL
# ------------------------------------------------------------
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 48
scene.render.resolution_x = 1400
scene.render.resolution_y = 1100
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.world.color = (0.025, 0.025, 0.03)
scene.view_settings.view_transform = "AgX"

# O personagem olha para -Y; Z e para cima.
# Colecoes organizam o modelo para facilitar edicao.
def make_collection(name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col

COL_BODY = make_collection("RAPOSA | Corpo")
COL_HEAD = make_collection("RAPOSA | Cabeca e rosto")
COL_LEGS = make_collection("RAPOSA | Patas")
COL_TAIL = make_collection("RAPOSA | Cauda")
COL_FUR = make_collection("RAPOSA | Tufos de pelo")
COL_STAGE = make_collection("ESTUDIO | Luzes e camera")

CURRENT_COLLECTION = COL_BODY

def move_to_collection(obj, collection=None):
    collection = collection or CURRENT_COLLECTION
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)
    return obj

# ------------------------------------------------------------
# 3. MATERIAIS
# ------------------------------------------------------------
def make_mat(name, color, roughness=0.72, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat

orange = make_mat("Pelo | Laranja queimado", (0.82, 0.19, 0.035))
orange_light = make_mat("Pelo | Laranja dourado", (1.0, 0.34, 0.055))
orange_dark = make_mat("Pelo | Sombra laranja", (0.38, 0.075, 0.018))
cream = make_mat("Pelo | Creme branco", (0.92, 0.86, 0.73))
cream_light = make_mat("Pelo | Creme claro", (1.0, 0.95, 0.86))
dark = make_mat("Patas e pontas | Marrom escuro", (0.075, 0.038, 0.026))
inner_ear = make_mat("Orelha | Interior rosado", (0.48, 0.13, 0.10))
black = make_mat("Nariz e pupilas | Preto", (0.012, 0.008, 0.007), 0.22)
eye_gold = make_mat("Olhos | Âmbar", (0.95, 0.42, 0.035), 0.24)
white = make_mat("Olhos | Brilho", (1.0, 1.0, 0.96), 0.12)
paw_pad = make_mat("Almofadas das patas", (0.16, 0.075, 0.055))

# ------------------------------------------------------------
# 4. FUNCOES DE MODELAGEM
# ------------------------------------------------------------
def uv_sphere(name, location, scale, material, collection=None, segments=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        obj.data.materials.append(material)
    for p in obj.data.polygons:
        p.use_smooth = True
    move_to_collection(obj, collection)
    return obj

def cone_between(name, base, tip, radius, material, collection=None, vertices=24, radius2=0.015):
    base = Vector(base)
    tip = Vector(tip)
    direction = tip - base
    mid = (base + tip) * 0.5
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius, radius2=radius2,
                                   depth=direction.length, location=mid)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    if material:
        obj.data.materials.append(material)
    bevel = obj.modifiers.new("Bordas suaves", "BEVEL")
    bevel.width = min(radius * 0.18, 0.035)
    bevel.segments = 3
    obj.modifiers.new("Normais suaves", "WEIGHTED_NORMAL")
    move_to_collection(obj, collection)
    return obj

def curve_tube(name, points, bevel_depth, material, collection=None, resolution=12):
    curve = bpy.data.curves.new(name + " | Curva", "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 16
    curve.bevel_depth = bevel_depth
    curve.bevel_resolution = 4
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points)-1)
    for bp, co in zip(spline.bezier_points, points):
        bp.co = co
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, curve)
    (collection or CURRENT_COLLECTION).objects.link(obj)
    if material:
        obj.data.materials.append(material)
    return obj

def add_fur_tuft(name, start, end, radius, material, collection=COL_FUR):
    return cone_between(name, start, end, radius, material, collection, vertices=12, radius2=0.002)

def fuse_organic_parts(name, parts, voxel_size=0.035, smooth_iterations=4):
    """Une volumes sobrepostos em uma superficie organica continua."""
    bpy.ops.object.select_all(action="DESELECT")
    for part in parts:
        part.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = parts[0]
    obj.name = name
    remesh = obj.modifiers.new("Uniao organica | voxel", "REMESH")
    remesh.mode = "VOXEL"
    remesh.voxel_size = voxel_size
    remesh.use_smooth_shade = True
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=remesh.name)
    smooth = obj.modifiers.new("Suavizacao da superficie", "SMOOTH")
    smooth.factor = 1.15
    smooth.iterations = smooth_iterations
    bpy.ops.object.modifier_apply(modifier=smooth.name)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj

# ------------------------------------------------------------
# 5. CORPO E PESCOCO
# ------------------------------------------------------------
CURRENT_COLLECTION = COL_BODY
body = uv_sphere("Tronco principal", (0, 0.12, 1.02), (0.43, 0.78, 0.39), orange)
rump = uv_sphere("Quadril", (0, 0.60, 1.04), (0.42, 0.40, 0.39), orange_light)
shoulder = uv_sphere("Ombros", (0, -0.38, 1.08), (0.39, 0.39, 0.43), orange)
neck = uv_sphere("Pescoço", (0, -0.55, 1.22), (0.31, 0.34, 0.43), orange)
chest = uv_sphere("Peito branco", (0, -0.73, 1.02), (0.285, 0.20, 0.39), cream)
belly = uv_sphere("Barriga creme", (0, 0.03, 0.76), (0.31, 0.48, 0.16), cream)

# Funde tronco, quadril, ombros e pescoco em uma unica silhueta organica.
# Isso elimina o aspecto de esferas apenas encostadas umas nas outras.
body = fuse_organic_parts("Tronco principal", [body, rump, shoulder, neck],
                          voxel_size=0.032, smooth_iterations=5)

# Camada de pelos compridos no peito, orientados para baixo.
for i in range(9):
    x = -0.19 + i * 0.047
    z = 1.18 - 0.025 * abs(i-4)
    add_fur_tuft("Ponta de pelo do peito %02d" % i,
                 (x, -0.90, z), (x*1.12, -0.91, z-0.22), 0.045,
                 cream_light if i % 3 == 0 else cream)

# ------------------------------------------------------------
# 6. QUATRO PATAS COM ARTICULACOES E DEDOS
# ------------------------------------------------------------
CURRENT_COLLECTION = COL_LEGS

def make_leg(label, x, y, rear=False):
    # Pernas traseiras com coxa mais cheia e leve angulo.
    if rear:
        uv_sphere(label + " | Coxa", (x, y, 0.88), (0.19, 0.25, 0.29), orange)
        knee = (x + (0.035 if x > 0 else -0.035), y - 0.08, 0.57)
        ankle = (x, y - 0.03, 0.18)
    else:
        uv_sphere(label + " | Ombro", (x, y, 0.91), (0.15, 0.19, 0.25), orange)
        knee = (x, y - 0.015, 0.55)
        ankle = (x, y + 0.01, 0.18)

    upper_mid = ((x + knee[0]) / 2, (y + knee[1]) / 2, 0.72)
    uv_sphere(label + " | Perna superior", upper_mid,
              (0.125, 0.14, 0.25), orange)
    uv_sphere(label + " | Canela", (ankle[0], ankle[1], 0.36),
              (0.095, 0.11, 0.24), dark)
    uv_sphere(label + " | Junta", knee, (0.105, 0.11, 0.12), dark)
    uv_sphere(label + " | Pe", (x, y - 0.075, 0.105), (0.145, 0.20, 0.095), dark)

    # Três dedos visíveis em cada pata.
    for j in range(3):
        toe_x = x + (j-1) * 0.078
        uv_sphere(label + " | Dedo %d" % (j+1),
                  (toe_x, y - 0.205, 0.09), (0.047, 0.085, 0.052), dark, segments=20, rings=12)
        cone_between(label + " | Unha %d" % (j+1),
                     (toe_x, y - 0.265, 0.085),
                     (toe_x, y - 0.315, 0.075), 0.022, cream,
                     vertices=12, radius2=0.003)

make_leg("Pata dianteira esquerda", -0.255, -0.43, False)
make_leg("Pata dianteira direita",  0.255, -0.43, False)
make_leg("Pata traseira esquerda", -0.27, 0.62, True)
make_leg("Pata traseira direita",   0.27, 0.62, True)

# ------------------------------------------------------------
# 7. CABECA, FOCINHO, OLHOS, NARIZ E ORELHAS
# ------------------------------------------------------------
CURRENT_COLLECTION = COL_HEAD
head = uv_sphere("Cabeca laranja", (0, -0.79, 1.48), (0.34, 0.34, 0.34), orange_light)
cheek_l = uv_sphere("Bochecha esquerda", (-0.19, -0.93, 1.39), (0.19, 0.20, 0.19), orange)
cheek_r = uv_sphere("Bochecha direita", (0.19, -0.93, 1.39), (0.19, 0.20, 0.19), orange)

# Integra as bochechas ao cranio para formar uma cabeca menos fragmentada.
head = fuse_organic_parts("Cabeca laranja", [head, cheek_l, cheek_r],
                          voxel_size=0.022, smooth_iterations=4)

# Máscara clara do rosto e focinho projetado para a frente (-Y).
muzzle = uv_sphere("Focinho creme", (0, -1.075, 1.36), (0.225, 0.19, 0.145), cream_light)
jaw = uv_sphere("Mandibula inferior", (0, -1.04, 1.275), (0.18, 0.15, 0.075), cream)
nose = uv_sphere("Nariz preto", (0, -1.245, 1.385), (0.075, 0.055, 0.052), black, segments=24, rings=16)

# Olhos posicionados nas laterais frontais para serem visiveis em 3/4.
for side, label in [(-1, "Esquerdo"), (1, "Direito")]:
    eye = uv_sphere("Olho " + label, (side*0.205, -1.015, 1.535),
                    (0.075, 0.045, 0.085), eye_gold, segments=24, rings=16)
    pupil = uv_sphere("Pupila " + label, (side*0.205, -1.055, 1.535),
                      (0.027, 0.018, 0.061), black, segments=20, rings=12)
    glint = uv_sphere("Reflexo " + label, (side*0.218, -1.073, 1.565),
                      (0.015, 0.012, 0.018), white, segments=16, rings=10)
    # Sobrancelha sutil.
    curve_tube("Sobrancelha " + label,
               [(side*0.14, -1.045, 1.625), (side*0.21, -1.06, 1.65),
                (side*0.28, -1.02, 1.62)], 0.018, orange_dark, COL_HEAD)

# Orelhas triangulares, com interior rosado.
for side, label in [(-1, "Esquerda"), (1, "Direita")]:
    base_x = side * 0.22
    cone_between("Orelha " + label, (base_x, -0.77, 1.66),
                 (side*0.29, -0.73, 2.03), 0.145, orange,
                 COL_HEAD, vertices=32, radius2=0.008)
    cone_between("Interior da orelha " + label,
                 (base_x, -0.895, 1.72), (side*0.285, -0.81, 1.96),
                 0.078, inner_ear, COL_HEAD, vertices=24, radius2=0.003)

# Pelos laterais da face e pequenas pontas nas bochechas.
for side in (-1, 1):
    for i in range(3):
        z = 1.34 - i*0.065
        add_fur_tuft("Tufo da bochecha", (side*0.22, -0.95, z),
                     (side*(0.34 + 0.025*i), -0.91, z-0.025),
                     0.045, orange_light, COL_HEAD)

# Bigodes finos, tres de cada lado.
for side in (-1, 1):
    for i in range(3):
        z = 1.34 + (i-1)*0.035
        curve_tube("Bigode", [(side*0.12, -1.19, z),
                              (side*0.28, -1.20, z+0.015),
                              (side*0.42, -1.16, z+0.045)],
                   0.0035, cream_light, COL_HEAD)

# ------------------------------------------------------------
# 8. CAUDA GRANDE E FOFA COM PONTA BRANCA
# ------------------------------------------------------------
CURRENT_COLLECTION = COL_TAIL

# Uma sequencia de volumes cria a silhueta curva e volumosa da cauda.
tail_parts = [
    ((0, 0.72, 1.18), (0.25, 0.30, 0.27), -18),
    ((0, 1.00, 1.25), (0.31, 0.39, 0.30), -22),
    ((0, 1.30, 1.31), (0.34, 0.43, 0.31), -25),
    ((0, 1.58, 1.34), (0.30, 0.38, 0.27), -28),
    ((0, 1.82, 1.32), (0.22, 0.29, 0.22), -30),
]
for idx, (loc, scale, angle) in enumerate(tail_parts):
    part = uv_sphere("Cauda | Volume %d" % idx, loc, scale,
                     orange_light if idx in (1, 2) else orange, COL_TAIL)
    part.rotation_euler[1] = math.radians(angle)

# Ponta creme, arredondada e bem visivel.
tip = uv_sphere("Cauda | Ponta branca", (0, 2.02, 1.30),
                (0.205, 0.28, 0.205), cream_light, COL_TAIL)
tip.rotation_euler[1] = math.radians(-28)

# Pequenos tufos sobre a cauda para uma silhueta mais organica.
for i in range(13):
    x = -0.22 + (i % 5) * 0.11
    y = 0.95 + (i // 5) * 0.29
    z = 1.40 + 0.06 * math.sin(i*1.7)
    add_fur_tuft("Tufo da cauda %02d" % i, (x, y, z),
                 (x*1.12, y+0.17, z+0.055), 0.065,
                 cream if y > 1.78 else orange_light, COL_TAIL)

# ------------------------------------------------------------
# 9. TUFTOS DE PELO NO CORPO (DETALHE VISUAL)
# ------------------------------------------------------------
CURRENT_COLLECTION = COL_FUR
# Fileiras de pequenos tufos ao longo das costas e flancos.
for side in (-1, 1):
    for i in range(10):
        y = -0.42 + i*0.115
        z = 1.30 + 0.025*math.sin(i)
        add_fur_tuft("Pelo do dorso", (side*0.25, y, z),
                     (side*0.30, y+0.10, z+0.045), 0.035,
                     orange_light if i % 3 else orange)

# Tufos discretos nas laterais do pescoço.
for side in (-1, 1):
    for i in range(5):
        z = 1.37 - i*0.075
        add_fur_tuft("Pelo do pescoço", (side*0.23, -0.68, z),
                     (side*0.30, -0.70, z-0.07), 0.045, cream)

# ------------------------------------------------------------
# 10. CHAO, FUNDO, CAMERA E ILUMINACAO
# ------------------------------------------------------------
CURRENT_COLLECTION = COL_STAGE
# Sem piso ou plano de fundo em geometria: somente o personagem,
# as luzes e a camera. O fundo escuro vem do World do Blender.

def aim_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

def area_light(name, location, power, color, size, target=(0, 0.2, 1.0)):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = power
    light.data.color = color
    light.data.shape = "DISK"
    light.data.size = size
    aim_at(light, target)
    move_to_collection(light, COL_STAGE)
    return light

area_light("Luz principal | softbox", (4.0, -5.0, 6.0), 850, (1.0, 0.78, 0.58), 5.0)
area_light("Luz de preenchimento", (-4.0, -2.0, 3.5), 600, (0.62, 0.76, 1.0), 4.0)
area_light("Luz de recorte", (0.0, 4.0, 4.5), 1000, (1.0, 0.42, 0.16), 3.0)

bpy.ops.object.camera_add(location=(4.0, -6.5, 3.0))
camera = bpy.context.object
camera.name = "Camera | Vista 3-4"
aim_at(camera, (0, 0.35, 1.0))
camera.data.type = "ORTHO"
camera.data.ortho_scale = 4.9
scene.camera = camera
move_to_collection(camera, COL_STAGE)

# Fundo do mundo.
world = bpy.data.worlds.new("Mundo | Estudio escuro") if not bpy.data.worlds else bpy.data.worlds[0]
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.018, 0.020, 0.026, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35

# ------------------------------------------------------------
# 11. RIG PROFISSIONAL COM ARMATURE E CAMINHADA EM LOOP
# ------------------------------------------------------------
# Cria um esqueleto real (Armature), com ossos para tronco, pescoco,
# cabeca, cauda e segmentos das quatro patas. As pecas do personagem
# sao vinculadas aos ossos para que possam ser animadas no Pose Mode.

# Remove pivôs/empties de uma eventual execucao anterior desta secao.
for obj in list(bpy.data.objects):
    if obj.name.endswith("| Pivo de caminhada") or obj.name == "RIG | Raposa":
        bpy.data.objects.remove(obj, do_unlink=True)

# Criar armature no centro do personagem.
arm_data = bpy.data.armatures.new("Armature | Esqueleto da Raposa")
rig = bpy.data.objects.new("RIG | Raposa", arm_data)
COL_STAGE.objects.link(rig)
rig.show_in_front = True
rig.data.display_type = "OCTAHEDRAL"
rig.location = (0, 0, 0)

# Ossos definidos em coordenadas de mundo, pois o armature esta na origem.
bone_defs = {
    "Root": ((0, 0.20, 0.12), (0, 0.20, 0.55), None),
    "Spine": ((0, 0.20, 0.70), (0, -0.35, 1.05), "Root"),
    "Chest": ((0, -0.35, 1.05), (0, -0.60, 1.22), "Spine"),
    "Neck": ((0, -0.60, 1.22), (0, -0.78, 1.43), "Chest"),
    "Head": ((0, -0.78, 1.43), (0, -0.91, 1.72), "Neck"),
    "Tail_01": ((0, 0.60, 1.12), (0, 1.02, 1.25), "Spine"),
    "Tail_02": ((0, 1.02, 1.25), (0, 1.45, 1.33), "Tail_01"),
    "Tail_03": ((0, 1.45, 1.33), (0, 1.95, 1.31), "Tail_02"),
}

# Quatro cadeias de patas: superior, inferior e pe.
leg_bone_specs = [
    ("Front_L", (-0.255, -0.43), ( -0.255, -0.43, 0.91), (-0.255, -0.43, 0.55), (-0.255, -0.50, 0.16)),
    ("Front_R", ( 0.255, -0.43), (  0.255, -0.43, 0.91), ( 0.255, -0.43, 0.55), ( 0.255, -0.50, 0.16)),
    ("Hind_L",  (-0.27,   0.62), ( -0.27,   0.62, 0.88), (-0.235,  0.54, 0.55), (-0.27,   0.54, 0.16)),
    ("Hind_R",  ( 0.27,   0.62), (  0.27,   0.62, 0.88), ( 0.305,  0.54, 0.55), ( 0.27,   0.54, 0.16)),
]
for prefix, xy, hip, knee, paw in leg_bone_specs:
    parent = "Chest" if prefix.startswith("Front") else "Spine"
    bone_defs[prefix + "_Upper"] = (hip, knee, parent)
    bone_defs[prefix + "_Lower"] = (knee, paw, prefix + "_Upper")
    foot_head = paw
    foot_tail = (paw[0], paw[1] - 0.20, max(0.07, paw[2] - 0.015))
    bone_defs[prefix + "_Foot"] = (foot_head, foot_tail, prefix + "_Lower")

bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
edit_bones = arm_data.edit_bones
for bone_name, (head_pos, tail_pos, parent_name) in bone_defs.items():
    bone = edit_bones.new(bone_name)
    bone.head = head_pos
    bone.tail = tail_pos
    bone.use_deform = True
    if parent_name:
        bone.parent = edit_bones.get(parent_name)
        bone.use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")

# Preserva a posicao mundial e vincula cada objeto ao osso apropriado.
def attach_to_bone(obj, bone_name):
    world_matrix = obj.matrix_world.copy()
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    obj.matrix_world = world_matrix

# Tronco e detalhes do torso acompanham a coluna/peito.
body_bone_map = {
    "Tronco principal": "Spine",
    "Peito branco": "Chest",
    "Barriga creme": "Spine",
}
for obj_name, bone_name in body_bone_map.items():
    obj = bpy.data.objects.get(obj_name)
    if obj:
        attach_to_bone(obj, bone_name)

# Cabeça, olhos, orelhas, focinho e bigodes acompanham o osso Head.
for obj in list(COL_HEAD.objects):
    attach_to_bone(obj, "Head")

# Cada parte da pata recebe o osso correspondente.
leg_prefix_map = {
    "Pata dianteira esquerda": "Front_L",
    "Pata dianteira direita": "Front_R",
    "Pata traseira esquerda": "Hind_L",
    "Pata traseira direita": "Hind_R",
}
for label, prefix in leg_prefix_map.items():
    for obj in list(COL_LEGS.objects):
        if not obj.name.startswith(label + " |"):
            continue
        # Classificacao exata para nao confundir "Pe" com "Perna superior".
        if (obj.name.endswith(" | Pe") or "| Dedo " in obj.name or "| Unha " in obj.name):
            bone_name = prefix + "_Foot"
        elif "| Canela" in obj.name or "| Junta" in obj.name:
            bone_name = prefix + "_Lower"
        else:
            # Ombro, coxa e perna superior pertencem ao segmento proximal.
            bone_name = prefix + "_Upper"
        attach_to_bone(obj, bone_name)

# Cauda dividida em tres secoes articuladas.
tail_map = {
    "Cauda | Volume 0": "Tail_01",
    "Cauda | Volume 1": "Tail_01",
    "Cauda | Volume 2": "Tail_02",
    "Cauda | Volume 3": "Tail_03",
    "Cauda | Volume 4": "Tail_03",
    "Cauda | Ponta branca": "Tail_03",
}
for obj_name, bone_name in tail_map.items():
    obj = bpy.data.objects.get(obj_name)
    if obj:
        attach_to_bone(obj, bone_name)
for obj in list(COL_TAIL.objects):
    if obj.name.startswith("Tufo da cauda"):
        attach_to_bone(obj, "Tail_03")

# Tufos de pelo do corpo acompanham Spine; os do pescoco acompanham Neck.
for obj in list(COL_FUR.objects):
    attach_to_bone(obj, "Neck" if "pescoço" in obj.name.lower() else "Spine")

# Criar ciclo de caminhada de 24 quadros.
scene.frame_start = 1
scene.frame_end = 24
scene.render.fps = 24
walk_key_frames = [1, 7, 13, 19, 25]

def pose_bone(name):
    return rig.pose.bones.get(name)

def key_rotation(bone_name, values):
    pb = pose_bone(bone_name)
    if not pb:
        return
    for frame, xyz in zip(walk_key_frames, values):
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = xyz
        pb.keyframe_insert(data_path="rotation_euler", frame=frame, group=bone_name)

# Passo diagonal: dianteira esquerda + traseira direita; depois inverte.
stride = math.radians(25)
for prefix, phase in [("Front_L", 0), ("Hind_R", 0),
                      ("Front_R", math.pi), ("Hind_L", math.pi)]:
    upper_values = []
    lower_values = []
    foot_values = []
    for frame in walk_key_frames:
        a = 2.0 * math.pi * (frame - 1) / 24.0 + phase
        swing = stride * math.sin(a)
        lift = max(0.0, math.cos(a))
        upper_values.append((swing, 0.0, 0.0))
        lower_values.append((math.radians(12) * lift, 0.0, 0.0))
        foot_values.append((-math.radians(8) * lift, 0.0, 0.0))
    key_rotation(prefix + "_Upper", upper_values)
    key_rotation(prefix + "_Lower", lower_values)
    key_rotation(prefix + "_Foot", foot_values)

# Movimento sutil da coluna, peito, pescoco e cabeca.
for bone_name, amplitude in [("Spine", 2.0), ("Chest", 1.3), ("Neck", 1.0), ("Head", 0.7)]:
    values = []
    for frame in walk_key_frames:
        a = 2.0 * math.pi * (frame - 1) / 24.0
        values.append((math.radians(amplitude) * math.sin(a * 2), 0.0, 0.0))
    key_rotation(bone_name, values)

# Cauda faz uma oscilacao lateral progressiva.
for bone_name, amplitude in [("Tail_01", 5), ("Tail_02", 8), ("Tail_03", 11)]:
    values = []
    for frame in walk_key_frames:
        a = 2.0 * math.pi * (frame - 1) / 24.0
        values.append((0.0, 0.0, math.radians(amplitude) * math.sin(a)))
    key_rotation(bone_name, values)

# Eleva e abaixa o root levemente para dar peso ao passo.
root_pb = pose_bone("Root")
if root_pb:
    for frame, lift in [(1, 0.0), (7, 0.025), (13, 0.0), (19, 0.025), (25, 0.0)]:
        root_pb.location = (0.0, 0.0, lift)
        root_pb.keyframe_insert(data_path="location", frame=frame, group="Root")

# Interpolacao suave e repeticao ciclica.
if rig.animation_data and rig.animation_data.action:
    for fcurve in rig.animation_data.action.fcurves:
        for key in fcurve.keyframe_points:
            key.interpolation = "BEZIER"
        cyc = fcurve.modifiers.new("CYCLES")
        cyc.mode_before = "REPEAT"
        cyc.mode_after = "REPEAT"

scene.frame_set(1)

# ------------------------------------------------------------
# 12. SELECAO E VISUALIZACAO FINAL
# ------------------------------------------------------------
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
bpy.context.view_layer.objects.active = body

# Configura a viewport em modo material e enquadra todos os objetos.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_distance = 5.0
            area.spaces.active.region_3d.view_location = (0, 0.35, 1.0)
            area.spaces.active.shading.type = "MATERIAL"

print("Raposa laranja 3D criada. Ajuste a camera ou exporte pelo site.")
