import bpy

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(0, 0, 0.5))
bola = bpy.context.active_object
bpy.ops.object.shade_smooth()

bpy.ops.mesh.primitive_plane_add(size=10)

bpy.context.scene.frame_end = 60
for quadro, altura in [(1, 0.5), (15, 3), (30, 0.5), (45, 2), (60, 0.5)]:
    bola.location.z = altura
    bola.keyframe_insert(data_path="location", index=2, frame=quadro)
