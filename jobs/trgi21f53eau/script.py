import bpy
import math
from mathutils import Vector

# ------------------------------------------------------------
# CARRO RADICAL DE CORRIDA - modelo 3D estilizado para Blender\n# Texturas bitmap criadas no próprio script; sem texturas procedurais ou arquivos externos.
# Frente do carro = -Y | escala aproximada: 5,5 m x 2,8 m x 1,8 m
# ------------------------------------------------------------

# Limpar a cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# Unidades e render com fundo transparente
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 1200
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.film_transparent = True

# Materiais
def make_bitmap_texture(name, base_color, accent_color=None, pattern="plain"):
    """
    Cria uma textura de imagem (bitmap) diretamente no Blender.
    Não usa nós de ruído, Voronoi, wave, displacement ou MAT.procedural_texture.
    A imagem é gerada como pixels, conectada ao material e empacotada no .blend.
    """
    width = height = 128
    image = bpy.data.images.new(name=name + " - imagem", width=width, height=height, alpha=True)
    pixels = []
    accent = accent_color or base_color

    for y in range(height):
        for x in range(width):
            u = x / max(1, width - 1)
            v = y / max(1, height - 1)
            use_accent = False

            if pattern == "racing_stripes":
                # Faixas diagonais discretas na pintura da carroceria.
                use_accent = ((x + 2 * y) % 48) < 5
            elif pattern == "rubber":
                # Ranhuras escuras repetidas na borracha.
                use_accent = (y % 18) < 2
            elif pattern == "metal":
                # Linhas finas de acabamento metálico.
                use_accent = (y % 24) < 2
            elif pattern == "glass":
                # Reflexo suave em uma faixa superior do vidro.
                use_accent = (y > 100 and 18 < x < 112)
            elif pattern == "plain":
                use_accent = False

            c = accent if use_accent else base_color
            pixels.extend((c[0], c[1], c[2], 1.0))

    image.pixels.foreach_set(pixels)
    image.pack()
    return image

def material(name, color, metallic=0.0, roughness=0.35,
             accent=None, pattern="plain"):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    # Textura raster criada no próprio código e ligada ao Base Color.
    image = make_bitmap_texture(name, color, accent, pattern)
    tex = nodes.new("ShaderNodeTexImage")
    tex.name = name + " - textura bitmap"
    tex.label = "Textura de imagem criada pelo script"
    tex.image = image
    tex.interpolation = 'Linear'
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat

red = material("Vermelho brilhante", (0.72, 0.012, 0.025), 0.35, 0.23,
               (1.0, 0.055, 0.025), "racing_stripes")
red_dark = material("Vermelho escuro", (0.22, 0.008, 0.015), 0.25, 0.3,
                    (0.36, 0.018, 0.02), "plain")
yellow = material("Amarelo elétrico", (1.0, 0.55, 0.008), 0.25, 0.25,
                  (1.0, 0.78, 0.06), "plain")
black = material("Borracha preta", (0.012, 0.015, 0.02), 0.0, 0.72,
                 (0.035, 0.04, 0.045), "rubber")
rubber = material("Borracha lateral", (0.035, 0.04, 0.045), 0.0, 0.6,
                  (0.06, 0.065, 0.07), "rubber")
metal = material("Metal cromado", (0.48, 0.53, 0.58), 0.8, 0.22,
                 (0.68, 0.72, 0.76), "metal")
dark_metal = material("Metal grafite", (0.045, 0.055, 0.07), 0.65, 0.3,
                      (0.075, 0.085, 0.10), "metal")
glass = material("Vidro fumê", (0.018, 0.055, 0.085), 0.45, 0.12,
                 (0.10, 0.22, 0.30), "glass")
blue = material("Faróis azul neon", (0.015, 0.45, 1.0), 0.2, 0.16,
                (0.25, 0.72, 1.0), "plain")
white = material("Luzes", (1.0, 0.88, 0.55), 0.1, 0.2,
                 (1.0, 0.98, 0.8), "plain")
seatmat = material("Banco preto", (0.025, 0.025, 0.032), 0.0, 0.55,
                   (0.045, 0.045, 0.055), "plain")

def finish(obj, name, mat, bevel=0.0):
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Bordas arredondadas", 'BEVEL')
        mod.width = bevel
        mod.segments = 3
        obj.modifiers.new("Normais suaves", 'WEIGHTED_NORMAL')
    return obj

def cube(name, loc, scale, mat, bevel=0.08, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.object
    ob.dimensions = scale
    if rot:
        ob.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(ob, name, mat, bevel)

def uv(name, loc, scale, mat, seg=32, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    ob = bpy.context.object
    ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for p in ob.data.polygons:
        p.use_smooth = True
    return finish(ob, name, mat)

def cyl(name, loc, radius, depth, mat, axis='Y', vertices=48, bevel=0.025):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    ob = bpy.context.object
    if axis == 'Y':
        ob.rotation_euler[0] = math.pi / 2
    elif axis == 'X':
        ob.rotation_euler[1] = math.pi / 2
    for p in ob.data.polygons:
        p.use_smooth = True
    return finish(ob, name, mat, bevel)

def cone_between(name, a, b, r1, r2, mat):
    mid = (Vector(a) + Vector(b)) / 2
    direction = Vector(b) - Vector(a)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=r1, radius2=r2,
                                    depth=direction.length, location=mid)
    ob = bpy.context.object
    ob.rotation_euler = direction.to_track_quat('Z', 'Y').to_euler()
    return finish(ob, name, mat, 0.025)

# Chassi inferior e assoalho
cube("Assoalho central", (0, 0.05, 0.62), (1.45, 3.55, 0.28), dark_metal, 0.12)
cube("Chassi vermelho", (0, 0.05, 0.82), (1.62, 3.45, 0.36), red_dark, 0.18)

# Carroceria principal, capô e traseira
uv("Carroceria principal", (0, -0.12, 1.02), (0.91, 1.82, 0.43), red)
cube("Capô frontal", (0, -1.18, 1.18), (1.42, 1.18, 0.25), red, 0.22)
cube("Nariz dianteiro", (0, -1.83, 0.98), (0.78, 0.72, 0.22), red, 0.16)
cube("Painel traseiro", (0, 1.25, 1.05), (1.48, 0.92, 0.32), red, 0.18)

# Bico baixo e splitter dianteiro
cube("Splitter dianteiro preto", (0, -2.08, 0.66), (1.92, 0.5, 0.12), black, 0.045)
for s in (-1, 1):
    cube("Aleta dianteira amarela", (s*0.83, -1.93, 0.77), (0.48, 0.42, 0.12),
         yellow, 0.06, (0, 0, s*0.12))
    # Chamas/raios amarelos laterais
    cube("Raio amarelo lateral", (s*0.79, 0.05, 1.16), (0.07, 1.02, 0.045),
         yellow, 0.025, (0, 0, s*0.34))

# Cockpit elevado de um único ocupante
cube("Base do cockpit", (0, 0.38, 1.28), (1.15, 1.22, 0.22), red_dark, 0.18)
uv("Banco único", (0, 0.58, 1.48), (0.39, 0.48, 0.47), seatmat)
uv("Encosto do banco", (0, 0.82, 1.73), (0.36, 0.18, 0.48), black)
cube("Painel interno", (0, -0.12, 1.43), (0.72, 0.18, 0.16), dark_metal, 0.05)
# Volante
cyl("Coluna do volante", (0, 0.02, 1.55), 0.045, 0.34, metal, axis='Y')
bpy.ops.mesh.primitive_torus_add(major_radius=0.19, minor_radius=0.035,
                                major_segments=32, minor_segments=10,
                                location=(0, -0.13, 1.62), rotation=(math.pi/2, 0, 0))
finish(bpy.context.object, "Volante", black, 0)

# Para-brisa fumê inclinado
cube("Para-brisa fumê", (0, -0.35, 1.62), (0.92, 0.12, 0.48), glass, 0.08,
     (math.radians(-24), 0, 0))

# Rodas: quatro pneus grandes com aro amarelo e cubo metálico
wheel_y = (-1.18, 1.18)
wheel_x = (-0.96, 0.96)
for y in wheel_y:
    for x in wheel_x:
        cyl("Pneu largo", (x, y, 0.62), 0.56, 0.38, black, 'X', 48, 0.04)
        # banda externa e aro
        cyl("Banda lateral do pneu", (x + (0.205 if x > 0 else -0.205), y, 0.62),
            0.43, 0.025, rubber, 'X', 48, 0.015)
        face_x = x + (0.225 if x > 0 else -0.225)
        cyl("Aro amarelo", (face_x, y, 0.62), 0.34, 0.045, yellow, 'X', 48, 0.02)
        cyl("Miolo escuro do aro", (face_x + (0.028 if x > 0 else -0.028), y, 0.62),
            0.245, 0.05, dark_metal, 'X', 40, 0.02)
        cyl("Cubo cromado", (face_x + (0.06 if x > 0 else -0.06), y, 0.62),
            0.09, 0.07, metal, 'X', 32, 0.015)
        # para-lamas sobre cada roda
        uv("Para-lama vermelho", (x*0.88, y, 1.05), (0.37, 0.68, 0.17), red)
        cube("Friso amarelo do para-lama", (x*0.88, y, 1.18),
             (0.12, 0.72, 0.045), yellow, 0.025)

# Faróis frontais azuis e luzes auxiliares
for s in (-1, 1):
    cube("Farol azul", (s*0.48, -1.91, 1.12), (0.34, 0.09, 0.17),
         blue, 0.055, (0, s*0.12, s*0.12))
    cube("Luz auxiliar", (s*0.72, -1.78, 0.92), (0.16, 0.08, 0.09),
         white, 0.025)

# Entradas de ar e escapamentos laterais
for s in (-1, 1):
    cube("Entrada de ar lateral", (s*0.79, 0.72, 1.18), (0.18, 0.48, 0.13),
         black, 0.045)
    for yy in (0.68, 0.94):
        cyl("Ponteira de escapamento", (s*0.91, yy, 0.87), 0.105, 0.34,
            metal, 'X', 32, 0.018)
        cyl("Interior do escapamento", (s*1.095, yy, 0.87), 0.066, 0.018,
            black, 'X', 32, 0.008)

# Aerofólio traseiro alto, suportes e placas laterais
for s in (-1, 1):
    cube("Suporte do aerofólio", (s*0.48, 1.43, 1.55), (0.10, 0.16, 0.72),
         dark_metal, 0.035, (math.radians(-8), 0, 0))
cube("Aerofólio traseiro", (0, 1.48, 1.91), (2.15, 0.42, 0.13), red, 0.07)
cube("Faixa amarela do aerofólio", (0, 1.48, 1.99), (1.72, 0.12, 0.035),
     yellow, 0.018)
for s in (-1, 1):
    cube("Placa lateral do aerofólio", (s*1.02, 1.47, 1.78), (0.12, 0.48, 0.42),
         red, 0.045, (0, s*0.12, 0))

# Lanternas traseiras
for s in (-1, 1):
    cube("Lanterna traseira", (s*0.48, 1.73, 1.12), (0.32, 0.08, 0.15),
         yellow, 0.035)
    cube("Lente vermelha", (s*0.48, 1.78, 1.12), (0.22, 0.035, 0.09),
         red_dark, 0.02)

# Detalhes aerodinâmicos e pequenos rebites
for s in (-1, 1):
    cube("Aleta traseira", (s*0.72, 1.1, 1.25), (0.18, 0.62, 0.12),
         yellow, 0.04, (0, 0, s*0.16))
    for yy in (-0.7, 0.25, 1.25):
        uv("Rebite lateral", (s*0.91, yy, 1.0), (0.025, 0.025, 0.025), metal, 16, 8)

# Pequenas entradas de ar no capô
for s in (-1, 1):
    cube("Entrada de ar do capô", (s*0.22, -1.15, 1.32), (0.12, 0.42, 0.035),
         black, 0.025)

# Câmera e iluminação de estúdio (o fundo continua transparente)
def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()

bpy.ops.object.camera_add(location=(7.8, -9.5, 6.8))
camera = bpy.context.object
camera.name = "Camera de apresentação"
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 8.0
point_at(camera, (0, 0, 0.9))
scene.camera = camera

def area_light(name, loc, power, size, target):
    bpy.ops.object.light_add(type='AREA', location=loc)
    light = bpy.context.object
    light.name = name
    light.data.energy = power
    light.data.shape = 'DISK'
    light.data.size = size
    point_at(light, target)

area_light("Luz principal", (4, -5, 7), 1500, 5, (0, 0, 0.8))
area_light("Luz de preenchimento", (-4, -1, 4), 1100, 4, (0, 0, 0.8))
area_light("Luz traseira", (1, 5, 5), 1700, 3, (0, 0, 1))

# Mundo neutro; transparência habilitada no render
world = bpy.data.worlds.new("Mundo transparente") if not bpy.data.worlds else bpy.data.worlds[0]
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.025, 0.03, 0.04, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25

# Organizar a seleção no carro para facilitar a inspeção no viewport
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:
    if ob.type == 'MESH' and ("Carroceria principal" in ob.name or "Capô frontal" in ob.name):
        ob.select_set(True)
bpy.context.view_layer.objects.active = bpy.context.selected_objects[0] if bpy.context.selected_objects else None

# Enquadramento inicial do viewport em perspectiva
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_distance = 8.5
            area.spaces.active.region_3d.view_location = (0, 0, 0.9)
            area.spaces.active.region_3d.view_perspective = 'PERSP'

print("Modelo 3D do carro radical criado. Frente do veículo: -Y.")
