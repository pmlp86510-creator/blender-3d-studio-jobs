import bpy
import bmesh
import math
from mathutils import Matrix, Vector, Euler

# ============================================================
#  DENTE-DE-SABRE CARTOON  -  animacao de caminhada em loop
#  Sem texturas: apenas materiais de cor solida.
# ============================================================

# ---------- 1. Limpar a cena ----------
try:
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
except Exception:
    pass
for _o in list(bpy.data.objects):
    bpy.data.objects.remove(_o, do_unlink=True)

scene = bpy.context.scene
colecao = scene.collection


# ---------- 2. Materiais (cores solidas) ----------
def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def criar_material(nome, hexa, rugosidade=0.6):
    h = hexa.lstrip("#")
    rgb = [_lin(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4)]
    cor = (rgb[0], rgb[1], rgb[2], 1.0)
    mat = bpy.data.materials.new(nome)
    mat.diffuse_color = cor
    try:
        mat.use_nodes = True
    except Exception:
        pass
    if mat.node_tree:
        for no in mat.node_tree.nodes:
            if no.type == "BSDF_PRINCIPLED":
                no.inputs["Base Color"].default_value = cor
                no.inputs["Roughness"].default_value = rugosidade
    return mat


MATERIAIS = [
    ("Pelo", "#E0913A", 0.7),
    ("PeloClaro", "#F6E0B5", 0.7),
    ("Listras", "#6B3A17", 0.7),
    ("Presas", "#FFF9EA", 0.3),
    ("OlhoBranco", "#FFFFFF", 0.25),
    ("Pupila", "#17100A", 0.2),
    ("Nariz", "#3B1E1A", 0.35),
    ("Rosa", "#EE9C8E", 0.6),
    ("Iris", "#8FCB3F", 0.25),
    ("Boca", "#7A2A2A", 0.6),
]
IDX_MAT = {}

# ---------- 3. Ossos ----------
X_DIANT, Y_DIANT = 0.26, -0.55   # pernas da frente
X_TRAS, Y_TRAS = 0.25, 0.62      # pernas de tras
Z_OMBRO, Z_JOELHO, Z_TORNOZELO = 0.95, 0.50, 0.12

OSSOS = [
    # nome, cabeca, cauda, pai
    ("Corpo", (0, 0.30, 1.00), (0, -0.40, 1.05), None),
    ("Cabeca", (0, -0.95, 1.35), (0, -1.35, 1.55), "Corpo"),
    ("Mandibula", (0, -1.32, 1.32), (0, -1.62, 1.26), "Cabeca"),
    ("Cauda1", (0, 0.98, 1.10), (0, 1.22, 1.18), "Corpo"),
    ("Cauda2", (0, 1.22, 1.18), (0, 1.46, 1.27), "Cauda1"),
]
PERNAS = []  # (prefixo, x, y)
for lado, s in (("E", 1), ("D", -1)):
    PERNAS.append(("F" + lado, s * X_DIANT, Y_DIANT))
    PERNAS.append(("T" + lado, s * X_TRAS, Y_TRAS))
for pref, x, y in PERNAS:
    OSSOS.append((pref + "_Coxa", (x, y, Z_OMBRO), (x, y, Z_JOELHO), "Corpo"))
    OSSOS.append((pref + "_Canela", (x, y, Z_JOELHO), (x, y, Z_TORNOZELO), pref + "_Coxa"))
    OSSOS.append((pref + "_Pata", (x, y, Z_TORNOZELO), (x, y - 0.22, 0.05), pref + "_Canela"))

# ---------- 4. Malha ----------
malha = bpy.data.meshes.new("DenteDeSabre_Malha")
tigre = bpy.data.objects.new("DenteDeSabre", malha)
colecao.objects.link(tigre)

for i, (nome, hexa, rug) in enumerate(MATERIAIS):
    malha.materials.append(criar_material(nome, hexa, rug))
    IDX_MAT[nome] = i

IDX_GRUPO = {}
for nome, _c, _t, _p in OSSOS:
    IDX_GRUPO[nome] = tigre.vertex_groups.new(name=nome).index

bm = bmesh.new()
camada_peso = bm.verts.layers.deform.verify()


def _finalizar(verts, osso, material):
    gi = IDX_GRUPO[osso]
    faces = set()
    for v in verts:
        v[camada_peso][gi] = 1.0
        faces.update(v.link_faces)
    mi = IDX_MAT[material]
    for f in faces:
        f.material_index = mi
        f.smooth = True


def bola(osso, material, pos, escala, rot=(0.0, 0.0, 0.0), u=24, v=14):
    """Elipsoide (esfera esticada) presa a um osso."""
    try:
        r = bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    except TypeError:
        r = bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, diameter=2.0)
    verts = r["verts"]
    m = (Matrix.Translation(Vector(pos))
         @ Euler(rot, "XYZ").to_matrix().to_4x4()
         @ Matrix.Diagonal((escala[0], escala[1], escala[2], 1.0)))
    for vt in verts:
        vt.co = m @ vt.co
    _finalizar(verts, osso, material)


def tubo(osso, material, pontos, raios, seg=14, achatar=1.0):
    """Tubo afunilado (usado nas presas)."""
    aneis = []
    for p, r in zip(pontos, raios):
        anel = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            anel.append(bm.verts.new((p[0] + r * achatar * math.cos(a), p[1] + r * math.sin(a), p[2])))
        aneis.append(anel)
    for a, b in zip(aneis[:-1], aneis[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(aneis[0])
    bm.faces.new(list(reversed(aneis[-1])))
    _finalizar([v for anel in aneis for v in anel], osso, material)


# --- Tronco ---
bola("Corpo", "Pelo", (0, -0.45, 1.05), (0.42, 0.55, 0.45))          # peito
bola("Corpo", "Pelo", (0, 0.00, 1.02), (0.38, 0.60, 0.40))           # meio
bola("Corpo", "Pelo", (0, 0.45, 1.00), (0.36, 0.55, 0.38))           # quadril
bola("Corpo", "PeloClaro", (0, 0.00, 0.88), (0.30, 0.75, 0.30))      # barriga
bola("Corpo", "Pelo", (0, -0.90, 1.32), (0.27, 0.36, 0.30), rot=(-0.5, 0, 0))  # pescoco
for y_listra in (-0.05, 0.20, 0.45):                                 # listras nas costas
    bola("Corpo", "Listras", (0, y_listra, 1.02), (0.39, 0.045, 0.41))

# --- Cabeca ---
bola("Cabeca", "Pelo", (0, -1.20, 1.52), (0.35, 0.37, 0.32))                        # cranio
bola("Cabeca", "Pelo", (0, -1.47, 1.50), (0.13, 0.20, 0.105), rot=(0.30, 0, 0))     # ponte do nariz
bola("Cabeca", "Nariz", (0, -1.685, 1.468), (0.068, 0.04, 0.042))                   # nariz
bola("Cabeca", "Nariz", (0, -1.70, 1.405), (0.011, 0.02, 0.045), u=12, v=8)         # risco abaixo do nariz
bola("Cabeca", "Boca", (0, -1.50, 1.335), (0.115, 0.15, 0.045))                     # interior da boca
for y_l, larg in ((-1.10, 0.13), (-1.21, 0.11), (-1.32, 0.085)):                    # listras da testa
    z_l = 1.52 + 0.32 * math.sqrt(1 - ((y_l + 1.20) / 0.37) ** 2)
    bola("Cabeca", "Listras", (0, y_l, z_l - 0.012), (larg, 0.03, 0.026), u=16, v=10)
for s in (1, -1):
    bola("Cabeca", "Pelo", (s * 0.25, -1.25, 1.41), (0.18, 0.21, 0.17))             # bochecha fofa
    bola("Cabeca", "PeloClaro", (s * 0.30, -1.30, 1.335), (0.125, 0.14, 0.095), rot=(0, s * 0.5, 0))  # tufo claro
    bola("Cabeca", "PeloClaro", (s * 0.095, -1.585, 1.405), (0.125, 0.125, 0.10))   # almofada do bigode
    for dx, dz in ((0.01, 0.035), (0.06, 0.005), (0.01, -0.03)):                    # pintinhas do bigode
        y_p = -1.585 - 0.125 * math.sqrt(1 - (dx / 0.125) ** 2 - (dz / 0.10) ** 2)
        bola("Cabeca", "Listras", (s * (0.095 + dx), y_p, 1.405 + dz), (0.012, 0.012, 0.012), u=8, v=6)
    # olhos grandes de cartoon
    bola("Cabeca", "OlhoBranco", (s * 0.155, -1.475, 1.615), (0.10, 0.065, 0.115), rot=(0, 0, s * 0.25))
    bola("Cabeca", "Iris", (s * 0.165, -1.515, 1.61), (0.068, 0.035, 0.08), rot=(0, 0, s * 0.25), u=20, v=12)
    bola("Cabeca", "Pupila", (s * 0.170, -1.538, 1.608), (0.036, 0.02, 0.055), rot=(0, 0, s * 0.25), u=16, v=10)
    bola("Cabeca", "OlhoBranco", (s * 0.170 + 0.028, -1.556, 1.645), (0.017, 0.01, 0.017), u=10, v=8)  # brilho
    bola("Cabeca", "Listras", (s * 0.165, -1.475, 1.735), (0.115, 0.05, 0.028), rot=(0, -s * 0.22, s * 0.25))  # sobrancelha
    # orelhas arredondadas
    bola("Cabeca", "Pelo", (s * 0.26, -1.12, 1.80), (0.125, 0.06, 0.135), rot=(0, s * 0.35, 0))
    bola("Cabeca", "Rosa", (s * 0.26, -1.155, 1.795), (0.08, 0.035, 0.09), rot=(0, s * 0.35, 0))
    # presas de sabre (longas, achatadas e curvadas para tras)
    n = 10
    pts, raios = [], []
    for i in range(n + 1):
        k = i / n
        pts.append((s * 0.125, -1.62 + 0.10 * k * k, 1.37 - 0.44 * k))
        raios.append(0.052 * (1 - k) ** 0.7 + 0.004)
    tubo("Cabeca", "Presas", pts, raios, achatar=0.7)

# --- Mandibula ---
bola("Mandibula", "PeloClaro", (0, -1.47, 1.275), (0.105, 0.17, 0.065))

# --- Cauda curta ---
bola("Cauda1", "Pelo", (0, 1.10, 1.14), (0.08, 0.17, 0.08), rot=(0.33, 0, 0))
bola("Cauda2", "Listras", (0, 1.33, 1.22), (0.07, 0.14, 0.07), rot=(0.36, 0, 0))

# --- Pernas ---
for pref, x, y in PERNAS:
    frente = pref.startswith("F")
    if frente:
        bola(pref + "_Coxa", "Pelo", (x, y, 0.73), (0.15, 0.17, 0.30))
    else:
        bola(pref + "_Coxa", "Pelo", (x, y, 0.74), (0.16, 0.24, 0.30))
    bola(pref + "_Canela", "Pelo", (x, y, 0.32), (0.11, 0.12, 0.25))
    bola(pref + "_Pata", "PeloClaro", (x, y - 0.07, 0.085), (0.14, 0.20, 0.085))
    for dx in (-0.08, 0.0, 0.08):
        bola(pref + "_Pata", "PeloClaro", (x + dx, y - 0.23, 0.06), (0.05, 0.06, 0.055), u=14, v=8)

bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bm.to_mesh(malha)
bm.free()
malha.update()

# ---------- 5. Armadura ----------
dados_arm = bpy.data.armatures.new("Esqueleto_Dados")
arm = bpy.data.objects.new("Esqueleto", dados_arm)
colecao.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for nome, cab, cau, pai in OSSOS:
    eb = dados_arm.edit_bones.new(nome)
    eb.head = cab
    eb.tail = cau
    if pai:
        eb.parent = dados_arm.edit_bones[pai]
bpy.ops.object.mode_set(mode="OBJECT")

tigre.parent = arm
mod = tigre.modifiers.new("Armature", "ARMATURE")
mod.object = arm

# ---------- 6. Animacao de caminhada (loop) ----------
FPS = 24
CICLO = 32            # quadros de um ciclo completo
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = CICLO   # quadro CICLO+1 e igual ao 1 -> loop perfeito

REPOUSO = {}
for pb in arm.pose.bones:
    pb.rotation_mode = "QUATERNION"
    REPOUSO[pb.name] = pb.bone.matrix_local.to_3x3()


def girar(nome, quadro, rx=0.0, ry=0.0, rz=0.0):
    """Gira o osso em eixos do mundo (X = lateral, Y = comprimento, Z = cima)."""
    pb = arm.pose.bones[nome]
    b = REPOUSO[nome]
    r = (Matrix.Rotation(rz, 3, "Z") @ Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rx, 3, "X"))
    pb.rotation_quaternion = (b.inverted() @ r @ b).to_quaternion()
    pb.keyframe_insert("rotation_quaternion", frame=quadro)


def mover(nome, quadro, desloc):
    pb = arm.pose.bones[nome]
    pb.location = REPOUSO[nome].inverted() @ Vector(desloc)
    pb.keyframe_insert("location", frame=quadro)


# Ordem dos passos de um felino: tras-esq, frente-esq, tras-dir, frente-dir
FASE = {"TE": 0.0, "FE": 0.25, "TD": 0.5, "FD": 0.75}
AMPLITUDE = 0.40   # balanco da perna (rad)
DOBRA = 0.85       # quanto o joelho dobra ao levantar a pata

for quadro in range(1, CICLO + 2, 2):
    t = 2 * math.pi * (quadro - 1) / CICLO

    # corpo: sobe/desce duas vezes por ciclo e balanca de leve
    mover("Corpo", quadro, (0.015 * math.sin(t), 0.0, 0.022 * math.sin(2 * t)))
    girar("Corpo", quadro, rx=0.015 * math.sin(2 * t + 0.8), ry=0.035 * math.sin(t), rz=0.03 * math.sin(t))
    # cabeca compensa e acena
    girar("Cabeca", quadro, rx=0.05 * math.sin(2 * t + 1.6), ry=-0.03 * math.sin(t), rz=-0.05 * math.sin(t))
    girar("Mandibula", quadro, rx=0.05 + 0.04 * math.sin(2 * t))
    # cauda balancando
    girar("Cauda1", quadro, rx=0.08 * math.sin(2 * t), rz=0.30 * math.sin(t))
    girar("Cauda2", quadro, rx=0.10 * math.sin(2 * t - 0.6), rz=0.35 * math.sin(t - 0.7))

    for pref, _x, _y in PERNAS:
        f = t + 2 * math.pi * FASE[pref]
        balanco = AMPLITUDE * math.sin(f)            # + = pata para a frente
        levantar = max(0.0, math.cos(f)) ** 1.3      # 1 quando a pata esta no ar
        dobra = DOBRA * levantar
        girar(pref + "_Coxa", quadro, rx=-balanco + 0.25 * levantar * (-1 if pref[0] == "F" else 0.4))
        girar(pref + "_Canela", quadro, rx=dobra)
        girar(pref + "_Pata", quadro, rx=(balanco - dobra) * 0.75 + 0.45 * levantar)

if arm.animation_data and arm.animation_data.action:
    arm.animation_data.action.name = "Andar"

scene.frame_set(1)

# ---------- 7. Luz e camera ----------
luz_dados = bpy.data.lights.new("Sol", "SUN")
luz_dados.energy = 3.0
luz = bpy.data.objects.new("Sol", luz_dados)
luz.rotation_euler = (math.radians(50), 0.0, math.radians(35))
luz.location = (3.0, -4.0, 6.0)
colecao.objects.link(luz)

cam_dados = bpy.data.cameras.new("Camera")
cam = bpy.data.objects.new("Camera", cam_dados)
cam.location = (4.6, -5.6, 2.6)
alvo = Vector((0.0, -0.2, 0.9))
cam.rotation_euler = (alvo - cam.location).to_track_quat("-Z", "Y").to_euler()
colecao.objects.link(cam)
scene.camera = cam

arm.select_set(False)
print("Dente-de-sabre criado com animacao 'Andar' (%d quadros em loop)." % CICLO)
