import bpy
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_cube_add()
MAT.create("Azul", "plastico", color="#3366ff")
MAT.apply("Cube", "Azul")