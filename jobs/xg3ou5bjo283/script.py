import bpy
import math
from mathutils import Vector

# ============================================================
# CHEVROLET C10 - CAMINHAO CACAMBA BAIXA - MODELO CARTOON 3D
# Script para Blender (bpy). Nao salva nem exporta arquivos.
# ANTES DE EXECUTAR, envie estas 3 imagens na aba Texturas do site:
#   azul_metalico.png
#   metal_cacamba.png
#   borracha_pneus.png
# O script carrega as imagens por TEXTURES[...] e aplica nos materiais.
# Frente do veiculo: eixo X negativo. Largura: eixo Y.
# ============================================================

# Limpar a cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# Unidades e configuracao
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 1200
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100

# ---------- Materiais ----------
def material(name, color, metallic=0.0, roughness=0.35):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return m

blue = material("Azul royal - pintura metalica", (0.008, 0.12, 0.78), 0.62, 0.23)
blue_light = material("Azul de destaque", (0.025, 0.28, 1.0), 0.48, 0.22)
blue_dark = material("Azul escuro", (0.006, 0.035, 0.19), 0.45, 0.28)
rubber = material("Borracha dos pneus", (0.012, 0.015, 0.022), 0.0, 0.78)
rubber_side = material("Laterais dos pneus", (0.028, 0.032, 0.04), 0.0, 0.72)
steel = material("Metal cinza da cacamba", (0.32, 0.37, 0.43), 0.72, 0.3)
steel_light = material("Metal claro", (0.68, 0.73, 0.78), 0.78, 0.23)
steel_dark = material("Metal escuro", (0.075, 0.09, 0.12), 0.65, 0.34)
glass = material("Vidro fumê", (0.012, 0.035, 0.065), 0.35, 0.12)
glass_glint = material("Reflexo azul do vidro", (0.08, 0.25, 0.42), 0.4, 0.18)
black = material("Preto", (0.008, 0.01, 0.014), 0.1, 0.4)
white = material("Branco", (0.88, 0.9, 0.92), 0.15, 0.24)
chrome = material("Cromado", (0.72, 0.78, 0.84), 0.88, 0.18)
red = material("Vermelho", (0.82, 0.012, 0.018), 0.25, 0.23)
amber = material("Laranja das setas", (1.0, 0.25, 0.012), 0.18, 0.22)
lamp = material("Luz dos farois", (1.0, 0.78, 0.38), 0.12, 0.16)
seat_mat = material("Interior preto", (0.018, 0.025, 0.035), 0.0, 0.62)

# ---------- Texturas externas fornecidas pelo usuario ----------
# O site Blender 3D Studio disponibiliza os arquivos enviados em TEXTURES.
# As imagens sao carregadas e conectadas aos materiais correspondentes.
TEXTURE_FILES = {
    "azul_metalico.png": "blue",
    "metal_cacamba.png": "steel",
    "borracha_pneus.png": "rubber",
}

def apply_image_texture(material_name, texture_filename, bump_strength=0.10):
    mat = bpy.data.materials.get(material_name)
    if mat is None:
        print("Material nao encontrado:", material_name)
        return

    # TEXTURES e fornecido pelo Blender 3D Studio ao enviar as imagens.
    if "TEXTURES" not in globals() or texture_filename not in TEXTURES:
        print("Textura ausente em TEXTURES:", texture_filename)
        return

    image = bpy.data.images.load(TEXTURES[texture_filename], check_existing=True)
    image.pack()

    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        return

    tex = nodes.new("ShaderNodeTexImage")
    tex.name = "Imagem de textura - " + texture_filename
    tex.label = texture_filename
    tex.image = image
    tex.extension = 'REPEAT'
    tex.interpolation = 'Linear'

    coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (3.0, 3.0, 3.0)
    links.new(coord.outputs["Generated"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    # Relevo discreto para dar leitura de superficie sem deformar a geometria.
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.025
    links.new(tex.outputs["Color"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Azul metalico na pintura da cabine e do capo.
apply_image_texture("Azul royal - pintura metalica", "azul_metalico.png", 0.045)
apply_image_texture("Azul de destaque", "azul_metalico.png", 0.035)

# Aco industrial na caçamba e seus reforcos.
apply_image_texture("Metal cinza da cacamba", "metal_cacamba.png", 0.12)
apply_image_texture("Metal claro", "metal_cacamba.png", 0.07)

# Borracha texturizada nos pneus e nas laterais.
apply_image_texture("Borracha dos pneus", "borracha_pneus.png", 0.22)
apply_image_texture("Laterais dos pneus", "borracha_pneus.png", 0.12)

# ---------- Funcoes de modelagem ----------
def finish(obj, name, mat, bevel=0.0, smooth=False):
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    if bevel > 0:
        mod = obj.modifiers.new("Bordas arredondadas", 'BEVEL')
        mod.width = bevel
        mod.segments = 6
        mod.affect = 'EDGES'
        obj.modifiers.new("Normais suaves", 'WEIGHTED_NORMAL')
    if smooth and obj.type == 'MESH':
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj

def cube(name, loc, scale, mat, bevel=0.05):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, name, mat, bevel)

def uv_sphere(name, loc, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=loc)
    o = bpy.context.object
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, name, mat, 0, True)

def cyl(name, loc, radius, depth, mat, rotation=(0,0,0), vertices=48, bevel=0.025):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth,
                                        location=loc, rotation=rotation)
    return finish(bpy.context.object, name, mat, bevel, True)

def torus(name, loc, major, minor, mat, rotation=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=48, minor_segments=12,
                                     location=loc, rotation=rotation)
    return finish(bpy.context.object, name, mat, 0, True)

def beam(name, a, b, radius, mat, vertices=16):
    mid = (Vector(a) + Vector(b)) / 2
    vec = Vector(b) - Vector(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius,
        depth=vec.length, location=mid)
    o = bpy.context.object
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = vec.to_track_quat('Z', 'Y')
    return finish(o, name, mat, radius*0.25, True)

def curved_arch(name, x, y, z, radius, mat):
    # Arco de paralama em curva, acompanhando o pneu (sem bloco quadrado).
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = 24
    curve.bevel_depth = 0.060
    curve.bevel_resolution = 4
    spline = curve.splines.new('POLY')
    steps = 24
    spline.points.add(steps)
    for i in range(steps + 1):
        ang = math.pi * i / steps
        px = x + math.cos(ang) * radius
        pz = z + math.sin(ang) * radius
        spline.points[i].co = (px, y, pz, 1)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj

def text_obj(body, loc, size, mat, rot=(math.pi/2,0,0), extrude=0.003):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.data.body = body
    o.data.size = size
    o.data.extrude = extrude
    o.data.bevel_depth = 0.001
    o.data.align_x = 'CENTER'
    o.data.align_y = 'CENTER'
    return finish(o, "Identificacao " + body, mat, 0)

# ---------- Chassi e suspensao ----------
cube("Chassi principal", (0.0, 0, 0.92), (6.5, 1.42, 0.24), steel_dark, 0.12)
cube("Piso inferior da cabine", (-1.0, 0, 1.12), (3.0, 1.75, 0.22), blue_dark, 0.08)
cube("Tanque de combustivel", (0.65, 0, 0.72), (1.0, 0.78, 0.42), steel_dark, 0.12)
cube("Eixo dianteiro", (-2.25, 0, 0.72), (0.18, 2.05, 0.18), steel_dark, 0.06)
cube("Eixo traseiro", (2.15, 0, 0.72), (0.2, 2.05, 0.2), steel_dark, 0.06)

# ---------- Rodas: pneus robustos e aros ----------
def make_wheel(x, y, z=0.82):
    # Cilindros com eixo Y
    rot = (math.pi/2, 0, 0)
    cyl("Pneu largo", (x,y,z), 0.69, 0.40, rubber, rot, 64, 0.045)
    # Banda lateral e aro
    for side in (-1, 1):
        yy = y + side*0.205
        cyl("Parede lateral do pneu", (x,yy,z), 0.565, 0.018, rubber_side, rot, 64, 0.01)
        cyl("Aro metalico", (x,yy+side*0.014,z), 0.405, 0.045, chrome, rot, 48, 0.018)
        cyl("Miolo do aro", (x,yy+side*0.041,z), 0.19, 0.035, steel_dark, rot, 40, 0.012)
        cyl("Tampa central", (x,yy+side*0.063,z), 0.105, 0.025, steel_light, rot, 32, 0.01)
        # furos e parafusos no aro
        for i in range(8):
            ang = i*math.tau/8
            hx = x + math.cos(ang)*0.29
            hz = z + math.sin(ang)*0.29
            cyl("Parafuso do aro", (hx, yy+side*0.045, hz), 0.027, 0.022,
                steel_dark, rot, 16, 0.006)
    # Aro externo de borracha para definir melhor o perfil do pneu.
    for side in (-1, 1):
        torus("Contorno lateral do pneu", (x, y + side*0.212, z), 0.49, 0.025,
              rubber, rot)
    # Sulcos simples na banda de rodagem
    for i in range(16):
        ang = i*math.tau/16
        xx = x + math.cos(ang)*0.675
        zz = z + math.sin(ang)*0.675
        beam("Sulco do pneu", (xx,y-0.205,zz), (xx,y+0.205,zz), 0.018, rubber_side, 8)

for xx in (-2.35, 2.25):
    for yy in (-1.03, 1.03):
        make_wheel(xx, yy)

# ---------- Cabine e capota ----------
# Capota longa e arredondada
cube("Capota azul", (-2.45, 0, 1.93), (2.35, 1.92, 0.72), blue, 0.40)
cube("Frente superior da capota", (-3.47, 0, 1.88), (0.30, 1.82, 0.54), blue, 0.20)
# Para-lamas sobre as rodas dianteiras
for sy in (-1,1):
    curved_arch("Paralama dianteiro curvo", -2.35, sy*1.15, 0.82, 0.735, blue)

# Cabine: laterais, teto e painel traseiro
cube("Cabine inferior", (-0.62, 0, 1.83), (1.85, 1.88, 1.05), blue, 0.29)
cube("Teto da cabine", (-0.62, 0, 2.82), (2.0, 1.98, 0.22), blue, 0.18)
# Colunas do para-brisa e traseiras
for sy in (-1,1):
    beam("Coluna dianteira da cabine", (-1.50, sy*0.91, 2.08), (-1.30, sy*0.91, 2.77), 0.072, blue)
    beam("Coluna traseira da cabine", (0.24, sy*0.91, 2.06), (0.24, sy*0.91, 2.77), 0.075, blue)
# Para-brisa frontal escuro (frente em -X)
windshield = cube("Para-brisa dianteiro", (-1.42, 0, 2.42), (0.055, 1.63, 0.61), glass, 0.07)
windshield.rotation_euler[1] = math.radians(11)
# Janela traseira
cube("Vidro traseiro", (0.315, 0, 2.42), (0.035, 1.48, 0.52), glass, 0.045)
# Vidros laterais, portas e frisos
for sy in (-1,1):
    cube("Vidro lateral", (-0.61, sy*0.955, 2.43), (1.28, 0.035, 0.55), glass, 0.055)
    cube("Reflexo no vidro lateral", (-0.78, sy*0.98, 2.58), (0.62, 0.012, 0.035), glass_glint, 0.012)
    cube("Porta da cabine", (-0.58, sy*0.96, 1.63), (1.36, 0.055, 0.68), blue, 0.08)
    cube("Friso inferior da porta", (-0.55, sy*1.005, 1.29), (1.22, 0.025, 0.040), blue_light, 0.018)
    cube("Macaneta", (-0.08, sy*1.015, 1.87), (0.20, 0.035, 0.045), chrome, 0.020)
    # Retrovisor e haste
    beam("Haste do retrovisor", (-1.30, sy*0.98, 2.12), (-1.38, sy*1.15, 2.25), 0.022, steel_dark)
    cube("Retrovisor cromado", (-1.39, sy*1.18, 2.27), (0.14, 0.09, 0.18), chrome, 0.055)
    cube("Espelho escuro", (-1.39, sy*1.231, 2.27), (0.105, 0.012, 0.135), glass, 0.025)
    # Puxador e emblema
    text_obj("C10", (-0.45, sy*1.012, 1.62), 0.20, white)

# Banco e interior visiveis atraves dos vidros
cube("Painel interno", (-1.16, 0, 1.93), (0.22, 1.55, 0.28), seat_mat, 0.06)
for sy in (-0.48,0.48):
    cube("Banco", (-0.15, sy, 1.83), (0.48, 0.48, 0.62), seat_mat, 0.12)
    cube("Encosto do banco", (0.05, sy, 2.12), (0.22, 0.48, 0.56), seat_mat, 0.10)
# Volante estilizado
torus("Volante", (-1.05, -0.42, 2.02), 0.19, 0.025, black, (0, math.pi/2, 0))
beam("Coluna do volante", (-1.05,-0.42,1.89), (-1.05,-0.42,2.02), 0.025, steel_dark)

# ---------- Frente: grade, farois e para-choque ----------
cube("Painel frontal da grade", (-3.88, 0, 1.62), (0.16, 1.62, 0.48), black, 0.08)
cube("Moldura cromada da grade", (-3.98, 0, 1.62), (0.07, 1.72, 0.56), chrome, 0.11)
cube("Miolo preto da grade", (-4.025, 0, 1.62), (0.035, 1.52, 0.37), black, 0.045)
# Barras horizontais
for z in (1.50,1.62,1.74):
    cube("Barra horizontal da grade", (-4.05, 0, z), (0.025, 1.45, 0.035), steel_light, 0.012)
# Emblema Chevrolet simplificado em cruz
cube("Emblema vermelho horizontal", (-4.085, 0, 1.63), (0.045, 0.42, 0.14), red, 0.025)
cube("Emblema vermelho vertical", (-4.087, 0, 1.63), (0.05, 0.16, 0.29), red, 0.025)
cube("Contorno do emblema", (-4.11, 0, 1.63), (0.018, 0.48, 0.19), steel_light, 0.02)
cube("Emblema frontal final", (-4.13, 0, 1.63), (0.025, 0.40, 0.13), red, 0.02)
# Faróis redondos nos cantos
for sy in (-1,1):
    cyl("Aro do farol", (-3.99, sy*0.77, 1.62), 0.225, 0.10, chrome, (0,math.pi/2,0), 48, 0.035)
    cyl("Lente do farol", (-4.055, sy*0.77, 1.62), 0.170, 0.035, lamp, (0,math.pi/2,0), 48, 0.025)
    # seta retangular acima/lateral
    cube("Pisca dianteiro", (-3.92, sy*0.83, 2.02), (0.13,0.26,0.13), amber, 0.035)
# Para-choque cromado
cube("Para-choque dianteiro", (-4.04, 0, 1.15), (0.24, 2.15, 0.22), chrome, 0.12)
cube("Faixa escura do para-choque", (-4.17, 0, 1.08), (0.035, 1.65, 0.055), steel_dark, 0.018)
for sy in (-0.78,0.78):
    cyl("Parafuso do para-choque", (-4.18, sy, 1.16), 0.035, 0.025, steel_dark, (0,math.pi/2,0), 16, 0.006)

# Limpadores de para-brisa
for sy in (-0.42,0.42):
    beam("Limpador do para-brisa", (-1.57, sy-0.22, 2.13), (-1.57, sy+0.22, 2.18), 0.018, black, 10)

# ---------- Cacamba fixa, baixa e nivelada ----------
# A caçamba permanece horizontal; sem mecanismo de basculamento.
bed_x = 2.20
bed_len = 3.15
bed_floor_z = 1.55
cube("Piso da cacamba", (bed_x,0,bed_floor_z), (bed_len,1.88,0.16), steel_dark, 0.06)
# Interior do assoalho com chapas longitudinais
for yy in (-0.62,-0.31,0,0.31,0.62):
    cube("Ripa interna do piso", (bed_x,yy,bed_floor_z+0.09), (2.85,0.035,0.025), steel, 0.01)
# Laterais altas da caçamba, com paineis e reforcos
for sy in (-1,1):
    y = sy*0.96
    cube("Lateral externa da cacamba", (bed_x,y,2.05), (bed_len,0.13,0.92), steel, 0.14)
    cube("Borda superior arredondada", (bed_x,y,2.53), (bed_len+0.12,0.19,0.13), steel_light, 0.075)
    # paineis verticais externos
    for xx in (0.82,1.55,2.28,3.01,3.58):
        cube("Reforco vertical lateral", (xx,y+sy*0.075,2.04), (0.12,0.045,0.78), steel_light, 0.025)
    # faixa inferior
    cube("Friso inferior lateral", (bed_x,y+sy*0.078,1.62), (3.0,0.035,0.07), steel_dark, 0.025)
    # refletores vermelhos e brancos
    for xx in (0.98,1.78,2.58,3.38):
        cube("Refletivo lateral branco", (xx,y+sy*0.105,1.78), (0.42,0.025,0.13), white, 0.018)
        cube("Refletivo lateral vermelho", (xx+0.11,y+sy*0.122,1.78), (0.19,0.018,0.10), red, 0.012)

# Cabeceira da caçamba, junto a cabine
cube("Painel dianteiro da cacamba", (0.62,0,2.04), (0.15,1.88,0.92), steel, 0.08)
for sy in (-1,1):
    cube("Canto reforcado dianteiro", (0.62,sy*0.91,2.05), (0.18,0.13,0.86), steel_light, 0.035)

# Tampa traseira vertical fechada
cube("Tampa traseira da cacamba", (3.79,0,2.04), (0.15,1.90,0.92), steel, 0.12)
for yy in (-0.62,0,0.62):
    cube("Reforco da tampa traseira", (3.88,yy,2.04), (0.045,0.13,0.78), steel_light, 0.025)
cube("Borda superior tampa traseira", (3.82,0,2.53), (0.22,2.02,0.13), steel_light, 0.055)
# Travas da tampa
for sy in (-1,1):
    cube("Trava da tampa", (3.90,sy*0.78,1.61), (0.06,0.10,0.20), steel_dark, 0.02)

# ---------- Para-lamas traseiros e detalhes inferiores ----------
for sy in (-1,1):
    curved_arch("Paralama traseiro curvo", 2.25, sy*1.15, 0.82, 0.735, steel_light)
# Escapamento
cyl("Ponteira do escapamento", (1.02,-0.88,0.58), 0.09, 0.48, steel_light, (math.pi/2,0,0), 32, 0.02)
# Lanternas traseiras
for sy in (-1,1):
    cube("Lanterna traseira", (3.88,sy*0.78,1.28), (0.13,0.27,0.34), black, 0.045)
    cube("Luz vermelha traseira", (3.96,sy*0.78,1.35), (0.045,0.21,0.13), red, 0.025)
    cube("Luz de seta traseira", (3.96,sy*0.78,1.19), (0.045,0.21,0.10), amber, 0.02)
# Para-choque traseiro e faixa refletiva
cube("Para-choque traseiro", (4.00,0,1.02), (0.22,2.05,0.20), steel_dark, 0.06)
cube("Faixa refletiva traseira", (4.125,0,0.99), (0.025,1.35,0.10), red, 0.015)
for i in range(9):
    yy = -0.62 + i*0.155
    stripe = cube("Listra branca do para-choque", (4.145,yy,0.99), (0.018,0.075,0.10), white, 0.008)
    stripe.rotation_euler[0] = math.radians(25 if i%2==0 else -25)

# Tampa de combustivel
cyl("Tampa do tanque discreta", (0.02,-0.995,1.52), 0.055, 0.012, steel_dark, (math.pi/2,0,0), 32, 0.004)

# ---------- Detalhes de acabamento ----------
# Linha cromada na lateral da cabine
for sy in (-1,1):
    cube("Friso cromado da cabine", (-0.62,sy*1.005,1.34), (1.40,0.025,0.035), chrome, 0.012)
    # Pequeno emblema na lateral
    cube("Emblema lateral", (-1.15,sy*1.012,1.72), (0.25,0.025,0.10), steel_light, 0.02)

# Placas dianteira e traseira
cube("Placa dianteira", (-4.19,0,0.99), (0.025,0.48,0.12), white, 0.018)
cube("Placa traseira", (4.14,0,0.86), (0.025,0.42,0.10), white, 0.015)

# ---------- Ajuste de largura do veiculo ----------
# Alarga a carroceria no eixo lateral sem aumentar o comprimento,
# sem mudar a posicao das rodas no sentido longitudinal e sem alterar a camera.
# Todos os objetos do caminhão sao agrupados em um pai central.
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
truck_width_root = bpy.context.object
truck_width_root.name = "Controle - largura do caminhão"
for obj in list(bpy.context.scene.objects):
    if obj == truck_width_root or obj.type not in {'MESH', 'FONT', 'CURVE'}:
        continue
    original_world = obj.matrix_world.copy()
    obj.parent = truck_width_root
    obj.matrix_parent_inverse = truck_width_root.matrix_world.inverted()
    obj.matrix_world = original_world
truck_width_root.scale.y = 1.24

# ---------- Iluminacao e camera de apresentacao ----------
world = scene.world
world.color = (0.055,0.055,0.055)
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.025,0.03,0.045,1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.35

def area_light(name, loc, power, size, target):
    bpy.ops.object.light_add(type='AREA', location=loc)
    l = bpy.context.object
    l.name = name
    l.data.energy = power
    l.data.shape = 'DISK'
    l.data.size = size
    l.rotation_euler = (Vector(target)-l.location).to_track_quat('-Z','Y').to_euler()
    return l

area_light("Luz principal", (-5,-7,8), 1700, 6, (0,0,1.4))
area_light("Luz de preenchimento", (2,5,6), 1300, 5, (0,0,1.5))
area_light("Luz traseira", (5,-1,4), 900, 4, (1,0,1.5))

# Enquadramento preservado: nao alterar tamanho aparente do modelo.
bpy.ops.object.camera_add(location=(-7.4,-9.2,5.2))
cam = bpy.context.object
cam.name = "Camera - vista tres quartos"
target = Vector((0.0,0.0,1.35))
cam.rotation_euler = (target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens = 58  # manter o mesmo tamanho na visualizacao
scene.camera = cam

# Selecionar o veiculo (mantem a camera e as luzes fora da selecao)
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH' or obj.type == 'FONT':
        obj.select_set(True)

# Enquadramento e qualidade de exibicao
scene.render.image_settings.file_format = 'PNG'
scene.render.film_transparent = False
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'AgX'
scene.render.engine = 'BLENDER_EEVEE_NEXT'

print("C10 revisada: capô e cabine suavizados, para-lamas proporcionais, grade refinada e caçamba nivelada. Câmera e escala preservadas.")
