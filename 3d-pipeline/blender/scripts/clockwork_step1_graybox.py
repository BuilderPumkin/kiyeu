import os
import math
import bpy
import bmesh
from mathutils import Vector

# =========================================================
# MODEL 2 — STEP 1: TIME-STOP ASTROLABE / CLOCKWORK (GRAYBOX)
# Neutral matte gray (#808080), zero bevels, zero sculpting.
# Coordinate system: Front faces -Y, centered exactly at (0,0,0).
# Hierarchical rings & offset gears designed for independent
# 3D rotation & "Time-Stop Fracture" in Three.js.
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SCENE_OUT = os.path.join(PIPELINE_DIR, "blender", "scenes", "clockwork_step1_graybox.blend")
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

root = bpy.data.objects.new("Clockwork_Root", None)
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


def make_flat_ring(name, r_inner, r_outer, depth_y, segments=24, location=(0, 0, 0), rotation=(0, 0, 0)):
    """Simple hollow flat-sided cylinder ring in XZ plane (thickness along Y)."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()
    hy = depth_y * 0.5
    f_in, f_out, b_in, b_out = [], [], [], []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        ca, sa = math.cos(ang), math.sin(ang)
        f_in.append(bm.verts.new((r_inner * ca, -hy, r_inner * sa)))
        f_out.append(bm.verts.new((r_outer * ca, -hy, r_outer * sa)))
        b_in.append(bm.verts.new((r_inner * ca, hy, r_inner * sa)))
        b_out.append(bm.verts.new((r_outer * ca, hy, r_outer * sa)))
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new([f_in[i], f_out[i], f_out[j], f_in[j]])
        bm.faces.new([b_out[i], b_in[i], b_in[j], b_out[j]])
        bm.faces.new([f_out[i], b_out[i], b_out[j], f_out[j]])
        bm.faces.new([b_in[i], f_in[i], f_in[j], b_in[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = location
    obj.rotation_euler = rotation
    return attach(obj, name)


def make_box(name, size_xyz, location=(0, 0, 0), rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.scale = size_xyz
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return attach(obj, name)


def make_gear_block(name, r_pitch, depth_y, num_teeth, location, tooth_depth=0.055):
    """Graybox gear disc with blocky primitive teeth around XZ perimeter."""
    gear = make_flat_ring(
        name,
        r_inner=r_pitch * 0.36,
        r_outer=r_pitch,
        depth_y=depth_y,
        segments=max(12, num_teeth),
        location=location,
    )
    # Add primitive block teeth merged into same mesh for clean single gear blockout
    bm = bmesh.new()
    bm.from_mesh(gear.data)
    tw = (2.0 * math.pi * r_pitch / num_teeth) * 0.42
    hy = depth_y * 0.48
    for i in range(num_teeth):
        ang = 2.0 * math.pi * i / num_teeth
        ca, sa = math.cos(ang), math.sin(ang)
        tx, tz = -sa, ca
        r0 = r_pitch - 0.008
        r1 = r_pitch + tooth_depth
        pts_f = [
            (r0 * ca - tw * tx, -hy, r0 * sa - tw * tz),
            (r0 * ca + tw * tx, -hy, r0 * sa + tw * tz),
            (r1 * ca + tw * 0.72 * tx, -hy, r1 * sa + tw * 0.72 * tz),
            (r1 * ca - tw * 0.72 * tx, -hy, r1 * sa - tw * 0.72 * tz),
        ]
        pts_b = [(x, hy, z) for (x, _, z) in pts_f]
        vf = [bm.verts.new(p) for p in pts_f]
        vb = [bm.verts.new(p) for p in pts_b]
        bm.faces.new(vf)
        bm.faces.new(list(reversed(vb)))
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([vf[k], vb[k], vb[kn], vf[kn]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(gear.data)
    bm.free()
    return gear


# =========================================================
# 1. OUTER CELESTIAL ARMILLARY RING (R: 1.02 .. 1.16)
# =========================================================
make_flat_ring("Ring_Outer_Celestial", r_inner=1.02, r_outer=1.16, depth_y=0.10, segments=24)

# 4 Cardinal Anchor Blocks at 12, 3, 6, 9 o'clock
for idx, deg in enumerate([0, 90, 180, 270]):
    ang = math.radians(deg)
    r_mid = 1.09
    make_box(
        f"Cardinal_Anchor_{idx+1}",
        size_xyz=(0.12, 0.145, 0.18),
        location=(r_mid * math.sin(ang), 0.0, r_mid * math.cos(ang)),
        rotation=(0.0, -ang, 0.0),
    )

# =========================================================
# 2. MIDDLE CHAPTER DIAL RING (R: 0.76 .. 0.88) + 12 HOUR TICKS
# Parented to Ring_Middle_Chapter so ticks NEVER detach or bury when tilted!
# =========================================================
mid_ring = make_flat_ring(
    "Ring_Middle_Chapter",
    r_inner=0.76,
    r_outer=0.88,
    depth_y=0.075,
    segments=24,
    rotation=(math.radians(6.0), math.radians(-8.0), 0.0),
)

for h in range(12):
    ang = math.radians(h * 30.0)
    r_tick = 0.82
    w_t = 0.044 if h % 3 == 0 else 0.026
    h_t = 0.088 if h % 3 == 0 else 0.064
    tick = make_box(
        f"Hour_Tick_{h+1}",
        size_xyz=(w_t, 0.098, h_t),
        location=(r_tick * math.sin(ang), 0.0, r_tick * math.cos(ang)),
        rotation=(0.0, -ang, 0.0),
    )
    tick.parent = mid_ring

# =========================================================
# 3. INNER TILTED GIMBAL RING (R: 0.56 .. 0.64) — Clear of gears & hands
# =========================================================
make_flat_ring(
    "Ring_Inner_Gimbal",
    r_inner=0.56,
    r_outer=0.64,
    depth_y=0.055,
    segments=20,
    rotation=(math.radians(22.0), math.radians(18.0), 0.0),
)

# =========================================================
# 4. 3 INTERLOCKING OFFSET CLOCKWORK GEARS (Placed behind gimbal swing, zero collision!)
# =========================================================
make_gear_block("Gear_Center_Main", r_pitch=0.28, depth_y=0.050, num_teeth=12, location=(0.0, 0.14, 0.0), tooth_depth=0.045)
make_gear_block("Gear_Upper_Right", r_pitch=0.19, depth_y=0.045, num_teeth=10, location=(0.31, 0.22, 0.29), tooth_depth=0.038)
make_gear_block("Gear_Lower_Left", r_pitch=0.21, depth_y=0.045, num_teeth=10, location=(-0.33, 0.26, -0.28), tooth_depth=0.040)

# =========================================================
# 5. CLOCK HANDS (10:10 Watchmaker Hero Pose on Front -Y, cleanly mounted on hub)
# =========================================================
bpy.ops.mesh.primitive_cylinder_add(
    vertices=12, radius=0.062, depth=0.34, location=(0.0, -0.02, 0.0), rotation=(math.pi / 2.0, 0.0, 0.0)
)
attach(bpy.context.active_object, "Center_Hub_Axis")

# Hour Hand (~10 o'clock, centered through hub with counterweight tail)
make_box(
    "Clock_Hand_Hour",
    size_xyz=(0.052, 0.026, 0.52),
    location=(-0.15, -0.155, 0.088),
    rotation=(0.0, math.radians(-60.0), 0.0),
)

# Minute Hand (~2 o'clock, centered through hub with counterweight tail)
make_box(
    "Clock_Hand_Minute",
    size_xyz=(0.038, 0.024, 0.78),
    location=(0.24, -0.190, 0.140),
    rotation=(0.0, math.radians(60.0), 0.0),
)

# =========================================================
# 6. CENTRAL CHRONOS CORE CRYSTAL (Octahedron Blockout)
# =========================================================
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.145, location=(0.0, 0.0, 0.0))
core = bpy.context.active_object
core.scale = (0.85, 0.85, 1.25)
bpy.ops.object.transform_apply(scale=True)
attach(core, "Chronos_Core_Crystal")

# =========================================================
# 7. AUDIT & BOUNDING BOX CENTER CHECK
# =========================================================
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
print("=== GRAYBOX AUDIT: CLOCKWORK ASTROLABE STEP 1 ===")
print(f"Parts count : {len(parts)}")
print(f"Total verts : {total_verts}")
print(f"Total polys : {total_polys}")
print(f"Dimensions  : W={dims.x:.3f} x D={dims.y:.3f} x H={dims.z:.3f}")
print(f"Center      : ({center.x:.3f}, {center.y:.3f}, {center.z:.3f})")

# =========================================================
# 8. STUDIO LIGHTING & 4 GRAYBOX QA RENDERS
# =========================================================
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


add_area_light("Key_Light", (3.2, -3.8, 2.6), (0, 0, 0), 280.0, 2.4, (1.0, 0.99, 0.97))
add_area_light("Fill_Light", (-3.5, -2.5, 0.6), (0, 0, 0), 110.0, 3.2, (0.90, 0.94, 1.0))
add_area_light("Rim_Light", (-1.6, 3.8, 2.0), (0, 0, 0), 230.0, 2.2, (0.95, 0.97, 1.0))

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


render_view("clockwork_01_front.png", (0.0, -5.0, 0.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=2.75)
render_view("clockwork_02_side.png", (5.0, 0.0, 0.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=2.75)
render_view("clockwork_03_three_quarter.png", (2.6, -3.5, 1.45), (0.0, 0.0, 0.0), ortho=False, lens=50.0)
render_view("clockwork_04_top.png", (0.0, -0.01, 5.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=2.75)
print("=== DONE CLOCKWORK STEP 1 GRAYBOX ===")
