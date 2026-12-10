import bpy
import math
import random
from mathutils import Vector

# ============================================================
# MACACO REALISTA E DETALHADO - BLENDER 4.2
# Modelo estático. Sem addons, imagens ou arquivos externos.
# ============================================================

# Limpar a cena inicial
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

random.seed(27)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1600
scene.render.resolution_y = 1600
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.render.resolution_percentage = 100
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 96
scene.render.image_settings.color_mode = "RGBA"

# Coleções organizadas
def collection(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

BODY = collection("01 - Corpo e anatomia")
FACE = collection("02 - Rosto e expressao")
DETAIL = collection("03 - Detalhes organicos")
FUR = collection("04 - Pelagem")
STUDIO = collection("05 - Estudio")

def move(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj

# Materiais
def material(name, color, rough=0.65, metallic=0.0, subsurface=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metallic
    if "Subsurface Weight" in p.inputs:
        p.inputs["Subsurface Weight"].default_value = subsurface
    return m

# Pelo com variação orgânica e microtextura
fur = material("Pelagem - castanho profundo", (0.105, 0.033, 0.012), 0.9)
fur_mid = material("Pelagem - castanho quente", (0.19, 0.068, 0.022), 0.88)
fur_light = material("Pelagem - reflexos dourados", (0.31, 0.135, 0.045), 0.86)
skin = material("Pele - castanho rosado", (0.25, 0.105, 0.073), 0.58, subsurface=0.06)
skin_light = material("Pele - planos iluminados", (0.39, 0.19, 0.13), 0.58, subsurface=0.08)
skin_dark = material("Pele - dobras e cavidades", (0.075, 0.022, 0.018), 0.72)
lip = material("Lábios", (0.095, 0.025, 0.023), 0.42)
eye_white = material("Olhos - marfim", (0.82, 0.72, 0.55), 0.28)
iris = material("Íris - âmbar", (0.22, 0.085, 0.018), 0.25)
pupil = material("Pupila", (0.006, 0.004, 0.003), 0.12)
glint = material("Brilho ocular", (1.0, 0.93, 0.78), 0.12)
nail = material("Unhas naturais", (0.31, 0.20, 0.15), 0.42)
nostril = material("Interior das narinas", (0.025, 0.008, 0.007), 0.8)

# Adicionar microtextura de pelo ao material principal
def add_fur_texture(mat, scale=145.0, detail=3.0, strength=0.22, distance=0.035):
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")
    tex = nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = detail
    tex.inputs["Roughness"].default_value = 0.78
    tex.inputs["Distortion"].default_value = 0.18
    coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeVectorMath")
    mapping.operation = "SCALE"
    mapping.inputs[3].default_value = 1.0
    links.new(coord.outputs["Generated"], tex.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = distance
    links.new(tex.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.045, 0.012, 0.004, 1)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (0.25, 0.085, 0.025, 1)
    links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

for fm in (fur, fur_mid, fur_light):
    add_fur_texture(fm)

def smooth(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True
        mod = obj.modifiers.new("Suavizacao de superficie", "SUBSURF")
        mod.levels = 1
        mod.render_levels = 1
    return obj

def uv(name, loc, scale, mat, col=BODY, rot=None, seg=48, rings=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    if rot:
        o.rotation_euler = rot
    move(o, col)
    o.data.materials.append(mat)
    smooth(o)
    return o

def tube(name, pts, radius, mat, col=DETAIL, resolution=16):
    cu = bpy.data.curves.new(name + " - curva", "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = resolution
    cu.bevel_depth = radius
    cu.bevel_resolution = 5
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts)-1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    ob = bpy.data.objects.new(name, cu)
    col.objects.link(ob)
    ob.data.materials.append(mat)
    return ob

def limb(name, a, b, radius_a, radius_b, mat, col=BODY):
    # Malha cônica suavizada entre dois pontos
    a, b = Vector(a), Vector(b)
    d = b-a
    mid = (a+b)/2
    bpy.ops.mesh.primitive_cone_add(
        vertices=48, radius1=radius_a, radius2=radius_b,
        depth=d.length, location=mid
    )
    ob = bpy.context.object
    ob.name = name
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("Z", "Y")
    move(ob, col)
    ob.data.materials.append(mat)
    bevel = ob.modifiers.new("Transicao anatomica", "BEVEL")
    bevel.width = min(radius_a, radius_b)*0.72
    bevel.segments = 5
    smooth(ob)
    return ob

def capsule(name, a, b, radius, mat, col=BODY):
    a, b = Vector(a), Vector(b)
    d = b-a
    mid = (a+b)/2
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=28, radius=1, location=mid)
    ob = bpy.context.object
    ob.name = name
    ob.scale = (radius, radius, d.length/2 + radius*0.72)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("Z", "Y")
    move(ob, col)
    ob.data.materials.append(mat)
    smooth(ob)
    return ob

# ------------------------------------------------------------
# Tronco: peito, ombros, abdômen e pelve
# ------------------------------------------------------------
uv("Torso principal", (0, 0.02, 2.12), (0.72, 0.49, 0.98), fur)
uv("Caixa toracica", (0, -0.045, 2.48), (0.77, 0.48, 0.60), fur_mid)
uv("Abdomen", (0, -0.035, 1.91), (0.57, 0.43, 0.62), fur)
uv("Pelve", (0, 0.035, 1.40), (0.59, 0.46, 0.43), fur)
uv("Peitoral esquerdo", (-0.30, -0.405, 2.48), (0.34, 0.105, 0.36), fur_light)
uv("Peitoral direito", (0.30, -0.405, 2.48), (0.34, 0.105, 0.36), fur_light)

# Abdômen com planos musculares discretos
for z, width in [(2.08, 0.22), (1.84, 0.20), (1.63, 0.17)]:
    for s in (-1, 1):
        uv("Plano abdominal", (s*width*0.72, -0.443, z), (width, 0.035, 0.105), fur_mid, DETAIL)

# Pescoço e nuca
uv("Pescoço", (0, 0.0, 2.92), (0.40, 0.39, 0.48), fur)
uv("Nuca", (0, 0.23, 3.00), (0.48, 0.36, 0.42), fur_mid)

# ------------------------------------------------------------
# Cabeça e estrutura facial
# ------------------------------------------------------------
uv("Crânio", (0, -0.005, 3.62), (0.72, 0.60, 0.78), fur)
uv("Coroa", (0, -0.02, 4.03), (0.58, 0.54, 0.42), fur_mid)
uv("Máscara facial", (0, -0.515, 3.56), (0.53, 0.19, 0.52), skin, FACE)
uv("Regiao frontal", (0, -0.635, 3.83), (0.40, 0.075, 0.22), skin_light, FACE)

# Arcadas supraorbitais e bochechas
for s in (-1, 1):
    uv("Arcada supraorbital", (s*0.225, -0.675, 3.78), (0.245, 0.105, 0.135), skin, FACE,
       rot=(0, s*math.radians(-7), 0))
    uv("Bochecha", (s*0.34, -0.62, 3.43), (0.25, 0.13, 0.23), skin_light, FACE)
    uv("Plano malar", (s*0.36, -0.555, 3.57), (0.19, 0.10, 0.16), skin, FACE)

# Focinho projetado, dividido em duas almofadas
uv("Focinho esquerdo", (-0.105, -0.73, 3.34), (0.205, 0.20, 0.16), skin_light, FACE)
uv("Focinho direito", (0.105, -0.73, 3.34), (0.205, 0.20, 0.16), skin_light, FACE)
uv("Queixo", (0, -0.655, 3.16), (0.27, 0.15, 0.16), skin, FACE)

# Nariz largo e achatado
uv("Nariz", (0, -0.855, 3.48), (0.16, 0.12, 0.105), skin_dark, FACE)
uv("Ponta nasal", (0, -0.90, 3.46), (0.125, 0.075, 0.065), skin_light, FACE)
for s in (-1, 1):
    uv("Narina", (s*0.083, -0.955, 3.455), (0.036, 0.018, 0.025), nostril, FACE)
    tube("Dobra nasal", [(s*0.13,-0.84,3.52),(s*0.19,-0.82,3.43),(s*0.20,-0.79,3.37)],
         0.009, skin_dark, FACE)

# Olhos profundos com pálpebras e olhar direcionado
for s in (-1, 1):
    x = s*0.225
    uv("Cavidade ocular", (x, -0.685, 3.70), (0.17, 0.075, 0.145), skin_dark, FACE)
    uv("Globo ocular", (x, -0.735, 3.70), (0.112, 0.078, 0.092), eye_white, FACE)
    uv("Iris", (x-s*0.012, -0.803, 3.695), (0.052, 0.025, 0.060), iris, FACE)
    uv("Pupila", (x-s*0.015, -0.824, 3.695), (0.027, 0.014, 0.038), pupil, FACE)
    uv("Reflexo do olho", (x-s*0.029, -0.837, 3.721), (0.012, 0.008, 0.014), glint, FACE)
    # Pálpebras curvas
    tube("Palpebra superior", [
        (x-0.12,-0.79,3.72),(x-0.06,-0.815,3.79),(x+0.02,-0.815,3.80),(x+0.12,-0.79,3.72)
    ], 0.022, skin, FACE)
    tube("Palpebra inferior", [
        (x-0.11,-0.785,3.67),(x,-0.805,3.625),(x+0.11,-0.785,3.67)
    ], 0.014, skin_light, FACE)
    # Rugas finas acima dos olhos
    tube("Ruga frontal", [(x-0.13,-0.70,3.88),(x,-0.735,3.91),(x+0.13,-0.70,3.88)],
         0.010, skin_dark, FACE)

# Boca: lábios, linha de expressão e sulcos
tube("Linha da boca", [(-0.22,-0.79,3.235),(-0.12,-0.83,3.215),(0,-0.84,3.21),
                       (0.12,-0.83,3.215),(0.22,-0.79,3.235)], 0.018, lip, FACE)
tube("Labio inferior", [(-0.14,-0.80,3.185),(0,-0.83,3.165),(0.14,-0.80,3.185)],
     0.025, skin_light, FACE)
for s in (-1, 1):
    tube("Sulco do focinho", [(s*0.16,-0.79,3.34),(s*0.22,-0.78,3.29),(s*0.21,-0.77,3.24)],
         0.012, skin_dark, FACE)

# Orelhas com cartilagem e cavidade
for s in (-1, 1):
    uv("Pavilhao auricular", (s*0.70, -0.02, 3.61), (0.27, 0.19, 0.34), fur_mid, BODY)
    uv("Concha da orelha", (s*0.735, -0.185, 3.61), (0.185, 0.055, 0.245), skin, FACE)
    uv("Cavidade da orelha", (s*0.75, -0.23, 3.62), (0.105, 0.026, 0.15), skin_dark, FACE)
    tube("Helix da orelha", [
        (s*0.64,-0.225,3.48),(s*0.79,-0.245,3.49),(s*0.85,-0.22,3.62),
        (s*0.80,-0.22,3.78),(s*0.68,-0.22,3.76)
    ], 0.025, skin_light, FACE)
    uv("Trago", (s*0.65, -0.25, 3.57), (0.065, 0.045, 0.085), skin_light, FACE)

# ------------------------------------------------------------
# Braços longos e mãos com dedos articulados
# ------------------------------------------------------------
for s in (-1, 1):
    shoulder = (s*0.61, 0.00, 2.70)
    elbow = (s*1.02, -0.02, 2.12)
    wrist = (s*1.22, -0.16, 1.47)
    uv("Deltoide", shoulder, (0.34,0.34,0.40), fur_mid)
    capsule("Braco superior", shoulder, elbow, 0.235, fur)
    uv("Triceps", (s*0.87,0.16,2.40), (0.22,0.25,0.37), fur_mid)
    uv("Cotovelo", elbow, (0.22,0.22,0.23), fur)
    capsule("Antebraco", elbow, wrist, 0.185, fur_mid)
    uv("Punho", wrist, (0.16,0.16,0.18), fur)
    palm = (s*1.24,-0.22,1.34)
    uv("Palma", palm, (0.19,0.12,0.23), skin, FACE)
    # Dedos longos e ligeiramente curvados
    for i in range(4):
        spread = (i-1.5)*0.085
        x = s*1.24 + spread
        z0 = 1.28
        p0 = (x,-0.28,z0)
        p1 = (x+spread*0.12,-0.32,1.12-(0.025 if i in (0,3) else 0))
        p2 = (x+spread*0.18,-0.30,1.045-(0.025 if i in (0,3) else 0))
        capsule("Falange proximal", p0, p1, 0.046, skin, FACE)
        capsule("Falange distal", p1, p2, 0.039, skin, FACE)
        uv("Unha da mao", (p2[0],p2[1]-0.031,p2[2]-0.012), (0.028,0.012,0.034), nail, FACE)
        uv("Articulacao do dedo", p1, (0.047,0.043,0.047), skin_light, FACE)
    # Polegar opositor
    thumb_a = (s*1.08,-0.27,1.42)
    thumb_b = (s*0.99,-0.34,1.30)
    thumb_c = (s*1.02,-0.34,1.22)
    capsule("Polegar base", thumb_a, thumb_b, 0.065, skin, FACE)
    capsule("Polegar ponta", thumb_b, thumb_c, 0.052, skin_light, FACE)
    uv("Unha do polegar", (thumb_c[0],thumb_c[1]-0.03,thumb_c[2]), (0.032,0.012,0.027), nail, FACE)

# ------------------------------------------------------------
# Pernas, pés e dedos dos pés
# ------------------------------------------------------------
for s in (-1, 1):
    hip = (s*0.39,0.02,1.48)
    knee = (s*0.48,-0.05,0.83)
    ankle = (s*0.50,-0.13,0.34)
    uv("Gluteo", (s*0.39,0.20,1.48), (0.34,0.34,0.38), fur)
    capsule("Coxa", hip, knee, 0.275, fur_mid)
    uv("Quadriceps", (s*0.45,-0.22,1.15), (0.22,0.19,0.34), fur)
    uv("Joelho", knee, (0.22,0.23,0.23), fur)
    capsule("Panturrilha", knee, ankle, 0.18, fur)
    uv("Tornozelo", ankle, (0.15,0.16,0.17), fur_mid)
    uv("Pe", (s*0.50,-0.34,0.22), (0.24,0.38,0.145), skin, FACE)
    for i in range(4):
        x = s*0.50 + (i-1.5)*0.095
        base = (x,-0.53,0.20)
        tip = (x,-0.69-(0.025 if i in (1,2) else 0),0.18)
        capsule("Dedo do pe", base, tip, 0.052, skin_light, FACE)
        uv("Unha do pe", (tip[0],tip[1]-0.025,tip[2]+0.025), (0.029,0.035,0.012), nail, FACE)
    # Dedao opositor lateral
    capsule("Dedao do pe", (s*0.68,-0.42,0.20),(s*0.75,-0.59,0.18),0.075,skin,FACE)

# ------------------------------------------------------------
# Cauda preensil longa, com curva natural
# ------------------------------------------------------------
tail_pts = [
    (0.0,0.34,1.72),(0.28,0.62,1.55),(0.72,0.82,1.56),
    (1.13,0.82,1.78),(1.42,0.72,2.12),(1.48,0.55,2.48),
    (1.36,0.39,2.78),(1.13,0.31,2.91),(0.94,0.34,2.83)
]
tube("Cauda preensil", tail_pts, 0.095, fur, BODY, 24)
uv("Ponta da cauda", (0.94,0.34,2.83), (0.105,0.10,0.12), fur_mid)

# ------------------------------------------------------------
# Pelos em mechas: fios curtos distribuídos pelo corpo.
# Fios são curvas leves, evitando aparência de espinhos.
# ------------------------------------------------------------
def fur_strands_ellipsoid(name, center, radii, count, mat, length_range=(0.035,0.075), col=FUR):
    cx,cy,cz = center
    rx,ry,rz = radii
    for i in range(count):
        # Distribuição aleatória uniforme aproximada na superfície da elipsoide
        z = random.uniform(-1,1)
        a = random.uniform(0, math.tau)
        q = math.sqrt(max(0,1-z*z))
        nx, ny, nz = q*math.cos(a), q*math.sin(a), z
        p = Vector((cx+rx*nx, cy+ry*ny, cz+rz*nz))
        normal = Vector((nx/rx, ny/ry, nz/rz)).normalized()
        # Fios acompanham o sentido descendente do pelo
        direction = (normal*0.72 + Vector((0.0,0.0,-0.35))).normalized()
        L = random.uniform(*length_range)
        mid = p + direction*L*0.55
        end = p + direction*L
        # Pequena curvatura
        side = Vector((random.uniform(-0.3,0.3), random.uniform(-0.3,0.3), 0))
        tube(name, [p, mid+side*L*0.18, end], random.uniform(0.0018,0.0032), mat, col, 6)

# Fios concentrados em regiões amplas; shader também fornece microtextura.
fur_strands_ellipsoid("Mecha do tronco", (0,0.02,2.12), (0.72,0.49,0.98), 460, fur_mid)
fur_strands_ellipsoid("Mechas do peito", (0,-0.045,2.48), (0.77,0.48,0.60), 280, fur_light)
fur_strands_ellipsoid("Mechas da cabeca", (0,-0.005,3.62), (0.72,0.60,0.78), 360, fur_mid)
for s in (-1,1):
    fur_strands_ellipsoid("Mechas do braco", (s*0.84,0,2.38), (0.28,0.28,0.58), 120, fur_mid)
    fur_strands_ellipsoid("Mechas da coxa", (s*0.44,0,1.15), (0.25,0.27,0.38), 90, fur_mid)

# Pequenas mechas de contorno nas laterais da face
for s in (-1,1):
    for j in range(8):
        z = 3.25 + j*0.075
        x = s*(0.49 + 0.025*math.sin(j*0.7))
        tube("Pelo lateral da face", [(x,-0.48,z+0.04),(x+s*0.07,-0.52,z),(x+s*0.12,-0.49,z-0.06)],
             0.012, fur_light, FUR, 8)

# ------------------------------------------------------------
# Chao discreto e estúdio profissional
# ------------------------------------------------------------
floor_mat = material("Piso de estudio", (0.025,0.032,0.045), 0.82)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-0.035))
floor = bpy.context.object
floor.name = "Piso infinito de estudio"
move(floor, STUDIO)
floor.data.materials.append(floor_mat)

def area_light(name, loc, power, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.shape = "DISK"
    data.size = size
    data.color = color
    ob = bpy.data.objects.new(name, data)
    STUDIO.objects.link(ob)
    ob.location = loc
    target = Vector((0,0,2.25))
    ob.rotation_euler = (target-ob.location).to_track_quat("-Z","Y").to_euler()
    return ob

area_light("Key light - softbox", (-4.5,-5.5,7.0), 1500, 4.5, (1.0,0.82,0.67))
area_light("Fill light - frontal", (4.0,-4.0,4.5), 950, 4.0, (0.72,0.83,1.0))
area_light("Rim light - traseira", (2.5,3.5,6.0), 1900, 3.0, (1.0,0.68,0.42))
area_light("Top softbox", (-1.0,1.0,8.0), 900, 3.5, (1.0,0.91,0.78))

# Câmera em três quartos, enquadrando corpo e cauda
bpy.ops.object.camera_add(location=(6.5,-11.8,5.1))
cam = bpy.context.object
cam.name = "Camera - retrato do macaco"
move(cam, STUDIO)
target = Vector((0.0,0.0,2.20))
cam.rotation_euler = (target-cam.location).to_track_quat("-Z","Y").to_euler()
cam.data.lens = 58
cam.data.dof.use_dof = True
cam.data.dof.focus_distance = (Vector((0,0,3.2))-cam.location).length
cam.data.dof.aperture_fstop = 8.0
scene.camera = cam

# Mundo e qualidade
world = bpy.data.worlds.new("Ambiente de estudio") if scene.world is None else scene.world
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.055,0.065,0.085,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.32
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.image_settings.file_format = "PNG"
scene.camera.data.lens = 58

# Sem animação
for ob in scene.objects:
    if ob.animation_data:
        ob.animation_data_clear()
scene.frame_set(1)

# Selecionar o torso e preparar a viewport
bpy.ops.object.select_all(action="DESELECT")
torso = bpy.data.objects.get("Torso principal")
if torso:
    torso.select_set(True)
    bpy.context.view_layer.objects.active = torso

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_distance = 8.5
            area.spaces.active.region_3d.view_location = (0,0,2.2)

# O site pode fazer o render/export automaticamente.
# Este script nao salva nem exporta arquivos.
