import bpy
import math
from mathutils import Vector

# ============================================================
# ONIBUS RODOVIARIO ESTILIZADO - baseado na imagem de referencia
# Comprimento no eixo X; frente em +X; largura no eixo Y.
# Script de geracao: nao salva nem exporta arquivos.
# ============================================================

# Limpar a cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# Unidades e configuracao
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "BlenderRNA") else "BLENDER_EEVEE"
scene.frame_start = 1
scene.frame_end = 120
scene.render.fps = 30

# A biblioteca MAT e disponibilizada pelo ambiente do site.
# O script tambem possui materiais de contingencia caso MAT nao esteja presente.
try:
    MAT
except NameError:
    MAT = None


def hex_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i+2], 16) / 255.0 for i in (0, 2, 4))


def material(name, color, metallic=0.0, roughness=0.4, transmission=0.0):
    rgb = hex_rgb(color)
    if MAT is not None:
        try:
            MAT.create(name, "metal" if metallic > 0.25 else "plastic",
                       color=color, roughness=roughness)
            # Continua configurando os nos para garantir compatibilidade GLB.
            mat = bpy.data.materials.get(name)
            if mat:
                mat.diffuse_color = (*rgb, 1.0)
                mat.use_nodes = True
                bsdf = mat.node_tree.nodes.get("Principled BSDF")
                if bsdf:
                    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
                    bsdf.inputs["Metallic"].default_value = metallic
                    bsdf.inputs["Roughness"].default_value = roughness
                    if "Transmission Weight" in bsdf.inputs:
                        bsdf.inputs["Transmission Weight"].default_value = transmission
                return mat
        except Exception:
            pass

    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = transmission
    return mat


BLUE = material("MAT - Azul profundo da carroceria", "#0878D8", 0.48, 0.27)
BLUE_LIGHT = material("MAT - Azul claro de acabamento", "#39A5F4", 0.35, 0.25)
BLUE_DARK = material("MAT - Azul escuro", "#064A91", 0.35, 0.32)
WHITE = material("MAT - Filetes brancos", "#E8F5FF", 0.22, 0.26)
BLACK = material("MAT - Borracha e partes pretas", "#10151D", 0.05, 0.72)
GLASS = material("MAT - Vidro fumê", "#101D2A", 0.25, 0.13, 0.12)
GLASS_EDGE = material("MAT - Borracha dos vidros", "#080D14", 0.0, 0.5)
METAL = material("MAT - Metal escovado", "#AAB8C4", 0.8, 0.25)
DARK_METAL = material("MAT - Metal escuro", "#303A45", 0.72, 0.32)
RUBBER = material("MAT - Pneu", "#17191D", 0.0, 0.86)
TREAD = material("MAT - Sulcos do pneu", "#292D33", 0.0, 0.9)
RED = material("MAT - Lanternas vermelhas", "#E52331", 0.18, 0.23)
AMBER = material("MAT - Setas âmbar", "#FF9B20", 0.15, 0.25)
HEADLIGHT = material("MAT - Farol cristal", "#EAF6FF", 0.25, 0.16)
SEAT = material("MAT - Poltronas azul marinho", "#172F50", 0.08, 0.62)
SEAT_TRIM = material("MAT - Detalhe das poltronas", "#3B78A9", 0.12, 0.5)
FLOOR = material("MAT - Piso interno", "#252B32", 0.0, 0.75)
INTERIOR = material("MAT - Painel interno", "#343D48", 0.08, 0.48)
SKIN = material("MAT - Manequim motorista", "#B88769", 0.0, 0.55)

# Aplicar texturas procedurais suaves pela biblioteca MAT, quando disponivel.
if MAT is not None:
    for mat_name in ("MAT - Azul profundo da carroceria", "MAT - Pneu"):
        try:
            MAT.procedural_texture(mat_name, "ruido")
            MAT.relief(mat_name, 0.12 if "Azul" in mat_name else 0.2)
        except Exception:
            pass


def assign(obj, mat):
    if mat:
        obj.data.materials.append(mat)
    return obj


def bevel(obj, amount=0.06, segments=3):
    if obj.type == "MESH":
        mod = obj.modifiers.new("Chanfros suaves", "BEVEL")
        mod.width = amount
        mod.segments = segments
        mod2 = obj.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return obj


def cube(name, loc, scale, mat, bevel_size=0.04, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if rot:
        obj.rotation_euler = rot
    assign(obj, mat)
    if bevel_size:
        bevel(obj, bevel_size, 4)
    return obj


def uv_sphere(name, loc, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(obj, mat)
    bpy.ops.object.shade_smooth()
    return obj


def cylinder(name, loc, radius, depth, mat, axis="Y", vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    obj = bpy.context.object
    obj.name = name
    if axis == "Y":
        obj.rotation_euler[0] = math.pi / 2
    elif axis == "X":
        obj.rotation_euler[1] = math.pi / 2
    assign(obj, mat)
    bevel(obj, 0.025, 3)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def mesh_panel(name, verts, faces, mat, bevel_size=0.025):
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if bevel_size:
        bevel(obj, bevel_size, 3)
    return obj


def rod_between(name, a, b, radius, mat):
    a, b = Vector(a), Vector(b)
    delta = b - a
    mid = (a + b) / 2
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=radius, depth=delta.length, location=mid)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    assign(obj, mat)
    bevel(obj, radius * 0.25, 2)
    return obj


# Dimensoes gerais do veiculo
L = 12.8
W = 2.55
Z0 = 1.45
ZTOP = 4.05

# Chassi e base inferior
cube("Chassi estrutural", (0, 0, 1.05), (11.9, 2.25, 0.48), DARK_METAL, 0.12)
cube("Assoalho externo", (0, 0, 1.32), (12.2, 2.48, 0.22), BLUE_DARK, 0.08)

# Carroceria principal com cantos arredondados
body = cube("Carroceria principal azul", (0, 0, 2.62), (12.55, 2.52, 2.72), BLUE, 0.30)
roof = cube("Teto arredondado", (-0.08, 0, 3.96), (11.75, 2.48, 0.34), BLUE, 0.16)
cube("Faixa superior azul clara", (-0.05, 0, 3.79), (11.85, 2.54, 0.12), BLUE_LIGHT, 0.05)

# Frente inclinada e painel frontal inferior
mesh_panel("Nariz frontal inclinado", [
    (5.55, -1.23, 1.55), (6.28, -1.18, 1.72), (6.28, 1.18, 1.72), (5.55, 1.23, 1.55),
    (6.18, -1.12, 3.55), (6.18, 1.12, 3.55), (5.55, -1.22, 3.62), (5.55, 1.22, 3.62)
], [(0,1,4,6), (1,2,5,4), (2,3,7,5), (3,0,6,7)], BLUE, 0.06)
cube("Parachoque frontal", (6.12, 0, 1.42), (0.42, 2.28, 0.34), BLUE_DARK, 0.13)
cube("Friso cromado frontal", (6.27, 0, 1.76), (0.08, 1.85, 0.09), METAL, 0.035)

# Para-brisa panoramico em duas folhas
for side in (-1, 1):
    y = side * 0.59
    pane = cube("Para-brisa panoramico", (5.93, y, 2.92), (0.095, 1.12, 1.52), GLASS, 0.09,
                rot=(0, -0.17, 0))
    cube("Moldura inferior para-brisa", (6.00, y, 2.13), (0.12, 1.12, 0.075), GLASS_EDGE, 0.025)
cube("Divisoria central do para-brisa", (5.99, 0, 2.94), (0.11, 0.045, 1.55), GLASS_EDGE, 0.02)

# Janelas laterais: grandes paineis fumê, com pilares entre eles
window_x = [-4.75, -3.45, -2.15, -0.85, 0.45, 1.75, 3.05, 4.35]
for side in (-1, 1):
    y = side * 1.265
    for i, x in enumerate(window_x):
        cube("Janela lateral %s %02d" % ("E" if side < 0 else "D", i+1),
             (x, y, 3.18), (1.17, 0.045, 1.12), GLASS, 0.075)
        cube("Borracha janela lateral", (x, y + side*0.026, 3.18),
             (1.21, 0.025, 1.16), GLASS_EDGE, 0.08)
        # Vidro ligeiramente a frente da borracha para manter reflexo visual.
        cube("Vidro lateral acabamento", (x, y - side*0.018, 3.18),
             (1.12, 0.018, 1.07), GLASS, 0.065)
    # Linha de cintura e saia lateral
    cube("Friso lateral superior", (0, side*1.285, 2.32), (11.8, 0.055, 0.075), BLUE_LIGHT, 0.025)
    cube("Friso lateral inferior", (0, side*1.285, 1.72), (11.7, 0.05, 0.055), WHITE, 0.02)
    # Grafismo geométrico discreto
    for x in (-4.9, -2.4, 0.1, 2.6, 4.5):
        rod_between("Grafismo diagonal lateral", (x, side*1.30, 1.83),
                    (x+0.72, side*1.30, 2.25), 0.018, BLUE_LIGHT)

# Portas: moldura e folha animada na lateral dianteira direita (lado Y negativo)
door_y = -1.305
door_hinge = bpy.data.objects.new("Eixo de dobradica da porta", None)
bpy.context.collection.objects.link(door_hinge)
door_hinge.location = (4.48, door_y, 1.45)
door_hinge.empty_display_type = "PLAIN_AXES"
door_hinge.empty_display_size = 0.22
door = cube("Porta dianteira articulada", (4.48, door_y, 2.48), (0.78, 0.085, 1.95), GLASS, 0.07)
door.parent = door_hinge
door.location = (0.39, 0, 1.03)
door_frame = cube("Moldura azul da porta", (4.48, door_y-0.055, 2.48), (0.86, 0.035, 2.04), BLUE_LIGHT, 0.055)
door_frame.parent = door_hinge
door_frame.location = (0.39, -0.045, 1.03)
door_glass = cube("Vidro da porta", (4.48, door_y-0.08, 2.78), (0.66, 0.025, 1.28), GLASS, 0.035)
door_glass.parent = door_hinge
door_glass.location = (0.39, -0.07, 1.33)
# Dobradiça abre para fora; chave de abertura e fechamento
door_hinge.rotation_euler[2] = 0
door_hinge.keyframe_insert(data_path="rotation_euler", frame=1)
door_hinge.rotation_euler[2] = math.radians(-68)
door_hinge.keyframe_insert(data_path="rotation_euler", frame=28)
door_hinge.keyframe_insert(data_path="rotation_euler", frame=55)
door_hinge.rotation_euler[2] = 0
door_hinge.keyframe_insert(data_path="rotation_euler", frame=82)
door_hinge.keyframe_insert(data_path="rotation_euler", frame=120)

# Rodas com pneus, laterais, cubos e detalhes de banda
wheel_x_positions = [-4.45, 3.95, 4.85]
wheel_objects = []
steer_pivots = []
for x_index, x in enumerate(wheel_x_positions):
    for side in (-1, 1):
        y = side * 1.31
        pivot = bpy.data.objects.new("Pivo roda %d %d" % (x_index, side), None)
        bpy.context.collection.objects.link(pivot)
        pivot.location = (x, y, 1.08)
        pivot.empty_display_type = "CIRCLE"
        pivot.empty_display_size = 0.32
        if x_index == 1:
            steer_pivots.append(pivot)
        tire = cylinder("Pneu radial", (x, y, 1.08), 0.56, 0.32, RUBBER, "Y")
        tire.parent = pivot
        tire.location = (0, 0, 0)
        wheel_objects.append(tire)
        rim = cylinder("Aro metalizado", (x, y + side*0.17, 1.08), 0.365, 0.035, METAL, "Y")
        rim.parent = pivot
        rim.location = (0, side*0.17, 0)
        hub = cylinder("Cubo central", (x, y + side*0.195, 1.08), 0.13, 0.045, DARK_METAL, "Y")
        hub.parent = pivot
        hub.location = (0, side*0.195, 0)
        for k in range(8):
            ang = 2*math.pi*k/8
            stud = uv_sphere("Parafuso da roda", (x + 0.245*math.cos(ang), y + side*0.20,
                                                   1.08 + 0.245*math.sin(ang)),
                             (0.035, 0.025, 0.035), WHITE)
            stud.parent = pivot
            stud.location = (0.245*math.cos(ang), side*0.20, 0.245*math.sin(ang))
        # Sulcos representativos no ombro do pneu
        for k in range(12):
            ang = 2*math.pi*k/12
            groove = cube("Sulco da banda do pneu",
                          (x + 0.535*math.cos(ang), y, 1.08 + 0.535*math.sin(ang)),
                          (0.055, 0.34, 0.018), TREAD, 0.006,
                          rot=(0, -ang, 0))
            groove.parent = pivot
            groove.location = (0.535*math.cos(ang), 0, 0.535*math.sin(ang))

# Rotacao animada das rodas (eixo local Y)
for wheel in wheel_objects:
    wheel.rotation_mode = "XYZ"
    wheel.rotation_euler[1] = 0
    wheel.keyframe_insert(data_path="rotation_euler", frame=1)
    wheel.rotation_euler[1] = math.tau
    wheel.keyframe_insert(data_path="rotation_euler", frame=120)

# Direcao das rodas dianteiras
for pivot in steer_pivots:
    pivot.rotation_euler[2] = math.radians(-12)
    pivot.keyframe_insert(data_path="rotation_euler", frame=1)
    pivot.rotation_euler[2] = math.radians(12)
    pivot.keyframe_insert(data_path="rotation_euler", frame=30)
    pivot.rotation_euler[2] = 0
    pivot.keyframe_insert(data_path="rotation_euler", frame=60)
    pivot.rotation_euler[2] = math.radians(-12)
    pivot.keyframe_insert(data_path="rotation_euler", frame=90)
    pivot.rotation_euler[2] = 0
    pivot.keyframe_insert(data_path="rotation_euler", frame=120)

# Para-lamas sobre as rodas
for x in wheel_x_positions:
    for side in (-1, 1):
        arch = cube("Moldura do para-lama", (x, side*1.28, 1.70), (1.42, 0.10, 0.18), BLUE_DARK, 0.08)
        arch.rotation_euler[1] = 0

# Faróis dianteiros e lanternas traseiras
for side in (-1, 1):
    cube("Farol dianteiro principal", (6.22, side*0.83, 1.99), (0.12, 0.55, 0.20), HEADLIGHT, 0.08)
    cube("Luz de seta dianteira", (6.20, side*1.08, 1.91), (0.11, 0.16, 0.10), AMBER, 0.035)
    cube("Lanterna traseira", (-6.27, side*0.98, 2.02), (0.10, 0.22, 0.56), RED, 0.05)
    cube("Luz de ré traseira", (-6.28, side*0.98, 1.68), (0.10, 0.18, 0.13), HEADLIGHT, 0.025)

# Retrovisores grandes com suportes e carcaças
for side in (-1, 1):
    rod_between("Braco do retrovisor", (5.45, side*1.13, 3.18), (5.92, side*1.82, 3.35), 0.055, DARK_METAL)
    mirror = cube("Carcaca do retrovisor", (5.94, side*1.84, 3.35), (0.25, 0.18, 0.58), BLUE, 0.11)
    mirror.rotation_euler[1] = -0.12
    cube("Espelho refletivo", (6.075, side*1.84, 3.36), (0.025, 0.14, 0.43), METAL, 0.065)

# Compartimento de bagagem e tampas laterais
for side in (-1, 1):
    for x in (-4.9, -3.2, -1.5, 0.2, 1.9, 3.2):
        cube("Tampa bagageiro", (x, side*1.285, 1.95), (1.25, 0.025, 0.24), BLUE, 0.035)
        cube("Trava bagageiro", (x+0.45, side*1.31, 1.95), (0.07, 0.025, 0.035), METAL, 0.012)

# Interior: piso, corredor, bancos em fileiras, teto e iluminação
cube("Piso do salao interno", (-0.05, 0, 2.05), (11.45, 2.22, 0.10), FLOOR, 0.025)
cube("Teto interno", (-0.1, 0, 3.68), (11.25, 2.18, 0.08), INTERIOR, 0.025)
for side in (-1, 1):
    cube("Painel interno lateral", (-0.1, side*1.08, 2.72), (11.3, 0.08, 1.15), INTERIOR, 0.025)

# Bancos duplos em 9 fileiras, voltados para a frente (+X)
for row in range(9):
    x = 3.65 - row*0.91
    for side in (-1, 1):
        y = side*0.53
        seat_base = cube("Base poltrona", (x, y, 2.32), (0.66, 0.72, 0.16), DARK_METAL, 0.07)
        seat = cube("Assento estofado", (x, y, 2.43), (0.64, 0.70, 0.18), SEAT, 0.09)
        back = cube("Encosto poltrona", (x-0.25, y, 2.79), (0.18, 0.70, 0.68), SEAT, 0.09,
                    rot=(0, -0.08, 0))
        pad = cube("Apoio de cabeca", (x-0.27, y, 3.13), (0.17, 0.48, 0.22), SEAT_TRIM, 0.08)
        # apoio de braco
        for sy in (-1, 1):
            cube("Apoio de braco", (x, y+sy*0.39, 2.57), (0.52, 0.07, 0.10), DARK_METAL, 0.035)

# Cabine do motorista e painel
cube("Painel do motorista", (5.12, 0, 2.34), (1.18, 1.75, 0.22), INTERIOR, 0.10)
cube("Console central", (5.15, -0.38, 2.53), (0.55, 0.52, 0.20), DARK_METAL, 0.06)
cube("Tela do painel", (5.25, -0.38, 2.66), (0.025, 0.35, 0.14), BLUE_DARK, 0.02)
# Banco do motorista
cube("Assento motorista", (4.55, -0.63, 2.48), (0.58, 0.56, 0.20), SEAT, 0.08)
cube("Encosto motorista", (4.31, -0.63, 2.83), (0.18, 0.56, 0.65), SEAT, 0.08)
# Coluna e volante
rod_between("Coluna de direcao", (4.95, -0.64, 2.55), (5.12, -0.64, 2.91), 0.045, DARK_METAL)
steering = bpy.data.objects.new("Volante com movimento", None)
bpy.context.collection.objects.link(steering)
steering.location = (5.12, -0.64, 2.93)
torus = None
bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.025,
                                major_segments=32, minor_segments=10,
                                location=steering.location, rotation=(math.pi/2, 0, 0))
torus = bpy.context.object
torus.name = "Aro do volante"
assign(torus, BLACK)
torus.parent = steering
torus.location = (0, 0, 0)
rod_between("Raio volante 1", (5.12, -0.64, 2.93), (5.12, -0.64, 3.13), 0.018, METAL)
steering.rotation_euler[1] = math.radians(-22)
steering.keyframe_insert(data_path="rotation_euler", frame=1)
steering.rotation_euler[1] = math.radians(22)
steering.keyframe_insert(data_path="rotation_euler", frame=30)
steering.rotation_euler[1] = 0
steering.keyframe_insert(data_path="rotation_euler", frame=60)
steering.rotation_euler[1] = math.radians(-22)
steering.keyframe_insert(data_path="rotation_euler", frame=90)
steering.rotation_euler[1] = 0
steering.keyframe_insert(data_path="rotation_euler", frame=120)

# Escada interna junto a porta
for step in range(3):
    cube("Degrau de acesso", (4.62 + step*0.12, -0.65, 2.08 + step*0.17),
         (0.46, 0.82, 0.08), METAL, 0.025)

# Detalhes externos: emblema frontal, letreiro, antenas e saidas de ar
cube("Painel do letreiro frontal", (6.13, 0, 3.62), (0.08, 1.18, 0.22), BLACK, 0.045)
for side in (-1, 1):
    cube("Grade de ventilacao", (-5.85, side*1.29, 2.35), (0.18, 0.035, 0.48), DARK_METAL, 0.025)
    for i in range(4):
        cube("Aleta ventilacao", (-5.85, side*1.315, 2.18+i*0.10), (0.20, 0.018, 0.018), METAL, 0.006)
uv_sphere("Emblema frontal", (6.31, 0, 1.92), (0.035, 0.11, 0.09), RED)
for y in (-0.45, 0.45):
    cube("Limpador para-brisa", (6.01, y, 2.30), (0.025, 0.58, 0.025), DARK_METAL, 0.01,
         rot=(0, 0, math.radians(22 if y < 0 else -22)))

# Pequenos marcadores laterais
for side in (-1, 1):
    for x in (-5.7, -3.8, -1.8, 0.2, 2.2, 4.0):
        uv_sphere("Marcador lateral", (x, side*1.31, 1.78), (0.055, 0.025, 0.045), AMBER)

# Textura de acabamento: usar MAT.bake para consolidar procedimentos para GLB.
if MAT is not None:
    try:
        MAT.bake("*")
    except Exception:
        pass

# Interpolacao linear para movimento continuo
for obj in bpy.data.objects:
    if obj.animation_data and obj.animation_data.action:
        for fcurve in obj.animation_data.action.fcurves:
            for key in fcurve.keyframe_points:
                key.interpolation = "LINEAR"

# Cursor e selecao limpos; sem piso, camera ou luz obrigatorios.
bpy.context.scene.frame_set(1)
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = None

# Fim: o ambiente do site controla a visualizacao e a exportacao.
