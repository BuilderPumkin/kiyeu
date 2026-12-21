import os
import math
import bpy
import bmesh
from mathutils import Vector

# =========================================================
# MODEL 2 — STEP 2: TIME-STOP ASTROLABE / CLOCKWORK (SCULPT)
# Stepped celestial outer ring + Gothic cardinal brackets,
# sculpted Roman-dial chapter ring, tilted gimbal gyroscope,
# 3 skeletonized spoked gears, Breguet/JoJo lancet clock hands,
# and faceted central Chronos crystal. Neutral clay gray (#8C8C8C).
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SCENE_OUT = os.path.join(PIPELINE_DIR, "blender", "scenes", "clockwork_step2_sculpt.blend")
RENDER_DIR = os.path.join(PIPELINE_DIR, "renders", "step2-sculpt")
os.makedirs(os.path.dirname(SCENE_OUT), exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

clay_mat = bpy.data.materials.new(name="MAT_ClaySculpt")
clay_mat.use_nodes = True
bsdf = clay_mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.24, 0.24, 0.245, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.54
    bsdf.inputs["Metallic"].default_value = 0.0

root = bpy.data.objects.new("Clockwork_Root", None)
scene.collection.objects.link(root)
parts = []


def attach(obj, name, smooth=False):
    obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(clay_mat)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    obj.parent = root
    parts.append(obj)
    return obj


def make_profile_ring(name, profile_ry, segments=44, location=(0, 0, 0), rotation=(0, 0, 0), smooth=True):
    """Revolve a 2D (radius, y_offset) cross-section around the Y axis (ring in XZ plane)."""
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
    obj.location = location
    obj.rotation_euler = rotation
    return attach(obj, name, smooth=smooth)


def make_extruded_xz(name, pts_xz, half_y, location=(0, 0, 0), rotation=(0, 0, 0), smooth=False):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()
    front = [bm.verts.new((x, -half_y, z)) for (x, z) in pts_xz]
    back = [bm.verts.new((x, half_y, z)) for (x, z) in pts_xz]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([front[i], back[i], back[j], front[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = location
    obj.rotation_euler = rotation
    return attach(obj, name, smooth=smooth)


def make_skeleton_gear(name, r_pitch, depth_y, num_teeth, num_spokes, location, tooth_depth=0.042):
    """Sculpted hollow skeletonized gear: toothed outer rim + inner hub + radial spokes."""
    r_rim_in = r_pitch * 0.72
    r_hub = r_pitch * 0.28
    r_bore = r_pitch * 0.13

    # 1. Outer toothed rim
    gear = make_profile_ring(
        name,
        profile_ry=[
            (r_rim_in, -depth_y * 0.45),
            (r_pitch, -depth_y * 0.45),
            (r_pitch, depth_y * 0.45),
            (r_rim_in, depth_y * 0.45),
        ],
        segments=max(24, num_teeth * 2),
        location=location,
        smooth=False,
    )
    bm = bmesh.new()
    bm.from_mesh(gear.data)
    tw = (2.0 * math.pi * r_pitch / num_teeth) * 0.36
    hy = depth_y * 0.42
    for i in range(num_teeth):
        ang = 2.0 * math.pi * i / num_teeth
        ca, sa = math.cos(ang), math.sin(ang)
        tx, tz = -sa, ca
        r0 = r_pitch - 0.006
        r1 = r_pitch + tooth_depth
        pts_f = [
            (r0 * ca - tw * tx, -hy, r0 * sa - tw * tz),
            (r0 * ca + tw * tx, -hy, r0 * sa + tw * tz),
            (r1 * ca + tw * 0.62 * tx, -hy, r1 * sa + tw * 0.62 * tz),
            (r1 * ca - tw * 0.62 * tx, -hy, r1 * sa - tw * 0.62 * tz),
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

    # 2. Inner hub ring (child of gear so rotates together cleanly)
    hub = make_profile_ring(
        f"{name}_Hub",
        profile_ry=[
            (r_bore, -depth_y * 0.56),
            (r_hub, -depth_y * 0.56),
            (r_hub, depth_y * 0.56),
            (r_bore, depth_y * 0.56),
        ],
        segments=20,
        location=(0, 0, 0),
        smooth=True,
    )
    hub.parent = gear

    # 3. Tapered radial spokes
    for s in range(num_spokes):
        ang = 2.0 * math.pi * s / num_spokes
        w0 = r_pitch * 0.095
        w1 = r_pitch * 0.068
        spoke_pts = [
            (-w0, r_hub * 0.90),
            (w0, r_hub * 0.90),
            (w1, r_rim_in * 1.04),
            (-w1, r_rim_in * 1.04),
        ]
        sp = make_extruded_xz(
            f"{name}_Spoke_{s+1}",
            spoke_pts,
            half_y=depth_y * 0.30,
            location=(0, 0, 0),
            rotation=(0.0, -ang, 0.0),
        )
        sp.parent = gear

    return gear


# =========================================================
# 1. OUTER CELESTIAL ARMILLARY RING (Stepped Bevel Profile)
# =========================================================
outer_prof = [
    (1.01, -0.042),
    (1.04, -0.056),
    (1.13, -0.056),
    (1.16, -0.036),
    (1.16, 0.036),
    (1.13, 0.056),
    (1.04, 0.056),
    (1.01, 0.042),
]
outer_ring = make_profile_ring("Ring_Outer_Celestial", outer_prof, segments=48, smooth=True)

# 4 Sculpted Gothic-Arrow Cardinal Clamps at 12, 3, 6, 9 o'clock
cardinal_pts = [
    (-0.062, -0.095),
    (0.062, -0.095),
    (0.075, -0.025),
    (0.048, 0.085),
    (0.0, 0.135),     # Outward pointed finial
    (-0.048, 0.085),
    (-0.075, -0.025),
]
for idx, deg in enumerate([0, 90, 180, 270]):
    ang = math.radians(deg)
    r_mid = 1.095
    c_obj = make_extruded_xz(
        f"Cardinal_Bracket_{idx+1}",
        cardinal_pts,
        half_y=0.074,
        location=(r_mid * math.sin(ang), 0.0, r_mid * math.cos(ang)),
        rotation=(0.0, -ang, 0.0),
    )
    c_obj.parent = outer_ring

# 4 Subtle Diagonal Astrolabe Fin Brackets at 45°, 135°, 225°, 315°
diag_pts = [
    (-0.028, -0.035),
    (0.028, -0.035),
    (0.040, 0.045),
    (0.0, 0.078),
    (-0.040, 0.045),
]
for idx, deg in enumerate([45, 135, 225, 315]):
    ang = math.radians(deg)
    r_mid = 1.135
    d_obj = make_extruded_xz(
        f"Diag_Fin_{idx+1}",
        diag_pts,
        half_y=0.038,
        location=(r_mid * math.sin(ang), 0.0, r_mid * math.cos(ang)),
        rotation=(0.0, -ang, 0.0),
    )
    d_obj.parent = outer_ring

# =========================================================
# 2. MIDDLE CHAPTER DIAL RING + 12 SCULPTED HOUR MARKERS
# =========================================================
mid_prof = [
    (0.75, -0.032),
    (0.77, -0.042),
    (0.86, -0.042),
    (0.88, -0.028),
    (0.88, 0.028),
    (0.86, 0.042),
    (0.77, 0.042),
    (0.75, 0.032),
]
mid_ring = make_profile_ring(
    "Ring_Middle_Chapter",
    mid_prof,
    segments=44,
    rotation=(math.radians(6.0), math.radians(-8.0), 0.0),
    smooth=True,
)

for h in range(12):
    ang = math.radians(h * 30.0)
    r_tick = 0.815
    if h % 3 == 0:
        # Diamond-crest cardinal hour marker
        t_pts = [(-0.026, -0.046), (0.026, -0.046), (0.018, 0.032), (0.0, 0.056), (-0.018, 0.032)]
    else:
        t_pts = [(-0.013, -0.036), (0.013, -0.036), (0.011, 0.036), (-0.011, 0.036)]
    tick = make_extruded_xz(
        f"Hour_Marker_{h+1}",
        t_pts,
        half_y=0.050,
        location=(r_tick * math.sin(ang), 0.0, r_tick * math.cos(ang)),
        rotation=(0.0, -ang, 0.0),
    )
    tick.parent = mid_ring

# =========================================================
# 3. INNER TILTED GIMBAL RING (Octagonal Sculpted Band + Trunnion Pins)
# =========================================================
gimbal_prof = [
    (0.555, -0.020),
    (0.570, -0.032),
    (0.625, -0.032),
    (0.640, -0.020),
    (0.640, 0.020),
    (0.625, 0.032),
    (0.570, 0.032),
    (0.555, 0.020),
]
gimbal = make_profile_ring(
    "Ring_Inner_Gimbal",
    gimbal_prof,
    segments=40,
    rotation=(math.radians(22.0), math.radians(18.0), 0.0),
    smooth=True,
)

# 2 Gimbal pivot trunnion caps on X poles
for side, slbl in [(-1, "L"), (1, "R")]:
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=14, radius=0.026, depth=0.085, location=(side * 0.64, 0.0, 0.0), rotation=(0.0, math.pi / 2, 0.0)
    )
    pin = attach(bpy.context.active_object, f"Gimbal_Pivot_{slbl}", smooth=True)
    pin.parent = gimbal

# =========================================================
# 4. 3 SCULPTED SKELETONIZED GEARS (Clear Y-depths behind gimbal)
# =========================================================
make_skeleton_gear("Gear_Center_Main", r_pitch=0.28, depth_y=0.048, num_teeth=16, num_spokes=6, location=(0.0, 0.145, 0.0), tooth_depth=0.038)
make_skeleton_gear("Gear_Upper_Right", r_pitch=0.19, depth_y=0.042, num_teeth=12, num_spokes=5, location=(0.31, 0.285, 0.29), tooth_depth=0.032)
make_skeleton_gear("Gear_Lower_Left", r_pitch=0.21, depth_y=0.042, num_teeth=12, num_spokes=5, location=(-0.33, 0.305, -0.28), tooth_depth=0.034)

# =========================================================
# 5. SCULPTED JOJO / BREGUET-STYLE CLOCK HANDS (10:10 Pose)
# =========================================================
bpy.ops.mesh.primitive_cylinder_add(
    vertices=20, radius=0.056, depth=0.36, location=(0.0, -0.02, 0.0), rotation=(math.pi / 2.0, 0.0, 0.0)
)
attach(bpy.context.active_object, "Center_Hub_Axis", smooth=True)

# Hour Hand (Spade-lance pointer with flared counterweight tail)
hour_pts = [
    (-0.020, -0.115),
    (0.020, -0.115),
    (0.015, 0.060),
    (0.042, 0.230),
    (0.022, 0.300),
    (0.0, 0.415),     # Sharp tip
    (-0.022, 0.300),
    (-0.042, 0.230),
    (-0.015, 0.060),
]
make_extruded_xz(
    "Clock_Hand_Hour",
    hour_pts,
    half_y=0.013,
    location=(0.0, -0.155, 0.0),
    rotation=(0.0, math.radians(-60.0), 0.0),
)

# Minute Hand (Slender needle-lance pointer with diamond swell)
min_pts = [
    (-0.014, -0.145),
    (0.014, -0.145),
    (0.011, 0.140),
    (0.026, 0.450),
    (0.012, 0.520),
    (0.0, 0.680),     # Long sharp tip
    (-0.012, 0.520),
    (-0.026, 0.450),
    (-0.011, 0.140),
]
make_extruded_xz(
    "Clock_Hand_Minute",
    min_pts,
    half_y=0.011,
    location=(0.0, -0.190, 0.0),
    rotation=(0.0, math.radians(60.0), 0.0),
)

# =========================================================
# 6. CENTRAL CHRONOS CORE CRYSTAL (8-Sided Double Pyramid)
# =========================================================
bpy.ops.mesh.primitive_cone_add(
    vertices=8, radius1=0.125, radius2=0.002, depth=0.175, location=(0.0, 0.0, 0.087)
)
top_c = attach(bpy.context.active_object, "Chronos_Crystal_Top", smooth=False)
bpy.ops.mesh.primitive_cone_add(
    vertices=8, radius1=0.125, radius2=0.002, depth=0.175, location=(0.0, 0.0, -0.087), rotation=(math.pi, 0.0, 0.0)
)
bot_c = attach(bpy.context.active_object, "Chronos_Crystal_Bot", smooth=False)

# =========================================================
# 7. AUDIT & RENDERS
# =========================================================
bpy.context.view_layer.update()
total_verts = sum(len(o.data.vertices) for o in parts)
total_polys = sum(len(o.data.polygons) for o in parts)
print("=== SCULPT AUDIT: CLOCKWORK ASTROLABE STEP 2 ===")
print(f"Parts count : {len(parts)}")
print(f"Total verts : {total_verts}")
print(f"Total polys : {total_polys}")

world = bpy.data.worlds.new("Clay_World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value = (0.04, 0.042, 0.056, 1.0)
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


add_area_light("Key_Light", (3.2, -3.8, 2.6), (0, 0, 0), 310.0, 2.4, (1.0, 0.99, 0.96))
add_area_light("Fill_Light", (-3.5, -2.5, 0.6), (0, 0, 0), 120.0, 3.2, (0.88, 0.93, 1.0))
add_area_light("Rim_Light", (-1.6, 3.8, 2.0), (0, 0, 0), 250.0, 2.2, (0.96, 0.97, 1.0))

cam_data = bpy.data.cameras.new("QA_Camera")
cam_obj = bpy.data.objects.new("QA_Camera", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 28
scene.cycles.use_denoising = False
scene.render.resolution_x = 768
scene.render.resolution_y = 768
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"

bpy.ops.wm.save_as_mainfile(filepath=SCENE_OUT)
print(f"Saved blend : {SCENE_OUT}")


def render_view(filename, location, target, ortho=True, ortho_scale=2.85, lens=50.0):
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


render_view("clockwork_01_front.png", (0.0, -5.0, 0.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=2.85)
render_view("clockwork_02_side.png", (5.0, 0.0, 0.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=2.85)
render_view("clockwork_03_three_quarter.png", (2.6, -3.5, 1.45), (0.0, 0.0, 0.0), ortho=False, lens=50.0)
render_view("clockwork_04_center_closeup.png", (0.45, -1.95, 0.25), (0.0, 0.0, 0.0), ortho=False, lens=65.0)
print("=== DONE CLOCKWORK STEP 2 SCULPT ===")
