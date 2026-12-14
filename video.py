"""MP4 delivery for the Python-only 2D workspace (Blender 4.2)."""
import os
import shutil
import bpy


def preserve_media(out):
    # Keep VSE resources portable when downloading or resuming the BLEND.
    directory = os.path.join(out, "media")
    copied = {}

    def copy(path):
        source = bpy.path.abspath(path)
        if source in copied:
            return copied[source]
        os.makedirs(directory, exist_ok=True)
        name = os.path.basename(source)
        target = os.path.join(directory, name)
        counter = 1
        while os.path.exists(target) and os.path.abspath(target) != source:
            stem, ext = os.path.splitext(name)
            target = os.path.join(directory, "%s_%d%s" % (stem, counter, ext))
            counter += 1
        if os.path.abspath(target) != source:
            shutil.copyfile(source, target)
        copied[source] = target
        return target

    for scene in bpy.data.scenes:
        if not scene.sequence_editor:
            continue
        for strip in scene.sequence_editor.sequences_all:
            if strip.type == "IMAGE":
                for element in strip.elements:
                    target = copy(os.path.join(bpy.path.abspath(strip.directory), element.filename))
                    element.filename = os.path.basename(target)
                strip.directory = "//media/"
            elif strip.type == "SOUND" and strip.sound:
                target = copy(strip.sound.filepath)
                strip.sound.filepath = target
                strip.sound.pack()
                strip.sound.filepath = "//media/" + os.path.basename(target)


def configure(scene, out):
    # Preserve script-defined resolution, frame range and FPS.
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.audio_codec = "AAC"
    scene.render.ffmpeg.audio_mixrate = 48000
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.filepath = os.path.join(out, "animation.mp4")
    scene.render.use_file_extension = True
    scene.render.use_sequencer = True
    if scene.render.engine == "CYCLES":
        scene.cycles.device = "CPU"


def render(scene, out):
    configure(scene, out)
    bpy.ops.render.render(animation=True, scene=scene.name)
    path = os.path.join(out, "animation.mp4")
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        raise RuntimeError("O Blender não gerou o MP4. Verifique câmera, quadros e sequenciador no script.")
    return "animation.mp4"