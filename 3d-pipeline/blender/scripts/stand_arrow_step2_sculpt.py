import os
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

# =========================================================
# STEP 2: STAND ARROW (REQUIEM) — SCULPTING / BASE FORM
# Improvement from Step 1 feedback: lengthened shaft (~2.15 units,
# total height ~3.08 units) for true JoJo Requiem Arrow silhouette.
# Neutral clay gray (#8C8C8C), silhouette & layered sculpted forms.
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SCENE_OUT = os.path.join(PIPELINE_DIR, "blender", "scenes", "stand_arrow_step2_sculpt.blend")
RENDER_DIR = os.path.join(PIPELINE_DIR, "renders", "step2-sculpt")
os.makedirs(os.path.dirname(SCENE_OUT), exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# Neutral matte clay material (subtle sheen so curved sculpted planes read cleanly)
clay_mat = bpy.data.materials.new(name="MAT_ClaySculpt")
clay_mat.use_nodes = True
bsdf = clay_mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.24, 0.24, 0.245, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.56
    bsdf.inputs["Metallic"].default_value = 0.0

root = bpy.data.objects.new("StandArrow_Root", None)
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


def make_lathe(name, profile_rz, segments=32, location=(0, 0, 0), smooth=True):
    """Create revolved geometry from list of (radius, z) points."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()
    rings = []
    for (r, z) in profile_rz:
        ring = []
        for i in range(segments):
            ang = 2.0 * math.pi * i / segments
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
        rings.append(ring)
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
    # Cap ends if radius > 0
    if profile_rz[0][0] > 1e-4:
        bm.faces.new(list(reversed(rings[0])))
    if profile_rz[-1][0] > 1e-4:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = location
    return attach(obj, name, smooth=smooth)


def make_diamond_blade(name, outline_xz, spine_xz, ridge_y=0.068, edge_y=0.008):
    """
    Sculpted double-sided diamond-section arrowhead blade.
    Outline edges are sharp (edge_y), center ridge thickens smoothly (ridge_y).
    """
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()

    # Spine vertices on front (-Y) and back (+Y)
    sf = [bm.verts.new((x, -y, z)) for (x, z, y) in spine_xz]
    sb = [bm.verts.new((x, y, z)) for (x, z, y) in spine_xz]

    # Outer sharp edge ring (front/back slightly separated for crisp edge)
    n = len(outline_xz)
    ef = [bm.verts.new((x, -edge_y, z)) for (x, z) in outline_xz]
    eb = [bm.verts.new((x, edge_y, z)) for (x, z) in outline_xz]

    # Connect edge band
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([ef[i], eb[i], eb[j], ef[j]])

    # Build faceted triangular fans cleanly from outline segments to nearest spine vertex
    def nearest_idx(px, pz):
        best, bd = 0, 1e9
        for k, (sx, sz, _) in enumerate(spine_xz):
            d = (px - sx) ** 2 + (pz - sz) ** 2
            if d < bd:
                bd = d
                best = k
        return best

    for i in range(n):
        j = (i + 1) % n
        k0 = nearest_idx(outline_xz[i][0], outline_xz[i][1])
        k1 = nearest_idx(outline_xz[j][0], outline_xz[j][1])
        if k0 == k1:
            bm.faces.new([ef[i], ef[j], sf[k0]])
            bm.faces.new([eb[j], eb[i], sb[k0]])
        else:
            bm.faces.new([ef[i], ef[j], sf[k1], sf[k0]])
            bm.faces.new([eb[j], eb[i], sb[k0], sb[k1]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return attach(obj, name, smooth=False)


def make_curved_tube(name, points, radii, segments=10, smooth=True):
    """Sweep a circular cross-section along 3D polyline points with per-point radius."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()
    rings = []
    n_pts = len(points)
    for i in range(n_pts):
        p = Vector(points[i])
        if i == 0:
            tangent = (Vector(points[1]) - p).normalized()
        elif i == n_pts - 1:
            tangent = (p - Vector(points[i - 1])).normalized()
        else:
            tangent = (Vector(points[i + 1]) - Vector(points[i - 1])).normalized()
        up = Vector((0, 1, 0)) if abs(tangent.y) < 0.9 else Vector((1, 0, 0))
        side = tangent.cross(up).normalized()
        normal = side.cross(tangent).normalized()
        r = radii[i]
        ring = []
        for s in range(segments):
            ang = 2.0 * math.pi * s / segments
            offset = side * (math.cos(ang) * r) + normal * (math.sin(ang) * r)
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)
    for i in range(n_pts - 1):
        for s in range(segments):
            sn = (s + 1) % segments
            bm.faces.new([rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]])
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return attach(obj, name, smooth=smooth)


# =========================================================
# 1. LENGTHENED SHAFT & ORNATE COLLARS (Z: -1.48 to +0.58)
# =========================================================
shaft_profile = [
    (0.008, -1.52),
    (0.056, -1.40),
    (0.068, -1.32),
    (0.044, -1.28),
    (0.040, -1.24),
    (0.040, -0.78),
    (0.052, -0.75),  # Lower collar ring
    (0.056, -0.72),
    (0.052, -0.69),
    (0.040, -0.66),
    (0.039, -0.10),
    (0.054, -0.07),  # Mid grip collar
    (0.058, -0.02),
    (0.054, 0.03),
    (0.039, 0.06),
    (0.040, 0.42),
    (0.064, 0.45),   # Upper collar base
    (0.078, 0.49),
    (0.070, 0.53),
    (0.095, 0.57),   # Flared socket seat
    (0.118, 0.65),
    (0.128, 0.72),
    (0.072, 0.76),
]
make_lathe("Shaft_And_Socket_Sculpt", shaft_profile, segments=28, smooth=True)

# Subtle sculpted collar bands for crisp silhouette breaks
for idx, (z, r) in enumerate([(-0.72, 0.061), (-0.02, 0.063), (0.49, 0.084), (0.64, 0.121)]):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=r,
        minor_radius=0.011,
        major_segments=28,
        minor_segments=10,
        location=(0.0, 0.0, z),
    )
    attach(bpy.context.active_object, f"Collar_Ring_{idx+1}", smooth=True)


# =========================================================
# 2. SCULPTED DIAMOND ARROWHEAD BLADE (Z: +0.62 to +1.56)
# =========================================================
blade_outline = [
    (0.0, 1.56),      # Tip
    (0.10, 1.32),     # Upper right edge
    (0.20, 1.06),     # Mid right shoulder
    (0.35, 0.64),     # Swept right barb tip
    (0.22, 0.71),     # Right inner curve
    (0.12, 0.74),     # Right inner notch
    (0.0, 0.67),      # Base center
    (-0.12, 0.74),    # Left inner notch
    (-0.22, 0.71),    # Left inner curve
    (-0.35, 0.64),    # Swept left barb tip
    (-0.20, 1.06),    # Mid left shoulder
    (-0.10, 1.32),    # Upper left edge
]
blade_spine = [
    (0.0, 1.53, 0.012),
    (0.0, 1.24, 0.044),
    (0.0, 0.96, 0.066),
    (0.0, 0.72, 0.072),
]
make_diamond_blade("Head_Diamond_Blade", blade_outline, blade_spine, edge_y=0.006)

# Inner stepped crest plate framing the scarab medallion
crest_outline = [
    (0.0, 1.30),
    (0.105, 1.02),
    (0.155, 0.77),
    (0.0, 0.70),
    (-0.155, 0.77),
    (-0.105, 1.02),
]
crest_spine = [
    (0.0, 1.27, 0.022),
    (0.0, 1.00, 0.078),
    (0.0, 0.77, 0.084),
]
make_diamond_blade("Head_Inner_Crest", crest_outline, crest_spine, edge_y=0.052)


# =========================================================
# 3. SCULPTED REQUIEM SCARAB BEETLE (Front -Y) & BACK BOSS
# =========================================================
# Oval medallion ring seating the beetle (shifted slightly forward so zero clip with inner crest)
bpy.ops.mesh.primitive_cylinder_add(
    vertices=28, radius=0.134, depth=0.056, location=(0.0, -0.070, 0.905), rotation=(math.pi / 2, 0, 0)
)
med_f = bpy.context.active_object
med_f.scale = (0.88, 1.0, 1.12)
bpy.ops.object.transform_apply(scale=True)
attach(med_f, "Medallion_Seat_Front", smooth=True)

# Back balanced medallion boss (+Y)
bpy.ops.mesh.primitive_cylinder_add(
    vertices=28, radius=0.118, depth=0.054, location=(0.0, 0.056, 0.905), rotation=(math.pi / 2, 0, 0)
)
med_b = bpy.context.active_object
med_b.scale = (0.88, 1.0, 1.12)
bpy.ops.object.transform_apply(scale=True)
attach(med_b, "Medallion_Boss_Back", smooth=True)

# Beetle twin wing shells (elytra — sleeker, flatter, tightly joined along center seam)
for side, label in [(-1, "L"), (1, "R")]:
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=20, ring_count=14, radius=1.0, location=(side * 0.032, -0.106, 0.870)
    )
    ely = bpy.context.active_object
    ely.scale = (0.039, 0.032, 0.088)
    bpy.ops.object.transform_apply(scale=True)
    ely.rotation_euler = (0.0, side * -0.06, 0.0)
    attach(ely, f"Beetle_WingShell_{label}", smooth=True)

# Beetle thorax (pronotum) dome
bpy.ops.mesh.primitive_uv_sphere_add(
    segments=20, ring_count=14, radius=1.0, location=(0.0, -0.108, 0.968)
)
thorax = bpy.context.active_object
thorax.scale = (0.062, 0.042, 0.044)
bpy.ops.object.transform_apply(scale=True)
attach(thorax, "Beetle_Thorax", smooth=True)

# Beetle head shield
bpy.ops.mesh.primitive_uv_sphere_add(
    segments=16, ring_count=12, radius=1.0, location=(0.0, -0.110, 1.020)
)
bhead = bpy.context.active_object
bhead.scale = (0.034, 0.026, 0.025)
bpy.ops.object.transform_apply(scale=True)
attach(bhead, "Beetle_Head", smooth=True)

# Iconic curved Requiem rhinoceros horn sweeping up & forward
horn_pts = [
    (0.0, -0.112, 1.022),
    (0.0, -0.136, 1.064),
    (0.0, -0.140, 1.112),
    (0.0, -0.118, 1.160),
    (0.0, -0.098, 1.198),
]
horn_r = [0.022, 0.017, 0.012, 0.007, 0.0025]
make_curved_tube("Beetle_Horn_Curved", horn_pts, horn_r, segments=12, smooth=True)

# 6 sculpted beetle legs seated cleanly ABOVE the medallion front face (y = -0.098)
for side, slabel in [(-1, "L"), (1, "R")]:
    leg_defs = [
        ("Front", [(side * 0.048, -0.108, 0.985), (side * 0.094, -0.108, 1.012), (side * 0.116, -0.096, 1.045)]),
        ("Mid", [(side * 0.062, -0.108, 0.916), (side * 0.108, -0.108, 0.922), (side * 0.128, -0.096, 0.880)]),
        ("Rear", [(side * 0.056, -0.106, 0.838), (side * 0.098, -0.106, 0.808), (side * 0.110, -0.096, 0.768)]),
    ]
    for lname, pts in leg_defs:
        make_curved_tube(f"Beetle_Leg_{slabel}_{lname}", pts, [0.012, 0.009, 0.0045], segments=10, smooth=True)


# =========================================================
# 4. SCULPTED SWEPT FLETCHING FEATHERS (3 x 120°)
# =========================================================
for idx, deg in enumerate([0, 120, 240]):
    ang = math.radians(deg)
    mesh = bpy.data.meshes.new(f"Fletching_Vane_{idx+1}")
    obj = bpy.data.objects.new(f"Fletching_Vane_{idx+1}", mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()

    # Swept curved feather silhouette (attached snugly along shaft Z: -0.78 to -1.27)
    fin_xz = [
        (0.034, -0.78),
        (0.115, -0.89),
        (0.205, -1.04),
        (0.215, -1.16),
        (0.165, -1.28),
        (0.095, -1.23),
        (0.034, -1.26),
    ]
    t_inner = 0.014
    t_outer = 0.004
    front = [bm.verts.new((x, -(t_inner if x < 0.08 else t_outer), z)) for (x, z) in fin_xz]
    back = [bm.verts.new((x, (t_inner if x < 0.08 else t_outer), z)) for (x, z) in fin_xz]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(fin_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([front[i], back[i], back[j], front[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.rotation_euler = (0.0, 0.0, ang)
    attach(obj, f"Fletching_Vane_{idx+1}", smooth=False)


# =========================================================
# 5. CENTER PIVOT EXACTLY AT (0, 0, 0) & AUDIT
# =========================================================
bpy.context.view_layer.update()
z_min_pre = min((obj.matrix_world @ Vector(c)).z for obj in parts for c in obj.bound_box)
z_max_pre = max((obj.matrix_world @ Vector(c)).z for obj in parts for c in obj.bound_box)
z_shift = -0.5 * (z_min_pre + z_max_pre)
for obj in parts:
    obj.location.z += z_shift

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
print("=== SCULPT AUDIT: STAND ARROW STEP 2 ===")
print(f"Parts count : {len(parts)}")
print(f"Total verts : {total_verts}")
print(f"Total polys : {total_polys}")
print(f"Dimensions  : W={dims.x:.3f} x D={dims.y:.3f} x H={dims.z:.3f} (was 2.430 in Step 1)")
print(f"Center      : ({center.x:.3f}, {center.y:.3f}, {center.z:.3f})")

# =========================================================
# 6. CLAY STUDIO LIGHTING & 4 QA RENDERS
# =========================================================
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


add_area_light("Key_Light", (3.6, -4.0, 2.8), (0, 0, 0.1), 360.0, 2.4, (1.0, 0.99, 0.96))
add_area_light("Fill_Light", (-3.8, -2.8, 0.4), (0, 0, 0.0), 125.0, 3.4, (0.88, 0.93, 1.0))
add_area_light("Rim_Light", (-1.5, 4.2, 2.4), (0, 0, 0.2), 290.0, 2.2, (0.96, 0.97, 1.0))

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


def render_view(filename, location, target, ortho=True, ortho_scale=3.45, lens=50.0):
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


render_view("01_front.png", (0.0, -5.8, 0.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=3.45)
render_view("02_side.png", (5.8, 0.0, 0.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=3.45)
render_view("03_three_quarter.png", (2.8, -4.1, 1.45), (0.0, 0.0, 0.05), ortho=False, lens=52.0)
render_view("04_beetle_closeup.png", (0.72, -1.35, 1.18), (0.0, -0.05, 0.94 + z_shift), ortho=False, lens=72.0)
print("=== DONE STEP 2 SCULPT ===")
