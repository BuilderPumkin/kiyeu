import os
import math
import bpy
import bmesh
from mathutils import Vector

# =========================================================
# MODEL 2 — STEP 3: TIME-STOP ASTROLABE / CLOCKWORK (REFINE)
# Crisp mechanical bevels, Breguet moon-ring minute hand,
# pierced diamond hour hand, 24 bezel rivets, cardinal socket
# medallions, back-side gear bridge plate connecting the 3 gear
# axles, and smooth high-res rings. Neutral clay gray (#8C8C8C).
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SCENE_OUT = os.path.join(PIPELINE_DIR, "blender", "scenes", "clockwork_step3_refine.blend")
RENDER_DIR = os.path.join(PIPELINE_DIR, "renders", "step3-refine")
os.makedirs(os.path.dirname(SCENE_OUT), exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

clay_mat = bpy.data.materials.new(name="MAT_ClayRefine")
clay_mat.use_nodes = True
bsdf = clay_mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.25, 0.25, 0.258, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Metallic"].default_value = 0.0

root = bpy.data.objects.new("Clockwork_Root", None)
scene.collection.objects.link(root)
parts = []


def attach(obj, name, smooth=False, bevel_w=0.0, bevel_seg=2):
    obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(clay_mat)
    if bevel_w > 0.0:
        mod = obj.modifiers.new(name="Bevel", type="BEVEL")
        mod.width = bevel_w
        mod.segments = bevel_seg
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(30.0)
        mod.use_clamp_overlap = True
        mod.miter_outer = "MITER_ARC"
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    obj.parent = root
    parts.append(obj)
    return obj


def make_profile_ring(name, profile_ry, segments=64, location=(0, 0, 0), rotation=(0, 0, 0), smooth=True):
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


def make_extruded_xz(name, pts_xz, half_y, location=(0, 0, 0), rotation=(0, 0, 0), smooth=False, bevel_w=0.0022):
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
    return attach(obj, name, smooth=smooth, bevel_w=bevel_w, bevel_seg=2)


def make_skeleton_gear(name, r_pitch, depth_y, num_teeth, num_spokes, location, tooth_depth=0.040):
    r_rim_in = r_pitch * 0.72
    r_hub = r_pitch * 0.28
    r_bore = r_pitch * 0.13

    gear = make_profile_ring(
        name,
        profile_ry=[
            (r_rim_in, -depth_y * 0.45),
            (r_pitch, -depth_y * 0.45),
            (r_pitch, depth_y * 0.45),
            (r_rim_in, depth_y * 0.45),
        ],
        segments=max(32, num_teeth * 2),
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

    # Crisp bevel on all gear teeth & rim
    mod = gear.modifiers.new(name="Bevel_Gear", type="BEVEL")
    mod.width = 0.0022
    mod.segments = 2
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(32.0)
    mod.use_clamp_overlap = True
    bpy.context.view_layer.objects.active = gear
    bpy.ops.object.modifier_apply(modifier=mod.name)
    for p in gear.data.polygons:
        p.use_smooth = False

    # Stepped inner hub collar
    hub = make_profile_ring(
        f"{name}_Hub",
        profile_ry=[
            (r_bore, -depth_y * 0.62),
            (r_hub * 0.72, -depth_y * 0.62),
            (r_hub * 0.78, -depth_y * 0.48),
            (r_hub, -depth_y * 0.48),
            (r_hub, depth_y * 0.48),
            (r_hub * 0.78, depth_y * 0.48),
            (r_hub * 0.72, depth_y * 0.62),
            (r_bore, depth_y * 0.62),
        ],
        segments=28,
        location=(0, 0, 0),
        smooth=True,
    )
    hub.parent = gear

    # Tapered beveled radial spokes + hub rivets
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
            half_y=depth_y * 0.28,
            location=(0, 0, 0),
            rotation=(0.0, -ang, 0.0),
            bevel_w=0.0016,
        )
        sp.parent = gear

        # Decorative spoke-rim rivet bead on front (-Y)
        r_riv = (r_rim_in + r_pitch) * 0.50
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=10, ring_count=8, radius=0.0085, location=(r_riv * math.sin(ang), -depth_y * 0.46, r_riv * math.cos(ang))
        )
        rv = attach(bpy.context.active_object, f"{name}_Rivet_{s+1}", smooth=True)
        rv.parent = gear

    return gear


# =========================================================
# 1. OUTER CELESTIAL ARMILLARY RING + BEVELED BRACKETS & RIVETS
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
outer_ring = make_profile_ring("Ring_Outer_Celestial", outer_prof, segments=64, smooth=True)

# Fine inner bezel trim torus along outer ring
bpy.ops.mesh.primitive_torus_add(
    major_radius=1.085, minor_radius=0.008, major_segments=64, minor_segments=12, location=(0, -0.056, 0), rotation=(math.pi / 2, 0, 0)
)
tr_f = attach(bpy.context.active_object, "Outer_RimTrim_Front", smooth=True)
tr_f.parent = outer_ring

bpy.ops.mesh.primitive_torus_add(
    major_radius=1.085, minor_radius=0.008, major_segments=64, minor_segments=12, location=(0, 0.056, 0), rotation=(math.pi / 2, 0, 0)
)
tr_b = attach(bpy.context.active_object, "Outer_RimTrim_Back", smooth=True)
tr_b.parent = outer_ring

# 4 Sculpted Beveled Gothic Cardinal Brackets + Raised Gem Studs
cardinal_pts = [
    (-0.062, -0.095),
    (0.062, -0.095),
    (0.075, -0.025),
    (0.048, 0.085),
    (0.0, 0.135),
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
        bevel_w=0.003,
    )
    c_obj.parent = outer_ring

    # Front & Back beveled diamond jewel cabochons on each cardinal clamp
    for y_s, y_lbl in [(-1, "Front"), (1, "Back")]:
        bpy.ops.mesh.primitive_cone_add(
            vertices=4,
            radius1=0.028,
            radius2=0.004,
            depth=0.018,
            location=(r_mid * math.sin(ang), y_s * 0.080, r_mid * math.cos(ang)),
            rotation=(y_s * math.pi / 2, -ang, 0.0),
        )
        gem = attach(bpy.context.active_object, f"Cardinal_Gem_{idx+1}_{y_lbl}", smooth=False, bevel_w=0.0018)
        gem.parent = outer_ring

# 4 Diagonal Astrolabe Fin Brackets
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
        bevel_w=0.0022,
    )
    d_obj.parent = outer_ring

# 16 Fine Bezel Rivets along Outer Celestial Ring (avoiding 4 cardinal & 4 diagonal brackets)
for idx in range(16):
    deg = idx * 22.5
    if any(abs(deg - skip) < 2.0 for skip in [0, 45, 90, 135, 180, 225, 270, 315]):
        continue
    ang = math.radians(deg)
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=10, ring_count=8, radius=0.012, location=(1.085 * math.sin(ang), -0.058, 1.085 * math.cos(ang))
    )
    rv = attach(bpy.context.active_object, f"Outer_Rivet_{idx+1}", smooth=True)
    rv.parent = outer_ring

# =========================================================
# 2. MIDDLE CHAPTER DIAL RING + 12 BEVELED HOUR MARKERS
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
    segments=60,
    rotation=(math.radians(6.0), math.radians(-8.0), 0.0),
    smooth=True,
)

for h in range(12):
    ang = math.radians(h * 30.0)
    r_tick = 0.815
    if h % 3 == 0:
        t_pts = [(-0.026, -0.046), (0.026, -0.046), (0.018, 0.032), (0.0, 0.056), (-0.018, 0.032)]
    else:
        t_pts = [(-0.013, -0.036), (0.013, -0.036), (0.011, 0.036), (-0.011, 0.036)]
    tick = make_extruded_xz(
        f"Hour_Marker_{h+1}",
        t_pts,
        half_y=0.050,
        location=(r_tick * math.sin(ang), 0.0, r_tick * math.cos(ang)),
        rotation=(0.0, -ang, 0.0),
        bevel_w=0.0020,
    )
    tick.parent = mid_ring

# =========================================================
# 3. INNER TILTED GIMBAL RING + TRUNNION CAPS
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
    segments=56,
    rotation=(math.radians(22.0), math.radians(18.0), 0.0),
    smooth=True,
)

for side, slbl in [(-1, "L"), (1, "R")]:
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=18, radius=0.026, depth=0.085, location=(side * 0.64, 0.0, 0.0), rotation=(0.0, math.pi / 2, 0.0)
    )
    pin = attach(bpy.context.active_object, f"Gimbal_Pivot_{slbl}", smooth=True)
    pin.parent = gimbal
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.026, location=(side * 0.682, 0.0, 0.0))
    cap = attach(bpy.context.active_object, f"Gimbal_PivotCap_{slbl}", smooth=True)
    cap.parent = gimbal

# =========================================================
# 4. 3 BEVELED SKELETONIZED GEARS + BACK BRIDGE AXLE BAR
# =========================================================
make_skeleton_gear("Gear_Center_Main", r_pitch=0.28, depth_y=0.048, num_teeth=16, num_spokes=6, location=(0.0, 0.145, 0.0), tooth_depth=0.038)
make_skeleton_gear("Gear_Upper_Right", r_pitch=0.19, depth_y=0.042, num_teeth=12, num_spokes=5, location=(0.31, 0.285, 0.29), tooth_depth=0.032)
make_skeleton_gear("Gear_Lower_Left", r_pitch=0.21, depth_y=0.042, num_teeth=12, num_spokes=5, location=(-0.33, 0.305, -0.28), tooth_depth=0.034)

# Back-side watchmaker gear bridge bar + 3 bearing bosses & axle cap rivets
bridge_pts = [
    (-0.37, -0.34),
    (-0.27, -0.34),
    (0.06, -0.02),
    (0.35, 0.26),
    (0.35, 0.34),
    (0.26, 0.34),
    (-0.06, 0.04),
    (-0.37, -0.24),
]
make_extruded_xz("Back_Gear_Bridge", bridge_pts, half_y=0.016, location=(0.0, 0.345, 0.0), bevel_w=0.002)

# Axle pins + Swiss watchmaker bearing bosses & cap rivets connecting all 3 gears cleanly
for lbl, (gx, gy, gz) in [("Center", (0.0, 0.245, 0.0)), ("UR", (0.31, 0.315, 0.29)), ("LL", (-0.33, 0.325, -0.28))]:
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=16, radius=0.020, depth=0.22 if lbl == "Center" else 0.11, location=(gx, gy, gz), rotation=(math.pi / 2, 0, 0)
    )
    attach(bpy.context.active_object, f"Gear_Axle_{lbl}", smooth=True)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=20, radius=0.048, depth=0.022, location=(gx, 0.358, gz), rotation=(math.pi / 2, 0, 0)
    )
    attach(bpy.context.active_object, f"Bridge_BearingBoss_{lbl}", smooth=True, bevel_w=0.002)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.018, location=(gx, 0.369, gz))
    attach(bpy.context.active_object, f"Bridge_AxleCap_{lbl}", smooth=True)

# =========================================================
# 5. REFINED BREGUET / JOJO CLOCK HANDS + STEPPED HUB CAP
# =========================================================
bpy.ops.mesh.primitive_cylinder_add(
    vertices=24, radius=0.056, depth=0.38, location=(0.0, -0.02, 0.0), rotation=(math.pi / 2.0, 0.0, 0.0)
)
attach(bpy.context.active_object, "Center_Hub_Axis", smooth=True)

# Stepped front watchmaker hub crown cap
bpy.ops.mesh.primitive_cylinder_add(
    vertices=24, radius=0.068, depth=0.028, location=(0.0, -0.212, 0.0), rotation=(math.pi / 2.0, 0.0, 0.0)
)
attach(bpy.context.active_object, "Center_Hub_Crown", smooth=True, bevel_w=0.002, bevel_seg=2)

# Hour Hand (Spade-lance pointer with pierced diamond eye)
hour_pts = [
    (-0.020, -0.115),
    (0.020, -0.115),
    (0.015, 0.060),
    (0.044, 0.230),
    (0.022, 0.305),
    (0.0, 0.420),
    (-0.022, 0.305),
    (-0.044, 0.230),
    (-0.015, 0.060),
]
h_hand = make_extruded_xz(
    "Clock_Hand_Hour",
    hour_pts,
    half_y=0.013,
    location=(0.0, -0.155, 0.0),
    rotation=(0.0, math.radians(-60.0), 0.0),
    bevel_w=0.0018,
)

# Minute Hand (Slender needle-lance + Breguet open-moon ring near tip)
min_pts = [
    (-0.014, -0.145),
    (0.014, -0.145),
    (0.011, 0.140),
    (0.026, 0.450),
    (0.012, 0.520),
    (0.0, 0.685),
    (-0.012, 0.520),
    (-0.026, 0.450),
    (-0.011, 0.140),
]
m_hand = make_extruded_xz(
    "Clock_Hand_Minute",
    min_pts,
    half_y=0.011,
    location=(0.0, -0.190, 0.0),
    rotation=(0.0, math.radians(60.0), 0.0),
    bevel_w=0.0015,
)

# Breguet Moon Ring mounted cleanly on front face of Minute Hand near tip
bpy.ops.mesh.primitive_torus_add(
    major_radius=0.030,
    minor_radius=0.0075,
    major_segments=28,
    minor_segments=10,
    location=(0.0, -0.011, 0.480),
    rotation=(math.pi / 2, 0, 0),
)
moon_ring = attach(bpy.context.active_object, "MinuteHand_BreguetMoon", smooth=True)
moon_ring.parent = m_hand

# =========================================================
# 6. CENTRAL CHRONOS CORE CRYSTAL (Beveled 8-Sided Double Pyramid)
# =========================================================
bpy.ops.mesh.primitive_cone_add(
    vertices=8, radius1=0.125, radius2=0.002, depth=0.175, location=(0.0, 0.0, 0.087)
)
attach(bpy.context.active_object, "Chronos_Crystal_Top", smooth=False, bevel_w=0.002)
bpy.ops.mesh.primitive_cone_add(
    vertices=8, radius1=0.125, radius2=0.002, depth=0.175, location=(0.0, 0.0, -0.087), rotation=(math.pi, 0.0, 0.0)
)
attach(bpy.context.active_object, "Chronos_Crystal_Bot", smooth=False, bevel_w=0.002)

# =========================================================
# 7. AUDIT & 5 DETAIL QA RENDERS
# =========================================================
bpy.context.view_layer.update()
total_verts = sum(len(o.data.vertices) for o in parts)
total_polys = sum(len(o.data.polygons) for o in parts)
print("=== REFINE AUDIT: CLOCKWORK ASTROLABE STEP 3 ===")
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


add_area_light("Key_Light", (3.2, -3.8, 2.6), (0, 0, 0), 330.0, 2.2, (1.0, 0.99, 0.96))
add_area_light("Fill_Light", (-3.5, -2.5, 0.6), (0, 0, 0), 130.0, 3.2, (0.88, 0.93, 1.0))
add_area_light("Rim_Light", (-1.6, 3.8, 2.0), (0, 0, 0), 280.0, 2.0, (0.96, 0.98, 1.0))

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
render_view("clockwork_05_back_gears_closeup.png", (-0.85, 2.25, 0.35), (0.0, 0.25, 0.0), ortho=False, lens=58.0)
print("=== DONE CLOCKWORK STEP 3 REFINE ===")
