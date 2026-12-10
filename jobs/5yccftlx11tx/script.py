import bpy
import math
from mathutils import Vector

# CACHORRO 3D ESTILIZADO - versao anatomica aprimorada
# Blender 4.2+
# Corpo organico unido por voxel remesh; olhos, nariz e boca como detalhes.

# Limpar cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def material(nome, cor, roughness=0.68, metallic=0.0):
    m = bpy.data.materials.new(nome)
    m.diffuse_color = (*cor, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*cor, 1)
    bs.inputs["Roughness"].default_value = roughness
    bs.inputs["Metallic"].default_value = metallic
    return m

# Pelagem com variacao procedural muito discreta
pelo = material("Mel dourado - pelagem", (0.48, 0.245, 0.085), 0.82)
bs = pelo.node_tree.nodes.get("Principled BSDF")
noise = pelo.node_tree.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 38
noise.inputs["Detail"].default_value = 2
noise.inputs["Roughness"].default_value = 0.72
ramp = pelo.node_tree.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.22
ramp.color_ramp.elements[0].color = (0.34, 0.14, 0.035, 1)
ramp.color_ramp.elements[1].position = 0.78
ramp.color_ramp.elements[1].color = (0.58, 0.32, 0.12, 1)
bump = pelo.node_tree.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.10
bump.inputs["Distance"].default_value = 0.025
links = pelo.node_tree.links
links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
links.new(ramp.outputs["Color"], bs.inputs["Base Color"])
links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bs.inputs["Normal"])

creme = material("Creme do focinho e peito", (0.72, 0.48, 0.25), 0.78)
marrom = material("Marrom das orelhas", (0.27, 0.095, 0.035), 0.84)
preto = material("Nariz e olhos", (0.012, 0.008, 0.006), 0.2)
brilho = material("Brilho dos olhos", (1.0, 0.88, 0.68), 0.18)

parts = []
def ellipsoid(name, loc, scale, rot=(0,0,0), target=parts):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=28, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    target.append(o)
    return o

# Corpo: eixo longitudinal X, frente do cachorro em +X
ellipsoid("Torso principal", (-0.10, 0, 1.42), (1.12, 0.405, 0.43))
ellipsoid("Peito volumoso", (0.57, 0, 1.43), (0.53, 0.43, 0.52))
ellipsoid("Garupa", (-0.78, 0, 1.43), (0.48, 0.405, 0.44))
ellipsoid("Peito inferior", (0.48, 0, 1.20), (0.43, 0.34, 0.30))

# Pescoço inclinado e transicao larga para a cabeca
ellipsoid("Pescoco", (0.83, 0, 1.66), (0.43, 0.345, 0.48), (0, -0.30, 0))
ellipsoid("Base da cabeca", (1.13, 0, 1.91), (0.43, 0.345, 0.37))
ellipsoid("Bochecha", (1.28, 0, 1.79), (0.34, 0.31, 0.27))

# Focinho alongado, mais estreito na ponta
ellipsoid("Focinho superior", (1.52, 0, 1.79), (0.39, 0.245, 0.19), (0, 0.06, 0))
ellipsoid("Queixo", (1.48, 0, 1.665), (0.30, 0.215, 0.105))
# Bochechas laterais do focinho
for side in (-1, 1):
    ellipsoid("Almofada do focinho", (1.54, side*0.115, 1.735), (0.22, 0.145, 0.12))

# Orelhas caidas, largas na base e afuniladas; fundidas ao cranio
for side in (-1, 1):
    ellipsoid("Raiz da orelha", (1.00, side*0.245, 2.12), (0.19, 0.145, 0.23), (0, -0.20, side*0.10))
    ellipsoid("Orelha caida", (0.91, side*0.305, 1.99), (0.145, 0.105, 0.30), (0, -0.30, side*0.12))
    ellipsoid("Ponta da orelha", (0.82, side*0.32, 1.79), (0.12, 0.09, 0.19), (0, -0.22, side*0.10))

# Patas com volumes sobrepostos e patas ovais alongadas (nao bolas)
# Os pares ficam em profundidades diferentes para leitura clara em vista frontal.
for x, is_front in ((0.52, True), (-0.76, False)):
    for side in (-1, 1):
        y = side * 0.255
        if is_front:
            ellipsoid("Ombro", (x, y, 1.18), (0.245, 0.205, 0.36), (0, -0.08, 0))
            ellipsoid("Braco", (x+0.015, y, 0.88), (0.155, 0.145, 0.34), (0, 0.025, 0))
            ellipsoid("Canela dianteira", (x+0.035, y, 0.53), (0.115, 0.115, 0.27))
            ellipsoid("Pata dianteira", (x+0.12, y, 0.19), (0.22, 0.155, 0.125), (0, 0.04, 0))
        else:
            ellipsoid("Coxa", (x, y, 1.12), (0.29, 0.22, 0.39), (0, -0.18, 0))
            ellipsoid("Joelho traseiro", (x+0.10, y, 0.83), (0.18, 0.16, 0.25))
            ellipsoid("Canela traseira", (x+0.14, y, 0.52), (0.115, 0.115, 0.27), (0, 0.08, 0))
            ellipsoid("Pata traseira", (x+0.22, y, 0.19), (0.22, 0.155, 0.125), (0, 0.04, 0))

# Cauda curva e espessa, levantada suavemente
ellipsoid("Raiz da cauda", (-1.02, 0, 1.55), (0.24, 0.18, 0.18), (0, 0.28, 0))
ellipsoid("Cauda meio", (-1.20, 0, 1.66), (0.22, 0.145, 0.15), (0, 0.55, 0))
ellipsoid("Ponta da cauda", (-1.34, 0, 1.78), (0.16, 0.115, 0.12), (0, 0.72, 0))

# Fundir toda a anatomia em uma superficie continua
bpy.ops.object.select_all(action="DESELECT")
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
body = bpy.context.object
body.name = "CACHORRO_CORPO_ORGANICO"
rem = body.modifiers.new("Uniao anatomica voxel", "REMESH")
rem.mode = "VOXEL"
rem.voxel_size = 0.018
bpy.ops.object.modifier_apply(modifier=rem.name)
sm = body.modifiers.new("Suavizacao de transicoes", "SMOOTH")
sm.factor = 1.15
sm.iterations = 6
bpy.ops.object.modifier_apply(modifier=sm.name)
sub = body.modifiers.new("Acabamento", "SUBSURF")
sub.levels = 1
sub.render_levels = 1
for poly in body.data.polygons:
    poly.use_smooth = True
body.data.materials.append(pelo)

# Detalhes independentes intencionais
def detail(name, loc, scale, mat, rot=(0,0,0)):
    o = ellipsoid(name, loc, scale, rot, target=[])
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o

# Olhos maiores, laterais e ligeiramente projetados para fora
for side in (-1, 1):
    detail("Olho expressivo", (1.285, side*0.316, 1.985), (0.075, 0.042, 0.078), preto)
    detail("Reflexo do olho", (1.305, side*0.352, 2.012), (0.022, 0.012, 0.022), brilho)
    # Sobrancelha suave
    brow = ellipsoid("Sobrancelha", (1.245, side*0.307, 2.075), (0.095, 0.035, 0.027), (0, -0.10, 0), target=[])
    brow.data.materials.append(pelo)

# Nariz largo e triangular aproximado com esfera achatada
detail("Nariz preto", (1.885, 0, 1.805), (0.085, 0.135, 0.082), preto)
# Narinas discretas
for side in (-1, 1):
    detail("Narina", (1.944, side*0.065, 1.825), (0.018, 0.022, 0.014), marrom)

# Boca em curvas nas duas laterais
for side in (-1, 1):
    c = bpy.data.curves.new("Curva da boca", "CURVE")
    c.dimensions = "3D"
    c.bevel_depth = 0.009
    c.bevel_resolution = 3
    s = c.splines.new("BEZIER")
    s.bezier_points.add(2)
    coords = [(1.80, side*0.10, 1.69), (1.68, side*0.20, 1.655), (1.49, side*0.235, 1.69)]
    for bp, co in zip(s.bezier_points, coords):
        bp.co = co
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    ob = bpy.data.objects.new("Linha da boca", c)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(preto)

# Pequenos vincos dos dedos, discretos e na superficie frontal das patas
for x, is_front in ((0.64, True), (-0.54, False)):
    for side in (-1, 1):
        for toe in (-1, 0, 1):
            detail("Dedo da pata", (x + toe*0.065, side*0.255, 0.145),
                   (0.035, 0.035, 0.022), creme)

# Chao simples para referencia de escala
ground_mat = material("Chao neutro", (0.055, 0.06, 0.07), 0.9)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,0.035))
ground = bpy.context.object
ground.name = "Piso"
ground.data.materials.append(ground_mat)

# Luzes de estudio e camera para uma composicao 3/4
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1100
scene.render.resolution_y = 850
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
world = scene.world
if world:
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.055,0.055,0.055,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35

def area_light(name, loc, power, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.shape = "DISK"
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector((0,0,1.0)) - obj.location).to_track_quat("-Z","Y").to_euler()

area_light("Luz principal", (3.8,-4.5,5.0), 520, 4.0, (1.0,0.82,0.65))
area_light("Luz de preenchimento", (0.0,3.5,3.2), 360, 3.0, (0.68,0.78,1.0))
area_light("Luz de recorte", (-3.0,1.0,4.0), 480, 3.0, (1.0,0.72,0.45))

cam_data = bpy.data.cameras.new("Camera_Cachorro")
cam = bpy.data.objects.new("Camera_Cachorro", cam_data)
bpy.context.collection.objects.link(cam)
cam.location = (4.2,-6.5,3.0)
target = Vector((0.15,0,1.15))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z","Y").to_euler()
cam_data.lens = 55
scene.camera = cam

# Vista inicial em perspectiva 3/4 no viewport
bpy.context.view_layer.objects.active = body
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
scene.frame_start = 1
scene.frame_end = 48
scene.frame_set(1)
scene.render.fps = 24

# Salvar uma pose limpa; a animacao pode ser adicionada depois com rig dedicado.
print("CACHORRO 3D APRIMORADO criado: anatomia integrada, rosto expressivo e acabamento.")
