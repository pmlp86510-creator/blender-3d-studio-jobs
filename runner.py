# Executado DENTRO do Blender: blender -b -P runner.py -- <job_dir> <script> <model_or_empty>
import bpy, sys, os, json, traceback, shutil, ast
argv = sys.argv[sys.argv.index("--") + 1:]
job_dir, script_path, model_path = os.path.abspath(argv[0]), os.path.abspath(argv[1]), (os.path.abspath(argv[2]) if len(argv) > 2 and argv[2] else "")
out = os.path.join(job_dir, "out")
os.makedirs(out, exist_ok=True)
result = {"ok": True, "error": None, "objects": [], "frames": [1, 1], "files": []}
texture_dir = os.path.join(job_dir, "textures")
os.makedirs(texture_dir, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(globals().get("__file__", "runner.py"))))
import materials as MAT
import video
config_path = os.path.join(job_dir, "config.json")
mode = json.load(open(config_path)).get("mode", "3d") if os.path.isfile(config_path) else "3d"
if mode not in ("3d", "2d"):
    raise ValueError("Modo inválido")
media_dir = os.path.join(job_dir, "media")
os.makedirs(media_dir, exist_ok=True)
media = {name: os.path.join(media_dir, name) for name in sorted(os.listdir(media_dir)) if os.path.isfile(os.path.join(media_dir, name))}
textures = {name: os.path.join(texture_dir, name) for name in sorted(os.listdir(texture_dir)) if os.path.isfile(os.path.join(texture_dir, name))}
textures.update({name: path for name, path in media.items() if os.path.splitext(name)[1].lower() in (".png", ".jpg", ".jpeg")})

def import_model(p):
    ext = os.path.splitext(p)[1].lower()
    if ext == ".blend":
        bpy.ops.wm.open_mainfile(filepath=p)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if ext in (".glb", ".gltf"): bpy.ops.import_scene.gltf(filepath=p)
        elif ext == ".fbx": bpy.ops.import_scene.fbx(filepath=p)
        elif ext == ".obj": bpy.ops.wm.obj_import(filepath=p)
        else: raise ValueError("Formato não suportado: " + ext)

def compile_script(code):
    # Blender 4.2 renamed Eevee; keep older generated scripts executable.
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and node.value == "BLENDER_EEVEE":
            node.value = "BLENDER_EEVEE_NEXT"
    return compile(tree, "seu_script.py", "exec")

def export_obj(filepath, image_paths):
    # OBJ's exporter reads the packed-file path rather than image.filepath.
    # BLEND/GLB/FBX have already been saved with packed textures at this point.
    for image, path in image_paths:
        if image.packed_file:
            image.unpack(method="USE_ORIGINAL")
        image.filepath = path
    bpy.ops.wm.obj_export(filepath=filepath, export_materials=True, path_mode="RELATIVE")

try:
    if model_path:
        import_model(model_path)
    MAT._bind(textures)
    if script_path and os.path.getsize(script_path) > 0:
        code = open(script_path, encoding="utf-8").read()
        exec(compile_script(code), {"__name__": "__main__", "bpy": bpy, "TEXTURE_DIR": texture_dir, "TEXTURES": textures, "MAT": MAT, "MEDIA_DIR": media_dir, "MEDIA": media})
except Exception:
    result["ok"] = False
    result["error"] = traceback.format_exc()

try:
    sc = bpy.context.scene
    if mode == "2d":
        video.configure(sc, out)
        video.preserve_media(out)
    result["frames"] = [sc.frame_start, sc.frame_end]
    result["objects"] = [{"name": o.name, "type": o.type} for o in sc.objects]
    # Put used images beside OBJ/MTL and pack them into BLEND for future revisions.
    image_paths = []
    for image in bpy.data.images:
        if image.source != "FILE" or not image.has_data:
            continue
        try:
            destination = os.path.join(out, "textures")
            os.makedirs(destination, exist_ok=True)
            name = os.path.basename(bpy.path.abspath(image.filepath)) or image.name
            # Different datablocks may use the same filename; never overwrite them.
            target = os.path.join(destination, name)
            count = 1
            while os.path.exists(target):
                stem, ext = os.path.splitext(name)
                target = os.path.join(destination, "%s_%d%s" % (stem, count, ext)); count += 1
            if image.packed_file:
                with open(target, "wb") as file: file.write(bytes(image.packed_file.data))
            else:
                shutil.copyfile(bpy.path.abspath(image.filepath), target)
            image.filepath = target
            if not image.packed_file: image.pack()
            image_paths.append((image, target))
        except Exception as e:
            print("Falha ao preservar textura", image.name, e)
    exports = [
        ("model.blend", lambda f: bpy.ops.wm.save_as_mainfile(filepath=f, copy=(mode != "2d"), relative_remap=(mode != "2d"))),
        ("model.glb", lambda f: bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", export_animations=True)),
        ("model.fbx", lambda f: bpy.ops.export_scene.fbx(filepath=f, bake_anim=True, path_mode="COPY", embed_textures=True)),
        ("model.obj", lambda f: export_obj(f, image_paths)),
    ]
    if mode == "2d":
        exports = exports[:1]
    for name, fn in exports:
        try:
            fn(os.path.join(out, name)); result["files"].append(name)
        except Exception as e:
            print("Falha ao exportar", name, e)
    for root, dirs, files in os.walk(out):
        for name in sorted(files):
            relative = os.path.relpath(os.path.join(root, name), out).replace(os.sep, "/")
            if relative not in result["files"] and (relative == "model.mtl" or relative.startswith(("textures/", "media/"))):
                result["files"].append(relative)
    if mode == "2d" and result["ok"]:
        result["files"].append(video.render(sc, out))
except Exception:
    result["ok"] = False
    result["error"] = (result["error"] or "") + traceback.format_exc()

json.dump(result, open(os.path.join(job_dir, "result.json"), "w"))
