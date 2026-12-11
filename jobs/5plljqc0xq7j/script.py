# -*- coding: utf-8 -*-
"""
Ônibus Rodoviário Moderno - Blender (bpy)
Compatível com Blender 3.6 / 4.x
Execute em: Scripting > Abrir este arquivo > Run Script\nMantenha a pasta "texturas" ao lado deste arquivo .py.

Animações independentes (cada uma em seu próprio objeto/Action):
  1. Porta   -> Action "Porta_Anim"   (abre uma vez e fica aberta; fecha só quando solicitado)
  2. Direção -> Actions "Direcao_FE"/"Direcao_FD" (rodas dianteiras viram esquerda/direita)
  3. Pneus   -> Actions "Giro_*"      (rotação dos pneus no próprio eixo)

Controles: Viewport 3D > tecla N > aba "Ônibus"
  - Abrir Porta / Fechar Porta (insere a animação a partir do frame atual)
  - Ligar/Desligar Direção
  - Ligar/Desligar Giro dos Pneus
Também é possível chamar no console Python:  abrir_porta(frame), fechar_porta(frame)
"""

import bpy
import math
from mathutils import Matrix

# ------------------------------------------------------------------
# Parâmetros
# ------------------------------------------------------------------
COMPRIMENTO = 13.2
LARGURA = 2.55
ALTURA = 3.7
ALTURA_CHASSI = 0.55          # altura do piso da carroceria
RAIO_RODA = 0.52
LARG_PNEU = 0.30
EIXO_DIANT_X = COMPRIMENTO / 2 - 2.6
EIXOS_TRAS_X = [-COMPRIMENTO / 2 + 3.6, -COMPRIMENTO / 2 + 2.3]
DURACAO_PORTA = 30            # frames
ANG_PORTA = math.radians(-95)
ANG_DIRECAO = math.radians(28)
CICLO_DIRECAO = 120           # frames
FRAMES_POR_VOLTA = 24         # rotação dos pneus

# ------------------------------------------------------------------
# Utilidades
# ------------------------------------------------------------------
def limpar_cena():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for colecao in (bpy.data.meshes, bpy.data.materials, bpy.data.actions,
                    bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for item in list(colecao):
            if item.users == 0:
                colecao.remove(item)


def material(nome, cor, metal=0.0, rug=0.5, alpha=1.0, emissao=None, forca=0.0, textura=None):
    mat = bpy.data.materials.get(nome) or bpy.data.materials.new(nome)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    def setar(chave, valor):
        if chave in bsdf.inputs:
            bsdf.inputs[chave].default_value = valor
    setar("Base Color", (*cor, 1.0))
    setar("Metallic", metal)
    setar("Roughness", rug)
    if alpha < 1.0:
        setar("Alpha", alpha)
        if hasattr(mat, "blend_method"):
            mat.blend_method = 'BLEND'
    if emissao:
        setar("Emission Color", (*emissao, 1.0))
        setar("Emission", (*emissao, 1.0))
        setar("Emission Strength", forca)

    # Texturas ficam na pasta "texturas", ao lado deste script.
    if textura:
        caminho = os.path.join(TEXTURE_DIR, textura)
        if os.path.isfile(caminho):
            imagem = bpy.data.images.load(caminho, check_existing=True)
            imagem.name = os.path.splitext(textura)[0]
            imagem.pack()
            tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
            tex.name = "Textura_" + os.path.splitext(textura)[0]
            tex.label = "Textura: " + os.path.splitext(textura)[0]
            tex.image = imagem
            tex.interpolation = 'Linear'
            # Projeção em caixa evita esticar a imagem nas faces laterais.
            tex.projection = 'BOX'
            tex.projection_blend = 0.18
            tex.extension = 'REPEAT'

            # Um único Empty como referência mantém a escala da textura
            # consistente entre bancos, encostos e demais peças separadas.
            coords_obj = bpy.data.objects.get("Textura_Coordenadas_Global")
            if coords_obj is None:
                coords_obj = bpy.data.objects.new("Textura_Coordenadas_Global", None)
                bpy.context.scene.collection.objects.link(coords_obj)
                coords_obj.location = (0.0, 0.0, 0.0)
                coords_obj.empty_display_type = 'PLAIN_AXES'
                coords_obj.hide_render = True
                coords_obj.hide_viewport = True

            coords = mat.node_tree.nodes.new("ShaderNodeTexCoord")
            coords.object = coords_obj
            coords.location = (-600, 100)
            tex.location = (-350, 100)
            bsdf.location = (0, 100)
            mat.node_tree.links.new(coords.outputs["Object"], tex.inputs["Vector"])
            mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            print("AVISO: textura não encontrada:", caminho)

    mat.diffuse_color = (*cor, alpha)
    return mat


def aplicar_mat(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def suavizar(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


def cubo(nome, loc, dim, mat, pai=None, bevel=0.0, seg=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = nome
    o.scale = dim
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        m = o.modifiers.new("Bevel", 'BEVEL')
        m.width = bevel
        m.segments = seg
        m.limit_method = 'ANGLE'
        suavizar(o)
    aplicar_mat(o, mat)
    if pai:
        o.parent = pai
        o.matrix_parent_inverse = pai.matrix_world.inverted()
    return o


def cilindro_y(nome, loc, raio, prof, mat, pai=None, verts=48):
    """Cilindro com eixo no Y (eixo da roda)."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=raio, depth=prof, location=(0, 0, 0))
    o = bpy.context.active_object
    o.name = nome
    o.data.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
    suavizar(o)
    aplicar_mat(o, mat)
    if pai:
        o.parent = pai
    o.location = loc
    return o


def vazio(nome, loc, pai=None, tam=0.4):
    o = bpy.data.objects.new(nome, None)
    o.empty_display_type = 'PLAIN_AXES'
    o.empty_display_size = tam
    bpy.context.scene.collection.objects.link(o)
    if pai:
        o.parent = pai
    o.location = loc
    return o


def fcurves_de(obj):
    """Retorna as F-Curves da action do objeto (compatível com actions em camadas do 4.4+)."""
    ad = obj.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "layers") and len(act.layers) > 0:
        curvas = []
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    curvas.extend(cb.fcurves)
        return curvas
    return list(act.fcurves)


def interpolacao(obj, tipo):
    for fc in fcurves_de(obj):
        for kp in fc.keyframe_points:
            kp.interpolation = tipo


def ciclico(obj):
    for fc in fcurves_de(obj):
        if not any(m.type == 'CYCLES' for m in fc.modifiers):
            fc.modifiers.new('CYCLES')


# ------------------------------------------------------------------
# Materiais
# ------------------------------------------------------------------
def criar_materiais():
    return {
        "pintura": material("Pintura_Branca", (0.92, 0.93, 0.95), 0.3, 0.25, textura="Pintura_Branca.jpg"),
        "faixa": material("Faixa_Azul", (0.02, 0.18, 0.55), 0.4, 0.3),
        "faixa2": material("Faixa_Laranja", (0.95, 0.42, 0.05), 0.4, 0.3),
        "vidro": material("Vidro_Fume", (0.02, 0.03, 0.05), 0.2, 0.05, alpha=0.75, textura="Vidro_Fume.jpg"),
        "preto": material("Plastico_Preto", (0.02, 0.02, 0.02), 0.0, 0.6),
        "borracha": material("Borracha_Pneu", (0.015, 0.015, 0.015), 0.0, 0.9, textura="Borracha_Pneu.jpg"),
        "cromo": material("Cromo", (0.85, 0.85, 0.88), 1.0, 0.1),
        "aro": material("Aluminio_Aro", (0.7, 0.72, 0.75), 1.0, 0.25, textura="Aluminio_Aro.jpg"),
        "farol": material("Farol", (1, 1, 0.95), 0.0, 0.1, emissao=(1, 1, 0.9), forca=8),
        "lanterna": material("Lanterna", (0.8, 0.02, 0.02), 0.0, 0.2, emissao=(1, 0.05, 0.02), forca=5),
        "seta": material("Seta", (1, 0.45, 0.0), 0.0, 0.2, emissao=(1, 0.45, 0.0), forca=3),
        "led": material("Letreiro_LED", (0.05, 0.05, 0.05), 0.0, 0.4, emissao=(1, 0.6, 0.0), forca=4),
        "chassi": material("Chassi", (0.08, 0.08, 0.09), 0.6, 0.5),
        "banco": material("Banco_Tecido", (0.08, 0.12, 0.3), 0.0, 0.8, textura="Banco_Tecido.jpg"),
    }


# ------------------------------------------------------------------
# Carroceria
# ------------------------------------------------------------------
def criar_carroceria(raiz, M):
    L, W, H = COMPRIMENTO, LARGURA, ALTURA
    z0 = ALTURA_CHASSI
    zc = z0 + H / 2

    corpo = cubo("Carroceria", (0, 0, zc), (L, W, H), M["pintura"], raiz, bevel=0.18, seg=5)

    # Recortes das caixas de roda (boolean)
    for i, x in enumerate([EIXO_DIANT_X] + EIXOS_TRAS_X):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=RAIO_RODA + 0.1, depth=W + 0.5,
                                            location=(x, 0, RAIO_RODA), rotation=(math.radians(90), 0, 0))
        cort = bpy.context.active_object
        cort.name = f"Cortador_Roda_{i}"
        cort.display_type = 'WIRE'
        cort.hide_render = True
        cort.hide_viewport = True
        b = corpo.modifiers.new(f"Caixa_Roda_{i}", 'BOOLEAN')
        b.object = cort
        b.operation = 'DIFFERENCE'
        cort.parent = raiz

    # Para-brisa (inclinado) e vidro traseiro
    cubo("Parabrisa", (L / 2 + 0.005, 0, z0 + H * 0.58), (0.06, W - 0.2, H * 0.68), M["vidro"], raiz, bevel=0.06)
    cubo("Vidro_Traseiro", (-L / 2 - 0.005, 0, z0 + H * 0.72), (0.06, W - 0.4, H * 0.32), M["vidro"], raiz, bevel=0.05)

    # Janelas laterais contínuas (faixa de vidro)
    zj = z0 + H * 0.66
    hj = H * 0.36
    porta_x = L / 2 - 1.05
    # lado esquerdo (motorista): janela inteira
    cubo("Janelas_Esq", (-0.35, W / 2 + 0.005, zj), (L - 1.6, 0.04, hj), M["vidro"], raiz, bevel=0.04)
    # lado direito: janelas atrás da porta
    cubo("Janelas_Dir", (-0.85, -W / 2 - 0.005, zj), (L - 2.9, 0.04, hj), M["vidro"], raiz, bevel=0.04)
    # Colunas entre janelas
    n = 8
    for lado, y in (("Esq", W / 2 + 0.03), ("Dir", -W / 2 - 0.03)):
        for k in range(1, n):
            x = -L / 2 + 0.6 + k * (L - 2.4) / n
            cubo(f"Coluna_{lado}_{k}", (x, y, zj), (0.07, 0.02, hj), M["preto"], raiz)

    # Faixas decorativas
    for lado, s in (("Esq", 1), ("Dir", -1)):
        cubo(f"Faixa_Azul_{lado}", (0, s * (W / 2 + 0.01), z0 + H * 0.36), (L - 0.6, 0.02, 0.28), M["faixa"], raiz)
        cubo(f"Faixa_Laranja_{lado}", (0, s * (W / 2 + 0.012), z0 + H * 0.27), (L - 0.6, 0.02, 0.08), M["faixa2"], raiz)
        # Bagageiros (portas do porta-malas)
        for k in range(4):
            x = -L / 2 + 4.6 + k * 1.15
            if x < EIXO_DIANT_X - 1.0:
                cubo(f"Bagageiro_{lado}_{k}", (x, s * (W / 2 + 0.008), z0 + 0.55), (1.05, 0.015, 0.75), M["pintura"], raiz, bevel=0.02)
                cubo(f"Puxador_Bag_{lado}_{k}", (x, s * (W / 2 + 0.025), z0 + 0.8), (0.18, 0.02, 0.04), M["cromo"], raiz)

    # Para-choques
    cubo("Parachoque_Diant", (L / 2 + 0.06, 0, z0 + 0.25), (0.2, W + 0.02, 0.45), M["preto"], raiz, bevel=0.06)
    cubo("Parachoque_Tras", (-L / 2 - 0.06, 0, z0 + 0.25), (0.2, W + 0.02, 0.45), M["preto"], raiz, bevel=0.06)
    cubo("Grade_Frontal", (L / 2 + 0.03, 0, z0 + 0.65), (0.04, W * 0.6, 0.3), M["cromo"], raiz, bevel=0.02)

    # Faróis, setas e lanternas
    for s in (1, -1):
        cubo(f"Farol_{s}", (L / 2 + 0.05, s * (W / 2 - 0.35), z0 + 0.62), (0.05, 0.5, 0.16), M["farol"], raiz, bevel=0.03)
        cubo(f"Seta_Diant_{s}", (L / 2 + 0.05, s * (W / 2 - 0.08), z0 + 0.62), (0.05, 0.08, 0.16), M["seta"], raiz)
        cubo(f"Lanterna_{s}", (-L / 2 - 0.05, s * (W / 2 - 0.2), z0 + 1.2), (0.05, 0.18, 0.9), M["lanterna"], raiz, bevel=0.03)
        cubo(f"Seta_Tras_{s}", (-L / 2 - 0.05, s * (W / 2 - 0.2), z0 + 0.65), (0.05, 0.18, 0.15), M["seta"], raiz)
        # Retrovisores
        haste = cubo(f"Haste_Retrovisor_{s}", (L / 2 + 0.35, s * (W / 2 - 0.1), z0 + H * 0.88), (0.7, 0.05, 0.05), M["preto"], raiz, bevel=0.02)
        cubo(f"Retrovisor_{s}", (L / 2 + 0.7, s * (W / 2 + 0.05), z0 + H * 0.7), (0.08, 0.22, 0.45), M["preto"], raiz, bevel=0.04)
        cubo(f"Espelho_{s}", (L / 2 + 0.655, s * (W / 2 + 0.05), z0 + H * 0.7), (0.01, 0.18, 0.4), M["cromo"], raiz)

    # Letreiro de destino
    cubo("Letreiro", (L / 2 + 0.04, 0, z0 + H * 0.95), (0.03, W * 0.7, 0.22), M["led"], raiz)
    # Ar-condicionado no teto
    cubo("Ar_Condicionado", (-1.0, 0, z0 + H + 0.12), (3.2, W * 0.75, 0.25), M["pintura"], raiz, bevel=0.08)
    cubo("Grade_AC", (-1.0, 0, z0 + H + 0.25), (2.8, W * 0.6, 0.02), M["preto"], raiz)
    # Escotilhas
    for x in (2.5, -4.0):
        cubo(f"Escotilha_{x}", (x, 0, z0 + H + 0.04), (0.8, 0.8, 0.08), M["preto"], raiz, bevel=0.03)
    # Grade do motor traseiro
    cubo("Grade_Motor", (-L / 2 - 0.02, 0, z0 + 0.75), (0.03, W * 0.7, 0.5), M["preto"], raiz)
    # Chassi inferior
    cubo("Chassi", (0, 0, z0 - 0.1), (L - 1.0, W - 0.4, 0.3), M["chassi"], raiz)

    # Interior simples: piso e poltronas
    cubo("Piso", (0, 0, z0 + 1.25), (L - 0.6, W - 0.15, 0.05), M["chassi"], raiz)
    for k in range(11):
        x = EIXO_DIANT_X - 1.4 - k * 0.85
        for y in (0.85, 0.4, -0.4, -0.85):
            cubo(f"Poltrona_{k}_{y}", (x, y, z0 + 1.55), (0.45, 0.42, 0.5), M["banco"], raiz, bevel=0.06)
            cubo(f"Encosto_{k}_{y}", (x - 0.22, y, z0 + 1.95), (0.1, 0.42, 0.75), M["banco"], raiz, bevel=0.04)
    return corpo


# ------------------------------------------------------------------
# Porta (lado direito, dianteira) - pivô na dobradiça
# ------------------------------------------------------------------
def criar_porta(raiz, M):
    L, W, H = COMPRIMENTO, LARGURA, ALTURA
    z0 = ALTURA_CHASSI
    larg = 1.0
    alt = H * 0.88
    x_dobra = L / 2 - 0.45            # dobradiça na frente da porta
    y = -W / 2 - 0.04

    pivo = vazio("Porta_Pivo", (x_dobra, y, z0 + alt / 2 + 0.05), raiz, tam=0.5)
    painel = cubo("Porta_Painel", (0, 0, 0), (larg, 0.05, alt), M["pintura"], None, bevel=0.03)
    painel.parent = pivo
    painel.location = (-larg / 2, 0, 0)
    vid1 = cubo("Porta_Vidro_Sup", (0, 0, 0), (larg - 0.15, 0.06, alt * 0.45), M["vidro"], None, bevel=0.02)
    vid1.parent = pivo
    vid1.location = (-larg / 2, -0.005, alt * 0.2)
    vid2 = cubo("Porta_Vidro_Inf", (0, 0, 0), (larg - 0.15, 0.06, alt * 0.25), M["vidro"], None, bevel=0.02)
    vid2.parent = pivo
    vid2.location = (-larg / 2, -0.005, -alt * 0.22)
    mac = cubo("Porta_Macaneta", (0, 0, 0), (0.04, 0.04, 0.35), M["cromo"], None)
    mac.parent = pivo
    mac.location = (-larg + 0.1, -0.04, -0.05)
    # Vão da porta (escuro) e degraus
    cubo("Vao_Porta", (x_dobra - larg / 2, -W / 2 + 0.01, z0 + alt / 2 + 0.05), (larg - 0.02, 0.04, alt - 0.02), M["preto"], raiz)
    for k in range(3):
        cubo(f"Degrau_{k}", (x_dobra - larg / 2, -W / 2 + 0.25 + k * 0.25, z0 + 0.2 + k * 0.35), (larg - 0.1, 0.3, 0.06), M["chassi"], raiz)
    return pivo


def _garantir_action_porta(pivo):
    if pivo.animation_data is None:
        pivo.animation_data_create()


def abrir_porta(frame_inicio=None):
    """Abre a porta UMA vez a partir de frame_inicio; ao terminar, permanece aberta."""
    pivo = bpy.data.objects["Porta_Pivo"]
    cena = bpy.context.scene
    f = cena.frame_current if frame_inicio is None else frame_inicio
    _garantir_action_porta(pivo)
    pivo.rotation_euler.z = 0.0
    pivo.keyframe_insert("rotation_euler", index=2, frame=f)
    pivo.rotation_euler.z = ANG_PORTA
    pivo.keyframe_insert("rotation_euler", index=2, frame=f + DURACAO_PORTA)
    _finalizar_porta(pivo)
    cena.frame_end = max(cena.frame_end, f + DURACAO_PORTA + 10)


def fechar_porta(frame_inicio=None):
    """Fecha a porta UMA vez, somente quando chamada; ao terminar, permanece fechada."""
    pivo = bpy.data.objects["Porta_Pivo"]
    cena = bpy.context.scene
    f = cena.frame_current if frame_inicio is None else frame_inicio
    _garantir_action_porta(pivo)
    pivo.rotation_euler.z = ANG_PORTA
    pivo.keyframe_insert("rotation_euler", index=2, frame=f)
    pivo.rotation_euler.z = 0.0
    pivo.keyframe_insert("rotation_euler", index=2, frame=f + DURACAO_PORTA)
    _finalizar_porta(pivo)
    cena.frame_end = max(cena.frame_end, f + DURACAO_PORTA + 10)


def _finalizar_porta(pivo):
    pivo.animation_data.action.name = "Porta_Anim"
    for fc in fcurves_de(pivo):
        for m in list(fc.modifiers):          # garante: SEM loop
            fc.modifiers.remove(m)
        fc.extrapolation = 'CONSTANT'         # mantém o último estado
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.easing = 'EASE_IN_OUT' if hasattr(kp, "easing") else kp.easing


# ------------------------------------------------------------------
# Rodas: pivô de direção (Z) -> pivô de giro (Y) -> pneu/aro
# ------------------------------------------------------------------
def montar_roda(nome, pai, M, dupla=False):
    giro = vazio(f"Giro_{nome}", (0, 0, 0), pai, tam=0.3)
    s = 1 if pai.location.y > 0 else -1
    offsets = [0.0] if not dupla else [-0.17 * s, 0.17 * s]
    for i, oy in enumerate(offsets):
        pneu = cilindro_y(f"Pneu_{nome}_{i}", (0, oy, 0), RAIO_RODA, LARG_PNEU, M["borracha"], giro, 64)
        bv = pneu.modifiers.new("Bevel", 'BEVEL'); bv.width = 0.08; bv.segments = 4
        # Sulcos do pneu (blocos na banda de rodagem)
        for k in range(24):
            a = k * 2 * math.pi / 24
            bloco = cubo(f"Sulco_{nome}_{i}_{k}", (0, 0, 0), (0.05, LARG_PNEU * 0.8, 0.03), M["borracha"])
            bloco.parent = giro
            bloco.location = (math.sin(a) * RAIO_RODA, oy, math.cos(a) * RAIO_RODA)
            bloco.rotation_euler = (0, a, 0)
    face = s * (LARG_PNEU / 2 + (0.17 if dupla else 0) + 0.01)
    aro = cilindro_y(f"Aro_{nome}", (0, face, 0), RAIO_RODA * 0.62, 0.04, M["aro"], giro, 48)
    cubo_ = cilindro_y(f"Cubo_{nome}", (0, face + s * 0.04, 0), 0.12, 0.08, M["cromo"], giro, 24)
    for k in range(10):
        a = k * 2 * math.pi / 10
        p = cilindro_y(f"Porca_{nome}_{k}", (math.sin(a) * 0.19, face + s * 0.03, math.cos(a) * 0.19), 0.025, 0.05, M["cromo"], giro, 6)
    # Furos/raios do aro (marcadores escuros deixam a rotação visível)
    for k in range(8):
        a = k * 2 * math.pi / 8
        fu = cilindro_y(f"Furo_{nome}_{k}", (math.sin(a) * 0.25, face + s * 0.022, math.cos(a) * 0.25), 0.05, 0.01, M["preto"], giro, 16)
    return giro


def criar_rodas(raiz, M):
    y_roda = LARGURA / 2 - LARG_PNEU / 2 - 0.05
    direcao, giros = [], []
    # Dianteiras (com pivô de direção)
    for lado, s in (("FE", 1), ("FD", -1)):
        piv = vazio(f"Direcao_{lado}", (EIXO_DIANT_X, s * y_roda, RAIO_RODA), raiz, tam=0.6)
        direcao.append(piv)
        giros.append(montar_roda(lado, piv, M))
    # Traseiras (tração com rodado duplo + eixo auxiliar)
    for e, x in enumerate(EIXOS_TRAS_X):
        for lado, s in (("E", 1), ("D", -1)):
            y = s * (LARGURA / 2 - LARG_PNEU - 0.08)
            sup = vazio(f"Suporte_T{e}{lado}", (x, y, RAIO_RODA), raiz, tam=0.3)
            giros.append(montar_roda(f"T{e}{lado}", sup, M, dupla=(e == 0)))
    # Eixos visuais
    for x in [EIXO_DIANT_X] + EIXOS_TRAS_X:
        cilindro_y(f"Eixo_{x:.1f}", (x, 0, RAIO_RODA), 0.07, LARGURA - 0.5, M["chassi"], raiz, 16)
    return direcao, giros


def animar_direcao(direcao):
    for piv in direcao:
        piv.animation_data_create()
        seq = [(1, 0), (CICLO_DIRECAO * 0.25, ANG_DIRECAO), (CICLO_DIRECAO * 0.5, 0),
               (CICLO_DIRECAO * 0.75, -ANG_DIRECAO), (CICLO_DIRECAO + 1, 0)]
        for f, ang in seq:
            piv.rotation_euler.z = ang
            piv.keyframe_insert("rotation_euler", index=2, frame=f)
        piv.animation_data.action.name = f"{piv.name}_Anim"
        interpolacao(piv, 'BEZIER')
        ciclico(piv)


def animar_pneus(giros):
    for g in giros:
        g.animation_data_create()
        g.rotation_euler.y = 0
        g.keyframe_insert("rotation_euler", index=1, frame=1)
        g.rotation_euler.y = 2 * math.pi          # frente do ônibus = +X
        g.keyframe_insert("rotation_euler", index=1, frame=1 + FRAMES_POR_VOLTA)
        g.animation_data.action.name = f"{g.name}_Anim"
        interpolacao(g, 'LINEAR')
        ciclico(g)


def alternar(objs, ligado):
    for o in objs:
        for fc in fcurves_de(o):
            fc.mute = not ligado
        if not ligado:
            # volta à posição neutra quando desligado
            if o.name.startswith("Direcao_"):
                o.rotation_euler.z = 0
            else:
                o.rotation_euler.y = 0


def objs_direcao():
    return [o for o in bpy.data.objects if o.name.startswith("Direcao_")]


def objs_giro():
    return [o for o in bpy.data.objects if o.name.startswith("Giro_")]


# ------------------------------------------------------------------
# Interface (Viewport > N > Ônibus)
# ------------------------------------------------------------------
class ONIBUS_OT_abrir(bpy.types.Operator):
    bl_idname = "onibus.abrir_porta"
    bl_label = "Abrir Porta"
    bl_description = "Anima a abertura (uma vez) a partir do frame atual"
    def execute(self, context):
        abrir_porta(context.scene.frame_current)
        return {'FINISHED'}


class ONIBUS_OT_fechar(bpy.types.Operator):
    bl_idname = "onibus.fechar_porta"
    bl_label = "Fechar Porta"
    bl_description = "Anima o fechamento (uma vez) a partir do frame atual"
    def execute(self, context):
        fechar_porta(context.scene.frame_current)
        return {'FINISHED'}


def _upd_direcao(self, context):
    alternar(objs_direcao(), self.onibus_direcao)


def _upd_pneus(self, context):
    alternar(objs_giro(), self.onibus_pneus)


class ONIBUS_PT_painel(bpy.types.Panel):
    bl_label = "Ônibus Rodoviário"
    bl_idname = "ONIBUS_PT_painel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Ônibus"
    def draw(self, context):
        col = self.layout.column(align=True)
        col.label(text="Porta (sem loop):")
        row = col.row(align=True)
        row.operator("onibus.abrir_porta", icon='TRIA_RIGHT')
        row.operator("onibus.fechar_porta", icon='TRIA_LEFT')
        col.separator()
        col.prop(context.scene, "onibus_direcao", text="Direção (esq./dir.)")
        col.prop(context.scene, "onibus_pneus", text="Giro dos Pneus")


CLASSES = (ONIBUS_OT_abrir, ONIBUS_OT_fechar, ONIBUS_PT_painel)


def registrar():
    for c in CLASSES:
        try:
            bpy.utils.unregister_class(c)
        except Exception:
            pass
        bpy.utils.register_class(c)
    bpy.types.Scene.onibus_direcao = bpy.props.BoolProperty(default=True, update=_upd_direcao)
    bpy.types.Scene.onibus_pneus = bpy.props.BoolProperty(default=True, update=_upd_pneus)


# ------------------------------------------------------------------
# Cena: chão, luz, câmera
# ------------------------------------------------------------------
def criar_ambiente():

    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    sol = bpy.context.active_object
    sol.data.energy = 4
    sol.rotation_euler = (math.radians(45), math.radians(15), math.radians(35))

    bpy.ops.object.camera_add(location=(17, -14, 4.5))
    cam = bpy.context.active_object
    cam.data.lens = 35
    alvo = vazio("Alvo_Camera", (1.5, 0, 1.8))
    t = cam.constraints.new('TRACK_TO')
    t.target = alvo
    t.track_axis = 'TRACK_NEGATIVE_Z'
    t.up_axis = 'UP_Y'
    bpy.context.scene.camera = cam


# ------------------------------------------------------------------
# Principal
# ------------------------------------------------------------------
def main():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    limpar_cena()
    cena = bpy.context.scene
    cena.frame_start = 1
    cena.frame_end = 240
    cena.render.fps = 24

    M = criar_materiais()
    raiz = vazio("Onibus_Raiz", (0, 0, 0), tam=1.0)
    criar_carroceria(raiz, M)
    criar_porta(raiz, M)
    direcao, giros = criar_rodas(raiz, M)

    animar_direcao(direcao)
    animar_pneus(giros)
    abrir_porta(20)        # abre UMA vez (frames 20-50) e permanece aberta
    # Para fechar, use o botão "Fechar Porta" ou: fechar_porta(<frame>)

    criar_ambiente()
    registrar()
    cena.frame_set(1)
    print("Ônibus rodoviário criado. Painel: Viewport > N > aba 'Ônibus'.")


main()
