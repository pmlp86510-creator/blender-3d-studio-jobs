# ============================================================
# CHEVROLET C10 - CAMINHAO CACAMBA 3D
# Blender 3.6+ / 4.x
# Eixos: comprimento X, largura Y, altura Z
# Execute este arquivo no CloudForge / Blender.
# ============================================================

import bpy
import math
from mathutils import Vector

# ---------- CENA ----------
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.materials,):
    pass

# Unidades em metros aproximados. Frente do veiculo = -X.
def mat(name, color, metallic=0.0, rough=0.4):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = rough
    return m

BLUE = mat("Azul - pintura brilhante", (0.012, 0.16, 0.72), 0.62, 0.23)
BLUE_DARK = mat("Azul escuro - detalhes", (0.008, 0.045, 0.20), 0.5, 0.28)
TIRE = mat("Borracha preta", (0.012, 0.014, 0.018), 0.0, 0.82)
TREAD = mat("Borracha dos sulcos", (0.025, 0.028, 0.032), 0.0, 0.9)
RIM = mat("Aco das rodas", (0.52, 0.56, 0.60), 0.82, 0.24)
RIM_DARK = mat("Aco escuro", (0.12, 0.15, 0.18), 0.8, 0.3)
CHROME = mat("Cromado", (0.72, 0.78, 0.83), 0.9, 0.18)
BLACK = mat("Preto fosco", (0.018, 0.022, 0.028), 0.15, 0.48)
GLASS = mat("Vidro fumê", (0.018, 0.055, 0.085), 0.35, 0.16)
GLASS_LIGHT = mat("Reflexo do vidro", (0.16, 0.28, 0.38), 0.55, 0.2)
BED = mat("Cacamba cinza grafite", (0.30, 0.34, 0.39), 0.72, 0.32)
BED_DARK = mat("Interior da cacamba", (0.17, 0.20, 0.24), 0.45, 0.45)
RED = mat("Vermelho das lanternas", (0.8, 0.012, 0.018), 0.25, 0.22)
AMBER = mat("Laranja das setas", (1.0, 0.25, 0.015), 0.2, 0.22)
WHITE = mat("Branco dos farois", (0.9, 0.88, 0.72), 0.1, 0.2)
SEAT = mat("Interior escuro", (0.035, 0.045, 0.055), 0.0, 0.7)

def finish(obj, material, bevel=0.0):
    if material: obj.data.materials.append(material)
    if bevel and obj.type == 'MESH':
        mod = obj.modifiers.new("Arestas arredondadas", 'BEVEL')
        mod.width = bevel
        mod.segments = 6
        mod.profile = 0.5
        mod2 = obj.modifiers.new("Normais suaves", 'WEIGHTED_NORMAL')
    return obj

def cube(name, loc, scale, material, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, material, bevel)

def cyl(name, loc, radius, depth, material, axis='Y', vertices=48, bevel=0.015):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o = bpy.context.object
    o.name = name
    if axis == 'Y': o.rotation_euler[0] = math.radians(90)
    elif axis == 'X': o.rotation_euler[1] = math.radians(90)
    return finish(o, material, bevel)

def uvball(name, loc, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for p in o.data.polygons: p.use_smooth=True
    return finish(o, material)

def beam(name, a, b, radius, material, vertices=16):
    a,b=Vector(a),Vector(b); d=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=d.length, location=(a+b)/2)
    o=bpy.context.object; o.name=name; o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    return finish(o, material, 0.012)

def panel(name, verts, material):
    mesh=bpy.data.meshes.new(name+"Mesh"); mesh.from_pydata(verts, [], [tuple(range(len(verts)))])
    mesh.materials.append(material); mesh.update()
    o=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(o)
    solid=o.modifiers.new("Espessura", 'SOLIDIFY'); solid.thickness=0.035
    bevel=o.modifiers.new("Bordas", 'BEVEL'); bevel.width=0.045; bevel.segments=4
    o.modifiers.new("Normais", 'WEIGHTED_NORMAL')
    for poly in o.data.polygons: poly.use_smooth = True
    return o

# ---------- CHASSI E EIXOS ----------
cube("Chassi principal", (0.25,0,0.86), (5.45,0.82,0.22), BLACK, 0.08)
for y in (-0.36,0.36):
    cube("Longarina do chassi", (0.25,y,0.78), (5.35,0.12,0.24), RIM_DARK, 0.025)
for x in (-1.72,2.05):
    cyl("Eixo", (x,0,0.72), 0.10, 2.0, RIM_DARK, 'Y')
    cube("Feixe de mola", (x,0,0.65), (0.95,0.10,0.08), RIM_DARK, 0.025)

# ---------- RODAS COM PNEUS, AROS E SULCOS ----------
def wheel(x, y, z=0.69):
    # Pneu principal
    cyl("Pneu robusto", (x,y,z), 0.58, 0.34, TIRE, 'Y', 64, 0.045)
    # banda lateral em relevo e aro
    for side in (-1,1):
        yy=y+side*0.178
        cyl("Lateral do pneu", (x,yy,z), 0.445, 0.018, TREAD, 'Y', 64, 0.01)
        cyl("Aro externo", (x,yy+side*0.012,z), 0.335, 0.035, RIM, 'Y', 48, 0.012)
        cyl("Centro escuro do aro", (x,yy+side*0.034,z), 0.205, 0.025, RIM_DARK, 'Y', 48, 0.01)
        cyl("Cubo central", (x,yy+side*0.052,z), 0.105, 0.035, CHROME, 'Y', 40, 0.012)
        # porcas distribuídas no aro
        for i in range(8):
            a=2*math.pi*i/8
            nx=x+0.255*math.cos(a); nz=z+0.255*math.sin(a)
            cyl("Porca da roda", (nx,yy+side*0.055,nz), 0.027, 0.025, CHROME, 'Y', 12, 0.004)
    # blocos de banda de rodagem em volta da circunferência
    for i in range(32):
        a=2*math.pi*i/32
        for row in (-1,0,1):
            xx=x+0.574*math.cos(a)
            zz=z+0.574*math.sin(a)
            yy=y+row*0.105
            tread=cube("Bloco de banda", (xx,yy,zz), (0.115,0.085,0.055), TREAD, 0.012)
            tread.rotation_euler[1]= -a
    # parafusos centrais adicionais
    for i in range(6):
        a=2*math.pi*i/6
        cyl("Parafuso do cubo", (x+0.145*math.cos(a), y+0.065, z+0.145*math.sin(a)), 0.018, 0.018, CHROME, 'Y', 12, 0.003)

for x in (-1.72,2.05):
    for y in (-0.91,0.91):
        wheel(x,y)

# ---------- CABINE C10 ----------
# piso e laterais inferiores
cube("Piso da cabine", (-1.38,0,1.45), (2.25,1.72,0.18), BLACK, 0.05)
# capô dianteiro
cube("Capo azul", (-2.18,0,1.88), (1.65,1.78,0.48), BLUE, 0.22)
# frente vertical e grade
cube("Painel frontal", (-2.99,0,1.66), (0.12,1.72,0.56), BLUE, 0.06)
cube("Grade cromada", (-3.065,0,1.66), (0.055,1.15,0.30), CHROME, 0.035)
cube("Grade preta", (-3.10,0,1.66), (0.035,1.04,0.205), BLACK, 0.02)
for z in (1.60,1.68,1.76):
    cube("Barra da grade", (-3.125,0,z), (0.025,0.98,0.025), CHROME, 0.008)
# emblema Chevrolet estilizado
cube("Emblema dourado", (-3.15,0,1.66), (0.025,0.29,0.105), AMBER, 0.025)
cube("Emblema vermelho", (-3.17,0,1.66), (0.025,0.235,0.065), RED, 0.015)
# para-choque
cube("Para-choque dianteiro", (-3.12,0,1.30), (0.22,2.05,0.18), CHROME, 0.065)
cube("Alma do para-choque", (-3.02,0,1.22), (0.18,1.75,0.07), RIM_DARK, 0.025)
# faróis
for y in (-0.70,0.70):
    cyl("Moldura do farol", (-3.105,y,1.88), 0.205, 0.075, CHROME, 'X', 48, 0.012)
    cyl("Lente do farol", (-3.15,y,1.88), 0.155, 0.035, WHITE, 'X', 48, 0.012)
    cube("Seta dianteira", (-3.12,y*1.28,1.88), (0.06,0.19,0.10), AMBER, 0.02)

# cabine principal e teto
cube("Cabine azul", (-1.22,0,2.10), (1.65,1.78,1.30), BLUE, 0.22)
cube("Teto azul", (-1.24,0,2.78), (1.72,1.82,0.16), BLUE, 0.14)
# para-brisa inclinado, painel de vidro frontal
panel("Para-brisa", [
    (-2.105,-0.79,2.15),(-2.105,0.79,2.15),(-1.83,0.79,2.68),(-1.83,-0.79,2.68)
], GLASS)
# janela traseira
panel("Vidro traseiro", [
    (-0.38,-0.70,2.18),(-0.38,0.70,2.18),(-0.38,0.70,2.64),(-0.38,-0.70,2.64)
], GLASS)
# portas e janelas laterais
for side in (-1,1):
    y=side*0.902
    panel("Vidro lateral dianteiro", [
        (-1.78,y,2.18),(-1.10,y,2.18),(-1.10,y,2.66),(-1.78,y,2.66)
    ], GLASS)
    panel("Vidro lateral traseiro", [
        (-1.02,y,2.18),(-0.47,y,2.18),(-0.47,y,2.64),(-1.02,y,2.64)
    ], GLASS)
    cube("Coluna da janela", (-1.05,y,2.42), (0.055,0.055,0.55), BLUE_DARK, 0.012)
    cube("Moldura inferior da janela", (-1.12,y,2.14), (1.28,0.045,0.045), BLUE_DARK, 0.012)
    # porta e vincos
    cube("Painel da porta", (-1.15,side*0.91,1.78), (1.25,0.055,0.62), BLUE, 0.06)
    cube("Puxador cromado", (-0.78,side*0.955,2.00), (0.20,0.035,0.045), CHROME, 0.015)
    cube("Retrovisor suporte", (-1.95,side*1.05,2.08), (0.06,0.28,0.06), RIM_DARK, 0.02)
    cube("Retrovisor", (-1.97,side*1.18,2.18), (0.16,0.10,0.27), BLACK, 0.035)
    cube("Espelho", (-2.025,side*1.235,2.18), (0.018,0.015,0.19), CHROME, 0.01)
    # maçaneta inferior e friso
    cube("Friso da porta", (-1.15,side*0.948,1.53), (1.12,0.025,0.025), BLUE_DARK, 0.008)
# limpadores
for y in (-0.42,0.42):
    beam("Limpador do para-brisa", (-2.13,y,2.20), (-2.08,y+0.30,2.23), 0.018, BLACK, 10)
# painel e bancos visíveis pela janela
cube("Painel interno", (-2.00,0,2.03), (0.22,1.35,0.16), SEAT, 0.035)
for y in (-0.42,0.42):
    cube("Banco", (-0.75,y,1.85), (0.48,0.52,0.58), SEAT, 0.10)

# para-lamas sobre rodas dianteiras
for x in (-1.72,):
    for side in (-1,1):
        # arco superior e laterais com segmentos curvos
        for i in range(13):
            a=math.radians(20+i*140/12)
            xx=x+0.70*math.cos(a)
            zz=0.92+0.70*math.sin(a)
            ob=cube("Borda do para-lama", (xx,side*0.93,zz), (0.16,0.10,0.12), BLUE, 0.035)
            ob.rotation_euler[1]=-a
# degrau lateral
for side in (-1,1):
    cube("Estribo", (-0.75,side*1.02,1.10), (0.92,0.28,0.10), RIM_DARK, 0.035)
    cube("Superficie do estribo", (-0.75,side*1.02,1.16), (0.86,0.24,0.035), CHROME, 0.015)

# ---------- CACAMBA BASCULANTE ----------
# caixa aberta: piso, laterais e cabeceira/traseira
bed_x=1.43
cube("Piso da cacamba", (bed_x,0,1.70), (3.35,1.78,0.14), BED_DARK, 0.04)
cube("Lateral esquerda da cacamba", (bed_x, -0.91,2.15), (3.38,0.12,0.92), BED, 0.085)
cube("Lateral direita da cacamba", (bed_x, 0.91,2.15), (3.38,0.12,0.92), BED, 0.085)
cube("Painel dianteiro da cacamba", (-0.28,0,2.15), (0.13,1.78,0.92), BED, 0.075)
cube("Tampa traseira", (3.12,0,2.15), (0.13,1.78,0.92), BED, 0.075)
# bordas superiores
for y in (-0.91,0.91):
    cube("Borda superior lateral", (bed_x,y,2.63), (3.48,0.16,0.09), RIM, 0.04)
for x in (-0.30,3.13):
    cube("Borda superior frontal traseira", (x,0,2.63), (0.15,1.90,0.09), RIM, 0.04)
# nervuras verticais e frisos horizontais da caçamba
for side in (-1,1):
    y=side*0.982
    for x in (-0.05,0.72,1.48,2.24,2.91):
        cube("Nervura vertical da cacamba", (x,y,2.15), (0.075,0.055,0.78), RIM, 0.018)
    for z in (1.82,2.46):
        cube("Friso horizontal da cacamba", (bed_x,y,z), (3.30,0.045,0.045), RIM_DARK, 0.012)
# nervuras internas no piso
for y in (-0.58,-0.29,0,0.29,0.58):
    cube("Ranhura do piso interno", (bed_x,y,1.778), (3.08,0.025,0.018), RIM_DARK, 0.006)
# refletores laterais vermelhos/brancos
for side in (-1,1):
    y=side*1.015
    for x in (0.15,1.05,1.95,2.75):
        cube("Refletor vermelho lateral", (x,y,1.98), (0.36,0.035,0.13), RED, 0.018)
        cube("Ponta branca do refletor", (x+0.18,y,1.98), (0.09,0.038,0.13), WHITE, 0.012)
# tampa traseira, dobradicas e lanternas
for y in (-0.62,-0.20,0.20,0.62):
    cube("Dobradiça da tampa", (3.205,y,1.69), (0.10,0.13,0.08), RIM_DARK, 0.015)
for y in (-0.66,0.66):
    cube("Lanterna traseira", (3.22,y,1.38), (0.12,0.32,0.25), BLACK, 0.025)
    cube("Luz vermelha traseira", (3.29,y,1.43), (0.035,0.23,0.12), RED, 0.015)
    cube("Luz laranja traseira", (3.29,y,1.32), (0.035,0.23,0.07), AMBER, 0.012)
# para-choque traseiro e faixa refletiva
cube("Para-choque traseiro", (3.34,0,1.18), (0.20,2.02,0.16), BLACK, 0.035)
cube("Faixa refletiva traseira", (3.45,0,1.22), (0.025,1.55,0.08), WHITE, 0.008)
for y in [i*0.18 for i in range(-4,5)]:
    stripe=cube("Faixa diagonal traseira", (3.47,y,1.22), (0.025,0.09,0.085), RED, 0.004)
    stripe.rotation_euler[0]=math.radians(0)

# ---------- SISTEMA BASCULANTE ----------
# dobradica traseira e cilindro hidraulico
beam("Pino da cacamba", (2.90,-0.72,1.53),(2.90,0.72,1.53),0.075,RIM_DARK,24)
beam("Cilindro hidraulico", (0.15,0,1.02),(1.40,0,1.68),0.085,RIM_DARK,24)
beam("Haste hidraulica", (0.58,0,1.25),(1.55,0,1.78),0.043,CHROME,20)
# reservatorio e tanque lateral
for side in (-1,1):
    cube("Tanque de combustivel", (-0.05,side*0.70,1.05), (0.72,0.43,0.43), BLACK, 0.07)
    for x in (-0.28,0.05,0.28):
        cube("Faixa do tanque", (x,side*0.93,1.05), (0.025,0.015,0.30), RIM_DARK, 0.005)
# escapamento
cyl("Silencioso", (0.62,-0.65,0.78), 0.10, 0.75, RIM_DARK, 'X', 32, 0.025)
beam("Tubo de escape", (0.20,-0.65,0.78),(0.85,-0.65,0.78),0.045,CHROME,16)
beam("Ponteira de escape", (0.85,-0.65,0.78),(1.05,-0.65,0.78),0.055,RIM_DARK,16)

# ---------- DETALHES EXTERNOS ----------
# logotipo simples e identificação C10 nas portas
for side in (-1,1):
    cube("Plaqueta C10", (-1.55,side*0.952,1.86), (0.26,0.025,0.10), CHROME, 0.012)
    # pequenos frisos no capô
for y in (-0.55,0.55):
    cube("Friso do capo", (-2.20,y,2.125), (1.10,0.018,0.018), BLUE_DARK, 0.006)
# limpador e teto com calha
for side in (-1,1):
    cube("Calha do teto", (-1.22,side*0.91,2.77), (1.40,0.045,0.035), CHROME, 0.012)

# ---------- ILUMINACAO E CAMERA DE PREVIA ----------
# Mantem o modelo centrado e cria camera/luzes para renderizar se necessario.
bpy.ops.object.camera_add(location=(-8.7,-10.5,6.0))
cam=bpy.context.object
cam.name="Camera de apresentacao"
target=Vector((0.0,0.0,1.45))
cam.rotation_euler=(target- cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=55
bpy.context.scene.camera=cam

for name, loc, energy, size in [
    ("Luz principal",(-4,-5,8),1500,5.0),
    ("Luz de preenchimento",(2,4,6),1100,4.0),
    ("Luz traseira",(5,-1,4),900,3.0),
]:
    bpy.ops.object.light_add(type='AREA', location=loc)
    light=bpy.context.object; light.name=name; light.data.energy=energy; light.data.shape='DISK'; light.data.size=size
    light.rotation_euler=(Vector((0,0,1.4))-light.location).to_track_quat('-Z','Y').to_euler()

scene=bpy.context.scene
# Compatibilidade: Blender 4.x usa EEVEE_NEXT; Blender 3.x usa BLENDER_EEVEE.
engines = {item.identifier for item in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items}
if 'BLENDER_EEVEE_NEXT' in engines:
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
elif 'BLENDER_EEVEE' in engines:
    scene.render.engine = 'BLENDER_EEVEE'
# Se o executor nao oferecer EEVEE, mantem o motor padrao sem interromper o script.
scene.render.resolution_x=1200
scene.render.resolution_y=800
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.film_transparent=True
if scene.world is None:
    scene.world = bpy.data.worlds.new('World')
scene.world.color=(0.025,0.025,0.025)

# Seleciona apenas o conjunto do veiculo (camera/luzes ficam fora da selecao)
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.context.scene.objects:
    if obj.name not in {"Camera de apresentacao","Luz principal","Luz de preenchimento","Luz traseira"}:
        obj.select_set(True)
if bpy.context.selected_objects:
    bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
else:
    bpy.context.view_layer.objects.active = None

print("C10 suavizada criada: cabine e capo com cantos arredondados, cacamba com bordas suaves, chassi, 4 rodas e detalhes.")
