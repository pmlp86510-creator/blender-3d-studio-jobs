import bpy
import math
from mathutils import Vector

# ============================================================
# CACHORRO 3D - MODELO ESTILIZADO E ANIMACAO DE CAMINHADA
# Sem piso, sem plataforma e sem objetos de cenario.
# Script para Blender 3.6+ / 4.x.
# ============================================================

# -------------------- LIMPAR A CENA --------------------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# -------------------- MATERIAIS --------------------
def criar_material(nome, cor, roughness=0.78):
    material = bpy.data.materials.new(nome)
    material.diffuse_color = (*cor, 1.0)
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*cor, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
    return material

PELO = criar_material("Pelo - caramelo", (0.48, 0.235, 0.085))
PELO_CLARO = criar_material("Pelo - dourado", (0.68, 0.39, 0.16))
CREME = criar_material("Pelo - creme", (0.88, 0.76, 0.59))
ORELHA = criar_material("Orelhas - marrom", (0.19, 0.065, 0.035))
ORELHA_INTERNA = criar_material("Interior das orelhas", (0.43, 0.16, 0.13))
PRETO = criar_material("Olhos e nariz", (0.012, 0.009, 0.007), 0.28)
BRILHO = criar_material("Brilho dos olhos", (1.0, 0.94, 0.80), 0.25)

# -------------------- FUNCOES DE MODELAGEM --------------------
def suavizar(obj):
    if obj.type == "MESH":
        for polygon in obj.data.polygons:
            polygon.use_smooth = True
    return obj

def esfera(nome, localizacao, escala, material, pai=None):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=40, ring_count=24, radius=1, location=localizacao
    )
    obj = bpy.context.object
    obj.name = nome
    obj.scale = escala
    obj.data.materials.append(material)
    suavizar(obj)
    if pai is not None:
        mundo = obj.matrix_world.copy()
        obj.parent = pai
        obj.matrix_world = mundo
    return obj

def capsule(nome, inicio, fim, raio, material, pai=None, raio_fim=None):
    """Cria um segmento arredondado usando cilindro entre duas juntas esfericas."""
    a = Vector(inicio)
    b = Vector(fim)
    direcao = b - a
    r2 = raio if raio_fim is None else raio_fim

    bpy.ops.mesh.primitive_cone_add(
        vertices=32,
        radius1=raio,
        radius2=r2,
        depth=direcao.length,
        location=(a + b) * 0.5
    )
    obj = bpy.context.object
    obj.name = nome
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direcao.to_track_quat("Z", "Y")
    obj.data.materials.append(material)
    suavizar(obj)

    esfera(nome + " - junta A", a, (raio, raio, raio), material)
    esfera(nome + " - junta B", b, (r2, r2, r2), material)

    if pai is not None:
        mundo = obj.matrix_world.copy()
        obj.parent = pai
        obj.matrix_world = mundo
    return obj

def pivo(nome, localizacao):
    obj = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(obj)
    obj.location = localizacao
    obj.empty_display_type = "SPHERE"
    obj.empty_display_size = 0.08
    return obj

def animar_eixo(obj, eixo, chaves):
    for quadro, valor in chaves:
        obj.rotation_euler[eixo] = valor
        obj.keyframe_insert(
            data_path="rotation_euler", index=eixo, frame=quadro,
            group="Caminhada"
        )
    if obj.animation_data and obj.animation_data.action:
        try:
            for curva in obj.animation_data.action.fcurves:
                if curva.data_path == "rotation_euler" and curva.array_index == eixo:
                    curva.modifiers.new(type="CYCLES")
                    for ponto in curva.keyframe_points:
                        ponto.interpolation = "BEZIER"
        except Exception:
            pass

# -------------------- TRONCO --------------------
# Silhueta alongada e ligeiramente mais alta na parte dianteira.
esfera("Tronco principal", (-0.10, 0.0, 1.12), (0.88, 0.34, 0.40), PELO)
esfera("Volume do peito", (0.49, 0.0, 1.13), (0.39, 0.345, 0.43), PELO_CLARO)
esfera("Parte inferior do peito", (0.59, -0.005, 0.91), (0.24, 0.285, 0.20), CREME)
esfera("Barriga", (-0.08, 0.0, 0.88), (0.54, 0.285, 0.16), PELO_CLARO)

# Pescoço inclinado que une o tronco a cabeca.
pescoco = esfera("Pescoco", (0.70, 0.0, 1.34), (0.30, 0.285, 0.40), PELO)
pescoco.rotation_euler[1] = math.radians(-17)

# -------------------- CABECA --------------------
cabeca_pivo = pivo("Controle da cabeca", (0.78, 0.0, 1.53))
esfera("Craneo", (0.98, 0.0, 1.68), (0.405, 0.335, 0.385), PELO, cabeca_pivo)
esfera("Bochecha proxima", (1.04, -0.205, 1.52), (0.235, 0.16, 0.205), PELO_CLARO, cabeca_pivo)
esfera("Bochecha distante", (1.04, 0.205, 1.52), (0.235, 0.16, 0.205), PELO_CLARO, cabeca_pivo)

# Focinho projetado para a frente, com volume superior e queixo.
esfera("Focinho", (1.285, 0.0, 1.545), (0.285, 0.235, 0.205), CREME, cabeca_pivo)
esfera("Queixo", (1.245, 0.0, 1.405), (0.205, 0.185, 0.075), CREME, cabeca_pivo)
esfera("Nariz", (1.525, 0.0, 1.59), (0.095, 0.132, 0.092), PRETO, cabeca_pivo)

# Olhos nas laterais; o olho proximo fica claramente visivel na vista 3/4.
for lado, nome in [(-1, "proximo"), (1, "distante")]:
    esfera("Olho " + nome, (1.105, lado * 0.302, 1.765),
           (0.052, 0.036, 0.068), PRETO, cabeca_pivo)
    esfera("Reflexo do olho " + nome, (1.119, lado * 0.332, 1.789),
           (0.016, 0.012, 0.020), BRILHO, cabeca_pivo)

# Orelhas caidas, com volume e interior discreto.
for lado, nome in [(-1, "proxima"), (1, "distante")]:
    o = esfera("Orelha " + nome, (0.82, lado * 0.255, 1.50),
               (0.175, 0.115, 0.30), ORELHA, cabeca_pivo)
    o.rotation_euler[1] = math.radians(-22)
    o.rotation_euler[0] = lado * math.radians(8)
    dentro = esfera("Interior da orelha " + nome,
                    (0.845, lado * 0.345, 1.50),
                    (0.105, 0.025, 0.215), ORELHA_INTERNA, cabeca_pivo)
    dentro.rotation_euler[1] = math.radians(-22)

# -------------------- QUATRO PERNAS --------------------
# Cada conjunto de perna tem um pivô no quadril e formas em coordenadas mundiais.
# O parent inverse preserva a posicao e permite girar em torno do quadril.
pernas = {}
config_pernas = [
    ("Dianteira proxima", 0.53, -0.235, "front_near"),
    ("Dianteira distante", 0.53,  0.235, "front_far"),
    ("Traseira proxima", -0.62, -0.235, "rear_near"),
    ("Traseira distante", -0.62,  0.235, "rear_far"),
]

for nome, x, y, chave in config_pernas:
    quadril_z = 0.94 if "Dianteira" in nome else 0.91
    controle = pivo("Pivo " + nome, (x, y, quadril_z))
    pernas[chave] = controle

    # Coxa cheia, canela afunilada e pata larga.
    esfera("Coxa " + nome, (x, y, quadril_z - 0.17),
           (0.185, 0.155, 0.255), PELO_CLARO if "Dianteira" in nome else PELO)
    capsule("Canela " + nome,
            (x, y, quadril_z - 0.27),
            (x + 0.025, y, 0.285),
            0.105, PELO, raio_fim=0.078)
    esfera("Pata " + nome, (x + 0.105, y - 0.012, 0.245),
           (0.205, 0.145, 0.105), CREME)

# -------------------- CAUDA --------------------
cauda_pivo = pivo("Pivo da cauda", (-0.88, 0.0, 1.25))
cauda = capsule("Cauda curvada",
                (-0.88, 0.0, 1.25),
                (-1.32, 0.0, 1.55),
                0.115, PELO_CLARO, raio_fim=0.065)
ponta = esfera("Ponta da cauda", (-1.34, 0.0, 1.56),
               (0.105, 0.09, 0.105), PELO_CLARO)

# -------------------- ANIMACAO DE CAMINHADA --------------------
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 24
scene.render.fps = 24

amplitude = math.radians(27)
padroes = {
    "front_near": [(1, -amplitude), (7, 0.0), (13, amplitude), (19, 0.0), (25, -amplitude)],
    "rear_far":   [(1, amplitude), (7, 0.0), (13, -amplitude), (19, 0.0), (25, amplitude)],
    "front_far":  [(1, amplitude), (7, 0.0), (13, -amplitude), (19, 0.0), (25, amplitude)],
    "rear_near":  [(1, -amplitude), (7, 0.0), (13, amplitude), (19, 0.0), (25, -amplitude)],
}
for nome, chaves in padroes.items():
    animar_eixo(pernas[nome], 1, chaves)

# Cabeça e cauda acompanham o ritmo sem movimentos exagerados.
animar_eixo(cabeca_pivo, 1, [
    (1, math.radians(-1)), (7, math.radians(2)),
    (13, math.radians(-1)), (19, math.radians(2)),
    (25, math.radians(-1))
])
animar_eixo(cauda_pivo, 1, [
    (1, math.radians(-13)), (7, math.radians(13)),
    (13, math.radians(-13)), (19, math.radians(13)),
    (25, math.radians(-13))
])

# Leve oscilacao vertical do corpo.
tronco = bpy.data.objects.get("Tronco principal")
for quadro, altura in [(1, 1.12), (7, 1.155), (13, 1.12), (19, 1.155), (25, 1.12)]:
    tronco.location.z = altura
    tronco.keyframe_insert(data_path="location", index=2, frame=quadro, group="Caminhada")
if tronco.animation_data and tronco.animation_data.action:
    try:
        for curva in tronco.animation_data.action.fcurves:
            if curva.data_path == "location" and curva.array_index == 2:
                curva.modifiers.new(type="CYCLES")
                for ponto in curva.keyframe_points:
                    ponto.interpolation = "BEZIER"
    except Exception:
        pass

# -------------------- ILUMINACAO E FUNDO --------------------
# Nao criar plano, piso, plataforma ou qualquer geometria de cenario.
if scene.world is None:
    scene.world = bpy.data.worlds.new("Fundo do estudio")
scene.world.use_nodes = True
background = scene.world.node_tree.nodes.get("Background")
if background:
    background.inputs["Color"].default_value = (0.045, 0.055, 0.075, 1.0)
    background.inputs["Strength"].default_value = 0.8

bpy.ops.object.light_add(type="AREA", location=(1.0, -4.0, 4.5))
luz_principal = bpy.context.object
luz_principal.name = "Luz principal"
luz_principal.data.energy = 520
luz_principal.data.shape = "DISK"
luz_principal.data.size = 4.0
luz_principal.rotation_euler = (math.radians(25), 0.0, math.radians(-12))

bpy.ops.object.light_add(type="AREA", location=(-3.0, 2.8, 3.2))
luz_recorte = bpy.context.object
luz_recorte.name = "Luz de recorte"
luz_recorte.data.energy = 360
luz_recorte.data.size = 3.0
luz_recorte.rotation_euler = (math.radians(28), 0.0, math.radians(145))

# -------------------- CAMERA --------------------
bpy.ops.object.camera_add(location=(2.65, -6.8, 2.55))
camera = bpy.context.object
camera.name = "Camera - personagem inteiro"
alvo = Vector((0.0, 0.0, 1.0))
camera.rotation_euler = (alvo - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.type = "ORTHO"
camera.data.ortho_scale = 3.9
scene.camera = camera

# -------------------- CONFIGURACAO FINAL --------------------
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 900
scene.render.resolution_y = 700
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "Standard"
scene.frame_set(1)

# Abrir a viewport na camera para enquadrar o personagem ao executar.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"

# Selecionar o corpo principal.
bpy.ops.object.select_all(action="DESELECT")
tronco.select_set(True)
bpy.context.view_layer.objects.active = tronco

# FIM: nao salvar nem exportar arquivos automaticamente.
