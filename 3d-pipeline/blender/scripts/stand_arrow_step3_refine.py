import os
import math
import bpy
import bmesh
from mathutils import Vector

# =========================================================
# STEP 3: STAND ARROW (REQUIEM) — REFINEMENT & FINE DETAILS
# Smooth normals, edge bevels, articulated beetle legs/horn,
# fluted socket ribs, filigree medallion bezel, feathered
# fletching vanes with notches & quill ribs, back-side crest.
# Still neutral clay gray so form & bevel highlights are audited cleanly.
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SCENE_OUT = os.path.join(PIPELINE_DIR, "blender", "scenes", "stand_arrow_step3_refine.blend")
RENDER_DIR = os.path.join(PIPELINE_DIR, "renders", "step3-refine")
os.makedirs(os.path.dirname(SCENE_OUT), exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# Neutral refined clay material (slightly lower roughness to reveal bevel highlights & shading quality)
clay_mat = bpy.data.materials.new(name="MAT_ClayRefine")
clay_mat.use_nodes = True
bsdf = clay_mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.25, 0.25, 0.258, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.44
    bsdf.inputs["Metallic"].default_value = 0.0

root = bpy.data.objects.new("StandArrow_Root", None)
scene.collection.objects.link(root)
parts = []


def attach(obj, name, smooth=True, bevel_width=0.0, bevel_segments=2):
    obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(clay_mat)
    if bevel_width > 0.0:
        mod = obj.modifiers.new(name="Bevel", type="BEVEL")
        mod.width = bevel_width
        mod.segments = bevel_segments
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(28.0)
        mod.harden_normals = False
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    obj.parent = root
    parts.append(obj)
    return obj


def catmull_rom(pts, samples_per_seg=6):
    """Smoothly interpolate a list of 3D Vector points with Catmull-Rom spline."""
    p_list = [Vector(p) for p in pts]
    if len(p_list) < 2:
        return p_list
    ext = [p_list[0]] + p_list + [p_list[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        steps = samples_per_seg if i < len(ext) - 3 else samples_per_seg + 1
        for s in range(steps):
            t = s / float(samples_per_seg)
            t2 = t * t
            t3 = t2 * t
            pt = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(pt)
    return out


def interp_radii(radii, total_count):
    out = []
    n = len(radii) - 1
    for i in range(total_count):
        u = i / float(max(1, total_count - 1)) * n
        idx = min(n - 1, int(u))
        frac = u - idx
        out.append(radii[idx] * (1.0 - frac) + radii[idx + 1] * frac)
    return out


def make_smooth_tube(name, ctrl_pts, ctrl_radii, samples_per_seg=6, radial_segs=14, cap_round=True):
    pts = catmull_rom(ctrl_pts, samples_per_seg=samples_per_seg)
    radii = interp_radii(ctrl_radii, len(pts))
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()
    rings = []
    n_pts = len(pts)
    prev_side = None
    for i in range(n_pts):
        p = pts[i]
        if i == 0:
            tangent = (pts[1] - p).normalized()
        elif i == n_pts - 1:
            tangent = (p - pts[i - 1]).normalized()
        else:
            tangent = (pts[i + 1] - pts[i - 1]).normalized()
        if prev_side is None:
            up = Vector((0, 1, 0)) if abs(tangent.y) < 0.9 else Vector((1, 0, 0))
            side = tangent.cross(up).normalized()
        else:
            # Parallel transport to prevent twisting
            side = (prev_side - tangent * prev_side.dot(tangent))
            if side.length < 1e-5:
                up = Vector((0, 1, 0)) if abs(tangent.y) < 0.9 else Vector((1, 0, 0))
                side = tangent.cross(up).normalized()
            else:
                side.normalize()
        prev_side = side
        normal = side.cross(tangent).normalized()
        r = radii[i]
        ring = []
        for s in range(radial_segs):
            ang = 2.0 * math.pi * s / radial_segs
            ring.append(bm.verts.new(p + side * (math.cos(ang) * r) + normal * (math.sin(ang) * r)))
        rings.append(ring)
    for i in range(n_pts - 1):
        for s in range(radial_segs):
            sn = (s + 1) % radial_segs
            bm.faces.new([rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]])
    if cap_round:
        tip_start = bm.verts.new(pts[0] - (pts[1] - pts[0]).normalized() * radii[0] * 0.6)
        tip_end = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * radii[-1] * 0.8)
        for s in range(radial_segs):
            sn = (s + 1) % radial_segs
            bm.faces.new([rings[0][sn], rings[0][s], tip_start])
            bm.faces.new([rings[-1][s], rings[-1][sn], tip_end])
    else:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return attach(obj, name, smooth=True)


def make_lathe(name, profile_rz, segments=40, location=(0, 0, 0), smooth=True):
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
    if profile_rz[0][0] > 1e-4:
        bm.faces.new(list(reversed(rings[0])))
    if profile_rz[-1][0] > 1e-4:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = location
    return attach(obj, name, smooth=smooth)


def make_diamond_blade(name, outline_xz, spine_xz, edge_y=0.005, bevel_w=0.0035):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()

    sf = [bm.verts.new((x, -y, z)) for (x, z, y) in spine_xz]
    sb = [bm.verts.new((x, y, z)) for (x, z, y) in spine_xz]
    n = len(outline_xz)
    ef = [bm.verts.new((x, -edge_y, z)) for (x, z) in outline_xz]
    eb = [bm.verts.new((x, edge_y, z)) for (x, z) in outline_xz]

    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([ef[i], eb[i], eb[j], ef[j]])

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
    # Flat-faceted metallic planes with crisp bevel catch-lights (zero dark smooth-normal artifacts on sharp blades)
    return attach(obj, name, smooth=False, bevel_width=bevel_w, bevel_segments=2)


# =========================================================
# 1. REFINED SHAFT, TURNED POMMEL & FLUTED SOCKET NECK
# =========================================================
shaft_profile = [
    (0.005, -1.53),   # Sharp pommel finial tip
    (0.028, -1.48),
    (0.056, -1.41),
    (0.068, -1.34),
    (0.064, -1.30),
    (0.044, -1.28),   # Crisp stepped groove
    (0.040, -1.25),
    (0.040, -0.785),
    (0.048, -0.765),  # Lower collar step
    (0.056, -0.740),
    (0.056, -0.700),
    (0.048, -0.675),
    (0.040, -0.655),
    (0.039, -0.105),
    (0.049, -0.085),  # Mid grip collar with stepped profile
    (0.058, -0.055),
    (0.058, 0.015),
    (0.049, 0.045),
    (0.039, 0.065),
    (0.040, 0.415),
    (0.058, 0.440),   # Upper collar base
    (0.078, 0.470),
    (0.080, 0.505),
    (0.068, 0.530),   # Neck waist
    (0.092, 0.565),   # Flared socket chalice
    (0.114, 0.620),
    (0.125, 0.675),
    (0.122, 0.720),
    (0.076, 0.755),
]
make_lathe("Shaft_And_Socket_Refined", shaft_profile, segments=40, smooth=True)

# Precision decorative torus rings (paired bands on collars & pommel)
ring_specs = [
    (-1.30, 0.064, 0.007),
    (-0.745, 0.059, 0.006),
    (-0.695, 0.059, 0.006),
    (-0.058, 0.061, 0.007),
    (0.018, 0.061, 0.007),
    (0.488, 0.084, 0.009),
    (0.532, 0.072, 0.006),
    (0.668, 0.126, 0.009),
]
for idx, (z, mr, mnr) in enumerate(ring_specs):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=mr, minor_radius=mnr, major_segments=36, minor_segments=14, location=(0.0, 0.0, z)
    )
    attach(bpy.context.active_object, f"Collar_DetailRing_{idx+1}", smooth=True)

# 8 Fluted relief ribs seated cleanly into BOTH bottom neck ring (z=0.532) and upper chalice collar (z=0.668)
for i in range(8):
    ang = 2.0 * math.pi * i / 8.0
    c, s = math.cos(ang), math.sin(ang)
    pts = [
        (0.068 * c, 0.068 * s, 0.530),
        (0.092 * c, 0.092 * s, 0.568),
        (0.114 * c, 0.114 * s, 0.620),
        (0.123 * c, 0.123 * s, 0.668),
    ]
    make_smooth_tube(f"Socket_Flute_{i+1}", pts, [0.0055, 0.0085, 0.0085, 0.006], samples_per_seg=4, radial_segs=10, cap_round=False)


# =========================================================
# 2. CURVED OGIVE SHARP BLADE WITH PIERCED HOLES & CURVED RIBS
# Faithful to JoJo Part 5 Requiem Arrow: rounded-convex arch
# tapering to a needle-sharp tip, swept inward-curved barbs,
# and real pierced through-holes on both wings.
# =========================================================
def build_ogive_blade_points():
    """Generate smooth convex-curved Requiem arrowhead outline in XZ plane."""
    right_outer = []
    # Smooth convex leaf-like arch bulging at mid-wing and tapering to a sharp needle tip
    steps_outer = 16
    for i in range(steps_outer + 1):
        t = i / float(steps_outer)
        z = 1.61 - 1.01 * (t ** 1.03)
        bulge = 0.108 * math.sin(math.pi * (t ** 0.74))
        x = 0.355 * (t ** 1.18) + bulge
        right_outer.append((x, z))

    # Curved inward-arching lower barb edge back to center notch (0, 0.68)
    right_bottom = [
        (0.280, 0.665),
        (0.195, 0.715),
        (0.115, 0.735),
        (0.0, 0.675),
    ]
    left_bottom = [(-x, z) for (x, z) in reversed(right_bottom[:-1])]
    left_outer = [(-x, z) for (x, z) in reversed(right_outer[1:])]
    return right_outer + right_bottom + left_bottom + left_outer


blade_outline = build_ogive_blade_points()
blade_spine = [
    (0.0, 1.57, 0.010),
    (0.0, 1.33, 0.036),
    (0.0, 1.08, 0.058),
    (0.0, 0.86, 0.070),
    (0.0, 0.71, 0.072),
]
blade_obj = make_diamond_blade("Head_Diamond_Blade", blade_outline, blade_spine, edge_y=0.004, bevel_w=0.0)


def make_pierce_cutter(name, center_x, center_z, profile_pts_local):
    """Create a 3D prism cutter passing completely through the blade along Y."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()
    front = [bm.verts.new((center_x + x, -0.25, center_z + z)) for (x, z) in profile_pts_local]
    back = [bm.verts.new((center_x + x, 0.25, center_z + z)) for (x, z) in profile_pts_local]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(profile_pts_local)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([front[i], back[i], back[j], front[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return obj


# Pierced cutout windows on both left & right blade wings (clear of beetle legs & outer rim rib):
cutters = []
for side, slbl in [(-1, "L"), (1, "R")]:
    # Upper elongated curved lancet aperture seated cleanly in the solid mid-wing
    lancet = []
    for k in range(20):
        ang = 2.0 * math.pi * k / 20.0
        lx = 0.022 * math.cos(ang)
        lz = 0.068 * math.sin(ang)
        if lz > 0:
            lx *= (1.0 - 0.38 * (lz / 0.068))
        tilt = -0.32 * side
        rx = lx * math.cos(tilt) - lz * math.sin(tilt)
        rz = lx * math.sin(tilt) + lz * math.cos(tilt)
        lancet.append((rx, rz))
    cutters.append(make_pierce_cutter(f"Cutter_Lancet_{slbl}", side * 0.172, 1.075, lancet))

    # Lower circular porthole near the flared barb wing
    porthole = []
    for k in range(20):
        ang = 2.0 * math.pi * k / 20.0
        porthole.append((0.030 * math.cos(ang), 0.032 * math.sin(ang)))
    cutters.append(make_pierce_cutter(f"Cutter_Porthole_{slbl}", side * 0.222, 0.835, porthole))

# Apply Boolean EXACT difference for clean pierced holes, then apply clamped bevel
bpy.context.view_layer.objects.active = blade_obj
for c_obj in cutters:
    bmod = blade_obj.modifiers.new(name=f"Cut_{c_obj.name}", type="BOOLEAN")
    bmod.operation = "DIFFERENCE"
    bmod.solver = "EXACT"
    bmod.object = c_obj
    bpy.ops.object.modifier_apply(modifier=bmod.name)
    bpy.data.objects.remove(c_obj, do_unlink=True)

bev = blade_obj.modifiers.new(name="Bevel_Blade", type="BEVEL")
bev.width = 0.0024
bev.segments = 2
bev.limit_method = "ANGLE"
bev.angle_limit = math.radians(32.0)
bev.use_clamp_overlap = True
bev.miter_outer = "MITER_ARC"
bpy.ops.object.modifier_apply(modifier=bev.name)
for p in blade_obj.data.polygons:
    p.use_smooth = False

# Curved inner crest plate framing the scarab medallion (matches convex arch!)
crest_right = []
for i in range(8):
    t = i / 7.0
    z = 1.32 - 0.56 * t
    x = 0.145 * (t ** 0.82) + 0.025 * math.sin(math.pi * t)
    crest_right.append((x, z))
crest_outline = crest_right + [(0.0, 0.70)] + [(-x, z) for (x, z) in reversed(crest_right[1:])]
crest_spine = [
    (0.0, 1.29, 0.022),
    (0.0, 1.02, 0.078),
    (0.0, 0.77, 0.084),
]
make_diamond_blade("Head_Inner_Crest", crest_outline, crest_spine, edge_y=0.048, bevel_w=0.0025)

# Engraved ornamental trim bars hugging OUTSIDE the pierced holes along the curved rim (front -Y & back +Y)
for y_sign, y_lbl in [(-1, "Front"), (1, "Back")]:
    for x_sign, x_lbl in [(-1, "L"), (1, "R")]:
        rib_pts = [
            (x_sign * 0.032, y_sign * 0.015, 1.48),
            (x_sign * 0.136, y_sign * 0.020, 1.28),
            (x_sign * 0.254, y_sign * 0.018, 1.02),
            (x_sign * 0.318, y_sign * 0.011, 0.70),
        ]
        make_smooth_tube(
            f"Blade_EngravedRib_{y_lbl}_{x_lbl}", rib_pts, [0.0026, 0.0044, 0.0048, 0.0028], samples_per_seg=5, radial_segs=10
        )


# =========================================================
# 3. REFINED MEDALLION BEZEL & FAITHFUL JOJO REQUIEM BEETLE
# Modeled after the armored Kabutomushi (Japanese Rhinoceros Beetle)
# on the Vento Aureo Requiem Arrow: angular armored pronotum,
# striated tapered elytra, dramatic curved Y-forked horn + lower
# cephalic horn/mandibles, segmented serrated legs with claws,
# compound eyes & clubbed antennae.
# =========================================================
# Front medallion plate
bpy.ops.mesh.primitive_cylinder_add(
    vertices=40, radius=0.128, depth=0.052, location=(0.0, -0.070, 0.905), rotation=(math.pi / 2, 0, 0)
)
med_f = bpy.context.active_object
med_f.scale = (0.86, 1.0, 1.14)
bpy.ops.object.transform_apply(scale=True)
attach(med_f, "Medallion_Seat_Front", smooth=True, bevel_width=0.005, bevel_segments=2)

# Ornate raised oval bezel frame around front medallion
bpy.ops.mesh.primitive_torus_add(
    major_radius=0.128,
    minor_radius=0.010,
    major_segments=44,
    minor_segments=14,
    location=(0.0, -0.094, 0.905),
    rotation=(math.pi / 2, 0, 0),
)
bezel_f = bpy.context.active_object
bezel_f.scale = (0.86, 1.0, 1.14)
bpy.ops.object.transform_apply(scale=True)
attach(bezel_f, "Medallion_Bezel_Front", smooth=True)

# Back balanced medallion plate + raised bezel + central diamond emblem (for 360° spin quality!)
bpy.ops.mesh.primitive_cylinder_add(
    vertices=36, radius=0.118, depth=0.052, location=(0.0, 0.056, 0.905), rotation=(math.pi / 2, 0, 0)
)
med_b = bpy.context.active_object
med_b.scale = (0.88, 1.0, 1.12)
bpy.ops.object.transform_apply(scale=True)
attach(med_b, "Medallion_Boss_Back", smooth=True, bevel_width=0.005, bevel_segments=2)

bpy.ops.mesh.primitive_torus_add(
    major_radius=0.118,
    minor_radius=0.010,
    major_segments=36,
    minor_segments=12,
    location=(0.0, 0.080, 0.905),
    rotation=(math.pi / 2, 0, 0),
)
bezel_b = bpy.context.active_object
bezel_b.scale = (0.88, 1.0, 1.12)
bpy.ops.object.transform_apply(scale=True)
attach(bezel_b, "Medallion_Bezel_Back", smooth=True)

# Back diamond crest stud
bpy.ops.mesh.primitive_cone_add(
    vertices=4, radius1=0.048, radius2=0.004, depth=0.022, location=(0.0, 0.088, 0.905), rotation=(-math.pi / 2, 0, 0)
)
back_gem = bpy.context.active_object
back_gem.scale = (0.85, 1.0, 1.35)
bpy.ops.object.transform_apply(scale=True)
attach(back_gem, "Back_Emblem_Diamond", smooth=False, bevel_width=0.002, bevel_segments=2)


def make_sculpted_elytron(name, side=1):
    """Tapered armored wing shell (elytron) with curved dome & beveled inner suture edge."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()

    # Lofted cross-sections from shoulder (z=0.946) down to pointed rear tip (z=0.768)
    sections = [
        # (z, x_inner, x_outer, y_base, y_dome)
        (0.946, 0.001, 0.056, -0.098, -0.132),
        (0.922, 0.0005, 0.064, -0.096, -0.143),
        (0.884, 0.0005, 0.065, -0.096, -0.147),
        (0.842, 0.0005, 0.056, -0.096, -0.141),
        (0.804, 0.0005, 0.039, -0.096, -0.130),
        (0.774, 0.0005, 0.017, -0.097, -0.115),
    ]
    n_arc = 9
    rings = []
    for (z, xi, xo, yb, yd) in sections:
        ring = []
        # Top curved carapace arc from inner seam to outer edge
        for i in range(n_arc):
            t = i / float(n_arc - 1)
            x = side * (xi + (xo - xi) * t)
            # Solid smooth carapace dome meeting tightly at the center suture
            arch = math.cos(0.5 * math.pi * (t ** 1.35))
            y = yb + (yd - yb) * (0.28 + 0.72 * arch)
            if i == n_arc - 1:
                y = yb - 0.006
            ring.append(bm.verts.new((x, y, z)))
        # Slight under-lip back to inner base for closed solid shell
        ring.append(bm.verts.new((side * xo * 0.92, yb + 0.006, z)))
        ring.append(bm.verts.new((side * xi, yb + 0.006, z)))
        rings.append(ring)

    m = len(rings[0])
    for r in range(len(rings) - 1):
        for c in range(m):
            cn = (c + 1) % m
            if side == 1:
                bm.faces.new([rings[r][c], rings[r][cn], rings[r + 1][cn], rings[r + 1][c]])
            else:
                bm.faces.new([rings[r][cn], rings[r][c], rings[r + 1][c], rings[r + 1][cn]])
    # Cap top and bottom tip
    if side == 1:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    else:
        bm.faces.new(rings[0])
        bm.faces.new(list(reversed(rings[-1])))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return attach(obj, name, smooth=True)


for side, label in [(-1, "L"), (1, "R")]:
    make_sculpted_elytron(f"Beetle_WingShell_{label}", side=side)

    # Raised armored striation ridges running lengthwise along each elytron (signature detail!)
    for r_idx, (xfac, y_off) in enumerate([(0.40, -0.002), (0.72, -0.0015)]):
        rib_pts = [
            (side * (0.008 + 0.044 * xfac), -0.131 + y_off - (0.005 if r_idx == 0 else 0.0), 0.934),
            (side * (0.006 + 0.056 * xfac), -0.143 + y_off - (0.004 if r_idx == 0 else 0.0), 0.884),
            (side * (0.006 + 0.048 * xfac), -0.136 + y_off - (0.003 if r_idx == 0 else 0.0), 0.828),
            (side * (0.005 + 0.024 * xfac), -0.122 + y_off, 0.786),
        ]
        make_smooth_tube(
            f"Beetle_ElytronRidge_{label}_{r_idx+1}", rib_pts, [0.0020, 0.0028, 0.0025, 0.0014], samples_per_seg=4, radial_segs=8
        )

    # Pronounced outer wing flange lip wrapping side rim
    lip_pts = [
        (side * 0.058, -0.104, 0.940),
        (side * 0.066, -0.105, 0.885),
        (side * 0.056, -0.104, 0.832),
        (side * 0.036, -0.102, 0.792),
    ]
    make_smooth_tube(f"Beetle_WingRim_{label}", lip_pts, [0.0036, 0.0042, 0.0034, 0.0020], samples_per_seg=4, radial_segs=8)

# Crisp recessed downward-pointing shield Scutellum nestled right between elytra shoulders
scut_mesh = bpy.data.meshes.new("Beetle_Scutellum")
scut_obj = bpy.data.objects.new("Beetle_Scutellum", scut_mesh)
scene.collection.objects.link(scut_obj)
bm_s = bmesh.new()
sf_pts = [
    bm_s.verts.new((-0.013, -0.132, 0.948)),
    bm_s.verts.new((0.013, -0.132, 0.948)),
    bm_s.verts.new((0.009, -0.135, 0.932)),
    bm_s.verts.new((0.0, -0.136, 0.922)),
    bm_s.verts.new((-0.009, -0.135, 0.932)),
]
sb_pts = [bm_s.verts.new((v.co.x, -0.114, v.co.z)) for v in sf_pts]
bm_s.faces.new(sf_pts)
bm_s.faces.new(list(reversed(sb_pts)))
for i in range(len(sf_pts)):
    j = (i + 1) % len(sf_pts)
    bm_s.faces.new([sf_pts[i], sb_pts[i], sb_pts[j], sf_pts[j]])
bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
bm_s.to_mesh(scut_mesh)
bm_s.free()
attach(scut_obj, "Beetle_Scutellum", smooth=False, bevel_width=0.0018, bevel_segments=2)


# Armored angular Pronotum / Thorax Shield (lofted broad hexagonal armor plate)
def make_armored_pronotum(name):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()
    # (z, half_width, y_base, y_peak, ridge_sharpness)
    slices = [
        (0.940, 0.056, -0.098, -0.137, 0.72),  # Lower collar meeting elytra
        (0.962, 0.072, -0.096, -0.150, 0.80),  # Broad armored shoulders
        (0.988, 0.068, -0.096, -0.151, 0.86),  # Forward sloped carapace
        (1.008, 0.049, -0.098, -0.142, 0.90),  # Taper toward head
        (1.020, 0.030, -0.100, -0.128, 0.92),  # Head collar rim
    ]
    n_arc = 13
    rings = []
    for (z, hw, yb, yp, sh) in slices:
        ring = []
        for i in range(n_arc):
            u = (i / float(n_arc - 1)) * 2.0 - 1.0  # -1..+1
            x = u * hw
            dome = max(0.0, 1.0 - abs(u) ** 1.65)
            # Subtle central dorsal armor crest
            crest = 0.006 * math.exp(-((u * 4.5) ** 2)) * sh
            y = yb + (yp - yb) * dome - crest
            ring.append(bm.verts.new((x, y, z)))
        # Close back side
        ring.append(bm.verts.new((hw * 0.85, yb + 0.006, z)))
        ring.append(bm.verts.new((-hw * 0.85, yb + 0.006, z)))
        rings.append(ring)
    m = len(rings[0])
    for r in range(len(rings) - 1):
        for c in range(m):
            cn = (c + 1) % m
            bm.faces.new([rings[r][c], rings[r][cn], rings[r + 1][cn], rings[r + 1][c]])
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return attach(obj, name, smooth=True)


make_armored_pronotum("Beetle_Pronotum_Armor")

# Raised armored rim hugging the back/bottom edge of the pronotum
collar_pts = [
    (-0.060, -0.118, 0.946),
    (-0.032, -0.136, 0.943),
    (0.0, -0.142, 0.943),
    (0.032, -0.136, 0.943),
    (0.060, -0.118, 0.946),
]
make_smooth_tube("Beetle_Pronotum_Trim", collar_pts, [0.003, 0.0042, 0.0046, 0.0042, 0.003], samples_per_seg=4, radial_segs=8)

# Armored angular Head Shield (Clypeus)
bpy.ops.mesh.primitive_cylinder_add(
    vertices=8, radius=0.033, depth=0.030, location=(0.0, -0.116, 1.024), rotation=(0.35, 0.0, math.pi / 8.0)
)
bhead = bpy.context.active_object
bhead.scale = (1.12, 0.92, 0.85)
bpy.ops.object.transform_apply(scale=True)
attach(bhead, "Beetle_Head_Armor", smooth=True, bevel_width=0.003, bevel_segments=2)

# Compound eyes + delicate segmented curved antennae
for side, slbl in [(-1, "L"), (1, "R")]:
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=14, ring_count=10, radius=0.011, location=(side * 0.031, -0.120, 1.022)
    )
    attach(bpy.context.active_object, f"Beetle_Eye_{slbl}", smooth=True)

    ant_pts = [
        (side * 0.026, -0.125, 1.032),
        (side * 0.048, -0.134, 1.044),
        (side * 0.064, -0.131, 1.060),
    ]
    make_smooth_tube(f"Beetle_Antenna_{slbl}", ant_pts, [0.0032, 0.0024, 0.0038], samples_per_seg=4, radial_segs=8)

    # Fierce curved pincer mandibles framing lower horn base
    mand_pts = [
        (side * 0.018, -0.128, 1.034),
        (side * 0.028, -0.144, 1.050),
        (side * 0.016, -0.150, 1.066),
    ]
    make_smooth_tube(f"Beetle_Mandible_{slbl}", mand_pts, [0.0055, 0.0040, 0.0014], samples_per_seg=4, radial_segs=8)

# Dramatic Iconic Requiem Rhinoceros Horn: thick ribbed base, sweeping arc, sharp wide Y-forked crest!
horn_pts = [
    (0.0, -0.118, 1.024),
    (0.0, -0.148, 1.060),
    (0.0, -0.162, 1.114),
    (0.0, -0.145, 1.174),
    (0.0, -0.116, 1.224),
]
make_smooth_tube("Beetle_Horn_Main", horn_pts, [0.025, 0.019, 0.014, 0.011, 0.008], samples_per_seg=6, radial_segs=16)

# Secondary smaller upper-thoracic horn right behind the main horn (classic Kabutomushi profile!)
sec_horn_pts = [
    (0.0, -0.142, 0.992),
    (0.0, -0.164, 1.022),
    (0.0, -0.168, 1.048),
]
make_smooth_tube("Beetle_Thorax_Horn", sec_horn_pts, [0.014, 0.009, 0.0038], samples_per_seg=4, radial_segs=12)

# Smooth saddle node blending main horn shaft seamlessly into Y-fork crown
bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.0092, location=(0.0, -0.116, 1.222))
attach(bpy.context.active_object, "Beetle_HornFork_Node", smooth=True)

# Wide sharp Y-forked crown tines at tip of the Requiem horn
for side, slbl in [(-1, "L"), (1, "R")]:
    prong_pts = [
        (0.0, -0.116, 1.219),
        (side * 0.018, -0.112, 1.242),
        (side * 0.036, -0.106, 1.262),
        (side * 0.045, -0.102, 1.272),
    ]
    make_smooth_tube(f"Beetle_HornFork_{slbl}", prong_pts, [0.0086, 0.0066, 0.0040, 0.0014], samples_per_seg=4, radial_segs=10)

    # Outer secondary side barb on each fork tine for extra JoJo anime crispness
    tine_pts = [
        (side * 0.022, -0.115, 1.244),
        (side * 0.028, -0.122, 1.258),
    ]
    make_smooth_tube(f"Beetle_HornBarb_{slbl}", tine_pts, [0.0038, 0.0014], samples_per_seg=2, radial_segs=8)

# 6 Articulated Armored Beetle Legs (Coxa -> Femur -> Knee -> Spined Tibia -> Forked Claw gripping bezel)
for side, slabel in [(-1, "L"), (1, "R")]:
    leg_specs = [
        (
            "Front",
            [
                (side * 0.056, -0.108, 0.992),   # Shoulder coxa
                (side * 0.094, -0.118, 1.010),   # Knee femur peak
            ],
            [
                (side * 0.094, -0.118, 1.010),   # Knee
                (side * 0.124, -0.116, 1.042),   # Tibia shaft
                (side * 0.136, -0.102, 1.072),   # Tarsus clinging tip
            ],
            (side * 0.109, -0.120, 1.028),       # Tibial spine anchor
            (side * 0.122, -0.124, 1.022),       # Outer spike tip
        ),
        (
            "Mid",
            [
                (side * 0.064, -0.108, 0.922),
                (side * 0.104, -0.120, 0.932),
            ],
            [
                (side * 0.104, -0.120, 0.932),
                (side * 0.134, -0.114, 0.908),
                (side * 0.144, -0.096, 0.876),
            ],
            (side * 0.122, -0.119, 0.919),
            (side * 0.136, -0.122, 0.924),
        ),
        (
            "Rear",
            [
                (side * 0.054, -0.106, 0.840),
                (side * 0.092, -0.118, 0.822),
            ],
            [
                (side * 0.092, -0.118, 0.822),
                (side * 0.118, -0.112, 0.786),
                (side * 0.118, -0.095, 0.748),
            ],
            (side * 0.108, -0.117, 0.802),
            (side * 0.124, -0.120, 0.798),
        ),
    ]
    for lname, femur_pts, tibia_pts, sp_a, sp_b in leg_specs:
        # Thicker muscular armored femur
        make_smooth_tube(
            f"Beetle_Femur_{slabel}_{lname}", femur_pts, [0.0135, 0.0105], samples_per_seg=4, radial_segs=12
        )
        # Angular articulated knee joint bead
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.0105, location=femur_pts[-1])
        attach(bpy.context.active_object, f"Beetle_Knee_{slabel}_{lname}", smooth=True)
        # Slender spiked tibia tapering into gripping tarsus
        make_smooth_tube(
            f"Beetle_Tibia_{slabel}_{lname}", tibia_pts, [0.0095, 0.0068, 0.0028], samples_per_seg=4, radial_segs=10
        )
        # Signature tibial spur/spine projecting off leg segment
        make_smooth_tube(
            f"Beetle_LegSpine_{slabel}_{lname}", [sp_a, sp_b], [0.0042, 0.0012], samples_per_seg=2, radial_segs=8
        )
        # Tiny split clinging claw at leg tip
        tip = tibia_pts[-1]
        for c_off, c_lbl in [(-0.006, "A"), (0.006, "B")]:
            claw_end = (tip[0] + side * 0.004, tip[1] + 0.008, tip[2] + c_off)
            make_smooth_tube(
                f"Beetle_Claw_{slabel}_{lname}_{c_lbl}", [tip, claw_end], [0.0026, 0.0009], samples_per_seg=2, radial_segs=6
            )


# =========================================================
# 4. REFINED FEATHERED FLETCHING VANES (NOTCHES + QUILL + RIBS)
# =========================================================
for idx, deg in enumerate([0, 120, 240]):
    ang = math.radians(deg)
    mesh = bpy.data.meshes.new(f"Fletching_Vane_{idx+1}")
    obj = bpy.data.objects.new(f"Fletching_Vane_{idx+1}", mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()

    # Swept feather contour with slender, angled bird-feather split notches
    fin_xz = [
        (0.034, -0.785),
        (0.090, -0.858),
        (0.145, -0.945),
        (0.168, -0.992),
        (0.132, -0.980),  # Slender swept notch 1
        (0.184, -1.045),
        (0.208, -1.115),
        (0.214, -1.148),
        (0.172, -1.132),  # Slender swept notch 2
        (0.202, -1.198),
        (0.184, -1.262),
        (0.155, -1.285),
        (0.102, -1.238),
        (0.034, -1.260),
    ]
    t_inner = 0.013
    t_outer = 0.0035
    front = [bm.verts.new((x, -(t_inner if x < 0.07 else t_outer), z)) for (x, z) in fin_xz]
    back = [bm.verts.new((x, (t_inner if x < 0.07 else t_outer), z)) for (x, z) in fin_xz]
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
    attach(obj, f"Fletching_Vane_{idx+1}", smooth=False, bevel_width=0.0018, bevel_segments=2)

    # Raised metallic quill spine blended seamlessly inside vane root
    c, s = math.cos(ang), math.sin(ang)
    quill_pts = [
        (0.041 * c, 0.041 * s, -0.798),
        (0.046 * c, 0.046 * s, -1.020),
        (0.041 * c, 0.041 * s, -1.252),
    ]
    make_smooth_tube(f"Fletching_Quill_{idx+1}", quill_pts, [0.005, 0.0068, 0.0045], samples_per_seg=4, radial_segs=10, cap_round=False)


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
print("=== REFINE AUDIT: STAND ARROW STEP 3 ===")
print(f"Parts count : {len(parts)}")
print(f"Total verts : {total_verts}")
print(f"Total polys : {total_polys}")
print(f"Dimensions  : W={dims.x:.3f} x D={dims.y:.3f} x H={dims.z:.3f}")
print(f"Center      : ({center.x:.3f}, {center.y:.3f}, {center.z:.3f})")

# =========================================================
# 6. CLAY REFINE LIGHTING & 4 DETAIL QA RENDERS
# =========================================================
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


add_area_light("Key_Light", (3.6, -4.0, 2.8), (0, 0, 0.1), 380.0, 2.2, (1.0, 0.99, 0.96))
add_area_light("Fill_Light", (-3.8, -2.8, 0.4), (0, 0, 0.0), 130.0, 3.4, (0.88, 0.93, 1.0))
add_area_light("Rim_Light", (-1.5, 4.2, 2.4), (0, 0, 0.2), 320.0, 2.0, (0.96, 0.98, 1.0))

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
render_view("02_three_quarter.png", (2.8, -4.1, 1.45), (0.0, 0.0, 0.05), ortho=False, lens=52.0)
render_view("03_beetle_socket_closeup.png", (0.58, -1.25, 1.06), (0.0, -0.09, 0.96 + z_shift), ortho=False, lens=72.0)
render_view("04_fletching_back_closeup.png", (1.20, 1.55, -0.82), (0.0, 0.0, -1.06 + z_shift), ortho=False, lens=65.0)
render_view("05_back_crest_closeup.png", (-0.65, 1.48, 1.05), (0.0, 0.05, 0.90 + z_shift), ortho=False, lens=68.0)
render_view("06_beetle_side_profile.png", (1.15, -0.18, 1.04 + z_shift), (0.0, -0.10, 0.98 + z_shift), ortho=False, lens=72.0)
print("=== DONE STEP 3 REFINE ===")
