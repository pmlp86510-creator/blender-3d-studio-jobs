import bpy
import math
from mathutils import Vector

# ============================================================
# BOLA DE BASQUETE 3D - couro texturizado e canais pretos
# Compatível com Blender 3D (bpy)
# O script NÃO salva nem exporta arquivos.
# ============================================================

# Limpar a cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# Limpar materiais e coleções órfãs não é necessário para executar,
# mas evita acumular dados ao rodar o script várias vezes.
for datablocks in (bpy.data.materials, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
    for datablock in list(datablocks):
        if datablock.users == 0:
            datablocks.remove(datablock)

# ------------------------------------------------------------
# Materiais
# ------------------------------------------------------------
def make_leather_material():
    """Material com imagens geradas no próprio Blender para exportação GLB."""
    from array import array

    mat = bpy.data.materials.new("Couro laranja - textura real exportável")
    mat.diffuse_color = (0.88, 0.22, 0.025, 1.0)
    mat.use_nodes = True

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    output = nodes.new("ShaderNodeOutputMaterial")
    output.location = (700, 80)

    principled = nodes.new("ShaderNodeBsdfPrincipled")
    principled.location = (420, 80)
    principled.inputs["Roughness"].default_value = 0.78
    principled.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in principled.inputs:
        principled.inputs["Specular IOR Level"].default_value = 0.22

    # Textura de cor criada como imagem real, em vez de depender apenas
    # de nós procedurais que alguns visualizadores GLB não conseguem exibir.
    size = 512
    color_image = bpy.data.images.new(
        "TEXTURA_BOLA_LARANJA_512",
        width=size, height=size, alpha=True
    )
    color_pixels = array("f")

    # Microvariações orgânicas: pequenas manchas e grãos de couro.
    for y in range(size):
        for x in range(size):
            n = (
                math.sin(x * 0.73 + math.sin(y * 0.19) * 2.0)
                * math.sin(y * 0.67 + math.cos(x * 0.17) * 2.0)
            )
            grain = math.sin(x * 2.17 + y * 1.73) * math.sin(y * 2.31 - x * 1.41)
            variation = 0.035 * n + 0.018 * grain
            r = max(0.0, min(1.0, 0.88 + variation))
            g = max(0.0, min(1.0, 0.205 + variation * 0.72))
            b = max(0.0, min(1.0, 0.018 + variation * 0.20))
            color_pixels.extend((r, g, b, 1.0))

    color_image.pixels.foreach_set(color_pixels)
    color_image.pack()

    uv = nodes.new("ShaderNodeTexCoord")
    uv.location = (-700, 100)

    color_tex = nodes.new("ShaderNodeTexImage")
    color_tex.location = (-420, 180)
    color_tex.image = color_image
    color_tex.interpolation = "Linear"
    color_tex.label = "Couro laranja"
    links.new(uv.outputs["UV"], color_tex.inputs["Vector"])
    links.new(color_tex.outputs["Color"], principled.inputs["Base Color"])

    # Mapa de relevo convertido em mapa normal RGB para manter os grãos
    # também em visualizadores que suportam materiais PBR do glTF.
    normal_image = bpy.data.images.new(
        "TEXTURA_NORMAL_COURO_512".replace(" ", "_"),
        width=size, height=size, alpha=True
    )
    heights = []
    for y in range(size):
        for x in range(size):
            # Padrão fino e repetitivo de pequenas covinhas de couro.
            v = (
                math.sin(x * 0.48) * math.sin(y * 0.48)
                + 0.45 * math.sin(x * 1.13 + y * 0.31)
                + 0.35 * math.cos(y * 1.27 - x * 0.23)
            )
            heights.append(v)

    normal_pixels = array("f")
    strength = 0.34
    for y in range(size):
        ym = (y - 1) % size
        yp = (y + 1) % size
        for x in range(size):
            xm = (x - 1) % size
            xp = (x + 1) % size
            dx = (heights[y * size + xp] - heights[y * size + xm]) * strength
            dy = (heights[yp * size + x] - heights[ym * size + x]) * strength
            nx, ny, nz = -dx, -dy, 1.0
            length = math.sqrt(nx * nx + ny * ny + nz * nz)
            nx, ny, nz = nx / length, ny / length, nz / length
            normal_pixels.extend((
                nx * 0.5 + 0.5,
                ny * 0.5 + 0.5,
                nz * 0.5 + 0.5,
                1.0
            ))

    normal_image.pixels.foreach_set(normal_pixels)
    normal_image.pack()

    normal_tex = nodes.new("ShaderNodeTexImage")
    normal_tex.location = (-420, -180)
    normal_tex.image = normal_image
    normal_tex.interpolation = "Linear"
    normal_tex.image.colorspace_settings.name = "Non-Color"
    normal_tex.label = "Grãos em relevo"

    normal_map = nodes.new("ShaderNodeNormalMap")
    normal_map.location = (120, -100)
    normal_map.inputs["Strength"].default_value = 0.65

    links.new(uv.outputs["UV"], normal_tex.inputs["Vector"])
    links.new(normal_tex.outputs["Color"], normal_map.inputs["Color"])
    links.new(normal_map.outputs["Normal"], principled.inputs["Normal"])
    links.new(principled.outputs["BSDF"], output.inputs["Surface"])

    return mat

def make_seam_material():
    mat = bpy.data.materials.new("Borracha preta dos canais")
    mat.diffuse_color = (0.012, 0.009, 0.007, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.006, 0.004, 1)
    bsdf.inputs["Roughness"].default_value = 0.82
    return mat


leather = make_leather_material()
rubber = make_seam_material()

# ------------------------------------------------------------
# Corpo esférico
# ------------------------------------------------------------
radius = 1.0
bpy.ops.mesh.primitive_uv_sphere_add(
    segments=96,
    ring_count=64,
    radius=radius,
    location=(0, 0, 0)
)
ball = bpy.context.object
ball.name = "Bola de Basquete"
ball.data.materials.append(leather)
if not ball.data.uv_layers:
    ball.data.uv_layers.new(name="UVMap")

for polygon in ball.data.polygons:
    polygon.use_smooth = True

# Pequeno bevel visual não é necessário numa esfera; a alta resolução
# mantém a silhueta redonda e limpa.

# ------------------------------------------------------------
# Canais curvos da bola
# São curvas sobre a superfície, levemente elevadas para ficarem visíveis.
# ------------------------------------------------------------
def add_surface_curve(name, points, bevel_depth=0.012):
    curve_data = bpy.data.curves.new(name + " - curva", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 24
    curve_data.bevel_depth = bevel_depth
    curve_data.bevel_resolution = 4
    spline = curve_data.splines.new("POLY")
    spline.points.add(len(points) - 1)

    for i, point in enumerate(points):
        # Elevação mínima evita cintilação/interseção com a esfera.
        p = point.normalized() * (radius + 0.006)
        spline.points[i].co = (p.x, p.y, p.z, 1)

    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(rubber)
    return obj


def great_circle_points(normal, count=220):
    normal = Vector(normal).normalized()
    helper = Vector((0, 0, 1))
    if abs(normal.dot(helper)) > 0.95:
        helper = Vector((0, 1, 0))
    axis_a = normal.cross(helper).normalized()
    axis_b = normal.cross(axis_a).normalized()

    points = []
    for i in range(count):
        angle = (2.0 * math.pi * i) / count
        p = axis_a * math.cos(angle) + axis_b * math.sin(angle)
        points.append(p * radius)
    return points


# Um canal ao redor do "equador" e dois canais cruzados.
add_surface_curve("Canal circular central", great_circle_points((0, 0, 1)))
add_surface_curve("Canal longitudinal A", great_circle_points((1, 0, 0)))
add_surface_curve("Canal longitudinal B", great_circle_points((0, 1, 0)))

# ------------------------------------------------------------
# Câmera e iluminação de estúdio
# ------------------------------------------------------------
def point_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


bpy.ops.object.camera_add(location=(3.4, -4.8, 2.7))
camera = bpy.context.object
camera.name = "Camera - apresentação"
camera.data.lens = 55
point_at(camera, (0, 0, 0))
bpy.context.scene.camera = camera


def add_area_light(name, location, energy, size, color):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    light.data.color = color
    point_at(light, (0, 0, 0))
    return light


add_area_light("Luz principal suave", (2.5, -3.5, 4.2), 520, 4.0, (1.0, 0.82, 0.65))
add_area_light("Preenchimento frontal", (-3.5, -2.0, 1.2), 300, 3.5, (0.72, 0.82, 1.0))
add_area_light("Recorte traseiro", (1.0, 3.0, 2.8), 430, 3.0, (1.0, 0.48, 0.22))

# ------------------------------------------------------------
# Configuração de renderização
# ------------------------------------------------------------
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1000
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = True

# Fundo do viewport em cinza neutro e objeto selecionado.
scene.world.color = (0.08, 0.08, 0.08)
bpy.context.view_layer.objects.active = ball
ball.select_set(True)

# Organizar a visualização inicial para o objeto aparecer bem enquadrado.
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        area.spaces.active.region_3d.view_distance = 3.6
        area.spaces.active.region_3d.view_location = (0, 0, 0)

print("Bola de basquete criada com couro procedural, canais pretos, câmera e iluminação.")
print("O script não salva nem exporta arquivos automaticamente.")
