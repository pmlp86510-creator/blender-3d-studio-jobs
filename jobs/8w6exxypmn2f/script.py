import bpy
import math
from mathutils import Vector

# ============================================================
# CHIMPANZÉ CARTOON 3D — modelo procedural para Blender
# Inspirado na referência enviada: pelagem marrom, rosto e peito
# castanhos claros, olhos expressivos, corpo quadrúpede e cauda.
# O script NÃO salva nem exporta arquivos.
# ============================================================

# Limpar a cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# Materiais
def material(name, color, roughness=0.78, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1.0)
    bs.inputs["Roughness"].default_value = roughness
    bs.inputs["Metallic"].default_value = metallic
    return mat

fur = material("Pelagem marrom escura", (0.105, 0.040, 0.022))
fur_light = material("Pelagem marrom quente", (0.19, 0.075, 0.035))
skin = material("Pele caramelo", (0.52, 0.265, 0.115), 0.62)
skin_light = material("Focinho claro", (0.68, 0.39, 0.20), 0.58)
inner_ear = material("Interior das orelhas", (0.39, 0.14, 0.075), 0.65)
eye_white = material("Olhos", (0.88, 0.72, 0.48), 0.3)
iris = material("Íris castanha", (0.25, 0.105, 0.035), 0.28)
black = material("Preto dos olhos e narinas", (0.012, 0.006, 0.004), 0.22)
mouth_mat = material("Boca", (0.075, 0.018, 0.012), 0.8)
nail_mat = material("Unhas", (0.32, 0.17, 0.10), 0.55)

def uv(name, loc, scale, mat, segments=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    if mat:
        ob.data.materials.append(mat)
    return ob

def capsule(name, a, b, radius, mat, radius_b=None):
    # Segmento orgânico feito com esfera alongada, orientada entre dois pontos.
    va, vb = Vector(a), Vector(b)
    delta = vb - va
    ob = uv(name, (va + vb) / 2, (radius, radius if radius_b is None else radius_b, delta.length / 2 + radius*0.45), mat)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = delta.to_track_quat("Z", "Y")
    return ob

def curve_tube(name, points, bevel, mat, resolution=16):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = 24
    cu.bevel_depth = bevel
    cu.bevel_resolution = 5
    spl = cu.splines.new("BEZIER")
    spl.bezier_points.add(len(points)-1)
    for p, co in zip(spl.bezier_points, points):
        p.co = co
        p.handle_left_type = "AUTO"
        p.handle_right_type = "AUTO"
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob

# Corpo principal: postura apoiada nos quatro membros
uv("Tronco robusto", (0, 0.10, 1.72), (0.66, 0.88, 0.83), fur)
uv("Peito e barriga", (0, -0.48, 1.62), (0.49, 0.27, 0.68), skin)
uv("Ombros", (0, -0.02, 2.16), (0.73, 0.55, 0.48), fur_light)
uv("Quadril", (0, 0.54, 1.47), (0.62, 0.58, 0.56), fur)

# Pescoço e cabeça
uv("Pescoço", (0, -0.30, 2.42), (0.43, 0.43, 0.48), fur)
uv("Cabeça", (0, -0.55, 2.88), (0.61, 0.52, 0.66), fur_light, 40, 28)
uv("Máscara facial", (0, -0.985, 2.79), (0.47, 0.17, 0.48), skin)
uv("Testa", (0, -0.91, 3.12), (0.48, 0.19, 0.30), fur_light)

# Bochechas, focinho e queixo
for s in (-1, 1):
    uv("Bochecha", (s*0.29, -1.06, 2.73), (0.22, 0.15, 0.25), skin_light)
uv("Focinho superior", (0, -1.12, 2.72), (0.32, 0.20, 0.22), skin_light)
uv("Queixo", (0, -1.04, 2.53), (0.31, 0.16, 0.16), skin)
uv("Lábio inferior", (0, -1.195, 2.57), (0.22, 0.045, 0.065), mouth_mat)

# Nariz e narinas
uv("Nariz", (0, -1.305, 2.80), (0.17, 0.09, 0.105), skin)
for s in (-1, 1):
    uv("Narina", (s*0.075, -1.385, 2.80), (0.035, 0.018, 0.025), black, 20, 12)

# Olhos expressivos, sobrancelhas e brilho
for s in (-1, 1):
    uv("Área dos olhos", (s*0.235, -1.105, 3.00), (0.19, 0.095, 0.145), skin)
    uv("Globo ocular", (s*0.235, -1.185, 3.005), (0.105, 0.055, 0.095), eye_white)
    uv("Íris", (s*0.235, -1.232, 3.00), (0.052, 0.025, 0.062), iris, 24, 16)
    uv("Pupila", (s*0.235, -1.253, 3.00), (0.027, 0.014, 0.043), black, 20, 12)
    uv("Brilho do olho", (s*0.25, -1.268, 3.035), (0.014, 0.008, 0.017), eye_white, 16, 10)
    brow = uv("Sobrancelha marcada", (s*0.235, -1.15, 3.145), (0.22, 0.105, 0.075), fur)
    brow.rotation_euler[1] = -s*0.13

# Orelhas grandes nas laterais
for s in (-1, 1):
    uv("Orelha", (s*0.62, -0.54, 2.91), (0.23, 0.16, 0.30), skin)
    uv("Interior da orelha", (s*0.68, -0.675, 2.91), (0.13, 0.055, 0.20), inner_ear)
    uv("Concha da orelha", (s*0.65, -0.715, 2.90), (0.065, 0.025, 0.105), skin)

# Braços compridos e mãos apoiadas no chão
for s in (-1, 1):
    shoulder = (s*0.53, -0.10, 2.18)
    elbow = (s*0.77, -0.38, 1.55)
    wrist = (s*0.82, -0.84, 0.72)
    capsule("Braço superior", shoulder, elbow, 0.255, fur_light, 0.23)
    uv("Cotovelo", elbow, (0.24, 0.24, 0.25), fur)
    capsule("Antebraço longo", elbow, wrist, 0.205, fur, 0.18)
    uv("Mão", (s*0.83, -0.91, 0.56), (0.25, 0.23, 0.13), skin)
    # Dedos grossos estendidos para a frente
    for j in range(4):
        x = s*0.83 + (j-1.5)*0.105
        start = (x, -1.00, 0.54)
        end = (x, -1.29 - (0.035 if j in (1,2) else 0), 0.49)
        capsule("Dedo da mão", start, end, 0.052, skin, 0.047)
        uv("Unha da mão", (x, end[1]-0.018, end[2]+0.012), (0.033, 0.018, 0.018), nail_mat, 16, 10)
    capsule("Polegar", (s*0.62, -0.99, 0.57), (s*0.55, -1.16, 0.50), 0.065, skin)

# Pernas traseiras dobradas e pés largos
for s in (-1, 1):
    hip = (s*0.43, 0.48, 1.50)
    knee = (s*0.58, -0.02, 0.91)
    ankle = (s*0.55, -0.56, 0.47)
    capsule("Coxa musculosa", hip, knee, 0.29, fur_light, 0.25)
    uv("Joelho", knee, (0.25, 0.25, 0.23), fur)
    capsule("Canela", knee, ankle, 0.18, fur, 0.16)
    uv("Pé", (s*0.55, -0.78, 0.34), (0.25, 0.39, 0.13), skin)
    for j in range(4):
        x = s*0.55 + (j-1.5)*0.105
        toe_start = (x, -0.88, 0.32)
        toe_end = (x, -1.10 - (0.025 if j in (1,2) else 0), 0.29)
        capsule("Dedo do pé", toe_start, toe_end, 0.047, skin, 0.043)
        uv("Unha do pé", (x, toe_end[1]-0.015, toe_end[2]+0.012), (0.027, 0.014, 0.012), nail_mat, 14, 8)

# Cauda longa e curvada, saindo da parte traseira
curve_tube("Cauda curva", [
    (0, 0.72, 1.55),
    (0.02, 1.12, 1.42),
    (0.03, 1.55, 1.62),
    (0.02, 1.82, 2.05),
    (0.00, 1.76, 2.43),
    (-0.02, 1.50, 2.62),
    (-0.02, 1.28, 2.48)
], 0.105, fur_light)
uv("Ponta da cauda", (-0.02, 1.28, 2.48), (0.12, 0.13, 0.15), fur)

# Pequenos tufos de pelo estilizados na cabeça e ombros
for s in (-1, 1):
    for i in range(3):
        uv("Tufo de pelo", (s*(0.42+i*0.045), -0.35, 2.28-i*0.11), (0.10, 0.12, 0.18), fur)

# Chão discreto para referência de escala
ground_mat = material("Chão neutro", (0.025, 0.025, 0.025), 0.92)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0.12))
ground = bpy.context.object
ground.name = "Chão"
ground.data.materials.append(ground_mat)

# Iluminação de estúdio
def area_light(name, loc, power, size, color):
    bpy.ops.object.light_add(type="AREA", location=loc)
    lamp = bpy.context.object
    lamp.name = name
    lamp.data.energy = power
    lamp.data.shape = "DISK"
    lamp.data.size = size
    lamp.data.color = color
    lamp.rotation_euler = (Vector((0, 0, 1.6)) - lamp.location).to_track_quat("-Z", "Y").to_euler()

area_light("Luz principal", (4, -6, 7), 950, 5.0, (1.0, 0.78, 0.58))
area_light("Preenchimento", (-4, -4, 4), 700, 4.0, (0.62, 0.75, 1.0))
area_light("Recorte traseiro", (1, 4, 5), 1100, 3.0, (1.0, 0.48, 0.24))

# Câmera frontal em três quartos
bpy.ops.object.camera_add(location=(4.4, -8.5, 3.45))
camera = bpy.context.object
camera.name = "Câmera de apresentação"
target = Vector((0, -0.05, 1.55))
camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.lens = 52
bpy.context.scene.camera = camera

# Configurações de renderização
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1100
scene.render.resolution_y = 1100
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.world.color = (0.018, 0.018, 0.018)

# Selecionar o corpo para facilitar a visualização inicial
bpy.ops.object.select_all(action="DESELECT")
body = bpy.data.objects.get("Tronco robusto")
if body:
    body.select_set(True)
    bpy.context.view_layer.objects.active = body

print("Modelo de chimpanzé criado. Ajuste a câmera ou os materiais se desejar.")
