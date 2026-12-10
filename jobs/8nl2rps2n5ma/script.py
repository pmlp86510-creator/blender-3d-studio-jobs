import bpy

# Apaga tudo da cena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

# Cria um cubo
bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 1))
cubo = bpy.context.active_object
cubo.name = "MeuCubo"

# Bordas arredondadas
bevel = cubo.modifiers.new("Bevel", "BEVEL")
bevel.width = 0.15
bevel.segments = 4

# Material laranja
mat = bpy.data.materials.new("Laranja")
mat.use_nodes = True
mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1, 0.4, 0.05, 1)
cubo.data.materials.append(mat)
