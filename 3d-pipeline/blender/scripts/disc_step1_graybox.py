import os
import math
import bpy
import bmesh
from mathutils import Vector

# =========================================================
# MODEL 4 — STEP 1: MEMORY DISC (JOJO PART 6 — GRAYBOX)
# Iconic Whitesnake / Made in Heaven optical Stand Memory DISC.
# Neutral matte gray (#808080), flat shading, zero bevels.
# Centered at (0,0,0), front face toward -Y.
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SCENE_OUT = os.path.join(PIPELINE_DIR, "blender", "scenes", "disc_step1_graybox.blend")
RENDER_DIR = os.path.join(PIPELINE_DIR, "renders", "step1-graybox")
os.makedirs(os.path.dirname(SCENE_OUT), exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

gray_mat = bpy.data.materials.new(name="MAT_Graybox")
gray_mat.use_nodes = True
bsdf = gray_mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.215, 0.215, 0.215, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Metallic"].default_value = 0.0

root = bpy.data.objects.new("MemoryDisc_Root", None)
scene.collection.objects.link(root)
parts = []


def attach(obj, name):
    obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(gray_mat)
    for p in obj.data.polygons:
        p.use_smooth = False
    obj.parent = root
    parts.append(obj)
    return obj


def make_flat_ring(name, r_in, r_out, depth_y, segments=32, location=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()
    hy = depth_y * 0.5
    fi, fo, bi, bo = [], [], [], []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        ca, sa = math.cos(ang), math.sin(ang)
        fi.append(bm.verts.new((r_in * ca, -hy, r_in * sa)))
        fo.append(bm.verts.new((r_out * ca, -hy, r_out * sa)))
        bi.append(bm.verts.new((r_in * ca, hy, r_in * sa)))
        bo.append(bm.verts.new((r_out * ca, hy, r_out * sa)))
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new([fi[i], fo[i], fo[j], fi[j]])
        bm.faces.new([bo[i], bi[i], bi[j], bo[j]])
        bm.faces.new([fo[i], bo[i], bo[j], fo[j]])
        bm.faces.new([bi[i], fi[i], fi[j], bi[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = location
    return attach(obj, name)


# 1. Outer Metallic Rim Bezel (R: 0.90 .. 1.00)
make_flat_ring("Disc_Outer_Rim", r_in=0.90, r_out=1.00, depth_y=0.075, segments=32)

# 2. Main Optical Data Platter (R: 0.34 .. 0.90, slightly thinner)
make_flat_ring("Disc_Data_Platter", r_in=0.34, r_out=0.90, depth_y=0.042, segments=32)

# 3. Inner Clamping Hub Ring (R: 0.16 .. 0.34)
make_flat_ring("Disc_Inner_Hub", r_in=0.16, r_out=0.34, depth_y=0.064, segments=24)

# 4. Iconic "DISC" Header Plaque & 4 Cardinal Segment Tabs on Rim
for idx, deg in enumerate([0, 90, 180, 270]):
    ang = math.radians(deg)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.95 * math.sin(ang), 0.0, 0.95 * math.cos(ang)), rotation=(0.0, -ang, 0.0))
    tab = bpy.context.active_object
    tab.scale = (0.16 if deg in (0, 180) else 0.10, 0.092, 0.09)
    bpy.ops.object.transform_apply(scale=True)
    attach(tab, f"Disc_Rim_Clamp_{idx+1}")

# 5. Signature JoJo "STAND / MEMORY" Center Ring Relief Blocks (4 curved radial dividers)
for idx, deg in enumerate([45, 135, 225, 315]):
    ang = math.radians(deg)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.62 * math.sin(ang), 0.0, 0.62 * math.cos(ang)), rotation=(0.0, -ang, 0.0))
    bar = bpy.context.active_object
    bar.scale = (0.045, 0.056, 0.52)
    bpy.ops.object.transform_apply(scale=True)
    attach(bar, f"Disc_Track_Divider_{idx+1}")

# Audit
bpy.context.view_layer.update()
total_verts = sum(len(o.data.vertices) for o in parts)
total_polys = sum(len(o.data.polygons) for o in parts)
print("=== GRAYBOX AUDIT: MEMORY DISC STEP 1 ===")
print(f"Parts count : {len(parts)}")
print(f"Total verts : {total_verts}")
print(f"Total polys : {total_polys}")

world = bpy.data.worlds.new("Graybox_World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value = (0.045, 0.048, 0.062, 1.0)
    bg.inputs["Strength"].default_value = 1.0


def add_area_light(name, location, target, energy, size, color=(1, 1, 1)):
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.energy = energy
    ldata.size = size
    ldata.color = color
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    scene.collection.objects.link(lobj)
    lobj.location = location
    direction = Vector(target) - Vector(location)
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lobj


add_area_light("Key_Light", (3.0, -3.5, 2.4), (0, 0, 0), 260.0, 2.4, (1.0, 0.99, 0.97))
add_area_light("Fill_Light", (-3.2, -2.4, 0.5), (0, 0, 0), 110.0, 3.2, (0.90, 0.94, 1.0))
add_area_light("Rim_Light", (-1.5, 3.5, 1.8), (0, 0, 0), 220.0, 2.2, (0.95, 0.97, 1.0))

cam_data = bpy.data.cameras.new("QA_Camera")
cam_obj = bpy.data.objects.new("QA_Camera", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 24
scene.cycles.use_denoising = False
scene.render.resolution_x = 768
scene.render.resolution_y = 768
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"

bpy.ops.wm.save_as_mainfile(filepath=SCENE_OUT)
print(f"Saved blend : {SCENE_OUT}")


def render_view(filename, location, target, ortho=True, ortho_scale=2.35, lens=50.0):
    cam_data.type = "ORTHO" if ortho else "PERSP"
    cam_data.ortho_scale = ortho_scale
    cam_data.lens = lens
    cam_obj.location = location
    direction = Vector(target) - Vector(location)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    out_path = os.path.join(RENDER_DIR, filename)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"Rendered    : {out_path}")


render_view("disc_01_front.png", (0.0, -4.5, 0.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=2.35)
render_view("disc_02_side.png", (4.5, 0.0, 0.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=2.35)
render_view("disc_03_three_quarter.png", (2.2, -3.1, 1.35), (0.0, 0.0, 0.0), ortho=False, lens=50.0)
render_view("disc_04_top.png", (0.0, -0.01, 4.5), (0.0, 0.0, 0.0), ortho=True, ortho_scale=2.35)
print("=== DONE DISC STEP 1 GRAYBOX ===")
