import os
import math
import bpy
import bmesh
from mathutils import Vector

# =========================================================
# MODEL 4 — STEP 3 (REVISED): 90s CD-STYLE STAND MEMORY DISC
# Ultra-sleek, flat, glossy 1990s CD proportions (diameter 2.0,
# thickness ~0.022), smooth polycarbonate outer bevel, flat printable
# top face (-Y), mirror data bottom face (+Y), classic clear inner
# clamping ring with tiny stacking ridge & open spindle hole.
# Zero bulky clamps/rivets/plaques. Neutral clay gray (#8C8C8C).
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SCENE_OUT = os.path.join(PIPELINE_DIR, "blender", "scenes", "disc_step3_refine.blend")
RENDER_DIR = os.path.join(PIPELINE_DIR, "renders", "step3-refine")
os.makedirs(os.path.dirname(SCENE_OUT), exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

clay_mat = bpy.data.materials.new(name="MAT_ClayCD")
clay_mat.use_nodes = True
bsdf = clay_mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.26, 0.26, 0.268, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22  # Sleek glossy CD feel even in clay QA
    bsdf.inputs["Metallic"].default_value = 0.0

root = bpy.data.objects.new("MemoryDisc_Root", None)
scene.collection.objects.link(root)
parts = []


def attach(obj, name, smooth=True):
    obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(clay_mat)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    obj.parent = root
    parts.append(obj)
    return obj


def make_profile_ring(name, profile_ry, segments=96, smooth=True):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()
    m = len(profile_ry)
    rings = []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        ca, sa = math.cos(ang), math.sin(ang)
        ring = [bm.verts.new((r * ca, y, r * sa)) for (r, y) in profile_ry]
        rings.append(ring)
    for i in range(segments):
        inext = (i + 1) % segments
        for k in range(m):
            kn = (k + 1) % m
            bm.faces.new([rings[i][k], rings[inext][k], rings[inext][kn], rings[i][kn]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return attach(obj, name, smooth=smooth)


# 1. Main Flat 90s CD Platter (R: 0.315 .. 1.00, ultra-thin 0.022 with crisp micro-chamfer edge)
# Flat planar shading on faces + smooth circular rim so zero shading wave across flat CD face!
cd_platter_prof = [
    (0.315, -0.011),
    (0.992, -0.011),
    (1.000, -0.006),
    (1.000, 0.006),
    (0.992, 0.011),
    (0.315, 0.011),
]
make_profile_ring("CD_Platter_Main", cd_platter_prof, segments=96, smooth=False)

# 2. Classic 90s Clear Polycarbonate Inner Clamping Ring (R: 0.145 .. 0.315)
# Slightly recessed mirror band + classic micro-ridge stacking ring at R=0.23
cd_hub_prof = [
    (0.145, -0.007),
    (0.152, -0.010),
    (0.220, -0.010),
    (0.226, -0.0135),  # Classic 90s CD stacking ring ridge
    (0.234, -0.0135),
    (0.240, -0.010),
    (0.315, -0.010),
    (0.315, 0.010),
    (0.240, 0.010),
    (0.234, 0.0135),
    (0.226, 0.0135),
    (0.220, 0.010),
    (0.152, 0.010),
    (0.145, 0.007),
]
make_profile_ring("CD_Center_Polycarbonate", cd_hub_prof, segments=80, smooth=True)

# 3. Ultra-subtle flush silkscreen ring hairline (just 0.0012 proud for crisp printed boundary)
for r_hair, lbl in [(0.340, "InnerEdge"), (0.965, "OuterEdge")]:
    bpy.ops.mesh.primitive_torus_add(
        major_radius=r_hair, minor_radius=0.0016, major_segments=96, minor_segments=8, location=(0, -0.0112, 0), rotation=(math.pi / 2, 0, 0)
    )
    attach(bpy.context.active_object, f"CD_PrintBorder_{lbl}", smooth=True)

# Audit
bpy.context.view_layer.update()
total_verts = sum(len(o.data.vertices) for o in parts)
total_polys = sum(len(o.data.polygons) for o in parts)
print("=== REFINE AUDIT: 90s CD MEMORY DISC STEP 3 ===")
print(f"Parts count : {len(parts)}")
print(f"Total verts : {total_verts}")
print(f"Total polys : {total_polys}")

world = bpy.data.worlds.new("Refine_World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value = (0.038, 0.040, 0.054, 1.0)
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


add_area_light("Key_Light", (3.0, -3.5, 2.4), (0, 0, 0), 300.0, 2.4, (1.0, 0.99, 0.96))
add_area_light("Fill_Light", (-3.2, -2.4, 0.5), (0, 0, 0), 125.0, 3.2, (0.88, 0.93, 1.0))
add_area_light("Rim_Light", (-1.5, 3.5, 1.8), (0, 0, 0), 260.0, 2.2, (0.96, 0.98, 1.0))

cam_data = bpy.data.cameras.new("QA_Camera")
cam_obj = bpy.data.objects.new("QA_Camera", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 32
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
render_view("disc_04_center_text_closeup.png", (0.35, -1.75, 0.25), (0.0, 0.0, 0.0), ortho=False, lens=65.0)
print("=== DONE 90s CD DISC STEP 3 REFINE ===")
