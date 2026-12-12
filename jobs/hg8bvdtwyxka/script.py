import bpy
import math

# Limpar cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 240

# ---------- Materiais (biblioteca MAT do site) ----------
MAT.create("Lataria", "metal", color="#1f5fbf", roughness=0.3)
MAT.procedural_texture("Lataria", "ruido")
MAT.relief("Lataria", 0.1)
MAT.create("Faixa", "plastico", color="#f2f2f2", roughness=0.4)
MAT.create("Vidro", "vidro", color="#1a2533", roughness=0.05)
MAT.create("Pneu", "borracha", color="#111111", roughness=0.9)
MAT.procedural_texture("Pneu", "ruido")
MAT.create("Aro", "metal", color="#c0c0c0", roughness=0.2)
MAT.create("Farol", "plastico", color="#fff6cc", roughness=0.1)
MAT.create("Lanterna", "plastico", color="#cc1111", roughness=0.2)
MAT.create("Porta", "metal", color="#173f80", roughness=0.3)
MAT.create("Chao", "plastico", color="#555555", roughness=0.9)

def cubo(nome, loc, escala, mat):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object
    o.name = nome
    o.scale = escala
    bpy.ops.object.transform_apply(scale=True)
    MAT.apply(nome, mat)
    return o

# ---------- Carroceria (comprimento X=12m, largura Y=2.5m, altura 4.2m) ----------
corpo = cubo("Corpo", (0, 0, 2.4), (6.0, 1.25, 1.8), "Lataria")
bev = corpo.modifiers.new("Bevel", "BEVEL"); bev.width = 0.12; bev.segments = 3
cubo("FaixaCentral", (0, 0, 2.3), (6.02, 1.27, 0.08), "Faixa")
cubo("FaixaInferior", (0, 0, 0.95), (6.02, 1.27, 0.06), "Faixa")

# Janelas laterais - andar inferior e superior
for lado in (1, -1):
    y = 1.26 * lado
    for i in range(6):
        x = -4.5 + i * 1.55
        if lado == -1 or x < 3.5:
            cubo(f"JanelaInf_{lado}_{i}", (x, y, 1.75), (0.65, 0.02, 0.45), "Vidro")
    for i in range(7):
        x = -4.8 + i * 1.5
        cubo(f"JanelaSup_{lado}_{i}", (x, y, 3.3), (0.65, 0.02, 0.55), "Vidro")

# Para-brisas
cubo("ParaBrisaInf", (6.01, 0, 1.75), (0.02, 1.1, 0.6), "Vidro")
cubo("ParaBrisaSup", (6.01, 0, 3.3), (0.02, 1.1, 0.6), "Vidro")
cubo("VidroTraseiro", (-6.01, 0, 3.3), (0.02, 1.0, 0.5), "Vidro")

# Faróis e lanternas
for y in (0.85, -0.85):
    cubo(f"Farol_{y}", (6.02, y, 1.0), (0.03, 0.25, 0.12), "Farol")
    cubo(f"Lanterna_{y}", (-6.02, y, 1.0), (0.03, 0.2, 0.15), "Lanterna")

# ---------- Porta (lado direito, dianteira) com dobradiça ----------
bpy.ops.object.empty_add(location=(5.5, 1.28, 1.4))
dobradica = bpy.context.active_object
dobradica.name = "DobradicaPorta"
porta = cubo("Porta", (5.5 - 0.5, 1.28, 1.4), (0.5, 0.03, 0.85), "Porta")
cubo("VidroPorta", (5.0, 1.315, 1.65), (0.4, 0.01, 0.45), "Vidro")
vp = bpy.data.objects["VidroPorta"]
porta.parent = dobradica; porta.matrix_parent_inverse = dobradica.matrix_world.inverted()
vp.parent = dobradica; vp.matrix_parent_inverse = dobradica.matrix_world.inverted()

# Porta: fechada(1) abre(30) aberta(60) fecha(90) fechada
for f, ang in [(1, 0), (30, 85), (60, 85), (90, 0), (240, 0)]:
    dobradica.rotation_euler = (0, 0, math.radians(ang))
    dobradica.keyframe_insert("rotation_euler", frame=f)

# ---------- Rodas ----------
def roda(nome, x, y):
    bpy.ops.object.empty_add(location=(x, y, 0.55))
    piv = bpy.context.active_object; piv.name = nome + "_Direcao"
    bpy.ops.mesh.primitive_cylinder_add(radius=0.55, depth=0.35, vertices=32,
                                        location=(x, y, 0.55), rotation=(math.radians(90), 0, 0))
    pneu = bpy.context.active_object; pneu.name = nome
    MAT.apply(nome, "Pneu")
    bpy.ops.mesh.primitive_cylinder_add(radius=0.32, depth=0.37, vertices=24,
                                        location=(x, y, 0.55), rotation=(math.radians(90), 0, 0))
    aro = bpy.context.active_object; aro.name = nome + "_Aro"
    MAT.apply(aro.name, "Aro")
    # raios (para ver o giro)
    for k in range(4):
        bpy.ops.mesh.primitive_cube_add(location=(x, y, 0.55))
        r = bpy.context.active_object; r.name = f"{nome}_Raio{k}"
        r.scale = (0.3, 0.19, 0.03); r.rotation_euler = (0, math.radians(45 * k), 0)
        MAT.apply(r.name, "Pneu")
        r.parent = pneu; r.matrix_parent_inverse = pneu.matrix_world.inverted()
    aro.parent = pneu; aro.matrix_parent_inverse = pneu.matrix_world.inverted()
    pneu.parent = piv; pneu.matrix_parent_inverse = piv.matrix_world.inverted()
    return piv, pneu

rodas = []
dianteiras = []
for nome, x, y in [("RodaDE", 4.3, 1.1), ("RodaDD", 4.3, -1.1),
                   ("RodaT1E", -3.2, 1.1), ("RodaT1D", -3.2, -1.1),
                   ("RodaT2E", -4.5, 1.1), ("RodaT2D", -4.5, -1.1)]:
    piv, pneu = roda(nome, x, y)
    rodas.append(pneu)
    if nome.startswith("RodaD"):
        dianteiras.append(piv)

# Giro de todas as rodas (simultâneo, contínuo)
for p in rodas:
    p.rotation_mode = "XYZ"
    base = p.rotation_euler.copy()
    p.keyframe_insert("rotation_euler", frame=1)
    p.rotation_euler = (base[0], base[1] + math.radians(360 * 8), base[2])
    p.keyframe_insert("rotation_euler", frame=240)
    for fc in p.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"

# Direção: rodas dianteiras viram juntas direita/esquerda
for piv in dianteiras:
    for f, ang in [(1, 0), (100, 0), (130, -30), (160, 0), (190, 30), (220, 0), (240, 0)]:
        piv.rotation_euler = (0, 0, math.radians(ang))
        piv.keyframe_insert("rotation_euler", frame=f)

# ---------- Chão, luz e câmera ----------
cubo("Chao", (0, 0, -0.01), (20, 20, 0.01), "Chao")
bpy.ops.object.light_add(type="SUN", location=(10, 10, 15))
bpy.context.active_object.data.energy = 4
bpy.ops.object.camera_add(location=(16, 12, 7))
cam = bpy.context.active_object
cam.rotation_euler = (math.radians(70), 0, math.radians(126))
scene.camera = cam

MAT.bake("*")
