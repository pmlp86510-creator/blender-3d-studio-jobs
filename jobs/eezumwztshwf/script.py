import bpy
import math
from mathutils import Vector

# CHIMPANZÉ CARTOON 3D — MALHA ORGÂNICA REMESHADA
# Blender 3.6+ / 4.x
# Cria uma malha corporal contínua por união de volumes e Voxel Remesh.
# Não salva nem exporta arquivos.

# ------------------------------------------------------------
# 1. CENA LIMPA
# ------------------------------------------------------------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# ------------------------------------------------------------
# 2. MATERIAIS
# ------------------------------------------------------------
def make_mat(name, color, roughness=0.78):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*color, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = roughness
    return m

fur = make_mat("Pelagem | marrom chocolate", (0.105, 0.039, 0.020))
fur_hi = make_mat("Pelagem | áreas iluminadas", (0.16, 0.061, 0.029))
skin = make_mat("Pele | caramelo", (0.48, 0.235, 0.105), 0.62)
skin_hi = make_mat("Focinho | castanho claro", (0.62, 0.34, 0.17), 0.58)
ear_dark = make_mat("Orelha | interior", (0.27, 0.075, 0.038), 0.68)
eye_white = make_mat("Olhos | âmbar claro", (0.82, 0.63, 0.34), 0.3)
iris_mat = make_mat("Íris", (0.20, 0.075, 0.022), 0.28)
black = make_mat("Pupilas e narinas", (0.008, 0.004, 0.002), 0.22)
mouth_mat = make_mat("Interior da boca", (0.055, 0.009, 0.008), 0.8)
teeth_mat = make_mat("Dentes", (0.88, 0.78, 0.60), 0.35)

# ------------------------------------------------------------
# 3. FERRAMENTAS DE MODELAGEM
# ------------------------------------------------------------
def add_uv(name, loc, scale, mat=None, seg=40, rings=28):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    if mat:
        ob.data.materials.append(mat)
    return ob

def add_limb_volume(name, p1, p2, radius1, radius2, mat):
    """Volume orgânico entre dois pontos; será fundido ao corpo no remesh."""
    a, b = Vector(p1), Vector(p2)
    d = b-a
    ob = add_uv(name, (a+b)/2, (radius1, radius2, d.length*0.62), mat)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("Z", "Y")
    return ob

def join_and_voxel_remesh(objects, name, voxel=0.035, smooth_steps=5):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    body = bpy.context.object
    body.name = name

    # Remesh voxel une os volumes sobrepostos numa única superfície orgânica.
    body.data.remesh_voxel_size = voxel
    body.data.remesh_voxel_adaptivity = 0.0
    bpy.ops.object.voxel_remesh()

    # Suavização de superfície, mantendo a silhueta arredondada.
    bpy.ops.object.mode_set(mode="SCULPT")
    bpy.context.tool_settings.sculpt.detail_type_method = "VOXEL"
    bpy.context.tool_settings.sculpt.constant_detail_resolution = 10
    bpy.ops.object.mode_set(mode="OBJECT")

    sm = body.modifiers.new("Suavização de escultura", "SMOOTH")
    sm.factor = 1.25
    sm.iterations = smooth_steps
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.modifier_apply(modifier=sm.name)
    for poly in body.data.polygons:
        poly.use_smooth = True
    return body

def tube_curve(name, pts, radius, mat):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = 24
    cu.bevel_depth = radius
    cu.bevel_resolution = 5
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts)-1)
    for bp, co in zip(sp.bezier_points, pts):
        bp.co = co
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob

# ------------------------------------------------------------
# 4. VOLUMES PRINCIPAIS DO CORPO
#    Orientação: rosto para -Y, topo em Z.
#    Os volumes se sobrepõem e serão fundidos numa malha única.
# ------------------------------------------------------------
parts = []
parts.append(add_uv("Volume tronco", (0, 0.10, 1.72), (0.67, 0.91, 0.78), fur))
parts.append(add_uv("Volume tórax", (0, -0.36, 1.92), (0.63, 0.58, 0.66), fur))
parts.append(add_uv("Volume ombros", (0, -0.20, 2.18), (0.72, 0.52, 0.48), fur))
parts.append(add_uv("Volume quadril", (0, 0.54, 1.48), (0.63, 0.60, 0.56), fur))
parts.append(add_uv("Volume pescoço", (0, -0.43, 2.43), (0.46, 0.46, 0.49), fur))
parts.append(add_uv("Crânio", (0, -0.64, 2.88), (0.62, 0.53, 0.66), fur))
parts.append(add_uv("Testa", (0, -0.86, 3.12), (0.49, 0.30, 0.34), fur_hi))

# Braços longos dianteiros, com transições largas nos ombros e cotovelos.
for s in (-1, 1):
    parts.append(add_limb_volume("Braço superior", (s*0.50, -0.18, 2.20),
                                 (s*0.76, -0.42, 1.50), 0.255, 0.245, fur))
    parts.append(add_uv("Cotovelo", (s*0.76, -0.42, 1.50), (0.245, 0.25, 0.25), fur))
    parts.append(add_limb_volume("Antebraço", (s*0.76, -0.42, 1.52),
                                 (s*0.83, -0.88, 0.69), 0.205, 0.205, fur))
    parts.append(add_uv("Palma", (s*0.83, -0.94, 0.55), (0.25, 0.25, 0.14), fur))

# Pernas traseiras dobradas.
for s in (-1, 1):
    parts.append(add_limb_volume("Coxa", (s*0.42, 0.48, 1.50),
                                 (s*0.58, -0.02, 0.91), 0.29, 0.27, fur))
    parts.append(add_uv("Joelho", (s*0.58, -0.02, 0.91), (0.25, 0.26, 0.24), fur))
    parts.append(add_limb_volume("Perna inferior", (s*0.58, -0.02, 0.92),
                                 (s*0.55, -0.58, 0.43), 0.18, 0.18, fur))
    parts.append(add_uv("Pé traseiro", (s*0.55, -0.77, 0.34), (0.24, 0.36, 0.13), fur))

body = join_and_voxel_remesh(parts, "CHIMPANZÉ | MALHA ORGÂNICA CONTÍNUA", 0.032, 6)

# ------------------------------------------------------------
# 5. CAUDA ESCULPIDA COMO VOLUME CONTÍNUO
# ------------------------------------------------------------
tail_parts = []
tail_pts = [
    (0, 0.72, 1.52), (0.02, 1.08, 1.43), (0.03, 1.48, 1.61),
    (0.02, 1.77, 1.98), (0.00, 1.77, 2.36), (-0.02, 1.54, 2.58),
    (-0.02, 1.30, 2.48)
]
# Segmentos espessos sobrepostos são remeshados juntos.
for i in range(len(tail_pts)-1):
    tail_parts.append(add_limb_volume("Segmento cauda", tail_pts[i], tail_pts[i+1],
                                      0.105, 0.105, fur))
tail = join_and_voxel_remesh(tail_parts, "Cauda | malha orgânica", 0.025, 3)

# ------------------------------------------------------------
# 6. FACE: planos de pele e volumes faciais suaves
# ------------------------------------------------------------
add_uv("Máscara facial", (0, -1.045, 2.82), (0.455, 0.16, 0.455), skin)
for s in (-1, 1):
    add_uv("Bochecha", (s*0.285, -1.105, 2.73), (0.205, 0.13, 0.235), skin_hi)
add_uv("Focinho", (0, -1.19, 2.73), (0.30, 0.20, 0.205), skin_hi)
add_uv("Queixo", (0, -1.12, 2.535), (0.29, 0.14, 0.145), skin)
add_uv("Linha da boca", (0, -1.255, 2.575), (0.205, 0.025, 0.035), mouth_mat)
add_uv("Nariz", (0, -1.365, 2.805), (0.155, 0.075, 0.095), skin)
for s in (-1, 1):
    add_uv("Narina", (s*0.067, -1.429, 2.80), (0.030, 0.012, 0.021), black, 24, 16)

# Olhos voltados para a câmera frontal, com sobrancelhas pesadas.
for s in (-1, 1):
    add_uv("Pálpebra", (s*0.225, -1.145, 3.015), (0.178, 0.075, 0.132), skin)
    add_uv("Olho", (s*0.225, -1.204, 3.018), (0.093, 0.043, 0.084), eye_white)
    add_uv("Íris", (s*0.225, -1.242, 3.012), (0.046, 0.022, 0.056), iris_mat)
    add_uv("Pupila", (s*0.225, -1.261, 3.012), (0.024, 0.012, 0.039), black, 24, 16)
    add_uv("Reflexo", (s*0.239, -1.274, 3.038), (0.012, 0.007, 0.014), eye_white, 16, 12)
    brow = add_uv("Sobrancelha", (s*0.225, -1.16, 3.145), (0.205, 0.105, 0.068), fur)
    brow.rotation_euler[1] = -s*0.14

# Orelhas grandes, integradas visualmente à cabeça.
for s in (-1, 1):
    add_uv("Orelha externa", (s*0.615, -0.62, 2.91), (0.225, 0.16, 0.285), skin)
    add_uv("Orelha interna", (s*0.665, -0.755, 2.91), (0.132, 0.045, 0.19), ear_dark)
    add_uv("Relevo da orelha", (s*0.65, -0.79, 2.90), (0.060, 0.022, 0.095), skin_hi)

# Dedos das mãos e pés: volumes arredondados, não blocos.
for s in (-1, 1):
    # Mão dianteira: dedos voltados para a frente.
    for j in range(4):
        x = s*0.83 + (j-1.5)*0.105
        add_limb_volume("Dedo da mão",
                        (x, -1.00, 0.54),
                        (x, -1.285-(0.025 if j in (1,2) else 0), 0.49),
                        0.050, 0.050, skin)
        add_uv("Unha", (x, -1.305-(0.025 if j in (1,2) else 0), 0.50),
               (0.030, 0.018, 0.014), skin_hi, 20, 12)
    add_limb_volume("Polegar", (s*0.64, -1.00, 0.56), (s*0.55, -1.17, 0.49),
                    0.061, 0.061, skin)

    # Dedos dos pés traseiros.
    for j in range(4):
        x = s*0.55 + (j-1.5)*0.10
        add_limb_volume("Dedo do pé", (x, -0.88, 0.32),
                        (x, -1.09-(0.02 if j in (1,2) else 0), 0.29),
                        0.044, 0.044, skin)

# ------------------------------------------------------------
# 7. PEITO E BARRIGA EM TOM MAIS QUENTE
#    Uma superfície oval acompanha o volume do tórax.
# ------------------------------------------------------------
chest = add_uv("Área de peito caramelo", (0, -0.785, 1.72), (0.43, 0.055, 0.56), skin)
chest.rotation_euler[1] = 0.06

# ------------------------------------------------------------
# 8. PEQUENAS MECHAS ESCULPIDAS NA SILHUETA
# ------------------------------------------------------------
for s in (-1, 1):
    for i in range(3):
        tuft = add_uv("Mecha lateral", (s*(0.48+i*0.035), -0.36, 2.25-i*0.12),
                      (0.105, 0.13, 0.17), fur_hi, 24, 16)
        tuft.rotation_euler[1] = s*0.22

# ------------------------------------------------------------
# 9. APRESENTAÇÃO SIMPLES — SEM OBJETOS DECORATIVOS
# ------------------------------------------------------------
def area(name, loc, power, size, color):
    bpy.ops.object.light_add(type="AREA", location=loc)
    lamp = bpy.context.object
    lamp.name = name
    lamp.data.energy = power
    lamp.data.shape = "DISK"
    lamp.data.size = size
    lamp.data.color = color
    lamp.rotation_euler = (Vector((0, 0, 1.6))-lamp.location).to_track_quat("-Z", "Y").to_euler()

area("Luz principal", (4, -6, 6), 900, 4.5, (1.0, 0.78, 0.60))
area("Luz de preenchimento", (-4, -4, 3.8), 650, 4.0, (0.68, 0.78, 1.0))
area("Luz traseira", (1, 4, 5), 1000, 3.0, (1.0, 0.52, 0.30))

bpy.ops.object.camera_add(location=(4.0, -8.6, 3.5))
cam = bpy.context.object
cam.name = "Câmera"
target = Vector((0, -0.05, 1.58))
cam.rotation_euler = (target-cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 52
bpy.context.scene.camera = cam

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1100
scene.render.resolution_y = 1100
scene.render.resolution_percentage = 100
scene.world.color = (0.018, 0.018, 0.018)

# Deixa a malha principal ativa para facilitar a inspeção e edição.
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
bpy.context.view_layer.objects.active = body

print("Chimpanzé criado com malha corporal contínua por Voxel Remesh.")
