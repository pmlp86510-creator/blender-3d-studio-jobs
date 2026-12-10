import bpy
import math
from mathutils import Vector

# ============================================================
# CACHORRO ORGANICO - MALHA UNICA + ARMATURE
# Sem piso, sem plataforma e sem pecas de corpo separadas.
# O corpo e gerado como uma superficie organica continua a partir
# de metaballs, convertido em UMA malha e deformado por um esqueleto.
# ============================================================

# Limpar cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# Materiais
def make_mat(name, color, roughness=0.78):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
    return m

fur = make_mat("Pelagem caramelo", (0.48, 0.235, 0.085))
dark = make_mat("Detalhes escuros", (0.035, 0.018, 0.012), 0.32)
cream = make_mat("Pelagem clara", (0.86, 0.72, 0.52))

# Criar superficie organica com metaballs.
meta = bpy.data.metaballs.new("Superficie organica do cachorro")
meta.resolution = 0.055
meta.render_resolution = 0.035
meta.threshold = 0.62
meta_obj = bpy.data.objects.new("Cachorro - superficie organica", meta)
bpy.context.collection.objects.link(meta_obj)

def blob(co, radius, stiffness=2.0):
    e = meta.elements.new()
    e.co = co
    e.radius = radius
    e.stiffness = stiffness
    return e

# Tronco longo, peito e quadril. As formas se sobrepoem para fundir a superficie.
blob((-0.10, 0.0, 1.12), 0.78)
blob((-0.42, 0.0, 1.13), 0.58)
blob((0.35, 0.0, 1.14), 0.63)
blob((0.57, 0.0, 1.20), 0.53)
blob((0.63, 0.0, 1.43), 0.40)  # pescoco fundido ao peito
blob((0.83, 0.0, 1.58), 0.48)  # nuca e cranio
blob((1.10, 0.0, 1.48), 0.34)  # focinho fundido a cabeca
blob((1.28, 0.0, 1.48), 0.22)  # ponta do focinho

# Orelhas fundidas ao cranio
blob((0.70, -0.25, 1.47), 0.25)
blob((0.70,  0.25, 1.47), 0.25)
blob((0.67, -0.28, 1.30), 0.19)
blob((0.67,  0.28, 1.30), 0.19)

# Pernas dianteiras: volumes sobrepostos com peito e patas.
for y in (-0.22, 0.22):
    blob((0.48, y, 0.86), 0.29)
    blob((0.49, y, 0.59), 0.22)
    blob((0.53, y, 0.34), 0.17)
    blob((0.63, y, 0.20), 0.20)

# Pernas traseiras: coxas mais volumosas e canelas inclinadas.
for y in (-0.22, 0.22):
    blob((-0.60, y, 0.87), 0.34)
    blob((-0.65, y, 0.61), 0.24)
    blob((-0.53, y, 0.36), 0.17)
    blob((-0.42, y, 0.20), 0.20)

# Cauda curva e conectada ao quadril.
blob((-0.78, 0.0, 1.22), 0.23)
blob((-0.98, 0.0, 1.35), 0.19)
blob((-1.17, 0.0, 1.50), 0.15)
blob((-1.30, 0.0, 1.59), 0.12)

# Converter a superficie metaball em uma malha unica.
bpy.context.view_layer.objects.active = meta_obj
meta_obj.select_set(True)
bpy.ops.object.convert(target="MESH")
dog = bpy.context.object
dog.name = "CACHORRO - MALHA UNICA"
dog.data.name = "Malha organica continua"

# Suavizar e refinar a superficie.
for poly in dog.data.polygons:
    poly.use_smooth = True

# Remesh voxel para garantir uma superficie fundida e continua.
remesh = dog.modifiers.new("Uniao organica da superficie", "REMESH")
remesh.mode = "VOXEL"
remesh.voxel_size = 0.045
remesh.use_smooth_shade = True
bpy.context.view_layer.objects.active = dog
bpy.ops.object.modifier_apply(modifier=remesh.name)

smooth = dog.modifiers.new("Suavizacao da forma", "SMOOTH")
smooth.factor = 1.15
smooth.iterations = 4
bpy.ops.object.modifier_apply(modifier=smooth.name)

dog.data.materials.append(fur)
dog.data.materials.append(dark)
dog.data.materials.append(cream)

# Criar olhos e nariz como detalhes embutidos na mesma malha por pequenas
# regioes de faces coloridas, sem criar objetos extras.
# Atribuicao por posicao aproximada da superficie.
for poly in dog.data.polygons:
    c = poly.center
    # Nariz na extremidade frontal do focinho.
    if c.x > 1.39 and abs(c.y) < 0.13 and 1.40 < c.z < 1.58:
        poly.material_index = 1
    # Olhos laterais.
    elif 0.94 < c.x < 1.10 and 1.69 < c.z < 1.79 and abs(c.y) > 0.27:
        poly.material_index = 1
    # Area clara do focinho.
    elif c.x > 1.04 and c.z < 1.57 and abs(c.y) < 0.23:
        poly.material_index = 2

# ---------------- ARMATURE: esqueleto para animar a malha unica ----------------
arm_data = bpy.data.armatures.new("Esqueleto do cachorro")
arm = bpy.data.objects.new("ARMATURE - caminhada", arm_data)
bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")

def bone(name, head, tail, parent=None, connected=False):
    b = arm_data.edit_bones.new(name)
    b.head = head
    b.tail = tail
    if parent:
        b.parent = arm_data.edit_bones[parent]
        b.use_connect = connected
    return b

bone("Root", (0, 0, 0.12), (0, 0, 0.65))
bone("Spine", (-0.62, 0, 1.12), (0.35, 0, 1.14), "Root")
bone("NeckHead", (0.35, 0, 1.14), (0.96, 0, 1.54), "Spine")
bone("Tail", (-0.62, 0, 1.15), (-1.28, 0, 1.57), "Spine")

# Ossos das quatro pernas
for name, x, y, zhip in [
    ("FrontNear", 0.49, -0.22, 0.91),
    ("FrontFar",  0.49,  0.22, 0.91),
    ("RearNear", -0.61, -0.22, 0.91),
    ("RearFar",  -0.61,  0.22, 0.91),
]:
    bone(name, (x, y, zhip), (x + 0.025, y, 0.34), "Spine")

bpy.ops.object.mode_set(mode="OBJECT")
arm.show_in_front = True
arm.data.display_type = "OCTAHEDRAL"

# Pesos por proximidade ao segmento de osso: cada vertice pertence a grupos
# da mesma armature, mantendo a geometria em um unico objeto.
bone_segments = {
    "Spine": (Vector((-0.62, 0, 1.12)), Vector((0.35, 0, 1.14))),
    "NeckHead": (Vector((0.35, 0, 1.14)), Vector((0.96, 0, 1.54))),
    "Tail": (Vector((-0.62, 0, 1.15)), Vector((-1.28, 0, 1.57))),
    "FrontNear": (Vector((0.49, -0.22, 0.91)), Vector((0.515, -0.22, 0.34))),
    "FrontFar": (Vector((0.49, 0.22, 0.91)), Vector((0.515, 0.22, 0.34))),
    "RearNear": (Vector((-0.61, -0.22, 0.91)), Vector((-0.585, -0.22, 0.34))),
    "RearFar": (Vector((-0.61, 0.22, 0.91)), Vector((-0.585, 0.22, 0.34))),
    "Root": (Vector((0, 0, 0.12)), Vector((0, 0, 0.65))),
}

groups = {name: dog.vertex_groups.new(name=name) for name in bone_segments}

def point_segment_distance(p, a, b):
    ab = b - a
    denom = ab.length_squared
    if denom == 0:
        return (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / denom))
    return (p - (a + t * ab)).length

for v in dog.data.vertices:
    p = v.co
    distances = []
    for name, (a, b) in bone_segments.items():
        d = point_segment_distance(p, a, b)
        distances.append((d, name))
    distances.sort(key=lambda item: item[0])
    # Influencia principal e secundaria para transicoes mais suaves.
    chosen = distances[:2]
    raw = [math.exp(-((d / 0.34) ** 2)) for d, _ in chosen]
    total = sum(raw) or 1.0
    for (d, name), weight in zip(chosen, raw):
        groups[name].add([v.index], weight / total, "REPLACE")

arm_mod = dog.modifiers.new("Deformacao pelo esqueleto", "ARMATURE")
arm_mod.object = arm
dog.parent = arm

# ---------------- CICLO DE CAMINHADA ----------------
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 24
scene.render.fps = 24

def animate_bone(bone_name, axis, keys):
    pb = arm.pose.bones[bone_name]
    pb.rotation_mode = "XYZ"
    for frame, value in keys:
        pb.rotation_euler[axis] = value
        pb.keyframe_insert(data_path="rotation_euler", index=axis, frame=frame, group="Caminhada")
    if arm.animation_data and arm.animation_data.action:
        try:
            for fc in arm.animation_data.action.fcurves:
                if fc.data_path.endswith('"' + bone_name + '"].rotation_euler') and fc.array_index == axis:
                    fc.modifiers.new(type="CYCLES")
                    for kp in fc.keyframe_points:
                        kp.interpolation = "BEZIER"
        except Exception:
            pass

swing = math.radians(25)
animate_bone("FrontNear", 1, [(1, -swing), (7, 0), (13, swing), (19, 0), (25, -swing)])
animate_bone("RearFar", 1, [(1, swing), (7, 0), (13, -swing), (19, 0), (25, swing)])
animate_bone("FrontFar", 1, [(1, swing), (7, 0), (13, -swing), (19, 0), (25, swing)])
animate_bone("RearNear", 1, [(1, -swing), (7, 0), (13, swing), (19, 0), (25, -swing)])
animate_bone("NeckHead", 1, [(1, -0.015), (7, 0.025), (13, -0.015), (19, 0.025), (25, -0.015)])
animate_bone("Tail", 1, [(1, -0.18), (7, 0.18), (13, -0.18), (19, 0.18), (25, -0.18)])

# Pequena oscilacao vertical do corpo pelo osso Root.
root = arm.pose.bones["Root"]
for frame, z in [(1, 0.0), (7, 0.025), (13, 0.0), (19, 0.025), (25, 0.0)]:
    root.location.z = z
    root.keyframe_insert(data_path="location", index=2, frame=frame, group="Caminhada")

# Repeticao das curvas da animacao
if arm.animation_data and arm.animation_data.action:
    try:
        for fc in arm.animation_data.action.fcurves:
            fc.modifiers.new(type="CYCLES")
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
    except Exception:
        pass

# ---------------- CAMERA E LUZES: SEM GEOMETRIA DE CENARIO ----------------
if scene.world is None:
    scene.world = bpy.data.worlds.new("Fundo")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value = (0.045, 0.055, 0.075, 1)
    bg.inputs["Strength"].default_value = 0.8

bpy.ops.object.light_add(type="AREA", location=(1.5, -4.0, 4.2))
key = bpy.context.object
key.name = "Luz principal"
key.data.energy = 520
key.data.shape = "DISK"
key.data.size = 4
key.rotation_euler = (math.radians(25), 0, math.radians(-15))

bpy.ops.object.light_add(type="AREA", location=(-3.0, 2.5, 3.2))
fill = bpy.context.object
fill.name = "Luz de recorte"
fill.data.energy = 320
fill.data.size = 3
fill.rotation_euler = (math.radians(25), 0, math.radians(145))

bpy.ops.object.camera_add(location=(2.7, -6.5, 2.55))
camera = bpy.context.object
camera.name = "Camera"
target = Vector((0.0, 0.0, 1.0))
camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.type = "ORTHO"
camera.data.ortho_scale = 4.0
scene.camera = camera

scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 900
scene.render.resolution_y = 700
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "Standard"
scene.frame_set(1)

# Visualizacao da camera ao abrir o arquivo no Blender.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"

bpy.ops.object.select_all(action="DESELECT")
dog.select_set(True)
bpy.context.view_layer.objects.active = dog

# Nao ha piso, plataforma, exportacao ou salvamento automatico.
