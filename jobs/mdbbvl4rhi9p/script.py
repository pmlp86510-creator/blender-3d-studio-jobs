# SKATEBOARD 3D - RECONSTRUCAO DO MODELO COM 5 TEXTURAS
# No CloudForge, selecione as cinco imagens em "Texturas · Enviar imagens"
# ANTES de enviar este arquivo .py.
#
# Nomes obrigatorios:
# 01_madeira_laminada.png
# 02_lixa_preta.png
# 03_poliuretano_vermelho.png
# 04_metal_escovado.png
# 05_arte_inferior.png
#
# O modelo usa X = comprimento do skate e Y = largura do skate.

import bpy
import math
import os
from mathutils import Vector

# ------------------------- LIMPEZA -------------------------
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# ------------------------- TEXTURAS -------------------------
TEXTURES = {
    "madeira": "01_madeira_laminada.png",
    "lixa": "02_lixa_preta.png",
    "rodas": "03_poliuretano_vermelho.png",
    "metal": "04_metal_escovado.png",
    "grafico": "05_arte_inferior.png",
}

def locate_image(filename):
    roots = []
    for key in ("CLOUDFORGE_TEXTURE_DIR", "TEXTURE_DIR", "UPLOAD_DIR"):
        value = os.environ.get(key)
        if value:
            roots.append(value)
    if "__file__" in globals():
        roots.append(os.path.dirname(os.path.abspath(__file__)))
    roots.extend([os.getcwd(), "/workspace", "/tmp", "/app", "/mnt/data"])
    checked = set()
    for root in roots:
        if not root or root in checked or not os.path.isdir(root):
            continue
        checked.add(root)
        candidate = os.path.join(root, filename)
        if os.path.isfile(candidate):
            return candidate
        # Busca nos diretórios de upload, sem percorrer dependências enormes.
        for current, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in
                       (".git", "node_modules", ".venv", "__pycache__")]
            if filename in files:
                return os.path.join(current, filename)
    raise RuntimeError(
        "Textura ausente: " + filename +
        ". Selecione as cinco imagens em 'Texturas · Enviar imagens' antes do .py."
    )

def image_material(name, filename, roughness, metallic=0.0):
    image = bpy.data.images.load(locate_image(filename), check_existing=True)
    image.pack()
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = 'Linear'
    tex.extension = 'REPEAT'
    uv = nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    links.new(uv.outputs["UV"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat

mat_wood = image_material("Madeira laminada - borda", TEXTURES["madeira"], 0.34)
mat_grip = image_material("Lixa preta - face superior", TEXTURES["lixa"], 0.88)
mat_wheel = image_material("Poliuretano vermelho - rodas", TEXTURES["rodas"], 0.29, 0.04)
mat_metal = image_material("Metal escovado - trucks e rolamentos", TEXTURES["metal"], 0.25, 0.82)
mat_art = image_material("Grafismo inferior - vermelho preto branco", TEXTURES["grafico"], 0.52)
mat_dark = bpy.data.materials.new("Aco escuro")
mat_dark.diffuse_color = (0.055, 0.065, 0.075, 1)
mat_dark.use_nodes = True
p = mat_dark.node_tree.nodes.get("Principled BSDF")
p.inputs["Base Color"].default_value = (0.055, 0.065, 0.075, 1)
p.inputs["Metallic"].default_value = 0.86
p.inputs["Roughness"].default_value = 0.28
mat_rubber = bpy.data.materials.new("Borracha das buchas")
mat_rubber.diffuse_color = (0.09, 0.075, 0.065, 1)
mat_rubber.use_nodes = True
p = mat_rubber.node_tree.nodes.get("Principled BSDF")
p.inputs["Base Color"].default_value = (0.09, 0.075, 0.065, 1)
p.inputs["Roughness"].default_value = 0.72

# ------------------------- DECK -------------------------
# Shape mais comprido e largo, com nose/tail arredondados e kick moderado.
DECK_LENGTH = 3.45
HALF_WIDTH = 0.405
DECK_THICKNESS = 0.075
NX, NY = 120, 40

def deck_half_width(u):
    # Ombros largos e pontas arredondadas (contorno de shape clássico).
    a = abs(u)
    return HALF_WIDTH * (0.91 + 0.09 * max(0.0, 1.0 - a**8)**0.5)

def deck_z(u, v):
    # Kicktail moderado, sem pontas excessivamente levantadas.
    a = abs(u)
    kick = 0.145 * (max(0.0, (a - 0.72) / 0.28) ** 1.45)
    concave = 0.035 * (abs(v) ** 2)
    subtle_camber = 0.008 * (1.0 - u*u)
    return 0.0 + kick + concave + subtle_camber

verts, faces, mats, uv_faces = [], [], [], []
layer_size = (NX + 1) * (NY + 1)

# Face superior e inferior em malha regular; UV cobre o shape todo.
for layer in ("top", "bottom"):
    offset = len(verts)
    for i in range(NX + 1):
        u = -1.0 + 2.0 * i / NX
        x = u * DECK_LENGTH / 2
        w = deck_half_width(u)
        for j in range(NY + 1):
            v = -1.0 + 2.0 * j / NY
            ztop = deck_z(u, v)
            z = ztop if layer == "top" else ztop - DECK_THICKNESS
            verts.append((x, v*w, z))
    for i in range(NX):
        for j in range(NY):
            a = offset + i*(NY+1) + j
            b = a + NY + 1
            u0, u1 = i/NX, (i+1)/NX
            v0, v1 = j/NY, (j+1)/NY
            if layer == "top":
                faces.append((a, b, b+1, a+1))
                mats.append(0)
                uv_faces.append([(u0,v0),(u1,v0),(u1,v1),(u0,v1)])
            else:
                # Ordem da face e UV coerentes para a face inferior.
                faces.append((a+1, b+1, b, a))
                mats.append(2)
                uv_faces.append([(u0,v1),(u1,v1),(u1,v0),(u0,v0)])

# Parede lateral conectando topo e fundo; textura de madeira na espessura.
top_offset, bottom_offset = 0, layer_size
outline = []
for i in range(NX+1):
    outline.append(i*(NY+1))
for j in range(1, NY+1):
    outline.append(NX*(NY+1)+j)
for i in range(NX-1, -1, -1):
    outline.append(i*(NY+1)+NY)
for j in range(NY-1, 0, -1):
    outline.append(j)
for k, a in enumerate(outline):
    b = outline[(k+1) % len(outline)]
    faces.append((a, b, b+bottom_offset, a+bottom_offset))
    mats.append(1)
    uv_faces.append([(0,0),(1,0),(1,0.14),(0,0.14)])

mesh = bpy.data.meshes.new("Shape classico - deck com nose e tail")
mesh.from_pydata(verts, [], faces)
mesh.materials.append(mat_grip)
mesh.materials.append(mat_wood)
mesh.materials.append(mat_art)
mesh.update()
deck = bpy.data.objects.new("DECK - shape profissional", mesh)
bpy.context.collection.objects.link(deck)
uv = mesh.uv_layers.new(name="UVMap")
for poly, material_index, coords in zip(mesh.polygons, mats, uv_faces):
    poly.material_index = material_index
    poly.use_smooth = True
    for li, coord in zip(poly.loop_indices, coords):
        uv.data[li].uv = coord

# Pequeno bevel nas bordas do shape.
bev = deck.modifiers.new("Borda laminada arredondada", "BEVEL")
bev.width = 0.009
bev.segments = 3
deck.modifiers.new("Normais suaves do deck", "WEIGHTED_NORMAL")

# Filete de madeira ao longo do perímetro lateral.
def create_perimeter_trim():
    cu = bpy.data.curves.new("Filete laminado lateral", "CURVE")
    cu.dimensions = '3D'
    cu.bevel_depth = 0.008
    cu.bevel_resolution = 3
    sp = cu.splines.new("POLY")
    points = []
    count = 200
    for i in range(count):
        u = -1 + 2*i/count
        points.append((u*DECK_LENGTH/2, deck_half_width(u),
                       deck_z(u,0)-DECK_THICKNESS*0.52))
    for i in range(count-1, -1, -1):
        u = -1 + 2*i/count
        points.append((u*DECK_LENGTH/2, -deck_half_width(u),
                       deck_z(u,0)-DECK_THICKNESS*0.52))
    sp.points.add(len(points)-1)
    for point, co in zip(sp.points, points):
        point.co = (*co, 1)
    sp.use_cyclic_u = True
    obj = bpy.data.objects.new("Filete de madeira nas laterais", cu)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_wood)
create_perimeter_trim()

# ------------------------- FUNCOES DE GEOMETRIA -------------------------
def bevel_cube(name, loc, dims, material, bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(material)
    mod = ob.modifiers.new("Cantos usinados", "BEVEL")
    mod.width = bevel
    mod.segments = 4
    ob.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return ob

def cylinder_axis_y(name, x, y_center, z, radius, depth, material,
                    vertices=64, bevel=0.006):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=depth,
        end_fill_type='NGON', location=(x, y_center, z),
        rotation=(math.pi/2, 0, 0)
    )
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(material)
    for face in ob.data.polygons:
        face.use_smooth = True
    if bevel:
        mod = ob.modifiers.new("Bordas arredondadas", "BEVEL")
        mod.width = bevel
        mod.segments = 4
        ob.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return ob

def cylinder_between(name, start, end, radius, material, vertices=48, bevel=0.006):
    a, b = Vector(start), Vector(end)
    vec = b-a
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=vec.length,
        location=(a+b)/2
    )
    ob = bpy.context.object
    ob.name = name
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = vec.to_track_quat('Z','Y')
    ob.data.materials.append(material)
    for face in ob.data.polygons:
        face.use_smooth = True
    if bevel:
        mod = ob.modifiers.new("Acabamento arredondado", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        ob.modifiers.new("Normais", "WEIGHTED_NORMAL")
    return ob

def sphere(name, loc, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(material)
    for face in ob.data.polygons:
        face.use_smooth = True
    return ob

def torus_y(name, loc, major, minor, material):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major, minor_radius=minor,
        major_segments=48, minor_segments=16,
        location=loc, rotation=(math.pi/2,0,0)
    )
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(material)
    for face in ob.data.polygons:
        face.use_smooth = True
    return ob

# ------------------------- TRUCKS E RODAS -------------------------
# Os trucks ficam sob o deck, com eixos transversais e rodas em pares.
TRUCK_POSITIONS = (-1.08, 1.08)
AXLE_Z = -0.285
WHEEL_Y = 0.515
WHEEL_RADIUS = 0.158
WHEEL_WIDTH = 0.112
AXLE_HALF = 0.625

for ti, x in enumerate(TRUCK_POSITIONS, 1):
    # Baseplate e quatro parafusos de fixação.
    bevel_cube(f"Truck {ti} - baseplate", (x,0,-0.035),
               (0.40,0.285,0.045), mat_metal, 0.025)
    for dx in (-0.145,0.145):
        for yy in (-0.09,0.09):
            sphere(f"Truck {ti} - parafuso de fixacao",
                   (x+dx,yy,-0.006),(0.018,0.018,0.009),mat_metal)

    # Kingpin inclinado e bucha de borracha, no centro do truck.
    cylinder_between(f"Truck {ti} - kingpin",
                     (x-0.045,0,0.005),(x+0.045,0,-0.215),
                     0.026,mat_dark,32,0.004)
    sphere(f"Truck {ti} - bucha superior",(x,0,-0.13),
           (0.085,0.075,0.055),mat_rubber)
    sphere(f"Truck {ti} - bucha inferior",(x,0,-0.205),
           (0.072,0.065,0.042),mat_rubber)

    # Hanger moldado: corpo central e braços inclinados simétricos.
    cylinder_between(f"Truck {ti} - hanger transversal",
                     (x,-0.49,-0.245),(x,0.49,-0.245),
                     0.047,mat_metal,64,0.012)
    for side in (-1,1):
        cylinder_between(f"Truck {ti} - braco do hanger {side}",
                         (x,0,-0.17),(x,side*0.43,-0.245),
                         0.052,mat_metal,48,0.012)

    # Eixo contínuo atravessando o hanger e os cubos das rodas.
    cylinder_between(f"Truck {ti} - eixo de aco",
                     (x,-AXLE_HALF,AXLE_Z),(x,AXLE_HALF,AXLE_Z),
                     0.025,mat_dark,48,0.004)

    # Quatro rodas totais: duas por truck, exatamente alinhadas no eixo Y.
    for side in (-1,1):
        yc = side*WHEEL_Y
        cylinder_axis_y(f"Roda {ti}-{side} - poliuretano",
                        x,yc,AXLE_Z,WHEEL_RADIUS,WHEEL_WIDTH,mat_wheel,
                        vertices=80,bevel=0.022)
        # Cubo/rolamento visível no centro da face externa.
        outer_y = yc + side*(WHEEL_WIDTH/2 + 0.004)
        cylinder_axis_y(f"Roda {ti}-{side} - cubo escuro",
                        x,outer_y,AXLE_Z,0.060,0.018,mat_dark,48,0.004)
        cylinder_axis_y(f"Roda {ti}-{side} - tampa metalica",
                        x,outer_y+side*0.011,AXLE_Z,0.036,0.010,mat_metal,48,0.003)
        torus_y(f"Roda {ti}-{side} - aro do rolamento",
                (x,outer_y+side*0.017,AXLE_Z),0.046,0.005,mat_metal)

# ------------------------- CAMERA E LUZES -------------------------
def area_light(name, location, energy, size, target):
    bpy.ops.object.light_add(type='AREA', location=location)
    ob = bpy.context.object
    ob.name = name
    ob.data.energy = energy
    ob.data.shape = 'DISK'
    ob.data.size = size
    ob.rotation_euler = (Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()

area_light("Softbox principal", (0,-3.8,4.8), 1250, 4.0, (0,0,-0.05))
area_light("Luz lateral", (-3.5,2.8,2.7), 950, 3.2, (0,0,-0.1))
area_light("Recorte metalico", (3.8,1.0,1.6), 700, 2.4, (0,0,-0.15))

bpy.ops.object.camera_add(location=(4.8,-6.8,4.4))
camera = bpy.context.object
camera.name = "Camera - vista tres quartos do skate"
camera.rotation_euler = (Vector((0,0,-0.10))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.lens = 58
bpy.context.scene.camera = camera

scene = bpy.context.scene
try:
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
except:
    scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1400
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.unit_settings.system = 'METRIC'
scene.world.color = (0.012,0.012,0.012)

# Seleciona somente o deck para facilitar a inspeção no Blender.
bpy.ops.object.select_all(action='DESELECT')
deck.select_set(True)
bpy.context.view_layer.objects.active = deck

print("Reconstrucao concluida: shape simetrico, kicktails moderados, dois trucks completos, quatro rodas alinhadas e cinco texturas aplicadas.")
