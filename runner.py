# Executado DENTRO do Blender: blender -b -P runner.py -- <job_dir> <script> <model_or_empty>
import bpy, sys, os, json, traceback
argv = sys.argv[sys.argv.index("--") + 1:]
job_dir, script_path, model_path = argv[0], argv[1], (argv[2] if len(argv) > 2 else "")
out = os.path.join(job_dir, "out")
os.makedirs(out, exist_ok=True)
result = {"ok": True, "error": None, "objects": [], "frames": [1, 1], "files": []}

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

try:
    if model_path:
        import_model(model_path)
    if script_path and os.path.getsize(script_path) > 0:
        code = open(script_path, encoding="utf-8").read()
        exec(compile(code, "seu_script.py", "exec"), {"__name__": "__main__", "bpy": bpy})
except Exception:
    result["ok"] = False
    result["error"] = traceback.format_exc()

try:
    sc = bpy.context.scene
    result["frames"] = [sc.frame_start, sc.frame_end]
    result["objects"] = [{"name": o.name, "type": o.type} for o in sc.objects]
    exports = [
        ("model.blend", lambda f: bpy.ops.wm.save_as_mainfile(filepath=f, copy=True)),
        ("model.glb", lambda f: bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", export_animations=True)),
        ("model.fbx", lambda f: bpy.ops.export_scene.fbx(filepath=f, bake_anim=True)),
        ("model.obj", lambda f: bpy.ops.wm.obj_export(filepath=f)),
    ]
    for name, fn in exports:
        try:
            fn(os.path.join(out, name)); result["files"].append(name)
        except Exception as e:
            print("Falha ao exportar", name, e)
except Exception:
    result["ok"] = False
    result["error"] = (result["error"] or "") + traceback.format_exc()

json.dump(result, open(os.path.join(job_dir, "result.json"), "w"))
