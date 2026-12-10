import bpy import math import mathutils

# ===================================================== # LIMPAR CENA # =====================================================

bpy.ops.object.select_all(action="SELECT") bpy.ops.object.delete(use_global=False)

scene = bpy.context.scene scene.frame_start = 1 scene.frame_end = 120 scene.render.engine = 'BLENDER_EEVEE_NEXT' scene.render.resolution_x = 1080 scene.render.resolution_y = 1080 scene.render.resolution_percentage = 100 scene.render.fps = 30

# ===================================================== # MATERIAIS # =====================================================

def criar_material(nome, cor, metalico=0.0, rugosidade=0.3): mat = bpy.data.materials.new(nome) mat.diffuse_color = (\*cor, 1) mat.use_nodes = True

bsdf = mat.node_tree.nodes.get("Principled BSDF") bsdf.inputs\["Base Color"\].default_value = (\*cor, 1) bsdf.inputs\["Metallic"\].default_value = metalico bsdf.inputs\["Roughness"\].default_value = rugosidade

return mat

azul = criar_material("Azul Safira", (0.025, 0.12, 0.38), 0.2, 0.28) azul_claro = criar_material("Azul Brilhante", (0.04, 0.38, 0.85), 0.15, 0.25) dourado = criar_material("Ouro Decorativo", (0.95, 0.55, 0.08), 0.7, 0.22) branco = criar_material("Branco Perolado", (0.85, 0.92, 1.0), 0.25, 0.2) interior = criar_material("Interior Escuro", (0.008, 0.025, 0.075), 0.1, 0.35)

# ===================================================== # CORPO DO COPO # =====================================================

bpy.ops.mesh.primitive_cone_add( vertices=96, radius1=1.0, radius2=0.76, depth=2.25, location=(0, 0, 1.25) )

copo = bpy.context.object copo.name = "CORPO PRINCIPAL DO COPO" copo.data.materials.append(azul)

solid = copo.modifiers.new("Parede com Espessura", "SOLIDIFY") solid.thickness = 0.10 solid.offset = -1

bevel = copo.modifiers.new("Acabamento Arredondado", "BEVEL") bevel.width = 0.055 bevel.segments = 5

copo.modifiers.new("Normais Suaves", "WEIGHTED_NORMAL")

# ===================================================== # INTERIOR DO COPO # =====================================================

bpy.ops.mesh.primitive_cylinder_add( vertices=96, radius=0.70, depth=0.025, location=(0, 0, 2.30) )

fundo_interno = bpy.context.object fundo_interno.name = "FUNDO INTERNO" fundo_interno.data.materials.append(interior)

# ===================================================== # BORDA SUPERIOR # =====================================================

bpy.ops.mesh.primitive_torus_add( major_segments=96, minor_segments=20, location=(0, 0, 2.38), major_radius=0.755, minor_radius=0.065 )

borda = bpy.context.object borda.name = "BORDA DOURADA" borda.data.materials.append(dourado)

for face in borda.data.polygons: face.use_smooth = True

# ===================================================== # BASE DECORATIVA # =====================================================

bpy.ops.mesh.primitive_cylinder_add( vertices=96, radius=0.94, depth=0.16, location=(0, 0, 0.12) )

base = bpy.context.object base.name = "BASE AZUL" base.data.materials.append(azul_claro)

bevel = base.modifiers.new("Bordas da Base", "BEVEL") bevel.width = 0.07 bevel.segments = 5 base.modifiers.new("Normais da Base", "WEIGHTED_NORMAL")

# Anel dourado na base bpy.ops.mesh.primitive_torus_add( major_segments=96, minor_segments=12, location=(0, 0, 0.23), major_radius=0.84, minor_radius=0.035 )

anel_base = bpy.context.object anel_base.name = "ANEL DOURADO DA BASE" anel_base.data.materials.append(dourado)

for face in anel_base.data.polygons: face.use_smooth = True

# ===================================================== # ALÇA LATERAL ESTILIZADA # =====================================================

bpy.ops.mesh.primitive_torus_add( major_segments=80, minor_segments=24, location=(0.91, 0, 1.30), major_radius=0.59, minor_radius=0.13, rotation=(math.radians(90), 0, 0) )

alca = bpy.context.object alca.name = "ALÇA ERGONÔMICA" alca.scale = (1.0, 1.35, 1.0) alca.data.materials.append(azul_claro)

for face in alca.data.polygons: face.use_smooth = True

# ===================================================== # DETALHE CENTRAL EM ALTO-RELEVO # =====================================================

bpy.ops.mesh.primitive_uv_sphere_add( segments=48, ring_count=24, radius=1, location=(0, -0.88, 1.35) )

emblema = bpy.context.object emblema.name = "EMBLEMA CENTRAL" emblema.scale = (0.29, 0.075, 0.29) emblema.data.materials.append(dourado)

for face in emblema.data.polygons: face.use_smooth = True

# Estrela decorativa bpy.ops.mesh.primitive_star_add if hasattr(bpy.ops.mesh, "primitive_star_add") else None

# Criar símbolo geométrico com pequenos detalhes for angulo in range(0, 360, 90): rad = math.radians(angulo)

bpy.ops.mesh.primitive_uv_sphere_add( segments=24, ring_count=12, radius=0.055, location=( 0.19 \* math.cos(rad), -0.96, 1.35 + 0.19 \* math.sin(rad) ) )

detalhe = bpy.context.object detalhe.name = "DETALHE DO EMBLEMA" detalhe.scale = (1, 0.45, 1) detalhe.data.materials.append(branco)

# Centro do emblema bpy.ops.mesh.primitive_uv_sphere_add( segments=32, ring_count=16, radius=0.09, location=(0, -0.975, 1.35) )

centro = bpy.context.object centro.name = "CENTRO DO EMBLEMA" centro.scale = (1, 0.45, 1) centro.data.materials.append(azul_claro)

# ===================================================== # FAIXAS DECORATIVAS NO COPO # =====================================================

for z, raio in \[(0.65, 0.935), (0.82, 0.915), (1.95, 0.785)\]: bpy.ops.mesh.primitive_torus_add( major_segments=96, minor_segments=10, location=(0, 0, z), major_radius=raio, minor_radius=0.025 )

faixa = bpy.context.object faixa.name = "FAIXA DOURADA DECORATIVA" faixa.data.materials.append(dourado)

for face in faixa.data.polygons: face.use_smooth = True

# ===================================================== # DETALHES GEOMÉTRICOS LATERAIS # =====================================================

for lado in \[-1, 1\]: bpy.ops.mesh.primitive_uv_sphere_add( segments=32, ring_count=16, radius=0.11, location=(lado \* 0.74, -0.55, 1.78) )

ornamento = bpy.context.object ornamento.name = "ORNAMENTO LATERAL" ornamento.scale = (1, 0.4, 1.5) ornamento.data.materials.append(branco)

# ===================================================== # CONTROLADOR DE ROTAÇÃO # =====================================================

bpy.ops.object.empty_add( type='PLAIN_AXES', location=(0, 0, 0) )

controle = bpy.context.object controle.name = "CONTROLADOR DE ROTACAO 360"

objetos = \[ copo, fundo_interno, borda, base, anel_base, alca, emblema, centro \]

objetos.extend(\[ obj for obj in scene.objects if obj.name.startswith("DETALHE DO EMBLEMA") or obj.name.startswith("FAIXA DOURADA") or obj.name.startswith("ORNAMENTO LATERAL") \])

for obj in objetos: obj.parent = controle

controle.rotation_euler = (0, 0, 0) controle.keyframe_insert( data_path="rotation_euler", frame=1 )

controle.rotation_euler = (0, 0, math.radians(360)) controle.keyframe_insert( data_path="rotation_euler", frame=120 )

if controle.animation_data and controle.animation_data.action: for fcurve in controle.animation_data.action.fcurves: for key in fcurve.keyframe_points: key.interpolation = 'LINEAR'

# ===================================================== # ILUMINAÇÃO # =====================================================

def criar_luz(nome, local, energia, tamanho): dados = bpy.data.lights.new(nome, 'AREA') dados.energy = energia dados.shape = 'DISK' dados.size = tamanho

obj = bpy.data.objects.new(nome, dados) scene.collection.objects.link(obj) obj.location = local

direcao = mathutils.Vector((0, 0, 1.2)) - obj.location obj.rotation_euler = direcao.to_track_quat('-Z', 'Y').to_euler()

criar_luz("LUZ PRINCIPAL", (4, -5, 6), 850, 5) criar_luz("LUZ DE PREENCHIMENTO", (-4, -3, 3), 600, 4) criar_luz("LUZ TRASEIRA", (2, 4, 5), 1000, 3)

# ===================================================== # CÂMERA # =====================================================

bpy.ops.object.camera_add(location=(4.5, -6.5, 3.8)) camera = bpy.context.object camera.name = "CAMERA PRINCIPAL"

direcao = mathutils.Vector((0, 0, 1.25)) - camera.location camera.rotation_euler = direcao.to_track_quat('-Z', 'Y').to_euler() camera.data.lens = 55 scene.camera = camera

# ===================================================== # CONFIGURAÇÕES FINAIS # =====================================================

scene.world.color = (0.055, 0.055, 0.075) scene.view_settings.view_transform = 'AgX'

scene.frame_set(1)

# Selecionar o controlador bpy.ops.object.select_all(action='DESELECT') controle.select_set(True) bpy.context.view_layer.objects.active = controle
