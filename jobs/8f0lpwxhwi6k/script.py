import bpy
import os
from mathutils import Vector

# ============================================================
# CORRECAO DO HELICOPTERO GLB - janelas e materiais
#
# IMPORTANTE:
# 1) Envie model.glb antes deste PY, para que o site carregue
#    o modelo na cena.
# 2) O script NAO apaga a cena e NAO reconstrói o helicóptero.
# 3) Ele preserva a geometria existente e corrige as janelas
#    circulares, substituindo-as por janelas retangulares
#    arredondadas, mais próximas da referência original.
# 4) As texturas são imagens PNG/JPG externas. Nenhuma textura
#    procedural é criada.
# ============================================================

TEXTURE_DIR = globals().get("TEXTURE_DIR", "//")

# Pedidos de geração das imagens de textura:
TEXTURE_REQUESTS = {
    "helicopter_red_paint.png":
        "Imagem PBR de pintura vermelha brilhante de helicóptero cartoon, "
        "vermelho intenso, variação muito sutil, sem símbolos ou letras.",
    "helicopter_white_paint.png":
        "Imagem PBR de pintura branca brilhante de aeronave, limpa e uniforme, "
        "sem símbolos ou letras.",
    "helicopter_blue_glass.png":
        "Imagem PBR de vidro azul-ciano escuro de cockpit, reflexos suaves "
        "azul-claro, sem moldura, sem letras.",
    "helicopter_dark_metal.png":
        "Imagem PBR de metal grafite acetinado, acabamento de aviação, sem letras.",
    "helicopter_yellow.png":
        "Imagem PBR de esmalte amarelo dourado brilhante, sem letras."
}

def hex_rgba(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i+2], 16) / 255.0 for i in (0, 2, 4)) + (1.0,)

def image_material(name, color, filename, roughness=0.25, metallic=0.1):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.diffuse_color = hex_rgba(color)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_rgba(color)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    filepath = os.path.join(bpy.path.abspath(TEXTURE_DIR), filename)
    if os.path.isfile(filepath):
        image = bpy.data.images.load(filepath, check_existing=True)
        tex = nodes.new("ShaderNodeTexImage")
        tex.name = "TEXTURA DE IMAGEM - " + filename
        tex.image = image
        tex.interpolation = "Linear"
        tex.extension = "REPEAT"
        tex.location = (-420, 80)
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        print("TEXTURA NAO ENCONTRADA:", filename)
        print("Pedido para geracao:", TEXTURE_REQUESTS.get(filename, ""))
    return mat

MAT_FRAME = image_material(
    "Janelas - moldura grafite", "#101820",
    "helicopter_dark_metal.png", 0.28, 0.35
)
MAT_GLASS = image_material(
    "Janelas - vidro azul retangular", "#078BC4",
    "helicopter_blue_glass.png", 0.13, 0.25
)

def smooth(obj):
    if obj.type == "MESH":
        for poly in obj.data.polygons:
            poly.use_smooth = True

def rounded_panel(name, location, dimensions, material, bevel):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    mod = obj.modifiers.new("Cantos arredondados", "BEVEL")
    mod.width = bevel
    mod.segments = 5
    obj.modifiers.new("Normais suaves", "WEIGHTED_NORMAL")
    return obj

# Localiza as seis janelas laterais antigas no GLB.
old_windows = []
for obj in list(bpy.context.scene.objects):
    n = obj.name.lower()
    if ("moldura de janela" in n or "vidro azul da janela" in n
            or "reflexo no vidro" in n):
        old_windows.append(obj)

# Recupera os centros das janelas originais antes de removê-las.
# O GLB enviado contém três janelas de cada lado.
centers = []
for obj in old_windows:
    n = obj.name.lower()
    if "moldura de janela" in n:
        centers.append(obj.matrix_world.translation.copy())

# Mantém a ordem longitudinal e elimina centros repetidos.
unique = []
for p in centers:
    if not any((p-q).length < 0.08 for q in unique):
        unique.append(p)
unique.sort(key=lambda p: p.x)

# Apaga somente as janelas redondas antigas e seus reflexos.
for obj in old_windows:
    bpy.data.objects.remove(obj, do_unlink=True)

# Seis janelas retangulares: três de cada lado.
# No GLB de origem, a cabine é simétrica em torno do eixo lateral.
# O eixo Y é usado como espessura; X é comprimento e Z é altura.
for center in unique:
    side = 1 if center.y >= 0 else -1
    x = center.x
    z = center.z

    # Moldura retangular, ligeiramente saliente.
    frame_y = center.y + side * 0.035
    rounded_panel(
        "MOLDURA RETANGULAR - janela",
        (x, frame_y, z),
        (0.60, 0.095, 0.47),
        MAT_FRAME,
        0.105
    )

    # Vidro inserido na moldura, com uma pequena saliência externa.
    glass_y = center.y + side * 0.090
    rounded_panel(
        "VIDRO AZUL RETANGULAR",
        (x, glass_y, z),
        (0.505, 0.045, 0.375),
        MAT_GLASS,
        0.085
    )

    # Reflexo estreito e discreto no vidro, como faixa de luz.
    # Geometria simples, sem textura procedural.
    bpy.ops.mesh.primitive_cube_add(
        size=1,
        location=(x - 0.13, center.y + side * 0.118, z)
    )
    shine = bpy.context.object
    shine.name = "Reflexo estreito do vidro"
    shine.dimensions = (0.035, 0.012, 0.29)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    shine.data.materials.append(bpy.data.materials.get("Pintura branca - imagem")
                                or bpy.data.materials.new("Reflexo branco"))
    shine_mat = shine.data.materials[0]
    shine_mat.diffuse_color = hex_rgba("#DDF7FF")
    shine_mat.use_nodes = True
    shine_bsdf = shine_mat.node_tree.nodes.get("Principled BSDF")
    shine_bsdf.inputs["Base Color"].default_value = hex_rgba("#DDF7FF")
    shine_bsdf.inputs["Roughness"].default_value = 0.18

# Reforça o aspecto brilhante dos materiais existentes sem substituir
# a geometria ou os materiais que já vieram no GLB.
for mat in bpy.data.materials:
    if not mat.use_nodes:
        continue
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if not bsdf:
        continue
    if "vermelha" in mat.name.lower() or "red" in mat.name.lower():
        bsdf.inputs["Roughness"].default_value = 0.22
        bsdf.inputs["Metallic"].default_value = 0.18
    elif "branca" in mat.name.lower() or "white" in mat.name.lower():
        bsdf.inputs["Roughness"].default_value = 0.24

# Garante transparência no render, sem adicionar fundo.
scene = bpy.context.scene
scene.render.film_transparent = True

# Seleciona o modelo corrigido para facilitar a inspeção.
bpy.ops.object.select_all(action="DESELECT")
for obj in scene.objects:
    if obj.type in {"MESH", "CURVE"}:
        obj.select_set(True)

print("CORRECAO CONCLUIDA.")
print("Janelas circulares substituidas por janelas retangulares.")
print("Texturas solicitadas por imagem:", ", ".join(TEXTURE_REQUESTS.keys()))
print("Nenhuma textura procedural foi criada.")
