import bpy
import math
import mathutils
from mathutils import Vector

# ============================================================
# CARRO ESPORTIVO BRANCO - ESTILO REALISTA
# Blender 4.2 | Modelo estático | Sem animação
# Frente do veículo: -X | Largura: eixo Y | Altura: eixo Z
# ============================================================

# Limpar cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1400
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False

# ------------------------------------------------------------
# Materiais
# ------------------------------------------------------------

def make_material(name, color, metallic=0.0, roughness=0.3):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat

paint = make_material("Pintura branco perolizado", (0.88, 0.91, 0.96), 0.42, 0.19)
paint_dark = make_material("Branco sombreado", (0.68, 0.73, 0.80), 0.28, 0.25)
glass = make_material("Vidro fumê", (0.009, 0.025, 0.038), 0.28, 0.11)
rubber = make_material("Borracha dos pneus", (0.006, 0.008, 0.011), 0.0, 0.78)
rubber_side = make_material("Flanco de borracha", (0.018, 0.021, 0.025), 0.0, 0.65)
black = make_material("Preto piano", (0.012, 0.016, 0.021), 0.18, 0.19)
grille = make_material("Grade grafite", (0.025, 0.032, 0.040), 0.55, 0.24)
chrome = make_material("Cromo acetinado", (0.55, 0.62, 0.70), 0.88, 0.18)
rim = make_material("Liga leve escura", (0.10, 0.13, 0.17), 0.82, 0.2)
red = make_material("Lanternas vermelhas", (0.48, 0.006, 0.014), 0.18, 0.16)
led = make_material("LED branco", (0.88, 0.96, 1.0), 0.1, 0.14)
amber = make_material("Setas âmbar", (1.0, 0.24, 0.012), 0.12, 0.18)

# ------------------------------------------------------------
# Coleções
# ------------------------------------------------------------

def collection(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

body_col = collection("CARROCERIA")
cabin_col = collection("CABINE E VIDROS")
wheel_col = collection("RODAS")
detail_col = collection("DETALHES")
studio_col = collection("ILUMINACAO E CAMERA")

def move_to(obj, col):
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    col.objects.link(obj)
    return obj

# ------------------------------------------------------------
# Primitivas com acabamento suave
# ------------------------------------------------------------

def cube_part(name, loc, dims, mat, bevel, col, rotation=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    move_to(obj, col)
    obj.data.materials.append(mat)
    if bevel > 0:
        b = obj.modifiers.new("Arredondamento", "BEVEL")
        b.width = bevel
        b.segments = 5
        obj.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return obj

def sphere_part(name, loc, scale, mat, col):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    move_to(obj, col)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj

def cylinder_part(name, loc, radius, depth, mat, col, rotation=(0,0,0), bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=96, radius=radius, depth=depth, location=loc, rotation=rotation
    )
    obj = bpy.context.object
    obj.name = name
    move_to(obj, col)
    obj.data.materials.append(mat)
    if bevel:
        b = obj.modifiers.new("Chanfro de precisão", "BEVEL")
        b.width = bevel
        b.segments = 3
        obj.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return obj

def torus_part(name, loc, major, minor, mat, col, rotation=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=96, minor_segments=24, location=loc,
        major_radius=major, minor_radius=minor, rotation=rotation
    )
    obj = bpy.context.object
    obj.name = name
    move_to(obj, col)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj

def mesh_part(name, verts, faces, mat, col, smooth=True):
    mesh = bpy.data.meshes.new(name + " Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    return obj

# ------------------------------------------------------------
# Carroceria principal: superfície contínua com seção variável
# ------------------------------------------------------------

# Cada estação define o perfil da carroceria ao longo do comprimento.
# O perfil é ovalado, com ombros largos e teto do capô levemente abaulado.
stations = [
    (-2.48, 0.56, 0.91, 1.18),
    (-2.38, 0.77, 0.79, 1.35),
    (-2.15, 0.91, 0.70, 1.47),
    (-1.78, 0.97, 0.66, 1.53),
    (-1.30, 1.00, 0.65, 1.55),
    (-0.80, 1.00, 0.65, 1.52),
    (-0.20, 1.01, 0.65, 1.49),
    ( 0.45, 1.01, 0.66, 1.50),
    ( 1.05, 1.00, 0.67, 1.53),
    ( 1.55, 0.98, 0.69, 1.49),
    ( 1.98, 0.92, 0.74, 1.39),
    ( 2.28, 0.79, 0.82, 1.25),
    ( 2.40, 0.60, 0.90, 1.15),
]
N = 40
verts = []
faces = []
for x, w, z0, z1 in stations:
    cz = (z0 + z1) / 2
    rz = (z1 - z0) / 2
    for j in range(N):
        a = 2 * math.pi * j / N
        cy = math.cos(a)
        sz = math.sin(a)
        y = w * math.copysign(abs(cy) ** 0.72, cy)
        z = cz + rz * math.copysign(abs(sz) ** 0.78, sz)
        verts.append((x, y, z))
for i in range(len(stations)-1):
    for j in range(N):
        a = i*N+j
        b = i*N+(j+1)%N
        c = (i+1)*N+(j+1)%N
        d = (i+1)*N+j
        faces.append((a,b,c,d))
faces.append(tuple(range(N-1,-1,-1)))
faces.append(tuple((len(stations)-1)*N+j for j in range(N)))
body = mesh_part("Carroceria monobloco", verts, faces, paint, body_col)
sub = body.modifiers.new("Superfície lisa da carroceria", "SUBSURF")
sub.levels = 2
sub.render_levels = 2
body.modifiers.new("Normais suaves", "WEIGHTED_NORMAL")

# Fundo e saias inferiores
cube_part("Assoalho inferior", (0,0,0.70), (4.30,1.72,0.18), black, 0.07, body_col)
for side in (-1,1):
    cube_part("Saia lateral aerodinâmica", (0,side*0.96,0.78),
              (2.85,0.10,0.15), black, 0.055, body_col)

# ------------------------------------------------------------
# Cabine com teto baixo, pilares e vidros panorâmicos
# ------------------------------------------------------------

# Superfície externa da cabine - malha de loft com seção transversal
cab_sections = [
    (-1.02,0.75,1.43,1.50),
    (-0.82,0.73,1.46,1.88),
    (-0.48,0.70,1.47,2.20),
    ( 0.02,0.68,1.47,2.29),
    ( 0.48,0.69,1.46,2.25),
    ( 0.84,0.73,1.44,1.93),
    ( 1.12,0.76,1.42,1.50),
]
profile = 13
cab_verts=[]
cab_faces=[]
for x,w,zbase,ztop in cab_sections:
    cz=(zbase+ztop)/2
    rz=(ztop-zbase)/2
    for j in range(profile):
        a=2*math.pi*j/profile
        y=w*math.cos(a)
        z=cz+rz*math.sin(a)
        cab_verts.append((x,y,z))
for i in range(len(cab_sections)-1):
    for j in range(profile):
        a=i*profile+j
        b=i*profile+(j+1)%profile
        cab_faces.append((a,b,b+profile,a+profile))
cab_faces.append(tuple(range(profile-1,-1,-1)))
cab_faces.append(tuple((len(cab_sections)-1)*profile+j for j in range(profile)))
cabin = mesh_part("Estrutura da cabine", cab_verts, cab_faces, paint, cabin_col)
solid=cabin.modifiers.new("Espessura da estrutura", "SOLIDIFY")
solid.thickness=0.045
cabin.modifiers.new("Suavização", "SUBSURF").levels=2

def flat_panel(name, coords, mat, col, thickness=0.012):
    mesh=bpy.data.meshes.new(name+" Mesh")
    mesh.from_pydata(coords, [], [tuple(range(len(coords)))])
    mesh.materials.append(mat)
    obj=bpy.data.objects.new(name,mesh)
    col.objects.link(obj)
    sol=obj.modifiers.new("Espessura do vidro", "SOLIDIFY")
    sol.thickness=thickness
    bev=obj.modifiers.new("Bordas arredondadas", "BEVEL")
    bev.width=0.012
    bev.segments=3
    return obj

# Para-brisa inclinado
flat_panel("Para-brisa dianteiro", [
    (-0.99,-0.66,1.60),(-0.99,0.66,1.60),
    (-0.54,0.61,2.17),(-0.54,-0.61,2.17)
], glass, cabin_col)
# Vidro traseiro inclinado
flat_panel("Vidro traseiro", [
    (0.91,-0.65,1.60),(0.91,0.65,1.60),
    (0.52,0.61,2.15),(0.52,-0.61,2.15)
], glass, cabin_col)
# Janelas laterais
for side in (-1,1):
    flat_panel("Janela lateral dianteira", [
        (-0.82,side*0.735,1.57),(-0.48,side*0.69,2.12),
        (-0.06,side*0.675,2.20),(-0.06,side*0.74,1.57)
    ], glass, cabin_col)
    flat_panel("Janela lateral traseira", [
        (0.08,side*0.74,1.57),(0.08,side*0.675,2.20),
        (0.48,side*0.69,2.13),(0.88,side*0.735,1.57)
    ], glass, cabin_col)
    # Molduras cromadas inferiores
    cube_part("Friso inferior das janelas", (0.02,side*0.775,1.56),
              (1.80,0.025,0.035), chrome, 0.012, detail_col)

# Teto de vidro escuro
flat_panel("Teto panorâmico", [
    (-0.34,-0.56,2.27),(0.40,-0.56,2.27),
    (0.40,0.56,2.27),(-0.34,0.56,2.27)
], black, cabin_col, 0.02)

# ------------------------------------------------------------
# Para-lamas curvos sobre as rodas
# ------------------------------------------------------------

def wheel_arch(name, xc, side):
    verts=[]
    faces=[]
    steps=48
    for i in range(steps+1):
        a=math.radians(5+170*i/steps)
        for r in (0.54,0.62):
            x=xc+r*math.cos(a)
            z=0.69+r*math.sin(a)
            y=side*1.005
            verts.append((x,y,z))
    for i in range(steps):
        k=i*2
        faces.append((k,k+1,k+3,k+2))
    obj=mesh_part(name,verts,faces,paint,body_col)
    sol=obj.modifiers.new("Espessura do para-lama", "SOLIDIFY")
    sol.thickness=0.035
    bev=obj.modifiers.new("Borda suave", "BEVEL")
    bev.width=0.018
    bev.segments=3

for xwheel in (-1.42,1.42):
    for side in (-1,1):
        wheel_arch("Arco do para-lama",xwheel,side)

# ------------------------------------------------------------
# Rodas: pneus largos, aro de liga e raios metálicos
# ------------------------------------------------------------

for xwheel in (-1.42,1.42):
    for side in (-1,1):
        y=side*1.00
        z=0.69
        rot=(math.radians(90),0,0)
        torus_part("Pneu esportivo", (xwheel,y,z), 0.405,0.145,rubber,wheel_col,rot)
        torus_part("Flanco lateral do pneu", (xwheel,y+side*0.105,z),
                   0.335,0.028,rubber_side,wheel_col,rot)
        cylinder_part("Tambor interno", (xwheel,y+side*0.11,z),
                      0.315,0.12,rim_dark,wheel_col,rot,0.012)
        torus_part("Aro externo", (xwheel,y+side*0.18,z),
                   0.292,0.034,chrome,wheel_col,rot)
        torus_part("Aro interno escuro", (xwheel,y+side*0.185,z),
                   0.245,0.018,rim,wheel_col,rot)

        # Raios modelados como barras estreitas orientadas radialmente no plano XZ
        for k in range(10):
            a=2*math.pi*k/10
            rmid=0.19
            px=xwheel+rmid*math.cos(a)
            pz=z+rmid*math.sin(a)
            bar=cube_part("Raio da roda", (px,y+side*0.205,pz),
                          (0.205,0.032,0.032),chrome,0.012,wheel_col,
                          rotation=(0,-a,0))
        cylinder_part("Cubo central", (xwheel,y+side*0.215,z),
                      0.095,0.085,chrome,wheel_col,rot,0.012)
        cylinder_part("Tampa central branca", (xwheel,y+side*0.265,z),
                      0.048,0.025,paint,wheel_col,rot,0.008)
        for k in range(5):
            a=2*math.pi*k/5
            sphere_part("Parafuso do aro",
                (xwheel+0.135*math.cos(a),y+side*0.265,z+0.135*math.sin(a)),
                (0.016,0.012,0.016),black,wheel_col)

# ------------------------------------------------------------
# Frente: grade, faróis e entradas de ar
# ------------------------------------------------------------

cube_part("Moldura cromada da grade",(-2.405,0,1.075),
          (0.055,0.91,0.30),chrome,0.09,detail_col)
cube_part("Grade frontal preta",(-2.44,0,1.075),
          (0.035,0.82,0.235),grille,0.075,detail_col)
for z in (0.99,1.04,1.09,1.14):
    cube_part("Aleta da grade",(-2.465,0,z),(0.018,0.73,0.012),
              chrome,0.005,detail_col)

for side in (-1,1):
    cube_part("Carcaça do farol",(-2.40,side*0.66,1.37),
              (0.065,0.45,0.17),black,0.065,detail_col)
    cube_part("Lente do farol",(-2.44,side*0.66,1.38),
              (0.025,0.37,0.095),led,0.04,detail_col)
    cube_part("Seta dianteira",(-2.45,side*0.855,1.34),
              (0.02,0.07,0.065),amber,0.02,detail_col)
    cube_part("Entrada de ar inferior",(-2.43,side*0.65,0.88),
              (0.04,0.29,0.12),black,0.04,detail_col)

cube_part("Splitter dianteiro",(-2.43,0,0.76),
          (0.18,1.72,0.065),black,0.025,detail_col)

# ------------------------------------------------------------
# Traseira: lanternas, difusor e escapamentos
# ------------------------------------------------------------

for side in (-1,1):
    cube_part("Lanterna traseira", (2.405,side*0.65,1.34),
              (0.045,0.48,0.13),red,0.05,detail_col)
    cube_part("Assinatura LED traseira", (2.432,side*0.65,1.36),
              (0.018,0.39,0.018),led,0.008,detail_col)
    cylinder_part("Ponteira cromada do escapamento",
                  (2.40,side*0.55,0.82),0.075,0.16,chrome,
                  detail_col,(0,math.radians(90),0),0.012)

cube_part("Difusor traseiro",(2.32,0,0.82),(0.16,1.25,0.15),
          black,0.035,detail_col)
for y in (-0.40,-0.20,0,0.20,0.40):
    cube_part("Aleta do difusor",(2.40,y,0.75),(0.20,0.035,0.10),
              chrome,0.01,detail_col)

# ------------------------------------------------------------
# Portas, maçanetas, retrovisores e detalhes de acabamento
# ------------------------------------------------------------

for side in (-1,1):
    # Linha de cintura
    cube_part("Friso lateral fino",(0,side*1.005,1.22),
              (2.45,0.018,0.022),paint_dark,0.008,detail_col)
    # Maçanetas
    cube_part("Maçaneta cromada",(-0.42,side*1.012,1.31),
              (0.22,0.028,0.045),chrome,0.018,detail_col)
    cube_part("Maçaneta cromada",(0.72,side*1.012,1.31),
              (0.22,0.028,0.045),chrome,0.018,detail_col)
    # Vincos baixos
    cube_part("Vincos inferiores da porta",(0,side*0.995,0.96),
              (2.25,0.018,0.035),paint_dark,0.012,detail_col)
    # Retrovisores
    cube_part("Base do retrovisor",(-0.82,side*0.88,1.73),
              (0.16,0.18,0.06),black,0.025,detail_col)
    sphere_part("Corpo do retrovisor",(-0.83,side*1.04,1.79),
                (0.21,0.15,0.115),paint,detail_col)
    cube_part("Lente do retrovisor",(-0.83,side*1.17,1.79),
              (0.02,0.045,0.075),glass,0.012,detail_col)

# Vincos do capô
for side in (-1,1):
    cube_part("Vinco do capô",(-1.53,side*0.48,1.555),
              (1.05,0.018,0.012),paint_dark,0.006,detail_col)

# Emblema dianteiro discreto
sphere_part("Emblema frontal",(-2.475,0,1.22),(0.018,0.065,0.045),chrome,detail_col)

# ------------------------------------------------------------
# Iluminação de estúdio e câmera
# ------------------------------------------------------------

def area_light(name, location, power, size, color=(1,1,1)):
    data=bpy.data.lights.new(name,"AREA")
    data.energy=power
    data.shape="DISK"
    data.size=size
    data.color=color
    obj=bpy.data.objects.new(name,data)
    studio_col.objects.link(obj)
    obj.location=location
    target=Vector((0,0,1.1))
    obj.rotation_euler=(target-obj.location).to_track_quat("-Z","Y").to_euler()
    return obj

area_light("Luz principal",(-4.5,-5.5,7.0),1500,5.0)
area_light("Luz de preenchimento",(1.0,-4.0,4.5),900,4.0)
area_light("Luz de recorte",(3.5,4.0,6.0),1700,4.0)
area_light("Luz frontal",(-5.0,1.5,3.8),700,3.0)

# Câmera em três quartos, mostrando frente e lateral
bpy.ops.object.camera_add(location=(-8.0,-9.5,5.0))
camera=bpy.context.object
camera.name="Camera - vista tres quartos"
move_to(camera,studio_col)
target=Vector((0,0,1.18))
camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
camera.data.lens=55
scene.camera=camera

# Fundo de estúdio sem placa/piso geométrico
world=scene.world
if world is None:
    world=bpy.data.worlds.new("Fundo de estúdio")
    scene.world=world
world.use_nodes=True
world.node_tree.nodes["Background"].inputs["Color"].default_value=(0.055,0.065,0.085,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value=0.65

scene.view_settings.view_transform="AgX"

# Garantir que nada tenha animação ou keyframes
for obj in scene.objects:
    if obj.animation_data:
        obj.animation_data_clear()

# Selecionar o corpo do carro e enquadrar a viewport
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
bpy.context.view_layer.objects.active=body
scene.frame_set(1)

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_distance=8.5
            area.spaces.active.region_3d.view_location=(0,0,1.15)

# Nenhum arquivo é salvo ou exportado pelo script.
