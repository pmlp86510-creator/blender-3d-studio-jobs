# Skateboard 3D - Blender Python
# Execute no Blender: abra o arquivo .py no Blender (Scripting > Run Script).
# Modelo com 5 imagens externas obrigatórias, enviadas antes deste .py no CloudForge.
# O script procura os nomes exatos e aplica cada imagem à parte correspondente.

import bpy
import math
import os
from mathutils import Vector

# ------------------------------------------------------------
# Cena limpa e materiais
# ------------------------------------------------------------
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials):
    # Não apagar materiais de outros arquivos vinculados; a cena é nova.
    pass

def material(name, color, metallic=0.0, roughness=0.45):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = roughness
    return m

wood = material("Madeira laminada - bordo", (0.55, 0.27, 0.095), 0.0, 0.3)
wood_light = material("Lâminas claras da madeira", (0.83, 0.55, 0.27), 0.0, 0.32)
grip = material("Lixa preta granulada", (0.018, 0.018, 0.022), 0.0, 0.92)
red = material("Vermelho das rodas e arte", (0.72, 0.012, 0.025), 0.08, 0.28)
white = material("Branco da arte", (0.88, 0.9, 0.92), 0.0, 0.35)
black = material("Preto da arte", (0.012, 0.014, 0.02), 0.0, 0.45)
steel = material("Aço escovado dos trucks", (0.42, 0.46, 0.5), 0.82, 0.26)
darksteel = material("Metal escuro", (0.075, 0.085, 0.1), 0.78, 0.3)
boltmat = material("Parafusos", (0.65, 0.68, 0.72), 0.9, 0.2)


# ------------------------------------------------------------
# TEXTURAS EXTERNAS - selecione estas 5 imagens na tela
# "Texturas · Enviar imagens" do CloudForge ANTES de enviar este .py.
# Os nomes abaixo correspondem exatamente aos arquivos enviados.
# ------------------------------------------------------------
TEXTURE_FILES = {
    "wood": "01_madeira_laminada.png",
    "grip": "02_lixa_preta.png",
    "wheel": "03_poliuretano_vermelho.png",
    "metal": "04_metal_escovado.png",
    "art": "05_arte_inferior.png",
}

def locate_texture(filename):
    # O CloudForge pode disponibilizar as imagens em uma pasta de entrada
    # ou junto ao script. Também aceita CLOUDFORGE_TEXTURE_DIR.
    roots = []
    env_dir = os.environ.get("CLOUDFORGE_TEXTURE_DIR")
    if env_dir:
        roots.append(env_dir)
    roots.extend([
        os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd(),
        os.getcwd(),
        "/workspace",
        "/tmp",
        "/mnt/data",
        "/app",
    ])
    seen = set()
    for root in roots:
        if not root or root in seen or not os.path.isdir(root):
            continue
        seen.add(root)
        direct = os.path.join(root, filename)
        if os.path.isfile(direct):
            return direct
        # Busca pelo nome exato em subpastas de entrada de arquivos.
        for current, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__")]
            if filename in files:
                return os.path.join(current, filename)
    return None

def apply_image_texture(mat, filename, label, metallic=None, roughness=None):
    path = locate_texture(filename)
    if path is None:
        raise RuntimeError(
            "Textura obrigatória não encontrada: " + filename +
            ". No CloudForge, selecione as cinco imagens na seção "
            "'Texturas · Enviar imagens' antes de enviar o arquivo .py."
        )
    image = bpy.data.images.load(path, check_existing=True)
    image.name = label
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        output = nodes.get("Material Output") or nodes.new("ShaderNodeOutputMaterial")
        links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    tex = nodes.new("ShaderNodeTexImage")
    tex.name = label + " - imagem enviada"
    tex.label = label
    tex.image = image
    tex.interpolation = 'Linear'
    tex.extension = 'REPEAT'
    coord = nodes.new("ShaderNodeTexCoord")
    links.new(coord.outputs["Generated"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if metallic is not None:
        bsdf.inputs["Metallic"].default_value = metallic
    if roughness is not None:
        bsdf.inputs["Roughness"].default_value = roughness
    return image

# Aplica cada imagem ao material correspondente.
apply_image_texture(wood, TEXTURE_FILES["wood"], "Textura 1 - Madeira", roughness=0.32)
apply_image_texture(wood_light, TEXTURE_FILES["wood"], "Textura 1 - Madeira das bordas", roughness=0.32)
apply_image_texture(grip, TEXTURE_FILES["grip"], "Textura 2 - Lixa", roughness=0.9)
apply_image_texture(red, TEXTURE_FILES["wheel"], "Textura 3 - Poliuretano vermelho", roughness=0.28)
apply_image_texture(steel, TEXTURE_FILES["metal"], "Textura 4 - Metal escovado", metallic=0.78, roughness=0.28)
apply_image_texture(darksteel, TEXTURE_FILES["metal"], "Textura 4 - Metal escuro", metallic=0.78, roughness=0.3)
apply_image_texture(boltmat, TEXTURE_FILES["metal"], "Textura 4 - Parafusos e rolamentos", metallic=0.85, roughness=0.22)
art = material("Arte gráfica inferior", (0.12, 0.12, 0.12), 0.0, 0.48)
apply_image_texture(art, TEXTURE_FILES["art"], "Textura 5 - Arte inferior", roughness=0.48)

# Ruído sutil na lixa
nodes = grip.node_tree.nodes
links = grip.node_tree.links
bs = nodes.get("Principled BSDF")
noise = nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 185
noise.inputs["Detail"].default_value = 2
bump = nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.22
bump.inputs["Distance"].default_value = 0.025
links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bs.inputs["Normal"])

# ------------------------------------------------------------
# Shape do deck: contorno arredondado e extremidades levantadas
# Eixo X = comprimento, Y = largura, Z = altura.
# ------------------------------------------------------------
L = 3.25
HALF_W = 0.39
NX, NY = 72, 24
THICK = 0.075

def half_width(u):
    # Afina suavemente nas pontas, mantendo ombros largos.
    a = abs(u)
    return HALF_W * (0.78 + 0.22 * math.sqrt(max(0.0, 1.0 - a**8)))

def deck_z(u):
    a = abs(u)
    # Centro quase plano, kicktails levantados e concavidade transversal leve.
    kick = 0.27 * (max(0.0, (a - 0.72) / 0.28) ** 2)
    camber = 0.025 * (1.0 - a*a)
    return 0.16 + kick + camber

verts = []
faces = []
mat_ids = []

# Grade superior e inferior.
top_start = 0
for side in (1, -1):
    start = len(verts)
    for i in range(NX + 1):
        u = -1.0 + 2.0 * i / NX
        x = u * L/2
        w = half_width(u)
        for j in range(NY + 1):
            v = -1.0 + 2.0 * j / NY
            y = v * w
            z = deck_z(u) - (0 if side == 1 else THICK)
            # Concavidade suave da largura: bordas ligeiramente mais altas.
            z += 0.045 * (v*v) * (1 if side == 1 else 1)
            verts.append((x, y, z))
    for i in range(NX):
        for j in range(NY):
            a = start + i*(NY+1) + j
            b = a + NY + 1
            faces.append((a, b, b+1, a+1) if side == 1 else (a+1, b+1, b, a))
            mat_ids.append(0 if side == 1 else 2)

# Parede lateral fechando o deck; acabamento de madeira.
top = 0
bottom = (NX+1)*(NY+1)
perimeter = []
# contorno da grade superior, sem duplicar cantos
for i in range(NX+1):
    perimeter.append(top + i*(NY+1))
for j in range(1, NY+1):
    perimeter.append(top + NX*(NY+1) + j)
for i in range(NX-1, -1, -1):
    perimeter.append(top + i*(NY+1) + NY)
for j in range(NY-1, 0, -1):
    perimeter.append(top + j)
for k, idx in enumerate(perimeter):
    idx2 = perimeter[(k+1) % len(perimeter)]
    # Correspondência do mesmo vértice na grade inferior.
    bi = idx + bottom
    bi2 = idx2 + bottom
    faces.append((idx, idx2, bi2, bi))
    mat_ids.append(1)

mesh = bpy.data.meshes.new("Deck moldado com contorno arredondado")
mesh.from_pydata(verts, [], faces)
mesh.materials.append(grip)       # faces superiores: lixa
mesh.materials.append(wood_light)  # bordas: madeira
mesh.materials.append(art)         # face inferior: arte gráfica enviada
deck = bpy.data.objects.new("Shape do skate", mesh)
bpy.context.collection.objects.link(deck)
for poly, mi in zip(mesh.polygons, mat_ids):
    poly.material_index = mi
for p in mesh.polygons:
    p.use_smooth = True
bev = deck.modifiers.new("Bordas suaves do shape", "BEVEL")
bev.width = 0.018
bev.segments = 3
bev2 = deck.modifiers.new("Normais de acabamento", "WEIGHTED_NORMAL")

# Lâminas finas visíveis na borda lateral.
def make_edge_strip(z_offset, mat, name):
    # Curva seguindo o perímetro do deck, como filete laminado.
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 0.006
    cu.bevel_resolution = 2
    spl = cu.splines.new('POLY')
    pts = []
    for i in range(121):
        u = -1 + 2*i/120
        x = u*L/2
        w = half_width(u)
        z = deck_z(u) - THICK*0.52 + z_offset
        pts.append((x, w, z))
    for i in range(120, -1, -1):
        u = -1 + 2*i/120
        x = u*L/2
        w = half_width(u)
        z = deck_z(u) - THICK*0.52 + z_offset
        pts.append((x, -w, z))
    spl.points.add(len(pts)-1)
    for p, co in zip(spl.points, pts):
        p.co = (*co, 1)
    spl.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob

make_edge_strip(-0.006, wood_light, "Filete claro da madeira")

# A arte inferior é aplicada pela imagem 05_arte_inferior.png no material do deck.

# ------------------------------------------------------------
# Utilitários para cilindros, parafusos e formas arredondadas.
# ------------------------------------------------------------
def cylinder_between(name, p1, p2, radius, mat, vertices=48, bevel=0.0):
    a, b = Vector(p1), Vector(p2)
    d = b-a
    mid = (a+b)/2
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=d.length, location=mid)
    ob = bpy.context.object
    ob.name = name
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = d.to_track_quat('Z', 'Y')
    ob.data.materials.append(mat)
    for f in ob.data.polygons:
        f.use_smooth = True
    if bevel:
        mod = ob.modifiers.new("Arestas arredondadas", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        ob.modifiers.new("Normais", "WEIGHTED_NORMAL")
    return ob

def uv_sphere(name, loc, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(mat)
    for f in ob.data.polygons:
        f.use_smooth = True
    return ob

def torus(name, loc, major, minor, mat, rotation=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=48, minor_segments=12, location=loc)
    ob = bpy.context.object
    ob.name = name
    if rotation:
        ob.rotation_euler = rotation
    ob.data.materials.append(mat)
    for f in ob.data.polygons:
        f.use_smooth = True
    return ob

# ------------------------------------------------------------
# Trucks: dois conjuntos metálicos, um em cada extremidade.
# Rodas posicionadas nos dois lados da largura.
# ------------------------------------------------------------
truck_xs = [-1.02, 1.02]
wheel_y = [-0.48, 0.48]
wheel_z = -0.29

for ti, x in enumerate(truck_xs):
    # Baseplate presa ao deck.
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, 0.035))
    base = bpy.context.object
    base.name = f"Base do truck {ti+1}"
    base.dimensions = (0.36, 0.25, 0.045)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    base.data.materials.append(darksteel)
    bevel = base.modifiers.new("Cantos da base", "BEVEL")
    bevel.width = 0.035
    bevel.segments = 4
    base.modifiers.new("Normais", "WEIGHTED_NORMAL")

    # Pivô central e bloco do hanger.
    cylinder_between(f"Pino central {ti+1}", (x,0,0.02), (x,0,-0.17), 0.065, steel, bevel=0.008)
    uv_sphere(f"Pivot {ti+1}", (x,0,-0.15), (0.12,0.12,0.055), darksteel)
    # Hanger transversal e eixo.
    cylinder_between(f"Hanger metálico {ti+1}", (x,-0.51,-0.25), (x,0.51,-0.25), 0.055, steel, bevel=0.012)
    cylinder_between(f"Eixo transversal {ti+1}", (x,-0.57,-0.29), (x,0.57,-0.29), 0.025, darksteel, bevel=0.004)
    # Braços inclinados do truck.
    for sy in (-1,1):
        cylinder_between(f"Braço do truck {ti+1} {sy}", (x,0,-0.15), (x,sy*0.39,-0.27), 0.045, steel, bevel=0.008)
    # Parafusos de fixação no deck.
    for dx in (-0.115, 0.115):
        for yy in (-0.075, 0.075):
            uv_sphere("Parafuso de fixação", (x+dx, yy, 0.205), (0.022,0.022,0.009), boltmat)

    # Quatro rodas no total, duas por truck.
    for sy in (-1,1):
        y = sy*0.48
        # Pneu de skate: cilindro largo com eixo no sentido Y.
        cylinder_between(f"Roda vermelha {ti+1}-{sy}", (x,y-0.075,wheel_z), (x,y+0.075,wheel_z), 0.155, red, vertices=64, bevel=0.025)
        # Cubo/rolamento metálico dos dois lados.
        for face_y in (y-0.078, y+0.078):
            cylinder_between("Cubo central da roda", (x,face_y-0.006,wheel_z), (x,face_y+0.006,wheel_z), 0.064, darksteel, vertices=48, bevel=0.006)
            cylinder_between("Rolamento prateado", (x,face_y-0.009,wheel_z), (x,face_y+0.009,wheel_z), 0.038, boltmat, vertices=48, bevel=0.004)
            torus("Anel do rolamento", (x,face_y,wheel_z), 0.047, 0.008, steel, (math.pi/2,0,0))

# ------------------------------------------------------------
# Iluminação e câmera para apresentação do modelo.
# ------------------------------------------------------------
def area_light(name, loc, energy, size, target):
    bpy.ops.object.light_add(type='AREA', location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.data.energy = energy
    ob.data.shape = 'DISK'
    ob.data.size = size
    ob.rotation_euler = (Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()

area_light("Luz principal", (1.5,-3.5,5.5), 950, 4.0, (0,0,0))
area_light("Luz de recorte", (-3.5,2.5,3.0), 700, 3.0, (0,0,0))
area_light("Luz frontal", (4.0,1.0,1.5), 500, 2.5, (0,0,0))

bpy.ops.object.camera_add(location=(4.6,-5.8,4.2))
cam = bpy.context.object
cam.name = "Câmera - vista três quartos"
target = Vector((0,0,-0.02))
cam.rotation_euler = (target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens = 52
bpy.context.scene.camera = cam

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT' if hasattr(bpy.types, "SceneEEVEE") else 'BLENDER_EEVEE'
scene.render.resolution_x = 1200
scene.render.resolution_y = 800
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.world.color = (0.025,0.025,0.025)

# Unidades e organização.
scene.unit_settings.system = 'METRIC'
bpy.ops.object.select_all(action='DESELECT')
deck.select_set(True)
bpy.context.view_layer.objects.active = deck

print("Skateboard criado: shape, lixa, arte inferior, trucks, rodas e rolamentos.")
