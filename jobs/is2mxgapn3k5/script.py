import bpy
bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete()
bpy.ops.mesh.primitive_cube_add(location=(0,0,1)); bpy.context.active_object.name="Corpo"
bpy.ops.mesh.primitive_uv_sphere_add(location=(3,0,1)); bpy.context.active_object.name="Bola"
print("PRESETS", MAT.list_presets())
MAT.create("Madeira", "madeira")
MAT.apply("Corpo", "Madeira")
MAT.create("Azul", color="#3366ff", metallic=0.5, roughness=0.2, alpha=0.8)
MAT.relief("Azul", 0.4)
MAT.apply("Corpo", "Azul", faces=[0,1])
MAT.copy("Azul","Ouro", color=(1,0.8,0.3)); MAT.apply("Bola","Ouro")
MAT.procedural_texture("Ouro","xadrez",scale=8)
MAT.bake("*", size=256)
print("MATS", MAT.list_materials(), MAT.of("Corpo"))
