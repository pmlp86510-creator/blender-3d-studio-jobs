# Caminhao C10 basculante estilizado - Blender
# Execute no Blender 3.x/4.x. Modelo com formas arredondadas e sem geometria quadrada excessiva.
import bpy
import math
from mathutils import Vector

# Limpar cena
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def material(name, color, metallic=0.0, roughness=0.35):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = roughness
    return m

blue = material("Azul intenso da cabine", (0.012, 0.16, 0.78), 0.32, 0.25)
blue_dark = material("Azul escuro", (0.008, 0.055, 0.25), 0.25, 0.3)
gray = material("Aco cinza da cacamba", (0.34, 0.39, 0.45), 0.65, 0.3)
gray_light = material("Metal claro", (0.68, 0.72, 0.77), 0.72, 0.24)
black = material("Chassi preto", (0.025, 0.03, 0.04), 0.25, 0.42)
rubber = material("Borracha", (0.018, 0.022, 0.028), 0.0, 0.82)
rubber_hi = material("Sulcos dos pneus", (0.045, 0.05, 0.06), 0.0, 0.9)
glass = material("Vidro fumê azulado", (0.012, 0.09, 0.15), 0.35, 0.16)
red = material("Vermelho refletivo", (0.85, 0.012, 0.018), 0.15, 0.25)
white = material("Branco", (0.88, 0.9, 0.92), 0.25, 0.22)
lamp = material("Farol", (1.0, 0.82, 0.48), 0.05, 0.18)
orange = material("Seta", (1.0, 0.22, 0.015), 0.1, 0.25)

def rounded_box(name, loc, scale, mat, bevel=0.08, segments=4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("Arredondamento suave", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        mod.profile = 0.5
        mod2 = o.modifiers.new("Normais suaves", "WEIGHTED_NORMAL")
    return o

def uv_sphere(name, loc, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o

def cylinder(name, loc, radius, depth, mat, rotation=(0, math.pi/2, 0), vertices=48, bevel=0.025):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rotation)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    if bevel:
        b = o.modifiers.new("Borda arredondada", "BEVEL")
        b.width = bevel
        b.segments = 3
        o.modifiers.new("Normais", "WEIGHTED_NORMAL")
    return o

def torus(name, loc, major, minor, mat, rotation=(math.pi/2, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=12, location=loc,
                                    major_radius=major, minor_radius=minor, rotation=rotation)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o

# Eixos: X comprimento (frente em -X), Y largura, Z altura.
# Chassi e conjunto inferior
rounded_box("Longarina principal", (0.05, 0, 0.83), (5.35, 1.18, 0.22), black, 0.12)
rounded_box("Plataforma inferior", (0.35, 0, 1.02), (4.9, 1.38, 0.18), gray, 0.09)
rounded_box("Tanque de combustivel", (-0.05, -0.78, 0.92), (0.92, 0.34, 0.48), black, 0.1)
rounded_box("Escapamento", (0.55, -0.82, 0.62), (1.15, 0.12, 0.12), gray_light, 0.05)

# Cabine: volumes sobrepostos com cantos grandes para silhueta menos cúbica
rounded_box("Cabine inferior", (-1.72, 0, 2.05), (2.18, 1.72, 1.55), blue, 0.24, 8)
rounded_box("Teto arredondado", (-1.77, 0, 2.91), (2.02, 1.68, 0.22), blue, 0.11, 8)
rounded_box("Capo dianteiro", (-3.02, 0, 1.92), (1.22, 1.68, 0.56), blue, 0.2, 8)
rounded_box("Nariz frontal", (-3.58, 0, 1.72), (0.18, 1.62, 0.42), blue_dark, 0.07, 5)

# Para-brisa frontal (face -X)
rounded_box("Para-brisa", (-2.83, 0, 2.55), (0.045, 1.38, 0.62), glass, 0.09, 8)
# Janela traseira e janelas laterais
rounded_box("Vidro traseiro", (-0.61, 0, 2.48), (0.04, 1.22, 0.48), glass, 0.055, 6)
for side in (-1, 1):
    y = side * 0.868
    rounded_box("Janela lateral dianteira", (-1.62, y, 2.48), (0.78, 0.035, 0.55), glass, 0.07, 8)
    rounded_box("Janela lateral traseira", (-0.98, y, 2.47), (0.34, 0.035, 0.53), glass, 0.06, 8)
    rounded_box("Moldura inferior da janela", (-1.38, y*1.01, 2.15), (1.18, 0.045, 0.055), gray_light, 0.02)
    # Maçaneta e retrovisor
    rounded_box("Macaneta", (-1.02, side*0.91, 2.02), (0.22, 0.055, 0.07), gray_light, 0.025)
    rounded_box("Braco retrovisor", (-2.52, side*1.02, 2.32), (0.08, 0.28, 0.07), black, 0.03)
    rounded_box("Espelho retrovisor", (-2.53, side*1.16, 2.42), (0.16, 0.12, 0.28), black, 0.05)

# Limpadores e detalhes do capô
for y in (-0.42, 0.42):
    bar = rounded_box("Limpador", (-2.84, y, 2.22), (0.42, 0.035, 0.035), black, 0.015)
    bar.rotation_euler[1] = -0.18
for y in (-0.48, 0.48):
    rounded_box("Vinco do capo", (-3.12, y, 2.215), (0.72, 0.025, 0.018), blue_dark, 0.008)

# Frente, grade, faróis e para-choque
rounded_box("Moldura da grade", (-3.69, 0, 1.69), (0.10, 1.12, 0.43), gray_light, 0.09, 8)
rounded_box("Grade preta", (-3.75, 0, 1.70), (0.035, 0.91, 0.28), black, 0.035, 6)
for z in (1.61, 1.70, 1.79):
    rounded_box("Friso da grade", (-3.78, 0, z), (0.025, 0.88, 0.025), gray_light, 0.01)
rounded_box("Emblema central", (-3.81, 0, 1.70), (0.035, 0.22, 0.13), red, 0.025)
for y in (-0.62, 0.62):
    cylinder("Aro do farol", (-3.73, y, 1.91), 0.22, 0.10, gray_light)
    uv_sphere("Lente do farol", (-3.80, y, 1.91), (0.055, 0.17, 0.17), lamp)
    rounded_box("Seta dianteira", (-3.73, y*1.34, 1.76), (0.08, 0.18, 0.09), orange, 0.035)
rounded_box("Para-choque dianteiro", (-3.83, 0, 1.37), (0.22, 1.95, 0.22), gray_light, 0.09, 8)
for y in (-0.72, 0.72):
    rounded_box("Suporte para-choque", (-3.76, y, 1.24), (0.12, 0.12, 0.18), black, 0.03)

# Caçamba basculante: deslocada 25 cm para a cabine, com cabeceira sobreposta para eliminar a fresta visual
rounded_box("Piso da cacamba", (0.62, 0, 2.02), (3.35, 1.72, 0.18), gray, 0.10, 6)
rounded_box("Painel frontal da cacamba", (-1.04, 0, 2.57), (0.20, 1.78, 1.12), gray, 0.08, 6)
for side in (-1, 1):
    y = side * 0.86
    rounded_box("Lateral da cacamba", (0.69, y, 2.55), (3.30, 0.13, 1.05), gray, 0.07, 6)
    rounded_box("Borda superior lateral", (0.69, y, 3.10), (3.42, 0.18, 0.12), gray_light, 0.055, 6)
    # Nervuras verticais
    for x in (-0.13, 0.80, 1.73, 2.66):
        rounded_box("Nervura lateral", (x-0.61, y*1.045, 2.56), (0.09, 0.055, 0.88), gray_light, 0.035, 5)
    # Refletores vermelhos
    for x in (0.00, 0.90, 1.80, 2.70):
        rounded_box("Refletor vermelho", (x-0.61, y*1.09, 2.25), (0.38, 0.035, 0.13), red, 0.025, 5)
# Tampa traseira
rounded_box("Tampa traseira", (2.36, 0, 2.55), (0.14, 1.72, 1.02), gray, 0.075, 6)
rounded_box("Borda superior traseira", (2.36, 0, 3.08), (0.20, 1.82, 0.12), gray_light, 0.05, 6)
for y in (-0.55, 0.55):
    rounded_box("Luz traseira", (2.46, y, 1.93), (0.06, 0.28, 0.28), black, 0.04)
    rounded_box("Lente traseira vermelha", (2.50, y, 1.98), (0.04, 0.22, 0.12), red, 0.025)
rounded_box("Para-choque traseiro", (2.52, 0, 1.42), (0.18, 1.95, 0.18), black, 0.06)
rounded_box("Faixa refletiva traseira", (2.62, 0, 1.43), (0.025, 1.45, 0.10), white, 0.01)

# União estrutural entre cabine e caçamba: reforço sob a cabeceira e fechamento da fresta.
rounded_box("Travessa de união cabine cacamba", (-0.72, 0, 1.92), (0.62, 1.55, 0.22), black, 0.08, 6)
rounded_box("Painel de transicao sob a cabine", (-0.72, 0, 2.12), (0.42, 1.58, 0.22), gray, 0.07, 6)

# Rodas com pneus arredondados, aros e parafusos. Quatro rodas.
wheel_x = (-2.35, 2.15)
for x in wheel_x:
    for side in (-1, 1):
        y = side * 0.91
        # pneu eixo Y
        cylinder("Pneu", (x, y, 0.78), 0.62, 0.34, rubber, rotation=(math.pi/2, 0, 0), bevel=0.08)
        # anel lateral do pneu
        torus("Borda lateral do pneu", (x, side*1.095, 0.78), 0.48, 0.065, rubber_hi)
        cylinder("Aro metalico", (x, side*1.105, 0.78), 0.37, 0.045, gray_light, rotation=(math.pi/2, 0, 0), bevel=0.025)
        cylinder("Centro do aro", (x, side*1.14, 0.78), 0.16, 0.055, gray, rotation=(math.pi/2, 0, 0), bevel=0.02)
        cylinder("Cubo da roda", (x, side*1.18, 0.78), 0.075, 0.06, black, rotation=(math.pi/2, 0, 0), bevel=0.015)
        for a in range(8):
            ang = a * math.tau / 8
            uv_sphere("Parafuso da roda", (x+math.cos(ang)*0.25, side*1.17, 0.78+math.sin(ang)*0.25), (0.035,0.025,0.035), black)
        # para-lama curvo em arco parcial, criado por curva bevelada
        curve = bpy.data.curves.new("Arco do paralama", 'CURVE')
        curve.dimensions = '3D'
        curve.bevel_depth = 0.075
        curve.bevel_resolution = 4
        spl = curve.splines.new('POLY')
        pts = []
        for i in range(17):
            ang = math.radians(18 + i*(144/16))
            pts.append((x+0.78*math.cos(ang), y*0.78, 0.78+0.78*math.sin(ang)))
        spl.points.add(len(pts)-1)
        for p, co in zip(spl.points, pts):
            p.co = (*co, 1)
        obj = bpy.data.objects.new("Paralama azul arredondado", curve)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(blue)

# Degraus laterais
for side in (-1, 1):
    rounded_box("Degrau", (-1.2, side*1.02, 1.18), (0.92, 0.38, 0.13), gray_light, 0.06, 6)

# Suspensão simplificada visível
for x in wheel_x:
    rounded_box("Eixo", (x, 0, 0.78), (0.20, 1.85, 0.18), black, 0.07)

# Iluminação e câmera para inspeção
world = bpy.context.scene.world
world.color = (0.055, 0.055, 0.055)
bpy.ops.object.light_add(type='AREA', location=(-4, -6, 8))
key = bpy.context.object
key.name = "Luz principal"
key.data.energy = 1500
key.data.shape = 'DISK'
key.data.size = 7
bpy.ops.object.light_add(type='AREA', location=(4, 4, 6))
fill = bpy.context.object
fill.name = "Luz de preenchimento"
fill.data.energy = 950
fill.data.size = 6
bpy.ops.object.camera_add(location=(-8.8, -10.5, 6.6))
cam = bpy.context.object
cam.name = "Camera principal"
target = Vector((0.0, 0.0, 1.55))
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = 52
scene = bpy.context.scene
scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE_NEXT' if hasattr(bpy.types, "EEVEE_NEXT") else 'BLENDER_EEVEE'
scene.render.resolution_x = 1200
scene.render.resolution_y = 850
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.film_transparent = False
scene.view_settings.view_transform = 'Standard'

# Selecionar toda a geometria para que o exportador do CloudForge
# consiga localizar os objetos do modelo (evita exportacao vazia).
bpy.ops.object.select_all(action='DESELECT')
mesh_objects = [o for o in bpy.context.scene.objects if o.type in {'MESH', 'CURVE'}]
for obj in mesh_objects:
    obj.select_set(True)
if mesh_objects:
    bpy.context.view_layer.objects.active = mesh_objects[0]

# Aplicar suavizacao de normais em todas as malhas, sem alterar a silhueta.
for obj in mesh_objects:
    if obj.type == 'MESH':
        for poly in obj.data.polygons:
            poly.use_smooth = True

print("Caminhao C10 criado; objetos selecionados para exportacao.")
