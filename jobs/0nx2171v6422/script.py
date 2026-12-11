import bpy
import math
from mathutils import Vector

# PERSONAGEM CARTOON 3D — inspirado na imagem de referência.
# Cria somente um personagem completo. Não cria chão, câmera, luzes ou cenário.
# Frente do personagem = eixo -Y.

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def material(name, color, rough=0.62, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metallic
    return m

SKIN = material("Pele", (0.78, 0.43, 0.22))
SKIN_LIGHT = material("Pele clara", (0.94, 0.62, 0.36))
RED = material("Camiseta vermelha", (0.62, 0.018, 0.025))
RED_DARK = material("Costuras vermelhas escuras", (0.27, 0.008, 0.012))
BLUE = material("Jeans azul", (0.025, 0.105, 0.36))
BLUE_LIGHT = material("Detalhes jeans", (0.07, 0.22, 0.52))
DARK = material("Cabelo castanho escuro", (0.055, 0.022, 0.016))
HAIR = material("Reflexos do cabelo", (0.12, 0.048, 0.025))
BLACK = material("Preto", (0.012, 0.012, 0.016), 0.35)
WHITE = material("Branco", (0.92, 0.90, 0.84), 0.38)
EYE = material("Íris castanha", (0.20, 0.075, 0.025), 0.3)
METAL = material("Fivela prateada", (0.62, 0.66, 0.70), 0.28, 0.65)
SOLE = material("Solado", (0.82, 0.82, 0.78), 0.55)

def uv(name, loc, scale, mat, seg=32, rings=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    return o

def rounded_cube(name, loc, scale, mat, bevel=0.12, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if rot:
        o.rotation_euler = rot
    o.data.materials.append(mat)
    mod = o.modifiers.new("Bordas suaves", "BEVEL")
    mod.width = bevel
    mod.segments = 4
    o.modifiers.new("Normais suaves", "WEIGHTED_NORMAL")
    return o

def link(name, a, b, radius, mat, radius_y=None):
    va, vb = Vector(a), Vector(b)
    d = vb-va
    o = uv(name, (va+vb)/2, (radius, radius if radius_y is None else radius_y, d.length/2+radius*0.42), mat)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    return o

def torus(name, loc, major, minor, mat, rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=48, minor_segments=12, location=loc, rotation=rot)
    o=bpy.context.object; o.name=name; o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth=True
    return o

# Proporções cartoon: cabeça grande, tronco atlético, pernas compridas.
# Pernas e calçados
for s in (-1, 1):
    x=s*0.34
    # Calça: quadril, coxa e canela em volumes contínuos
    uv("Quadril do jeans", (x*0.78, 0.02, 2.62), (0.34,0.30,0.34), BLUE)
    link("Coxa da calça", (x*0.82,0.00,2.60), (x*1.02,-0.015,1.58), 0.245, BLUE, 0.22)
    uv("Joelho da calça", (x*1.02,-0.035,1.52), (0.235,0.24,0.25), BLUE)
    link("Perna inferior da calça", (x*1.02,-0.02,1.50), (x*1.04,-0.06,0.48), 0.205, BLUE, 0.19)
    # Barra dobrada
    uv("Barra da calça", (x*1.04,-0.06,0.48), (0.215,0.205,0.105), BLUE_LIGHT)
    # Sapato preto e branco
    uv("Solado do tênis", (x*1.04,-0.22,0.19), (0.29,0.48,0.105), SOLE)
    uv("Tênis preto", (x*1.04,-0.24,0.31), (0.27,0.43,0.17), BLACK)
    uv("Biqueira branca", (x*1.04,-0.55,0.31), (0.235,0.16,0.115), WHITE)
    # Língua e cadarços
    uv("Língua do tênis", (x*1.04,-0.36,0.455), (0.12,0.20,0.035), WHITE)
    for k in range(3):
        link("Cadarço", (x*1.04-0.095,-0.31-k*0.075,0.47-k*0.008),
             (x*1.04+0.095,-0.31-k*0.075,0.47-k*0.008), 0.018, WHITE)

# Tronco e camiseta
uv("Tronco", (0,0.02,3.35), (0.62,0.34,0.78), SKIN)
uv("Camiseta", (0,-0.005,3.43), (0.68,0.385,0.72), RED)
# cintura da camiseta
rounded_cube("Barra da camiseta", (0,-0.01,2.82), (1.18,0.69,0.16), RED, 0.07)
# gola e acabamento
torus("Gola da camiseta", (0,-0.02,4.08), 0.205, 0.045, RED_DARK)
# mangas
for s in (-1,1):
    uv("Manga", (s*0.66,-0.005,3.78), (0.27,0.37,0.30), RED)
    torus("Bainha da manga", (s*0.76,-0.005,3.64), 0.18, 0.025, RED_DARK, (0,math.pi/2,0))

# Braços musculosos e punhos fechados
for s in (-1,1):
    shoulder=(s*0.72,0,3.72)
    elbow=(s*0.91,-0.015,3.18)
    wrist=(s*0.94,-0.09,2.78)
    link("Braço", shoulder, elbow, 0.205, SKIN, 0.19)
    uv("Cotovelo", elbow, (0.19,0.19,0.20), SKIN)
    link("Antebraço", elbow, wrist, 0.17, SKIN_LIGHT, 0.16)
    uv("Punho fechado", (s*0.95,-0.13,2.65), (0.19,0.18,0.22), SKIN)
    # volumes dos dedos fechados
    for j in range(4):
        uv("Dobra dos dedos", (s*0.95+(j-1.5)*0.055,-0.285,2.66), (0.052,0.035,0.075), SKIN_LIGHT, 20, 12)
    uv("Polegar", (s*0.79,-0.22,2.68), (0.085,0.09,0.12), SKIN)

# Cinto, passantes e fivela
rounded_cube("Cinto preto", (0,-0.355,2.88), (1.08,0.075,0.14), BLACK, 0.035)
rounded_cube("Fivela", (0,-0.405,2.89), (0.22,0.045,0.17), METAL, 0.025)
rounded_cube("Centro da fivela", (0,-0.432,2.89), (0.13,0.018,0.095), BLACK, 0.012)
for s in (-1,1):
    rounded_cube("Passante do cinto", (s*0.40,-0.40,2.90), (0.055,0.035,0.19), BLUE_LIGHT, 0.012)

# Cabeça, pescoço, orelhas e face
uv("Pescoço", (0,-0.015,4.18), (0.25,0.25,0.30), SKIN)
uv("Cabeça", (0,-0.07,4.78), (0.49,0.43,0.64), SKIN)
# Queixo e bochechas
uv("Queixo", (0,-0.405,4.46), (0.29,0.105,0.18), SKIN_LIGHT)
for s in (-1,1):
    uv("Bochecha", (s*0.29,-0.36,4.67), (0.16,0.12,0.20), SKIN_LIGHT)
    uv("Orelha", (s*0.49,-0.07,4.78), (0.13,0.12,0.21), SKIN)
    uv("Interior da orelha", (s*0.535,-0.17,4.78), (0.065,0.035,0.12), SKIN_LIGHT)

# Olhos grandes e expressivos
for s in (-1,1):
    x=s*0.19
    uv("Pálpebra", (x,-0.444,4.91), (0.145,0.055,0.17), SKIN_LIGHT)
    uv("Olho branco", (x,-0.482,4.91), (0.105,0.045,0.12), WHITE)
    uv("Íris", (x,-0.520,4.90), (0.055,0.025,0.070), EYE)
    uv("Pupila", (x,-0.540,4.90), (0.029,0.015,0.043), BLACK)
    uv("Brilho do olho", (x-0.014,-0.554,4.932), (0.014,0.009,0.018), WHITE, 16, 10)
    brow=uv("Sobrancelha", (x,-0.47,5.105), (0.17,0.065,0.055), DARK)
    brow.rotation_euler[1]=-s*0.10

# Nariz e sorriso
uv("Nariz", (0,-0.51,4.72), (0.105,0.09,0.075), SKIN_LIGHT)
uv("Boca sorriso", (0,-0.493,4.55), (0.16,0.025,0.035), RED_DARK)
uv("Lábio inferior", (0,-0.48,4.515), (0.12,0.025,0.025), SKIN_LIGHT)

# Cabelo volumoso com mechas sobrepostas, sem acessórios
uv("Massa principal do cabelo", (0,0.025,5.30), (0.52,0.43,0.29), DARK)
uv("Franja", (0,-0.35,5.20), (0.43,0.20,0.20), DARK)
# Mechas levantadas e inclinadas
locks = [
    ((-0.28,-0.20,5.34),(-0.43,-0.12,5.55),0.17),
    ((-0.10,-0.25,5.39),(-0.18,-0.10,5.68),0.17),
    ((0.10,-0.23,5.38),(0.12,-0.08,5.67),0.17),
    ((0.28,-0.17,5.31),(0.43,-0.02,5.54),0.16),
    ((0.02,-0.38,5.23),(0.30,-0.34,5.42),0.13),
    ((-0.25,-0.36,5.20),(-0.40,-0.28,5.37),0.13)
]
for a,b,r in locks:
    link("Mecha de cabelo", a, b, r, HAIR)
# costeletas
for s in (-1,1):
    uv("Costeleta", (s*0.43,-0.20,5.03), (0.11,0.16,0.25), DARK)

# Detalhes discretos de jeans: costuras laterais
for s in (-1,1):
    link("Costura externa da calça", (s*0.48,-0.225,2.48), (s*0.55,-0.205,0.62), 0.012, BLUE_LIGHT)
# Costura central e bolsos simples
rounded_cube("Bolso frontal esquerdo", (-0.30,-0.315,2.68), (0.22,0.025,0.18), BLUE_LIGHT, 0.035)
rounded_cube("Bolso frontal direito", (0.30,-0.315,2.68), (0.22,0.025,0.18), BLUE_LIGHT, 0.035)


# ANIMAÇÃO DE CAMINHADA — ciclo de 8 quadros a 8 FPS
# O movimento é cíclico e pode ser exportado/renderizado como animação.
scene = bpy.context.scene
scene.render.fps = 8
scene.frame_start = 1
scene.frame_end = 8
scene.render.fps_base = 1.0

def criar_pivo(nome, posicao):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=posicao)
    p = bpy.context.object
    p.name = nome
    p.empty_display_size = 0.18
    return p

def agrupar_no_pivo(pivo, objetos):
    for ob in objetos:
        if ob == pivo:
            continue
        mundo = ob.matrix_world.copy()
        ob.parent = pivo
        ob.matrix_world = mundo

def animar_ciclo(pivo, eixo, valores):
    for quadro, angulo in enumerate(valores, start=1):
        pivo.rotation_euler[eixo] = angulo
        pivo.keyframe_insert(data_path="rotation_euler", index=eixo, frame=quadro)
    if pivo.animation_data and pivo.animation_data.action:
        for fc in pivo.animation_data.action.fcurves:
            for key in fc.keyframe_points:
                key.interpolation = "BEZIER"
            mod = fc.modifiers.new("CYCLES")
            mod.mode_before = "REPEAT"
            mod.mode_after = "REPEAT"

# Objetos que acompanham cada perna, separados pelo lado do corpo.
nomes_pernas = (
    "Coxa da calça", "Joelho da calça", "Perna inferior da calça",
    "Barra da calça", "Solado do tênis", "Tênis preto", "Biqueira branca",
    "Língua do tênis", "Cadarço", "Costura externa da calça",
    "Quadril do jeans", "Joelho", "Coxa", "Perna inferior", "Pé", "Dedo do pé"
)
for lado, sufixo in ((-1, "E"), (1, "D")):
    partes = [
        ob for ob in list(bpy.context.scene.objects)
        if any(ob.name.startswith(n) for n in nomes_pernas)
        and ob.location.x * lado > 0.025
    ]
    pivo = criar_pivo("Pivo perna " + sufixo, (lado*0.27, 0.0, 2.62))
    agrupar_no_pivo(pivo, partes)
    fase = [0.34, 0.24, 0.02, -0.28, -0.34, -0.20, 0.04, 0.28]
    if lado < 0:
        fase = [-v for v in fase]
    animar_ciclo(pivo, 0, fase)

# Braços balançam em oposição às pernas.
nomes_bracos = ("Manga", "Braço", "Cotovelo", "Antebraço", "Punho fechado",
                "Dobra dos dedos", "Polegar")
for lado, sufixo in ((-1, "E"), (1, "D")):
    partes = [
        ob for ob in list(bpy.context.scene.objects)
        if any(ob.name.startswith(n) for n in nomes_bracos)
        and ob.location.x * lado > 0.025
    ]
    pivo = criar_pivo("Pivo braco " + sufixo, (lado*0.68, 0.0, 3.78))
    agrupar_no_pivo(pivo, partes)
    fase = [-0.22, -0.16, 0.0, 0.19, 0.22, 0.14, 0.0, -0.18]
    if lado < 0:
        fase = [-v for v in fase]
    animar_ciclo(pivo, 0, fase)

# Pequeno balanço vertical do tronco para dar peso à passada.
# O corpo principal permanece inteiro; o deslocamento é muito sutil.
corpo = bpy.data.objects.get("Tronco")
if corpo:
    z0 = corpo.location.z
    alturas = [0.00, 0.035, 0.065, 0.025, 0.00, 0.035, 0.065, 0.025]
    for quadro, dz in enumerate(alturas, start=1):
        corpo.location.z = z0 + dz
        corpo.keyframe_insert(data_path="location", index=2, frame=quadro)
    if corpo.animation_data and corpo.animation_data.action:
        for fc in corpo.animation_data.action.fcurves:
            for key in fc.keyframe_points:
                key.interpolation = "BEZIER"
            fc.modifiers.new("CYCLES")

scene.frame_set(1)

# Selecionar todos os componentes do personagem para facilitar a manipulação
bpy.ops.object.select_all(action="SELECT")
print("Personagem cartoon criado. Apenas o personagem foi incluído na cena.")
