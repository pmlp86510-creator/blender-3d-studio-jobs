import bpy
import math
import mathutils
from mathutils import Vector

# ============================================================
# AUTOMÓVEL ESPORTIVO BRANCO - BLENDER 4.2
# Modelo estático: sem animação e sem exportação automática.
# Frente do carro voltada para -X.
# ============================================================

# Limpeza
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1400
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

# ------------------------------------------------------------
# Materiais
# ------------------------------------------------------------

def make_mat(name, color, metallic=0.0, roughness=0.3):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = roughness
    return m

paint = make_mat("Branco perolizado", (0.91, 0.93, 0.96), 0.38, 0.22)
paint_shadow = make_mat("Branco das peças inferiores", (0.72, 0.77, 0.83), 0.28, 0.27)
glass = make_mat("Vidro fumê", (0.012, 0.035, 0.052), 0.32, 0.13)
rubber = make_mat("Borracha", (0.008, 0.010, 0.013), 0.0, 0.8)
black = make_mat("Preto piano", (0.012, 0.016, 0.022), 0.22, 0.2)
dark = make_mat("Grade grafite", (0.035, 0.045, 0.055), 0.65, 0.25)
chrome = make_mat("Alumínio escovado", (0.55, 0.62, 0.70), 0.85, 0.2)
rim_dark = make_mat("Interior das rodas", (0.025, 0.032, 0.042), 0.45, 0.28)
red = make_mat("Lanternas rubi", (0.55, 0.008, 0.018), 0.22, 0.18)
white_led = make_mat("LED branco", (0.92, 0.98, 1.0), 0.15, 0.16)
amber = make_mat("Indicador âmbar", (1.0, 0.25, 0.015), 0.12, 0.2)

# ------------------------------------------------------------
# Coleção para manter a cena organizada
# ------------------------------------------------------------

def new_collection(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

body_col = new_collection("01 - Carroceria")
glass_col = new_collection("02 - Vidros e cabine")
wheel_col = new_collection("03 - Rodas")
detail_col = new_collection("04 - Detalhes")
stage_col = new_collection("05 - Estúdio")

def move_to(obj, collection):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)
    return obj

# ------------------------------------------------------------
# Ferramentas para malhas suaves
# ------------------------------------------------------------

def mesh_object(name, verts, faces, mat, collection, smooth=True):
    mesh = bpy.data.meshes.new(name + " Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True
    return obj

def bevel_box(name, loc, dims, mat, bevel, collection, rotation=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    move_to(obj, collection)
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Filetes suaves", "BEVEL")
        mod.width = bevel
        mod.segments = 5
        obj.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return obj

def uvball(name, loc, scale, mat, collection):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    move_to(obj, collection)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj

def cylinder(name, loc, radius, depth, mat, collection, rotation=(0,0,0), vertices=64, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    move_to(obj, collection)
    obj.data.materials.append(mat)
    if bevel:
        b = obj.modifiers.new("Borda usinada", "BEVEL")
        b.width = bevel
        b.segments = 3
        obj.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return obj

def torus(name, loc, major, minor, mat, collection, rotation=(0,0,0), major_seg=72, minor_seg=16):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=major_seg, minor_segments=minor_seg,
        location=loc, major_radius=major, minor_radius=minor, rotation=rotation
    )
    obj = bpy.context.object
    obj.name = name
    move_to(obj, collection)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj

# ------------------------------------------------------------
# Carroceria principal: seção transversal variável ao longo do X.
# A malha cria capô, laterais e traseira como uma superfície contínua.
# ------------------------------------------------------------

# x, meia largura, z inferior, z superior, arredondamento vertical
stations = [
    (-2.32, 0.72, 0.83, 1.16, 0.48),
    (-2.18, 0.91, 0.72, 1.34, 0.55),
    (-1.85, 0.98, 0.68, 1.48, 0.58),
    (-1.35, 1.00, 0.67, 1.52, 0.60),
    (-0.75, 0.99, 0.67, 1.48, 0.60),
    ( 0.00, 1.00, 0.67, 1.43, 0.60),
    ( 0.75, 1.00, 0.68, 1.47, 0.60),
    ( 1.35, 0.98, 0.70, 1.48, 0.58),
    ( 1.90, 0.94, 0.73, 1.38, 0.55),
    ( 2.20, 0.84, 0.80, 1.22, 0.50),
    ( 2.30, 0.68, 0.86, 1.12, 0.45),
]

verts = []
faces = []
ring_count = 24
for x, width, zbottom, ztop, roundness in stations:
    center_z = (zbottom + ztop) * 0.5
    rz = (ztop - zbottom) * 0.5
    for j in range(ring_count):
        a = 2 * math.pi * j / ring_count
        # Superelipse leve para laterais cheias e teto do capô suavizado
        c = math.cos(a)
        s = math.sin(a)
        y = width * math.copysign(abs(c) ** 0.78, c)
        z = center_z + rz * math.copysign(abs(s) ** 0.82, s)
        verts.append((x, y, z))

for i in range(len(stations)-1):
    for j in range(ring_count):
        a = i * ring_count + j
        b = i * ring_count + (j + 1) % ring_count
        c = (i + 1) * ring_count + (j + 1) % ring_count
        d = (i + 1) * ring_count + j
        faces.append((a, b, c, d))
faces.append(tuple(range(ring_count-1, -1, -1)))
faces.append(tuple((len(stations)-1)*ring_count + j for j in range(ring_count)))

body = mesh_object("Carroceria monobloco esculpida", verts, faces, paint, body_col)
sub = body.modifiers.new("Superfície automotiva suave", "SUBSURF")
sub.levels = 2
sub.render_levels = 2

# Assoalho escuro, discreto
bevel_box("Assoalho inferior", (0,0,0.73), (3.95,1.72,0.18), black, 0.07, body_col)

# ------------------------------------------------------------
# Cabine: superfície contínua com para-brisa inclinado e teto baixo
# ------------------------------------------------------------

# Seções longitudinais da cabine: x, meia largura, base z, topo z
cab_stations = [
    (-1.02, 0.78, 1.39, 1.46),
    (-0.77, 0.76, 1.43, 1.94),
    (-0.42, 0.72, 1.44, 2.24),
    ( 0.05, 0.70, 1.44, 2.31),
    ( 0.48, 0.69, 1.44, 2.28),
    ( 0.88, 0.73, 1.42, 1.98),
    ( 1.20, 0.78, 1.39, 1.47),
]

cab_verts = []
cab_faces = []
for x, w, zb, zt in cab_stations:
    # pontos: base esquerda, lateral, topo lateral, topo central, lado oposto
    profile = [
        (-w, zb),
        (-w*0.98, zb + (zt-zb)*0.40),
        (-w*0.78, zt*0.96),
        (0, zt),
        (w*0.78, zt*0.96),
        (w*0.98, zb + (zt-zb)*0.40),
        (w, zb),
    ]
    for y,z in profile:
        cab_verts.append((x,y,z))

nprof = 7
for i in range(len(cab_stations)-1):
    for j in range(nprof-1):
        a = i*nprof+j
        cab_faces.append((a, a+1, a+nprof+1, a+nprof))

cab_faces.append(tuple(range(nprof-1,-1,-1)))
cab_faces.append(tuple((len(cab_stations)-1)*nprof+j for j in range(nprof)))

cabin = mesh_object("Estrutura externa da cabine", cab_verts, cab_faces, paint, glass_col)
solid = cabin.modifiers.new("Espessura da cabine", "SOLIDIFY")
solid.thickness = 0.055
bev = cabin.modifiers.new("Bordas da cabine", "BEVEL")
bev.width = 0.035
bev.segments = 3
cabin.modifiers.new("Suavização da cabine", "SUBSURF").levels = 2

# ------------------------------------------------------------
# Vidros como painéis curvos independentes
# ------------------------------------------------------------

def panel(name, points, mat, collection):
    # pontos em ordem ao redor do contorno
    mesh = bpy.data.meshes.new(name + " Mesh")
    mesh.from_pydata(points, [], [tuple(range(len(points)))])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    sol = obj.modifiers.new("Vidro com espessura", "SOLIDIFY")
    sol.thickness = 0.018
    bev = obj.modifiers.new("Borda do vidro", "BEVEL")
    bev.width = 0.018
    bev.segments = 3
    return obj

# Para-brisa frontal inclinado, frente em -X
panel("Para-brisa panorâmico", [
    (-0.985,-0.69,1.56), (-0.985,0.69,1.56),
    (-0.54,0.63,2.17), (-0.54,-0.63,2.17)
], glass, glass_col)

# Vidro traseiro inclinado
panel("Vidro traseiro panorâmico", [
    (0.91,-0.65,1.56), (0.91,0.65,1.56),
    (0.53,0.62,2.19), (0.53,-0.62,2.19)
], glass, glass_col)

# Janelas laterais, em cada lado
for side in (-1,1):
    y = side * 0.735
    panel("Janela lateral dianteira", [
        (-0.79,y,1.55), (-0.48,side*0.69,2.12),
        (-0.05,side*0.68,2.19), (-0.05,y,1.55)
    ], glass, glass_col)
    panel("Janela lateral traseira", [
        (0.08,y,1.55), (0.08,side*0.68,2.19),
        (0.48,side*0.69,2.13), (0.91,y,1.55)
    ], glass, glass_col)

    # Moldura inferior lateral fina
    bevel_box("Friso inferior das janelas", (0.05, side*0.79, 1.54),
              (1.78,0.035,0.045), chrome, 0.018, detail_col)

# Teto panorâmico de vidro escuro, embutido
panel("Teto panorâmico", [
    (-0.36,-0.58,2.255), (0.43,-0.58,2.265),
    (0.43,0.58,2.265), (-0.36,0.58,2.255)
], black, glass_col)

# ------------------------------------------------------------
# Para-lamas: arcos curvos sobre as rodas
# ------------------------------------------------------------

def arch_mesh(name, xcenter, side, radius=0.59, zcenter=0.70):
    verts=[]
    faces=[]
    steps=36
    for i in range(steps+1):
        a=math.radians(8 + 164*i/steps)
        for r in (radius, radius+0.065):
            x=xcenter + r*math.cos(a)
            z=zcenter + r*math.sin(a)
            y=side*(0.985 + (0.012 if r>radius else 0))
            verts.append((x,y,z))
    for i in range(steps):
        a=i*2
        faces.append((a,a+1,a+3,a+2))
    obj=mesh_object(name,verts,faces,paint,body_col)
    sol=obj.modifiers.new("Espessura do arco", "SOLIDIFY")
    sol.thickness=0.035
    bev=obj.modifiers.new("Borda do arco", "BEVEL")
    bev.width=0.025
    bev.segments=3
    return obj

for xc in (-1.38,1.38):
    for side in (-1,1):
        arch_mesh("Arco integrado do para-lama",xc,side)

# ------------------------------------------------------------
# Rodas com pneus, aros de liga e raios
# ------------------------------------------------------------

for x in (-1.38, 1.38):
    for side in (-1, 1):
        y = side * 0.99
        z = 0.69

        # Pneu por torus, eixo da roda ao longo de Y
        torus("Pneu radial", (x,y,z), 0.405, 0.145, rubber, wheel_col,
              rotation=(math.radians(90),0,0), major_seg=96, minor_seg=24)

        # Flanco externo
        torus("Flanco do pneu", (x, y+side*0.105, z), 0.335, 0.035, rubber, wheel_col,
              rotation=(math.radians(90),0,0), major_seg=80, minor_seg=16)

        # Tambor interno
        cylinder("Tambor da roda", (x,y+side*0.11,z), 0.315, 0.10, rim_dark, wheel_col,
                 rotation=(math.radians(90),0,0), bevel=0.015)

        # Aro externo
        torus("Aro diamantado", (x,y+side*0.17,z), 0.292, 0.035, chrome, wheel_col,
              rotation=(math.radians(90),0,0), major_seg=80, minor_seg=16)

        # Cubo central
        cylinder("Cubo central", (x,y+side*0.19,z), 0.105, 0.09, chrome, wheel_col,
                 rotation=(math.radians(90),0,0), bevel=0.012)
        cylinder("Emblema do cubo", (x,y+side*0.245,z), 0.052, 0.025, paint, wheel_col,
                 rotation=(math.radians(90),0,0), bevel=0.008)

        # 10 raios finos
        for k in range(10):
            a = 2*math.pi*k/10
            px = x + 0.205*math.cos(a)
            pz = z + 0.205*math.sin(a)
            spoke = bevel_box(
                "Raio de liga leve",
                (px, y+side*0.205, pz),
                (0.255,0.035,0.035),
                chrome, 0.014, wheel_col,
                rotation=(0, -a, 0)
            )
        # Parafusos
        for k in range(5):
            a=2*math.pi*k/5
            uvball("Parafuso do aro",
                   (x+0.135*math.cos(a),y+side*0.245,z+0.135*math.sin(a)),
                   (0.018,0.012,0.018),black,wheel_col)

# ------------------------------------------------------------
# Frente: faróis finos, grade tridimensional, entradas de ar
# ------------------------------------------------------------

# Grade central escura com contorno metálico
bevel_box("Moldura da grade frontal", (-2.285,0,1.045), (0.075,0.88,0.30),
          chrome, 0.095, detail_col)
bevel_box("Miolo da grade frontal", (-2.326,0,1.045), (0.035,0.80,0.235),
          dark, 0.075, detail_col)

for z in (0.965,1.015,1.065,1.115):
    bevel_box("Aleta horizontal da grade", (-2.35,0,z), (0.025,0.72,0.012),
              chrome, 0.005, detail_col)

# Faróis em forma alongada e dupla assinatura LED
for side in (-1,1):
    bevel_box("Conjunto óptico dianteiro", (-2.285,side*0.665,1.365),
              (0.075,0.47,0.17), black, 0.065, detail_col)
    bevel_box("Lente cristalina do farol", (-2.33,side*0.665,1.375),
              (0.025,0.39,0.105), white_led, 0.045, detail_col)
    bevel_box("Indicador âmbar dianteiro", (-2.34,side*0.87,1.34),
              (0.025,0.075,0.075), amber, 0.025, detail_col)
    bevel_box("Entrada de ar lateral frontal", (-2.30,side*0.66,0.88),
              (0.04,0.28,0.12), black, 0.045, detail_col)

# Lábio dianteiro
bevel_box("Splitter dianteiro", (-2.31,0,0.76), (0.18,1.72,0.075),
          black, 0.035, detail_col)

# ------------------------------------------------------------
# Traseira: lanternas horizontais e difusor
# ------------------------------------------------------------

for side in (-1,1):
    bevel_box("Lanterna traseira", (2.285,side*0.64,1.34),
              (0.06,0.48,0.13), red, 0.055, detail_col)
    bevel_box("Filete LED traseiro", (2.325,side*0.64,1.36),
              (0.018,0.39,0.025), white_led, 0.012, detail_col)
    cylinder("Ponteira de escapamento", (2.29,side*0.55,0.82),
             0.075,0.17,chrome,detail_col,
             rotation=(0,math.radians(90),0),bevel=0.012)

bevel_box("Difusor traseiro", (2.24,0,0.82), (0.15,1.25,0.16),
          black, 0.045, detail_col)
for y in (-0.42,-0.21,0,0.21,0.42):
    bevel_box("Aleta do difusor", (2.31,y,0.76), (0.22,0.035,0.11),
              chrome, 0.012, detail_col)

# ------------------------------------------------------------
# Portas, maçanetas, espelhos e vincos laterais
# ------------------------------------------------------------

for side in (-1,1):
    # Linha de recorte das portas
    for x in (-0.38,0.72):
        bevel_box("Maçaneta embutida", (x,side*0.995,1.30),
                  (0.22,0.025,0.045), chrome, 0.018, detail_col)

    # Vinco inferior e linha de caráter
    bevel_box("Vincos laterais superiores", (0.0,side*0.992,1.20),
              (2.35,0.018,0.025), paint_shadow, 0.01, detail_col)
    bevel_box("Detalhe lateral inferior", (0.0,side*0.99,0.91),
              (2.55,0.025,0.045), chrome, 0.018, detail_col)

    # Retrovisor com base e corpo arredondado
    bevel_box("Base do retrovisor", (-0.82,side*0.86,1.72),
              (0.18,0.20,0.07), black, 0.035, detail_col)
    uvball("Corpo do retrovisor", (-0.83,side*1.04,1.78),
           (0.22,0.16,0.12), paint, detail_col)
    bevel_box("Espelho do retrovisor", (-0.83,side*1.175,1.78),
              (0.025,0.055,0.075), glass, 0.018, detail_col)

# ------------------------------------------------------------
# Detalhes de capô e emblemas
# ------------------------------------------------------------

for side in (-1,1):
    # Nervuras do capô finas e suaves
    bevel_box("Nervura do capô", (-1.48,side*0.48,1.505),
              (1.10,0.025,0.018), paint_shadow, 0.009, detail_col)

uvball("Emblema dianteiro", (-2.365,0,1.22), (0.025,0.075,0.055), chrome, detail_col)

# ------------------------------------------------------------
# Unificar a geometria do automóvel em uma única malha exportável
# ------------------------------------------------------------

# Mantém câmera e luzes separadas; une apenas as peças MESH do carro.
bpy.ops.object.select_all(action="DESELECT")
mesh_parts = [obj for obj in scene.objects if obj.type == "MESH"]
for obj in mesh_parts:
    obj.select_set(True)

if mesh_parts:
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    body.name = "AUTOMOVEL ESPORTIVO BRANCO - MALHA PRINCIPAL"
    body.data.name = "Malha completa do automovel"
    # Recalcular normais para fora após a união.
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")

# ------------------------------------------------------------
# Iluminação e câmera de estúdio
# ------------------------------------------------------------

def area_light(name, location, power, size, color=(1,1,1)):
    data=bpy.data.lights.new(name,"AREA")
    data.energy=power
    data.shape="DISK"
    data.size=size
    data.color=color
    obj=bpy.data.objects.new(name,data)
    stage_col.objects.link(obj)
    obj.location=location
    target=Vector((0,0,1.15))
    obj.rotation_euler=(target-obj.location).to_track_quat("-Z","Y").to_euler()
    return obj

area_light("Key light grande",(-4.5,-5.5,7.0),1500,5.0)
area_light("Fill light",(1.0,-4.0,4.5),900,4.0)
area_light("Rim light",(3.5,4.0,6.0),1700,4.0)
area_light("Luz frontal suave",(-5.0,1.5,3.8),750,3.0)

# Sem piso: evita que o visualizador mostre apenas uma placa.

# Câmera três quartos dianteira
bpy.ops.object.camera_add(location=(-7.8,-9.2,5.0))
camera=bpy.context.object
camera.name="Câmera principal - três quartos"
move_to(camera,stage_col)
target=Vector((0,0,1.18))
camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
camera.data.lens=55
scene.camera=camera

# Ambiente
world=scene.world
if world is None:
    world=bpy.data.worlds.new("Ambiente de estúdio")
    scene.world=world
world.use_nodes=True
world.node_tree.nodes["Background"].inputs["Color"].default_value=(0.075,0.085,0.105,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value=0.55

scene.view_settings.view_transform="AgX"
scene.render.image_settings.file_format="PNG"

# Não há keyframes, drivers ou ações de animação neste projeto.
# Posicionar a visualização no modelo.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_distance=8.0
            area.spaces.active.region_3d.view_location=(0,0,1.15)

# Selecionar a carroceria como objeto principal
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
bpy.context.view_layer.objects.active=body
scene.frame_set(1)

# Garantir modelo estático: nenhuma animação ou quadro-chave.
for obj in scene.objects:
    if obj.animation_data:
        obj.animation_data_clear()

# FIM: modelo estático, sem animação e sem salvar/exportar arquivos.
