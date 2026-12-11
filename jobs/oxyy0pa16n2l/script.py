import bpy
import math
from mathutils import Vector

# CHIMPANZÉ 3D — somente o personagem da referência.
# Não cria chão, cenário, câmera, luzes, textos ou acessórios.

# Limpar a cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def mat(name, color, roughness=0.82):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*color, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = roughness
    return m

PELO = mat("Pelo marrom", (0.105, 0.039, 0.021))
PELO_CLARO = mat("Pelo marrom quente", (0.17, 0.064, 0.031))
PELE = mat("Pele do rosto e mãos", (0.53, 0.275, 0.13))
PELE_CLARA = mat("Focinho", (0.66, 0.37, 0.19))
ORELHA = mat("Interior da orelha", (0.36, 0.12, 0.065))
OLHO = mat("Olhos", (0.92, 0.76, 0.48), 0.35)
IRIS = mat("Íris", (0.24, 0.09, 0.025), 0.3)
PRETO = mat("Pupilas e narinas", (0.008, 0.004, 0.002), 0.25)

def esfera(nome, pos, escala, material, rot=(0,0,0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=24, location=pos)
    o = bpy.context.object
    o.name = nome
    o.scale = escala
    o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(material)
    return o

def membro(nome, inicio, fim, raio, material, raio2=None):
    a, b = Vector(inicio), Vector(fim)
    d = b-a
    o = esfera(nome, (a+b)/2, (raio, raio if raio2 is None else raio2, d.length/2+raio*0.35), material)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    return o

def cauda(nome, pontos, raio, material):
    c = bpy.data.curves.new(nome, "CURVE")
    c.dimensions = "3D"
    c.resolution_u = 24
    c.bevel_depth = raio
    c.bevel_resolution = 5
    s = c.splines.new("BEZIER")
    s.bezier_points.add(len(pontos)-1)
    for p, xyz in zip(s.bezier_points, pontos):
        p.co = xyz
        p.handle_left_type = "AUTO"
        p.handle_right_type = "AUTO"
    ob = bpy.data.objects.new(nome, c)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(material)
    return ob

# Tronco inclinado para a frente, como na vista principal da referência
esfera("Tronco", (0, 0.12, 1.72), (0.67, 0.88, 0.77), PELO)
esfera("Peito", (0, -0.43, 1.76), (0.49, 0.30, 0.61), PELE)
esfera("Ombros", (0, -0.12, 2.15), (0.72, 0.53, 0.43), PELO_CLARO)
esfera("Quadril", (0, 0.53, 1.48), (0.61, 0.56, 0.53), PELO)

# Cabeça, face e focinho
esfera("Pescoço", (0, -0.36, 2.40), (0.43, 0.43, 0.45), PELO)
esfera("Cabeça", (0, -0.62, 2.88), (0.61, 0.53, 0.65), PELO_CLARO)
esfera("Face", (0, -1.02, 2.81), (0.46, 0.17, 0.46), PELE)
esfera("Focinho", (0, -1.16, 2.72), (0.32, 0.19, 0.21), PELE_CLARA)
esfera("Queixo", (0, -1.12, 2.54), (0.29, 0.13, 0.13), PELE)

# Nariz e narinas
esfera("Nariz", (0, -1.325, 2.80), (0.16, 0.075, 0.095), PELE)
for lado in (-1, 1):
    esfera("Narina", (lado*0.07, -1.39, 2.80), (0.027, 0.014, 0.021), PRETO)

# Olhos, íris, pupilas e sobrancelhas
for lado in (-1, 1):
    x = lado*0.225
    esfera("Área dos olhos", (x, -1.12, 3.00), (0.18, 0.085, 0.14), PELE)
    esfera("Olho", (x, -1.19, 3.005), (0.095, 0.045, 0.085), OLHO)
    esfera("Íris", (x, -1.229, 3.00), (0.048, 0.022, 0.058), IRIS)
    esfera("Pupila", (x, -1.247, 3.00), (0.024, 0.012, 0.038), PRETO)
    esfera("Sobrancelha", (x, -1.14, 3.145), (0.205, 0.085, 0.065), PELO,
           (0, -lado*0.12, 0))

# Orelhas
for lado in (-1, 1):
    esfera("Orelha", (lado*0.62, -0.60, 2.91), (0.22, 0.15, 0.29), PELE)
    esfera("Interior da orelha", (lado*0.67, -0.735, 2.91), (0.125, 0.035, 0.19), ORELHA)

# Braços longos e mãos apoiadas no chão
for lado in (-1, 1):
    ombro = (lado*0.52, -0.12, 2.15)
    cotovelo = (lado*0.75, -0.40, 1.53)
    pulso = (lado*0.82, -0.82, 0.72)
    membro("Braço superior", ombro, cotovelo, 0.245, PELO_CLARO, 0.22)
    esfera("Cotovelo", cotovelo, (0.22, 0.22, 0.23), PELO)
    membro("Antebraço", cotovelo, pulso, 0.20, PELO, 0.18)
    esfera("Palma da mão", (lado*0.83, -0.94, 0.55), (0.23, 0.22, 0.12), PELE)
    for i in range(4):
        x = lado*0.83 + (i-1.5)*0.105
        membro("Dedo", (x, -1.00, 0.53), (x, -1.27, 0.49), 0.048, PELE, 0.045)
    membro("Polegar", (lado*0.64, -0.98, 0.56), (lado*0.55, -1.15, 0.49), 0.06, PELE)

# Pernas dobradas e pés
for lado in (-1, 1):
    quadril = (lado*0.43, 0.47, 1.49)
    joelho = (lado*0.58, -0.03, 0.91)
    tornozelo = (lado*0.55, -0.56, 0.46)
    membro("Coxa", quadril, joelho, 0.28, PELO_CLARO, 0.25)
    esfera("Joelho", joelho, (0.24, 0.24, 0.22), PELO)
    membro("Perna inferior", joelho, tornozelo, 0.18, PELO, 0.16)
    esfera("Pé", (lado*0.55, -0.78, 0.34), (0.24, 0.36, 0.12), PELE)
    for i in range(4):
        x = lado*0.55 + (i-1.5)*0.10
        membro("Dedo do pé", (x, -0.87, 0.32), (x, -1.08, 0.29), 0.043, PELE, 0.04)

# Cauda longa e curvada, sem elementos adicionais
cauda("Cauda", [
    (0, 0.72, 1.53),
    (0.02, 1.12, 1.43),
    (0.03, 1.53, 1.62),
    (0.02, 1.81, 2.02),
    (0.00, 1.77, 2.39),
    (-0.02, 1.52, 2.59),
    (-0.02, 1.30, 2.47)
], 0.105, PELO_CLARO)

# Seleciona o personagem inteiro
bpy.ops.object.select_all(action="SELECT")
bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
print("Chimpanzé criado: somente o personagem, sem chão, cenário, câmera ou luzes.")
