import bpy import math

# Limpar a cena inicial bpy.ops.object.select_all(action="SELECT") bpy.ops.object.delete(use_global=False)

# Configurações da cena scene = bpy.context.scene scene.frame_start = 1 scene.frame_end = 120 scene.render.engine = 'BLENDER_EEVEE_NEXT' scene.render.resolution_x = 1080 scene.render.resolution_y = 1080 scene.render.resolution_percentage = 100

# Função para criar materiais def criar_material(nome, cor, metalico=0.0, rugosidade=0.3): material = bpy.data.materials.new(name=nome) material.diffuse_color = (\*cor, 1) material.use_nodes = True

bsdf = material.node_tree.nodes.get("Principled BSDF") bsdf.inputs\["Base Color"\].default_value = (\*cor, 1) bsdf.inputs\["Metallic"\].default_value = metalico bsdf.inputs\["Roughness"\].default_value = rugosidade

return material

# Materiais material_copo = criar_material( "Cerâmica Azul Escura", (0.025, 0.12, 0.32), 0.25, 0.22 )

material_borda = criar_material( "Borda Cromada", (0.65, 0.75, 0.9), 0.85, 0.18 )

material_interior = criar_material( "Interior do Copo", (0.012, 0.035, 0.09), 0.1, 0.3 )

# Criar corpo principal do copo bpy.ops.mesh.primitive_cone_add( vertices=96, radius1=1.0, radius2=0.72, depth=2.2, location=(0, 0, 1.25) )

copo = bpy.context.object copo.name = "Copo - Corpo Principal" copo.data.materials.append(material_copo)

# Espessura das paredes solidify = copo.modifiers.new("Espessura das Paredes", "SOLIDIFY") solidify.thickness = 0.09 solidify.offset = -1

# Arredondamento das bordas bevel = copo.modifiers.new("Bordas Arredondadas", "BEVEL") bevel.width = 0.045 bevel.segments = 4

# Normais suaves normais = copo.modifiers.new("Normais Suaves", "WEIGHTED_NORMAL")

# Criar borda superior metálica bpy.ops.mesh.primitive_torus_add( major_segments=96, minor_segments=16, location=(0, 0, 2.35), major_radius=0.715, minor_radius=0.045 )

borda = bpy.context.object borda.name = "Borda Superior Cromada" borda.data.materials.append(material_borda) for face in borda.data.polygons: face.use_smooth = True

# Criar base inferior bpy.ops.mesh.primitive_cylinder_add( vertices=96, radius=0.91, depth=0.12, location=(0, 0, 0.18) )

base = bpy.context.object base.name = "Base do Copo" base.data.materials.append(material_copo)

bevel_base = base.modifiers.new("Acabamento da Base", "BEVEL") bevel_base.width = 0.055 bevel_base.segments = 4

base.modifiers.new("Normais da Base", "WEIGHTED_NORMAL")

# Criar alça do copo bpy.ops.mesh.primitive_torus_add( major_segments=64, minor_segments=20, location=(0.88, 0, 1.3), major_radius=0.57, minor_radius=0.115, rotation=(math.radians(90), 0, 0) )

alca = bpy.context.object alca.name = "Alça Lateral" alca.scale = (1.0, 1.35, 1.0) alca.data.materials.append(material_copo)

for face in alca.data.polygons: face.use_smooth = True

# Pequeno detalhe decorativo na parte frontal material_detalhe = criar_material( "Detalhe Prateado", (0.8, 0.85, 0.95), 0.8, 0.2 )

bpy.ops.mesh.primitive_torus_add( major_segments=96, minor_segments=8, location=(0, -0.88, 1.15), major_radius=0.18, minor_radius=0.018, rotation=(math.radians(90), 0, 0) )

detalhe = bpy.context.object detalhe.name = "Emblema Decorativo" detalhe.scale = (1.0, 1.0, 0.7) detalhe.data.materials.append(material_detalhe)

for face in detalhe.data.polygons: face.use_smooth = True

# Criar objeto central para controlar a rotação bpy.ops.object.empty_add( type='PLAIN_AXES', location=(0, 0, 0) )

controle = bpy.context.object controle.name = "Controle de Rotação 360"

# Agrupar todas as peças no controle for objeto in \[copo, borda, base, alca, detalhe\]: objeto.parent = controle

# Animação de rotação completa controle.rotation_euler = (0, 0, 0) controle.keyframe_insert( data_path="rotation_euler", frame=1, group="Rotação 360 Graus" )

controle.rotation_euler = (0, 0, math.radians(360)) controle.keyframe_insert( data_path="rotation_euler", frame=120, group="Rotação 360 Graus" )

# Interpolação linear para velocidade constante if controle.animation_data and controle.animation_data.action: for fcurve in controle.animation_data.action.fcurves: for keyframe in fcurve.keyframe_points: keyframe.interpolation = 'LINEAR'

# Configurar reprodução scene.frame_set(1) scene.render.fps = 30

# Iluminação principal def criar_luz(nome, tipo, localizacao, energia, tamanho): dados = bpy.data.lights.new(name=nome, type=tipo) dados.energy = energia

if tipo == 'AREA': dados.shape = 'DISK' dados.size = tamanho

objeto = bpy.data.objects.new(nome, dados) scene.collection.objects.link(objeto) objeto.location = localizacao return objeto

criar_luz( "Luz Principal", 'AREA', (4, -5, 6), 850, 5 )

criar_luz( "Luz de Preenchimento", 'AREA', (-4, -3, 3), 500, 4 )

criar_luz( "Luz de Contorno", 'AREA', (2, 4, 5), 1000, 3 )

# Fundo da cena world = scene.world world.color = (0.08, 0.08, 0.08)

# Câmera bpy.ops.object.camera_add( location=(4.5, -6.5, 3.8) )

camera = bpy.context.object camera.name = "Camera do Copo"

direcao = mathutils.Vector((0, 0, 1.25)) - camera.location camera.rotation_euler = direcao.to_track_quat('-Z', 'Y').to_euler() camera.data.lens = 55 scene.camera = camera

# Configurações visuais scene.render.image_settings.file_format = 'PNG' scene.view_settings.view_transform = 'AgX'

# Organizar visualização for area in bpy.context.screen.areas: if area.type == 'VIEW_3D': area.spaces.active.region_3d.view_distance = 5 area.spaces.active.region_3d.view_location = (0, 0, 1.2)

# Finalizar na primeira posição da animação scene.frame_set(1)
