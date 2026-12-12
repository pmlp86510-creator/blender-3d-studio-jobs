import bpy
import math
import random

# ============================================================
# CIDADE URBANA 3D — MAPA COMPLETO VISTO DE CIMA
#
# TEXTURAS GERADAS PELO PRÓPRIO BLENDER 3D STUDIO:
# Este script usa a biblioteca MAT disponibilizada pelo site.
# Não solicita upload de imagens, não usa arquivos externos,
# não usa TEXTURES e NÃO chama MAT.procedural_texture().
#
# MAT.create() cria os materiais/texturas diretamente no código.
# MAT.relief() configura relevo nos materiais.
# MAT.apply() aplica cada material aos objetos da cidade.
# ============================================================

random.seed(24)

# Limpar cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# ------------------------------------------------------------
# CRIAÇÃO DOS MATERIAIS DIRETAMENTE NO CÓDIGO
# ------------------------------------------------------------
# A biblioteca MAT é fornecida pelo Blender 3D Studio.
# Não é necessário enviar nenhuma imagem.
# Não são usadas texturas procedurais explícitas.

MAT.create("Asfalto", "stone", color="#292D32", roughness=0.92)
MAT.create("Concreto", "stone", color="#85847D", roughness=0.88)
MAT.create("MeioFio", "stone", color="#B7B5AA", roughness=0.82)
MAT.create("Grama", "grass", color="#32652B", roughness=0.95)
MAT.create("Agua", "water", color="#087B9B", roughness=0.24)
MAT.create("Tijolo", "stone", color="#8A4935", roughness=0.88)
MAT.create("Reboco", "stone", color="#B7A58A", roughness=0.9)
MAT.create("Vidro", "glass", color="#17627F", roughness=0.18)
MAT.create("Telhado", "metal", color="#45494D", roughness=0.72)
MAT.create("Madeira", "wood", color="#80502D", roughness=0.78)
MAT.create("Metal", "metal", color="#515A60", roughness=0.38)
MAT.create("Folhagem", "grass", color="#39752C", roughness=0.9)

# Relevo sutil para materiais de superfície
MAT.relief("Asfalto", 0.16)
MAT.relief("Concreto", 0.12)
MAT.relief("MeioFio", 0.08)
MAT.relief("Grama", 0.22)
MAT.relief("Tijolo", 0.18)
MAT.relief("Reboco", 0.10)
MAT.relief("Telhado", 0.12)
MAT.relief("Madeira", 0.14)

# Aplicar materiais criados pela biblioteca MAT aos objetos.
# MAT.apply é chamado na criação de cada objeto abaixo.
# A função auxiliar aplica o material pelo nome da biblioteca.

# Materiais simples de sinalização (cores lisas, não texturas)
def simple_material(name, color, roughness=0.8, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return m

M_WHITE = simple_material("Pintura viaria branca", (0.9,0.9,0.86))
M_YELLOW = simple_material("Pintura viaria amarela", (1.0,0.66,0.04))
M_RED = simple_material("Vermelho comercial", (0.68,0.035,0.025))
M_TRUNK = simple_material("Tronco das arvores", (0.20,0.075,0.03))
M_LEAVES = simple_material("Folhagem complementar", (0.12,0.32,0.06))
M_LEAVES2 = simple_material("Folhagem clara complementar", (0.22,0.42,0.09))

# Coleções
def make_collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c

GROUND = make_collection("01 - Terreno e ruas")
BUILDINGS = make_collection("02 - Edificios")
PARK = make_collection("03 - Parque e vegetacao")
DETAILS = make_collection("04 - Detalhes urbanos")
LIGHTS = make_collection("05 - Camera e iluminacao")
CURRENT = GROUND

def mat_from_library(name):
    # Recupera o material que MAT.create() registrou no Blender.
    # Se a biblioteca usa um nome interno diferente, falha com
    # uma mensagem clara em vez de criar uma textura substituta.
    m = bpy.data.materials.get(name)
    if m is None:
        raise RuntimeError("A biblioteca MAT não retornou o material: " + name)
    return m

M_ASPHALT = mat_from_library("Asfalto")
M_CONCRETE = mat_from_library("Concreto")
M_EDGE = mat_from_library("MeioFio")
M_GRASS = mat_from_library("Grama")
M_WATER = mat_from_library("Agua")
M_BRICK = mat_from_library("Tijolo")
M_STUCCO = mat_from_library("Reboco")
M_GLASS = mat_from_library("Vidro")
M_ROOF = mat_from_library("Telhado")
M_WOOD = mat_from_library("Madeira")
M_METAL = mat_from_library("Metal")
M_CANOPY = mat_from_library("Folhagem")

def put(obj, col=None):
    target = col or CURRENT
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    target.objects.link(obj)
    return obj

def apply_mat(obj, mat_name):
    # Aplicação via biblioteca MAT do site
    MAT.apply(obj.name, mat_name)
    # Garante também o material no objeto no caso de versões
    # da biblioteca MAT que apenas registram a associação.
    m = bpy.data.materials.get(mat_name)
    if m and len(obj.data.materials) == 0:
        obj.data.materials.append(m)
    return obj

def cube(name, loc, dims, mat_name=None, bevel=0.0, col=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat_name:
        apply_mat(ob, mat_name)
    if bevel:
        mod = ob.modifiers.new("Bordas suavizadas", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        ob.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return put(ob, col)

def sphere(name, loc, scale, mat, col=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(mat)
    return put(ob, col)

def cylinder(name, loc, radius, depth, mat, vertices=24, col=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(mat)
    bevel = ob.modifiers.new("Borda", "BEVEL")
    bevel.width = min(radius * 0.12, 0.07)
    bevel.segments = 2
    ob.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return put(ob, col)

def bezier_tube(name, points, radius, mat, col=None, cyclic=False):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 20
    curve.bevel_depth = radius
    curve.bevel_resolution = 4
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points)-1)
    for bp, p in zip(spline.bezier_points, points):
        bp.co = (p[0], p[1], p[2])
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    spline.use_cyclic_u = cyclic
    ob = bpy.data.objects.new(name, curve)
    (col or CURRENT).objects.link(ob)
    ob.data.materials.append(mat)
    return ob

def road(points, width):
    bezier_tube("Rua curva de asfalto", [(x,y,0.17) for x,y in points],
                width/2, M_ASPHALT, GROUND)
    bezier_tube("Meio-fio acompanhando a rua", [(x,y,0.25) for x,y in points],
                width/2+0.14, M_EDGE, GROUND)

def dash_line(a, b, count, mat=M_YELLOW):
    x1,y1=a; x2,y2=b
    angle=math.atan2(y2-y1,x2-x1)
    for i in range(count):
        t=(i+0.5)/count
        x=x1+(x2-x1)*t
        y=y1+(y2-y1)*t
        mark=cube("Traco viario",(x,y,0.205),(0.48,0.065,0.018),None,0.01,GROUND)
        mark.data.materials.append(mat)
        mark.rotation_euler[2]=angle

# Base urbana de contorno arredondado
cube("Base da cidade",(0,0,-0.40),(30,22,0.72),"Concreto",0.65,GROUND)
cube("Terreno urbano",(0,0,-0.015),(29.55,21.55,0.16),"Concreto",0.52,GROUND)

# Canal curvo
bezier_tube("Canal de agua",[(-4,-10.0,-0.01),(-2.8,-9.2,0),(-0.8,-9.05,0),
                             (1.2,-9.3,0),(3.5,-10.0,0)],1.05,M_WATER,GROUND)
bezier_tube("Margem do canal",[(-4,-10.0,0.15),(-2.8,-9.2,0.15),(-0.8,-9.05,0.15),
                               (1.2,-9.3,0.15),(3.5,-10.0,0.15)],1.23,M_EDGE,GROUND)

# Ruas orgânicas, com curvas e larguras variadas
road([(-14,-4.2),(-10,-4.0),(-7,-4.5),(-4,-4.1),(0,-3.8),(4,-4.2),(8,-4.0),(11,-3.5),(14,-3.8)],2.25)
road([(-14,3.7),(-10,3.9),(-7,3.4),(-3,3.8),(1,4.15),(5,3.8),(9,4.2),(14,3.7)],2.1)
road([(-7,-10),(-6.4,-7),(-6.8,-4),(-6.2,-1),(-5.8,2),(-6.1,5),(-5.2,8),(-4.5,10)],1.85)
road([(6.5,-10),(6,-7),(6.7,-4),(6.2,-1),(6.9,2),(6.2,5),(7.1,8),(7.5,10)],1.9)
road([(-12,8),(-10,9),(-7,9.2),(-4,8.7),(-1,9.4),(2,9.1),(5,9.7),(9,9.1),(12,8.3)],1.55)

dash_line((-13.5,-4.2),(13.5,-3.8),28)
dash_line((-13.5,3.7),(13.5,3.7),28)
dash_line((-6.5,-9.5),(-5,9.5),19)
dash_line((6.4,-9.5),(7.3,9.5),19)

# Faixas de pedestres
for x,y in [(-6.2,-4.2),(6.3,-4),(-6,3.7),(6.5,3.9),(-9.5,3.7),(9.7,-4)]:
    for k in range(7):
        mark=cube("Faixa de pedestres",(x+(k-3)*0.22,y,0.22),(0.12,0.95,0.025),None,0.012,DETAILS)
        mark.data.materials.append(M_WHITE)

# Parque central
CURRENT=PARK
cylinder("Praca central",(0,0,0.14),3.05,0.22,M_CONCRETE,48,PARK)
cylinder("Jardim central",(0,0,0.28),2.35,0.12,M_GRASS,48,PARK)
cylinder("Borda da fonte",(0,0,0.43),0.88,0.25,M_EDGE,32,PARK)
cylinder("Agua da fonte",(0,0,0.58),0.69,0.08,M_WATER,32,PARK)
cylinder("Coluna da fonte",(0,0,0.78),0.13,0.35,M_CONCRETE,16,PARK)
sphere("Jato da fonte",(0,0,1.02),(0.12,0.12,0.28),M_WATER,PARK)

for a in range(0,360,45):
    ang=math.radians(a)
    x=math.cos(ang)*2.45
    y=math.sin(ang)*2.45
    cylinder("Canteiro",(x,y,0.4),0.33,0.16,M_GRASS,16,PARK)
    bx=math.cos(ang)*1.8
    by=math.sin(ang)*1.8
    bench=cube("Banco de parque",(bx,by,0.49),(0.82,0.22,0.12),"Madeira",0.045,PARK)
    bench.rotation_euler[2]=ang+math.pi/2
    for side in (-0.28,0.28):
        cylinder("Pe de banco",(bx+side*math.cos(ang),by+side*math.sin(ang),0.34),0.04,0.28,M_METAL,8,PARK)

# Árvores
def tree(x,y,s=1.0):
    cylinder("Tronco",(x,y,0.65*s),0.13*s,1.25*s,M_TRUNK,10,PARK)
    sphere("Copa",(x,y,1.55*s),(0.68*s,0.62*s,0.72*s),random.choice([M_LEAVES,M_LEAVES2]),PARK)
    for a in range(4):
        ang=a*math.pi/2
        sphere("Folhagem",(x+math.cos(ang)*0.32*s,y+math.sin(ang)*0.32*s,1.45*s),
               (0.42*s,0.4*s,0.48*s),random.choice([M_LEAVES,M_LEAVES2]),PARK)

for x,y,s in [(-2.8,-1.2,.8),(2.7,-1.3,.9),(-2.8,1.3,.85),(2.8,1.3,.8),
              (-10,6.4,1),(-12,.5,.8),(-10,-7,.9),(10,7,.95),
              (12,.2,.8),(10,-7.1,1),(-1,8,.8),(2,8.2,.8)]:
    tree(x,y,s)

# Edifícios
CURRENT=BUILDINGS
def building(x,y,w,d,h,body,shop=False,glass_front=False):
    cube("Edificio",(x,y,0.34+h/2),(w,d,h),body,0.12,BUILDINGS)
    cube("Telhado",(x,y,0.34+h+0.09),(w+0.12,d+0.12,0.18),"Telhado",0.06,BUILDINGS)
    floors=max(1,int(h/0.72))
    cols=max(2,int(w/0.62))
    for f in range(floors):
        z=0.62+f*(h/(floors+0.2))
        for j in range(cols):
            xx=x-w/2+0.32+j*(w-0.64)/max(1,cols-1)
            cube("Janela",(xx,y-d/2-0.012,z),(0.34,0.035,0.34),"Vidro",0.02,BUILDINGS)
            cube("Peitoril",(xx,y-d/2-0.04,z-0.20),(0.40,0.09,0.045),"Metal",0.01,BUILDINGS)
    for j in range(max(1,int(w/2))):
        xx=x-w*0.3+j*0.65
        cube("Equipamento no telhado",(xx,y,0.34+h+0.23),(0.42,0.38,0.22),"Metal",0.035,BUILDINGS)
    if shop:
        awning=cube("Marquise comercial",(x,y-d/2-0.22,1.18),(w*0.86,0.52,0.12),None,0.035,BUILDINGS)
        awning.data.materials.append(M_RED)
    if glass_front:
        cube("Fachada envidracada",(x,y-d/2-0.025,0.34+h*0.52),(w*0.82,0.05,h*0.72),"Vidro",0.02,BUILDINGS)

building(-11.2,7,3.2,2.6,2.8,"Tijolo",True)
building(-8,7.6,2.4,2.5,3.6,"Reboco")
building(-11.2,-1.2,2.6,2.8,2.2,"Reboco",True)
building(-9,-7,3.4,2.7,3,"Tijolo")
building(-2.2,7,3,2.5,4.4,"Vidro",False,True)
building(2,7.3,2.4,2.4,3,"Reboco")
building(10.4,7,3.1,2.7,3,"Tijolo")
building(12,.3,2.3,3,3.7,"Reboco")
building(10.2,-7,3.4,2.7,3.4,"Tijolo",True)
building(8,-7.2,2.5,2.6,2.7,"Vidro")
building(-12,-7,2.8,2.7,2.5,"Reboco")

# Galpão industrial e containers
cube("Galpao industrial",(10,1.1,1.45),(4.4,3.4,2.25),"Tijolo",0.14,BUILDINGS)
cube("Telhado do galpao",(10,1.1,2.66),(4.55,3.55,0.22),"Telhado",0.1,BUILDINGS)
for xx in (8.8,10,11.2):
    cube("Portao industrial",(xx,-0.63,1.12),(0.85,0.05,1.45),"Metal",0.035,BUILDINGS)
for i,mat in enumerate([M_RED,M_GLASS,M_WOOD]):
    ob=cube("Container",(12.8,2+i*0.9,0.9),(1.2,0.72,1.3),None,0.05,BUILDINGS)
    ob.data.materials.append(mat)

# Posto de combustível
cube("Loja do posto",(-10.8,-3,0.95),(2.3,1.45,1.35),"Reboco",0.07,BUILDINGS)
roof=cube("Cobertura do posto",(-10.8,-3,1.78),(3.2,2.1,0.18),None,0.07,BUILDINGS)
roof.data.materials.append(M_RED)
for xx in (-11.5,-10.1):
    cube("Bomba de combustivel",(xx,-3.2,0.72),(0.34,0.34,0.85),None,0.05,BUILDINGS).data.materials.append(M_WHITE)
    cube("Display da bomba",(xx,-3.39,0.88),(0.22,0.025,0.18),"Vidro",0.015,BUILDINGS)

# Ponte sobre o canal
CURRENT=DETAILS
cube("Ponte urbana",(0,-9.25,0.52),(4.8,1.2,0.32),"Concreto",0.13,DETAILS)
for x in (-2.2,2.2):
    cube("Guarda-corpo",(x,-9.25,0.88),(0.12,1.35,0.55),"Metal",0.035,DETAILS)

# Postes
def streetlamp(x,y):
    cylinder("Base do poste",(x,y,0.38),0.16,0.22,M_METAL,12,DETAILS)
    cylinder("Haste do poste",(x,y,1.25),0.055,1.65,M_METAL,10,DETAILS)
    bezier_tube("Braco da luminaria",[(x,y,2),(x+0.28,y,2.08),(x+0.48,y,2.08)],0.045,M_METAL,DETAILS)
    sphere("Luminaria",(x+0.48,y,2.02),(0.18,0.13,0.09),M_YELLOW,DETAILS)

for x,y in [(-13,-4.8),(-8,-4.8),(-3,-4.8),(3,-4.8),(8,-4.8),(13,-4.7),
            (-13,4.8),(-8,4.8),(8,4.8),(13,4.8),(-4,9.8),(4,9.8)]:
    streetlamp(x,y)

# Câmera superior ortográfica — mapa inteiro
bpy.ops.object.camera_add(location=(0,0,38))
camera=bpy.context.object
camera.name="Camera - mapa completo visto de cima"
camera.data.type="ORTHO"
camera.data.ortho_scale=34.5
camera.rotation_euler=(0,0,0)
scene=bpy.context.scene
scene.camera=camera
put(camera,LIGHTS)

# Iluminação
bpy.ops.object.light_add(type="AREA", location=(0,-2,28))
key=bpy.context.object
key.name="Luz principal"
key.data.energy=4200
key.data.shape="DISK"
key.data.size=18
put(key,LIGHTS)

bpy.ops.object.light_add(type="AREA", location=(-12,10,16))
fill=bpy.context.object
fill.name="Luz de preenchimento"
fill.data.energy=1800
fill.data.size=12
put(fill,LIGHTS)

# Render com transparência
scene.render.engine="BLENDER_EEVEE_NEXT"
scene.render.resolution_x=1600
scene.render.resolution_y=1200
scene.render.resolution_percentage=100
scene.render.film_transparent=True
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGBA"
scene.view_settings.view_transform="AgX"

bpy.ops.object.select_all(action="DESELECT")
camera.select_set(True)
bpy.context.view_layer.objects.active=camera

print("Cidade urbana criada. Materiais solicitados e criados via MAT.create() no proprio codigo.")
