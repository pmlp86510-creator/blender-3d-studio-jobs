import bpy
import math
from mathutils import Vector

# TIGRE-DENTES-DE-SABRE — versão de escultura estilizada detalhada
# Recriação tridimensional inspirada na folha de referência enviada.
# Frente do animal = -Y | largura = X | altura = Z.
# Não carrega texturas e não salva/exporta arquivos.

# 1) CENA LIMPA
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# 2) MATERIAIS CLAY
def make_mat(name, color, roughness=0.82):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = roughness
    return m

# Paleta colorida estilizada, sem imagens ou texturas:
# pelagem castanho-dourada, juba creme, focinho claro, presas marfim.
FUR = make_mat("Pelagem dourado-caramelo", (0.48, 0.235, 0.085), 0.88)
FUR_LIGHT = make_mat("Pelagem dourada iluminada", (0.66, 0.37, 0.15), 0.88)
CREAM = make_mat("Juba e focinho creme", (0.78, 0.66, 0.48), 0.9)
IVORY = make_mat("Presas e garras marfim", (0.92, 0.84, 0.67), 0.42)
DARK = make_mat("Nariz e cavidades marrom-escuro", (0.075, 0.035, 0.022), 0.82)
EYE = make_mat("Olhos âmbar", (0.95, 0.48, 0.055), 0.35)
INNER_EAR = make_mat("Interior das orelhas", (0.24, 0.095, 0.045), 0.9)

def finish(obj, mat=FUR):
    # Atribuição automática por função/nome, mantendo geometria sem texturas.
    n = obj.name.lower()
    chosen = mat
    if any(k in n for k in ("presa", "canino", "incisivo", "garra")):
        chosen = IVORY
    elif "cavidade" in n or "interior escuro" in n or "nariz" in n:
        chosen = DARK
    elif "olho cinza" in n:
        chosen = EYE
    elif "orelha interna" in n:
        chosen = INNER_EAR
    elif any(k in n for k in ("mecha", "bochecha", "focinho", "queixo", "lábio", "juba", "peito inferior")):
        chosen = CREAM
    elif any(k in n for k in ("dorso", "deltoide", "músculo lateral", "coroa", "crânio", "testa")):
        chosen = FUR_LIGHT
    obj.data.materials.append(chosen)
    if obj.type == "MESH":
        for f in obj.data.polygons:
            f.use_smooth = True
    return obj

def uv(name, loc, scale, mat=FUR, rot=None, seg=40, rings=28):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    if rot:
        o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, mat)

def tapered(name, a, b, r0, r1, mat=FUR, verts=32):
    a, b = Vector(a), Vector(b)
    d = b-a
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r0, radius2=r1,
                                    depth=d.length, location=(a+b)/2)
    o = bpy.context.object
    o.name = name
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    bevel = o.modifiers.new("Bordas orgânicas", "BEVEL")
    bevel.width = min(r0, r1, 0.06) * 0.45
    bevel.segments = 3
    o.modifiers.new("Normais suaves", "WEIGHTED_NORMAL")
    return finish(o, mat)

def tube(name, points, radius, mat=FUR, radii=None):
    # Curva 3D de secção circular, com variação opcional de espessura
    cu = bpy.data.curves.new(name + " forma", "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = 24
    cu.bevel_depth = radius
    cu.bevel_resolution = 5
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(points)-1)
    for i, (bp, co) in enumerate(zip(sp.bezier_points, points)):
        bp.co = co
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
        if radii:
            bp.radius = radii[i]
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob

def tuft(name, base, tip, width, depth=None, mat=FUR):
    # Mecha volumétrica em forma de folha, não uma linha ou textura
    base, tip = Vector(base), Vector(tip)
    axis = tip-base
    mid = (base+tip)/2
    ob = uv(name, mid, (width, depth or width*0.62, axis.length*0.66), mat)
    ob.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    # ponta cônica fundida visualmente à mecha
    tapered(name+" ponta", mid, tip, width*0.58, 0.006, mat, 24)
    return ob

# 3) TRONCO: silhueta compacta, peito profundo e traseiro alto
uv("Massa principal do tronco", (0, 0.15, 1.78), (0.76, 1.38, 0.70))
uv("Peito poderoso", (0, -0.78, 1.83), (0.83, 0.70, 0.82))
uv("Lombo", (0, 0.43, 1.96), (0.69, 0.88, 0.55))
uv("Garupa musculosa", (0, 1.05, 1.73), (0.76, 0.66, 0.68))
uv("Linha inferior do abdômen", (0, 0.04, 1.29), (0.58, 0.91, 0.31))

# Músculos externos do ombro e da coxa, como volumes esculpidos
for s in (-1, 1):
    uv("Deltoide dianteiro", (s*0.59, -0.78, 1.88), (0.30, 0.51, 0.57), IVORY)
    uv("Músculo lateral da coxa", (s*0.54, 1.00, 1.70), (0.34, 0.55, 0.53), IVORY)

# 4) PESCOÇO E JUBA
uv("Pescoço inclinado", (0, -1.12, 2.03), (0.69, 0.67, 0.79))
uv("Volume da juba", (0, -1.42, 2.15), (0.72, 0.48, 0.72))
uv("Peito inferior peludo", (0, -1.25, 1.60), (0.65, 0.43, 0.45))

# Camadas de mechas no peito e no contorno do pescoço
for s in (-1, 1):
    for i in range(4):
        z = 2.35 - i*0.19
        y = -1.43 + i*0.055
        tuft("Mecha lateral do pescoço",
             (s*(0.49+i*0.025), y, z),
             (s*(0.69+i*0.035), y-0.12, z-0.26),
             0.145-i*0.012, 0.105)
    for i in range(3):
        tuft("Mecha do peito",
             (s*(0.25+i*0.10), -1.52, 1.72-i*0.12),
             (s*(0.34+i*0.12), -1.56, 1.42-i*0.12),
             0.13, 0.10)

# 5) CABEÇA — larga, feroz e com focinho curto
uv("Crânio largo", (0, -1.72, 2.57), (0.64, 0.56, 0.61))
uv("Coroa da cabeça", (0, -1.88, 2.82), (0.54, 0.40, 0.34))
uv("Focinho superior", (0, -2.13, 2.39), (0.47, 0.42, 0.31))
uv("Queixo inferior", (0, -2.00, 2.10), (0.44, 0.40, 0.23))
uv("Nariz", (0, -2.49, 2.48), (0.19, 0.13, 0.13), DARK)

# Boca aberta, interior e contorno labial
uv("Interior escuro da boca", (0, -2.36, 2.20), (0.315, 0.095, 0.285), DARK)
tube("Contorno superior da boca",
     [(-0.30,-2.39,2.37),(-0.20,-2.46,2.42),(0,-2.48,2.43),
      (0.20,-2.46,2.42),(0.30,-2.39,2.37)], 0.045)
uv("Lábio inferior", (0, -2.36, 1.98), (0.34, 0.17, 0.115))

for s in (-1, 1):
    # Presas superiores em curva, grossas na raiz e muito finas na ponta
    tube("PRESA SABRE — longa e curvada",
         [(s*0.285,-2.39,2.49),(s*0.32,-2.49,2.28),
          (s*0.34,-2.50,2.03),(s*0.30,-2.46,1.83)],
         0.078, IVORY, [1.0,0.82,0.52,0.025])
    # Caninos menores e incisivos
    tube("Canino lateral inferior",
         [(s*0.25,-2.40,2.12),(s*0.27,-2.46,2.22),(s*0.28,-2.45,2.31)],
         0.043, IVORY, [0.9,0.55,0.02])
    for j in range(2):
        x = s*(0.10+j*0.075)
        tapered("Incisivo superior", (x,-2.43,2.37), (x,-2.45,2.29),
                0.035, 0.004, IVORY, 20)
    # Olhos profundos, pálpebras e sobrancelhas pesadas
    uv("Cavidade ocular", (s*0.335,-2.145,2.70), (0.145,0.075,0.105), DARK)
    uv("Olho cinza", (s*0.335,-2.205,2.705), (0.074,0.035,0.052), IVORY)
    tube("Sobrancelha pesada",
         [(s*0.16,-2.18,2.78),(s*0.33,-2.22,2.84),(s*0.51,-2.12,2.75)],
         0.085)
    # Orelhas pequenas e arredondadas
    uv("Orelha externa", (s*0.49,-1.53,2.99), (0.18,0.16,0.23))
    uv("Orelha interna", (s*0.50,-1.665,3.00), (0.092,0.035,0.135), DARK)

# Bochechas largas e três fileiras de mechas pontiagudas em cada lado
for s in (-1, 1):
    uv("Bochecha volumosa", (s*0.47,-1.91,2.40), (0.29,0.35,0.43))
    for row in range(3):
        for col in range(2):
            x = s*(0.48 + col*0.075)
            y = -1.94 + row*0.12
            z = 2.62 - row*0.19 - col*0.035
            tuft("Mecha facial sobreposta",
                 (x,y,z), (s*(0.73+col*0.04), y-0.12, z-0.22),
                 0.135, 0.095)
    # pequenas cristas da testa
    for i in range(2):
        tuft("Crista da testa",
             (s*(0.12+i*0.16),-1.98,2.91-i*0.035),
             (s*(0.22+i*0.17),-2.08,2.77-i*0.04),
             0.10, 0.075)

# 6) QUATRO MEMBROS — articulações e patas largas
# Cada membro tem massas contínuas sobrepostas para uma leitura anatômica.
legs = [
    ("Dianteira esquerda",-0.55,-0.78,True),
    ("Dianteira direita", 0.55,-0.78,True),
    ("Traseira esquerda", -0.56, 0.98,False),
    ("Traseira direita",   0.56, 0.98,False),
]
for name,x,y,front in legs:
    if front:
        uv(name+" ombro", (x,y,1.77), (0.33,0.43,0.55))
        uv(name+" braço", (x,y-0.03,1.32), (0.245,0.30,0.48))
        uv(name+" cotovelo", (x,y+0.04,0.99), (0.22,0.25,0.28))
        uv(name+" antebraço", (x,y-0.12,0.70), (0.205,0.24,0.37))
        paw_y = y-0.30
    else:
        uv(name+" coxa", (x,y,1.58), (0.37,0.50,0.54))
        uv(name+" joelho", (x,y-0.23,1.22), (0.25,0.30,0.34))
        uv(name+" jarrete", (x,y+0.01,0.88), (0.20,0.25,0.39))
        uv(name+" metatarso", (x,y-0.10,0.61), (0.19,0.22,0.27))
        paw_y = y-0.27
    uv(name+" pata principal", (x,paw_y,0.40), (0.30,0.37,0.20))
    for toe in range(4):
        tx = x + (toe-1.5)*0.145
        uv(name+" dedo "+str(toe+1), (tx,paw_y-0.22,0.37),
           (0.09,0.16,0.115), IVORY, seg=24, rings=16)
        tube(name+" garra "+str(toe+1),
             [(tx,paw_y-0.32,0.39),(tx,paw_y-0.39,0.355),
              (tx,paw_y-0.435,0.33)], 0.028, IVORY, [1,0.65,0.02])

# 7) CAUDA: nasce alta na garupa, desce e volta para cima
tube("Cauda musculosa",
     [(0,1.40,1.91),(0,1.83,1.74),(0,2.22,1.48),
      (0,2.58,1.43),(0,2.86,1.60),(0,2.96,1.78)],
     0.105, FUR, [1.0,0.94,0.78,0.70,0.72,0.55])
uv("Ponta arredondada da cauda", (0,2.96,1.78), (0.12,0.16,0.15))

# 8) PEQUENAS MECHAS NO CONTORNO DO DORSO E DA NUCA
for s in (-1,1):
    for i in range(4):
        tuft("Mecha da nuca",
             (s*0.42,-1.23+i*0.15,2.56-i*0.10),
             (s*0.57,-1.10+i*0.15,2.35-i*0.12),
             0.105,0.075)

# 9) FUNDO PRETO, LUZES DE ESTÚDIO E CÂMERA
scene = bpy.context.scene
if scene.world is None:
    scene.world = bpy.data.worlds.new("Fundo preto")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.001,0.001,0.001,1)
bg.inputs["Strength"].default_value = 0.12

def area(name, loc, energy, size, aim=(0,0,1.65)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    o = bpy.context.object
    o.name = name
    o.data.energy = energy
    o.data.shape = "DISK"
    o.data.size = size
    o.rotation_euler = (Vector(aim)-o.location).to_track_quat("-Z","Y").to_euler()

area("Key light grande", (4,-5,7), 950, 5)
area("Fill light suave", (-4,-3,4), 650, 4)
area("Rim light traseira", (1,4,5), 1100, 3)
area("Luz frontal", (0,-6,2.8), 300, 3)

bpy.ops.object.camera_add(location=(6.0,-8.2,4.7))
cam = bpy.context.object
cam.name = "Câmera — três quartos"
cam.rotation_euler = (Vector((0,0.1,1.65))-cam.location).to_track_quat("-Z","Y").to_euler()
cam.data.type = "ORTHO"
cam.data.ortho_scale = 7.2
scene.camera = cam

scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1400
scene.render.resolution_y = 1050
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"

# 10) VIEWPORT ENQUADRADA NO ANIMAL
bpy.ops.object.select_all(action="DESELECT")
body = bpy.data.objects.get("Massa principal do tronco")
if body:
    body.select_set(True)
    bpy.context.view_layer.objects.active = body

for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type == "VIEW_3D":
            a.spaces.active.region_3d.view_distance = 7.8
            a.spaces.active.region_3d.view_location = (0,0,1.65)
            a.spaces.active.region_3d.view_perspective = "PERSP"

print("Tigre-dentes-de-sabre colorido criado, sem texturas. Gire a viewport para inspecionar todos os lados.")
