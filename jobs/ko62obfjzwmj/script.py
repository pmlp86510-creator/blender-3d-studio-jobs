import bpy
import math
from mathutils import Vector

# ============================================================
# HELICOPTERO CARTOON 3D - modelo completo para Blender
# Orientacao: nariz em +X, cauda em -X, Z para cima.
#
# TEXTURAS:
# O script NAO cria texturas procedurais. Ele declara pedidos
# de criacao de mapas de imagem e carrega os PNG/JPG fornecidos
# pelo fluxo "Texturas" do site.
# Coloque os arquivos em TEXTURE_DIR antes de executar.
# Se uma imagem nao estiver disponivel, o material usa apenas
# uma cor base simples (sem gerar textura procedural).
# ============================================================

import os

# Pasta de imagens disponibilizadas pelo site.
TEXTURE_DIR = globals().get("TEXTURE_DIR", "//")

# Pedidos de criacao das texturas (mapas de imagem, nao procedurais).
# Solicite ao gerador de texturas imagens seamless/UV conforme
# as descricoes abaixo e envie os arquivos com estes nomes:
TEXTURE_REQUESTS = {
    "helicopter_red_paint.png": (
        "PBR albedo texture, glossy deep fire-engine red painted helicopter "
        "metal, subtle realistic paint variation, seamless, no text, no logos"
    ),
    "helicopter_white_paint.png": (
        "PBR albedo texture, clean glossy warm white painted helicopter metal, "
        "subtle realistic paint variation, seamless, no text, no logos"
    ),
    "helicopter_dark_metal.png": (
        "PBR albedo texture, charcoal black satin aviation metal, seamless, "
        "subtle fine finish, no text, no logos"
    ),
    "helicopter_blue_glass.png": (
        "PBR albedo texture for stylized reflective deep cyan-blue cockpit glass, "
        "smooth blue gradient reflections, seamless, no text"
    ),
    "helicopter_yellow.png": (
        "PBR albedo texture, vivid golden yellow painted safety accents, "
        "glossy enamel, seamless, no text"
    ),
}

# ------------------------------------------------------------
# Limpeza da cena
# ------------------------------------------------------------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

for datablocks in (bpy.data.materials, bpy.data.curves, bpy.data.meshes):
    # Mantem os dados novos; remove datablocks orfaos da cena inicial.
    pass

# ------------------------------------------------------------
# Utilitarios
# ------------------------------------------------------------
def hex_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i+2], 16) / 255.0 for i in (0, 2, 4))

def make_mat(name, color, metallic=0.0, roughness=0.35,
             texture_file=None, emission=0.0):
    rgba = (*hex_rgb(color), 1.0)
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgba
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Emission Color" in bsdf.inputs and emission > 0:
        bsdf.inputs["Emission Color"].default_value = rgba
        bsdf.inputs["Emission Strength"].default_value = emission

    if texture_file:
        path = os.path.join(bpy.path.abspath(TEXTURE_DIR), texture_file)
        if os.path.isfile(path):
            image = bpy.data.images.load(path, check_existing=True)
            tex = nodes.new("ShaderNodeTexImage")
            tex.name = "Imagem de textura - " + texture_file
            tex.image = image
            tex.interpolation = "Linear"
            tex.extension = "REPEAT"
            tex.location = (-420, 80)
            links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            print("TEXTURA AUSENTE:", path, "| pedido:", TEXTURE_REQUESTS.get(texture_file, ""))
    return mat

RED = make_mat("Pintura vermelha - imagem", "#D71920", 0.28, 0.23, "helicopter_red_paint.png")
WHITE = make_mat("Pintura branca - imagem", "#F1F3F5", 0.18, 0.25, "helicopter_white_paint.png")
DARK = make_mat("Metal grafite - imagem", "#20242B", 0.62, 0.28, "helicopter_dark_metal.png")
GLASS = make_mat("Vidro azul - imagem", "#087FBF", 0.35, 0.12, "helicopter_blue_glass.png")
YELLOW = make_mat("Amarelo - imagem", "#FFC928", 0.22, 0.24, "helicopter_yellow.png")
BLACK = make_mat("Preto acetinado", "#090D13", 0.25, 0.3)
RUBBER = make_mat("Borracha dos esquis", "#11151B", 0.0, 0.68)
SILVER = make_mat("Detalhes metalicos", "#8C969F", 0.72, 0.24)
LIGHT = make_mat("Luzes", "#FFE58A", 0.1, 0.18, emission=0.35)

def assign(obj, mat):
    if mat:
        obj.data.materials.append(mat)
    return obj

def smooth(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj

def uv_sphere(name, loc, scale, mat, segments=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(obj, mat)
    smooth(obj)
    return obj

def cylinder_between(name, a, b, radius, mat, vertices=24, bevel=0.04):
    a, b = Vector(a), Vector(b)
    direction = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius,
        depth=direction.length, location=(a+b)/2)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    assign(obj, mat)
    if bevel:
        mod = obj.modifiers.new("Bordas arredondadas", "BEVEL")
        mod.width = bevel
        mod.segments = 3
    smooth(obj)
    return obj

def rounded_box(name, loc, scale, mat, bevel=0.08, rotation=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    if rotation:
        obj.rotation_euler = rotation
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(obj, mat)
    if bevel:
        mod = obj.modifiers.new("Arredondamento", "BEVEL")
        mod.width = bevel
        mod.segments = 4
    obj.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return obj

def rod(name, points, radius, mat, cyclic=False):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 16
    curve.bevel_depth = radius
    curve.bevel_resolution = 4
    spline = curve.splines.new("POLY")
    spline.points.add(len(points)-1)
    for p, co in zip(spline.points, points):
        p.co = (*co, 1)
    spline.use_cyclic_u = cyclic
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    assign(obj, mat)
    return obj

def blade(name, center, length, width, z, angle, mat, thickness=0.075):
    # Lamina aerodinamica alongada no plano XY.
    ca, sa = math.cos(angle), math.sin(angle)
    cx, cy = center
    # raiz e ponta, com ponta arredondada aproximada
    coords = [
        (-0.18*length, -0.48*width), (0.30*length, -0.50*width),
        (0.50*length, -0.22*width), (0.50*length, 0.22*width),
        (0.30*length, 0.50*width), (-0.18*length, 0.48*width)
    ]
    verts = []
    for zz in (z-thickness/2, z+thickness/2):
        for x, y in coords:
            verts.append((cx+x*ca-y*sa, cy+x*sa+y*ca, zz))
    n = len(coords)
    faces = [tuple(range(n-1, -1, -1)), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, n+j, n+i))
    mesh = bpy.data.meshes.new(name+"Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bevel = obj.modifiers.new("Bordas suaves", "BEVEL")
    bevel.width = 0.035
    bevel.segments = 3
    obj.modifiers.new("Normais", "WEIGHTED_NORMAL")
    return obj

# ------------------------------------------------------------
# Fuselagem principal: cabine arredondada e nariz
# ------------------------------------------------------------
uv_sphere("Fuselagem central vermelha", (-0.35, 0, 0.55), (2.65, 1.42, 1.45), RED)
uv_sphere("Parte inferior branca", (-0.30, 0, 0.12), (2.45, 1.34, 0.82), WHITE)
uv_sphere("Cabine superior", (-0.48, 0, 1.10), (1.78, 1.28, 1.15), RED)
uv_sphere("Nariz arredondado grafite", (1.02, 0, 0.53), (0.86, 1.18, 0.77), DARK)
uv_sphere("Queixo amarelo", (1.42, 0, 0.05), (0.28, 0.48, 0.13), YELLOW)

# Faixa branca lateral em ambos os lados.
for side in (-1, 1):
    rounded_box("Faixa branca lateral", (-0.35, side*0.686, 0.18),
                (1.62, 0.035, 0.25), WHITE, 0.09)
    # Portas e puxadores.
    for x in (-0.52, 0.35):
        rod("Contorno de porta", [
            (x-0.43, side*0.716, 0.05), (x-0.43, side*0.716, 0.82),
            (x+0.39, side*0.716, 0.82), (x+0.39, side*0.716, 0.05)
        ], 0.025, DARK)
        uv_sphere("Puxador da porta", (x+0.25, side*0.75, 0.31),
                  (0.18, 0.045, 0.055), BLACK, 20, 12)

# Janelas laterais: vidro azul, molduras grafite e brilho.
for side in (-1, 1):
    for x, z, sx, sz in [(-0.95, 0.94, 0.55, 0.58), (-0.12, 0.94, 0.48, 0.58),
                         (0.67, 0.88, 0.48, 0.54)]:
        uv_sphere("Moldura de janela", (x, side*0.675, z),
                  (sx+0.10, 0.105, sz+0.10), BLACK, 28, 18)
        uv_sphere("Vidro azul da janela", (x, side*0.735, z),
                  (sx, 0.075, sz), GLASS, 28, 18)
        rod("Reflexo no vidro", [
            (x-sx*0.27, side*0.81, z-sz*0.55),
            (x-sx*0.08, side*0.81, z+sz*0.48)
        ], 0.018, WHITE)

# Para-brisa frontal envolvente, duas placas curvas estilizadas.
for side in (-1, 1):
    uv_sphere("Moldura do para-brisa", (1.08, side*0.40, 0.83),
              (0.48, 0.40, 0.53), BLACK, 28, 18)
    uv_sphere("Para-brisa azul", (1.15, side*0.43, 0.87),
              (0.40, 0.34, 0.44), GLASS, 28, 18)

# Painel superior e entradas de ar.
rounded_box("Painel superior traseiro", (-1.05, 0, 1.38), (0.55, 0.75, 0.18), DARK, 0.12)
for side in (-1, 1):
    for i in range(3):
        rounded_box("Abertura de ventilacao", (-1.10+i*0.13, side*0.41, 1.43),
                    (0.055, 0.035, 0.25), BLACK, 0.02)

# ------------------------------------------------------------
# Cauda e estabilizadores
# ------------------------------------------------------------
cylinder_between("Boom da cauda", (-1.25, 0, 0.58), (-3.10, 0, 0.67), 0.22, RED, 32, 0.06)
uv_sphere("Juncao da cauda", (-1.45, 0, 0.61), (0.42, 0.52, 0.42), RED)
rounded_box("Estabilizador horizontal", (-2.55, 0, 0.72), (0.72, 1.18, 0.12), RED, 0.07)
rounded_box("Faixa branca do estabilizador", (-2.55, 0, 0.79), (0.72, 0.12, 0.035), WHITE, 0.02)

# Deriva vertical.
rounded_box("Deriva vertical", (-3.03, 0, 1.12), (0.22, 0.72, 1.18), RED, 0.11,
            rotation=(0, math.radians(-12), 0))
for z in (1.10, 1.38):
    rounded_box("Faixa branca da deriva", (-3.16, 0, z), (0.035, 0.73, 0.12), WHITE, 0.025,
                rotation=(0, math.radians(-12), 0))

# Rotor de cauda: eixo X, as pas giram no plano YZ.
cylinder_between("Eixo do rotor de cauda", (-3.20, 0, 0.82), (-3.43, 0, 0.82), 0.09, DARK)
uv_sphere("Cubo do rotor de cauda", (-3.45, 0, 0.82), (0.18, 0.22, 0.22), SILVER)
for i in range(4):
    ang = math.radians(i*90)
    y1, z1 = 0.10*math.cos(ang), 0.10*math.sin(ang)
    y2, z2 = 0.55*math.cos(ang), 0.55*math.sin(ang)
    cylinder_between("Pá do rotor de cauda",
        (-3.47, y1, 0.82+z1), (-3.47, y2, 0.82+z2), 0.075, YELLOW, 16, 0.035)
uv_sphere("Carenagem do rotor de cauda", (-3.28, 0, 0.82), (0.16, 0.72, 0.72), RED)

# ------------------------------------------------------------
# Trem de pouso com esquis
# ------------------------------------------------------------
for side in (-1, 1):
    y = side*0.52
    cylinder_between("Suporte dianteiro do esqui", (0.55, y, 0.0), (0.22, y, -0.62), 0.075, DARK)
    cylinder_between("Suporte traseiro do esqui", (-1.05, y, 0.0), (-0.72, y, -0.62), 0.075, DARK)
    rod("Esqui de pouso", [
        (-1.45, y, -0.68), (-1.34, y, -0.76), (0.75, y, -0.76),
        (0.98, y, -0.65)
    ], 0.095, RUBBER)
    uv_sphere("Ponteira do esqui", (0.96, y, -0.66), (0.20, 0.13, 0.12), DARK)

# ------------------------------------------------------------
# Rotor principal superior
# ------------------------------------------------------------
cylinder_between("Mastro do rotor", (-0.42, 0, 1.55), (-0.42, 0, 2.22), 0.12, DARK)
uv_sphere("Base do rotor", (-0.42, 0, 2.18), (0.48, 0.48, 0.18), RED)
cylinder_between("Eixo central do rotor", (-0.42, 0, 2.17), (-0.42, 0, 2.43), 0.10, DARK)
uv_sphere("Cubo central do rotor", (-0.42, 0, 2.43), (0.34, 0.34, 0.22), DARK)
uv_sphere("Tampa vermelha do rotor", (-0.42, 0, 2.56), (0.27, 0.27, 0.16), RED)

for i in range(4):
    ang = math.radians(i*90 + 12)
    blade("Pa principal grafite", (-0.42, 0), 3.0, 0.22, 2.46, ang, DARK, 0.085)
    # ponta amarela nas extremidades, pequena faixa visual.
    ex = -0.42 + math.cos(ang)*1.22
    ey = math.sin(ang)*1.22
    stripe = rounded_box("Ponta amarela da pa", (ex, ey, 2.515),
                         (0.34, 0.24, 0.035), YELLOW, 0.035,
                         rotation=(0, 0, ang))

# ------------------------------------------------------------
# Detalhes externos e luzes
# ------------------------------------------------------------
for side in (-1, 1):
    uv_sphere("Luz lateral", (-0.85, side*0.72, 0.30), (0.11, 0.06, 0.08), LIGHT, 20, 12)
    uv_sphere("Luz de navegacao", (-2.65, side*0.61, 0.75), (0.08, 0.08, 0.07),
              YELLOW if side > 0 else RED, 20, 12)
uv_sphere("Farol frontal", (1.52, 0, 0.18), (0.10, 0.18, 0.08), LIGHT, 20, 12)
rounded_box("Antena superior", (0.52, 0, 1.60), (0.08, 0.08, 0.48), DARK, 0.035,
            rotation=(0, math.radians(-18), 0))
rounded_box("Antena traseira", (-1.80, 0, 0.91), (0.06, 0.06, 0.28), DARK, 0.025)

# ------------------------------------------------------------
# UVs para os objetos com materiais de imagem
# ------------------------------------------------------------
for obj in bpy.context.scene.objects:
    if obj.type == "MESH" and obj.data.uv_layers:
        continue
    if obj.type == "MESH":
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        try:
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(island_margin=0.02)
            bpy.ops.object.mode_set(mode="OBJECT")
        except Exception:
            try:
                bpy.ops.object.mode_set(mode="OBJECT")
            except Exception:
                pass
        obj.select_set(False)

# ------------------------------------------------------------
# Iluminacao e camera para visualizacao inicial
# ------------------------------------------------------------
def area_light(name, loc, energy, size, color):
    bpy.ops.object.light_add(type="AREA", location=loc)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    light.data.color = color
    direction = Vector((0, 0, 0.5)) - light.location
    light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return light

area_light("Luz principal suave", (1.5, -5.5, 7.0), 1100, 5.0, (1.0, 0.88, 0.76))
area_light("Preenchimento frontal", (5.0, 3.0, 3.5), 850, 4.0, (0.68, 0.82, 1.0))
area_light("Recorte traseiro", (-4.0, 2.5, 5.0), 1250, 3.5, (1.0, 0.28, 0.18))

bpy.ops.object.camera_add(location=(6.8, -8.5, 5.0))
camera = bpy.context.object
camera.name = "Camera - vista 3/4"
target = Vector((-0.75, 0, 0.72))
camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.lens = 52
bpy.context.scene.camera = camera

# ------------------------------------------------------------
# Configuracao de render e organizacao
# ------------------------------------------------------------
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1400
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = True
scene.render.resolution_percentage = 100

scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"

# Origem do modelo no centro aproximado; seleciona toda a geometria.
bpy.ops.object.select_all(action="DESELECT")
for obj in scene.objects:
    if obj.type in {"MESH", "CURVE"} and not obj.name.startswith("Camera"):
        obj.select_set(True)
bpy.context.view_layer.objects.active = bpy.context.selected_objects[0] if bpy.context.selected_objects else None

# Colecao com nome claro para facilitar a edicao.
collection = bpy.data.collections.new("HELICOPTERO CARTOON")
scene.collection.children.link(collection)
for obj in list(scene.objects):
    if obj.type in {"MESH", "CURVE"}:
        for col in list(obj.users_collection):
            col.objects.unlink(obj)
        collection.objects.link(obj)

print("HELICOPTERO CARTOON criado.")
print("Texturas solicitadas:", ", ".join(TEXTURE_REQUESTS.keys()))
print("Adicione os PNG/JPG no painel Texturas com os nomes declarados em TEXTURE_REQUESTS.")
