import bpy
import bmesh
import math
import numpy as np
from mathutils import Vector

# ============================================================
# ÔNIBUS RODOVIÁRIO DE DOIS ANDARES — MODELO BASEADO NA REFERÊNCIA
# Execute no Blender 3D Studio. Este script NÃO salva nem exporta.
# A carroceria usa textura de pintura gerada e empacotada no próprio
# Blender; os demais materiais usam a biblioteca MAT do ambiente.
# ============================================================

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
    for block in list(datablocks):
        if block.users == 0:
            datablocks.remove(block)

# ---------- Compatibilidade local com a biblioteca MAT ----------
if "MAT" not in globals():
    class _LocalMAT:
        @staticmethod
        def create(name, preset="plastic", color="#ffffff", roughness=0.4, **kwargs):
            mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
            mat.use_nodes = True
            rgb = tuple(int(color.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            bsdf.inputs["Base Color"].default_value = (*rgb, 1)
            bsdf.inputs["Roughness"].default_value = roughness
            if preset == "metal":
                bsdf.inputs["Metallic"].default_value = 0.75
            mat.diffuse_color = (*rgb, 1)
            return mat

        @staticmethod
        def procedural_texture(name, kind="ruido", **kwargs):
            mat = bpy.data.materials.get(name)
            if not mat:
                return
            nodes = mat.node_tree.nodes
            links = mat.node_tree.links
            noise = nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 85 if kind == "ruido" else 35
            noise.inputs["Detail"].default_value = 3
            bump = nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.16
            bump.inputs["Distance"].default_value = 0.025
            links.new(noise.outputs["Fac"], bump.inputs["Height"])
            links.new(bump.outputs["Normal"], nodes.get("Principled BSDF").inputs["Normal"])

        @staticmethod
        def relief(name, strength=0.3, **kwargs):
            return None

        @staticmethod
        def apply(object_name, material_name):
            obj = bpy.data.objects.get(object_name)
            mat = bpy.data.materials.get(material_name)
            if obj and mat and obj.type == "MESH":
                obj.data.materials.clear()
                obj.data.materials.append(mat)

        @staticmethod
        def bake(pattern="*"):
            return None

        @staticmethod
        def list_presets():
            return ["metal", "plastic", "glass"]

    MAT = _LocalMAT()


def create_material(name, preset="plastic", color="#ffffff", roughness=0.4):
    try:
        MAT.create(name, preset, color=color, roughness=roughness)
    except Exception:
        MAT.create(name, "plastic", color=color, roughness=roughness)
    return bpy.data.materials[name]


def bsdf(mat):
    return mat.node_tree.nodes.get("Principled BSDF")


def set_input(mat, names, value):
    node = bsdf(mat)
    for name in names:
        if name in node.inputs:
            node.inputs[name].default_value = value
            return


def apply_mat(obj, material_name):
    MAT.apply(obj.name, material_name)


def transparent_settings(mat, alpha):
    mat.diffuse_color = (*mat.diffuse_color[:3], alpha)
    try:
        mat.surface_render_method = "DITHERED"
    except Exception:
        try:
            mat.blend_method = "BLEND"
        except Exception:
            pass
    if hasattr(mat, "use_transparency_overlap"):
        mat.use_transparency_overlap = False


# ---------- Materiais ----------
create_material("Prata perolizada", "metal", "#e0e2e6", 0.25)
create_material("Azul da frota", "metal", "#064ea8", 0.23)
create_material("Friso prata", "metal", "#e5e8ec", 0.18)
create_material("Metal escovado", "metal", "#aab0b9", 0.3)
create_material("Cromado", "metal", "#d9dfe5", 0.14)
create_material("Plastico grafite", "plastic", "#111722", 0.32)
create_material("Chassi", "metal", "#171a20", 0.58)
create_material("Borracha", "plastic", "#111216", 0.8)
create_material("Tecido azul", "plastic", "#1554a0", 0.82)
create_material("Tecido azul claro", "plastic", "#3276bd", 0.76)
create_material("Piso interno", "plastic", "#252b36", 0.7)
create_material("Corrimao amarelo", "metal", "#f5bd21", 0.28)
create_material("Faixa vermelha", "plastic", "#d82932", 0.32)
create_material("Faixa branca", "plastic", "#eceff2", 0.3)
create_material("Vidro escuro", "glass", "#080f1d", 0.09)
create_material("Vidro porta", "glass", "#22364c", 0.14)
create_material("Farol branco", "plastic", "#fff3ce", 0.16)
create_material("Lanterna vermelha", "plastic", "#d71022", 0.2)
create_material("Luz ambar", "plastic", "#ff9d13", 0.2)

set_input(bpy.data.materials["Prata perolizada"], ["Metallic"], 0.68)
set_input(bpy.data.materials["Prata perolizada"], ["Coat Weight", "Clearcoat"], 0.35)
set_input(bpy.data.materials["Azul da frota"], ["Metallic"], 0.52)
set_input(bpy.data.materials["Azul da frota"], ["Coat Weight", "Clearcoat"], 0.42)
set_input(bpy.data.materials["Cromado"], ["Metallic"], 0.96)
set_input(bpy.data.materials["Vidro escuro"], ["Metallic"], 0.12)
set_input(bpy.data.materials["Vidro escuro"], ["Transmission Weight", "Transmission"], 0.16)
set_input(bpy.data.materials["Vidro escuro"], ["IOR"], 1.46)
set_input(bpy.data.materials["Vidro escuro"], ["Alpha"], 0.80)
transparent_settings(bpy.data.materials["Vidro escuro"], 0.80)
set_input(bpy.data.materials["Vidro porta"], ["Transmission Weight", "Transmission"], 0.45)
set_input(bpy.data.materials["Vidro porta"], ["Alpha"], 0.48)
transparent_settings(bpy.data.materials["Vidro porta"], 0.48)

for name, color, power in (
    ("Farol branco", (1.0, 0.82, 0.48, 1), 5.0),
    ("Lanterna vermelha", (1.0, 0.005, 0.012, 1), 2.8),
    ("Luz ambar", (1.0, 0.28, 0.015, 1), 3.5),
):
    set_input(bpy.data.materials[name], ["Emission Color", "Emission"], color)
    set_input(bpy.data.materials[name], ["Emission Strength"], power)

for name, kind, relief in (
    ("Borracha", "ruido", 0.35),
    ("Tecido azul", "tecido", 0.22),
    ("Tecido azul claro", "tecido", 0.18),
    ("Metal escovado", "ruido", 0.12),
    ("Piso interno", "ruido", 0.25),
):
    try:
        MAT.procedural_texture(name, kind)
        MAT.relief(name, relief)
    except Exception:
        pass

# ---------- Textura da pintura prata com ondas azuis ----------
W, H = 2048, 1024
u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
z = np.linspace(0.65, 4.02, H, dtype=np.float32)[:, None]
rng = np.random.default_rng(23)
noise = rng.normal(0, 0.009, (H, W)).astype(np.float32)
brush = 0.008 * np.sin(u * math.pi * 850) + 0.004 * np.sin(z * math.pi * 210)
base = 0.84 + noise + brush
pixels = np.ones((H, W, 4), dtype=np.float32)
pixels[:, :, 0] = base * 0.97
pixels[:, :, 1] = base * 0.99
pixels[:, :, 2] = base * 1.035

# Faixa principal crescente e dois filetes fluidos.
centro = 2.43 + 0.14 * np.sin((u * 1.4 - 0.2) * math.pi) + 0.10 * u
largura = 0.14 + 0.065 * np.sin(u * math.pi)
faixa = np.abs(z - centro) < largura
filete1 = np.abs(z - (centro - 0.23 - 0.06 * np.sin(u * 7))) < 0.052
filete2 = np.abs(z - (centro + 0.22)) < 0.032
traseira = (u < 0.29) & (z < 1.47 + 0.40 * np.sin(u / 0.29 * math.pi))
dianteira = (u > 0.855) & (z < 2.52) & (z > 0.78 + (1 - u) * 2.1)
azul = faixa | filete1 | filete2 | traseira | dianteira
pixels[azul, 0] = 0.018 + noise[azul] * 0.2
pixels[azul, 1] = 0.19 + noise[azul] * 0.35
pixels[azul, 2] = 0.58 + noise[azul] * 0.45
pixels[:, :, :3] = np.clip(pixels[:, :, :3], 0, 1)

livery = bpy.data.images.new("Pintura_prata_azul_UV", width=W, height=H, alpha=True)
livery.colorspace_settings.name = "sRGB"
livery.pixels.foreach_set(pixels.ravel())
livery.update()
livery.pack()
del pixels, noise, brush, base, azul, faixa, filete1, filete2, traseira, dianteira

create_material("Pintura texturizada", "metal", "#c9cdd4", 0.25)
paint = bpy.data.materials["Pintura texturizada"]
tex_node = paint.node_tree.nodes.new("ShaderNodeTexImage")
tex_node.name = "Faixas azuis da referencia"
tex_node.label = "Pintura prata com ondas azuis — UV"
tex_node.image = livery
tex_node.interpolation = "Linear"
paint.node_tree.links.new(tex_node.outputs["Color"], bsdf(paint).inputs["Base Color"])
set_input(paint, ["Metallic"], 0.62)
set_input(paint, ["Coat Weight", "Clearcoat"], 0.4)
set_input(paint, ["Coat Roughness", "Clearcoat Roughness"], 0.18)

# ---------- Coleções e utilitários de geometria ----------
for cname in ("Carroceria", "Vidros", "Rodas e chassi", "Interior", "Detalhes", "Iluminacao"):
    coll = bpy.data.collections.new(cname)
    bpy.context.scene.collection.children.link(coll)


def move_to(obj, collection):
    target = bpy.data.collections[collection]
    for coll in list(obj.users_collection):
        coll.objects.unlink(obj)
    target.objects.link(obj)


_box_cache = {}


def box(name, loc, dims, material, bevel=0.025, collection="Detalhes", rotation=None):
    key = tuple(round(float(v), 4) for v in dims) + (round(float(bevel), 4),)
    mesh = _box_cache.get(key)
    if mesh is None:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for vert in bm.verts:
            vert.co.x *= dims[0]
            vert.co.y *= dims[1]
            vert.co.z *= dims[2]
        if bevel > 0:
            bmesh.ops.bevel(
                bm,
                geom=list(bm.edges),
                offset=min(bevel, min(dims) * 0.42),
                segments=3,
                affect="EDGES",
            )
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        mesh = bpy.data.meshes.new(name + "_geometria")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(bpy.data.materials[material])
        _box_cache[key] = mesh
    obj = bpy.data.objects.new(name, mesh)
    bpy.data.collections[collection].objects.link(obj)
    obj.location = loc
    if rotation:
        obj.rotation_euler = rotation
    obj.material_slots[0].link = "OBJECT"
    obj.material_slots[0].material = bpy.data.materials[material]
    return obj


def cylinder(name, loc, radius, depth, material, axis="Z", vertices=48, collection="Detalhes", bevel=0.01):
    rotation = (0, 0, 0)
    if axis == "Y":
        rotation = (math.pi / 2, 0, 0)
    elif axis == "X":
        rotation = (0, math.pi / 2, 0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    move_to(obj, collection)
    apply_mat(obj, material)
    if bevel:
        mod = obj.modifiers.new("Bordas arredondadas", "BEVEL")
        mod.width = bevel
        mod.segments = 3
    for poly in obj.data.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    return obj


def sphere(name, loc, scale, material, collection="Detalhes"):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    move_to(obj, collection)
    apply_mat(obj, material)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def tube(name, points, radius, material, collection="Detalhes", smooth=False):
    data = bpy.data.curves.new(name + "_curva", "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 16
    data.bevel_depth = radius
    data.bevel_resolution = 3
    spline = data.splines.new("BEZIER" if smooth else "POLY")
    if smooth:
        spline.bezier_points.add(len(points) - 1)
        for p, co in zip(spline.bezier_points, points):
            p.co = co
            p.handle_left_type = "AUTO"
            p.handle_right_type = "AUTO"
    else:
        spline.points.add(len(points) - 1)
        for p, co in zip(spline.points, points):
            p.co = (*co, 1)
    obj = bpy.data.objects.new(name, data)
    bpy.data.collections[collection].objects.link(obj)
    data.materials.append(bpy.data.materials[material])
    return obj


def mesh_object(name, vertices, faces, material, collection, uvs=None, smooth=False):
    mesh = bpy.data.meshes.new(name + "_malha")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(bpy.data.materials[material])
    obj = bpy.data.objects.new(name, mesh)
    bpy.data.collections[collection].objects.link(obj)
    if uvs is not None:
        layer = mesh.uv_layers.new(name="UVMap")
        for poly in mesh.polygons:
            for loop_index in poly.loop_indices:
                vertex_index = mesh.loops[loop_index].vertex_index
                layer.data[loop_index].uv = uvs[vertex_index]
    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True
    return obj


def side_y(x, side, offset=0):
    taper = max(0.0, (abs(x) - 5.55) / 0.75)
    return side * (1.275 - 0.055 * min(taper, 1.0) + offset)


def side_surface(name, x0, x1, z0, z1, side, material, collection="Carroceria", textured=False, steps=48):
    vertices, faces, uvs = [], [], []
    for i in range(steps + 1):
        x = x0 + (x1 - x0) * i / steps
        for zz in (z0, z1):
            vertices.append((x, side_y(x, side, 0.008), zz))
            uvs.append(((x + 6.3) / 12.6, (zz - 0.65) / 3.37))
    for i in range(steps):
        a = i * 2
        face = (a, a + 2, a + 3, a + 1)
        faces.append(face if side < 0 else tuple(reversed(face)))
    return mesh_object(name, vertices, faces, material, collection, uvs if textured else None, True)


# ---------- Estrutura principal ----------
box("Piso estrutural inferior", (0, 0, 0.91), (12.15, 2.42, 0.52), "Prata perolizada", 0.15, "Carroceria")
box("Bagageiros e painel inferior", (-0.15, 0, 1.20), (11.95, 2.45, 0.63), "Prata perolizada", 0.09, "Carroceria")
box("Banda entre pavimentos", (-0.12, 0, 2.49), (11.96, 2.43, 0.31), "Prata perolizada", 0.08, "Carroceria")
# Casco do teto em seções: cantos arredondados e extremidades inclinadas.
roof_vertices, roof_faces = [], []
roof_sections = (
    (-6.08, 1.04, 3.63, 3.82),
    (-5.90, 1.20, 3.66, 3.98),
    (-5.55, 1.26, 3.67, 4.04),
    (5.20, 1.26, 3.67, 4.04),
    (5.70, 1.21, 3.64, 3.99),
    (5.97, 1.08, 3.60, 3.82),
)
for x, width, bottom, top in roof_sections:
    ring = (
        (-width + 0.14, bottom), (width - 0.14, bottom),
        (width, bottom + 0.11), (width, top - 0.11),
        (width - 0.12, top), (-width + 0.12, top),
        (-width, top - 0.11), (-width, bottom + 0.11),
    )
    roof_vertices.extend((x, y, zz) for y, zz in ring)
for section in range(len(roof_sections) - 1):
    for j in range(8):
        a = section * 8 + j
        b = section * 8 + (j + 1) % 8
        roof_faces.append((a, b, b + 8, a + 8))
roof_faces.extend((tuple(reversed(range(8))), tuple(range((len(roof_sections) - 1) * 8, len(roof_sections) * 8))))
mesh_object("Teto arredondado", roof_vertices, roof_faces, "Prata perolizada", "Carroceria", smooth=True)
box("Capota dianteira", (5.93, 0, 1.10), (0.58, 2.38, 0.82), "Prata perolizada", 0.16, "Carroceria")
box("Capota traseira", (-6.00, 0, 1.48), (0.43, 2.40, 1.62), "Prata perolizada", 0.13, "Carroceria")

for side, label in ((-1, "direito"), (1, "esquerdo")):
    side_surface("Pintura inferior " + label, -6.08, 5.92, 0.78, 1.53, side, "Pintura texturizada", textured=True)
    side_surface("Pintura central " + label, -6.02, 5.85, 2.33, 2.67, side, "Pintura texturizada", textured=True)
    side_surface("Friso superior " + label, -5.96, 5.77, 3.65, 3.82, side, "Pintura texturizada", textured=True)
    side_surface("Vidros superiores " + label, -5.86, 5.68, 2.68, 3.64, side, "Vidro escuro", "Vidros")
    end_lower = 4.50 if side < 0 else 5.63
    side_surface("Vidros inferiores " + label, -5.65, end_lower, 1.53, 2.33, side, "Vidro escuro", "Vidros")

    for i, x in enumerate(np.linspace(-5.75, 5.58, 15)):
        box("Montante superior %s %02d" % (label, i), (x, side_y(x, side, 0.025), 3.16), (0.052, 0.055, 1.0), "Plastico grafite", 0.012, "Carroceria")
    for i, x in enumerate(np.linspace(-5.55, end_lower, 12)):
        box("Montante inferior %s %02d" % (label, i), (x, side_y(x, side, 0.025), 1.93), (0.05, 0.055, 0.82), "Plastico grafite", 0.01, "Carroceria")

    # Frisos de bagageiro, refletores e pequenos marcadores laterais.
    for zline in (0.90, 1.50):
        tube("Friso lateral %s %.2f" % (label, zline), [(-5.75, side * 1.29, zline), (4.35, side * 1.29, zline)], 0.012, "Friso prata", "Detalhes")
    for i, x in enumerate((-4.8, -3.25, -1.7, -0.15, 1.4, 2.95)):
        box("Refletor vermelho %s %d" % (label, i), (x, side * 1.292, 1.02), (0.24, 0.025, 0.055), "Faixa vermelha", 0.008)
        box("Refletor branco %s %d" % (label, i), (x + 0.36, side * 1.292, 1.02), (0.20, 0.025, 0.045), "Faixa branca", 0.008)
    for i, x in enumerate((-5.72, -2.55, 0.8, 4.48)):
        box("Marcador ambar %s %d" % (label, i), (x, side * 1.302, 0.91), (0.075, 0.035, 0.05), "Luz ambar", 0.012)

# ---------- Para-brisas dianteiros curvos ----------
def front_x(y, zz):
    return 6.27 - 0.105 * (zz - 1.3) - 0.13 * (abs(y) / 1.22) ** 2


def front_glass(name, z0, z1):
    vertices, faces = [], []
    ny, nz = 32, 6
    for j in range(nz + 1):
        zz = z0 + (z1 - z0) * j / nz
        for i in range(ny + 1):
            y = -1.17 + 2.34 * i / ny
            vertices.append((front_x(y, zz), y, zz))
    for j in range(nz):
        for i in range(ny):
            a = j * (ny + 1) + i
            faces.append((a, a + 1, a + ny + 2, a + ny + 1))
    return mesh_object(name, vertices, faces, "Vidro escuro", "Vidros", smooth=True)


front_glass("Para-brisa inferior panoramico", 1.42, 2.56)
front_glass("Para-brisa superior panoramico", 2.68, 3.72)
box("Painel frontal central", (6.13, 0, 2.60), (0.20, 2.36, 0.18), "Plastico grafite", 0.045, "Carroceria")
box("Moldura superior dianteira", (5.94, 0, 3.78), (0.24, 2.34, 0.15), "Plastico grafite", 0.05, "Carroceria")
tube("Divisoria central dos vidros", [(front_x(0, 1.43) + 0.018, 0, 1.43), (front_x(0, 3.71) + 0.018, 0, 3.71)], 0.025, "Plastico grafite", "Carroceria")

# Para-lamas e grade dianteira.
box("Grade dianteira", (6.342, 0, 0.98), (0.035, 1.12, 0.13), "Plastico grafite", 0.035)
box("Para-choque dianteiro", (6.29, 0, 0.70), (0.25, 2.27, 0.18), "Friso prata", 0.065, "Carroceria")
box("Entrada de ar inferior", (6.43, 0, 0.78), (0.025, 0.85, 0.075), "Plastico grafite", 0.025)
for side in (-1, 1):
    sphere("Farol principal %s" % side, (6.30, side * 0.88, 1.24), (0.075, 0.25, 0.105), "Farol branco")
    sphere("Farol auxiliar %s" % side, (6.40, side * 0.87, 0.83), (0.045, 0.13, 0.075), "Farol branco")
    tube("Moldura farol %s" % side, [(6.30, side * 0.58, 1.29), (6.28, side * 0.90, 1.38), (6.23, side * 1.12, 1.30)], 0.025, "Cromado", smooth=True)
for i, y in enumerate((-0.65, -0.32, 0, 0.32, 0.65)):
    sphere("Luz de teto dianteira %d" % i, (5.99, y, 3.86), (0.06, 0.095, 0.035), "Luz ambar")

# Limpadores de para-brisa.
for side in (-1, 1):
    tube("Limpador inferior %s" % side, [(6.30, side * 0.18, 1.47), (6.27, side * 0.58, 1.63), (6.20, side * 0.88, 1.80)], 0.018, "Plastico grafite")
    tube("Limpador superior %s" % side, [(6.04, side * 0.20, 2.74), (6.01, side * 0.53, 2.93), (5.96, side * 0.83, 3.13)], 0.016, "Plastico grafite")

# ---------- Traseira, motor e lanternas ----------
mesh_object(
    "Vidro traseiro superior",
    [(-6.235, -1.10, 2.69), (-6.235, 1.10, 2.69), (-6.17, 1.08, 3.61), (-6.17, -1.08, 3.61)],
    [(0, 1, 2, 3)],
    "Vidro escuro",
    "Vidros",
)
box("Grade do motor", (-6.235, 0, 1.93), (0.045, 1.88, 0.75), "Plastico grafite", 0.08)
for i in range(12):
    box("Aleta grade motor %02d" % i, (-6.27, 0, 1.62 + i * 0.055), (0.035, 1.76, 0.018), "Metal escovado", 0.004)
for side in (-1, 1):
    box("Lanterna vertical %s" % side, (-6.23, side * 1.08, 1.94), (0.11, 0.16, 0.91), "Lanterna vermelha", 0.065)
    for j in range(5):
        box("Filete lanterna %s %d" % (side, j), (-6.30, side * 1.08, 1.61 + j * 0.15), (0.025, 0.13, 0.025), "Farol branco", 0.008)
    box("Refletor traseiro %s" % side, (-6.25, side * 0.84, 0.82), (0.05, 0.22, 0.06), "Lanterna vermelha", 0.015)
    sphere("Luz teto traseira %s" % side, (-6.02, side * 0.66, 3.82), (0.055, 0.10, 0.035), "Luz ambar")
box("Para-choque traseiro", (-6.20, 0, 0.72), (0.25, 2.25, 0.18), "Friso prata", 0.06, "Carroceria")

# Grade lateral do motor, presente nos dois lados.
for side in (-1, 1):
    box("Ventilacao lateral %s" % side, (-5.52, side * 1.30, 1.40), (0.78, 0.04, 0.68), "Plastico grafite", 0.03)
    for i in range(13):
        box("Aleta lateral %s %d" % (side, i), (-5.52, side * 1.325, 1.12 + i * 0.045), (0.70, 0.025, 0.014), "Metal escovado", 0.003)

# ---------- Porta dianteira direita e escada ----------
box("Portal da porta", (5.13, -1.285, 1.65), (1.28, 0.10, 1.91), "Plastico grafite", 0.05, "Carroceria")
for i, x in enumerate((4.82, 5.44)):
    box("Folha de vidro da porta %d" % i, (x, -1.35, 1.78), (0.56, 0.035, 1.42), "Vidro porta", 0.035, "Vidros")
    box("Painel inferior da porta %d" % i, (x, -1.35, 0.94), (0.56, 0.04, 0.24), "Pintura texturizada", 0.025, "Carroceria")
    box("Trilho vertical da porta %d" % i, (x - 0.29, -1.375, 1.65), (0.045, 0.035, 1.85), "Friso prata", 0.01)
box("Trilho central da porta", (5.13, -1.38, 1.64), (0.055, 0.04, 1.84), "Friso prata", 0.008)
box("Trilho superior da porta", (5.13, -1.38, 2.57), (1.25, 0.04, 0.05), "Friso prata", 0.008)
for i in range(3):
    box("Degrau de acesso %d" % i, (5.17 - i * 0.10, -0.92 + i * 0.13, 0.72 + i * 0.18), (0.85, 0.48, 0.11), "Piso interno", 0.025, "Interior")
tube("Corrimao porta esquerdo", [(4.72, -1.05, 0.84), (4.72, -1.05, 1.55), (4.93, -1.05, 2.12)], 0.026, "Corrimao amarelo", "Interior", True)
tube("Corrimao porta direito", [(5.55, -1.04, 0.86), (5.55, -1.04, 1.52), (5.35, -1.04, 2.12)], 0.026, "Corrimao amarelo", "Interior", True)

# ---------- Retrovisores ----------
for side in (-1, 1):
    tube(
        "Braco retrovisor %s" % side,
        [(5.73, side * 1.22, 2.78), (5.91, side * 1.55, 2.79), (5.86, side * 1.69, 2.55)],
        0.065,
        "Friso prata",
        smooth=True,
    )
    box("Retrovisor %s" % side, (5.84, side * 1.70, 2.43), (0.23, 0.18, 0.55), "Friso prata", 0.09)
    box("Espelho retrovisor %s" % side, (5.71, side * 1.70, 2.43), (0.025, 0.145, 0.42), "Vidro escuro", 0.04, "Vidros")
    box("Pisca retrovisor %s" % side, (5.95, side * 1.70, 2.24), (0.025, 0.15, 0.055), "Luz ambar", 0.018)

# ---------- Rodas, freios e chassi ----------
box("Chassi longitudinal", (-0.25, 0, 0.64), (11.55, 1.52, 0.22), "Chassi", 0.05, "Rodas e chassi")
for y in (-0.60, 0.60):
    box("Longarina %.1f" % y, (-0.30, y, 0.49), (11.1, 0.13, 0.20), "Chassi", 0.025, "Rodas e chassi")
for x in (-4.9, -3.7, -1.8, 0.2, 2.1, 4.15):
    box("Travessa %.1f" % x, (x, 0, 0.50), (0.12, 1.45, 0.14), "Chassi", 0.02, "Rodas e chassi")
box("Tanque de combustivel", (0.3, 0.70, 0.48), (2.1, 0.56, 0.35), "Metal escovado", 0.08, "Rodas e chassi")
box("Caixa de baterias", (-1.65, -0.66, 0.47), (1.15, 0.55, 0.35), "Chassi", 0.05, "Rodas e chassi")


def torus_wheel(name, x, y, z):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=64,
        minor_segments=20,
        location=(x, y, z),
        rotation=(math.pi / 2, 0, 0),
        major_radius=0.435,
        minor_radius=0.145,
    )
    obj = bpy.context.object
    obj.name = name
    move_to(obj, "Rodas e chassi")
    apply_mat(obj, "Borracha")
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def wheel(x, side, axle_label, inner=False):
    y = side * (0.94 if inner else 1.20)
    z = 0.64
    suffix = "%s_%s%s" % (axle_label, side, "_interna" if inner else "")
    torus_wheel("Pneu " + suffix, x, y, z)
    if not inner:
        cylinder("Aro " + suffix, (x, side * 1.315, z), 0.335, 0.105, "Cromado", "Y", 64, "Rodas e chassi", 0.018)
        cylinder("Centro do cubo " + suffix, (x, side * 1.385, z), 0.13, 0.10, "Metal escovado", "Y", 48, "Rodas e chassi", 0.02)
        cylinder("Tampa do cubo " + suffix, (x, side * 1.445, z), 0.085, 0.025, "Cromado", "Y", 40, "Rodas e chassi", 0.01)
        for j in range(10):
            a = 2 * math.pi * j / 10
            xx, zz = x + 0.235 * math.cos(a), z + 0.235 * math.sin(a)
            cylinder("Furo aro %s %d" % (suffix, j), (xx, side * 1.374, zz), 0.038, 0.012, "Plastico grafite", "Y", 20, "Rodas e chassi", 0)
        for j in range(8):
            a = 2 * math.pi * j / 8
            xx, zz = x + 0.115 * math.cos(a), z + 0.115 * math.sin(a)
            cylinder("Porca %s %d" % (suffix, j), (xx, side * 1.444, zz), 0.018, 0.025, "Cromado", "Y", 12, "Rodas e chassi", 0.003)
        arc = []
        dark_arc = []
        for j in range(41):
            a = math.pi * j / 40
            arc.append((x + 0.65 * math.cos(a), side * 1.325, z + 0.65 * math.sin(a)))
            dark_arc.append((x + 0.60 * math.cos(a), side * 1.30, z + 0.60 * math.sin(a)))
        tube("Acabamento do arco " + suffix, arc, 0.035, "Friso prata", "Carroceria")
        tube("Interior do arco " + suffix, dark_arc, 0.04, "Plastico grafite", "Carroceria")


for axle_label, x in (("dianteiro", 4.15), ("traseiro1", -3.55), ("traseiro2", -4.90)):
    cylinder("Eixo " + axle_label, (x, 0, 0.62), 0.105, 2.20, "Chassi", "Y", 32, "Rodas e chassi", 0.02)
    sphere("Diferencial " + axle_label, (x, 0, 0.60), (0.22, 0.28, 0.20), "Chassi", "Rodas e chassi")
    for side in (-1, 1):
        wheel(x, side, axle_label)
        if axle_label.startswith("traseiro"):
            wheel(x, side, axle_label, True)
        cylinder("Amortecedor %s %s" % (axle_label, side), (x, side * 0.66, 0.70), 0.055, 0.48, "Chassi", "Z", 24, "Rodas e chassi", 0.01)

# ---------- Interior: pisos e poltronas azuis ----------
box("Piso do salao inferior", (-0.35, 0, 1.16), (11.15, 2.28, 0.10), "Piso interno", 0.02, "Interior")
box("Piso do salao superior", (-0.30, 0, 2.43), (11.35, 2.28, 0.10), "Piso interno", 0.02, "Interior")
box("Painel do motorista", (5.55, 0, 1.55), (0.60, 2.0, 0.35), "Plastico grafite", 0.10, "Interior")


def seat(name, x, y, floor_z, light=False):
    fabric = "Tecido azul claro" if light else "Tecido azul"
    box("Assento " + name, (x, y, floor_z + 0.34), (0.52, 0.43, 0.14), fabric, 0.055, "Interior")
    box("Encosto " + name, (x - 0.225, y, floor_z + 0.69), (0.13, 0.44, 0.64), fabric, 0.055, "Interior", (0, -0.09, 0))
    box("Cabecote " + name, (x - 0.25, y, floor_z + 1.00), (0.14, 0.37, 0.18), "Tecido azul claro", 0.05, "Interior")
    box("Pe da poltrona " + name, (x - 0.04, y, floor_z + 0.15), (0.11, 0.10, 0.28), "Metal escovado", 0.018, "Interior")
    for sy in (-1, 1):
        box("Braco %s %s" % (name, sy), (x, y + sy * 0.245, floor_z + 0.53), (0.42, 0.045, 0.055), "Plastico grafite", 0.018, "Interior")


for deck, floor_z, xs in (
    ("superior", 2.48, np.linspace(-5.15, 4.55, 13)),
    ("inferior", 1.20, np.linspace(-4.95, 3.55, 11)),
):
    for row, x in enumerate(xs):
        for col, y in enumerate((-0.91, -0.47, 0.47, 0.91)):
            seat("%s_%02d_%d" % (deck, row, col), float(x), y, floor_z, (row + col) % 4 == 0)

seat("motorista", 5.02, 0.62, 1.20, True)
cylinder("Coluna de direcao", (5.43, 0.62, 1.57), 0.035, 0.48, "Plastico grafite", "X", 24, "Interior", 0.005)
bpy.ops.mesh.primitive_torus_add(major_segments=40, minor_segments=12, location=(5.60, 0.62, 1.74), rotation=(0, math.pi / 2, 0), major_radius=0.19, minor_radius=0.022)
steering = bpy.context.object
steering.name = "Volante"
move_to(steering, "Interior")
apply_mat(steering, "Plastico grafite")

# Cortinas azuis estreitas entre as janelas.
for side in (-1, 1):
    for i, x in enumerate(np.linspace(-5.50, 5.25, 13)):
        box("Cortina superior %s %d" % (side, i), (float(x), side * 1.16, 3.14), (0.11, 0.055, 0.87), "Tecido azul", 0.025, "Interior")
    for i, x in enumerate(np.linspace(-5.25, 3.80, 10)):
        box("Cortina inferior %s %d" % (side, i), (float(x), side * 1.16, 1.95), (0.10, 0.055, 0.67), "Tecido azul", 0.02, "Interior")

# ---------- Teto: ar-condicionado, ventoinhas e escotilha ----------
box("Unidade de ar condicionado", (-0.65, 0, 4.00), (2.35, 1.25, 0.20), "Friso prata", 0.10, "Detalhes")
box("Tampa do ar condicionado", (-0.65, 0, 4.105), (1.25, 1.12, 0.035), "Prata perolizada", 0.025, "Detalhes")
for x in (-1.52, 0.20):
    for y in (-0.30, 0.30):
        cylinder("Ventoinha %.2f %.2f" % (x, y), (x, y, 4.115), 0.19, 0.035, "Plastico grafite", "Z", 40)
        for j in range(5):
            a = 2 * math.pi * j / 5
            box("Pa ventoinha %.2f %.2f %d" % (x, y, j), (x + 0.07 * math.cos(a), y + 0.07 * math.sin(a), 4.139), (0.16, 0.045, 0.018), "Metal escovado", 0.012, rotation=(0, 0, a))
for x in (-4.95, 4.55):
    box("Ventilacao de teto %.1f" % x, (x, 0, 3.99), (0.60, 1.10, 0.055), "Plastico grafite", 0.025)
    for j in range(10):
        box("Aleta teto %.1f %d" % (x, j), (x - 0.25 + j * 0.055, 0, 4.025), (0.018, 1.0, 0.02), "Metal escovado", 0.003)
box("Escotilha de teto", (2.65, 0, 3.99), (1.10, 0.92, 0.055), "Vidro escuro", 0.08, "Vidros")

# ---------- Acabamento de materiais procedurais para GLB ----------
MAT.bake("*")

# ---------- Câmera e estúdio de apresentação ----------
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.length_unit = "METERS"
scene.render.engine = "CYCLES"
scene.cycles.samples = 48
scene.render.resolution_x = 1400
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = True
scene.world.color = (0.12, 0.12, 0.12)
scene.world.use_nodes = True
world_bg = scene.world.node_tree.nodes.get("Background")
world_bg.inputs["Color"].default_value = (0.16, 0.20, 0.29, 1)
world_bg.inputs["Strength"].default_value = 0.35


def area_light(name, loc, energy, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.data.collections["Iluminacao"].objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector((0, 0, 1.8)) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


area_light("Luz principal", (7, -9, 12), 2400, 8, (1.0, 0.91, 0.80))
area_light("Preenchimento", (-8, -3, 7), 1800, 7, (0.72, 0.84, 1.0))
area_light("Recorte", (0, 8, 10), 2600, 7, (0.84, 0.91, 1.0))
area_light("Frontal", (10, 2, 5), 900, 5, (1.0, 0.96, 0.88))

camera_data = bpy.data.cameras.new("Camera tres quartos")
camera = bpy.data.objects.new("Camera tres quartos", camera_data)
bpy.data.collections["Iluminacao"].objects.link(camera)
camera.location = (15.5, -19.5, 8.4)
camera.rotation_euler = (Vector((0.25, 0, 1.95)) - camera.location).to_track_quat("-Z", "Y").to_euler()
camera_data.lens = 52
scene.camera = camera

try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

scene["modelo"] = "Ônibus rodoviário de dois andares"
scene["referencia"] = "Imagem fornecida pelo usuário: carroceria prata, faixas azuis, três eixos"
scene["textura"] = "Pintura_prata_azul_UV empacotada; materiais procedurais MAT"
scene["dimensoes_aproximadas_m"] = "12,6 x 2,55 x 4,15"

bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = None
print("Modelo concluído: ônibus de dois andares, texturizado, com interior, três eixos e iluminação.")
