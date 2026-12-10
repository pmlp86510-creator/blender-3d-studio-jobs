import bpy
import math
from mathutils import Vector

# CACHORRO 3D ESTILIZADO - SEM PISO
# Modelo compacto, com caminhada em loop.
# Orientado para a direita (+X).

# Limpar a cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# Materiais
def mat(nome, cor, rug=0.75):
    m = bpy.data.materials.new(nome)
    m.diffuse_color = (*cor, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    if bs:
        bs.inputs["Base Color"].default_value = (*cor, 1)
        bs.inputs["Roughness"].default_value = rug
    return m

pelo = mat("Pelo marrom caramelo", (0.48, 0.22, 0.075))
pelo_claro = mat("Pelo dourado", (0.68, 0.37, 0.13))
creme = mat("Creme", (0.88, 0.74, 0.55))
orelha_mat = mat("Orelhas marrom escuro", (0.18, 0.06, 0.025))
rosa = mat("Interior da orelha", (0.48, 0.16, 0.13))
preto = mat("Olhos e nariz", (0.012, 0.009, 0.007), 0.25)

# Funcoes para criar formas
def suavizar(o):
    if o.type == "MESH":
        for f in o.data.polygons:
            f.use_smooth = True
    return o

def esfera(nome, pos, escala, material, pai=None, local=False):
    loc = (0, 0, 0) if (pai and local) else pos
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=loc)
    o = bpy.context.object
    o.name = nome
    o.scale = escala
    o.data.materials.append(material)
    suavizar(o)
    if pai:
        o.parent = pai
        if local:
            o.location = pos
        else:
            o.matrix_parent_inverse = pai.matrix_world.inverted()
    return o

def segmento(nome, a, b, raio_a, raio_b, material, pai=None, local=False):
    va, vb = Vector(a), Vector(b)
    delta = vb - va
    meio = (va + vb) * 0.5
    loc = (0, 0, 0) if (pai and local) else meio
    bpy.ops.mesh.primitive_cone_add(
        vertices=24, radius1=raio_a, radius2=raio_b,
        depth=delta.length, location=loc
    )
    o = bpy.context.object
    o.name = nome
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = delta.to_track_quat("Z", "Y")
    o.data.materials.append(material)
    suavizar(o)
    if pai:
        o.parent = pai
        if local:
            o.location = meio
        else:
            o.matrix_parent_inverse = pai.matrix_world.inverted()
    return o

def pivo(nome, pos):
    o = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(o)
    o.location = pos
    return o

# Corpo principal
esfera("Corpo", (-0.05, 0, 1.02), (0.82, 0.32, 0.39), pelo)
esfera("Peito", (0.52, 0, 1.06), (0.34, 0.32, 0.37), pelo_claro)
esfera("Barriga", (-0.02, 0, 0.79), (0.52, 0.27, 0.14), creme)
esfera("Pescoco", (0.66, 0, 1.25), (0.28, 0.27, 0.34), pelo)

# Cabeca em coordenadas locais do pivo
hp = pivo("Pivo da cabeca", (0.76, 0, 1.43))
esfera("Cabeca", (0.18, 0, 0.16), (0.37, 0.32, 0.35), pelo, hp, True)
esfera("Focinho", (0.45, 0, 0.015), (0.25, 0.23, 0.18), creme, hp, True)
esfera("Nariz", (0.66, 0, 0.04), (0.085, 0.12, 0.085), preto, hp, True)
esfera("Queixo", (0.45, 0, -0.09), (0.18, 0.18, 0.07), creme, hp, True)

for lado, nome in [(-1, "lado visivel"), (1, "lado oposto")]:
    esfera("Olho " + nome, (0.27, lado * 0.285, 0.24),
           (0.045, 0.035, 0.06), preto, hp, True)
    esfera("Brilho " + nome, (0.285, lado * 0.312, 0.263),
           (0.012, 0.01, 0.015), creme, hp, True)
    o = esfera("Orelha " + nome, (0.015, lado * 0.24, 0.30),
               (0.14, 0.105, 0.25), orelha_mat, hp, True)
    o.rotation_euler[1] = -0.22
    dentro = esfera("Interior " + nome, (0.035, lado * 0.322, 0.30),
                    (0.08, 0.018, 0.17), rosa, hp, True)
    dentro.rotation_euler[1] = -0.22

# Pernas: todas as pecas sao construidas em coordenadas locais do pivo.
pernas = {}
specs = [
    ("Frente proxima", 0.48, -0.22, "fp"),
    ("Frente distante", 0.48, 0.22, "fd"),
    ("Traseira proxima", -0.57, -0.22, "tp"),
    ("Traseira distante", -0.57, 0.22, "td"),
]
for nome, x, y, chave in specs:
    piv = pivo("Pivo " + nome, (x, y, 0.89))
    pernas[chave] = piv
    esfera("Parte superior " + nome, (0, 0, -0.16),
           (0.16, 0.145, 0.23), pelo_claro if "Frente" in nome else pelo,
           piv, True)
    segmento("Canela " + nome, (0, 0, -0.15), (0.025, 0, -0.58),
             0.105, 0.07, pelo, piv, True)
    esfera("Pata " + nome, (0.105, -0.005, -0.61),
           (0.18, 0.135, 0.095), creme, piv, True)

# Cauda em pivo local
tp = pivo("Pivo da cauda", (-0.78, 0, 1.18))
segmento("Cauda", (0, 0, 0), (-0.48, 0, 0.29),
         0.105, 0.06, pelo_claro, tp, True)
esfera("Ponta da cauda", (-0.49, 0, 0.30),
       (0.10, 0.09, 0.10), pelo_claro, tp, True)

# Animacao de caminhada em loop
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 24
scene.render.fps = 24

def key_rotation(obj, axis, values):
    for frame, value in values:
        obj.rotation_euler[axis] = value
        obj.keyframe_insert(data_path="rotation_euler", index=axis, frame=frame)
    if obj.animation_data and obj.animation_data.action:
        try:
            for fc in obj.animation_data.action.fcurves:
                if fc.data_path == "rotation_euler" and fc.array_index == axis:
                    fc.modifiers.new("CYCLES")
        except Exception:
            pass

amp = 0.48
patterns = {
    "fp": [(1, -amp), (7, 0), (13, amp), (19, 0), (25, -amp)],
    "td": [(1, amp), (7, 0), (13, -amp), (19, 0), (25, amp)],
    "fd": [(1, amp), (7, 0), (13, -amp), (19, 0), (25, amp)],
    "tp": [(1, -amp), (7, 0), (13, amp), (19, 0), (25, -amp)],
}
for nome, pontos in patterns.items():
    key_rotation(pernas[nome], 1, pontos)

key_rotation(hp, 1, [(1, -0.02), (7, 0.035), (13, -0.02), (19, 0.035), (25, -0.02)])
key_rotation(tp, 1, [(1, -0.25), (7, 0.25), (13, -0.25), (19, 0.25), (25, -0.25)])

# Iluminacao: sem criar plano, piso ou qualquer superficie de chao.
world = scene.world
if world:
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.055, 0.065, 0.085, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7

bpy.ops.object.light_add(type="AREA", location=(1.5, -4.0, 4.5))
key = bpy.context.object
key.name = "Luz principal"
key.data.energy = 550
key.data.shape = "DISK"
key.data.size = 4
key.rotation_euler = (math.radians(25), 0, math.radians(-15))

bpy.ops.object.light_add(type="AREA", location=(-3, 2.5, 3))
fill = bpy.context.object
fill.name = "Luz suave"
fill.data.energy = 300
fill.data.size = 3
fill.rotation_euler = (math.radians(25), 0, math.radians(145))

# Camera enquadrando apenas o cachorro
bpy.ops.object.camera_add(location=(2.7, -6.2, 2.5))
cam = bpy.context.object
cam.name = "Camera do cachorro"
target = Vector((0.0, 0.0, 0.95))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.type = "ORTHO"
cam.data.ortho_scale = 3.8
scene.camera = cam

# Configuracao de render e quadro inicial
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 900
scene.render.resolution_y = 700
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "Standard"
scene.frame_set(1)

# Deixar a viewport na camera, sem adicionar piso.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"

bpy.ops.object.select_all(action="DESELECT")
corpo = bpy.data.objects.get("Corpo")
corpo.select_set(True)
bpy.context.view_layer.objects.active = corpo
