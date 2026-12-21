import os
import math
import bpy
import bmesh
from mathutils import Vector

# =========================================================
# STEP 1: STAND ARROW (REQUIEM) — PURE GRAYBOX / BLOCKOUT
# Neutral matte gray (#808080), zero bevels, zero sculpting.
# Coordinate system: +Z up, -Y front camera side, origin (0,0,0).
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SCENE_OUT = os.path.join(PIPELINE_DIR, "blender", "scenes", "stand_arrow_step1_graybox.blend")
RENDER_DIR = os.path.join(PIPELINE_DIR, "renders", "step1-graybox")
os.makedirs(os.path.dirname(SCENE_OUT), exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

# 1. Clean scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# 2. Neutral graybox material (#808080)
gray_mat = bpy.data.materials.new(name="MAT_Graybox")
gray_mat.use_nodes = True
bsdf = gray_mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.215, 0.215, 0.215, 1.0)  # ~sRGB #808080
    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Metallic"].default_value = 0.0

# Create Root Empty at (0,0,0)
root = bpy.data.objects.new("StandArrow_Root", None)
scene.collection.objects.link(root)
root.location = (0.0, 0.0, 0.0)

parts = []


def attach_part(obj, name):
    obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(gray_mat)
    # Keep flat shading for crisp graybox blockout readability
    for poly in obj.data.polygons:
        poly.use_smooth = False
    obj.parent = root
    parts.append(obj)
    return obj


def make_box(name, size_xyz, location):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.scale = size_xyz
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return attach_part(obj, name)


def make_cyl(name, radius, depth, location, vertices=16, rotation=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=depth, location=location, rotation=rotation
    )
    obj = bpy.context.active_object
    return attach_part(obj, name)


def make_cone(name, r1, r2, depth, location, vertices=16, rotation=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices, radius1=r1, radius2=r2, depth=depth, location=location, rotation=rotation
    )
    obj = bpy.context.active_object
    return attach_part(obj, name)


def make_wedge_blade(name, points_xz, half_thickness_y):
    """Simple extruded flat-sided graybox prism in XZ plane."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()
    front = [bm.verts.new((x, -half_thickness_y, z)) for (x, z) in points_xz]
    back = [bm.verts.new((x, half_thickness_y, z)) for (x, z) in points_xz]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(points_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([front[i], back[i], back[j], front[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return attach_part(obj, name)


# 3. Build Stand Arrow Graybox Parts (total height ~2.36 units, Z: -1.10 to +1.26)

# 3a. Main Shaft
make_cyl("Shaft_Main", radius=0.042, depth=1.50, location=(0.0, 0.0, -0.25), vertices=12)

# 3b. Structural Collars / Socket (matched 12-sided geometry, zero z-fighting)
make_cyl("Collar_Lower", radius=0.058, depth=0.075, location=(0.0, 0.0, -0.58), vertices=12)
make_cyl("Collar_Mid", radius=0.056, depth=0.07, location=(0.0, 0.0, -0.02), vertices=12)
make_cyl("Socket_Base", radius=0.088, depth=0.11, location=(0.0, 0.0, 0.435), vertices=12)
make_cone("Socket_Flare", r1=0.088, r2=0.128, depth=0.11, location=(0.0, 0.0, 0.545), vertices=12)

# 3c. Arrowhead Plate & Classic Wide Requiem Barbs (sleeker, slightly taller silhouette)
head_profile = [
    (0.0, 1.32),     # Tip
    (0.17, 0.90),    # Upper right shoulder
    (0.34, 0.48),    # Right barb tip
    (0.145, 0.57),   # Right inner notch
    (0.0, 0.49),     # Base center
    (-0.145, 0.57),  # Left inner notch
    (-0.34, 0.48),   # Left barb tip
    (-0.17, 0.90),   # Upper left shoulder
]
make_wedge_blade("Head_Blade_Block", head_profile, half_thickness_y=0.036)

# Tapered central spine block (diamond/wedge profile reaching tip cleanly)
spine_profile = [
    (0.0, 1.29),
    (0.068, 0.94),
    (0.078, 0.54),
    (-0.078, 0.54),
    (-0.068, 0.94),
]
make_wedge_blade("Head_Spine_Block", spine_profile, half_thickness_y=0.056)

# 3d. Medallion & Scarab Beetle Blockout (Requiem signature feature)
make_cyl(
    "Medallion_Core",
    radius=0.132,
    depth=0.128,
    location=(0.0, 0.0, 0.74),
    vertices=12,
    rotation=(math.pi / 2.0, 0.0, 0.0),
)
# Tapered beetle body + horn blockout on front (-Y)
make_cone(
    "Beetle_Body_Front",
    r1=0.072,
    r2=0.056,
    depth=0.165,
    location=(0.0, -0.078, 0.74),
    vertices=8,
)
make_cone(
    "Beetle_Horn_Front",
    r1=0.028,
    r2=0.010,
    depth=0.11,
    location=(0.0, -0.088, 0.875),
    vertices=6,
)
# Balanced backing boss on +Y
make_cone(
    "Beetle_Mount_Back",
    r1=0.064,
    r2=0.046,
    depth=0.12,
    location=(0.0, 0.068, 0.74),
    vertices=8,
)

# 3e. Pommel / Bottom End Cap
make_cone("Pommel_Cap", r1=0.014, r2=0.062, depth=0.13, location=(0.0, 0.0, -1.045), vertices=12)

# 3f. Fletching / Tail Fins (3 symmetric primitive wedges around Z)
for idx, deg in enumerate([0, 120, 240]):
    ang = math.radians(deg)
    fin_profile = [
        (0.036, -0.58),
        (0.195, -0.78),
        (0.160, -0.99),
        (0.036, -0.94),
    ]
    fin = make_wedge_blade(f"Fletching_Fin_{idx+1}", fin_profile, half_thickness_y=0.014)
    fin.rotation_euler = (0.0, 0.0, ang)

# 3g. Center the root so bounding-box center sits precisely at (0, 0, 0)
bpy.context.view_layer.update()
z_min_pre = min((obj.matrix_world @ Vector(c)).z for obj in parts for c in obj.bound_box)
z_max_pre = max((obj.matrix_world @ Vector(c)).z for obj in parts for c in obj.bound_box)
z_shift = -0.5 * (z_min_pre + z_max_pre)
for obj in parts:
    obj.location.z += z_shift

# 4. Quantitative Geometry Audit
bpy.context.view_layer.update()
total_verts = 0
total_polys = 0
min_c = Vector((1e9, 1e9, 1e9))
max_c = Vector((-1e9, -1e9, -1e9))
for obj in parts:
    total_verts += len(obj.data.vertices)
    total_polys += len(obj.data.polygons)
    for corner in obj.bound_box:
        wc = obj.matrix_world @ Vector(corner)
        min_c.x = min(min_c.x, wc.x)
        min_c.y = min(min_c.y, wc.y)
        min_c.z = min(min_c.z, wc.z)
        max_c.x = max(max_c.x, wc.x)
        max_c.y = max(max_c.y, wc.y)
        max_c.z = max(max_c.z, wc.z)

dims = max_c - min_c
center = (min_c + max_c) * 0.5
print("=== GRAYBOX AUDIT: STAND ARROW STEP 1 ===")
print(f"Parts count : {len(parts)}")
print(f"Total verts : {total_verts}")
print(f"Total polys : {total_polys}")
print(f"Bounds min  : ({min_c.x:.3f}, {min_c.y:.3f}, {min_c.z:.3f})")
print(f"Bounds max  : ({max_c.x:.3f}, {max_c.y:.3f}, {max_c.z:.3f})")
print(f"Dimensions  : W={dims.x:.3f} x D={dims.y:.3f} x H={dims.z:.3f}")
print(f"Center      : ({center.x:.3f}, {center.y:.3f}, {center.z:.3f})")

# 5. Neutral Studio Lighting & World for Graybox QA
world = bpy.data.worlds.new("Graybox_World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value = (0.045, 0.048, 0.062, 1.0)
    bg.inputs["Strength"].default_value = 1.0

# 3-Point Neutral White Lighting (Key : Fill ~ 2.5:1)
def add_area_light(name, location, target, energy, size, color=(1.0, 1.0, 1.0)):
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

target_pt = (0.0, 0.0, 0.0)
add_area_light("Key_Light", (3.2, -3.5, 2.8), target_pt, energy=260.0, size=2.4, color=(1.0, 0.99, 0.97))
add_area_light("Fill_Light", (-3.5, -2.5, 0.8), target_pt, energy=95.0, size=3.2, color=(0.90, 0.94, 1.0))
add_area_light("Rim_Light", (-1.8, 3.8, 2.2), target_pt, energy=210.0, size=2.2, color=(0.95, 0.97, 1.0))

# Reference floor shadow-catcher plane? Skip floor so all 4 views are crisp silhouette checks.

# 6. Camera Setup & Render Engine
cam_data = bpy.data.cameras.new("QA_Camera")
cam_obj = bpy.data.objects.new("QA_Camera", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

# Use Cycles CPU fast preview (guaranteed identical shading across all Blender 5.x headless setups)
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 24
scene.cycles.use_denoising = False
scene.render.resolution_x = 768
scene.render.resolution_y = 768
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"

# Save .blend file first
bpy.ops.wm.save_as_mainfile(filepath=SCENE_OUT)
print(f"Saved blend : {SCENE_OUT}")

def render_view(filename, location, target, ortho=True, ortho_scale=2.75, lens=50.0):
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

render_view("01_front.png", (0.0, -5.0, 0.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=2.75)
render_view("02_side.png", (5.0, 0.0, 0.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=2.75)
render_view("03_three_quarter.png", (2.6, -3.4, 1.25), (0.0, 0.0, 0.05), ortho=False, lens=52.0)
render_view("04_top_head_closeup.png", (0.95, -1.65, 1.05), (0.0, 0.0, 0.68), ortho=False, lens=65.0)
print("=== DONE STEP 1 GRAYBOX ===")
