import bpy
import math
from mathutils import Vector

# CACHORRO 3D - malha organica integrada, materiais e caminhada
# Compatibilidade: Blender 4.2+

# Limpar a cena
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Materiais
def criar_material(nome, cor, rugosidade=0.72, metalico=0.0):
    mat = bpy.data.materials.new(nome)
    mat.diffuse_color = (*cor, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*cor, 1)
    bsdf.inputs['Roughness'].default_value = rugosidade
    bsdf.inputs['Metallic'].default_value = metalico
    return mat

pelagem = criar_material('Pelagem castanho dourado', (0.43, 0.19, 0.065))
orelha_interna = criar_material('Interior das orelhas', (0.22, 0.075, 0.035))
preto = criar_material('Nariz e olhos', (0.012, 0.008, 0.006), 0.24)
creme = criar_material('Focinho claro', (0.68, 0.43, 0.22))

# Cada volume se sobrepoe ao seguinte. O remesh transforma tudo em uma unica
# superficie organica, evitando pernas, pescoco e cabeca como pecas soltas.
pecas = []
def volume(nome, centro, escala, rotacao=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=24, location=centro)
    obj = bpy.context.object
    obj.name = nome
    obj.scale = escala
    obj.rotation_euler = rotacao
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    pecas.append(obj)
    return obj

# Tronco: peito, caixa toracica e garupa com transicoes largas
volume('Tronco', (-0.12, 0, 1.42), (1.02, 0.39, 0.43))
volume('Peito', (0.52, 0, 1.43), (0.53, 0.405, 0.48))
volume('Garupa', (-0.72, 0, 1.43), (0.48, 0.39, 0.43))

# Pescoco inclinado e cabeca
volume('Base do pescoco', (0.77, 0, 1.60), (0.40, 0.34, 0.43), (0, -0.32, 0))
volume('Pescoco superior', (0.98, 0, 1.78), (0.34, 0.30, 0.39), (0, -0.30, 0))
volume('Craneo', (1.18, 0, 1.91), (0.39, 0.315, 0.34))
volume('Bochechas', (1.30, 0, 1.80), (0.30, 0.29, 0.25))
volume('Focinho', (1.49, 0, 1.78), (0.34, 0.225, 0.17))
volume('Queixo', (1.45, 0, 1.68), (0.25, 0.19, 0.105))

# Orelhas curtas, largas na base e conectadas ao cranio
for lado in (-1, 1):
    volume('Base orelha', (1.06, lado * 0.205, 2.12), (0.16, 0.135, 0.20), (0, -0.18, lado * 0.12))
    volume('Ponta orelha', (1.00, lado * 0.225, 2.23), (0.115, 0.105, 0.19), (0, -0.24, lado * 0.12))

# Quatro patas: volumes longos sobrepostos ao peito/garupa e entre si
for x, traseira in ((0.53, False), (-0.72, True)):
    for lado in (-1, 1):
        y = lado * 0.255
        if traseira:
            volume('Coxa traseira', (x - 0.02, y, 1.12), (0.27, 0.205, 0.39), (0, -0.12, 0))
            volume('Junta traseira', (x + 0.045, y, 0.82), (0.17, 0.15, 0.28))
            volume('Canela traseira', (x + 0.12, y, 0.53), (0.115, 0.115, 0.27), (0, 0.10, 0))
            volume('Pata traseira', (x + 0.20, y, 0.19), (0.20, 0.145, 0.13))
        else:
            volume('Ombro', (x, y, 1.17), (0.235, 0.19, 0.37))
            volume('Braco dianteiro', (x + 0.015, y, 0.87), (0.145, 0.14, 0.34))
            volume('Antebraco', (x + 0.02, y, 0.54), (0.115, 0.115, 0.28))
            volume('Pata dianteira', (x + 0.09, y, 0.19), (0.19, 0.14, 0.13))

# Cauda curta e espessa, fundida a garupa
volume('Raiz da cauda', (-1.02, 0, 1.55), (0.25, 0.19, 0.19), (0, -0.30, 0))
volume('Meio da cauda', (-1.20, 0, 1.46), (0.22, 0.15, 0.15), (0, -0.52, 0))
volume('Ponta da cauda', (-1.34, 0, 1.34), (0.16, 0.12, 0.12), (0, -0.62, 0))

# Unir e remalhar em uma unica malha fechada
bpy.ops.object.select_all(action='DESELECT')
for obj in pecas:
    obj.select_set(True)
bpy.context.view_layer.objects.active = pecas[0]
bpy.ops.object.join()
dog = bpy.context.object
dog.name = 'CACHORRO_MALHA_ORGANICA'
remesh = dog.modifiers.new('Uniao_voxel', 'REMESH')
remesh.mode = 'VOXEL'
remesh.voxel_size = 0.022
bpy.context.view_layer.objects.active = dog
bpy.ops.object.modifier_apply(modifier=remesh.name)

suave = dog.modifiers.new('Suavizacao_organica', 'SMOOTH')
suave.factor = 1.35
suave.iterations = 8
bpy.ops.object.modifier_apply(modifier=suave.name)
sub = dog.modifiers.new('Detalhe_superficie', 'SUBSURF')
sub.levels = 1
sub.render_levels = 1

for face in dog.data.polygons:
    face.use_smooth = True
dog.data.materials.append(pelagem)

# Detalhes faciais como objetos pequenos e intencionais (nao partes anatomicas soltas)
def detalhe_esfera(nome, centro, escala, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=centro)
    obj = bpy.context.object
    obj.name = nome
    obj.scale = escala
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj

# Olhos posicionados nos dois lados da cabeca
for lado in (-1, 1):
    detalhe_esfera('Olho', (1.285, lado * 0.292, 1.965), (0.052, 0.027, 0.052), preto)
    detalhe_esfera('Brilho do olho', (1.30, lado * 0.314, 1.985), (0.014, 0.009, 0.014), creme)

# Nariz na ponta do focinho
detalhe_esfera('Nariz', (1.785, 0, 1.805), (0.075, 0.115, 0.075), preto)

# Boca discreta: curva escura de cada lado
for lado in (-1, 1):
    curva = bpy.data.curves.new('Linha da boca', 'CURVE')
    curva.dimensions = '3D'
    curva.bevel_depth = 0.009
    curva.bevel_resolution = 3
    spline = curva.splines.new('POLY')
    spline.points.add(2)
    pontos = [(1.73, lado * 0.10, 1.70), (1.62, lado * 0.19, 1.665), (1.48, lado * 0.20, 1.68)]
    for p, co in zip(spline.points, pontos):
        p.co = (*co, 1)
    obj = bpy.data.objects.new('Linha da boca', curva)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(preto)

# Esqueleto simples de quatro patas, coluna, pescoco, cabeca e cauda
arm_data = bpy.data.armatures.new('Armature_Cachorro')
arm = bpy.data.objects.new('RIG_CACHORRO', arm_data)
bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')

def bone(nome, head, tail, parent=None):
    b = arm_data.edit_bones.new(nome)
    b.head = head
    b.tail = tail
    if parent:
        b.parent = arm_data.edit_bones.get(parent)
    return b

bone('Root', (0, 0, 0.65), (0, 0, 1.05))
bone('Spine', (-0.90, 0, 1.43), (0.62, 0, 1.45), 'Root')
bone('Neck', (0.55, 0, 1.48), (1.02, 0, 1.82), 'Spine')
bone('Head', (1.02, 0, 1.82), (1.52, 0, 1.86), 'Neck')
bone('Tail', (-0.93, 0, 1.53), (-1.36, 0, 1.34), 'Spine')

# Ossos das pernas em dois segmentos para uma caminhada mais natural
for nome, x, y, xoff in (
    ('Front_L', 0.53, -0.255, 0.02), ('Front_R', 0.53, 0.255, 0.02),
    ('Back_L', -0.72, -0.255, 0.12), ('Back_R', -0.72, 0.255, 0.12)
):
    parent = 'Spine'
    upper = bone(nome + '_Upper', (x, y, 1.28), (x + xoff, y, 0.72), parent)
    bone(nome, (x + xoff, y, 0.72), (x + xoff + 0.07, y, 0.16), nome + '_Upper')

bpy.ops.object.mode_set(mode='OBJECT')

# Pesos por proximidade espacial: estaveis e sem depender do automatic weights
nomes_grupos = ['Spine', 'Neck', 'Head', 'Tail', 'Front_L_Upper', 'Front_L', 'Front_R_Upper', 'Front_R', 'Back_L_Upper', 'Back_L', 'Back_R_Upper', 'Back_R']
grupos = {n: dog.vertex_groups.new(name=n) for n in nomes_grupos}
for v in dog.data.vertices:
    x, y, z = v.co
    # Influencias simples por regiao, com transicoes suaves
    if x > 0.98 and z > 1.55:
        pesos = {'Head': 1.0}
    elif x > 0.62 and z > 1.25:
        pesos = {'Neck': 0.75, 'Head': 0.25}
    elif x < -1.0 and z > 1.1:
        pesos = {'Tail': 1.0}
    elif z < 0.95 and x > 0.05:
        pesos = {'Front_L': 0.5 if y < 0 else 0.0, 'Front_R': 0.5 if y >= 0 else 0.0,
                 'Front_L_Upper': 0.5 if y < 0 else 0.0, 'Front_R_Upper': 0.5 if y >= 0 else 0.0}
    elif z < 0.95 and x <= 0.05:
        pesos = {'Back_L': 0.5 if y < 0 else 0.0, 'Back_R': 0.5 if y >= 0 else 0.0,
                 'Back_L_Upper': 0.5 if y < 0 else 0.0, 'Back_R_Upper': 0.5 if y >= 0 else 0.0}
    else:
        pesos = {'Spine': 1.0}
    for nome, peso in pesos.items():
        if peso > 0:
            grupos[nome].add([v.index], peso, 'REPLACE')

mod = dog.modifiers.new('Deformacao_esqueleto', 'ARMATURE')
mod.object = arm
dog.parent = arm

# Animacao ciclica de caminhada: membros em pares diagonais
arm.animation_data_create()
for pb in arm.pose.bones:
    pb.rotation_mode = 'XYZ'

for nome, fase in (('Front_L_Upper', 1), ('Back_R_Upper', 1), ('Front_R_Upper', -1), ('Back_L_Upper', -1),
                   ('Front_L', -1), ('Back_R', -1), ('Front_R', 1), ('Back_L', 1)):
    pb = arm.pose.bones.get(nome)
    if pb:
        for frame, ang in ((1, -0.28), (7, 0.28), (13, -0.28), (19, 0.28), (25, -0.28)):
            pb.rotation_euler[1] = ang * fase
            pb.keyframe_insert(data_path='rotation_euler', frame=frame, group='Caminhada')

spine = arm.pose.bones.get('Spine')
if spine:
    for frame, altura in ((1, 0.0), (7, 0.025), (13, 0.0), (19, 0.025), (25, 0.0)):
        spine.location.z = altura
        spine.keyframe_insert(data_path='location', frame=frame, group='Movimento do corpo')

if arm.animation_data.action:
    for fc in arm.animation_data.action.fcurves:
        for key in fc.keyframe_points:
            key.interpolation = 'BEZIER'
        fc.modifiers.new('CYCLES')

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 24
scene.render.fps = 24
scene.frame_set(1)

# Enquadramento e iluminacao para uma previa legivel
world = scene.world
if world:
    world.color = (0.055, 0.055, 0.055)

# Deixar o cachorro selecionado e a vista em perspectiva
bpy.ops.object.select_all(action='DESELECT')
dog.select_set(True)
bpy.context.view_layer.objects.active = dog

print('CACHORRO MELHORADO: anatomia integrada, detalhes faciais e rig de caminhada.')
