import bpy
import math

# CACHORRO 3D - modelo aprimorado
# Apenas o cachorro: sem piso, cenario, camera ou luzes adicionais.
# Blender 4.2+

# Limpar a cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def make_mat(name, color, roughness=0.72):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = roughness
    return mat

fur = make_mat("Pelagem dourada", (0.58, 0.32, 0.13), 0.82)
cream = make_mat("Pelagem clara", (0.76, 0.57, 0.34), 0.85)
dark = make_mat("Nariz e boca", (0.018, 0.012, 0.009), 0.28)
eye_mat = make_mat("Olhos", (0.012, 0.008, 0.006), 0.16)
glint_mat = make_mat("Reflexo dos olhos", (1.0, 0.88, 0.68), 0.18)

organic_parts = []

def sphere(name, location, scale, rotation=(0, 0, 0), collection=organic_parts):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=40, ring_count=28, location=location
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.rotation_euler = rotation
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    collection.append(obj)
    return obj

# Corpo e peito: volumes sobrepostos que serao fundidos numa unica superficie
sphere("Tronco", (-0.12, 0, 1.38), (1.05, 0.39, 0.43))
sphere("Peito", (0.56, 0, 1.42), (0.50, 0.42, 0.50))
sphere("Garupa", (-0.78, 0, 1.39), (0.48, 0.39, 0.42))
sphere("Parte inferior do peito", (0.43, 0, 1.19), (0.40, 0.33, 0.28))

# Pescoço e cabeca
sphere("Pescoco", (0.82, 0, 1.64), (0.42, 0.34, 0.46), (0, -0.30, 0))
sphere("Craneo", (1.12, 0, 1.91), (0.43, 0.34, 0.37))
sphere("Bochechas", (1.27, 0, 1.78), (0.34, 0.30, 0.26))
sphere("Focinho", (1.52, 0, 1.78), (0.39, 0.235, 0.18), (0, 0.05, 0))
sphere("Maxilar inferior", (1.49, 0, 1.665), (0.30, 0.205, 0.095))

# Orelhas caidas integradas ao cranio
for side in (-1, 1):
    sphere("Base da orelha", (1.00, side*0.235, 2.10),
           (0.18, 0.14, 0.22), (0, -0.20, side*0.08))
    sphere("Orelha", (0.91, side*0.29, 1.96),
           (0.14, 0.105, 0.29), (0, -0.28, side*0.10))
    sphere("Ponta da orelha", (0.82, side*0.30, 1.77),
           (0.115, 0.085, 0.16), (0, -0.20, side*0.08))

# Quatro patas com articulacoes e pes alongados
for x, front in ((0.52, True), (-0.76, False)):
    for side in (-1, 1):
        y = side * 0.245
        if front:
            sphere("Ombro", (x, y, 1.17), (0.23, 0.19, 0.34))
            sphere("Pata dianteira superior", (x+0.015, y, 0.88),
                   (0.15, 0.135, 0.32))
            sphere("Pata dianteira inferior", (x+0.035, y, 0.52),
                   (0.105, 0.105, 0.27))
            sphere("Pe dianteiro", (x+0.12, y, 0.18),
                   (0.205, 0.145, 0.115))
        else:
            sphere("Coxa", (x, y, 1.12), (0.27, 0.21, 0.37),
                   (0, -0.16, 0))
            sphere("Articulacao traseira", (x+0.10, y, 0.82),
                   (0.17, 0.15, 0.24))
            sphere("Pata traseira inferior", (x+0.14, y, 0.50),
                   (0.105, 0.105, 0.26))
            sphere("Pe traseiro", (x+0.22, y, 0.18),
                   (0.205, 0.145, 0.115))

# Cauda curta e curva
sphere("Base da cauda", (-1.02, 0, 1.53), (0.22, 0.16, 0.17), (0, 0.25, 0))
sphere("Cauda", (-1.19, 0, 1.64), (0.20, 0.13, 0.13), (0, 0.52, 0))
sphere("Ponta da cauda", (-1.32, 0, 1.74), (0.14, 0.10, 0.105), (0, 0.70, 0))

# Unir os volumes organicos numa unica malha continua
bpy.ops.object.select_all(action="DESELECT")
for obj in organic_parts:
    obj.select_set(True)
bpy.context.view_layer.objects.active = organic_parts[0]
bpy.ops.object.join()
dog = bpy.context.object
dog.name = "CACHORRO_CORPO_UNICO"

remesh = dog.modifiers.new("Fusao das formas", "REMESH")
remesh.mode = "VOXEL"
remesh.voxel_size = 0.016
bpy.ops.object.modifier_apply(modifier=remesh.name)

smooth = dog.modifiers.new("Suavizar anatomia", "SMOOTH")
smooth.factor = 1.25
smooth.iterations = 7
bpy.ops.object.modifier_apply(modifier=smooth.name)

sub = dog.modifiers.new("Suavizacao final", "SUBSURF")
sub.levels = 1
sub.render_levels = 1

dog.data.materials.clear()
dog.data.materials.append(fur)
for face in dog.data.polygons:
    face.use_smooth = True

# Detalhes do rosto, mantidos separados apenas para preservar formas pequenas
def detail(name, location, scale, mat, rotation=(0, 0, 0)):
    obj = sphere(name, location, scale, rotation, collection=[])
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj

# Olhos laterais, nariz e pequenos reflexos
for side in (-1, 1):
    detail("Olho", (1.285, side*0.312, 1.985), (0.068, 0.040, 0.073), eye_mat)
    detail("Reflexo do olho", (1.302, side*0.346, 2.012),
           (0.018, 0.011, 0.019), glint_mat)

detail("Nariz", (1.885, 0, 1.80), (0.082, 0.13, 0.078), dark)

# Linha discreta da boca em cada lado
for side in (-1, 1):
    curve = bpy.data.curves.new("Boca", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 0.008
    curve.bevel_resolution = 3
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(2)
    points = [
        (1.80, side*0.09, 1.69),
        (1.67, side*0.19, 1.65),
        (1.49, side*0.22, 1.69)
    ]
    for bp, co in zip(spline.bezier_points, points):
        bp.co = co
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    mouth = bpy.data.objects.new("Linha da boca", curve)
    bpy.context.collection.objects.link(mouth)
    mouth.data.materials.append(dark)

# Selecionar o cachorro como objeto principal
bpy.ops.object.select_all(action="DESELECT")
dog.select_set(True)
bpy.context.view_layer.objects.active = dog
bpy.context.scene.frame_start = 1
bpy.context.scene.frame_end = 48
bpy.context.scene.frame_set(1)

print("Modelo do cachorro criado. Nenhum piso, cenario, camera ou luz foi adicionado.")
