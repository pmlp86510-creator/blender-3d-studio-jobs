# SKATEBOARD 3D - VERSAO CORRIGIDA COM 5 TEXTURAS
# No CloudForge: selecione as 5 imagens em "Texturas · Enviar imagens"
# e depois envie este arquivo .py.
#
# Arquivos esperados:
# 01_madeira_laminada.png
# 02_lixa_preta.png
# 03_poliuretano_vermelho.png
# 04_metal_escovado.png
# 05_arte_inferior.png

import bpy
import math
import os
from mathutils import Vector

# ------------------------------------------------------------
# LIMPAR CENA
# ------------------------------------------------------------
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# ------------------------------------------------------------
# LOCALIZAR AS IMAGENS ENVIADAS
# ------------------------------------------------------------
TEXTURE_FILES = {
    "wood": "01_madeira_laminada.png",
    "grip": "02_lixa_preta.png",
    "wheel": "03_poliuretano_vermelho.png",
    "metal": "04_metal_escovado.png",
    "art": "05_arte_inferior.png",
}

def find_texture(filename):
    roots = []
    env = os.environ.get("CLOUDFORGE_TEXTURE_DIR")
    if env:
        roots.append(env)
    if "__file__" in globals():
        roots.append(os.path.dirname(os.path.abspath(__file__)))
    roots.extend([os.getcwd(), "/workspace", "/tmp", "/mnt/data", "/app"])
    visited = set()
    for root in roots:
        if not root or root in visited or not os.path.isdir(root):
            continue
        visited.add(root)
        direct = os.path.join(root, filename)
        if os.path.isfile(direct):
            return direct
        # Pastas comuns de upload do CloudForge.
        for current, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in (
                ".git", "node_modules", "__pycache__", ".venv"
            )]
            if filename in files:
                return os.path.join(current, filename)
    raise RuntimeError(
        "Imagem não encontrada: " + filename +
        ". Envie as cinco imagens em Texturas antes do arquivo .py."
    )

def make_image_material(name, filename, roughness=0.45, metallic=0.0,
                        uv_name="UVMap"):
    path = find_texture(filename)
    image = bpy.data.images.load(path, check_existing=True)
    image.pack()
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    tex = nodes.new("ShaderNodeTexImage")
    tex.name = name + " - imagem enviada"
    tex.label = filename
    tex.image = image
    tex.interpolation = 'Linear'
    tex.extension = 'REPEAT'
    uv = nodes.new("ShaderNodeUVMap")
    uv.uv_map = uv_name
    if name == "05 Arte inferior":
        mapping = nodes.new("ShaderNodeMapping")
        mapping.inputs["Rotation"].default_value[2] = math.pi / 2
        links.new(uv.outputs["UV"], mapping.inputs["Vector"])
        links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    else:
        links.new(uv.outputs["UV"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if name == "05 Arte inferior":
        bsdf.inputs["Roughness"].default_value = 0.58
    return mat

wood = make_image_material("01 Madeira laminada", TEXTURE_FILES["wood"], 0.34)
grip = make_image_material("02 Lixa antiderrapante", TEXTURE_FILES["grip"], 0.92)
wheel_mat = make_image_material("03 Poliuretano vermelho", TEXTURE_FILES["wheel"], 0.27, 0.05)
metal = make_image_material("04 Metal escovado", TEXTURE_FILES["metal"], 0.27, 0.78)
art = make_image_material("05 Arte inferior", TEXTURE_FILES["art"], 0.48)

# Materiais secundários metálicos sem textura diferente.
dark_metal = bpy.data.materials.new("Metal escuro dos encaixes")
dark_metal.diffuse_color = (0.075, 0.085, 0.10, 1)
dark_metal.use_nodes = True
dark_bsdf = dark_metal.node_tree.nodes.get("Principled BSDF")
dark_bsdf.inputs["Base Color"].default_value = (0.075, 0.085, 0.10, 1)
dark_bsdf.inputs["Metallic"].default_value = 0.82
dark_bsdf.inputs["Roughness"].default_value = 0.3

# ------------------------------------------------------------
# SHAPE DO DECK
# Deck simétrico, pontas arredondadas e kicktail/nose levantados.
# Comprimento no eixo X; largura no eixo Y.
# ------------------------------------------------------------
LENGTH = 3.35
MAX_HALF_WIDTH = 0.405
THICKNESS = 0.085
NX = 100
NY = 32

def half_width(u):
    # Ombros largos no meio e pontas arredondadas, sem afunilamento abrupto.
    a = abs(u)
    return MAX_HALF_WIDTH * (0.88 + 0.12 * math.sqrt(max(0.0, 1.0 - a**10)))

def deck_surface_z(u, v):
    a = abs(u)
    # Nose e tail levantados de forma igual e gradual.
    lift = 0.235 * (max(0.0, (a - 0.70) / 0.30) ** 1.65)
    # Concavidade transversal suave, típica de um skate.
    concave = 0.052 * (v ** 2)
    return 0.16 + lift + concave

verts = []
faces = []
face_materials = []
face_uvs = []

# Duas superfícies: superior e inferior.
grid_size = (NX + 1) * (NY + 1)
for side in ("top", "bottom"):
    start = len(verts)
    for i in range(NX + 1):
        u = -1.0 + 2.0 * i / NX
        x = u * LENGTH / 2
        w = half_width(u)
        for j in range(NY + 1):
            v = -1.0 + 2.0 * j / NY
            y = v * w
            z_top = deck_surface_z(u, v)
            z = z_top if side == "top" else z_top - THICKNESS
            verts.append((x, y, z))

    for i in range(NX):
        for j in range(NY):
            a = start + i * (NY + 1) + j
            b = a + NY + 1
            if side == "top":
                faces.append((a, b, b + 1, a + 1))
                face_materials.append(0)  # lixa
            else:
                faces.append((a + 1, b + 1, b, a))
                face_materials.append(2)  # arte inferior
            # A imagem ocupa a superfície inteira, sem ser esticada
            # pela coordenada Generated do objeto.
            u0, u1 = i / NX, (i + 1) / NX
            v0, v1 = j / NY, (j + 1) / NY
            face_uvs.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])

# Parede lateral entre as superfícies: madeira laminada.
top_start = 0
bottom_start = grid_size
boundary = []
for i in range(NX + 1):
    boundary.append(i * (NY + 1))
for j in range(1, NY + 1):
    boundary.append(NX * (NY + 1) + j)
for i in range(NX - 1, -1, -1):
    boundary.append(i * (NY + 1) + NY)
for j in range(NY - 1, 0, -1):
    boundary.append(j)

for k, idx in enumerate(boundary):
    idx2 = boundary[(k + 1) % len(boundary)]
    faces.append((idx, idx2, idx2 + bottom_start, idx + bottom_start))
    face_materials.append(1)  # madeira
    face_uvs.append([(0, 0), (1, 0), (1, 0.16), (0, 0.16)])

mesh = bpy.data.meshes.new("Deck simétrico com kicktails")
mesh.from_pydata(verts, [], faces)
mesh.materials.append(grip)
mesh.materials.append(wood)
mesh.materials.append(art)
mesh.update()

deck = bpy.data.objects.new("DECK - Shape do skate", mesh)
bpy.context.collection.objects.link(deck)

uv_layer = mesh.uv_layers.new(name="UVMap")
for poly, mat_index, coords in zip(mesh.polygons, face_materials, face_uvs):
    poly.material_index = mat_index
    poly.use_smooth = True
    for loop_index, uv_coord in zip(poly.loop_indices, coords):
        uv_layer.data[loop_index].uv = uv_coord

# Bordas arredondadas e normais corretas.
bevel = deck.modifiers.new("Bordas arredondadas do deck", "BEVEL")
bevel.width = 0.012
bevel.segments = 3
deck.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")

# Filete fino de madeira nas laterais.
def create_edge_lamination(z_shift, name, radius, mat):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = radius
    curve.bevel_resolution = 3
    spline = curve.splines.new('POLY')
    points = []
    samples = 160
    for i in range(samples + 1):
        u = -1 + 2 * i / samples
        x = u * LENGTH / 2
        y = half_width(u)
        z = deck_surface_z(u, 0) - THICKNESS * 0.53 + z_shift
        points.append((x, y, z))
    for i in range(samples, -1, -1):
        u = -1 + 2 * i / samples
        x = u * LENGTH / 2
        y = -half_width(u)
        z = deck_surface_z(u, 0) - THICKNESS * 0.53 + z_shift
        points.append((x, y, z))
    spline.points.add(len(points) - 1)
    for p, co in zip(spline.points, points):
        p.co = (*co, 1)
    spline.use_cyclic_u = True
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj

create_edge_lamination(0, "Filete de madeira do deck", 0.009, wood)

# ------------------------------------------------------------
# PEÇAS MECÂNICAS
# ------------------------------------------------------------
def cylinder_between(name, p1, p2, radius, mat, vertices=64, bevel_width=0.0):
    a, b = Vector(p1), Vector(p2)
    direction = b - a
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=direction.length,
        end_fill_type='NGON', location=(a + b) / 2
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = direction.to_track_quat('Z', 'Y')
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    if bevel_width:
        mod = obj.modifiers.new("Arredondamento", "BEVEL")
        mod.width = bevel_width
        mod.segments = 4
        obj.modifiers.new("Normais", "WEIGHTED_NORMAL")
    return obj

def rounded_box(name, location, dimensions, mat, bevel_width):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    mod = obj.modifiers.new("Cantos arredondados", "BEVEL")
    mod.width = bevel_width
    mod.segments = 5
    obj.modifiers.new("Normais", "WEIGHTED_NORMAL")
    return obj

def uv_sphere(name, location, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj

def torus(name, location, major, minor, mat, rotation=(math.pi/2, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major, minor_radius=minor,
        major_segments=48, minor_segments=16, location=location
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = rotation
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj

# Trucks: posicionados simetricamente perto das extremidades.
TRUCK_X = (-1.08, 1.08)
WHEEL_Z = -0.285
WHEEL_Y = 0.565
WHEEL_RADIUS = 0.172
WHEEL_WIDTH = 0.115

for index, x in enumerate(TRUCK_X, 1):
    # Baseplate achatada, presa sob o deck.
    rounded_box(f"Truck {index} - baseplate", (x, 0, 0.105),
                (0.39, 0.27, 0.045), metal, 0.035)

    # Kingpin central e borracha do pivô.
    cylinder_between(f"Truck {index} - kingpin", (x, 0, 0.08),
                     (x, 0, -0.105), 0.035, dark_metal, bevel_width=0.006)
    uv_sphere(f"Truck {index} - bucha", (x, 0, -0.105),
              (0.105, 0.095, 0.065), dark_metal)

    # Hanger: barra transversal contínua entre as rodas.
    cylinder_between(f"Truck {index} - hanger", (x, -0.57, -0.225),
                     (x, 0.57, -0.225), 0.052, metal, bevel_width=0.012)
    # Eixo atravessando o hanger.
    cylinder_between(f"Truck {index} - eixo", (x, -0.65, WHEEL_Z),
                     (x, 0.65, WHEEL_Z), 0.026, dark_metal, bevel_width=0.004)

    # Braços diagonais do hanger para o pivô central.
    for side in (-1, 1):
        cylinder_between(f"Truck {index} - braço {side}",
                         (x, 0, -0.13), (x, side * 0.45, -0.225),
                         0.045, metal, bevel_width=0.008)

    # Parafusos de montagem visíveis na parte superior.
    for dx in (-0.12, 0.12):
        for yy in (-0.075, 0.075):
            uv_sphere(f"Parafuso truck {index}", (x + dx, yy, 0.212),
                      (0.019, 0.019, 0.008), metal)

    # Duas rodas por truck, uma de cada lado da largura.
    for side in (-1, 1):
        y_center = side * WHEEL_Y
        y0 = y_center - WHEEL_WIDTH / 2
        y1 = y_center + WHEEL_WIDTH / 2
        cylinder_between(f"Roda {index} {side} - poliuretano",
                         (x, y0, WHEEL_Z), (x, y1, WHEEL_Z),
                         WHEEL_RADIUS, wheel_mat, vertices=80,
                         bevel_width=0.026)

        # Rolamento metálico concêntrico nas duas faces externas.
        for face_y in (y0 - 0.002, y1 + 0.002):
            cylinder_between("Rolamento - anel externo",
                             (x, face_y - 0.008, WHEEL_Z),
                             (x, face_y + 0.008, WHEEL_Z),
                             0.061, dark_metal, vertices=56, bevel_width=0.005)
            cylinder_between("Rolamento - miolo prateado",
                             (x, face_y - 0.010, WHEEL_Z),
                             (x, face_y + 0.010, WHEEL_Z),
                             0.034, metal, vertices=48, bevel_width=0.004)
            torus("Anel interno do rolamento",
                  (x, face_y + 0.010, WHEEL_Z), 0.044, 0.006, metal)

# ------------------------------------------------------------
# ILUMINACAO, CAMERA E CONFIGURACAO
# ------------------------------------------------------------
def area_light(name, location, energy, size, target):
    bpy.ops.object.light_add(type='AREA', location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.shape = 'DISK'
    light.data.size = size
    light.rotation_euler = (Vector(target) - light.location).to_track_quat('-Z', 'Y').to_euler()

area_light("Luz principal", (1.2, -3.8, 5.2), 1100, 4.0, (0, 0, 0))
area_light("Luz de recorte", (-3.8, 2.8, 3.0), 850, 3.0, (0, 0, 0))
area_light("Luz frontal", (4.0, 1.5, 1.8), 600, 2.5, (0, 0, 0))

bpy.ops.object.camera_add(location=(4.0, -6.6, 3.35))
camera = bpy.context.object
camera.name = "Camera - skate em tres quartos"
camera.rotation_euler = (Vector((0, 0, -0.02)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
camera.data.lens = 58
bpy.context.scene.camera = camera

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT' if hasattr(bpy.types, "SceneEEVEE") else 'BLENDER_EEVEE'
scene.render.resolution_x = 1200
scene.render.resolution_y = 800
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.unit_settings.system = 'METRIC'
scene.world.color = (0.018, 0.018, 0.018)

# Deixar o deck selecionado ao abrir o arquivo.
bpy.ops.object.select_all(action='DESELECT')
deck.select_set(True)
bpy.context.view_layer.objects.active = deck

print("Skate atualizado: 4 rodas mais afastadas, trucks alargados, UV inferior corrigido e 5 texturas.")
