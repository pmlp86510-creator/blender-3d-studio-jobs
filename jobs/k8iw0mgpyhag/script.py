# Animação 2D quadro a quadro, sem exportar manualmente.
import bpy
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 1
scene.render.resolution_x = 640
scene.render.resolution_y = 360
scene.render.resolution_percentage = 100
scene.render.fps = 12
scene.frame_start = 1
scene.frame_end = 24
scene.world.color = (0.02, 0.02, 0.02)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.object.camera_add(location=(0, 0, 10))
scene.camera = bpy.context.object
scene.camera.data.type = "ORTHO"
scene.camera.data.ortho_scale = 8
bpy.ops.mesh.primitive_circle_add(vertices=32, radius=0.5, fill_type="NGON")
ball = bpy.context.object
mat = bpy.data.materials.new("Cor")
mat.use_nodes = True
nodes = mat.node_tree.nodes
nodes.clear()
em = nodes.new("ShaderNodeEmission")
em.inputs["Color"].default_value = (0.1, 0.5, 1, 1)
out = nodes.new("ShaderNodeOutputMaterial")
mat.node_tree.links.new(em.outputs[0], out.inputs["Surface"])
ball.data.materials.append(mat)
# Uma posição desenhada por quadro, sem interpolação.
for frame in range(1, 25):
    ball.location.x = -3 + (frame - 1) * 6 / 23
    ball.keyframe_insert(data_path="location", frame=frame)
for curve in ball.animation_data.action.fcurves:
    for key in curve.keyframe_points:
        key.interpolation = "CONSTANT"
# Anexos opcionais: altere os nomes e o quadro inicial.
# Uma cena de montagem combina o desenho, as imagens e os sons.
if MEDIA:
    assembly = bpy.data.scenes.new("Montagem")
    assembly.render.resolution_x = scene.render.resolution_x
    assembly.render.resolution_y = scene.render.resolution_y
    assembly.render.resolution_percentage = 100
    assembly.render.fps = scene.render.fps
    assembly.frame_end = scene.frame_end
    timeline = assembly.sequence_editor_create()
    timeline.sequences.new_scene("Desenho", scene, channel=1, frame_start=1)
    if "imagem.png" in MEDIA:
        strip = timeline.sequences.new_image("Imagem", MEDIA["imagem.png"], channel=2, frame_start=13)
        strip.frame_final_duration = 12
    if "som.wav" in MEDIA:
        timeline.sequences.new_sound("Som", MEDIA["som.wav"], channel=3, frame_start=7)
    bpy.context.window.scene = assembly
