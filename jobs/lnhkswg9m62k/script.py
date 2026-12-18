import bpy, bmesh, math
from mathutils import Vector

# =====================================================================
# Personagem humanoide low poly COM ESQUELETO E ANIMAÇÕES, para o Godot.
# Animações criadas: idle, walk, run, attack, hit, death
# O personagem olha para +Y no Blender (vira -Z no glTF/Godot = frente).
# =====================================================================
VARIANT = "enemy"    # "player" = herói azul | "enemy" = zumbi

PALETTES = {
    "player": dict(skin="#F5C79E", shirt="#3373D9", pants="#333852", blade="#CCD9E6"),
    "enemy":  dict(skin="#8CBF80", shirt="#8C2626", pants="#333333", blade="#807366"),
}
P = PALETTES[VARIANT]
FPS = 24

# ---------------------------------------------------------------- limpar cena
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for act in list(bpy.data.actions):
    bpy.data.actions.remove(act)
scene = bpy.context.scene
scene.render.fps = FPS

# ---------------------------------------------------------------- materiais
def hex_to_rgba(h):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), 1.0)

_mats = {}
def material(name, hexcolor, metallic=0.0, rough=0.85):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_rgba(hexcolor)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    _mats[name] = m
    return m

SKIN = material("Pele", P["skin"])
SHIRT = material("Camisa", P["shirt"])
PANTS = material("Calca", P["pants"])
SHOES = material("Sapato", "#1F1A1A")
HAIR = material("Cabelo", "#33210F")
BELT = material("Cinto", "#40260F")
GOLD = material("Guarda", "#CCA633", metallic=0.8, rough=0.4)
BLADE = material("Lamina", P["blade"], metallic=0.8, rough=0.3)
EYE = material("Olho", "#0D0D0D")

# ---------------------------------------------------------------- esqueleto
amt = bpy.data.armatures.new("HumanoidRig")
rig = bpy.data.objects.new("Armature", amt)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")

BONES = [
    ("root",  (0, 0, 0),         (0, 0, 0.2),       None),
    ("hips",  (0, 0, 0.8),       (0, 0, 0.88),      "root"),
    ("spine", (0, 0, 0.88),      (0, 0, 1.42),      "hips"),
    ("head",  (0, 0, 1.42),      (0, 0, 1.82),      "spine"),
    ("arm_L", (-0.34, 0, 1.34),  (-0.34, 0, 0.74),  "spine"),
    ("arm_R", (0.34, 0, 1.34),   (0.34, 0, 0.74),   "spine"),
    ("leg_L", (-0.13, 0, 0.8),   (-0.13, 0, 0.04),  "hips"),
    ("leg_R", (0.13, 0, 0.8),    (0.13, 0, 0.04),   "hips"),
]
for name, head, tail, parent in BONES:
    eb = amt.edit_bones.new(name)
    eb.head = head
    eb.tail = tail
    eb.roll = 0.0
    if parent:
        eb.parent = amt.edit_bones[parent]
bpy.ops.object.mode_set(mode="OBJECT")

# ---------------------------------------------------------------- malha (peças presas aos ossos)
parts = []

def _finish(me, name, mat, bone, smooth=False):
    me.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    scene.collection.objects.link(obj)
    vg = obj.vertex_groups.new(name=bone)
    vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    parts.append(obj)

def box(name, size, loc, mat, bone):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
        v.co += Vector(loc)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    _finish(me, name, mat, bone)

def sphere(name, radius, loc, mat, bone):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=radius)
    for v in bm.verts:
        v.co += Vector(loc)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    _finish(me, name, mat, bone, smooth=True)

# Tronco
box("Peito", (0.5, 0.3, 0.6), (0, 0, 1.1), SHIRT, "spine")
box("Cinto", (0.52, 0.32, 0.08), (0, 0, 0.84), BELT, "hips")
# Cabeça
sphere("Cabeca", 0.19, (0, 0, 1.62), SKIN, "head")
box("Cabelo", (0.38, 0.38, 0.1), (0, -0.02, 1.78), HAIR, "head")
box("OlhoE", (0.05, 0.02, 0.05), (-0.07, 0.18, 1.64), EYE, "head")
box("OlhoD", (0.05, 0.02, 0.05), (0.07, 0.18, 1.64), EYE, "head")
# Braços
for side, sx, bone in (("E", -1, "arm_L"), ("D", 1, "arm_R")):
    box("Braco" + side, (0.14, 0.14, 0.5), (0.34 * sx, 0, 1.09), SHIRT, bone)
    box("Mao" + side, (0.15, 0.15, 0.14), (0.34 * sx, 0, 0.79), SKIN, bone)
# Pernas
for side, sx, bone in (("E", -1, "leg_L"), ("D", 1, "leg_R")):
    box("Perna" + side, (0.18, 0.2, 0.72), (0.13 * sx, 0, 0.44), PANTS, bone)
    box("Sapato" + side, (0.2, 0.3, 0.12), (0.13 * sx, 0.05, 0.06), SHOES, bone)
# Espada na mão direita (aponta para frente, +Y)
box("EspadaCabo", (0.05, 0.2, 0.05), (0.34, -0.04, 0.79), BELT, "arm_R")
box("EspadaGuarda", (0.22, 0.05, 0.05), (0.34, 0.08, 0.79), GOLD, "arm_R")
box("EspadaLamina", (0.04, 0.8, 0.09), (0.34, 0.5, 0.79), BLADE, "arm_R")

# Junta tudo numa malha só (menos chamadas de desenho no celular)
final = parts
try:
    with bpy.context.temp_override(active_object=parts[0], selected_objects=parts,
                                   selected_editable_objects=parts):
        bpy.ops.object.join()
    final = [parts[0]]
except Exception as e:
    print("Aviso: nao foi possivel juntar as pecas:", e)

for i, obj in enumerate(final):
    if len(final) == 1:
        obj.name = "Humanoid"
        obj.data.name = "HumanoidMesh"
    obj.parent = rig
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = rig

# ---------------------------------------------------------------- animações
ad = rig.animation_data_create()
pb = rig.pose.bones
for b in pb:
    b.rotation_mode = "XYZ"

def clear_pose():
    for b in pb:
        b.rotation_euler = (0, 0, 0)
        b.location = (0, 0, 0)

def key(frame, rot=None, loc=None):
    # rotação em X = balançar para frente/trás; em Y (osso vertical) = giro do tronco
    clear_pose()
    for n, r in (rot or {}).items():
        pb[n].rotation_euler = r
    for n, l in (loc or {}).items():
        pb[n].location = l
    for b in pb:
        b.keyframe_insert("rotation_euler", frame=frame)
        b.keyframe_insert("location", frame=frame)

def begin(name):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    ad.action = act
    return act

def end(name, act):
    track = ad.nla_tracks.new()
    track.name = name
    track.strips.new(name, 1, act)
    ad.action = None

def cycle(name, length, step, amp, arm_amp, lean, bob_amp):
    act = begin(name)
    f = 1
    while f <= length + 1:
        t = (f - 1) / float(length)
        s = math.sin(2 * math.pi * t)
        bob = abs(s) * bob_amp
        key(f,
            {"leg_L": (s * amp, 0, 0), "leg_R": (-s * amp, 0, 0),
             "arm_L": (-s * arm_amp, 0, 0), "arm_R": (0.3 + s * arm_amp, 0, 0),
             "spine": (lean, 0, 0)},
            {"hips": (0, bob, 0)})
        f += step
    end(name, act)

# idle (respiração suave)
act = begin("idle")
key(1, {"arm_R": (0.3, 0, 0)})
key(25, {"arm_R": (0.33, 0, 0), "arm_L": (0.03, 0, 0), "spine": (0.02, 0, 0), "head": (0.02, 0, 0)})
key(49, {"arm_R": (0.3, 0, 0)})
end("idle", act)

# walk (ciclo de 0,75 s) e run (ciclo de 0,5 s)
cycle("walk", 18, 2, 0.6, 0.55, -0.06, 0.04)
cycle("run", 12, 2, 0.95, 0.85, -0.3, 0.07)

# attack (0,5 s): levanta a espada e corta para a frente
act = begin("attack")
key(1, {"arm_R": (0.3, 0, 0)})
key(5, {"arm_R": (2.6, 0, 0), "arm_L": (0.5, 0, 0), "spine": (0.1, -0.5, 0)})
key(8, {"arm_R": (0.1, 0, 0), "arm_L": (0.5, 0, 0), "spine": (-0.25, 0.6, 0)})
key(13, {"arm_R": (0.3, 0, 0)})
end("attack", act)

# hit (0,35 s): tronco para trás e braços abertos
act = begin("hit")
key(1, {"arm_R": (0.3, 0, 0)})
key(4, {"spine": (0.5, 0, 0), "head": (0.4, 0, 0), "arm_L": (1.0, 0, 0), "arm_R": (1.3, 0, 0)})
key(9, {"arm_R": (0.3, 0, 0)})
end("hit", act)

# death (0,7 s): cai de costas e fica no chão
act = begin("death")
key(1, {"arm_R": (0.3, 0, 0)})
key(17, {"root": (math.pi / 2, 0, 0), "arm_L": (2.4, 0, 0), "arm_R": (2.4, 0, 0)},
    {"root": (0, 0.15, 0)})
end("death", act)

clear_pose()
scene.frame_start = 1
scene.frame_end = 49
bpy.context.view_layer.objects.active = rig
print("OK:", VARIANT, "- animacoes:", [t.name for t in ad.nla_tracks])
