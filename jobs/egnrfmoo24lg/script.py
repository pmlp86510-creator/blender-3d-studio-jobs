import bpy
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_cube_add(location=(-1.4, 0, 0))
obj = bpy.context.object
obj.name = "Corpo"
mat = bpy.data.materials.new("Textura de teste")
mat.use_nodes = True
tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
tex.image = bpy.data.images.load(TEXTURES["teste.png"])
assert tex.image.size[:] == (32, 32), "Imagem não chegou ao Blender"
shader = mat.node_tree.nodes.get("Principled BSDF")
mat.node_tree.links.new(tex.outputs["Color"], shader.inputs["Base Color"])
obj.data.materials.append(mat)
assert len(obj.data.uv_layers) > 0
bpy.ops.mesh.primitive_cube_add(location=(1.4, 0, 0))
bpy.context.object.name = "Sem textura"
