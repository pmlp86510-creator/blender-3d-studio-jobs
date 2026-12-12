import bpy
import math
from mathutils import Vector

# ================================================================
# LUTADOR 3D — MODELO + CICLO DE CAMINHADA
# Blender 3.x / 4.x
#
# TEXTURAS EXTERNAS (PNG/JPG) — NÃO SÃO PROCEDURAIS
# ------------------------------------------------
# O modelo foi preparado para receber mapas de imagem criados fora
# do Blender. Coloque os arquivos na pasta TEXTURES do site e
# selecione-os antes de executar este .py.
#
# SOLICITAÇÃO DE CRIAÇÃO DAS TEXTURAS:
# 1. gi_basecolor.png      : tecido branco/cinza-claro de kimono,
#                            com costuras e desgaste discreto.
# 2. skin_basecolor.png    : textura de pele humana natural.
# 3. hair_basecolor.png    : cabelo preto com mechas discretas.
# 4. red_cloth_basecolor.png: tecido vermelho das luvas e faixa.
# 5. belt_basecolor.png    : tecido preto do cinturão.
#
# Criar imagens PBR em PNG/JPG, sem fundo, sem iluminação embutida,
# sem sombras pintadas e sem padrões repetitivos. A cor deve ser
# apropriada para Base Color. Não gerar nem usar texturas procedurais.
#
# O site deve disponibilizar:
#   TEXTURE_DIR = pasta onde as imagens foram enviadas
#   TEXTURES = dicionário { "nome.png": ... }
#
# Se TEXTURES não existir no ambiente, o script tenta carregar os
# arquivos diretamente de TEXTURE_DIR. Se algum mapa estiver
# ausente, usa apenas uma cor lisa temporária para aquele material.
# ================================================================

import os

# Cena limpa
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.armatures,
                   bpy.data.materials, bpy.data.cameras, bpy.data.lights):
    pass

# Configuração geral
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT' if hasattr(bpy.types, "SceneEEVEE") else 'BLENDER_EEVEE'
scene.render.fps = 24
scene.frame_start = 1
scene.frame_end = 24
scene.render.resolution_x = 1024
scene.render.resolution_y = 1024
scene.render.resolution_percentage = 100
scene.world.color = (0.055, 0.055, 0.055)

# Pasta de texturas fornecida pelo site
try:
    TEXTURE_DIR
except NameError:
    TEXTURE_DIR = bpy.path.abspath("//TEXTURES")

try:
    TEXTURES
except NameError:
    TEXTURES = {}

def load_image_texture(filename):
    """Carrega uma imagem externa. Não cria imagem nem textura procedural."""
    image = TEXTURES.get(filename)
    if image and hasattr(image, "size"):
        return image
    path = os.path.join(TEXTURE_DIR, filename)
    if os.path.isfile(path):
        try:
            return bpy.data.images.load(path, check_existing=True)
        except Exception as exc:
            print("Falha ao carregar textura:", filename, exc)
    print("TEXTURA EXTERNA AUSENTE:", filename,
          "| Envie o PNG/JPG correspondente na área Texturas.")
    return None

def make_material(name, color, image_name=None, roughness=0.72, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    image = load_image_texture(image_name) if image_name else None
    if image:
        tex = nodes.new("ShaderNodeTexImage")
        tex.name = "TEXTURA EXTERNA — " + image_name
        tex.image = image
        tex.interpolation = 'Linear'
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat

MAT_SKIN = make_material("Pele — mapa externo", (0.62, 0.34, 0.22), "skin_basecolor.png", 0.58)
MAT_GI = make_material("Kimono branco — mapa externo", (0.78, 0.77, 0.72), "gi_basecolor.png", 0.88)
MAT_RED = make_material("Tecido vermelho — mapa externo", (0.48, 0.025, 0.025), "red_cloth_basecolor.png", 0.82)
MAT_BELT = make_material("Cinturão preto — mapa externo", (0.025, 0.022, 0.02), "belt_basecolor.png", 0.9)
MAT_HAIR = make_material("Cabelo preto — mapa externo", (0.018, 0.014, 0.012), "hair_basecolor.png", 0.92)
MAT_EYE = make_material("Olhos", (0.018, 0.012, 0.009), None, 0.3)
MAT_MOUTH = make_material("Detalhes do rosto", (0.18, 0.045, 0.035), None, 0.8)

# Coleção do personagem
char_col = bpy.data.collections.new("LUTADOR")
scene.collection.children.link(char_col)

def move_to_character(obj):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    char_col.objects.link(obj)
    return obj

def smooth(obj):
    if obj.type == 'MESH':
        for p in obj.data.polygons:
            p.use_smooth = True

def uv_sphere(name, loc, scale, material, bone=None, segments=24, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    smooth(obj)
    move_to_character(obj)
    if bone:
        obj["attach_bone"] = bone
    return obj

def capsule_between(name, a, b, radius, material, bone=None, radius2=None):
    a, b = Vector(a), Vector(b)
    direction = b - a
    mid = (a + b) * 0.5
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=mid)
    obj = bpy.context.object
    obj.name = name
    obj.scale = (radius, radius if radius2 is None else radius2, direction.length * 0.5 + radius * 0.35)
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = direction.to_track_quat('Z', 'Y')
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    smooth(obj)
    move_to_character(obj)
    if bone:
        obj["attach_bone"] = bone
    return obj

def cube_bevel(name, loc, scale, material, bevel=0.08, bone=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    mod = obj.modifiers.new("Bordas suaves", 'BEVEL')
    mod.width = bevel
    mod.segments = 3
    obj.modifiers.new("Normais", 'WEIGHTED_NORMAL')
    move_to_character(obj)
    if bone:
        obj["attach_bone"] = bone
    return obj

# Armature humanoide
arm_data = bpy.data.armatures.new("Rig_Lutador")
arm = bpy.data.objects.new("RIG_LUTADOR", arm_data)
char_col.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')

bones = {}
def add_bone(name, head, tail, parent=None, connected=False):
    bone = arm_data.edit_bones.new(name)
    bone.head = head
    bone.tail = tail
    if parent:
        bone.parent = bones[parent]
        bone.use_connect = connected
    bones[name] = bone
    return bone

add_bone("root", (0,0,0.95), (0,0,1.05))
add_bone("pelvis", (0,0,1.05), (0,0,1.28), "root")
add_bone("spine", (0,0,1.28), (0,0,1.68), "pelvis", True)
add_bone("chest", (0,0,1.68), (0,0,1.92), "spine", True)
add_bone("neck", (0,0,1.92), (0,0,2.05), "chest", True)
add_bone("head", (0,0,2.05), (0,0,2.34), "neck", True)
for side, s in (("L",-1),("R",1)):
    add_bone("upper_arm."+side, (0,s*0.23,1.83), (0,s*0.43,1.55), "chest")
    add_bone("forearm."+side, (0,s*0.43,1.55), (0,s*0.48,1.30), "upper_arm."+side, True)
    add_bone("hand."+side, (0,s*0.48,1.30), (0,s*0.49,1.18), "forearm."+side, True)
    add_bone("thigh."+side, (0,s*0.13,1.18), (0,s*0.15,0.72), "pelvis")
    add_bone("shin."+side, (0,s*0.15,0.72), (0,s*0.15,0.22), "thigh."+side, True)
    add_bone("foot."+side, (0,s*0.15,0.22), (0,s*0.15+0.18,0.10), "shin."+side, True)

bpy.ops.object.mode_set(mode='OBJECT')
arm.show_in_front = True
arm.display_type = 'WIRE'

# Objetos separados presos aos ossos; isso mantém as articulações legíveis
parts = []
def part(obj, bone):
    parts.append((obj, bone))
    return obj

# Tronco, quadril, pescoço e cabeça
part(uv_sphere("Tronco_Gi", (0,0,1.66), (0.34,0.23,0.48), MAT_GI), "chest")
part(uv_sphere("Peito", (0,-0.015,1.79), (0.36,0.235,0.22), MAT_SKIN), "chest")
part(uv_sphere("Quadril_Gi", (0,0,1.18), (0.34,0.24,0.22), MAT_GI), "pelvis")
part(capsule_between("Gola_Gi", (0,-0.02,1.93), (0,-0.02,1.70), 0.075, MAT_GI), "chest")
part(capsule_between("Pescoço", (0,0,1.91), (0,0,2.08), 0.095, MAT_SKIN), "neck")
part(uv_sphere("Cabeça", (0,-0.015,2.17), (0.17,0.15,0.23), MAT_SKIN), "head")
part(uv_sphere("Cabelo", (0,0.005,2.32), (0.18,0.16,0.12), MAT_HAIR), "head")
# Espinhos simples no cabelo
for i in range(7):
    x = -0.13 + i*0.043
    part(capsule_between("Espinho_Cabelo_%02d"%i, (x,0.01,2.34), (x+0.018,0.0,2.46-(i%3)*0.025), 0.035, MAT_HAIR), "head")
# Olhos e sobrancelhas na face frontal (-Y)
for s in (-1,1):
    part(uv_sphere("Olho", (s*0.065,-0.151,2.20), (0.022,0.012,0.012), MAT_EYE, segments=16, rings=8), "head")
    part(capsule_between("Sobrancelha", (s*0.04,-0.15,2.225), (s*0.09,-0.145,2.23), 0.012, MAT_HAIR), "head")
part(capsule_between("Nariz", (0,-0.15,2.18), (0,-0.17,2.15), 0.018, MAT_SKIN), "head")
part(capsule_between("Boca", (-0.04,-0.145,2.105), (0.04,-0.145,2.105), 0.008, MAT_MOUTH), "head")

# Faixa vermelha e pontas traseiras
part(cube_bevel("Faixa_Cabeca", (0,0,2.285), (0.37,0.30,0.055), MAT_RED, 0.025), "head")
part(capsule_between("Ponta_Faixa_1", (0.10,0.08,2.29), (0.46,0.10,2.20), 0.035, MAT_RED), "head")
part(capsule_between("Ponta_Faixa_2", (0.12,0.08,2.27), (0.43,0.12,2.12), 0.028, MAT_RED), "head")

# Braços, luvas e pernas; coordenadas laterais em X
for side, s in (("L",-1),("R",1)):
    part(uv_sphere("Ombro_"+side, (0,s*0.29,1.82), (0.16,0.17,0.17), MAT_SKIN), "upper_arm."+side)
    part(capsule_between("Braco_"+side, (0,s*0.30,1.80), (0,s*0.43,1.54), 0.105, MAT_SKIN), "upper_arm."+side)
    part(capsule_between("Antebraco_"+side, (0,s*0.43,1.54), (0,s*0.48,1.30), 0.085, MAT_SKIN), "forearm."+side)
    part(uv_sphere("Luva_"+side, (0,s*0.49,1.22), (0.105,0.105,0.12), MAT_RED), "hand."+side)
    part(capsule_between("Coxa_"+side, (0,s*0.15,1.17), (0,s*0.16,0.72), 0.145, MAT_GI), "thigh."+side)
    part(capsule_between("Canela_"+side, (0,s*0.16,0.72), (0,s*0.16,0.23), 0.095, MAT_GI), "shin."+side)
    part(uv_sphere("Pe_"+side, (0.10,s*0.16,0.13), (0.22,0.105,0.085), MAT_SKIN), "foot."+side)

# Cinturão e pontas
part(cube_bevel("Cinturao", (0,-0.01,1.28), (0.70,0.49,0.085), MAT_BELT, 0.025), "pelvis")
part(cube_bevel("Ponta_Cinturao_1", (0.20,-0.27,1.10), (0.11,0.045,0.36), MAT_BELT, 0.02), "pelvis")
part(cube_bevel("Ponta_Cinturao_2", (-0.05,-0.27,1.11), (0.10,0.045,0.31), MAT_BELT, 0.02), "pelvis")

# Painéis simples do gi
part(cube_bevel("Painel_Gi_Frente", (0,-0.245,1.48), (0.30,0.035,0.48), MAT_GI, 0.035), "chest")

# Parenting por osso via Child Of constraint. Cada peça mantém seu transform.
for obj, bone_name in parts:
    con = obj.constraints.new(type='CHILD_OF')
    con.name = "Seguir_" + bone_name
    con.target = arm
    con.subtarget = bone_name
    bpy.context.view_layer.update()
    con.inverse_matrix = (arm.matrix_world @ arm.pose.bones[bone_name].matrix).inverted()

# Ajuste de orientação: personagem olha para +Y na vista frontal do Blender.
# O ciclo usa rotação local nos eixos das articulações.

# Poses-chave de caminhada. Um ciclo de 24 quadros, loop contínuo.
# Em cada passada: calcanhar avança, pé toca o chão, perna impulsiona,
# pé de trás levanta claramente e passa à frente.
pose_data = {
    1:  (0.00, 0.00, 0.00, 0.00),
    4:  (0.32,-0.32,-0.18,0.20),
    7:  (0.48,-0.12,-0.42,0.10),
    10: (0.10,0.38,-0.12,-0.30),
    13: (0.00,0.00,0.00,0.00),
    16: (-0.32,0.32,0.18,-0.20),
    19: (-0.48,0.12,0.42,-0.10),
    22: (-0.10,-0.38,0.12,0.30),
    25: (0.00,0.00,0.00,0.00),
}

def set_rot(bone, rot_x=0.0, rot_y=0.0, rot_z=0.0):
    pb = arm.pose.bones[bone]
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (rot_x, rot_y, rot_z)

for frame, (left_thigh, right_thigh, left_knee, right_knee) in pose_data.items():
    scene.frame_set(frame)
    # pernas alternadas; flexão do joelho acentua o pé fora do chão
    set_rot("thigh.L", left_thigh)
    set_rot("thigh.R", right_thigh)
    set_rot("shin.L", max(0.0, left_knee))
    set_rot("shin.R", max(0.0, right_knee))
    set_rot("foot.L", -left_knee * 0.45)
    set_rot("foot.R", -right_knee * 0.45)
    # braços em oposição às pernas
    set_rot("upper_arm.L", -right_thigh * 0.75)
    set_rot("upper_arm.R", -left_thigh * 0.75)
    set_rot("forearm.L", 0.08)
    set_rot("forearm.R", 0.08)
    # balanço sutil do tronco e cabeça
    set_rot("spine", 0.025 * math.sin(frame * math.pi / 6))
    set_rot("chest", 0.02 * math.sin(frame * math.pi / 6))
    set_rot("head", 0.015 * math.sin(frame * math.pi / 6))
    # pequena oscilação vertical do corpo
    root = arm.pose.bones["root"]
    root.location = (0, 0, 0.025 * (1.0 - math.cos(frame * math.pi / 3)))
    for pb in arm.pose.bones:
        pb.keyframe_insert(data_path="rotation_euler", frame=frame, group=pb.name)
    root.keyframe_insert(data_path="location", frame=frame, group="root")

# Interpolação suave e repetição cíclica
if arm.animation_data and arm.animation_data.action:
    action = arm.animation_data.action
    for fc in action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
        fc.modifiers.new('CYCLES')

scene.frame_set(1)
scene.render.filepath = "//"
scene.camera = None

# Iluminação de estúdio
def area_light(name, location, energy, size):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = energy
    data.shape = 'DISK'
    data.size = size
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector((0,0,1.25)) - obj.location).to_track_quat('-Z','Y').to_euler()
    return obj

area_light("Luz_Principal", (4,-5,5), 650, 4.0)
area_light("Luz_Preenchimento", (-4,-3,2.8), 420, 3.0)
area_light("Luz_Recorte", (1,4,4), 800, 3.0)

# Câmera ortográfica para pré-visualização frontal/lateral
cam_data = bpy.data.cameras.new("Camera")
cam = bpy.data.objects.new("Camera", cam_data)
scene.collection.objects.link(cam)
cam.location = (4.8,-7.5,2.6)
target = Vector((0,0,1.25))
cam.rotation_euler = (target - cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 3.6
scene.camera = cam

# Seleciona o rig ao terminar
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
bpy.context.view_layer.objects.active = arm

print("LUTADOR criado. Animação de caminhada: frames 1–24, 24 FPS.")
print("Envie os PNG/JPG listados em SOLICITAÇÃO DE CRIAÇÃO DAS TEXTURAS.")
print("A animação alterna as pernas e levanta os pés; use playback em loop.")
