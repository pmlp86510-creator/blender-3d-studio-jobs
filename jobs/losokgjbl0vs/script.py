import bpy
import math
import random
from mathutils import Vector

# ============================================================
# CIDADE URBANA 3D — SCRIPT CORRIGIDO PARA BLENDER 3D STUDIO
#
# - Não exige upload de imagens.
# - Cria os materiais diretamente pela biblioteca MAT do site.
# - Usa somente o preset "metal", que aparece no exemplo oficial
#   da documentação fornecida: MAT.create("Capa", "metal", ...).
# - Aplica materiais com MAT.apply(objeto, material).
# - Não usa nomes de variáveis inconsistentes nem tenta buscar
#   materiais da biblioteca em bpy.data antes da aplicação.
# - Ruas são superfícies planas curvas, não tubos redondos.
# - Câmera ortográfica superior enquadra o mapa completo.
# ============================================================

random.seed(24)

# 1) LIMPEZA DA CENA
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

scene = bpy.context.scene

# 2) MATERIAIS CRIADOS PELO CÓDIGO, SEM ARQUIVOS EXTERNOS
# "metal" é o preset explicitamente exemplificado no guia do site.
# A cor e a rugosidade diferenciam visualmente cada superfície.
MATERIALS = {
    "Asfalto":   ("#292D32", 0.94, 0.10),
    "Concreto":  ("#85847D", 0.88, 0.08),
    "MeioFio":   ("#B7B5AA", 0.82, 0.06),
    "Grama":     ("#32652B", 0.95, 0.18),
    "Agua":      ("#087B9B", 0.28, 0.04),
    "Tijolo":    ("#8A4935", 0.90, 0.16),
    "Reboco":    ("#B7A58A", 0.91, 0.08),
    "Vidro":     ("#17627F", 0.20, 0.02),
    "Telhado":   ("#45494D", 0.78, 0.12),
    "Madeira":   ("#80502D", 0.82, 0.12),
    "Metal":     ("#515A60", 0.42, 0.05),
    "Folhagem":  ("#39752C", 0.92, 0.16),
    "Branco":    ("#E5E5DF", 0.82, 0.00),
    "Amarelo":   ("#F2B51C", 0.80, 0.00),
    "Vermelho":  ("#B51F16", 0.78, 0.00),
    "Tronco":    ("#50301D", 0.92, 0.00),
    "Luz":       ("#FFD66B", 0.35, 0.00),
}

for mat_name, (color, roughness, relief) in MATERIALS.items():
    MAT.create(mat_name, "metal", color=color, roughness=roughness)
    if relief > 0:
        MAT.relief(mat_name, relief)

def apply_material(obj, mat_name):
    """Aplica o material pela API MAT documentada pelo site."""
    MAT.apply(obj.name, mat_name)
    return obj

# 3) COLEÇÕES
def new_collection(name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col

COL_GROUND = new_collection("01 - Terreno e ruas")
COL_BUILD = new_collection("02 - Edificios")
COL_PARK = new_collection("03 - Parque e vegetacao")
COL_DETAIL = new_collection("04 - Detalhes urbanos")
COL_CAMERA = new_collection("05 - Camera e iluminacao")

def move_to(obj, col):
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    col.objects.link(obj)
    return obj

# 4) PRIMITIVAS
def cube(name, loc, dims, mat_name, bevel=0.0, col=COL_DETAIL):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    apply_material(ob, mat_name)
    if bevel > 0:
        mod = ob.modifiers.new("Bordas suavizadas", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        ob.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return move_to(ob, col)

def sphere(name, loc, scale, mat_name, col=COL_DETAIL):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    apply_material(ob, mat_name)
    return move_to(ob, col)

def cylinder(name, loc, radius, depth, mat_name, vertices=20, col=COL_DETAIL):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    ob = bpy.context.object
    ob.name = name
    apply_material(ob, mat_name)
    bevel = ob.modifiers.new("Borda suavizada", "BEVEL")
    bevel.width = min(radius * 0.10, 0.06)
    bevel.segments = 2
    ob.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return move_to(ob, col)

def line_curve(name, points, radius, mat_name, col=COL_DETAIL):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 16
    curve.bevel_depth = radius
    curve.bevel_resolution = 3
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for bp, p in zip(spline.bezier_points, points):
        bp.co = (p[0], p[1], p[2])
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    ob = bpy.data.objects.new(name, curve)
    col.objects.link(ob)
    apply_material(ob, mat_name)
    return ob

# 5) MALHA DE RUA PLANA COM CURVAS SUAVES
def catmull_rom(points, steps=8):
    """Amostra uma curva Catmull-Rom suave através dos pontos."""
    pts = [Vector((p[0], p[1])) for p in points]
    out = []
    for i in range(len(pts) - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(len(pts) - 1, i + 2)]
        for j in range(steps):
            t = j / steps
            t2, t3 = t*t, t*t*t
            v = 0.5 * (
                (2*p1) +
                (-p0+p2)*t +
                (2*p0-5*p1+4*p2-p3)*t2 +
                (-p0+3*p1-3*p2+p3)*t3
            )
            out.append(v)
    out.append(pts[-1])
    return out

def road(name, points, width):
    center = catmull_rom(points, 10)
    verts = []
    faces = []
    for i, p in enumerate(center):
        if i == 0:
            tangent = (center[1] - center[0]).normalized()
        elif i == len(center)-1:
            tangent = (center[-1] - center[-2]).normalized()
        else:
            tangent = (center[i+1] - center[i-1]).normalized()
        normal = Vector((-tangent.y, tangent.x))
        left = p + normal * (width/2)
        right = p - normal * (width/2)
        verts.extend([(left.x,left.y,0.145),(right.x,right.y,0.145)])
        if i > 0:
            k = 2*i
            faces.append((k-2,k-1,k+1,k))
    mesh = bpy.data.meshes.new(name + " - malha")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.clear()
    ob = bpy.data.objects.new(name, mesh)
    COL_GROUND.objects.link(ob)
    apply_material(ob, "Asfalto")

    # Meio-fio baixo e discreto acompanhando os dois lados
    for side in (-1, 1):
        edge_points = []
        for i, p in enumerate(center):
            if i == 0:
                tangent = (center[1]-center[0]).normalized()
            elif i == len(center)-1:
                tangent = (center[-1]-center[-2]).normalized()
            else:
                tangent = (center[i+1]-center[i-1]).normalized()
            normal = Vector((-tangent.y,tangent.x))
            q = p + normal * (side*(width/2+0.10))
            edge_points.append((q.x,q.y,0.22))
        line_curve("Guia da rua", edge_points, 0.075, "MeioFio", COL_GROUND)
    return center

# 6) BASE DA CIDADE E CANAL
cube("Base recortada da cidade",(0,0,-0.42),(30,22,0.72),"MeioFio",0.65,COL_GROUND)
cube("Terreno urbano",(0,0,-0.015),(29.55,21.55,0.16),"Concreto",0.52,COL_GROUND)

# Canal como faixa curva plana
canal_pts = catmull_rom([(-4.1,-10.0),(-2.8,-9.25),(-0.8,-9.05),(1.2,-9.3),(3.6,-10.0)],12)
verts=[]; faces=[]
for i,p in enumerate(canal_pts):
    if i == 0: tangent=(canal_pts[1]-canal_pts[0]).normalized()
    elif i == len(canal_pts)-1: tangent=(canal_pts[-1]-canal_pts[-2]).normalized()
    else: tangent=(canal_pts[i+1]-canal_pts[i-1]).normalized()
    n=Vector((-tangent.y,tangent.x))
    a=p+n*1.05; b=p-n*1.05
    verts.extend([(a.x,a.y,0.04),(b.x,b.y,0.04)])
    if i>0:
        k=2*i; faces.append((k-2,k-1,k+1,k))
mesh=bpy.data.meshes.new("Canal - malha")
mesh.from_pydata(verts,[],faces)
water=bpy.data.objects.new("Canal de agua",mesh)
COL_GROUND.objects.link(water)
apply_material(water,"Agua")
line_curve("Margem norte",[ (p.x,p.y+1.12,0.14) for p in canal_pts],0.10,"MeioFio",COL_GROUND)
line_curve("Margem sul",[ (p.x,p.y-1.12,0.14) for p in canal_pts],0.10,"MeioFio",COL_GROUND)

# 7) TRAÇADO DAS RUAS
road("Avenida sul",[(-14,-4.2),(-10,-4.0),(-7,-4.5),(-4,-4.1),(0,-3.8),(4,-4.2),(8,-4.0),(11,-3.5),(14,-3.8)],2.15)
road("Avenida norte",[(-14,3.7),(-10,3.9),(-7,3.4),(-3,3.8),(1,4.15),(5,3.8),(9,4.2),(14,3.7)],2.05)
road("Rua oeste",[(-7,-10),(-6.4,-7),(-6.8,-4),(-6.2,-1),(-5.8,2),(-6.1,5),(-5.2,8),(-4.5,10)],1.75)
road("Rua leste",[(6.5,-10),(6,-7),(6.7,-4),(6.2,-1),(6.9,2),(6.2,5),(7.1,8),(7.5,10)],1.8)
road("Rua superior",[(-12,8),(-10,9),(-7,9.2),(-4,8.7),(-1,9.4),(2,9.1),(5,9.7),(9,9.1),(12,8.3)],1.45)

# Marcas centrais seguindo os trechos
def dashed_marks(a,b,count):
    x1,y1=a; x2,y2=b
    angle=math.atan2(y2-y1,x2-x1)
    for i in range(count):
        t=(i+0.5)/count
        x=x1+(x2-x1)*t; y=y1+(y2-y1)*t
        ob=cube("Faixa amarela",(x,y,0.19),(0.42,0.055,0.018),"Amarelo",0.008,COL_DETAIL)
        ob.rotation_euler[2]=angle

dashed_marks((-13.5,-4.2),(13.5,-3.8),27)
dashed_marks((-13.5,3.7),(13.5,3.7),27)
dashed_marks((-6.5,-9.5),(-5,9.5),18)
dashed_marks((6.4,-9.5),(7.3,9.5),18)

# Faixas de pedestres
for x,y in [(-6.2,-4.2),(6.3,-4.0),(-6.0,3.7),(6.5,3.9),(-9.5,3.7),(9.7,-4.0)]:
    for k in range(7):
        ob=cube("Faixa de pedestres",(x+(k-3)*0.22,y,0.205),(0.12,0.90,0.025),"Branco",0.01,COL_DETAIL)

# 8) PARQUE CENTRAL
cylinder("Praca central",(0,0,0.14),3.0,0.22,"Concreto",48,COL_PARK)
cylinder("Jardim central",(0,0,0.28),2.32,0.12,"Grama",48,COL_PARK)
cylinder("Borda da fonte",(0,0,0.43),0.88,0.25,"MeioFio",32,COL_PARK)
cylinder("Agua da fonte",(0,0,0.58),0.69,0.08,"Agua",32,COL_PARK)
cylinder("Coluna da fonte",(0,0,0.78),0.13,0.35,"Concreto",16,COL_PARK)
sphere("Jato da fonte",(0,0,1.02),(0.12,0.12,0.28),"Agua",COL_PARK)

for a in range(0,360,45):
    ang=math.radians(a)
    x=math.cos(ang)*2.40; y=math.sin(ang)*2.40
    cylinder("Canteiro",(x,y,0.40),0.30,0.16,"Grama",16,COL_PARK)
    bx=math.cos(ang)*1.78; by=math.sin(ang)*1.78
    bench=cube("Banco de parque",(bx,by,0.49),(0.82,0.22,0.12),"Madeira",0.04,COL_PARK)
    bench.rotation_euler[2]=ang+math.pi/2
    for side in (-0.28,0.28):
        cylinder("Pe de banco",(bx+side*math.cos(ang),by+side*math.sin(ang),0.34),0.04,0.28,"Metal",8,COL_PARK)

# 9) ÁRVORES
def tree(x,y,s=1.0):
    cylinder("Tronco",(x,y,0.62*s),0.12*s,1.2*s,"Tronco",10,COL_PARK)
    sphere("Copa",(x,y,1.48*s),(0.66*s,0.62*s,0.70*s),"Folhagem",COL_PARK)
    for a in range(4):
        ang=a*math.pi/2
        sphere("Volume de copa",(x+math.cos(ang)*0.30*s,y+math.sin(ang)*0.30*s,1.42*s),
               (0.40*s,0.38*s,0.45*s),"Folhagem",COL_PARK)

for x,y,s in [(-2.8,-1.2,.8),(2.7,-1.3,.9),(-2.8,1.3,.85),(2.8,1.3,.8),
              (-10,6.4,1.0),(-12,0.5,.8),(-10,-7.0,.9),(10,7.0,.95),
              (12,0.2,.8),(10,-7.1,1.0),(-1,8.0,.8),(2,8.2,.8)]:
    tree(x,y,s)

# 10) EDIFÍCIOS
def building(x,y,w,d,h,body,shop=False,glass_front=False):
    cube("Edificio",(x,y,0.34+h/2),(w,d,h),body,0.11,COL_BUILD)
    cube("Telhado",(x,y,0.34+h+0.09),(w+0.12,d+0.12,0.18),"Telhado",0.06,COL_BUILD)
    floors=max(1,int(h/0.72)); cols=max(2,int(w/0.62))
    for f in range(floors):
        z=0.62+f*(h/(floors+0.2))
        for j in range(cols):
            xx=x-w/2+0.32+j*(w-0.64)/max(1,cols-1)
            cube("Janela",(xx,y-d/2-0.012,z),(0.34,0.035,0.34),"Vidro",0.02,COL_BUILD)
            cube("Peitoril",(xx,y-d/2-0.04,z-0.20),(0.40,0.09,0.045),"Metal",0.01,COL_BUILD)
    for j in range(max(1,int(w/2))):
        xx=x-w*0.3+j*0.65
        cube("Equipamento no telhado",(xx,y,0.34+h+0.23),(0.42,0.38,0.22),"Metal",0.035,COL_BUILD)
    if shop:
        cube("Marquise comercial",(x,y-d/2-0.22,1.18),(w*0.86,0.52,0.12),"Vermelho",0.035,COL_BUILD)
    if glass_front:
        cube("Fachada envidracada",(x,y-d/2-0.025,0.34+h*0.52),(w*0.82,0.05,h*0.72),"Vidro",0.02,COL_BUILD)

building(-11.2,7.0,3.2,2.6,2.8,"Tijolo",True)
building(-8.0,7.6,2.4,2.5,3.6,"Reboco")
building(-11.2,-1.2,2.6,2.8,2.2,"Reboco",True)
building(-9.0,-7.0,3.4,2.7,3.0,"Tijolo")
building(-2.2,7.0,3.0,2.5,4.4,"Vidro",False,True)
building(2.0,7.3,2.4,2.4,3.0,"Reboco")
building(10.4,7.0,3.1,2.7,3.0,"Tijolo")
building(12.0,0.3,2.3,3.0,3.7,"Reboco")
building(10.2,-7.0,3.4,2.7,3.4,"Tijolo",True)
building(8.0,-7.2,2.5,2.6,2.7,"Vidro")
building(-12.0,-7.0,2.8,2.7,2.5,"Reboco")

# Galpão e containers
cube("Galpao industrial",(10.0,1.1,1.45),(4.4,3.4,2.25),"Tijolo",0.13,COL_BUILD)
cube("Telhado do galpao",(10.0,1.1,2.66),(4.55,3.55,0.22),"Telhado",0.10,COL_BUILD)
for xx in (8.8,10.0,11.2):
    cube("Portao industrial",(xx,-0.63,1.12),(0.85,0.05,1.45),"Metal",0.035,COL_BUILD)
for i,mat_name in enumerate(["Vermelho","Vidro","Madeira"]):
    cube("Container",(12.8,2.0+i*0.9,0.9),(1.2,0.72,1.3),mat_name,0.05,COL_BUILD)

# Posto de combustível
cube("Loja do posto",(-10.8,-3.0,0.95),(2.3,1.45,1.35),"Reboco",0.07,COL_BUILD)
cube("Cobertura do posto",(-10.8,-3.0,1.78),(3.2,2.1,0.18),"Vermelho",0.07,COL_BUILD)
for xx in (-11.5,-10.1):
    cube("Bomba de combustivel",(xx,-3.2,0.72),(0.34,0.34,0.85),"Branco",0.05,COL_BUILD)
    cube("Display da bomba",(xx,-3.39,0.88),(0.22,0.025,0.18),"Vidro",0.015,COL_BUILD)

# 11) PONTE
cube("Ponte urbana",(0,-9.25,0.52),(4.8,1.2,0.32),"Concreto",0.13,COL_DETAIL)
for x in (-2.2,2.2):
    cube("Guarda-corpo",(x,-9.25,0.88),(0.12,1.35,0.55),"Metal",0.035,COL_DETAIL)

# 12) POSTES
def streetlamp(x,y):
    cylinder("Base do poste",(x,y,0.38),0.15,0.22,"Metal",12,COL_DETAIL)
    cylinder("Haste do poste",(x,y,1.20),0.05,1.55,"Metal",10,COL_DETAIL)
    line_curve("Braco da luminaria",[(x,y,1.95),(x+0.25,y,2.03),(x+0.45,y,2.03)],0.04,"Metal",COL_DETAIL)
    sphere("Luminaria",(x+0.45,y,1.98),(0.16,0.12,0.08),"Luz",COL_DETAIL)

for x,y in [(-13,-4.8),(-8,-4.8),(-3,-4.8),(3,-4.8),(8,-4.8),(13,-4.7),
            (-13,4.8),(-8,4.8),(8,4.8),(13,4.8),(-4,9.8),(4,9.8)]:
    streetlamp(x,y)

# 13) CÂMERA SUPERIOR, ENQUADRAMENTO COMPLETO
bpy.ops.object.camera_add(location=(0,0,42))
camera=bpy.context.object
camera.name="Camera - mapa completo - topo"
camera.data.type="ORTHO"
camera.data.ortho_scale=35.0
camera.rotation_euler=(0,0,0)
scene.camera=camera
move_to(camera,COL_CAMERA)

# 14) ILUMINAÇÃO
bpy.ops.object.light_add(type="AREA", location=(0,-2,28))
key=bpy.context.object
key.name="Luz principal"
key.data.energy=4500
key.data.shape="DISK"
key.data.size=18
move_to(key,COL_CAMERA)

bpy.ops.object.light_add(type="AREA", location=(-12,10,18))
fill=bpy.context.object
fill.name="Luz de preenchimento"
fill.data.energy=1800
fill.data.size=12
move_to(fill,COL_CAMERA)

# 15) CONFIGURAÇÃO FINAL
scene.render.engine="BLENDER_EEVEE_NEXT"
scene.render.resolution_x=1600
scene.render.resolution_y=1200
scene.render.resolution_percentage=100
scene.render.film_transparent=True
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGBA"
scene.view_settings.view_transform="AgX"

# Abrir a visualização da câmera ao entrar no viewport
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"

bpy.ops.object.select_all(action="DESELECT")
camera.select_set(True)
bpy.context.view_layer.objects.active=camera

print("SUCESSO: cidade urbana criada; materiais MAT criados e aplicados; mapa enquadrado em vista superior.")
