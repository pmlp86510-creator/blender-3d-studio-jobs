import bpy
import math
from mathutils import Vector

# Gato 3D simples - modelo estilizado inspirado na referência enviada.
# Compatível com Blender 3.x / 4.x. O script cria somente a cena;
# não salva nem exporta arquivos.

# ------------------------------------------------------------
# Cena limpa
# ------------------------------------------------------------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials):
    # Remove datablocks órfãos para manter a cena organizada.
    for block in list(datablocks):
        if block.users == 0:
            datablocks.remove(block)

# ------------------------------------------------------------
# Materiais
# ------------------------------------------------------------
def material(name, color, roughness=0.72, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat

gray = material("Pelagem cinza", (0.27, 0.28, 0.31))
gray_light = material("Pelagem cinza clara", (0.39, 0.40, 0.43))
white = material("Branco do peito e patas", (0.82, 0.81, 0.77))
dark = material("Listras cinza escuras", (0.105, 0.11, 0.13))
pink = material("Nariz e orelhas rosados", (0.78, 0.36, 0.36))
eye_gold = material("Íris amarelo-esverdeada", (0.78, 0.68, 0.18), 0.28)
black = material("Preto dos olhos", (0.018, 0.018, 0.016), 0.22)
highlight = material("Brilho dos olhos", (1.0, 0.98, 0.88), 0.18)
paw_pink = material("Almofadas das patas", (0.82, 0.48, 0.47))

# ------------------------------------------------------------
# Funções de modelagem
# ------------------------------------------------------------
def uv_sphere(name, location, scale, mat, segments=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments, ring_count=rings, radius=1, location=location
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    if mat:
        obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj

def cone_between(name, base, tip, radius, mat, vertices=32):
    a = Vector(base)
    b = Vector(tip)
    direction = b - a
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices, radius1=radius, radius2=0.025,
        depth=direction.length, location=(a + b) / 2
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    if mat:
        obj.data.materials.append(mat)
    bevel = obj.modifiers.new("Bordas suaves", "BEVEL")
    bevel.width = 0.06
    bevel.segments = 3
    obj.modifiers.new("Normais suaves", "WEIGHTED_NORMAL")
    return obj

def curve_tube(name, points, bevel_depth, mat, resolution=12):
    curve = bpy.data.curves.new(name, type="CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 16
    curve.bevel_depth = bevel_depth
    curve.bevel_resolution = resolution
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for bp, co in zip(spline.bezier_points, points):
        bp.co = co
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    if mat:
        curve.materials.append(mat)
    return obj

# Eixo do gato: cabeça aponta para -Y; frente da câmera fica em -Y.
# O corpo fica ao longo do eixo Y, com a cabeça na extremidade frontal.

# Corpo e peito
uv_sphere("Corpo", (0, 0.18, 1.45), (0.67, 1.12, 0.67), gray)
uv_sphere("Peito branco", (0, -0.57, 1.35), (0.49, 0.48, 0.60), white)
uv_sphere("Barriga clara", (0, 0.18, 1.05), (0.49, 0.76, 0.29), gray_light)

# Pescoço e cabeça
uv_sphere("Pescoço", (0, -0.63, 1.68), (0.48, 0.43, 0.52), gray)
uv_sphere("Cabeça", (0, -0.93, 2.08), (0.57, 0.48, 0.55), gray)
uv_sphere("Focinho branco", (0, -1.30, 1.91), (0.40, 0.22, 0.25), white)
uv_sphere("Bochecha esquerda", (-0.20, -1.30, 1.91), (0.23, 0.20, 0.17), white)
uv_sphere("Bochecha direita", (0.20, -1.30, 1.91), (0.23, 0.20, 0.17), white)

# Orelhas triangulares, com interior rosado
for side, label in [(-1, "esquerda"), (1, "direita")]:
    x = side * 0.37
    cone_between("Orelha " + label, (x, -0.86, 2.37), (side * 0.49, -0.83, 2.92), 0.23, gray)
    cone_between("Interior da orelha " + label,
                 (side * 0.39, -1.045, 2.47),
                 (side * 0.48, -0.99, 2.79), 0.115, pink)

# Olhos, pupilas e pequenos brilhos
for side, label in [(-1, "esquerdo"), (1, "direito")]:
    x = side * 0.235
    uv_sphere("Íris " + label, (x, -1.355, 2.15), (0.125, 0.055, 0.155), eye_gold)
    uv_sphere("Pupila " + label, (x, -1.405, 2.15), (0.045, 0.025, 0.12), black)
    uv_sphere("Brilho " + label, (x - 0.025, -1.431, 2.205), (0.022, 0.012, 0.027), highlight)

# Nariz e boca
uv_sphere("Nariz", (0, -1.535, 1.99), (0.085, 0.045, 0.06), pink)
curve_tube("Linha da boca", [(0, -1.535, 1.94), (0, -1.54, 1.88)], 0.012, dark)
for side in (-1, 1):
    curve_tube("Sorriso", [(0, -1.54, 1.89), (side * 0.09, -1.52, 1.86),
                           (side * 0.17, -1.48, 1.91)], 0.012, dark)

# Bigodes
for side in (-1, 1):
    for zoff in (-0.045, 0.0, 0.045):
        curve_tube("Bigode", [(side * 0.19, -1.49, 1.93 + zoff),
                              (side * 0.48, -1.48, 1.97 + zoff),
                              (side * 0.70, -1.40, 2.02 + zoff * 1.5)],
                   0.008, white, 6)

# Pernas e patas: quatro membros curtos e robustos
leg_positions = [
    (-0.43, -0.52, "Dianteira esquerda"),
    ( 0.43, -0.52, "Dianteira direita"),
    (-0.43,  0.88, "Traseira esquerda"),
    ( 0.43,  0.88, "Traseira direita"),
]
for x, y, label in leg_positions:
    front = y < 0
    shoulder_z = 1.36 if front else 1.30
    ankle_z = 0.27
    uv_sphere(label + " superior", (x, y, 0.93), (0.19, 0.23, 0.49), gray)
    uv_sphere(label + " parte branca", (x, y - 0.015, 0.40), (0.17, 0.20, 0.29), white)
    uv_sphere(label + " pata", (x, y - 0.10, 0.18), (0.22, 0.29, 0.16), white)
    # Pequenas divisões dos dedos
    for toe in (-0.075, 0.0, 0.075):
        curve_tube("Divisão dos dedos", [(x + toe, y - 0.34, 0.19),
                                        (x + toe, y - 0.34, 0.12)], 0.008, gray_light, 5)

# Cauda longa e listrada
curve_tube("Cauda", [(0, 1.00, 1.60), (0, 1.48, 1.48),
                     (0, 1.88, 1.20), (0, 2.20, 1.22),
                     (0, 2.36, 1.48)], 0.145, gray, 16)

# Listras decorativas no dorso e nos flancos, em curvas suaves
for side in (-1, 1):
    for i in range(4):
        y = -0.15 + i * 0.42
        z = 1.82 - (0.04 if i % 2 else 0)
        curve_tube("Lis tra do corpo",
                   [(side * 0.48, y - 0.13, z + 0.12),
                    (side * 0.64, y, z),
                    (side * 0.54, y + 0.16, z - 0.18)],
                   0.035, dark, 8)

# Listras na testa
for i in (-1, 0, 1):
    curve_tube("Listra da testa",
               [(i * 0.13, -1.24, 2.48), (i * 0.12, -1.39, 2.38),
                (i * 0.10, -1.43, 2.30)], 0.025, dark, 8)

# Listras na cauda
for i in range(4):
    y = 1.55 + i * 0.17
    uv_sphere("Anel escuro da cauda", (0, y, 1.39 + i * 0.035),
              (0.15, 0.055, 0.15), dark, 24, 12)

# Almofadas rosadas visíveis sob as patas (detalhe inferior)
for x, y, label in leg_positions:
    uv_sphere("Almofada da pata " + label, (x, y - 0.10, 0.055),
              (0.105, 0.13, 0.025), paw_pink, 24, 12)

# ------------------------------------------------------------
# Chão, iluminação e câmera para visualizar o modelo
# ------------------------------------------------------------
floor_mat = material("Chão escuro", (0.025, 0.03, 0.04), 0.9)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.02))
floor = bpy.context.object
floor.name = "Chão"
floor.data.materials.append(floor_mat)

world = bpy.context.scene.world
if world is None:
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.035, 0.04, 0.055, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35

def area_light(name, location, energy, size, color):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    light.data.color = color
    direction = Vector((0, 0, 1.3)) - light.location
    light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return light

area_light("Luz principal", (4, -5, 7), 850, 5.0, (1.0, 0.88, 0.78))
area_light("Luz de preenchimento", (-4, -2, 4), 600, 4.0, (0.72, 0.82, 1.0))
area_light("Luz traseira", (0, 4, 5), 900, 3.5, (1.0, 1.0, 1.0))

bpy.ops.object.camera_add(location=(4.7, -6.8, 3.6))
camera = bpy.context.object
camera.name = "Camera"
target = Vector((0, 0.15, 1.42))
camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.type = "ORTHO"
camera.data.ortho_scale = 5.6
bpy.context.scene.camera = camera

# Render configurado
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "SceneEEVEE") else "BLENDER_EEVEE"
scene.render.resolution_x = 1200
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.view_settings.view_transform = "Standard"

# Seleciona o corpo para facilitar a inspeção ao abrir a cena
bpy.ops.object.select_all(action="DESELECT")
body = bpy.data.objects.get("Corpo")
if body:
    body.select_set(True)
    bpy.context.view_layer.objects.active = body

print("Modelo de gato criado. Gire a viewport para inspecionar todos os lados.")
