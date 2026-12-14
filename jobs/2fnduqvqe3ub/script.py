import bpy
import math
from mathutils import Vector

# ------------------------------------------------------------
# TIGRE-DENTES-DE-SABRE — modelo 3D estilizado em clay cinza
# Eixos: frente do animal = -Y; largura = X; altura = Z.
# O script cria apenas a cena. Não salva nem exporta arquivos.
# ------------------------------------------------------------

# Limpar a cena inicial
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                   bpy.data.cameras, bpy.data.lights):
    # Remover datablocks órfãos para manter a cena organizada
    for block in list(datablocks):
        if block.users == 0:
            datablocks.remove(block)

# Material único, cinza-clay, sem texturas
clay = bpy.data.materials.new("Clay cinza uniforme")
clay.diffuse_color = (0.43, 0.45, 0.48, 1.0)
clay.use_nodes = True
bsdf = clay.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.43, 0.45, 0.48, 1.0)
bsdf.inputs["Roughness"].default_value = 0.78
bsdf.inputs["Metallic"].default_value = 0.0

dark_gray = bpy.data.materials.new("Cinza das cavidades")
dark_gray.diffuse_color = (0.16, 0.17, 0.19, 1.0)
dark_gray.use_nodes = True
dark_bsdf = dark_gray.node_tree.nodes.get("Principled BSDF")
dark_bsdf.inputs["Base Color"].default_value = (0.16, 0.17, 0.19, 1.0)
dark_bsdf.inputs["Roughness"].default_value = 0.9

def smooth(obj, material=clay):
    obj.data.materials.append(material)
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj

def ellipsoid(name, loc, scale, material=clay, segments=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return smooth(obj, material)

def cone_between(name, start, end, radius1, radius2, material=clay, vertices=24):
    a, b = Vector(start), Vector(end)
    direction = b - a
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices, radius1=radius1, radius2=radius2,
        depth=direction.length, location=(a + b) / 2
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    return smooth(obj, material)

def curved_tube(name, points, bevel, material=clay, resolution=12):
    curve = bpy.data.curves.new(name + " curva", "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 16
    curve.bevel_depth = bevel
    curve.bevel_resolution = 4
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for bp, point in zip(spline.bezier_points, points):
        bp.co = point
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj

# CORPO: tronco compacto e musculoso
ellipsoid("Tronco principal", (0, 0.15, 1.72), (0.78, 1.42, 0.76))
ellipsoid("Peito largo", (0, -0.82, 1.82), (0.88, 0.70, 0.91))
ellipsoid("Dorso", (0, 0.48, 2.03), (0.73, 0.93, 0.57))
ellipsoid("Quadril", (0, 1.02, 1.72), (0.82, 0.66, 0.72))
ellipsoid("Abdomen", (0, 0.10, 1.28), (0.62, 0.98, 0.35))

# PESCOÇO e juba curta estilizada
ellipsoid("Pescoço forte", (0, -1.13, 2.02), (0.72, 0.65, 0.83))
ellipsoid("Juba inferior", (0, -1.42, 1.72), (0.72, 0.43, 0.52))

# Cabeça, focinho e maxilar (frente voltada para -Y)
ellipsoid("Crânio", (0, -1.67, 2.48), (0.66, 0.57, 0.66))
ellipsoid("Testa", (0, -1.93, 2.66), (0.58, 0.35, 0.40))
ellipsoid("Focinho", (0, -2.13, 2.31), (0.48, 0.42, 0.32))
ellipsoid("Queixo e mandíbula", (0, -1.99, 2.06), (0.47, 0.40, 0.25))
ellipsoid("Nariz", (0, -2.49, 2.39), (0.20, 0.13, 0.13), dark_gray)

# Boca aberta: cavidade escura, lábios e pequenos dentes
ellipsoid("Abertura da boca", (0, -2.35, 2.12), (0.31, 0.10, 0.23), dark_gray)
ellipsoid("Lábio inferior", (0, -2.32, 1.98), (0.34, 0.17, 0.12))
for side in (-1, 1):
    # Presas superiores longas, curvas e pontiagudas
    x = side * 0.31
    curved_tube("Presa superior curva",
        [(x, -2.39, 2.38), (x * 1.04, -2.48, 2.10),
         (x * 0.98, -2.47, 1.82), (x * 0.90, -2.39, 1.68)],
        0.085, clay)
    # dentes menores
    cone_between("Dente pequeno", (side*0.17, -2.39, 2.28),
                 (side*0.18, -2.42, 2.14), 0.055, 0.008)
    # olhos fundos e sobrancelhas
    ellipsoid("Olho", (side*0.34, -2.12, 2.58), (0.105, 0.075, 0.085), dark_gray)
    ellipsoid("Pálpebra", (side*0.34, -2.10, 2.66), (0.19, 0.12, 0.10))
    curved_tube("Sobrancelha marcada",
        [(side*0.15, -2.16, 2.72), (side*0.34, -2.20, 2.78),
         (side*0.52, -2.08, 2.69)], 0.075)
    # orelhas
    ellipsoid("Orelha", (side*0.49, -1.48, 2.91), (0.19, 0.17, 0.25))
    ellipsoid("Interior da orelha", (side*0.50, -1.60, 2.93), (0.095, 0.045, 0.14), dark_gray)

# Bochechas e mechas grandes, esculpidas como volumes sobrepostos
for side in (-1, 1):
    ellipsoid("Bochecha volumosa", (side*0.48, -1.86, 2.28), (0.28, 0.34, 0.43))
    for i in range(3):
        z = 2.48 - i*0.20
        y = -1.91 + i*0.10
        cone_between("Mecha lateral da juba",
            (side*(0.48 + i*0.025), y, z),
            (side*(0.72 + i*0.025), y-0.08, z-0.23),
            0.16, 0.012)
    # mechas no peito
    for i in range(2):
        cone_between("Mecha do peito",
            (side*0.32, -1.45, 1.78-i*0.18),
            (side*0.43, -1.52, 1.48-i*0.16),
            0.13, 0.01)

# Pernas: quatro membros robustos, ligeiramente flexionados
leg_positions = [
    ("Dianteira esquerda", -0.55, -0.86, True),
    ("Dianteira direita",   0.55, -0.86, True),
    ("Traseira esquerda",  -0.57,  1.02, False),
    ("Traseira direita",    0.57,  1.02, False),
]
for name, x, y, front in leg_positions:
    if front:
        ellipsoid(name + " ombro", (x, y, 1.77), (0.34, 0.47, 0.59))
        ellipsoid(name + " braço", (x, y-0.05, 1.30), (0.25, 0.31, 0.48))
        ellipsoid(name + " canela", (x, y-0.13, 0.79), (0.20, 0.23, 0.42))
        paw_y = y - 0.30
    else:
        ellipsoid(name + " coxa", (x, y, 1.60), (0.39, 0.53, 0.58))
        ellipsoid(name + " perna", (x, y-0.20, 1.12), (0.25, 0.34, 0.48))
        ellipsoid(name + " canela", (x, y-0.03, 0.72), (0.19, 0.22, 0.36))
        paw_y = y - 0.22
    ellipsoid(name + " pata", (x, paw_y, 0.43), (0.31, 0.39, 0.22))
    # quatro dedos arredondados por pata
    for toe in range(4):
        tx = x + (toe - 1.5) * 0.145
        ellipsoid(name + " dedo " + str(toe+1), (tx, paw_y-0.22, 0.39),
                  (0.095, 0.17, 0.12), segments=20, rings=12)
        # pequena garra discreta
        cone_between(name + " garra " + str(toe+1),
            (tx, paw_y-0.34, 0.40), (tx, paw_y-0.43, 0.35),
            0.045, 0.006)

# Cauda longa, grossa na base e afinada na ponta
curved_tube("Cauda", [
    (0, 1.30, 1.88), (0, 1.78, 1.72), (0, 2.20, 1.48),
    (0, 2.58, 1.43), (0, 2.88, 1.62)
], 0.105)
ellipsoid("Ponta arredondada da cauda", (0, 2.89, 1.63), (0.13, 0.17, 0.15))

# Pequenas formas de pelo na nuca e no contorno do dorso
for side in (-1, 1):
    for i in range(3):
        cone_between("Mecha da nuca",
            (side*0.42, -1.22 + i*0.18, 2.52-i*0.10),
            (side*0.58, -1.08 + i*0.18, 2.30-i*0.12),
            0.12, 0.008)

# Iluminação e câmera para uma apresentação inicial limpa
world = bpy.context.scene.world
if world is None:
    world = bpy.data.worlds.new("Mundo preto")
    bpy.context.scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.003, 0.003, 0.003, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.15

def area_light(name, location, energy, size):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    light.rotation_euler = (Vector((0, 0, 1.5)) - light.location).to_track_quat("-Z", "Y").to_euler()
    return light

area_light("Luz principal suave", (4, -5, 7), 850, 5)
area_light("Luz de preenchimento", (-4, -2, 4), 500, 4)
area_light("Luz de recorte traseira", (1, 4, 5), 950, 3)

bpy.ops.object.camera_add(location=(6.8, -8.5, 5.1))
camera = bpy.context.object
camera.name = "Camera apresentação"
target = Vector((0, 0.0, 1.55))
camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.type = "ORTHO"
camera.data.ortho_scale = 7.8
bpy.context.scene.camera = camera

# Configuração de renderização
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1200
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"
scene.render.resolution_percentage = 100

# Selecionar o animal (não a câmera/luzes) para facilitar a inspeção
bpy.ops.object.select_all(action="DESELECT")
for obj in bpy.context.scene.objects:
    if obj.type in {"MESH", "CURVE"} and obj.name not in {"Abertura da boca"}:
        obj.select_set(True)
bpy.context.view_layer.objects.active = bpy.data.objects.get("Tronco principal")

# Abrir a viewport em modo material e enquadrar o conjunto
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_distance = 8.5
            area.spaces.active.region_3d.view_location = (0, 0, 1.5)
            area.spaces.active.region_3d.view_perspective = "PERSP"

print("Modelo 3D do tigre-dentes-de-sabre criado.")
