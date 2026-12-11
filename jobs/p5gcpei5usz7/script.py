import bpy
import math
from mathutils import Vector

# ONIBUS RODOVIARIO 3D — inspirado na imagem de referência.
# Modelo único, azul, com três eixos, faixa branca ondulada, vidros escuros,
# bancos visíveis, para-brisa panorâmico, retrovisores e detalhes externos.
# Frente do ônibus = +X. Largura = eixo Y. Altura = eixo Z.
# O script não cria câmera, luzes, chão ou cenário.

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def material(name, color, rough=0.42, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metallic
    return m

BLUE = material("Azul intenso da carroceria", (0.008, 0.055, 0.48), 0.28, 0.22)
BLUE_LIGHT = material("Azul claro dos detalhes", (0.025, 0.18, 0.78), 0.25, 0.25)
BLUE_DARK = material("Azul escuro", (0.004, 0.018, 0.12), 0.35)
GLASS = material("Vidros fumê", (0.006, 0.014, 0.035), 0.16, 0.28)
GLASS_HI = material("Reflexo azulado dos vidros", (0.025, 0.065, 0.13), 0.2, 0.25)
WHITE = material("Faixa branca", (0.88, 0.91, 0.96), 0.3, 0.12)
BLACK = material("Pneus", (0.012, 0.014, 0.019), 0.82)
RUBBER = material("Borracha dos pneus", (0.025, 0.028, 0.034), 0.9)
RIM = material("Rodas de alumínio", (0.48, 0.53, 0.60), 0.28, 0.75)
RIM_DARK = material("Miolo escuro das rodas", (0.075, 0.09, 0.12), 0.32, 0.65)
CHROME = material("Metal cromado", (0.65, 0.72, 0.80), 0.22, 0.8)
RED = material("Lanternas vermelhas", (0.72, 0.008, 0.012), 0.22)
AMBER = material("Luzes âmbar", (1.0, 0.32, 0.015), 0.25)
HEAD = material("Faróis", (0.92, 0.91, 0.78), 0.18)
SEAT = material("Assentos azuis", (0.015, 0.08, 0.42), 0.68)
SEAT_LIGHT = material("Detalhes dos assentos", (0.035, 0.19, 0.62), 0.6)
FLOOR = material("Piso interno", (0.10, 0.12, 0.16), 0.75)
TAILLIGHT = material("Luz traseira", (0.85, 0.015, 0.02), 0.2)

def cube(name, loc, dims, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    if bevel:
        b = o.modifiers.new("Arredondamento de carroceria", "BEVEL")
        b.width = bevel
        b.segments = 4
        o.modifiers.new("Normais suaves", "WEIGHTED_NORMAL")
    return o

def uv(name, loc, scale, mat, seg=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o

def cyl(name, loc, radius, depth, mat, axis="Y", vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o = bpy.context.object
    o.name = name
    if axis == "Y":
        o.rotation_euler[0] = math.pi/2
    elif axis == "X":
        o.rotation_euler[1] = math.pi/2
    o.data.materials.append(mat)
    bevel = o.modifiers.new("Borda arredondada", "BEVEL")
    bevel.width = min(radius*0.08, depth*0.12)
    bevel.segments = 3
    o.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return o

def mesh_obj(name, verts, faces, mat, smooth=False):
    me = bpy.data.meshes.new(name + "Mesh")
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return ob

def side_panel(name, xz_points, y, mat):
    # Polígono plano no lado do ônibus; pontos em (X,Z).
    verts = [(x, y, z) for x,z in xz_points]
    return mesh_obj(name, verts, [tuple(range(len(verts)))], mat)

# Estrutura principal: comprimento 12, largura 2.5, altura 3.55.
# Base inferior e carroceria arredondada.
cube("Chassi principal", (0,0,0.82), (11.7,2.30,0.42), BLUE_DARK, 0.16)
cube("Carroceria inferior azul", (0,0,1.72), (11.85,2.48,1.95), BLUE, 0.30)
cube("Corpo superior azul", (-0.05,0,2.78), (11.45,2.42,1.10), BLUE, 0.34)

# Canto dianteiro e traseiro com volumes arredondados.
uv("Nariz frontal da carroceria", (5.72,0,2.45), (0.55,1.20,1.28), BLUE, 40, 24)
uv("Traseira arredondada", (-5.78,0,2.42), (0.38,1.18,1.25), BLUE, 40, 24)

# Faixa superior do teto e tampa técnica discreta.
cube("Teto azul", (0,0,3.34), (10.8,2.18,0.18), BLUE_LIGHT, 0.09)
cube("Módulo superior traseiro", (-3.8,0,3.45), (2.1,1.65,0.10), BLUE, 0.08)

# Painel de janelas lateral em faixa escura.
cube("Faixa contínua de janelas lado esquerdo", (-0.10,-1.245,2.86), (10.45,0.035,1.04), GLASS, 0.16)
cube("Faixa contínua de janelas lado direito", (-0.10,1.245,2.86), (10.45,0.035,1.04), GLASS, 0.16)

# Divisórias verticais finas entre as janelas, em ambos os lados.
window_x = [-5.02,-4.05,-3.05,-2.05,-1.05,-0.05,0.95,1.95,2.95,3.90,4.78]
for y in (-1.27,1.27):
    for x in window_x:
        cube("Coluna entre janelas", (x,y,2.86), (0.035,0.045,0.98), BLUE_DARK, 0.012)
    cube("Friso inferior das janelas", (0,y,2.31), (10.65,0.055,0.065), BLUE_LIGHT, 0.02)
    cube("Friso superior das janelas", (0,y,3.40), (10.55,0.05,0.055), BLUE_DARK, 0.02)

# Faixa branca ondulada em ambos os lados, construída como fita poligonal.
def wave_ribbon(side, points, width):
    verts=[]
    for x,z in points:
        verts.extend([(x,side*1.258,z-width/2),(x,side*1.258,z+width/2)])
    faces=[]
    for i in range(len(points)-1):
        a=2*i
        faces.append((a,a+2,a+3,a+1))
    return mesh_obj("Faixa branca ondulada lateral", verts, faces, WHITE)
wave_points = [
    (-5.72,1.72),(-4.8,1.88),(-3.8,2.10),(-2.8,2.25),(-1.8,2.23),
    (-0.8,2.05),(0.2,1.88),(1.2,1.78),(2.2,1.82),(3.2,2.00),
    (4.2,2.20),(5.45,2.30)
]
wave_ribbon(-1, wave_points, 0.20)
wave_ribbon(1, wave_points, 0.20)

# Compartimentos e tampas de bagagem no painel inferior lateral.
for y in (-1.252,1.252):
    for x in (-4.5,-3.1,-1.7,-0.3,1.1,2.5,3.9):
        cube("Tampa do bagageiro", (x,y,1.30), (1.12,0.025,0.52), BLUE_LIGHT, 0.025)
        cube("Linha da tampa", (x,y*1.006,1.30), (0.92,0.012,0.012), BLUE_DARK, 0.004)
    # Grades de ventilação próximas à traseira
    for i in range(8):
        cube("Aleta de ventilação lateral", (-5.25,y,1.65+i*0.055), (0.42,0.035,0.018), BLUE_DARK, 0.006)

# Para-brisa panorâmico dianteiro (frente +X), dividido em duas folhas.
cube("Moldura dianteira", (5.88,0,2.86), (0.12,2.24,1.38), BLUE_DARK, 0.16)
cube("Para-brisa panorâmico", (5.955,0,2.91), (0.035,2.02,1.17), GLASS, 0.12)
cube("Divisor do para-brisa", (5.985,0,2.91), (0.045,0.035,1.12), BLUE_DARK, 0.015)
# reflexos discretos
for y in (-0.68,0.68):
    cube("Reflexo para-brisa", (5.98,y,3.02), (0.012,0.025,0.72), GLASS_HI, 0.01)

# Vidro traseiro.
cube("Moldura vidro traseiro", (-5.91,0,2.88), (0.10,2.10,1.10), BLUE_DARK, 0.12)
cube("Vidro traseiro escuro", (-5.97,0,2.91), (0.025,1.88,0.88), GLASS, 0.10)
cube("Faixa superior traseira", (-5.99,0,3.38), (0.04,0.70,0.035), RED, 0.015)
cube("Faixa inferior traseira", (-5.99,0,2.42), (0.04,0.85,0.045), RED, 0.015)

# Assentos internos visíveis através das janelas, em fileiras dos dois lados do corredor.
cube("Piso interno visível", (0,0,1.98), (10.4,1.95,0.10), FLOOR if "FLOOR" in globals() else BLUE_DARK, 0.03)
for x in [-4.45,-3.55,-2.65,-1.75,-0.85,0.05,0.95,1.85,2.75,3.65,4.45]:
    for y in (-0.72,0.72):
        # assento e encosto
        cube("Almofada do assento", (x,y,2.18), (0.58,0.52,0.16), SEAT, 0.12)
        cube("Encosto do banco", (x-0.20,y,2.48), (0.18,0.52,0.54), SEAT, 0.12)
        cube("Apoio de cabeça", (x-0.25,y,2.76), (0.14,0.38,0.18), SEAT_LIGHT, 0.07)

# Para-choque dianteiro.
cube("Para-choque dianteiro", (6.02,0,1.15), (0.22,2.18,0.25), BLUE_LIGHT, 0.10)
cube("Grade frontal", (6.04,0,1.57), (0.05,0.85,0.22), BLUE_DARK, 0.055)
for y in (-0.30,-0.15,0,0.15,0.30):
    cube("Aleta da grade frontal", (6.075,y,1.57), (0.025,0.025,0.16), BLACK, 0.008)

# Faróis dianteiros e luzes auxiliares.
for y in (-0.82,0.82):
    uv("Farol principal", (6.02,y,1.82), (0.055,0.34,0.13), HEAD)
    uv("Luz de direção dianteira", (6.04,y*1.18,1.66), (0.05,0.10,0.055), AMBER)
    uv("Farol auxiliar", (6.045,y,1.34), (0.05,0.13,0.06), WHITE)

# Lanternas traseiras verticais.
for y in (-0.92,0.92):
    cube("Lanterna traseira", (-5.99,y,1.95), (0.10,0.20,0.80), RED, 0.065)
    cube("Seção clara da lanterna", (-6.05,y,2.05), (0.035,0.12,0.22), WHITE, 0.025)

# Limpadores de para-brisa como hastes finas.
def rod_between(name, a, b, radius, mat):
    a,b=Vector(a),Vector(b); d=b-a
    o=uv(name,(a+b)/2,(radius,radius,d.length/2),mat,16,10)
    o.rotation_mode="QUATERNION"; o.rotation_quaternion=d.to_track_quat("Z","Y")
    return o
for y in (-0.42,0.42):
    rod_between("Braço do limpador", (6.01,y,2.45), (6.02,y*1.55,3.12), 0.018, BLACK)
    rod_between("Palheta do limpador", (6.02,y*1.55,3.12), (6.02,y*1.55+(-0.28 if y<0 else 0.28),3.12), 0.025, BLACK)

# Retrovisores externos em braços laterais.
for side in (-1,1):
    rod_between("Braço do retrovisor", (5.25,side*1.12,2.95), (5.78,side*1.72,3.13), 0.045, BLUE_DARK)
    uv("Carcaça do retrovisor", (5.80,side*1.76,3.13), (0.22,0.12,0.40), BLUE_LIGHT)
    cube("Espelho retrovisor", (5.82,side*1.865,3.13), (0.25,0.025,0.30), GLASS, 0.07)

# Três eixos: roda dianteira e dois eixos traseiros, dos dois lados.
wheel_x = [-3.75,-2.45,4.15]
for x in wheel_x:
    for side in (-1,1):
        y=side*1.27
        # pneu e aro são cilindros com eixo transversal Y
        cyl("Pneu", (x,y,0.83), 0.57, 0.30, BLACK, "Y", 64)
        cyl("Parede lateral pneu", (x,y+side*0.16,0.83), 0.46, 0.025, RUBBER, "Y", 64)
        cyl("Aro externo", (x,y+side*0.18,0.83), 0.355, 0.035, RIM, "Y", 64)
        cyl("Miolo roda", (x,y+side*0.205,0.83), 0.19, 0.04, RIM_DARK, "Y", 48)
        cyl("Cubo central", (x,y+side*0.23,0.83), 0.09, 0.045, CHROME, "Y", 32)
        # parafusos ao redor do cubo
        for k in range(8):
            a=k*math.tau/8
            yy=y+side*0.235
            uv("Parafuso da roda",(x+math.cos(a)*0.255,yy,0.83+math.sin(a)*0.255),(0.025,0.018,0.025),CHROME,12,8)

# Arcos de roda estilizados sobre as caixas de roda.
for x in wheel_x:
    for side in (-1,1):
        y=side*1.255
        # contorno superior como arco toroidal parcial aproximado por pequenas esferas
        for k in range(13):
            a=math.pi*k/12
            xx=x+math.cos(a)*0.66
            zz=0.88+math.sin(a)*0.66
            uv("Moldura do arco da roda",(xx,y,zz),(0.045,0.035,0.045),BLUE_LIGHT,12,8)

# Portas inferiores e painéis de acesso no lado direito.
for side in (-1,1):
    y=side*1.255
    cube("Painel lateral dianteiro", (4.95,y,1.75), (0.75,0.025,0.65), BLUE, 0.04)
    cube("Portinhola técnica", (-4.9,y,1.45), (0.55,0.025,0.35), BLUE_LIGHT, 0.025)

# Luzes laterais âmbar.
for side in (-1,1):
    for x in (-5.25,-3.1,-0.8,1.7,4.9):
        cube("Luz lateral âmbar",(x,side*1.27,1.20),(0.16,0.035,0.07),AMBER,0.025)

# Parte inferior: eixos e elementos mecânicos simples, sem exagerar.
for x in (-3.75,-2.45,4.15):
    cyl("Eixo transversal",(x,0,0.83),0.075,2.20,RIM_DARK,"Y",24)
cube("Tanque inferior",(0.0,0,0.48),(2.2,0.9,0.30),BLUE_DARK,0.08)
cube("Proteção inferior traseira",(-4.9,0,0.52),(1.2,1.6,0.18),BLACK,0.04)


# ---------------------------------------------------------------------------
# MELHORIAS DE ACABAMENTO — detalhes adicionais de carroceria, rodas e cabine
# ---------------------------------------------------------------------------

# Frisos cromados finos ao longo da carroceria.
for side in (-1, 1):
    y = side * 1.278
    cube("Friso cromado inferior", (0, y, 1.08), (10.75, 0.025, 0.035), CHROME, 0.012)
    cube("Friso azul superior", (0, y, 3.43), (10.35, 0.022, 0.025), BLUE_LIGHT, 0.009)

# Linhas de separação mais discretas nos compartimentos de bagagem.
for side in (-1, 1):
    y = side * 1.273
    for x in (-4.95, -3.80, -2.40, -1.00, 0.40, 1.80, 3.20, 4.35):
        cube("Junta vertical do bagageiro", (x, y, 1.34), (0.018, 0.018, 0.48), BLUE_DARK, 0.006)
    for x in (-4.4, -2.9, -1.4, 0.1, 1.6, 3.1):
        cube("Trinco do bagageiro", (x, y*1.012, 1.34), (0.10, 0.025, 0.035), CHROME, 0.012)

# Contornos circulares de acabamento nas rodas e anéis de reforço.
for x in wheel_x:
    for side in (-1, 1):
        y = side * 1.465
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.315, minor_radius=0.018,
            major_segments=48, minor_segments=10,
            location=(x, y, 0.83), rotation=(math.pi/2, 0, 0)
        )
        ring = bpy.context.object
        ring.name = "Anel externo do aro"
        ring.data.materials.append(CHROME)
        for p in ring.data.polygons:
            p.use_smooth = True

        # Pequenos detalhes de ventilação no cubo da roda.
        for k in range(10):
            a = math.tau * k / 10
            uv("Furo decorativo do aro",
               (x + math.cos(a)*0.135, y + side*0.012, 0.83 + math.sin(a)*0.135),
               (0.025, 0.012, 0.025), BLACK, 12, 8)

# Para-lamas mais definidos, como arcos contínuos segmentados.
for x in wheel_x:
    for side in (-1, 1):
        y = side * 1.285
        for k in range(25):
            a = math.pi * k / 24
            xx = x + math.cos(a)*0.625
            zz = 0.84 + math.sin(a)*0.625
            uv("Borda suave do para-lama", (xx, y, zz),
               (0.035, 0.025, 0.035), BLUE_DARK, 12, 8)

# Porta de passageiros envidraçada próxima à dianteira, no lado direito.
# O painel mantém a linguagem visual do ônibus e acrescenta leitura funcional.
door_x = 4.72
cube("Moldura da porta de passageiros", (door_x, 1.282, 2.58),
     (0.88, 0.055, 1.55), BLUE_DARK, 0.10)
# A folha da porta é separada da moldura para poder girar em animação.
door_glass = cube("Folha móvel - vidro da porta", (door_x, 1.318, 2.91),
                  (0.72, 0.025, 0.78), GLASS, 0.065)
door_lower = cube("Folha móvel - painel inferior", (door_x, 1.32, 2.16),
                  (0.72, 0.035, 0.48), BLUE, 0.045)
door_divider = cube("Folha móvel - divisão", (door_x, 1.345, 2.53),
                    (0.72, 0.025, 0.035), BLUE_LIGHT, 0.01)
door_handle = cube("Folha móvel - puxador", (door_x-0.29, 1.37, 2.26),
                   (0.035, 0.025, 0.18), CHROME, 0.012)

# Eixo vertical na borda traseira da porta. A folha abre para fora do ônibus.
door_hinge = bpy.data.objects.new("Eixo de abertura da porta", None)
bpy.context.collection.objects.link(door_hinge)
door_hinge.empty_display_type = "PLAIN_AXES"
door_hinge.empty_display_size = 0.28
door_hinge.location = (door_x - 0.36, 1.30, 0.0)

# Parentear preservando a posição mundial de cada peça.
for part in (door_glass, door_lower, door_divider, door_handle):
    world = part.matrix_world.copy()
    part.parent = door_hinge
    part.matrix_world = world

# Animação em loop: fechada -> abrindo -> totalmente aberta -> fechando.
# 8 FPS, ciclo de 8 quadros. O modificador CYCLES repete continuamente.
bpy.context.scene.render.fps = 8
bpy.context.scene.frame_start = 1
bpy.context.scene.frame_end = 8
door_hinge.rotation_mode = "XYZ"
for frame, angle in ((1, 0.0), (3, math.radians(28)),
                     (5, math.radians(68)), (7, math.radians(28)),
                     (9, 0.0)):
    door_hinge.rotation_euler[2] = angle
    door_hinge.keyframe_insert(data_path="rotation_euler", index=2, frame=frame)

# Movimento suave e repetição infinita ao reproduzir a timeline.
action = door_hinge.animation_data.action
for fc in action.fcurves:
    for key in fc.keyframe_points:
        key.interpolation = "BEZIER"
    fc.modifiers.new(type="CYCLES")

# Exibir o modelo no quadro inicial, com a porta fechada.
bpy.context.scene.frame_set(1)

# Degraus visíveis através da porta.
for i in range(3):
    cube("Degrau de entrada", (door_x+0.05, 0.62+i*0.10, 1.10+i*0.22),
         (0.62, 0.48, 0.10), RIM_DARK, 0.025)

# Caixa frontal de faróis com contorno e lente mais profunda.
for side in (-1, 1):
    y = side*0.83
    cube("Moldura do farol frontal", (6.075, y, 1.82),
         (0.055, 0.48, 0.22), BLUE_DARK, 0.075)
    uv("Lente do farol", (6.11, y, 1.82),
       (0.035, 0.19, 0.065), HEAD, 24, 12)
    uv("Indicador âmbar frontal", (6.105, side*1.08, 1.69),
       (0.035, 0.07, 0.045), AMBER, 20, 12)

# Grade traseira de ventilação, no painel traseiro.
cube("Moldura da grade traseira", (-6.015, 0, 1.88),
     (0.055, 1.15, 0.48), BLUE_DARK, 0.08)
for i in range(7):
    cube("Aleta horizontal traseira", (-6.055, 0, 1.68+i*0.065),
         (0.025, 0.98, 0.025), BLACK, 0.01)

# Detalhes traseiros: refletores, luz de freio e para-choque.
cube("Para-choque traseiro", (-6.02, 0, 0.98), (0.20, 2.05, 0.20), BLUE_LIGHT, 0.07)
for side in (-1, 1):
    cube("Refletor traseiro", (-6.04, side*0.78, 1.25),
         (0.035, 0.16, 0.075), AMBER, 0.025)
cube("Luz de freio superior", (-6.045, 0, 3.43), (0.035, 0.62, 0.055), RED, 0.025)

# Ar-condicionado no teto, com entradas de ar.
cube("Módulo de ar-condicionado no teto", (-3.45, 0, 3.51),
     (2.05, 1.20, 0.22), BLUE_DARK, 0.12)
cube("Tampa superior do ar-condicionado", (-3.45, 0, 3.635),
     (1.82, 1.02, 0.045), BLUE_LIGHT, 0.035)
for side in (-1, 1):
    for i in range(8):
        cube("Aleta do ar-condicionado", (-4.18+i*0.21, side*0.38, 3.665),
             (0.035, 0.28, 0.018), BLUE_DARK, 0.006)

# Escotilhas técnicas no teto, discretas.
for x in (0.5, 1.55):
    cube("Tampa técnica do teto", (x, 0, 3.455), (0.72, 0.72, 0.035), BLUE, 0.045)

# Painel frontal inferior com acabamento central e emblema.
cube("Faixa cromada frontal", (6.085, 0, 1.48), (0.035, 0.64, 0.035), CHROME, 0.012)
uv("Emblema frontal", (6.095, 0, 1.62), (0.035, 0.095, 0.055), CHROME, 24, 12)

# Pequenos puxadores e dobradiças de compartimentos laterais.
for side in (-1, 1):
    y = side*1.29
    for x in (-4.35, -2.95, -1.55, -0.15, 1.25, 2.65, 4.05):
        cube("Puxador pequeno lateral", (x, y, 1.50),
             (0.10, 0.022, 0.025), CHROME, 0.009)

# Melhorar o acabamento visual dos objetos com normais ponderadas onde aplicável.
for ob in bpy.context.scene.objects:
    if ob.type == "MESH":
        for poly in ob.data.polygons:
            poly.use_smooth = True if len(poly.vertices) <= 4 else poly.use_smooth


# Seleciona o modelo inteiro ao final.
bpy.ops.object.select_all(action="SELECT")
print("Ônibus 3D aprimorado criado com porta animada em loop a 8 FPS.")
