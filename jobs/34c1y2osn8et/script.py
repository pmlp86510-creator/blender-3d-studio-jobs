import bpy
import math
from mathutils import Vector

# MACACO 3D - estilo cartoon intermediário
# Blender 4.2 | Modelo estático | Sem addons, sem exportação

# Limpar a cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# Materiais
def material(nome, cor, roughness=0.55, metallic=0.0):
    mat = bpy.data.materials.new(nome)
    mat.diffuse_color = (*cor, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*cor, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    # Textura procedural simples e discreta, sem imagens externas.
    if nome in {"Marrom quente - pelagem", "Marrom claro", "Pele bege", "Máscara facial", "Pele bege"}:
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        tex = nodes.new("ShaderNodeTexNoise")
        tex.name = "Granulação suave"
        tex.inputs["Scale"].default_value = 32.0 if "pelagem" in nome.lower() or "marrom" in nome.lower() else 22.0
        tex.inputs["Detail"].default_value = 2.0
        tex.inputs["Roughness"].default_value = 0.65

        bump = nodes.new("ShaderNodeBump")
        bump.name = "Relevo sutil"
        bump.inputs["Strength"].default_value = 0.12 if "marrom" in nome.lower() else 0.055
        bump.inputs["Distance"].default_value = 0.035 if "marrom" in nome.lower() else 0.018
        links.new(tex.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

pelo = material("Marrom quente - pelagem", (0.25, 0.105, 0.045))
pelo_claro = material("Marrom claro", (0.43, 0.22, 0.095))
pele = material("Pele bege", (0.72, 0.43, 0.27))
rosto = material("Máscara facial", (0.84, 0.62, 0.43))
boca = material("Interior da boca", (0.19, 0.055, 0.045))
olho = material("Olhos", (0.035, 0.018, 0.012), 0.22)
branco = material("Brilho dos olhos", (1.0, 0.92, 0.76), 0.2)
unha = material("Unhas", (0.82, 0.62, 0.46))
barriga = material("Peito e barriga", (0.58, 0.34, 0.19))

def uv_sphere(nome, loc, scale, mat, segments=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=loc)
    obj = bpy.context.object
    obj.name = nome
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj

def capsule(nome, a, b, radius, mat):
    a, b = Vector(a), Vector(b)
    direction = b - a
    mid = (a + b) / 2
    obj = uv_sphere(nome, mid, (radius, radius, direction.length / 2 + radius * 0.55), mat)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    return obj

def curve_tube(nome, points, radius, mat, resolution=16):
    curve = bpy.data.curves.new(nome, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 16
    curve.bevel_depth = radius
    curve.bevel_resolution = 5
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points)-1)
    for p, co in zip(spline.bezier_points, points):
        p.co = co
        p.handle_left_type = "AUTO"
        p.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(nome, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj

# Corpo e cabeça: proporções de personagem, sem excesso de microdetalhes
uv_sphere("Corpo", (0, 0, 2.05), (0.72, 0.48, 0.94), pelo)
uv_sphere("Peito", (0, -0.365, 2.32), (0.53, 0.19, 0.57), barriga)
uv_sphere("Barriga", (0, -0.405, 1.88), (0.48, 0.15, 0.43), pelo_claro)

# Pescoço e cabeça
uv_sphere("Pescoço", (0, 0, 2.88), (0.39, 0.38, 0.43), pelo)
uv_sphere("Cabeça", (0, -0.015, 3.55), (0.72, 0.58, 0.76), pelo, 40, 28)
uv_sphere("Topo do focinho", (0, -0.47, 3.42), (0.48, 0.22, 0.38), rosto)
uv_sphere("Focinho inferior", (0, -0.55, 3.18), (0.43, 0.23, 0.25), pele)
uv_sphere("Nariz", (0, -0.685, 3.43), (0.16, 0.095, 0.105), boca)

# Narinas
for x in (-0.075, 0.075):
    uv_sphere("Narina", (x, -0.765, 3.45), (0.025, 0.018, 0.022), olho, 20, 12)

# Olhos e sobrancelhas
for side in (-1, 1):
    x = side * 0.275
    uv_sphere("Área dos olhos", (x, -0.49, 3.77), (0.205, 0.13, 0.235), rosto)
    uv_sphere("Olho", (x, -0.605, 3.78), (0.105, 0.065, 0.14), branco)
    uv_sphere("Íris escura", (x + side*0.018, -0.662, 3.77), (0.061, 0.035, 0.09), olho)
    uv_sphere("Brilho do olho", (x + side*0.035, -0.693, 3.815), (0.022, 0.014, 0.027), branco, 16, 10)
    curve_tube("Sobrancelha", [
        (x-side*0.16, -0.57, 3.98),
        (x, -0.62, 4.04),
        (x+side*0.13, -0.57, 3.99)
    ], 0.055, pelo_claro)

# Boca sorridente
curve_tube("Sorriso", [
    (-0.26, -0.69, 3.16),
    (-0.13, -0.735, 3.10),
    (0, -0.745, 3.09),
    (0.13, -0.735, 3.10),
    (0.26, -0.69, 3.16)
], 0.025, boca)

# Orelhas com interior
for side in (-1, 1):
    x = side * 0.72
    uv_sphere("Orelha", (x, -0.015, 3.58), (0.28, 0.18, 0.34), pelo_claro)
    uv_sphere("Interior da orelha", (x, -0.17, 3.58), (0.17, 0.075, 0.22), pele)

# Braços longos e mãos
for side in (-1, 1):
    shoulder = (side*0.57, -0.02, 2.63)
    elbow = (side*0.92, -0.10, 2.12)
    wrist = (side*1.02, -0.27, 1.62)
    capsule("Braço superior", shoulder, elbow, 0.235, pelo)
    uv_sphere("Cotovelo", elbow, (0.23, 0.23, 0.23), pelo)
    capsule("Antebraço", elbow, wrist, 0.19, pelo_claro)
    uv_sphere("Mão", (side*1.04, -0.31, 1.48), (0.23, 0.16, 0.22), pele)
    # Quatro dedos visíveis e polegar
    for i in range(4):
        z = 1.36 + i*0.075
        x0 = side*(0.91 + i*0.085)
        capsule("Dedo", (x0, -0.39, z), (x0+side*0.025, -0.40, z-0.13), 0.045, pele)
        uv_sphere("Unha", (x0+side*0.025, -0.435, z-0.13), (0.027, 0.018, 0.025), unha, 16, 10)
    capsule("Polegar", (side*0.88, -0.32, 1.51), (side*0.79, -0.40, 1.39), 0.065, pele)

# Pernas e pés
for side in (-1, 1):
    hip = (side*0.37, 0.02, 1.42)
    knee = (side*0.43, -0.04, 0.78)
    ankle = (side*0.43, -0.10, 0.31)
    capsule("Coxa", hip, knee, 0.29, pelo)
    uv_sphere("Joelho", knee, (0.25, 0.24, 0.25), pelo_claro)
    capsule("Canela", knee, ankle, 0.19, pelo)
    uv_sphere("Pé", (side*0.43, -0.32, 0.18), (0.30, 0.48, 0.16), pele)
    for i in range(3):
        tx = side*0.43 + (i-1)*0.13
        capsule("Dedo do pé", (tx, -0.55, 0.16), (tx, -0.70, 0.12), 0.055, pele)

# Cauda curva, característica do macaco
curve_tube("Cauda", [
    (0.0, 0.36, 1.65),
    (0.35, 0.58, 1.38),
    (0.75, 0.65, 1.55),
    (1.05, 0.58, 1.95),
    (1.0, 0.48, 2.25),
    (0.78, 0.38, 2.34)
], 0.105, pelo_claro)
uv_sphere("Ponta da cauda", (0.78, 0.38, 2.34), (0.12, 0.12, 0.13), pelo)

# Pequenos tufos estilizados no alto da cabeça
for x, z, angle in [(-0.16, 4.23, -0.25), (0, 4.31, 0), (0.16, 4.23, 0.25)]:
    tuft = uv_sphere("Tufo de cabelo", (x, -0.01, z), (0.105, 0.13, 0.22), pelo_claro, 24, 16)
    tuft.rotation_euler[1] = angle

# Sem piso: deixa o personagem livre e evita que o chão domine a prévia.

# Iluminação e câmera
world = bpy.context.scene.world
if world is None:
    world = bpy.data.worlds.new("Mundo")
    bpy.context.scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.12, 0.14, 0.18, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.45

def area_light(nome, loc, energy, size, color):
    bpy.ops.object.light_add(type="AREA", location=loc)
    light = bpy.context.object
    light.name = nome
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    light.data.color = color
    direction = Vector((0, 0, 2.2)) - light.location
    light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

area_light("Luz principal", (4, -6, 7), 850, 5.0, (1.0, 0.82, 0.68))
area_light("Luz de preenchimento", (-4, -3, 4.5), 550, 4.0, (0.68, 0.80, 1.0))
area_light("Luz de recorte", (1.5, 3.5, 5.5), 950, 3.0, (1.0, 0.72, 0.48))

bpy.ops.object.camera_add(location=(5.0, -8.5, 4.8))
camera = bpy.context.object
camera.name = "Camera"
target = Vector((0, 0, 2.15))
camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.type = "ORTHO"
camera.data.ortho_scale = 5.7
bpy.context.scene.camera = camera

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1000
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene.render.image_settings.color_mode = "RGBA"


# ANIMAÇÃO DE CAMINHADA - ciclo contínuo, andando no lugar
# Agrupa cada conjunto de membros em controladores posicionados nas articulações.
def criar_controlador(nome, ponto_pivo, prefixos, lado, excluir_prefixos=()):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=ponto_pivo)
    ctrl = bpy.context.object
    ctrl.name = nome
    ctrl.empty_display_size = 0.22
    ctrl.hide_render = True

    for obj in list(bpy.context.scene.objects):
        if obj == ctrl or obj.parent is not None:
            continue
        if not any(obj.name.startswith(prefixo) for prefixo in prefixos):
            continue
        if any(obj.name.startswith(prefixo) for prefixo in excluir_prefixos):
            continue
        if obj.location.x * lado <= 0:
            continue
        world_matrix = obj.matrix_world.copy()
        obj.parent = ctrl
        obj.matrix_world = world_matrix

    return ctrl

def animar_balanco(ctrl, angulos):
    # Um ciclo completo em 48 quadros; o quadro 49 fecha o ciclo.
    quadros = (1, 13, 25, 37, 49)
    for frame, angulo in zip(quadros, angulos):
        ctrl.rotation_euler[1] = math.radians(angulo)
        ctrl.keyframe_insert(data_path="rotation_euler", index=1, frame=frame)

    if ctrl.animation_data and ctrl.animation_data.action:
        action = ctrl.animation_data.action
        for fc in action.fcurves:
            for key in fc.keyframe_points:
                key.interpolation = "BEZIER"
            fc.modifiers.new("CYCLES")

# Pernas alternadas
perna_esq = criar_controlador(
    "CONTROLE - Perna esquerda", (-0.37, 0.02, 1.42),
    ("Coxa", "Joelho", "Canela", "Pé", "Dedo do pé"), -1
)
perna_dir = criar_controlador(
    "CONTROLE - Perna direita", (0.37, 0.02, 1.42),
    ("Coxa", "Joelho", "Canela", "Pé", "Dedo do pé"), 1
)
animar_balanco(perna_esq, (22, 0, -22, 0, 22))
animar_balanco(perna_dir, (-22, 0, 22, 0, -22))

# Braços balançam em oposição às pernas
braco_esq = criar_controlador(
    "CONTROLE - Braço esquerdo", (-0.57, -0.02, 2.63),
    ("Braço superior", "Cotovelo", "Antebraço", "Mão", "Dedo", "Unha", "Polegar"),
    -1, excluir_prefixos=("Dedo do pé",)
)
braco_dir = criar_controlador(
    "CONTROLE - Braço direito", (0.57, -0.02, 2.63),
    ("Braço superior", "Cotovelo", "Antebraço", "Mão", "Dedo", "Unha", "Polegar"),
    1, excluir_prefixos=("Dedo do pé",)
)
animar_balanco(braco_esq, (-18, 0, 18, 0, -18))
animar_balanco(braco_dir, (18, 0, -18, 0, 18))

# O tronco permanece unido e estável enquanto braços e pernas fazem o ciclo de passos.

scene.frame_start = 1
scene.frame_end = 48
scene.render.fps = 24
scene.frame_set(1)

# Seleciona o corpo ao abrir a cena
bpy.ops.object.select_all(action="DESELECT")
body = bpy.data.objects.get("Corpo")
if body:
    body.select_set(True)
    bpy.context.view_layer.objects.active = body



# ANIMAÇÃO CORRIGIDA: malabarismo com três bananas
banana_mat = material("Amarelo das bananas", (1.0, 0.63, 0.035), 0.42)
banana_tip_mat = material("Pontas das bananas", (0.32, 0.16, 0.035), 0.7)
banana_green_mat = material("Cabinho das bananas", (0.22, 0.34, 0.075), 0.65)

def parent_preserving_transform(obj, parent):
    # Mantém a posição original dos componentes ao vinculá-los ao controle.
    world_matrix = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_world = world_matrix

def criar_banana_animada(nome):
    controle = bpy.data.objects.new(nome + " - controle", None)
    bpy.context.collection.objects.link(controle)
    controle.empty_display_type = "PLAIN_AXES"
    controle.empty_display_size = 0.16

    corpo = curve_tube(nome, [
        (-0.30, 0.0, -0.015),
        (-0.23, 0.0, 0.035),
        (-0.08, 0.0, 0.085),
        (0.10, 0.0, 0.075),
        (0.25, 0.0, 0.015),
        (0.30, 0.0, -0.025)
    ], 0.072, banana_mat)
    parent_preserving_transform(corpo, controle)

    cabo = curve_tube(nome + " - cabo", [
        (-0.29, 0.0, -0.015),
        (-0.35, 0.0, 0.025),
        (-0.39, 0.0, 0.035)
    ], 0.025, banana_green_mat)
    parent_preserving_transform(cabo, controle)

    ponta = uv_sphere(nome + " - ponta", (0.29, 0.0, -0.02), (0.052, 0.06, 0.05), banana_tip_mat, 20, 12)
    parent_preserving_transform(ponta, controle)

    return controle

bananas = [criar_banana_animada("Banana 1"),
           criar_banana_animada("Banana 2"),
           criar_banana_animada("Banana 3")]

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 96
scene.render.fps = 24

# Cada banana percorre uma parábola de uma mão à outra.
# Os lançamentos são defasados para formar o padrão clássico de malabarismo.
quadros_ciclo = 96
quadros_por_lancamento = 32
altura_mao = 2.05
altura_arco = 1.55
x_esquerda = -0.92
x_direita = 0.92
y_frente = -1.02

for indice, controle in enumerate(bananas):
    deslocamento = indice * quadros_por_lancamento
    for frame in range(1, quadros_ciclo + 2, 2):
        t = ((frame - 1 + deslocamento) % quadros_ciclo) / quadros_ciclo
        # Dois lançamentos por ciclo: esquerda-direita e direita-esquerda.
        trecho = int(t * 2.0)
        u = (t * 2.0) - trecho
        if trecho == 0:
            x = x_esquerda + (x_direita - x_esquerda) * u
        else:
            x = x_direita + (x_esquerda - x_direita) * u

        z = altura_mao + altura_arco * 4.0 * u * (1.0 - u)
        controle.location = (x, y_frente, z)
        controle.rotation_euler = (
            0.10 * math.sin(2.0 * math.pi * u),
            0.18 * math.cos(2.0 * math.pi * u),
            0.35 * math.sin(2.0 * math.pi * u)
        )
        controle.keyframe_insert(data_path="location", frame=frame)
        controle.keyframe_insert(data_path="rotation_euler", frame=frame)

    if controle.animation_data and controle.animation_data.action:
        action = controle.animation_data.action
        # Blender 4.2: ajusta curvas existentes e repete o movimento em loop.
        for fc in action.fcurves:
            for key in fc.keyframe_points:
                key.interpolation = "LINEAR"
            fc.modifiers.new(type="CYCLES")

scene.frame_set(1)
