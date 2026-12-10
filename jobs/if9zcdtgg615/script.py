import bpy
import math
from mathutils import Vector

# CACHORRO 3D ESTILIZADO ANDANDO
# Script compativel com Blender: cria o modelo, camera, luzes e caminhada em loop.

# 1) Limpar a cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# 2) Materiais
def material(nome, cor, rugosidade=0.75):
    m = bpy.data.materials.new(nome)
    m.diffuse_color = (*cor, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*cor, 1)
        bsdf.inputs["Roughness"].default_value = rugosidade
    return m

caramelo = material("Pelo caramelo", (0.48, 0.22, 0.075))
caramelo_claro = material("Pelo caramelo claro", (0.72, 0.40, 0.16))
creme = material("Focinho e patas creme", (0.88, 0.73, 0.53))
marrom = material("Orelhas e boca", (0.16, 0.055, 0.025))
preto = material("Olhos e nariz", (0.012, 0.009, 0.007), 0.25)
rosa = material("Interior das orelhas", (0.48, 0.16, 0.13))
chao_mat = material("Chao cinza azulado", (0.20, 0.23, 0.27))

# 3) Funcoes
def suavizar(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj

def esfera(nome, pos, escala, mat, pai=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=pos)
    o = bpy.context.object
    o.name = nome
    o.scale = escala
    o.data.materials.append(mat)
    suavizar(o)
    if pai:
        # Preserva a posicao mundial ao definir o pai
        mundo = o.matrix_world.copy()
        o.parent = pai
        o.matrix_world = mundo
    return o

def cilindro(nome, inicio, fim, raio, mat, pai=None, raio_fim=None):
    a, b = Vector(inicio), Vector(fim)
    d = b - a
    bpy.ops.mesh.primitive_cone_add(
        vertices=24,
        radius1=raio,
        radius2=raio if raio_fim is None else raio_fim,
        depth=d.length,
        location=(a + b) / 2
    )
    o = bpy.context.object
    o.name = nome
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    o.data.materials.append(mat)
    suavizar(o)
    if pai:
        mundo = o.matrix_world.copy()
        o.parent = pai
        o.matrix_world = mundo
    return o

def vazio(nome, pos):
    o = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(o)
    o.location = pos
    return o

def animar_rotacao(obj, eixo, pontos):
    for quadro, valor in pontos:
        obj.rotation_euler[eixo] = valor
        obj.keyframe_insert(data_path="rotation_euler", index=eixo, frame=quadro)
    # Repeticao continua da animacao
    if obj.animation_data and obj.animation_data.action:
        try:
            for fc in obj.animation_data.action.fcurves:
                if fc.data_path == "rotation_euler" and fc.array_index == eixo:
                    fc.modifiers.new(type="CYCLES")
        except Exception:
            # Os keyframes continuam funcionando mesmo em versoes com nova API de acoes.
            pass

def animar_z(obj, pontos):
    for quadro, valor in pontos:
        obj.location.z = valor
        obj.keyframe_insert(data_path="location", index=2, frame=quadro)
    if obj.animation_data and obj.animation_data.action:
        try:
            for fc in obj.animation_data.action.fcurves:
                if fc.data_path == "location" and fc.array_index == 2:
                    fc.modifiers.new(type="CYCLES")
        except Exception:
            pass

# 4) Corpo e peito
esfera("Tronco", (0, 0, 1.08), (0.86, 0.34, 0.40), caramelo)
esfera("Peito", (0.57, 0, 1.08), (0.36, 0.34, 0.39), caramelo_claro)
esfera("Barriga", (0.00, 0, 0.82), (0.56, 0.29, 0.16), creme)
esfera("Pescoco", (0.70, 0, 1.28), (0.30, 0.29, 0.37), caramelo)

# 5) Cabeca: pivo na base para balancar suavemente
cabeca_pivo = vazio("Pivo da cabeca", (0.82, 0, 1.48))
esfera("Cabeca", (0.99, 0, 1.62), (0.39, 0.33, 0.37), caramelo, cabeca_pivo)
esfera("Focinho", (1.28, 0, 1.47), (0.27, 0.245, 0.19), creme, cabeca_pivo)
esfera("Nariz", (1.50, 0, 1.50), (0.095, 0.13, 0.095), preto, cabeca_pivo)
esfera("Queixo", (1.29, 0, 1.38), (0.20, 0.19, 0.075), creme, cabeca_pivo)

# Olhos nos dois lados da cabeca
for lado, nome in [(-1, "visivel"), (1, "oposto")]:
    esfera("Olho " + nome, (1.10, lado * 0.292, 1.70),
           (0.045, 0.035, 0.060), preto, cabeca_pivo)
    esfera("Brilho " + nome, (1.115, lado * 0.321, 1.724),
           (0.013, 0.010, 0.016), creme, cabeca_pivo)

# Orelhas caidas
for lado, nome in [(-1, "visivel"), (1, "oposta")]:
    o = esfera("Orelha " + nome, (0.79, lado * 0.245, 1.39),
               (0.145, 0.105, 0.27), marrom, cabeca_pivo)
    o.rotation_euler[1] = -0.25
    dentro = esfera("Interior da orelha " + nome,
                    (0.82, lado * 0.325, 1.39),
                    (0.085, 0.022, 0.19), rosa, cabeca_pivo)
    dentro.rotation_euler[1] = -0.25

# 6) Quatro pernas articuladas, com pivôs no alto de cada perna
pernas = {}
dados_pernas = [
    ("Frente perto", 0.54, -0.235, "frente_perto"),
    ("Frente longe", 0.54,  0.235, "frente_longe"),
    ("Tras perto", -0.57, -0.235, "tras_perto"),
    ("Tras longe", -0.57,  0.235, "tras_longe"),
]
for nome, x, y, chave in dados_pernas:
    p = vazio("Articulacao " + nome, (x, y, 0.91))
    pernas[chave] = p
    esfera("Musculo " + nome, (x, y, 0.73), (0.17, 0.15, 0.24),
           caramelo_claro if "Frente" in nome else caramelo, p)
    cilindro("Canela " + nome, (x, y, 0.76), (x + 0.025, y, 0.27),
             0.115, caramelo, p, 0.075)
    esfera("Pata " + nome, (x + 0.11, y - 0.005, 0.20),
           (0.19, 0.14, 0.105), creme, p)

# 7) Cauda articulada
cauda_pivo = vazio("Pivo da cauda", (-0.79, 0, 1.22))
cilindro("Cauda", (-0.79, 0, 1.22), (-1.35, 0, 1.55),
         0.12, caramelo_claro, cauda_pivo, 0.065)
esfera("Ponta da cauda", (-1.35, 0, 1.55),
       (0.11, 0.105, 0.11), caramelo_claro, cauda_pivo)

# 8) Caminhada em ciclo de 24 quadros
cena = bpy.context.scene
cena.frame_start = 1
cena.frame_end = 24
cena.render.fps = 24

amplitude = 0.48
padroes = {
    "frente_perto": [(1, -amplitude), (7, 0), (13, amplitude), (19, 0), (25, -amplitude)],
    "tras_longe":   [(1, amplitude), (7, 0), (13, -amplitude), (19, 0), (25, amplitude)],
    "frente_longe": [(1, amplitude), (7, 0), (13, -amplitude), (19, 0), (25, amplitude)],
    "tras_perto":   [(1, -amplitude), (7, 0), (13, amplitude), (19, 0), (25, -amplitude)],
}
for chave, pontos in padroes.items():
    animar_rotacao(pernas[chave], 1, pontos)

animar_z(cabeca_pivo, [(1, 1.48), (7, 1.51), (13, 1.48), (19, 1.51), (25, 1.48)])
animar_rotacao(cauda_pivo, 1, [(1, -0.28), (7, 0.28), (13, -0.28), (19, 0.28), (25, -0.28)])

# Corpo sobe e desce levemente durante os passos
tronco = bpy.data.objects.get("Tronco")
animar_z(tronco, [(1, 1.08), (7, 1.12), (13, 1.08), (19, 1.12), (25, 1.08)])

# Interpolacao suave dos keyframes, se a API permitir
for obj in list(pernas.values()) + [cabeca_pivo, cauda_pivo, tronco]:
    if obj.animation_data and obj.animation_data.action:
        try:
            for fc in obj.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
        except Exception:
            pass

# 9) Piso pequeno, apenas como base
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0.02))
piso = bpy.context.object
piso.name = "Piso"
piso.data.materials.append(chao_mat)

# 10) Iluminacao
bpy.ops.object.light_add(type="AREA", location=(1.5, -4.0, 5.0))
luz = bpy.context.object
luz.name = "Luz principal"
luz.data.energy = 650
luz.data.shape = "DISK"
luz.data.size = 4.0
luz.rotation_euler = (math.radians(25), 0, math.radians(-15))

bpy.ops.object.light_add(type="AREA", location=(-3.0, 2.5, 3.5))
preenchimento = bpy.context.object
preenchimento.name = "Luz de preenchimento"
preenchimento.data.energy = 350
preenchimento.data.size = 3.0
preenchimento.rotation_euler = (math.radians(25), 0, math.radians(145))

# 11) Camera enquadrada no cachorro
bpy.ops.object.camera_add(location=(3.0, -6.5, 2.65))
camera = bpy.context.object
camera.name = "Camera"
alvo = Vector((0.0, 0.0, 0.90))
camera.rotation_euler = (alvo - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.type = "ORTHO"
camera.data.ortho_scale = 4.2
cena.camera = camera

# 12) Render e visualizacao inicial
cena.render.engine = "BLENDER_EEVEE_NEXT"
cena.render.resolution_x = 900
cena.render.resolution_y = 700
cena.render.resolution_percentage = 100
cena.view_settings.view_transform = "Standard"
cena.frame_set(1)

# Abrir a visualizacao da camera nas areas 3D, para o modelo aparecer logo.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"

# Selecionar o tronco
bpy.ops.object.select_all(action="DESELECT")
tronco.select_set(True)
bpy.context.view_layer.objects.active = tronco
