import bpy
import math
from mathutils import Vector

# RATO 3D — modelo orgânico inspirado na imagem de referência
# Blender 4.2+
# Modelo em escala realista, voltado para +X. Sem cenário, piso, câmera ou luzes.

# ------------------------------------------------------------
# Limpeza
# ------------------------------------------------------------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# ------------------------------------------------------------
# Materiais
# ------------------------------------------------------------
def material_principled(name, color, roughness=0.75, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = roughness
    bs.inputs["Metallic"].default_value = metallic
    return mat

fur = material_principled("Pelagem cinza castanha", (0.19, 0.16, 0.15), 0.88)
pink = material_principled("Pele rosada das orelhas e patas", (0.64, 0.30, 0.28), 0.72)
nose_mat = material_principled("Nariz rosa", (0.72, 0.34, 0.32), 0.38)
eye_mat = material_principled("Olhos negros brilhantes", (0.006, 0.004, 0.003), 0.12)
white_mat = material_principled("Dentes marfim", (0.88, 0.79, 0.61), 0.35)
inner_ear_mat = material_principled("Interior das orelhas", (0.82, 0.43, 0.41), 0.8)
whisker_mat = material_principled("Vibrissas", (0.36, 0.32, 0.29), 0.65)
paw_claw_mat = material_principled("Unhas", (0.72, 0.59, 0.47), 0.5)

# Textura sutil de pelo curto no material, sem depender de imagens externas.
nodes = fur.node_tree.nodes
links = fur.node_tree.links
bs = nodes.get("Principled BSDF")
tex = nodes.new("ShaderNodeTexNoise")
tex.inputs["Scale"].default_value = 145
tex.inputs["Detail"].default_value = 3
tex.inputs["Roughness"].default_value = 0.78
ramp = nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.22
ramp.color_ramp.elements[0].color = (0.075, 0.060, 0.055, 1)
ramp.color_ramp.elements[1].position = 0.78
ramp.color_ramp.elements[1].color = (0.27, 0.225, 0.205, 1)
bump = nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.19
bump.inputs["Distance"].default_value = 0.025
links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
links.new(ramp.outputs["Color"], bs.inputs["Base Color"])
links.new(tex.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bs.inputs["Normal"])

# ------------------------------------------------------------
# Utilitários
# ------------------------------------------------------------
organic = []

def uv(name, loc, scale, mat=None, rot=(0, 0, 0), into_union=False):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=28, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    if into_union:
        organic.append(obj)
    return obj

def curve_obj(name, points, bevel, mat, cyclic=False, resolution=16):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = resolution
    curve.bevel_depth = bevel
    curve.bevel_resolution = 3
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points)-1)
    for bp, co in zip(spline.bezier_points, points):
        bp.co = co
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    spline.use_cyclic_u = cyclic
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj

# Eixo X aponta para a frente; Z é para cima.
# Corpo oval, peito, quadril e cabeça conectados numa única malha.
uv("Tronco principal", (-0.12, 0, 1.12), (0.88, 0.39, 0.48), fur, into_union=True)
uv("Peito", (0.48, 0, 1.13), (0.48, 0.39, 0.46), fur, into_union=True)
uv("Quadril", (-0.72, 0, 1.12), (0.48, 0.40, 0.47), fur, into_union=True)
uv("Pescoço", (0.78, 0, 1.30), (0.34, 0.31, 0.40), fur, (0, -0.30, 0), True)
# Cabeça mais arredondada e larga atrás, com transição suave para o focinho.
uv("Cabeça", (1.00, 0, 1.50), (0.455, 0.345, 0.385), fur, into_union=True)

# Focinho afilado: a parte posterior é larga e a ponta se estreita
# gradualmente, formando o perfil triangular característico de um rato.
muzzle = uv("Focinho afilado", (1.345, 0, 1.365), (0.445, 0.245, 0.205), fur, (0, 0.045, 0), True)
for vert in muzzle.data.vertices:
    # Coordenada local normalizada ao longo do eixo frontal (+X).
    t = max(0.0, min(1.0, (vert.co.x / 0.445 + 1.0) * 0.5))
    taper = 1.0 - 0.64 * (t ** 1.15)
    vert.co.y *= taper
    vert.co.z *= (0.94 - 0.20 * t)

# Volume das bochechas discreto, sem criar um focinho redondo ou inchado.
uv("Bochecha", (1.18, 0, 1.285), (0.245, 0.225, 0.17), fur, into_union=True)

# Quatro pernas curtas, integradas ao corpo.
for x, front in ((0.48, True), (-0.69, False)):
    for side in (-1, 1):
        y = side * 0.245
        if front:
            uv("Ombro", (x, y, 0.94), (0.22, 0.17, 0.31), fur, into_union=True)
            uv("Perna dianteira", (x+0.035, y, 0.61), (0.115, 0.115, 0.30), fur, into_union=True)
            uv("Pata dianteira", (x+0.13, y, 0.34), (0.19, 0.14, 0.105), pink)
        else:
            uv("Coxa traseira", (x, y, 0.91), (0.27, 0.20, 0.34), fur, into_union=True)
            uv("Perna traseira", (x+0.08, y, 0.59), (0.12, 0.12, 0.29), fur, into_union=True)
            uv("Pata traseira", (x+0.17, y, 0.34), (0.19, 0.14, 0.105), pink)

# Unir e remalhar os volumes orgânicos.
bpy.ops.object.select_all(action="DESELECT")
for obj in organic:
    obj.select_set(True)
bpy.context.view_layer.objects.active = organic[0]
bpy.ops.object.join()
body = bpy.context.object
body.name = "RATO_CORPO_ORGANICO"
remesh = body.modifiers.new("Fusao organica", "REMESH")
remesh.mode = "VOXEL"
remesh.voxel_size = 0.012
bpy.ops.object.modifier_apply(modifier=remesh.name)
smooth = body.modifiers.new("Suavizacao organica", "SMOOTH")
smooth.factor = 1.15
smooth.iterations = 8
bpy.ops.object.modifier_apply(modifier=smooth.name)
sub = body.modifiers.new("Acabamento suave", "SUBSURF")
sub.levels = 1
sub.render_levels = 1
for p in body.data.polygons:
    p.use_smooth = True

# ------------------------------------------------------------
# Orelhas grandes e arredondadas, com interior rosado
# ------------------------------------------------------------
for side in (-1, 1):
    y = side * 0.255
    uv("Orelha externa", (0.79, y, 1.805), (0.215, 0.105, 0.265),
       fur, (0.0, -0.16, side*0.08))
    uv("Concha interna da orelha", (0.815, y+side*0.085, 1.815),
       (0.15, 0.035, 0.195), inner_ear_mat, (0.0, -0.16, side*0.08))

# ------------------------------------------------------------
# Olhos, focinho, narinas e boca
# ------------------------------------------------------------
for side in (-1, 1):
    uv("Olho", (1.105, side*0.313, 1.565), (0.073, 0.044, 0.080), eye_mat)
    uv("Brilho do olho", (1.125, side*0.351, 1.592),
       (0.018, 0.010, 0.021), white_mat)

uv("Nariz", (1.765, 0, 1.405), (0.075, 0.105, 0.064), nose_mat)
for side in (-1, 1):
    uv("Narina", (1.818, side*0.046, 1.418), (0.015, 0.012, 0.010), eye_mat)
    curve_obj("Linha da boca", [
        (1.67, side*0.105, 1.285),
        (1.56, side*0.145, 1.245),
        (1.40, side*0.17, 1.27)
    ], 0.009, whisker_mat)

# Dois incisivos superiores visíveis discretamente.
for side in (-1, 1):
    tooth = uv("Incisivo", (1.57, side*0.040, 1.245),
               (0.035, 0.027, 0.095), white_mat, (0, -0.12, 0))
    tooth.rotation_euler[1] = math.radians(8)

# ------------------------------------------------------------
# Bigodes longos e finos em ambos os lados do focinho
# ------------------------------------------------------------
for side in (-1, 1):
    for i in range(4):
        z = 1.36 + (i-1.5)*0.045
        y0 = side*0.19
        y1 = side*(0.52 + 0.035*(i % 2))
        z1 = z + (i-1.5)*0.075
        curve_obj("Bigode", [
            (1.39, y0, z),
            (1.53, side*0.34, z1*0.99),
            (1.66 - 0.04*i, y1, z1)
        ], 0.0032, whisker_mat)

# Pequenas pintas sensoriais no focinho.
for side in (-1, 1):
    for i in range(3):
        uv("Pinta do focinho", (1.59-i*0.075, side*(0.19-i*0.012),
           1.34+(i-1)*0.045), (0.012, 0.009, 0.012), whisker_mat)

# ------------------------------------------------------------
# Dedos e unhas rosadas nas quatro patas
# ------------------------------------------------------------
for x, front in ((0.61, True), (-0.52, False)):
    for side in (-1, 1):
        for toe in (-1, 0, 1):
            y = side*0.245 + toe*0.075
            xx = x + 0.24 + (0.025 if toe == 0 else 0)
            uv("Dedinho", (xx, y, 0.325), (0.075, 0.045, 0.055), pink)
            uv("Unha", (xx+0.055, y, 0.337), (0.027, 0.018, 0.018), paw_claw_mat)

# ------------------------------------------------------------
# Cauda longa, fina, rosada e suavemente curvada
# ------------------------------------------------------------
tail_points = [
    (-1.05, 0.00, 1.18),
    (-1.38, 0.015, 1.02),
    (-1.75, 0.06, 0.72),
    (-2.12, 0.10, 0.55),
    (-2.43, 0.12, 0.60)
]
tail = curve_obj("Cauda longa", tail_points, 0.047, pink, resolution=24)
tail.data.bevel_resolution = 5

# A ponta da cauda afina progressivamente.
# Converter a curva em malha e usar raio por ponto para um acabamento natural.
spline = tail.data.splines[0]
for i, bp in enumerate(spline.bezier_points):
    bp.radius = [1.0, 0.88, 0.68, 0.43, 0.16][i]

# ------------------------------------------------------------
# Seleção final e enquadramento lógico
# ------------------------------------------------------------
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.context.scene.frame_start = 1
bpy.context.scene.frame_end = 48
bpy.context.scene.frame_set(1)

print("Rato 3D criado: corpo orgânico, quatro patas, orelhas rosadas, olhos, focinho, dentes, bigodes e cauda.")
