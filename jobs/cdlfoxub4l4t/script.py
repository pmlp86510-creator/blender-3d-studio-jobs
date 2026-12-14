import bpy
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT' if hasattr(bpy.types, 'EEVEE_NEXT') else 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 4
scene.render.resolution_x = 160
scene.render.resolution_y = 90
scene.render.resolution_percentage = 100
scene.render.fps = 12
scene.frame_start = 1
scene.frame_end = 2
scene.world.color = (0.02, 0.02, 0.02)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.object.camera_add(location=(0, 0, 10))
scene.camera = bpy.context.object
scene.camera.data.type = 'ORTHO'
scene.camera.data.ortho_scale = 8
bpy.ops.mesh.primitive_circle_add(vertices=32, radius=1, fill_type='NGON')
ball = bpy.context.object
mat = bpy.data.materials.new('Cor')
mat.use_nodes = True
nodes = mat.node_tree.nodes
nodes.clear()
em = nodes.new('ShaderNodeEmission')
em.inputs['Color'].default_value = (0.1, 0.5, 1, 1)
out = nodes.new('ShaderNodeOutputMaterial')
mat.node_tree.links.new(em.outputs[0], out.inputs['Surface'])
ball.data.materials.append(mat)
ball.location.x = -1
ball.keyframe_insert(data_path='location', frame=1)
ball.location.x = 1
ball.keyframe_insert(data_path='location', frame=2)
