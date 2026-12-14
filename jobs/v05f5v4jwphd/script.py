import bpy
import bmesh

# Limpa a cena
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

# Cria a Suzanne (macaco clássico do Blender)
bpy.ops.mesh.primitive_monkey_add(size=2.5, location=(0, 0, 0))
monkey = bpy.context.active_object
monkey.name = "George"

# Suaviza e adiciona subdivisão
bpy.ops.object.shade_smooth()

# Subdivision Surface para ficar mais redondinha
subdiv = monkey.modifiers.new(name="Subdivision", type='SUBSURF')
subdiv.levels = 2
subdiv.render_levels = 2

# Aplica o modificador para o GLB sair com a malha final
bpy.ops.object.modifier_apply(modifier="Subdivision")

# Material bom
mat = bpy.data.materials.new(name="GeorgeSkin")
mat.use_nodes = True
nodes = mat.node_tree.nodes
bsdf = nodes["Principled BSDF"]

# Cor de pele de macaco (tom marrom-alaranjado)
bsdf.inputs["Base Color"].default_value = (0.55, 0.32, 0.18, 1.0)
bsdf.inputs["Roughness"].default_value = 0.45
bsdf.inputs["Specular IOR Level"].default_value = 0.4
bsdf.inputs["Subsurface Weight"].default_value = 0.15
bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.6, 0.4)

monkey.data.materials.append(mat)

# Rotaciona um pouco para ficar mais apresentável
monkey.rotation_euler = (0.1, 0.15, 0.4)

# Centraliza
bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
monkey.location = (0, 0, 0)

print("George (Suzanne) criado com sucesso!")
