import bpy
import math
from mathutils import Vector

# ------------------------------------------------------------
# ANIMACAO 2D ESTILIZADA: CAVALO ANDANDO NO MATO
# Blender Python (bpy) - cria a cena e os quadros da animacao.
# O site que executar este script pode cuidar da renderizacao
# e da entrega do MP4 automaticamente.
# ------------------------------------------------------------

# Limpar a cena
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.curves, bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
    # Mantem a limpeza simples; datablocks sem usuarios serao removidos pelo Blender.
    pass

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 96
scene.render.fps = 24
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100

# Render leve por CPU: materiais emissivos e geometria plana.
scene.render.engine = 'BLENDER_EEVEE_NEXT' if hasattr(bpy.types, "EEVEE_NEXT") else 'BLENDER_EEVEE'
scene.render.image_settings.file_format = 'PNG'
scene.render.film_transparent = False

# Cores
def make_mat(name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get("Principled BSDF")
    if bs:
        bs.inputs["Base Color"].default_value = (*color, 1.0)
        bs.inputs["Roughness"].default_value = 1.0
        # Emissao suave para manter as cores planas e legiveis sem luzes.
        if "Emission Color" in bs.inputs:
            bs.inputs["Emission Color"].default_value = (*color, 1.0)
            bs.inputs["Emission Strength"].default_value = 0.15
    return mat

sky_mat = make_mat("Ceu azul claro", (0.38, 0.68, 0.86))
far_mat = make_mat("Colinas verdes", (0.28, 0.55, 0.30))
ground_mat = make_mat("Chao verde", (0.18, 0.40, 0.16))
grass_mat = make_mat("Mato verde vivo", (0.32, 0.62, 0.18))
grass_light = make_mat("Mato verde claro", (0.55, 0.72, 0.22))
horse_mat = make_mat("Pelagem castanha", (0.43, 0.19, 0.075))
horse_light = make_mat("Pelagem iluminada", (0.62, 0.31, 0.12))
mane_mat = make_mat("Crina e cauda escuras", (0.12, 0.055, 0.035))
hoof_mat = make_mat("Cascos", (0.10, 0.075, 0.055))
eye_mat = make_mat("Olho", (0.025, 0.018, 0.012))
white_mat = make_mat("Brilho do olho", (1.0, 0.92, 0.72))

def polygon_object(name, points, material, y=0.0):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    verts = [(x, y, z) for x, z in points]
    mesh.from_pydata(verts, [], [list(range(len(verts)))])
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj

def ellipse(name, center, rx, rz, material, y=-0.1, rotation=0.0, segments=32):
    pts = []
    c = math.cos(rotation)
    s = math.sin(rotation)
    for i in range(segments):
        a = 2.0 * math.pi * i / segments
        x0, z0 = rx * math.cos(a), rz * math.sin(a)
        pts.append((center[0] + x0*c - z0*s, center[1] + x0*s + z0*c))
    return polygon_object(name, pts, material, y)

def line_curve(name, coords, material, bevel=0.035, cyclic=False, y=-0.25):
    curve = bpy.data.curves.new(name + "_Curve", 'CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = 12
    curve.bevel_depth = bevel
    curve.bevel_resolution = 3
    spline = curve.splines.new('POLY')
    spline.points.add(len(coords)-1)
    for p, (x, z) in zip(spline.points, coords):
        p.co = (x, y, z, 1)
    spline.use_cyclic_u = cyclic
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj

def add_key(obj, frame, location=None, rotation=None):
    if location is not None:
        obj.location = location
        obj.keyframe_insert(data_path="location", frame=frame)
    if rotation is not None:
        obj.rotation_euler = rotation
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)

# Fundo e terreno
polygon_object("Fundo do ceu", [(-12, -1), (12, -1), (12, 9), (-12, 9)], sky_mat, y=2.0)
polygon_object("Colina distante", [(-12, 1.1), (-9, 2.0), (-6, 1.6), (-3, 2.4), (0, 1.7), (3, 2.3), (6, 1.5), (9, 2.1), (12, 1.4), (12, -1), (-12, -1)], far_mat, y=1.2)
polygon_object("Campo", [(-12, -1), (12, -1), (12, 1.25), (-12, 1.25)], ground_mat, y=0.9)

# Pequenos tufos de mato ao fundo
for i in range(34):
    x = -10.5 + i * 0.64
    h = 0.18 + 0.22 * (0.5 + 0.5 * math.sin(i * 2.17))
    line_curve("Mato distante %02d" % i,
               [(x, 1.05), (x-0.08, 1.05+h), (x+0.02, 1.05)],
               grass_light if i % 3 == 0 else grass_mat, 0.025, y=0.55)

# Sombra sob o cavalo
ellipse("Sombra no chao", (0.0, 1.05), 2.0, 0.18, make_mat("Sombra", (0.10, 0.25, 0.10)), y=0.25)

# Grupo de movimento do corpo
body_root = bpy.data.objects.new("Movimento do cavalo", None)
bpy.context.collection.objects.link(body_root)
body_root.empty_display_type = 'PLAIN_AXES'
body_root.location = (0, 0, 0)

def parent_to_root(obj):
    obj.parent = body_root
    return obj

# Corpo, peito, pescoço e cabeca
parent_to_root(ellipse("Corpo", (0.0, 3.15), 1.28, 0.62, horse_mat, y=-0.35, rotation=0.02))
parent_to_root(ellipse("Lombo iluminado", (-0.10, 3.43), 0.83, 0.25, horse_light, y=-0.39, rotation=0.02))
parent_to_root(ellipse("Quarto traseiro", (-1.02, 3.10), 0.52, 0.58, horse_mat, y=-0.38, rotation=-0.18))
parent_to_root(ellipse("Peito", (0.88, 3.00), 0.48, 0.62, horse_mat, y=-0.40, rotation=-0.12))
parent_to_root(ellipse("Pescoco", (1.02, 3.75), 0.38, 0.92, horse_mat, y=-0.42, rotation=-0.40))
parent_to_root(ellipse("Cabeca", (1.48, 4.42), 0.36, 0.52, horse_mat, y=-0.46, rotation=-0.18))
parent_to_root(ellipse("Focinho", (1.77, 4.20), 0.30, 0.20, horse_light, y=-0.48, rotation=-0.15))

# Orelhas
parent_to_root(polygon_object("Orelha", [(1.28,4.78),(1.30,5.20),(1.48,4.83)], horse_mat, y=-0.50))
parent_to_root(polygon_object("Orelha distante", [(1.48,4.78),(1.58,5.12),(1.62,4.72)], horse_light, y=-0.45))

# Olho e brilho
parent_to_root(ellipse("Olho", (1.57,4.52), 0.055, 0.075, eye_mat, y=-0.58))
parent_to_root(ellipse("Brilho do olho", (1.59,4.55), 0.018, 0.022, white_mat, y=-0.60))

# Crina em mechas
for i in range(7):
    x = 1.12 + i*0.10
    z = 4.55 - i*0.16
    parent_to_root(line_curve("Mecha da crina %02d" % i,
        [(x,z),(x-0.18,z-0.18),(x-0.24,z-0.34)],
        mane_mat, 0.065, y=-0.62))
# Crina no pescoço
for i in range(5):
    x = 0.92 + i*0.10
    parent_to_root(line_curve("Crina do pescoco %02d" % i,
        [(x,4.12-i*0.10),(x-0.12,3.85-i*0.10),(x-0.20,3.70-i*0.10)],
        mane_mat, 0.055, y=-0.60))

# Cauda articulada simples
tail = line_curve("Cauda", [(-1.35,3.35),(-1.65,3.12),(-1.82,2.78),(-2.02,2.65)], mane_mat, 0.10, y=-0.45)
parent_to_root(tail)

# Pernas: cada uma e uma linha grossa com casco, presa a um pivô animado.
def create_leg(name, hip, upper_len, lower_len, material, phase, front=False):
    pivot = bpy.data.objects.new(name + "_Pivo", None)
    bpy.context.collection.objects.link(pivot)
    pivot.parent = body_root
    pivot.location = (hip[0], -0.52, hip[1])
    pivot.empty_display_type = 'PLAIN_AXES'

    # Perna desenhada em coordenadas locais, descendo a partir do quadril.
    coords = [(0,0), (0.02,-upper_len*0.52), (0.12,-upper_len)]
    leg = line_curve(name + "_Perna", coords, material, 0.105, y=0)
    leg.parent = pivot
    leg.location = (0,0,0)

    knee_z = -upper_len
    lower = line_curve(name + "_Canela",
        [(0.12,knee_z),(0.10,knee_z-lower_len*0.65),(0.02,knee_z-lower_len)],
        material, 0.075, y=-0.01)
    lower.parent = pivot
    lower.location = (0,0,0)

    hoof = polygon_object(name + "_Casco",
        [(-0.10,-upper_len-lower_len), (0.16,-upper_len-lower_len),
         (0.22,-upper_len-lower_len-0.14), (-0.14,-upper_len-lower_len-0.14)],
        hoof_mat, y=-0.04)
    hoof.parent = pivot
    hoof.location = (0,0,0)

    # Ciclo de caminhada: os quatro membros alternam o balanco.
    for frame in (1, 13, 25, 37, 49):
        angle = 0.34 * math.sin((frame-1) * 2*math.pi/48 + phase)
        pivot.rotation_euler[1] = angle
        pivot.keyframe_insert(data_path="rotation_euler", index=1, frame=frame)
    # Repetir o ciclo ate o fim
    if pivot.animation_data and pivot.animation_data.action:
        for fc in pivot.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
            mod = fc.modifiers.new('CYCLES')
    return pivot

# Pernas mais distantes primeiro, depois as dianteiras visiveis
create_leg("Perna traseira distante", (-0.95,2.92), 0.72, 0.72, mane_mat, math.pi, False)
create_leg("Perna dianteira distante", (0.78,2.95), 0.78, 0.72, mane_mat, math.pi, True)
create_leg("Perna traseira proxima", (-0.82,2.92), 0.78, 0.78, horse_mat, 0.0, False)
create_leg("Perna dianteira proxima", (0.92,2.95), 0.82, 0.75, horse_light, 0.0, True)

# Pequenas marcas no corpo
parent_to_root(line_curve("Detalhe do ombro", [(0.85,3.45),(0.72,3.15),(0.80,2.95)], horse_light, 0.035, y=-0.66))

# Grama em primeiro plano, com alturas variadas
for i in range(70):
    x = -10.8 + i*0.31
    base = 0.95 + 0.04*math.sin(i*1.7)
    h = 0.25 + 0.42*(0.5+0.5*math.sin(i*2.41))
    bend = 0.10*math.sin(i*1.3)
    mat = grass_light if i % 4 == 0 else grass_mat
    line_curve("Folha de mato %02d" % i,
        [(x,base),(x+bend,base+h*0.55),(x+bend*1.4-0.05,base+h)],
        mat, 0.035 + (i%3)*0.006, y=-0.8)

# Algumas flores pequenas
flower_mat = make_mat("Flores amarelas", (0.98, 0.78, 0.20))
for i in range(10):
    x = -8.8 + i*1.85
    z = 1.18 + 0.06*math.sin(i)
    ellipse("Flor %02d" % i, (x,z), 0.055, 0.055, flower_mat, y=-0.92, segments=12)

# Leve movimento vertical do corpo, mantendo a caminhada em loop.
for frame, z in [(1,0.0),(13,0.07),(25,0.0),(37,0.07),(49,0.0)]:
    body_root.location = (0,0,z)
    body_root.keyframe_insert(data_path="location", frame=frame)
if body_root.animation_data and body_root.animation_data.action:
    for fc in body_root.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
        fc.modifiers.new('CYCLES')

# Cauda balanca levemente
for frame, angle in [(1,0.0),(13,0.12),(25,0.0),(37,-0.10),(49,0.0)]:
    tail.rotation_euler[1] = angle
    tail.keyframe_insert(data_path="rotation_euler", index=1, frame=frame)
if tail.animation_data and tail.animation_data.action:
    for fc in tail.animation_data.action.fcurves:
        fc.modifiers.new('CYCLES')

# Camera ortografica, enquadrando toda a paisagem
cam_data = bpy.data.cameras.new("Camera 2D")
cam = bpy.data.objects.new("Camera 2D", cam_data)
bpy.context.collection.objects.link(cam)
cam.location = (0, -20, 3.0)
target = Vector((0, 0, 3.0))
direction = target - Vector(cam.location)
cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 15.5
scene.camera = cam

# Iluminacao simples (a cena usa cores planas)
light_data = bpy.data.lights.new("Luz suave", type='AREA')
light = bpy.data.objects.new("Luz suave", light_data)
bpy.context.collection.objects.link(light)
light.location = (-4, -8, 9)
light_data.energy = 450
light_data.size = 8

# Configuracoes de visualizacao e render
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'Medium High Contrast'
scene.view_settings.exposure = 0
scene.view_settings.gamma = 1

# Definir quadro inicial e selecionar a camera
scene.frame_set(1)
bpy.context.view_layer.objects.active = cam
cam.select_set(True)

# Nao salvar nem exportar aqui: o site que executa o script faz isso.
