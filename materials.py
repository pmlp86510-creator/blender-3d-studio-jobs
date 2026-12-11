# Biblioteca de materiais do Cloudforge, disponível nos scripts como MAT.
# Tudo é feito por bpy; nada depende da interface do Blender.
import bpy, os

PRESETS = {
    "plastico": {"color": (0.8, 0.1, 0.1, 1), "roughness": 0.35},
    "borracha": {"color": (0.05, 0.05, 0.05, 1), "roughness": 0.9},
    "metal": {"color": (0.8, 0.8, 0.82, 1), "metallic": 1, "roughness": 0.25},
    "ouro": {"color": (1, 0.77, 0.34, 1), "metallic": 1, "roughness": 0.2},
    "cobre": {"color": (0.95, 0.64, 0.54, 1), "metallic": 1, "roughness": 0.3},
    "cromo": {"color": (0.95, 0.95, 0.95, 1), "metallic": 1, "roughness": 0.05},
    "vidro": {"color": (0.9, 0.95, 1, 1), "roughness": 0.02, "transmission": 1, "ior": 1.45, "alpha": 0.3},
    "madeira": {"color": (0.45, 0.27, 0.12, 1), "roughness": 0.6, "procedural": ("madeira", {})},
    "marmore": {"color": (0.92, 0.92, 0.9, 1), "roughness": 0.15, "procedural": ("marmore", {})},
    "concreto": {"color": (0.55, 0.55, 0.53, 1), "roughness": 0.95, "procedural": ("ruido", {"scale": 30}), "bump": 0.3},
    "tecido": {"color": (0.2, 0.3, 0.6, 1), "roughness": 1, "sheen": 0.5},
    "pele": {"color": (0.9, 0.68, 0.55, 1), "roughness": 0.5, "subsurface": 0.2},
    "neon": {"color": (0.1, 1, 0.6, 1), "emission": (0.1, 1, 0.6, 1), "emission_strength": 5},
}

# Nome amigável -> entrada do Principled BSDF (Blender 4.x).
INPUTS = {
    "color": "Base Color", "metallic": "Metallic", "roughness": "Roughness", "alpha": "Alpha",
    "ior": "IOR", "specular": "Specular IOR Level", "transmission": "Transmission Weight",
    "emission": "Emission Color", "emission_strength": "Emission Strength", "coat": "Coat Weight",
    "sheen": "Sheen Weight", "subsurface": "Subsurface Weight",
}

def _rgba(c):
    if isinstance(c, str):
        h = c.lstrip("#"); c = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    c = tuple(c)
    return c + (1,) * (4 - len(c))

def _material(m):
    if isinstance(m, bpy.types.Material): return m
    if m in bpy.data.materials: return bpy.data.materials[m]
    raise KeyError("Material não encontrado: %s" % m)

def _bsdf(mat):
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    b = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not b:
        b = nodes.new("ShaderNodeBsdfPrincipled")
        out = next((n for n in nodes if n.type == "OUTPUT_MATERIAL"), None) or nodes.new("ShaderNodeOutputMaterial")
        mat.node_tree.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    return b

def _objects(target):
    if isinstance(target, (list, tuple, set)): return [o for t in target for o in _objects(t)]
    if isinstance(target, bpy.types.Object): return [target]
    if target == "*": return [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if target in bpy.data.objects: return [bpy.data.objects[target]]
    raise KeyError("Objeto não encontrado: %s" % target)

def list_materials(): return sorted(m.name for m in bpy.data.materials)
def list_presets(): return sorted(PRESETS)
def get(name): return _material(name)

def create(name, preset=None, **props):
    """Cria (ou reaproveita) um material. Ex.: MAT.create("Capa", "metal", color="#3366ff")."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    _bsdf(mat)
    base = dict(PRESETS[preset]) if preset else {}
    if preset and preset not in PRESETS: raise KeyError("Preset desconhecido: %s" % preset)
    base.update(props)
    return configure(mat, **base)

def configure(material, procedural=None, bump=None, texture=None, normal_map=None, **props):
    """Altera cor, brilho, rugosidade, metalicidade, transparência, emissão etc."""
    mat = _material(material); b = _bsdf(mat)
    for key, value in props.items():
        if key not in INPUTS: raise KeyError("Propriedade desconhecida: %s (use %s)" % (key, ", ".join(INPUTS)))
        if INPUTS[key] not in b.inputs: continue
        b.inputs[INPUTS[key]].default_value = _rgba(value) if key in ("color", "emission") else value
    if "alpha" in props or "transmission" in props:
        transparent = props.get("alpha", 1) < 1 or props.get("transmission", 0) > 0
        mat.blend_method = "BLEND" if transparent else "OPAQUE"
    if procedural: procedural_texture(mat, procedural[0], **procedural[1]) if isinstance(procedural, tuple) else procedural_texture(mat, procedural)
    if texture: image_texture(mat, texture)
    if normal_map: image_texture(mat, normal_map, input="Normal")
    if bump: relief(mat, bump)
    return mat

def _color_out(mat):
    b = _bsdf(mat); link = b.inputs["Base Color"].links
    return link[0].from_socket if link else None

def procedural_texture(material, kind="ruido", scale=5.0, colors=None, detail=8.0):
    """Tipos: ruido, voronoi, ondas, madeira, marmore, xadrez, tijolo, gradiente."""
    mat = _material(material); b = _bsdf(mat); nt = mat.node_tree; n = nt.nodes
    coord = n.new("ShaderNodeTexCoord")
    types = {"ruido": "ShaderNodeTexNoise", "voronoi": "ShaderNodeTexVoronoi", "ondas": "ShaderNodeTexWave",
             "madeira": "ShaderNodeTexWave", "marmore": "ShaderNodeTexWave", "xadrez": "ShaderNodeTexChecker",
             "tijolo": "ShaderNodeTexBrick", "gradiente": "ShaderNodeTexGradient"}
    if kind not in types: raise KeyError("Textura procedural desconhecida: %s (use %s)" % (kind, ", ".join(types)))
    tex = n.new(types[kind]); nt.links.new(coord.outputs["Generated" if kind != "xadrez" else "UV"], tex.inputs["Vector"])
    if "Scale" in tex.inputs: tex.inputs["Scale"].default_value = scale
    if "Detail" in tex.inputs: tex.inputs["Detail"].default_value = detail
    if kind == "madeira": tex.wave_type = "RINGS"; tex.inputs["Distortion"].default_value = 6
    if kind == "marmore": tex.inputs["Distortion"].default_value = 12
    base = tuple(b.inputs["Base Color"].default_value)
    c1, c2 = (colors or (tuple(x * 0.45 for x in base[:3]) + (1,), base))
    if kind in ("xadrez", "tijolo"):
        tex.inputs["Color1"].default_value = _rgba(c1); tex.inputs["Color2"].default_value = _rgba(c2)
        nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    else:
        ramp = n.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = _rgba(c1); ramp.color_ramp.elements[1].color = _rgba(c2)
        nt.links.new(tex.outputs["Fac" if "Fac" in tex.outputs else "Distance"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return tex

def image_texture(material, image, input="Base Color"):
    """Usa uma imagem enviada (nome em TEXTURES ou caminho). input pode ser Base Color, Roughness, Metallic ou Normal."""
    mat = _material(material); b = _bsdf(mat); nt = mat.node_tree
    path = _TEXTURES.get(image, image) if isinstance(image, str) else None
    img = image if isinstance(image, bpy.types.Image) else bpy.data.images.load(path, check_existing=True)
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
    if input == "Normal":
        img.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tex.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    else:
        if input != "Base Color": img.colorspace_settings.name = "Non-Color"
        nt.links.new(tex.outputs["Color"], b.inputs[input])
    return tex

def relief(material, strength=0.5, scale=20.0):
    """Relevo (bump) a partir da cor atual ou de um ruído procedural."""
    mat = _material(material); b = _bsdf(mat); nt = mat.node_tree
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = strength
    src = _color_out(mat)
    if not src:
        noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = scale; src = noise.outputs["Fac"]
    nt.links.new(src, bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return bump

def apply(target, material, replace=True, faces=None):
    """Aplica a objetos ("Corpo", ["Roda1","Roda2"], "*"). faces: índices de faces para aplicar só a uma parte."""
    mat = _material(material)
    for obj in _objects(target):
        if not hasattr(obj.data, "materials"): continue
        if faces is None and replace:
            obj.data.materials.clear(); obj.data.materials.append(mat); continue
        if mat.name not in obj.data.materials: obj.data.materials.append(mat)
        idx = list(obj.data.materials).index(mat)
        for i in (faces if faces is not None else range(len(obj.data.polygons))): obj.data.polygons[i].material_index = idx
    return mat

def copy(material, new_name, **changes):
    mat = _material(material).copy(); mat.name = new_name
    return configure(mat, **changes) if changes else mat

def remove(material):
    bpy.data.materials.remove(_material(material))

def of(obj): return [m.name for m in _objects(obj)[0].data.materials if m]

def bake(target, size=1024):
    """Converte texturas procedurais em imagem para o GLB (glTF não guarda nós procedurais). Precisa de UVs."""
    scene = bpy.context.scene; old = scene.render.engine; scene.render.engine = "CYCLES"; scene.cycles.samples = 4
    for obj in _objects(target):
        if not obj.data.uv_layers:
            bpy.context.view_layer.objects.active = obj; bpy.ops.object.select_all(action="DESELECT"); obj.select_set(True)
            bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(); bpy.ops.object.mode_set(mode="OBJECT")
        for mat in {m for m in obj.data.materials if m}:
            b = _bsdf(mat); nt = mat.node_tree
            if not b.inputs["Base Color"].links: continue
            img = bpy.data.images.new("%s_%s_cor" % (obj.name, mat.name), size, size)
            node = nt.nodes.new("ShaderNodeTexImage"); node.image = img; nt.nodes.active = node
            bpy.ops.object.select_all(action="DESELECT"); obj.select_set(True); bpy.context.view_layer.objects.active = obj
            bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
            img.filepath_raw = os.path.join(bpy.app.tempdir, img.name + ".png"); img.file_format = "PNG"; img.save()
            img.filepath = img.filepath_raw
            nt.links.new(node.outputs["Color"], b.inputs["Base Color"])
    scene.render.engine = old

_TEXTURES = {}
def _bind(textures): _TEXTURES.clear(); _TEXTURES.update(textures)
