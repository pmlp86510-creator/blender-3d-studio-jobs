import bpy
import math
from mathutils import Vector

# ============================================================
# MACACO 3D ESTILIZADO - inspirado na referência enviada
# Script para Blender (bpy). Não salva nem exporta arquivos.
# ============================================================

# Limpar a cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# ------------------------------------------------------------
# Materiais
# ------------------------------------------------------------
def make_material(name, color, roughness=0.82, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def make_fur_material():
    """Textura de pelagem baseada em imagem, compatível com visualizadores GLB."""
    from array import array

    mat = bpy.data.materials.new("Pelagem marrom texturizada - imagem UV")
    mat.diffuse_color = (0.20, 0.065, 0.022, 1.0)
    mat.use_nodes = True

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    output = nodes.new("ShaderNodeOutputMaterial")
    output.location = (620, 80)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (350, 80)
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.18

    # Criar uma imagem UV real. As estrias finas simulam a direção dos fios,
    # com variações orgânicas de castanho escuro e castanho quente.
    size = 512
    image = bpy.data.images.new(
        "PELOS_MARRONS_UV_512",
        width=size, height=size, alpha=True
    )
    pixels = array("f")

    for y in range(size):
        for x in range(size):
            wave = math.sin(y * 0.42 + math.sin(x * 0.055) * 2.2)
            fine = math.sin(y * 1.65 + x * 0.10) * 0.35
            fleck = math.sin(x * 0.19 + y * 0.13) * math.sin(y * 0.23 - x * 0.07)
            value = 0.035 * wave + 0.018 * fine + 0.018 * fleck
            r = max(0.0, min(1.0, 0.205 + value * 1.7))
            g = max(0.0, min(1.0, 0.067 + value * 0.75))
            b = max(0.0, min(1.0, 0.022 + value * 0.28))
            pixels.extend((r, g, b, 1.0))

    image.pixels.foreach_set(pixels)
    image.pack()

    uv = nodes.new("ShaderNodeTexCoord")
    uv.location = (-600, 100)
    tex = nodes.new("ShaderNodeTexImage")
    tex.location = (-350, 140)
    tex.image = image
    tex.interpolation = "Linear"
    tex.label = "Pelagem marrom - textura UV"
    links.new(uv.outputs["UV"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    # Bump muito discreto para não criar ondulações exageradas.
    noise = nodes.new("ShaderNodeTexNoise")
    noise.location = (-350, -140)
    noise.inputs["Scale"].default_value = 210.0
    noise.inputs["Detail"].default_value = 2.0
    links.new(uv.outputs["UV"], noise.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.location = (100, -120)
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.004
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    return mat


fur = make_fur_material()
fur_light = fur
skin = make_material("Pele caramelo", (0.55, 0.255, 0.105), 0.72)
skin_light = make_material("Pele clara do focinho", (0.72, 0.40, 0.22), 0.72)
inner_ear = make_material("Interior das orelhas", (0.43, 0.15, 0.075), 0.78)
dark = make_material("Narinas e boca", (0.045, 0.012, 0.008), 0.65)
eye_white = make_material("Branco dos olhos", (0.92, 0.78, 0.57), 0.35)
iris = make_material("Íris castanha", (0.25, 0.085, 0.018), 0.3)
pupil = make_material("Pupilas", (0.008, 0.004, 0.002), 0.2)
tooth = make_material("Dentes", (0.95, 0.86, 0.68), 0.35)

# ------------------------------------------------------------
# Funções de modelagem
# ------------------------------------------------------------
def uv_sphere(name, location, scale, material, segments=40, rings=28):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments, ring_count=rings, radius=1, location=location
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        obj.data.materials.append(material)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def capsule_between(name, start, end, radius, material, radius_end=None):
    start = Vector(start)
    end = Vector(end)
    direction = end - start
    midpoint = (start + end) / 2
    bpy.ops.mesh.primitive_cone_add(
        vertices=32,
        radius1=radius if radius_end is None else radius_end,
        radius2=radius,
        depth=direction.length,
        location=midpoint
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    if material:
        obj.data.materials.append(material)
    bevel = obj.modifiers.new("Suavizar extremidades", "BEVEL")
    bevel.width = radius * 0.72
    bevel.segments = 4
    obj.modifiers.new("Normais suaves", "WEIGHTED_NORMAL")
    return obj


def curve_tube(name, points, radius, material, resolution=16):
    curve = bpy.data.curves.new(name + " Curve", "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 24
    curve.bevel_depth = radius
    curve.bevel_resolution = 5
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for bp, point in zip(spline.bezier_points, points):
        bp.co = point
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


# ------------------------------------------------------------
# Corpo em pose de macaco apoiado nos quatro membros
# Eixo frontal: -Y. Altura: Z.
# ------------------------------------------------------------
# Tronco inclinado e peito
torso = uv_sphere("Tronco musculoso", (0, 0.05, 1.45), (0.63, 0.88, 0.78), fur)
torso.rotation_euler[0] = math.radians(-12)
uv_sphere("Peito", (0, -0.43, 1.55), (0.53, 0.38, 0.62), fur_light)
uv_sphere("Barriga", (0, -0.56, 1.22), (0.40, 0.20, 0.47), skin)

# Cabeça grande, ligeiramente inclinada para frente
uv_sphere("Cabeça", (0, -0.72, 2.35), (0.64, 0.57, 0.68), fur)
uv_sphere("Coroa de pelos", (0, -0.77, 2.76), (0.57, 0.47, 0.30), fur_light)

# Bochechas laterais
for side in (-1, 1):
    uv_sphere("Bochecha", (side * 0.39, -1.00, 2.28), (0.28, 0.22, 0.31), fur_light)

# Face e focinho projetado para frente
uv_sphere("Máscara facial", (0, -1.12, 2.30), (0.43, 0.18, 0.46), skin)
uv_sphere("Focinho superior", (0, -1.30, 2.19), (0.34, 0.24, 0.22), skin_light)
uv_sphere("Queixo", (0, -1.22, 2.02), (0.30, 0.20, 0.16), skin)

# Sobrancelhas e olhos, voltados para a frente
for side in (-1, 1):
    x = side * 0.205
    uv_sphere("Olho", (x, -1.285, 2.48), (0.145, 0.105, 0.16), eye_white)
    uv_sphere("Íris", (x, -1.378, 2.475), (0.075, 0.035, 0.092), iris)
    uv_sphere("Pupila", (x, -1.408, 2.475), (0.038, 0.022, 0.060), pupil)
    uv_sphere("Brilho do olho", (x - 0.018, -1.429, 2.515), (0.018, 0.012, 0.022), eye_white)
    brow = uv_sphere("Sobrancelha expressiva", (x, -1.27, 2.66), (0.19, 0.10, 0.075), fur_light)
    brow.rotation_euler[1] = side * math.radians(-13)

# Nariz e narinas
uv_sphere("Nariz", (0, -1.48, 2.22), (0.18, 0.09, 0.105), skin)
for side in (-1, 1):
    nostril = uv_sphere("Narina", (side * 0.085, -1.555, 2.225), (0.035, 0.018, 0.025), dark)

# Boca curva
curve_tube("Linha da boca", [
    (-0.20, -1.405, 2.055), (-0.10, -1.445, 2.025),
    (0, -1.455, 2.02), (0.10, -1.445, 2.025),
    (0.20, -1.405, 2.055)
], 0.018, dark)

# Orelhas grandes com concha interna
for side in (-1, 1):
    uv_sphere("Orelha externa", (side * 0.66, -0.76, 2.43), (0.25, 0.16, 0.31), fur_light)
    uv_sphere("Concha da orelha", (side * 0.70, -0.91, 2.43), (0.16, 0.055, 0.22), skin)
    uv_sphere("Interior da orelha", (side * 0.71, -0.96, 2.43), (0.095, 0.025, 0.145), inner_ear)

# ------------------------------------------------------------
# Braços longos e mãos apoiadas no chão
# ------------------------------------------------------------
for side in (-1, 1):
    shoulder = (side * 0.48, -0.30, 1.75)
    elbow = (side * 0.73, -0.58, 1.02)
    wrist = (side * 0.78, -1.02, 0.34)
    capsule_between("Braço superior", shoulder, elbow, 0.23, fur, 0.18)
    uv_sphere("Cotovelo", elbow, (0.20, 0.21, 0.21), fur)
    capsule_between("Antebraço comprido", elbow, wrist, 0.19, fur, 0.14)
    uv_sphere("Palma da mão", (side * 0.78, -1.16, 0.22), (0.24, 0.28, 0.12), skin)

    # Quatro dedos compridos apontando para frente
    for i in range(4):
        spread = (i - 1.5) * 0.105
        x = side * 0.78 + spread
        start = (x, -1.28, 0.20)
        end = (x + spread * 0.18, -1.57 - (0.03 if i in (1, 2) else 0), 0.12)
        capsule_between("Dedo da mão", start, end, 0.052, skin, 0.042)
        uv_sphere("Ponta do dedo", end, (0.047, 0.055, 0.045), skin)

    # Polegar lateral
    capsule_between(
        "Polegar",
        (side * 0.98, -1.12, 0.22),
        (side * 1.10, -1.34, 0.14),
        0.065, skin, 0.05
    )

# ------------------------------------------------------------
# Pernas traseiras dobradas e pés
# ------------------------------------------------------------
for side in (-1, 1):
    hip = (side * 0.43, 0.48, 1.20)
    knee = (side * 0.67, 0.02, 0.70)
    ankle = (side * 0.62, -0.38, 0.25)
    uv_sphere("Quadril", hip, (0.31, 0.38, 0.38), fur)
    capsule_between("Coxa", hip, knee, 0.25, fur, 0.19)
    uv_sphere("Joelho", knee, (0.21, 0.22, 0.22), fur_light)
    capsule_between("Canela", knee, ankle, 0.16, fur, 0.13)
    uv_sphere("Pé", (side * 0.62, -0.52, 0.18), (0.23, 0.32, 0.13), skin)

    for i in range(4):
        spread = (i - 1.5) * 0.095
        toe_start = (side * 0.62 + spread, -0.64, 0.17)
        toe_end = (side * 0.62 + spread * 1.18, -0.88 - (0.035 if i in (1, 2) else 0), 0.12)
        capsule_between("Dedo do pé", toe_start, toe_end, 0.052, skin, 0.04)

# ------------------------------------------------------------
# Cauda longa e curvada para cima, atrás do corpo
# ------------------------------------------------------------
curve_tube("Cauda longa", [
    (0.0, 0.72, 1.65),
    (0.0, 1.05, 1.42),
    (0.0, 1.42, 1.35),
    (0.0, 1.72, 1.62),
    (0.0, 1.85, 2.05),
    (0.0, 1.72, 2.43),
    (0.0, 1.42, 2.60),
    (0.0, 1.15, 2.43)
], 0.095, fur)

# Pequenas mechas estilizadas na cabeça e ombros para enriquecer a silhueta
for i in range(9):
    x = (i - 4) * 0.105
    tuft = uv_sphere("Mecha da testa", (x, -0.92, 2.91 - abs(x) * 0.22),
                     (0.075, 0.13, 0.16), fur_light, 24, 16)
    tuft.rotation_euler[1] = -x * 0.8


# Garantir UVs e material de pelagem em todas as malhas que usam a pelagem.
for obj in bpy.context.scene.objects:
    if obj.type == "MESH" and any(
        slot.material == fur for slot in obj.material_slots
    ):
        if not obj.data.uv_layers:
            obj.data.uv_layers.new(name="UVMap")
        for poly in obj.data.polygons:
            poly.use_smooth = True

# ------------------------------------------------------------
# Câmera e iluminação de estúdio
# ------------------------------------------------------------
def point_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


bpy.ops.object.camera_add(location=(4.3, -7.2, 3.4))
camera = bpy.context.object
camera.name = "Camera - macaco 3D"
camera.data.lens = 55
point_at(camera, (0, -0.05, 1.45))
bpy.context.scene.camera = camera


def area_light(name, location, energy, size, color):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    light.data.color = color
    point_at(light, (0, 0, 1.5))


area_light("Luz principal", (3.5, -4.5, 5.5), 650, 4.0, (1.0, 0.78, 0.58))
area_light("Luz de preenchimento", (-4.0, -2.5, 2.8), 420, 3.5, (0.72, 0.82, 1.0))
area_light("Luz de recorte", (0.0, 3.5, 4.0), 700, 3.0, (1.0, 0.48, 0.24))

# ------------------------------------------------------------
# Render e viewport
# ------------------------------------------------------------
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1200
scene.render.resolution_y = 1200
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = True
scene.world.color = (0.035, 0.035, 0.035)

# Selecionar o tronco como objeto principal e enquadrar a vista.
bpy.ops.object.select_all(action="DESELECT")
torso.select_set(True)
bpy.context.view_layer.objects.active = torso

for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        area.spaces.active.region_3d.view_distance = 5.8
        area.spaces.active.region_3d.view_location = (0, 0, 1.45)

print("Modelo de macaco 3D criado. Script não salva nem exporta arquivos.")
