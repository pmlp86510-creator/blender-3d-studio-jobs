import bpy
import math
from mathutils import Vector

# ============================================================
# MACACO 3D ESTILIZADO - BLENDER 4.2
# Modelo estático, sem animação e sem arquivos externos.
# Personagem completo, com formas arredondadas e materiais.
# ============================================================

# Limpar a cena inicial
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1200
scene.render.resolution_y = 1200
scene.render.resolution_percentage = 100

# ------------------------------------------------------------
# Coleções
# ------------------------------------------------------------

def make_collection(name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col

character_col = make_collection("MACACO - PERSONAGEM")
face_col = make_collection("ROSTO E EXPRESSAO")
studio_col = make_collection("ILUMINACAO E CAMERA")

def move_to_collection(obj, col):
    for old_col in list(obj.users_collection):
        old_col.objects.unlink(obj)
    col.objects.link(obj)
    return obj

# ------------------------------------------------------------
# Materiais
# ------------------------------------------------------------

def make_material(name, color, roughness=0.42, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat

fur = make_material("Pelo castanho quente", (0.22, 0.075, 0.028), 0.88)
fur_light = make_material("Pelo castanho claro", (0.38, 0.16, 0.065), 0.82)
face = make_material("Pele do rosto", (0.48, 0.25, 0.16), 0.72)
muzzle = make_material("Focinho bege", (0.68, 0.43, 0.29), 0.68)
inner_ear = make_material("Interior das orelhas", (0.42, 0.16, 0.12), 0.75)
eye_white = make_material("Branco dos olhos", (0.92, 0.86, 0.73), 0.3)
iris = make_material("Íris castanho escura", (0.12, 0.045, 0.018), 0.24)
black = make_material("Preto dos olhos e nariz", (0.012, 0.008, 0.006), 0.18)
mouth_mat = make_material("Boca", (0.12, 0.025, 0.02), 0.6)
nail_mat = make_material("Unhas", (0.25, 0.13, 0.09), 0.65)

# ------------------------------------------------------------
# Funções para criar formas suaves
# ------------------------------------------------------------

def uv_sphere(name, location, scale, mat, collection=character_col,
              segments=40, rings=24):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments, ring_count=rings, radius=1, location=location
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    move_to_collection(obj, collection)
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj

def curve_tube(name, points, radius, mat, collection=character_col):
    curve = bpy.data.curves.new(name + " Curve", type="CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 24
    curve.bevel_depth = radius
    curve.bevel_resolution = 5
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points)-1)
    for bp, co in zip(spline.bezier_points, points):
        bp.co = co
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, curve)
    collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj

def capsule_between(name, start, end, radius, mat):
    start = Vector(start)
    end = Vector(end)
    direction = end - start
    midpoint = (start + end) / 2
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=32, ring_count=20, radius=1, location=midpoint
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = (radius, radius, direction.length/2 + radius*0.55)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    move_to_collection(obj, character_col)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj

# ------------------------------------------------------------
# Corpo e cabeça
# ------------------------------------------------------------

# Corpo robusto e levemente inclinado
uv_sphere("Torso", (0, 0, 2.05), (0.78, 0.53, 1.02), fur)
uv_sphere("Peito", (-0.02, -0.035, 2.42), (0.69, 0.50, 0.61), fur_light)
uv_sphere("Barriga", (0, -0.015, 1.88), (0.62, 0.49, 0.67), fur)

# Pescoço
uv_sphere("Pescoço", (0, 0, 2.88), (0.43, 0.40, 0.40), fur)

# Cabeça grande e arredondada
uv_sphere("Cabeça", (0, -0.015, 3.55), (0.79, 0.62, 0.83), fur)

# Área facial frontal, posicionada na direção -Y
uv_sphere("Máscara facial", (0, -0.535, 3.48), (0.58, 0.20, 0.57), face, face_col)

# Bochechas
for side in (-1, 1):
    uv_sphere("Bochecha", (side*0.36, -0.675, 3.30),
              (0.27, 0.15, 0.25), muzzle, face_col)

# Focinho e queixo
uv_sphere("Focinho superior", (0, -0.72, 3.25), (0.34, 0.19, 0.22), muzzle, face_col)
uv_sphere("Queixo", (0, -0.66, 3.08), (0.32, 0.16, 0.17), muzzle, face_col)

# ------------------------------------------------------------
# Orelhas grandes e internas
# ------------------------------------------------------------

for side in (-1, 1):
    uv_sphere("Orelha externa", (side*0.76, -0.12, 3.58),
              (0.29, 0.18, 0.38), fur_light)
    uv_sphere("Interior da orelha", (side*0.79, -0.275, 3.58),
              (0.17, 0.055, 0.25), inner_ear, face_col)
    uv_sphere("Centro da orelha", (side*0.79, -0.32, 3.57),
              (0.085, 0.035, 0.13), face, face_col)

# ------------------------------------------------------------
# Olhos, sobrancelhas, nariz e boca
# ------------------------------------------------------------

for side in (-1, 1):
    # Sobrancelha de pelo
    uv_sphere("Sobrancelha", (side*0.245, -0.685, 3.78),
              (0.22, 0.09, 0.105), fur_light, face_col)

    # Globo ocular
    uv_sphere("Olho", (side*0.235, -0.704, 3.61),
              (0.145, 0.095, 0.16), eye_white, face_col)
    # Íris e pupila voltadas para frente
    uv_sphere("Íris", (side*0.225, -0.789, 3.61),
              (0.075, 0.035, 0.095), iris, face_col)
    uv_sphere("Pupila", (side*0.222, -0.818, 3.61),
              (0.039, 0.022, 0.060), black, face_col)
    uv_sphere("Brilho do olho", (side*0.245, -0.838, 3.65),
              (0.018, 0.012, 0.022), eye_white, face_col)

# Nariz achatado e narinas
uv_sphere("Nariz", (0, -0.865, 3.37), (0.16, 0.11, 0.105), black, face_col)
for side in (-1, 1):
    uv_sphere("Narina", (side*0.075, -0.95, 3.36),
              (0.027, 0.018, 0.022), mouth_mat, face_col)

# Sorriso curvo
curve_tube("Sorriso", [
    (-0.22, -0.842, 3.15),
    (-0.12, -0.875, 3.11),
    (0, -0.884, 3.10),
    (0.12, -0.875, 3.11),
    (0.22, -0.842, 3.15)
], 0.018, mouth_mat, face_col)

# Pequeno lábio inferior
curve_tube("Lábio inferior", [
    (-0.12, -0.84, 3.045),
    (0, -0.86, 3.025),
    (0.12, -0.84, 3.045)
], 0.014, face, face_col)

# ------------------------------------------------------------
# Braços longos de macaco e mãos
# ------------------------------------------------------------

for side in (-1, 1):
    shoulder = (side*0.58, 0, 2.68)
    elbow = (side*1.02, -0.02, 2.12)
    wrist = (side*1.18, -0.12, 1.55)

    uv_sphere("Ombro", shoulder, (0.34, 0.34, 0.38), fur)
    capsule_between("Braço superior", shoulder, elbow, 0.235, fur)
    uv_sphere("Cotovelo", elbow, (0.24, 0.24, 0.25), fur_light)
    capsule_between("Antebraço longo", elbow, wrist, 0.19, fur)

    # Palma da mão
    uv_sphere("Palma da mão", (side*1.20, -0.16, 1.43),
              (0.22, 0.16, 0.23), face, face_col)

    # Quatro dedos separados e polegar
    for i in range(4):
        offset = (i-1.5)*0.095
        start = (side*1.20 + offset, -0.20, 1.34)
        end = (side*1.20 + offset*1.12, -0.23, 1.13 + (0.025 if i in (1,2) else 0))
        capsule_between("Dedo da mão", start, end, 0.052, face)
        uv_sphere("Unha da mão", (end[0], end[1]-0.035, end[2]-0.025),
                  (0.032, 0.018, 0.022), nail_mat, face_col)

    # Polegar apontando para dentro
    capsule_between("Polegar", (side*1.04, -0.18, 1.47),
                    (side*0.98, -0.25, 1.31), 0.065, face)

# ------------------------------------------------------------
# Pernas fortes, pés e dedos
# ------------------------------------------------------------

for side in (-1, 1):
    hip = (side*0.39, 0.02, 1.42)
    knee = (side*0.48, -0.02, 0.82)
    ankle = (side*0.50, -0.10, 0.38)

    uv_sphere("Quadril", hip, (0.39, 0.39, 0.43), fur)
    capsule_between("Coxa", hip, knee, 0.27, fur)
    uv_sphere("Joelho", knee, (0.25, 0.25, 0.24), fur_light)
    capsule_between("Canela", knee, ankle, 0.19, fur)

    # Pé largo e achatado
    uv_sphere("Pé", (side*0.50, -0.30, 0.25),
              (0.27, 0.43, 0.16), face, face_col)

    # Dedos dos pés
    for i in range(4):
        x = side*0.50 + (i-1.5)*0.105
        uv_sphere("Dedo do pé", (x, -0.61, 0.22),
                  (0.065, 0.17, 0.075), face, face_col)
        uv_sphere("Unha do pé", (x, -0.735, 0.245),
                  (0.038, 0.045, 0.018), nail_mat, face_col)

    # Dedão maior
    uv_sphere("Dedão maior", (side*0.50 + side*0.22, -0.57, 0.23),
              (0.09, 0.18, 0.08), face, face_col)

# ------------------------------------------------------------
# Cauda longa e curvada
# ------------------------------------------------------------

curve_tube("Cauda longa", [
    (0.0, 0.35, 2.00),
    (0.30, 0.62, 1.78),
    (0.72, 0.78, 1.63),
    (1.12, 0.77, 1.82),
    (1.38, 0.70, 2.20),
    (1.42, 0.62, 2.55),
    (1.25, 0.55, 2.76)
], 0.095, fur)

# Ponta da cauda ligeiramente mais volumosa
uv_sphere("Ponta da cauda", (1.25, 0.55, 2.76),
          (0.12, 0.12, 0.15), fur_light)

# ------------------------------------------------------------
# Pequenos tufos de pelo estilizados no topo da cabeça
# ------------------------------------------------------------

for i, x in enumerate((-0.18, 0.0, 0.18)):
    tuft = uv_sphere("Tufo de pelo", (x, -0.02, 4.30 + (0.04 if i == 1 else 0)),
                     (0.105, 0.11, 0.22), fur_light)
    tuft.rotation_euler[1] = math.radians(-12 if i == 0 else (12 if i == 2 else 0))

# ------------------------------------------------------------
# Iluminação de estúdio
# ------------------------------------------------------------

def area_light(name, location, power, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.shape = "DISK"
    data.size = size
    obj = bpy.data.objects.new(name, data)
    studio_col.objects.link(obj)
    obj.location = location
    target = Vector((0, 0, 2.2))
    obj.rotation_euler = (target-obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj

area_light("Luz principal", (-4.5, -5.5, 7.0), 1150, 5.0)
area_light("Luz de preenchimento", (4.0, -3.5, 4.5), 800, 4.0)
area_light("Luz de contorno", (2.0, 4.0, 6.0), 1300, 3.5)

# ------------------------------------------------------------
# Câmera frontal em três quartos
# ------------------------------------------------------------

bpy.ops.object.camera_add(location=(6.2, -9.5, 5.1))
camera = bpy.context.object
camera.name = "Camera - personagem completo"
move_to_collection(camera, studio_col)
target = Vector((0, 0, 2.25))
camera.rotation_euler = (target-camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.lens = 55
scene.camera = camera

# Fundo mundial neutro; sem placas ou cubos de fundo
world = scene.world
if world is None:
    world = bpy.data.worlds.new("Fundo de estúdio")
    scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.055, 0.065, 0.085, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55

scene.view_settings.view_transform = "AgX"

# Garantir que o projeto seja estático
for obj in scene.objects:
    if obj.animation_data:
        obj.animation_data_clear()

# Selecionar o corpo para facilitar a identificação do personagem
bpy.ops.object.select_all(action="DESELECT")
torso = bpy.data.objects.get("Torso")
if torso:
    torso.select_set(True)
    bpy.context.view_layer.objects.active = torso

scene.frame_set(1)

# Ajustar a visualização da viewport para mostrar o personagem inteiro
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_distance = 7.5
            area.spaces.active.region_3d.view_location = (0, 0, 2.2)

# Nenhum arquivo é salvo ou exportado pelo script.
