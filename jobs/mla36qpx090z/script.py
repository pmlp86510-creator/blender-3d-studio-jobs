import bpy
import math
from mathutils import Vector

# Blender 3.6 / 4.x / 5.x. Execute no editor de texto do Blender.
# Sem imagens, sem texturas procedurais, sem piso e sem salvar/exportar.
# Eixo X: comprimento (frente em +X). Porta no lado Y negativo.
# Animacao: fechada 1-25, abre 25-65, aberta 65-110,
# fecha 110-150 e permanece fechada ate 180.
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 180
scene.render.fps = 30
scene.render.resolution_x = 1400
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
try:
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
except TypeError:
    scene.render.engine = 'BLENDER_EEVEE'
try:
    scene.view_settings.view_transform = 'AgX'
except TypeError:
    scene.view_settings.view_transform = 'Standard'


def material(nome, cor, rugosidade=0.5, metal=0.0, brilho=0.0):
    mat = bpy.data.materials.new(nome)
    mat.diffuse_color = (*cor, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*cor, 1)
    bsdf.inputs['Roughness'].default_value = rugosidade
    bsdf.inputs['Metallic'].default_value = metal
    if brilho:
        emissao = bsdf.inputs.get('Emission Color')
        if emissao is None:
            emissao = bsdf.inputs.get('Emission')
        if emissao is not None:
            emissao.default_value = (*cor, 1)
        forca = bsdf.inputs.get('Emission Strength')
        if forca is not None:
            forca.default_value = brilho
    return mat


amarelo = material('Amarelo vibrante', (1.0, 0.68, 0.012), 0.36)
preto = material('Contornos pretos', (0.012, 0.016, 0.023), 0.55)
vidro = material('Janelas escuras sem textura', (0.027, 0.065, 0.095), 0.25)
pneu = material('Pneus cinza grafite', (0.075, 0.082, 0.095), 0.8)
cinza = material('Rodas cinzas', (0.43, 0.48, 0.54), 0.42, 0.15)
cinza_claro = material('Detalhes cinza claro', (0.69, 0.74, 0.78), 0.38)
farol = material('Farois creme', (1.0, 0.94, 0.69), 0.27, brilho=0.3)
vermelho = material('Lanternas vermelhas', (0.85, 0.025, 0.025), 0.38)
laranja = material('Setas laranja', (1.0, 0.25, 0.015), 0.4)
interior = material('Interior escuro', (0.095, 0.115, 0.13), 0.8)

colecao = bpy.data.collections.new('ONIBUS - modelo e porta animada')
scene.collection.children.link(colecao)


def organizar(obj):
    for col in list(obj.users_collection):
        col.objects.unlink(obj)
    colecao.objects.link(obj)
    return obj


def acabamento(obj, mat):
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def caixa(nome, centro, tamanho, mat, raio=0.08, pai=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=centro)
    obj = organizar(bpy.context.object)
    obj.name = nome
    obj.dimensions = tamanho
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    acabamento(obj, mat)
    if raio > 0:
        bevel = obj.modifiers.new('Cantos arredondados', 'BEVEL')
        bevel.width = min(raio, min(tamanho) * 0.45)
        bevel.segments = 4
        # Aplicado para que os cantos tambem aparecam em exportacoes.
        bpy.ops.object.modifier_apply(modifier=bevel.name)
        normais = obj.modifiers.new('Normais suaves', 'WEIGHTED_NORMAL')
        normais.keep_sharp = True
        bpy.ops.object.modifier_apply(modifier=normais.name)
    if pai is not None:
        obj.parent = pai
        # As coordenadas fornecidas passam a ser locais ao eixo da porta.
        obj.location = centro
    return obj


def cilindro(nome, centro, raio, largura, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=raio,
                                      depth=largura, location=centro,
                                      rotation=(math.pi / 2, 0, 0))
    obj = organizar(bpy.context.object)
    obj.name = nome
    acabamento(obj, mat)
    bevel = obj.modifiers.new('Bordas suaves', 'BEVEL')
    bevel.width = min(0.075, largura * 0.25)
    bevel.segments = 3
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    return obj


# Chassi e carroceria modular: o vao da porta fica realmente livre.
caixa('Chassi', (0, 0, 0.65), (10.3, 2.5, 0.38), preto, 0.15)
caixa('Base amarela arredondada', (0, 0, 0.98), (10.65, 2.68, 0.6), amarelo, 0.22)
caixa('Piso interno do veiculo (nao e piso de cenario)', (0, 0, 1.25),
      (10.3, 2.42, 0.12), interior, 0.035)
# Laterais inferiores com recorte na entrada (X 3.25 a 4.75).
caixa('Lateral esquerda inferior', (0, 1.28, 1.95), (10.4, 0.2, 1.72), amarelo)
caixa('Lateral direita antes da porta', (-0.98, -1.28, 1.95),
      (8.46, 0.2, 1.72), amarelo)
caixa('Coluna dianteira ao lado da porta', (4.98, -1.28, 2.06),
      (0.46, 0.2, 1.95), amarelo)
caixa('Traseira arredondada', (-5.08, 0, 2.08), (0.36, 2.62, 1.98), amarelo, 0.16)
caixa('Nariz arredondado', (5.03, 0, 1.66), (0.48, 2.65, 0.83), amarelo, 0.18)
caixa('Faixa preta entre andares', (0, 0, 3.06), (10.6, 2.75, 0.16), preto, 0.06)
caixa('Carroceria segundo andar', (0, 0, 3.97), (10.48, 2.68, 1.7), amarelo, 0.22)
caixa('Contorno preto do teto', (0, 0, 4.83), (10.42, 2.71, 0.13), preto, 0.06)
caixa('Teto amarelo arredondado', (0, 0, 4.98), (10.46, 2.72, 0.28), amarelo, 0.13)

# Janelas opacas e escuras: materiais lisos, sem imagens e sem transparencia.
for lado in (-1, 1):
    y = lado * 1.38
    for i, x in enumerate((-4.14, -2.48, -0.82, 0.84, 2.5, 4.16)):
        caixa('Moldura superior %s %s' % (lado, i), (x, y, 4.01),
              (1.55, 0.09, 1.22), preto, 0.04)
        caixa('Janela superior %s %s' % (lado, i), (x, y + lado * 0.05, 4.01),
              (1.38, 0.045, 1.04), vidro, 0.02)
    posicoes = (-4.1, -2.43, -0.76, 0.91, 2.4) if lado == -1 else (-4.1, -2.43, -0.76, 0.91, 2.58, 4.15)
    for i, x in enumerate(posicoes):
        largura = 1.25 if lado == -1 and i == 4 else 1.48
        caixa('Moldura inferior %s %s' % (lado, i), (x, y, 2.47),
              (largura, 0.09, 0.94), preto, 0.04)
        caixa('Janela inferior %s %s' % (lado, i), (x, y + lado * 0.05, 2.47),
              (largura - 0.15, 0.045, 0.78), vidro, 0.02)
    caixa('Friso lateral traseiro %s' % lado, (-1.03, lado * 1.405, 1.33),
          (8.3, 0.06, 0.12), preto, 0.025)

for z, altura in ((2.49, 1.03), (4.0, 1.23)):
    caixa('Moldura para-brisa %.1f' % z, (5.28, 0, z), (0.09, 2.42, altura), preto, 0.04)
    caixa('Para-brisa %.1f' % z, (5.335, 0, z), (0.035, 2.22, altura - 0.18), vidro, 0.014)
    caixa('Divisoria para-brisa %.1f' % z, (5.36, 0, z), (0.03, 0.065, altura - 0.15), preto, 0.01)
    caixa('Moldura janela traseira %.1f' % z, (-5.3, 0, z), (0.08, 2.25, altura), preto, 0.035)
    caixa('Janela traseira %.1f' % z, (-5.35, 0, z), (0.035, 2.06, altura - 0.18), vidro, 0.01)

# Tres eixos, pneus cinza escuro e cubos cinza claro.
for eixo, x in enumerate((-3.65, -2.05, 3.3)):
    for lado in (-1, 1):
        y = lado * 1.36
        cilindro('Pneu %s %s' % (eixo, lado), (x, y, 0.78), 0.76, 0.37, pneu)
        cilindro('Aro preto %s %s' % (eixo, lado), (x, lado * 1.56, 0.78), 0.55, 0.06, preto)
        cilindro('Roda cinza %s %s' % (eixo, lado), (x, lado * 1.60, 0.78), 0.46, 0.07, cinza)
        cilindro('Cubo %s %s' % (eixo, lado), (x, lado * 1.65, 0.78), 0.19, 0.065, cinza_claro)
        for j in range(6):
            angulo = j * math.tau / 6
            cilindro('Parafuso %s %s %s' % (eixo, lado, j),
                     (x + math.cos(angulo) * 0.29, lado * 1.69,
                      0.78 + math.sin(angulo) * 0.29), 0.035, 0.018, preto)

# Porta unica com dobradica vertical: todos os detalhes seguem a folha.
caixa('Batente traseiro da porta', (3.25, -1.40, 2.10), (0.09, 0.1, 1.82), preto, 0.025)
caixa('Batente dianteiro da porta', (4.75, -1.40, 2.10), (0.09, 0.1, 1.82), preto, 0.025)
caixa('Batente superior da porta', (4.0, -1.40, 3.0), (1.59, 0.1, 0.10), preto, 0.025)
# Degraus sao parte do onibus, nao um plano externo de chao.
caixa('Degrau inferior', (4.0, -1.02, 1.30), (1.40, 0.58, 0.15), cinza, 0.04)
caixa('Degrau superior', (4.0, -0.59, 1.47), (1.40, 0.35, 0.16), interior, 0.035)
caixa('Fundo escuro da entrada', (4.0, 0.30, 2.10), (1.40, 0.08, 1.82), interior, 0.03)

pivot = bpy.data.objects.new('PORTA - eixo animado', None)
colecao.objects.link(pivot)
pivot.location = (4.70, -1.43, 2.10)
pivot.empty_display_type = 'PLAIN_AXES'
pivot.empty_display_size = 0.25
caixa('Folha da porta - contorno preto', (-0.70, 0, 0), (1.39, 0.13, 1.73), preto, 0.055, pivot)
caixa('Painel amarelo da porta', (-0.70, -0.074, -0.53), (1.23, 0.035, 0.49), amarelo, 0.015, pivot)
caixa('Vidro escuro da porta', (-0.70, -0.074, 0.28), (1.20, 0.035, 1.03), vidro, 0.015, pivot)
caixa('Travessa da porta', (-0.70, -0.103, -0.24), (1.27, 0.05, 0.08), preto, 0.015, pivot)
caixa('Macaneta', (-1.19, -0.12, -0.11), (0.08, 0.065, 0.25), cinza_claro, 0.025, pivot)
for quadro, graus in ((1, 0), (25, 0), (65, 82), (110, 82), (150, 0), (180, 0)):
    pivot.rotation_euler = (0, 0, math.radians(graus))
    pivot.keyframe_insert(data_path='rotation_euler', frame=quadro, group='Abrir e fechar porta')
# A interpolacao Bezier padrao suaviza a abertura e o fechamento.
for nome, quadro in (('FECHADA', 1), ('ABRINDO', 25), ('ABERTA', 65), ('FECHANDO', 110), ('FECHADA NOVAMENTE', 150)):
    scene.timeline_markers.new(nome, frame=quadro)

# Farois, grade, para-choques, retrovisores e lanternas.
caixa('Para-choque dianteiro', (5.32, 0, 1.02), (0.18, 2.58, 0.23), preto, 0.07)
caixa('Grade dianteira', (5.30, 0, 1.44), (0.10, 0.95, 0.32), preto, 0.04)
for z in (1.35, 1.44, 1.53):
    caixa('Barra da grade %.2f' % z, (5.36, 0, z), (0.025, 0.75, 0.025), cinza, 0.008)
for lado in (-1, 1):
    caixa('Contorno farol %s' % lado, (5.30, lado * 0.90, 1.52), (0.13, 0.49, 0.36), preto, 0.055)
    caixa('Farol %s' % lado, (5.38, lado * 0.90, 1.55), (0.04, 0.36, 0.22), farol, 0.015)
    caixa('Seta dianteira %s' % lado, (5.38, lado * 0.90, 1.37), (0.04, 0.29, 0.07), laranja, 0.014)
    caixa('Braco retrovisor %s' % lado, (4.96, lado * 1.58, 2.77), (0.16, 0.46, 0.09), preto, 0.03)
    caixa('Retrovisor %s' % lado, (5.01, lado * 1.80, 2.60), (0.24, 0.16, 0.43), amarelo, 0.06)
    caixa('Espelho %s' % lado, (4.87, lado * 1.80, 2.60), (0.035, 0.12, 0.30), vidro, 0.014)
    caixa('Contorno lanterna %s' % lado, (-5.31, lado * 0.98, 1.64), (0.09, 0.31, 0.66), preto, 0.04)
    caixa('Lanterna %s' % lado, (-5.37, lado * 0.98, 1.77), (0.04, 0.22, 0.28), vermelho, 0.015)
    caixa('Seta traseira %s' % lado, (-5.37, lado * 0.98, 1.48), (0.04, 0.22, 0.16), laranja, 0.015)
caixa('Para-choque traseiro', (-5.31, 0, 1.04), (0.15, 2.57, 0.23), preto, 0.055)

# Iluminacao de estudio sem plano de piso.
world = bpy.data.worlds.new('Ambiente suave sem textura')
scene.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.65, 0.72, 0.85, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.45


def apontar(obj, alvo):
    obj.rotation_euler = (Vector(alvo) - obj.location).to_track_quat('-Z', 'Y').to_euler()


for nome, pos, energia, tamanho in (
    ('Luz principal', (3, -8, 12), 1600, 8),
    ('Luz de preenchimento', (-5, -3, 7), 1000, 7),
    ('Luz de recorte', (0, 7, 10), 1900, 6),
):
    bpy.ops.object.light_add(type='AREA', location=pos)
    luz = bpy.context.object
    luz.name = nome
    luz.data.energy = energia
    luz.data.shape = 'DISK'
    luz.data.size = tamanho
    apontar(luz, (0, 0, 2.4))

bpy.ops.object.camera_add(location=(14, -19, 11))
camera = bpy.context.object
camera.name = 'Camera - frente e lado da porta'
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 15.6
camera.data.clip_end = 200
apontar(camera, (0, -0.1, 2.45))
scene.camera = camera
scene.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
pivot.select_set(True)
bpy.context.view_layer.objects.active = pivot
# Nenhuma chamada de salvamento, renderizacao ou exportacao.
