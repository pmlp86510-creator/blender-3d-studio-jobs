import bpy
import bmesh
from mathutils import Vector
import math

# Limpa a cena
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

# === Técnica 1: Helicoidal / Spiral procedural com bmesh ===

def create_spiral_tower():
    bm = bmesh.new()
    
    height = 8.0
    turns = 4.5
    radius_start = 1.8
    radius_end = 0.6
    steps = 120
    thickness = 0.18
    
    verts_outer = []
    verts_inner = []
    
    for i in range(steps + 1):
        t = i / steps
        angle = t * turns * 2 * math.pi
        r = radius_start + (radius_end - radius_start) * t
        z = t * height
        
        # Outer and inner for thickness
        x_o = math.cos(angle) * r
        y_o = math.sin(angle) * r
        x_i = math.cos(angle) * (r - thickness)
        y_i = math.sin(angle) * (r - thickness)
        
        verts_outer.append(bm.verts.new((x_o, y_o, z)))
        verts_inner.append(bm.verts.new((x_i, y_i, z)))
    
    bm.verts.ensure_lookup_table()
    
    # Create faces
    for i in range(steps):
        v1 = verts_outer[i]
        v2 = verts_outer[i+1]
        v3 = verts_inner[i+1]
        v4 = verts_inner[i]
        bm.faces.new([v1, v2, v3, v4])
    
    # Bottom and top caps roughly
    # (simple, no full caps for cleanliness)
    
    mesh = bpy.data.meshes.new("SpiralTower")
    bm.to_mesh(mesh)
    bm.free()
    
    obj = bpy.data.objects.new("SpiralTower", mesh)
    bpy.context.collection.objects.link(obj)
    
    # Smooth
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth()
    
    # Material
    mat = bpy.data.materials.new(name="SpiralMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.15, 0.45, 0.85, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.7
    bsdf.inputs["Roughness"].default_value = 0.25
    obj.data.materials.append(mat)
    
    return obj

create_spiral_tower()

# Adiciona um pouco de iluminação básica (opcional)
bpy.ops.object.light_add(type='SUN', location=(5, 5, 10))
print("Spiral Tower procedural criado!")
