import bpy
import math

# 1. Limpar a cena inicial
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

# Função auxiliar para criar materiais
def create_material(name, color, metallic=0.0, roughness=0.5):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs['Base Color'].default_value = color
        bsdf.inputs['Metallic'].default_value = metallic
        bsdf.inputs['Roughness'].default_value = roughness
    return mat

# Criar materiais
mat_azul = create_material("Azul_C10", (0.05, 0.2, 0.8, 1.0), metallic=0.3, roughness=0.2)
mat_cinza = create_material("Cinza_Cacamba", (0.4, 0.4, 0.4, 1.0), metallic=0.4, roughness=0.4)
mat_preto = create_material("Preto_Pneus", (0.02, 0.02, 0.02, 1.0), roughness=0.8)
mat_vidro = create_material("Vidro", (0.1, 0.1, 0.1, 1.0), metallic=0.9, roughness=0.1)
mat_cromado = create_material("Cromado", (0.8, 0.8, 0.8, 1.0), metallic=1.0, roughness=0.1)
mat_farol = create_material("Farol", (1.0, 0.9, 0.5, 1.0), roughness=0.1)

# Função para criar cubos
def create_cube(name, location, scale, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        obj.data.materials.append(material)
    return obj

# Função para criar cilindros (rodas)
def create_cylinder(name, location, radius, depth, material, rotation=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.name = name
    if material:
        obj.data.materials.append(material)
    return obj

# --- CONSTRUÇÃO DO CAMINHÃO ---

# 1. Chassi / Base
create_cube("Chassi", (0, 0, 0.5), (5.5, 1.8, 0.2), mat_preto)

# 2. Cabine (Parte Azul)
create_cube("Cabine_Base", (-1.2, 0, 1.2), (2.2, 1.8, 1.0), mat_azul)
create_cube("Cabine_Teto", (-1.2, 0, 1.9), (1.8, 1.7, 0.4), mat_azul)
create_cube("Capo", (-2.8, 0, 1.1), (1.2, 1.8, 0.8), mat_azul)

# 3. Vidros
create_cube("Para-brisa", (-1.9, 0, 1.7), (0.1, 1.5, 0.5), mat_vidro)
create_cube("Vidro_Lateral_Esq", (-1.2, 0.86, 1.7), (1.2, 0.05, 0.4), mat_vidro)
create_cube("Vidro_Lateral_Dir", (-1.2, -0.86, 1.7), (1.2, 0.05, 0.4), mat_vidro)

# 4. Para-choque Dianteiro (Cromado)
create_cube("Para-choque_Diant", (-3.5, 0, 0.7), (0.3, 1.9, 0.3), mat_cromado)

# 5. Grade e Faróis
create_cube("Grade", (-3.4, 0, 1.2), (0.1, 1.4, 0.4), mat_preto)
create_cylinder("Farol_Esq", (-3.4, 0.7, 1.2), 0.15, 0.1, mat_farol, rotation=(0, math.radians(90), 0))
create_cylinder("Farol_Dir", (-3.4, -0.7, 1.2), 0.15, 0.1, mat_farol, rotation=(0, math.radians(90), 0))

# 6. Caçamba (Parte Cinza)
create_cube("Cacamba_Base", (1.5, 0, 1.0), (3.0, 1.8, 0.2), mat_cinza)
create_cube("Cacamba_Lado_Esq", (1.5, 0.9, 1.4), (3.0, 0.1, 0.6), mat_cinza)
create_cube("Cacamba_Lado_Dir", (1.5, -0.9, 1.4), (3.0, 0.1, 0.6), mat_cinza)
create_cube("Cacamba_Tras", (3.0, 0, 1.4), (0.1, 1.8, 0.6), mat_cinza)
create_cube("Cacamba_Frente", (0.0, 0, 1.4), (0.1, 1.8, 0.6), mat_cinza)

# 7. Rodas
# Eixo Dianteiro
create_cylinder("Roda_Diant_Esq", (-2.2, 0.9, 0.5), 0.5, 0.3, mat_preto, rotation=(math.radians(90), 0, 0))
create_cylinder("Roda_Diant_Dir", (-2.2, -0.9, 0.5), 0.5, 0.3, mat_preto, rotation=(math.radians(90), 0, 0))
# Eixo Traseiro
create_cylinder("Roda_Tras_Esq", (2.0, 0.9, 0.5), 0.5, 0.3, mat_preto, rotation=(math.radians(90), 0, 0))
create_cylinder("Roda_Tras_Dir", (2.0, -0.9, 0.5), 0.5, 0.3, mat_preto, rotation=(math.radians(90), 0, 0))

# Calotas (Cromado) - Para dar um detalhe a mais
create_cylinder("Calota_Diant_Esq", (-2.2, 1.06, 0.5), 0.25, 0.05, mat_cromado, rotation=(math.radians(90), 0, 0))
create_cylinder("Calota_Diant_Dir", (-2.2, -1.06, 0.5), 0.25, 0.05, mat_cromado, rotation=(math.radians(90), 0, 0))
create_cylinder("Calota_Tras_Esq", (2.0, 1.06, 0.5), 0.25, 0.05, mat_cromado, rotation=(math.radians(90), 0, 0))
create_cylinder("Calota_Tras_Dir", (2.0, -1.06, 0.5), 0.25, 0.05, mat_cromado, rotation=(math.radians(90), 0, 0))

# 8. Detalhes Extras (Retrovisores e Lanternas Traseiras)
# Retrovisores
create_cube("Retrovisor_Esq", (-2.0, 1.0, 1.8), (0.1, 0.1, 0.3), mat_cromado)
create_cube("Retrovisor_Dir", (-2.0, -1.0, 1.8), (0.1, 0.1, 0.3), mat_cromado)

# Lanterna Traseira (Vermelha)
mat_vermelho = create_material("Vermelho", (1.0, 0.0, 0.0, 1.0))
create_cube("Lanterna_Tras_Esq", (3.05, 0.6, 1.0), (0.05, 0.3, 0.2), mat_vermelho)
create_cube("Lanterna_Tras_Dir", (3.05, -0.6, 1.0), (0.05, 0.3, 0.2), mat_vermelho)

# 9. Configurar a Câmera e Iluminação
# Câmera
bpy.ops.object.camera_add(location=(7, -8, 5), rotation=(math.radians(65), 0, math.radians(40)))
bpy.context.scene.camera = bpy.context.active_object

# Luz Principal (Sol)
bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))
sun = bpy.context.active_object
sun.data.energy = 3.0

# Luz de Preenchimento (Área)
bpy.ops.object.light_add(type='AREA', location=(-5, 5, 5))
area = bpy.context.active_object
area.data.energy = 1000
area.data.size = 5

# 10. Ajustar o plano de fundo para ficar mais visível
world = bpy.context.scene.world
if not world:
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.1, 0.1, 0.1, 1.0) # Fundo cinza escuro
    bg.inputs[1].default_value = 1.0