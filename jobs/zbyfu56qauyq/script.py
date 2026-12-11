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
    mat = bpy.data.materials.new("Couro laranja - textura granulada")
    mat.diffuse_color = (0.82, 0.19, 0.025, 1.0)
    mat.use_nodes = True

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    output = nodes.new("ShaderNodeOutputMaterial")
    output.location = (760, 80)

    principled = nodes.new("ShaderNodeBsdfPrincipled")
    principled.location = (500, 80)
    principled.inputs["Roughness"].default_value = 0.68
    principled.inputs["Metallic"].default_value = 0.0
    principled.inputs["Specular IOR Level"].default_value = 0.28

    texcoord = nodes.new("ShaderNodeTexCoord")
    texcoord.location = (-800, 100)

    noise = nodes.new("ShaderNodeTexNoise")
    noise.location = (-570, 180)
    noise.inputs["Scale"].default_value = 185.0
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Roughness"].default_value = 0.72
    links.new(texcoord.outputs["Generated"], noise.inputs["Vector"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-300, 260)
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.24, 0.035, 0.004, 1)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.95, 0.31, 0.045, 1)
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], principled.inputs["Base Color"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (230, -80)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.018
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], principled.inputs["Normal"])

    # Variação sutil de microtextura para um couro esportivo fosco.
    fine = nodes.new("ShaderNodeTexNoise")
    fine.location = (-560, -180)
    fine.inputs["Scale"].default_value = 420.0
    fine.inputs["Detail"].default_value = 2.0
    links.new(texcoord.outputs["Generated"], fine.inputs["Vector"])

    bump2 = nodes.new("ShaderNodeBump")
    bump2.location = (10, -180)
    bump2.inputs["Strength"].default_value = 0.12
    bump2.inputs["Distance"].default_value = 0.006
    links.new(fine.outputs["Fac"], bump2.inputs["Height"])
    links.new(bump.outputs["Normal"], bump2.inputs["Normal"])

    links.new(bump2.outputs["Normal"], principled.inputs["Normal"])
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
