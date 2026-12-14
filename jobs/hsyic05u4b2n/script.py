import bpy
import math
from mathutils import Vector

# Limpa a cena inicial
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

# Garante fundo preto no mundo
world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    bg.inputs["Strength"].default_value = 1.0

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 120


def set_smooth(obj):
    if obj.type != "MESH" or not obj.data:
        return
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.update()


def create_solid_material(name, hex_color, roughness=0.45, metallic=0.0, specular=0.4):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)

    hex_clean = hex_color.lstrip("#")
    r = int(hex_clean[0:2], 16) / 255.0
    g = int(hex_clean[2:4], 16) / 255.0
    b = int(hex_clean[4:6], 16) / 255.0

    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def assign_material(obj, mat):
    if obj.type != "MESH" or not obj.data:
        return
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def add_uv_box_projection(obj, scale=1.0):
    if obj.type != "MESH" or not obj.data:
        return
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data
    verts = mesh.vertices

    for poly in mesh.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop_idx in poly.loop_indices:
            v = verts[mesh.loops[loop_idx].vertex_index].co
            if az >= ax and az >= ay:
                u, w = v.x * scale, v.y * scale
            elif ax >= ay and ax >= az:
                u, w = v.y * scale, v.z * scale
            else:
                u, w = v.x * scale, v.z * scale
            uv_layer[loop_idx].uv = (u + 0.5, w + 0.5)


def make_part(
    name,
    prim="SPHERE",
    location=(0.0, 0.0, 0.0),
    rotation=(0.0, 0.0, 0.0),
    scale=(1.0, 1.0, 1.0),
    mat=None,
    subsurf=2,
    smooth=True,
    uv_scale=1.0,
):
    if prim == "SPHERE":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=location)
    elif prim == "CYLINDER":
        bpy.ops.mesh.primitive_cylinder_add(vertices=28, location=location)
    elif prim == "CUBE":
        bpy.ops.mesh.primitive_cube_add(location=location)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=location)

    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = rotation
    obj.scale = scale

    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    if subsurf > 0:
        mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
        bpy.ops.object.modifier_apply(modifier=mod.name)

    if smooth:
        set_smooth(obj)

    add_uv_box_projection(obj, scale=uv_scale)

    if mat is not None:
        assign_material(obj, mat)

    return obj


# Materiais estilizados (sem texturas procedurais)
mat_fur = create_solid_material("Macaco_Pelo_Marrom", "#8E542B", roughness=0.55)
mat_belly = create_solid_material("Macaco_Barriga_Clara", "#E6BE8A", roughness=0.50)
mat_face = create_solid_material("Macaco_Rosto_Bege", "#DFB382", roughness=0.45)
mat_eye_white = create_solid_material("Macaco_Olho_Branco", "#F7F7F7", roughness=0.15)
mat_eye_pupil = create_solid_material("Macaco_Pupila_Escura", "#161210", roughness=0.08)
mat_mouth = create_solid_material("Macaco_Boca_Escura", "#6E3328", roughness=0.40)
mat_line = create_solid_material("Linha_Animada", "#FFD24C", roughness=0.25, specular=0.6)

# Objeto vazio central para girar o modelo em todos os lados com quadros-chave
pivot = bpy.data.objects.new("Macaco_Raiz", None)
scene.collection.objects.link(pivot)
pivot.location = (0.0, 0.0, 0.0)


def attach(obj):
    obj.parent = pivot


# Tronco e barriga estilizada (sem piso/pedestal)
torso = make_part(
    "Tronco",
    prim="SPHERE",
    location=(0.0, 0.0, -0.32),
    rotation=(0.06, 0.0, 0.0),
    scale=(0.38, 0.34, 0.46),
    mat=mat_fur,
    subsurf=2,
)
attach(torso)

belly = make_part(
    "Barriga",
    prim="SPHERE",
    location=(0.0, 0.14, -0.34),
    rotation=(0.05, 0.0, 0.0),
    scale=(0.27, 0.24, 0.35),
    mat=mat_belly,
    subsurf=2,
)
attach(belly)

# Cabeça e topete
head = make_part(
    "Cabeca",
    prim="SPHERE",
    location=(0.0, 0.02, 0.34),
    rotation=(0.0, 0.0, 0.0),
    scale=(0.43, 0.41, 0.40),
    mat=mat_fur,
    subsurf=2,
)
attach(head)

for name, loc, rot, sc in [
    ("Topete_Centro", (0.0, 0.03, 0.75), (-0.25, 0.0, 0.0), (0.08, 0.10, 0.14)),
    ("Topete_Esq", (0.10, 0.01, 0.72), (-0.2, -0.3, 0.0), (0.06, 0.08, 0.11)),
    ("Topete_Dir", (-0.10, 0.01, 0.72), (-0.2, 0.3, 0.0), (0.06, 0.08, 0.11)),
]:
    t = make_part(name, prim="SPHERE", location=loc, rotation=rot, scale=sc, mat=mat_fur, subsurf=1)
    attach(t)

# Máscara facial, focinho e boca
face_mask = make_part(
    "Mascara_Rosto",
    prim="SPHERE",
    location=(0.0, 0.25, 0.31),
    scale=(0.30, 0.22, 0.27),
    mat=mat_face,
    subsurf=2,
)
attach(face_mask)

muzzle = make_part(
    "Focinho",
    prim="SPHERE",
    location=(0.0, 0.37, 0.24),
    scale=(0.21, 0.15, 0.14),
    mat=mat_face,
    subsurf=2,
)
attach(muzzle)

for name, x_val in [("Narina_Esq", 0.05), ("Narina_Dir", -0.05)]:
    n_obj = make_part(
        name,
        prim="SPHERE",
        location=(x_val, 0.50, 0.27),
        scale=(0.022, 0.015, 0.022),
        mat=mat_mouth,
        subsurf=1,
    )
    attach(n_obj)

smile = make_part(
    "Boca_Sorriso",
    prim="SPHERE",
    location=(0.0, 0.48, 0.18),
    rotation=(0.15, 0.0, 0.0),
    scale=(0.13, 0.035, 0.025),
    mat=mat_mouth,
    subsurf=1,
)
attach(smile)

# Olhos grandes estilizados
for side, sign in [("Esq", 1.0), ("Dir", -1.0)]:
    x_pos = 0.13 * sign
    attach(
        make_part(
            f"Olho_Branco_{side}",
            prim="SPHERE",
            location=(x_pos, 0.36, 0.38),
            scale=(0.095, 0.085, 0.105),
            mat=mat_eye_white,
            subsurf=2,
        )
    )
    attach(
        make_part(
            f"Pupila_{side}",
            prim="SPHERE",
            location=(x_pos + 0.01 * sign, 0.43, 0.38),
            scale=(0.052, 0.04, 0.062),
            mat=mat_eye_pupil,
            subsurf=2,
        )
    )
    attach(
        make_part(
            f"Brilho_Olho_{side}",
            prim="SPHERE",
            location=(x_pos + 0.025 * sign, 0.46, 0.41),
            scale=(0.018, 0.015, 0.018),
            mat=mat_eye_white,
            subsurf=1,
        )
    )

# Orelhas grandes e arredondadas
for side, sign in [("Esq", 1.0), ("Dir", -1.0)]:
    attach(
        make_part(
            f"Orelha_Externa_{side}",
            prim="SPHERE",
            location=(0.45 * sign, 0.01, 0.35),
            rotation=(0.0, -0.35 * sign, 0.0),
            scale=(0.09, 0.16, 0.18),
            mat=mat_fur,
            subsurf=2,
        )
    )
    attach(
        make_part(
            f"Orelha_Interna_{side}",
            prim="SPHERE",
            location=(0.47 * sign, 0.01, 0.35),
            rotation=(0.0, -0.35 * sign, 0.0),
            scale=(0.055, 0.11, 0.13),
            mat=mat_face,
            subsurf=2,
        )
    )

# Braços e mãos
for side, sign in [("Esq", 1.0), ("Dir", -1.0)]:
    attach(
        make_part(
            f"Braco_Superior_{side}",
            prim="SPHERE",
            location=(0.42 * sign, 0.0, -0.18),
            rotation=(0.0, -0.32 * sign, 0.0),
            scale=(0.115, 0.115, 0.22),
            mat=mat_fur,
            subsurf=2,
        )
    )
    attach(
        make_part(
            f"Antebraco_{side}",
            prim="SPHERE",
            location=(0.51 * sign, 0.03, -0.44),
            rotation=(0.15, -0.18 * sign, 0.0),
            scale=(0.10, 0.10, 0.20),
            mat=mat_fur,
            subsurf=2,
        )
    )
    attach(
        make_part(
            f"Mao_{side}",
            prim="SPHERE",
            location=(0.54 * sign, 0.05, -0.64),
            scale=(0.095, 0.085, 0.095),
            mat=mat_face,
            subsurf=2,
        )
    )

# Pernas e pés
for side, sign in [("Esq", 1.0), ("Dir", -1.0)]:
    attach(
        make_part(
            f"Coxa_{side}",
            prim="SPHERE",
            location=(0.20 * sign, 0.02, -0.64),
            rotation=(0.12, -0.08 * sign, 0.0),
            scale=(0.13, 0.14, 0.18),
            mat=mat_fur,
            subsurf=2,
        )
    )
    attach(
        make_part(
            f"Pe_{side}",
            prim="SPHERE",
            location=(0.21 * sign, 0.08, -0.80),
            scale=(0.115, 0.18, 0.075),
            mat=mat_face,
            subsurf=2,
        )
    )

# Cauda curva nas costas
tail_points = [
    (0.0, -0.32, -0.46),
    (0.0, -0.48, -0.36),
    (0.0, -0.56, -0.18),
    (0.0, -0.50, 0.00),
    (0.0, -0.36, 0.12),
    (0.0, -0.24, 0.18),
]
for idx, pt in enumerate(tail_points):
    rad = max(0.045, 0.085 - idx * 0.007)
    attach(
        make_part(
            f"Cauda_Segmento_{idx+1}",
            prim="SPHERE",
            location=pt,
            rotation=(0.4 * idx * 0.2, 0.0, 0.0),
            scale=(rad, rad, rad * 1.35),
            mat=mat_fur,
            subsurf=2,
        )
    )

# Animação de linha em espiral/onda ao redor do macaco com quadros-chave
curve_data = bpy.data.curves.new(name="Linha_Animada_Curva", type="CURVE")
curve_data.dimensions = "3D"
curve_data.resolution_u = 16
curve_data.bevel_depth = 0.016
curve_data.bevel_resolution = 6
curve_data.use_fill_caps = True

spline = curve_data.splines.new("BEZIER")
num_pts = 28
spline.bezier_points.add(num_pts - 1)

for i, bp in enumerate(spline.bezier_points):
    t = i / (num_pts - 1)
    angle = t * math.pi * 3.0
    radius = 0.78 + 0.12 * math.sin(t * math.pi * 2.0)
    x = radius * math.cos(angle)
    y = radius * math.sin(angle)
    z = -0.85 + t * 1.72
    bp.co = (x, y, z)
    bp.handle_left_type = "AUTO"
    bp.handle_right_type = "AUTO"

line_obj = bpy.data.objects.new("Linha_Animada", curve_data)
scene.collection.objects.link(line_obj)
line_obj.data.materials.append(mat_line)

# Quadros-chave da linha crescendo/percorrendo e do giro do conjunto
curve_data.bevel_factor_start = 0.0
curve_data.bevel_factor_end = 0.0
curve_data.keyframe_insert(data_path="bevel_factor_end", frame=1)
curve_data.keyframe_insert(data_path="bevel_factor_start", frame=1)

curve_data.bevel_factor_end = 1.0
curve_data.bevel_factor_start = 0.0
curve_data.keyframe_insert(data_path="bevel_factor_end", frame=70)
curve_data.keyframe_insert(data_path="bevel_factor_start", frame=70)

curve_data.bevel_factor_end = 1.0
curve_data.bevel_factor_start = 1.0
curve_data.keyframe_insert(data_path="bevel_factor_end", frame=120)
curve_data.keyframe_insert(data_path="bevel_factor_start", frame=120)

pivot.rotation_euler = (0.0, 0.0, 0.0)
pivot.keyframe_insert(data_path="rotation_euler", frame=1)

pivot.rotation_euler = (0.0, 0.0, math.pi * 2.0)
pivot.keyframe_insert(data_path="rotation_euler", frame=120)

for fcurve in pivot.animation_data.action.fcurves:
    for kp in fcurve.keyframe_points:
        kp.interpolation = "LINEAR"

# Iluminação equilibrada para inspeção em todos os lados
bpy.ops.object.light_add(type="AREA", location=(2.8, -3.2, 2.6))
key_light = bpy.context.active_object
key_light.name = "Luz_Principal"
key_light.data.energy = 260.0
key_light.data.size = 2.2
key_light.rotation_euler = (math.radians(52), 0.0, math.radians(38))

bpy.ops.object.light_add(type="AREA", location=(-3.0, -2.2, 2.0))
fill_light = bpy.context.active_object
fill_light.name = "Luz_Preenchimento"
fill_light.data.energy = 140.0
fill_light.data.size = 2.5
fill_light.rotation_euler = (math.radians(58), 0.0, math.radians(-42))

bpy.ops.object.light_add(type="AREA", location=(0.0, 3.4, 2.4))
rim_light = bpy.context.active_object
rim_light.name = "Luz_Traseira"
rim_light.data.energy = 190.0
rim_light.data.size = 2.4
rim_light.rotation_euler = (math.radians(55), 0.0, math.radians(180))

# Câmera posicionada de frente e levemente elevada
bpy.ops.object.camera_add(location=(0.0, -3.6, 0.45))
cam = bpy.context.active_object
cam.name = "Camera_Principal"
direction = Vector((0.0, 0.0, -0.05)) - cam.location
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
