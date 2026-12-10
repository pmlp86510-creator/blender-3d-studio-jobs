import bpy
import math
import mathutils

# ============================================================
# CARRO BRANCO - MODELO 3D ESTILIZADO E PROFISSIONAL
# Blender 4.2 | Sem addons | Sem arquivos externos
# ============================================================

# Limpar a cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 120
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1200
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.fps = 30

# ------------------------------------------------------------
# Materiais
# ------------------------------------------------------------

def material(nome, cor, metal=0.0, rough=0.3):
    mat = bpy.data.materials.new(nome)
    mat.diffuse_color = (*cor, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*cor, 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    return mat

branco = material("Branco perolado da carroceria", (0.88, 0.91, 0.95), 0.32, 0.23)
branco_puro = material("Branco dos detalhes", (0.98, 0.99, 1.0), 0.12, 0.2)
vidro = material("Vidros fumê azulados", (0.018, 0.055, 0.085), 0.35, 0.16)
preto = material("Preto acetinado", (0.012, 0.016, 0.022), 0.12, 0.3)
borracha = material("Borracha dos pneus", (0.009, 0.011, 0.014), 0.0, 0.82)
metal = material("Metal escovado", (0.48, 0.55, 0.62), 0.82, 0.22)
metal_escuro = material("Grade grafite", (0.035, 0.045, 0.055), 0.55, 0.28)
vermelho = material("Lanternas vermelhas", (0.65, 0.012, 0.025), 0.18, 0.22)
led = material("LED branco", (0.92, 0.98, 1.0), 0.08, 0.16)
amarelo = material("Luz indicadora âmbar", (1.0, 0.34, 0.025), 0.1, 0.22)

# ------------------------------------------------------------
# Controlador central: todas as peças do carro serão filhas dele
# ------------------------------------------------------------

bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0))
carro = bpy.context.object
carro.name = "CARRO BRANCO - CONTROLADOR 360"

pecas = []

def bevel_cube(nome, loc, escala, mat, bevel=0.08, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = nome
    obj.dimensions = escala
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        obj.data.materials.append(mat)
    if bevel > 0:
        mod = obj.modifiers.new("Arredondamento das bordas", "BEVEL")
        mod.width = bevel
        mod.segments = 4
        obj.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    pecas.append(obj)
    return obj

def uv_sphere(nome, loc, escala, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=32, ring_count=16, radius=1, location=loc
    )
    obj = bpy.context.object
    obj.name = nome
    obj.scale = escala
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = True
    pecas.append(obj)
    return obj

def cylinder(nome, loc, raio, profundidade, mat, rot=(0, 0, 0), vertices=64, bevel=0.02):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=raio, depth=profundidade,
        location=loc, rotation=rot
    )
    obj = bpy.context.object
    obj.name = nome
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Borda suave", "BEVEL")
        mod.width = bevel
        mod.segments = 3
    obj.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    pecas.append(obj)
    return obj

def torus(nome, loc, major, minor, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=64, minor_segments=16,
        location=loc, major_radius=major, minor_radius=minor,
        rotation=rot
    )
    obj = bpy.context.object
    obj.name = nome
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = True
    pecas.append(obj)
    return obj

# ------------------------------------------------------------
# Carroceria inferior e para-choques
# Frente do veículo = lado -X
# ------------------------------------------------------------

bevel_cube("Chassi inferior", (0, 0, 0.83), (4.45, 1.86, 0.48), preto, 0.18)
bevel_cube("Carroceria principal", (0, 0, 1.12), (4.35, 1.94, 0.62), branco, 0.22)
bevel_cube("Capô dianteiro", (-1.42, 0, 1.43), (1.35, 1.78, 0.22), branco, 0.13)
bevel_cube("Porta-malas", (1.55, 0, 1.40), (1.05, 1.78, 0.20), branco, 0.13)

# Para-choques
bevel_cube("Para-choque dianteiro", (-2.16, 0, 0.98), (0.22, 1.82, 0.30), branco_puro, 0.09)
bevel_cube("Lábio inferior dianteiro", (-2.24, 0, 0.79), (0.16, 1.72, 0.09), preto, 0.035)
bevel_cube("Para-choque traseiro", (2.17, 0, 0.99), (0.20, 1.82, 0.27), branco_puro, 0.08)
bevel_cube("Difusor traseiro", (2.23, 0, 0.82), (0.13, 1.35, 0.12), metal_escuro, 0.035)

# Saia lateral e frisos
for side in (-1, 1):
    bevel_cube(
        "Saia lateral esportiva",
        (0, side * 0.96, 0.78),
        (2.85, 0.10, 0.16),
        preto, 0.045
    )
    bevel_cube(
        "Friso lateral cromado",
        (0.05, side * 0.985, 1.12),
        (2.45, 0.035, 0.045),
        metal, 0.018
    )

# ------------------------------------------------------------
# Cabine e teto
# ------------------------------------------------------------

bevel_cube("Cabine principal", (0.12, 0, 1.88), (2.28, 1.62, 0.92), branco, 0.25)
bevel_cube("Teto panorâmico escuro", (0.16, 0, 2.365), (1.52, 1.28, 0.045), preto, 0.08)

# Para-brisa dianteiro e vidro traseiro estilizados
bevel_cube(
    "Para-brisa dianteiro",
    (-0.91, 0, 1.91),
    (0.055, 1.43, 0.69),
    vidro, 0.035,
    rot=(0, math.radians(-18), 0)
)
bevel_cube(
    "Vidro traseiro",
    (1.14, 0, 1.91),
    (0.055, 1.42, 0.62),
    vidro, 0.035,
    rot=(0, math.radians(18), 0)
)

# Janelas laterais, em ambos os lados
for side in (-1, 1):
    bevel_cube(
        "Janela lateral dianteira",
        (-0.38, side * 0.825, 1.96),
        (0.82, 0.045, 0.57),
        vidro, 0.07,
        rot=(0, 0, math.radians(-3))
    )
    bevel_cube(
        "Janela lateral traseira",
        (0.57, side * 0.825, 1.96),
        (0.72, 0.045, 0.57),
        vidro, 0.07,
        rot=(0, 0, math.radians(3))
    )
    # Colunas entre as janelas
    bevel_cube(
        "Coluna central da janela",
        (0.10, side * 0.86, 1.98),
        (0.075, 0.07, 0.67),
        branco, 0.025
    )
    # Contorno inferior das janelas
    bevel_cube(
        "Friso inferior da janela",
        (0.10, side * 0.86, 1.64),
        (1.85, 0.045, 0.045),
        metal, 0.015
    )

# ------------------------------------------------------------
# Rodas, pneus e rodas de liga leve
# ------------------------------------------------------------

for x in (-1.38, 1.38):
    for side in (-1, 1):
        y = side * 0.99

        # Pneu
        torus(
            "Pneu esportivo",
            (x, y, 0.68),
            0.405, 0.145, borracha,
            rot=(math.radians(90), 0, 0)
        )

        # Parede lateral interna do pneu
        cylinder(
            "Centro escuro da roda",
            (x, y + side * 0.025, 0.68),
            0.335, 0.10, preto,
            rot=(math.radians(90), 0, 0)
        )

        # Aro metálico
        torus(
            "Aro externo de liga leve",
            (x, y + side * 0.085, 0.68),
            0.285, 0.035, metal,
            rot=(math.radians(90), 0, 0)
        )

        cylinder(
            "Miolo da roda",
            (x, y + side * 0.095, 0.68),
            0.105, 0.12, metal,
            rot=(math.radians(90), 0, 0)
        )

        cylinder(
            "Tampa central do aro",
            (x, y + side * 0.165, 0.68),
            0.055, 0.035, branco_puro,
            rot=(math.radians(90), 0, 0)
        )

        # Cinco detalhes circulares no aro
        for i in range(5):
            a = 2 * math.pi * i / 5
            px = x + 0.205 * math.cos(a)
            pz = 0.68 + 0.205 * math.sin(a)
            uv_sphere(
                "Parafuso decorativo da roda",
                (px, y + side * 0.15, pz),
                (0.027, 0.018, 0.027),
                branco_puro
            )

        # Arco do para-lama
        torus(
            "Detalhe do cubo da roda",
            (x, y + side * 0.12, 0.68),
            0.16, 0.018, metal_escuro,
            rot=(math.radians(90), 0, 0)
        )

# ------------------------------------------------------------
# Frente: grade, faróis e entradas de ar
# ------------------------------------------------------------

bevel_cube("Grade frontal", (-2.285, 0, 1.03), (0.045, 0.88, 0.27), metal_escuro, 0.045)

# Barras horizontais da grade
for z in (0.96, 1.03, 1.10):
    bevel_cube("Barra cromada da grade", (-2.315, 0, z), (0.025, 0.76, 0.018), metal, 0.008)

for side in (-1, 1):
    bevel_cube(
        "Farol dianteiro",
        (-2.285, side * 0.66, 1.34),
        (0.075, 0.43, 0.19),
        led, 0.07
    )
    bevel_cube(
        "Indicador dianteiro",
        (-2.33, side * 0.83, 1.30),
        (0.035, 0.12, 0.09),
        amarelo, 0.025
    )
    bevel_cube(
        "Entrada de ar dianteira",
        (-2.30, side * 0.62, 0.88),
        (0.035, 0.28, 0.10),
        metal_escuro, 0.025
    )

# Emblema frontal
uv_sphere("Emblema frontal", (-2.34, 0, 1.23), (0.035, 0.095, 0.095), metal)

# ------------------------------------------------------------
# Traseira: lanternas e escapamentos
# ------------------------------------------------------------

for side in (-1, 1):
    bevel_cube(
        "Lanterna traseira",
        (2.285, side * 0.66, 1.34),
        (0.055, 0.42, 0.16),
        vermelho, 0.055
    )
    cylinder(
        "Ponteira do escapamento",
        (2.30, side * 0.53, 0.78),
        0.075, 0.16, metal,
        rot=(0, math.radians(90), 0)
    )

# ------------------------------------------------------------
# Portas, maçanetas, retrovisores e detalhes laterais
# ------------------------------------------------------------

for side in (-1, 1):
    for x in (-0.42, 0.78):
        bevel_cube(
            "Maçaneta cromada",
            (x, side * 0.995, 1.34),
            (0.24, 0.045, 0.055),
            metal, 0.025
        )

    # Retrovisor
    bevel_cube(
        "Haste do retrovisor",
        (-0.70, side * 0.94, 1.79),
        (0.12, 0.20, 0.075),
        preto, 0.035
    )
    bevel_cube(
        "Retrovisor branco",
        (-0.72, side * 1.08, 1.84),
        (0.28, 0.20, 0.17),
        branco, 0.07
    )
    bevel_cube(
        "Espelho do retrovisor",
        (-0.72, side * 1.185, 1.84),
        (0.025, 0.045, 0.105),
        vidro, 0.012
    )

# Linhas esportivas no capô
for side in (-1, 1):
    bevel_cube(
        "Vinco esportivo do capô",
        (-1.43, side * 0.52, 1.55),
        (1.05, 0.035, 0.018),
        branco_puro, 0.008
    )

# ------------------------------------------------------------
# Parentar todas as peças ao controlador
# ------------------------------------------------------------

for obj in pecas:
    obj.parent = carro

# ------------------------------------------------------------
# Animação de rotação de 360 graus no eixo Z
# ------------------------------------------------------------

carro.rotation_euler = (0, 0, 0)
carro.keyframe_insert(
    data_path="rotation_euler",
    frame=1,
    group="Rotação 360 graus"
)

carro.rotation_euler = (0, 0, math.radians(360))
carro.keyframe_insert(
    data_path="rotation_euler",
    frame=120,
    group="Rotação 360 graus"
)

if carro.animation_data and carro.animation_data.action:
    for fc in carro.animation_data.action.fcurves:
        for key in fc.keyframe_points:
            key.interpolation = "LINEAR"

# ------------------------------------------------------------
# Iluminação de estúdio
# ------------------------------------------------------------

def area_light(nome, pos, energia, tamanho, cor=(1.0, 1.0, 1.0)):
    data = bpy.data.lights.new(nome, type="AREA")
    data.energy = energia
    data.shape = "DISK"
    data.size = tamanho
    data.color = cor
    obj = bpy.data.objects.new(nome, data)
    scene.collection.objects.link(obj)
    obj.location = pos
    target = mathutils.Vector((0, 0, 1.0))
    direction = target - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return obj

area_light("Luz principal suave", (-4.5, -5.5, 7.0), 1250, 5.0)
area_light("Luz de preenchimento", (1.5, -4.0, 4.5), 850, 4.0)
area_light("Luz de recorte traseira", (3.5, 4.0, 6.0), 1500, 4.0)
area_light("Luz frontal", (-5.0, 1.5, 3.5), 650, 3.0)

# ------------------------------------------------------------
# Câmera
# ------------------------------------------------------------

bpy.ops.object.camera_add(location=(-7.2, -8.5, 4.6))
camera = bpy.context.object
camera.name = "Câmera de apresentação"
target = mathutils.Vector((0, 0, 1.15))
direction = target - camera.location
camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
camera.data.lens = 52
scene.camera = camera

# ------------------------------------------------------------
# Ambiente e visualização
# ------------------------------------------------------------

world = scene.world
if world is None:
    world = bpy.data.worlds.new("Ambiente de estúdio")
    scene.world = world

world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.055, 0.065, 0.085, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.45

scene.view_settings.view_transform = "AgX"
scene.render.image_settings.file_format = "PNG"

# Deixar a animação no primeiro quadro e selecionar o carro
scene.frame_set(1)
bpy.ops.object.select_all(action="DESELECT")
carro.select_set(True)
bpy.context.view_layer.objects.active = carro

# Enquadramento inicial das viewports 3D
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_distance = 7.5
            area.spaces.active.region_3d.view_location = (0, 0, 1.1)

# Fim do script: não salvar nem exportar arquivos.
