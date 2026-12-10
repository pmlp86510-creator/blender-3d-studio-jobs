import bpy
import math
from mathutils import Vector

# ============================================================
# CACHORRO ESTILIZADO ANDANDO - Blender (bpy)
# Modelo 3D de complexidade intermediaria com animacao em loop.
# O cachorro olha para a direita (+X).
# ============================================================

# Limpar a cena inicial
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# Remover materiais antigos
for material in bpy.data.materials:
    if material.users == 0:
        bpy.data.materials.remove(material)

# ---------- Materiais ----------
def make_material(name, color, roughness=0.72):
    mat = bpy.data.materials.new(name=name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
    return mat

fur = make_material("Caramelo", (0.55, 0.27, 0.10))
fur_light = make_material("Caramelo claro", (0.78, 0.48, 0.23))
cream = make_material("Creme", (0.91, 0.78, 0.58))
dark = make_material("Marrom escuro", (0.12, 0.055, 0.025))
black = make_material("Olhos e nariz", (0.018, 0.012, 0.009), 0.28)
inner_ear = make_material("Interior das orelhas", (0.30, 0.09, 0.07))
ground_mat = make_material("Chao neutro", (0.16, 0.19, 0.22))

# ---------- Funcoes de modelagem ----------
def smooth(obj):
    if obj.type == "MESH":
        for poly in obj.data.polygons:
            poly.use_smooth = True
    return obj

def uv_sphere(name, location, scale, material, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=24, ring_count=16, location=location
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(material)
    smooth(obj)
    if parent:
        obj.parent = parent
    return obj

def make_pivot(name, location, parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    if parent:
        obj.parent = parent
    return obj

def cylinder_between(name, start, end, radius, material, parent=None, radius2=None):
    start_v = Vector(start)
    end_v = Vector(end)
    direction = end_v - start_v
    midpoint = (start_v + end_v) / 2
    bpy.ops.mesh.primitive_cone_add(
        vertices=20,
        radius1=radius,
        radius2=radius if radius2 is None else radius2,
        depth=direction.length,
        location=midpoint
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    obj.data.materials.append(material)
    smooth(obj)
    if parent:
        obj.parent = parent
    return obj

# ---------- Corpo principal ----------
body = uv_sphere("Corpo", (0, 0, 1.02), (0.92, 0.34, 0.43), fur)
chest = uv_sphere("Peito", (0.58, 0, 1.08), (0.43, 0.35, 0.43), fur_light)
belly = uv_sphere("Parte inferior clara", (-0.02, 0, 0.78), (0.56, 0.29, 0.16), cream)

# Pescoço e cabeça
neck = uv_sphere("Pescoco", (0.72, 0, 1.30), (0.30, 0.29, 0.39), fur)
head_pivot = make_pivot("Pivo da cabeca", (0.83, 0, 1.48))
head = uv_sphere("Cabeca", (0.18, 0, 0.13), (0.43, 0.34, 0.39), fur, head_pivot)
muzzle = uv_sphere("Focinho", (0.49, -0.005, -0.015), (0.29, 0.245, 0.20), cream, head_pivot)
nose = uv_sphere("Nariz", (0.735, -0.005, 0.015), (0.105, 0.14, 0.105), black, head_pivot)
lower_muzzle = uv_sphere("Queixo", (0.48, 0, -0.13), (0.22, 0.20, 0.09), cream, head_pivot)

# Boca discreta
mouth = cylinder_between(
    "Linha da boca", (0.58, -0.205, -0.105), (0.72, -0.18, -0.10),
    0.012, dark, head_pivot
)

# Olhos dos dois lados
for side, label in [(-1, "perto"), (1, "longe")]:
    uv_sphere(
        "Olho " + label,
        (0.34, side * 0.292, 0.235),
        (0.052, 0.035, 0.065),
        black,
        head_pivot
    )
    uv_sphere(
        "Brilho do olho " + label,
        (0.355, side * 0.322, 0.258),
        (0.015, 0.012, 0.018),
        cream,
        head_pivot
    )

# Orelhas caidas, uma de cada lado
for side, label in [(-1, "perto"), (1, "longe")]:
    ear = uv_sphere(
        "Orelha " + label,
        (-0.005, side * 0.275, 0.34),
        (0.17, 0.105, 0.31),
        dark,
        head_pivot
    )
    ear.rotation_euler[1] = -0.28
    ear.rotation_euler[0] = side * 0.12
    inner = uv_sphere(
        "Interior orelha " + label,
        (0.025, side * 0.345, 0.34),
        (0.105, 0.025, 0.22),
        inner_ear,
        head_pivot
    )
    inner.rotation_euler[1] = -0.28

# Mancha clara no peito
bib = uv_sphere("Mancha do peito", (0.79, -0.245, 1.10), (0.20, 0.055, 0.28), cream)

# ---------- Pernas articuladas ----------
# Cada perna tem um objeto-pivo animado e volumes ligados a ele.
leg_pivots = {}

leg_specs = [
    ("Dianteira perto", 0.56, -0.235, "front_near"),
    ("Dianteira longe", 0.56,  0.235, "front_far"),
    ("Traseira perto", -0.57, -0.235, "back_near"),
    ("Traseira longe", -0.57,  0.235, "back_far"),
]

for label, x, y, key in leg_specs:
    hip_z = 0.91 if "Dianteira" in label else 0.90
    pivot = make_pivot("Pivo " + label, (x, y, hip_z))
    leg_pivots[key] = pivot

    # Coxa arredondada e canela levemente afunilada
    uv_sphere(
        "Coxa " + label, (0, 0, -0.20), (0.19, 0.16, 0.27),
        fur_light if "Dianteira" in label else fur, pivot
    )
    cylinder_between(
        "Perna " + label, (0, 0, -0.18), (0.015, 0, -0.65),
        0.125, fur, pivot, radius2=0.085
    )
    uv_sphere(
        "Pata " + label, (0.105, -0.005, -0.68),
        (0.205, 0.145, 0.12), cream, pivot
    )
    # Pequenas linhas das unhas
    for toe in [-0.07, 0.0, 0.07]:
        uv_sphere(
            "Unha " + label, (0.245, toe, -0.695),
            (0.025, 0.018, 0.018), dark, pivot
        )

# ---------- Cauda articulada ----------
tail_pivot = make_pivot("Pivo da cauda", (-0.83, 0, 1.22))
tail_base = uv_sphere("Base da cauda", (-0.19, 0, 0.06), (0.22, 0.16, 0.17), fur, tail_pivot)
tail_mid = cylinder_between(
    "Cauda", (-0.18, 0, 0.06), (-0.60, 0, 0.38),
    0.12, fur_light, tail_pivot, radius2=0.075
)
tail_tip = uv_sphere("Ponta da cauda", (-0.62, 0, 0.39), (0.13, 0.12, 0.13), fur_light, tail_pivot)

# ---------- Animacao de caminhada em loop ----------
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 24
scene.render.fps = 24

def add_loop_animation(obj, data_path, index, keys):
    for frame, value in keys:
        if data_path == "rotation_euler":
            obj.rotation_euler[index] = value
        elif data_path == "location":
            obj.location[index] = value
        obj.keyframe_insert(data_path=data_path, index=index, frame=frame)
    if obj.animation_data and obj.animation_data.action:
        action = obj.animation_data.action
        for fcurve in action.fcurves:
            if fcurve.data_path == data_path and fcurve.array_index == index:
                modifier = fcurve.modifiers.new(type="CYCLES")
                modifier.mode_before = "REPEAT"
                modifier.mode_after = "REPEAT"

# Pernas em pares diagonais: frente perto + tras longe, depois o inverso.
swing = 0.48
leg_patterns = {
    "front_near": [(1, -swing), (7, 0), (13, swing), (19, 0), (25, -swing)],
    "back_far":   [(1, swing), (7, 0), (13, -swing), (19, 0), (25, swing)],
    "front_far":  [(1, swing), (7, 0), (13, -swing), (19, 0), (25, swing)],
    "back_near":  [(1, -swing), (7, 0), (13, swing), (19, 0), (25, -swing)],
}
for key, pattern in leg_patterns.items():
    pivot = leg_pivots[key]
    add_loop_animation(pivot, "rotation_euler", 1, pattern)

# Movimento suave do corpo para dar peso aos passos
base_z = body.location.z
add_loop_animation(
    body, "location", 2,
    [(1, base_z), (7, base_z + 0.045), (13, base_z),
     (19, base_z + 0.045), (25, base_z)]
)
# Sincronizar o peito, pescoco e barriga com o corpo
for obj in [chest, neck, belly, bib]:
    add_loop_animation(
        obj, "location", 2,
        [(1, obj.location.z), (7, obj.location.z + 0.045),
         (13, obj.location.z), (19, obj.location.z + 0.045),
         (25, obj.location.z)]
    )

# Cabeca acompanha o movimento com leve balanco
add_loop_animation(
    head_pivot, "rotation_euler", 1,
    [(1, -0.025), (7, 0.035), (13, -0.025), (19, 0.035), (25, -0.025)]
)
# Cauda abana de um lado para o outro
add_loop_animation(
    tail_pivot, "rotation_euler", 1,
    [(1, -0.30), (7, 0.30), (13, -0.30), (19, 0.30), (25, -0.30)]
)

# Interpolacao suave
for obj in [*leg_pivots.values(), body, head_pivot, tail_pivot]:
    if obj.animation_data and obj.animation_data.action:
        for fcurve in obj.animation_data.action.fcurves:
            for keyframe in fcurve.keyframe_points:
                keyframe.interpolation = "BEZIER"

# ---------- Chao ----------
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.035))
floor = bpy.context.object
floor.name = "Chao"
floor.data.materials.append(ground_mat)

# ---------- Iluminacao ----------
world = scene.world
if world:
    world.color = (0.20, 0.20, 0.20)

bpy.ops.object.light_add(type="AREA", location=(1.5, -4.0, 5.5))
key_light = bpy.context.object
key_light.name = "Luz principal"
key_light.data.energy = 520
key_light.data.shape = "DISK"
key_light.data.size = 4.0
key_light.rotation_euler = (math.radians(25), 0, math.radians(-18))

bpy.ops.object.light_add(type="AREA", location=(-3.0, 2.5, 3.5))
fill_light = bpy.context.object
fill_light.name = "Luz de preenchimento"
fill_light.data.energy = 300
fill_light.data.size = 3.5
fill_light.rotation_euler = (math.radians(25), 0, math.radians(145))

# ---------- Camera ----------
bpy.ops.object.camera_add(location=(3.6, -6.8, 2.8))
camera = bpy.context.object
camera.name = "Camera do cachorro"
target = Vector((0.0, 0.0, 0.95))
direction = target - camera.location
camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
camera.data.type = "ORTHO"
camera.data.ortho_scale = 4.4
scene.camera = camera

# Ajustes de visualizacao e render
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 900
scene.render.resolution_y = 700
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"

# Iniciar em um quadro que mostra uma pose de caminhada
scene.frame_set(1)

# Selecionar o corpo para facilitar a visualizacao no Blender
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
bpy.context.view_layer.objects.active = body
