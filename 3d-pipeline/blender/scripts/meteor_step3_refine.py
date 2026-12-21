import os
import math
import random
import bpy
import bmesh
from mathutils import Vector

# =========================================================
# MODEL 3 — STEPS 1->3: METEORITE SHARDS (REFINED CLAY)
# Sculpted craggy obsidian meteorite shards with real concave
# fracture valleys, crystalline ore clusters emerging from rock
# sockets, chiseled bevels, and 6 orbiting splinter fragments.
# Neutral clay gray (#8C8C8C), stops at Step 3 (Refinement).
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SCENE_OUT = os.path.join(PIPELINE_DIR, "blender", "scenes", "meteor_step3_refine.blend")
RENDER_DIR = os.path.join(PIPELINE_DIR, "renders", "step3-refine")
os.makedirs(os.path.dirname(SCENE_OUT), exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

clay_mat = bpy.data.materials.new(name="MAT_ClayRefine")
clay_mat.use_nodes = True
bsdf = clay_mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.24, 0.24, 0.25, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.44
    bsdf.inputs["Metallic"].default_value = 0.0

root = bpy.data.objects.new("Meteorite_Root", None)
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
        mod.angle_limit = math.radians(32.0)
        mod.use_clamp_overlap = True
        mod.miter_outer = "MITER_ARC"
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    obj.parent = root
    parts.append(obj)
    return obj


def rock_displacement(p_unit, seed):
    """Aggressive angular Voronoi-like stepped fracture displacement + deep fissure clefts."""
    # Stepped angular facets & deep crags (not smooth potato/almond!)
    r1 = abs(math.sin(p_unit.x * 3.1 + p_unit.z * 2.2 + seed))
    r2 = abs(math.cos(p_unit.y * 3.6 - p_unit.z * 2.7 + seed * 1.7))
    r3 = math.sin(p_unit.x * 6.0 - p_unit.y * 5.1 + seed * 0.6)
    crag = math.floor((r1 * 0.55 + r2 * 0.45) * 4.0) / 4.0
    fissure = math.exp(-((p_unit.x * 0.72 + p_unit.y * 0.58 + 0.18 * math.sin(p_unit.z * 3.2 + seed)) * 4.8) ** 2)
    return 0.72 + 0.42 * crag + 0.14 * r3 - 0.28 * fissure


def make_craggy_meteor_shard(name, seed, scale_xyz, location, rotation, subdivisions=3):
    """
    Create a jagged, angular meteorite shard with stepped basalt fractures
    and bold hexagonal ore-crystal clusters emerging from the fissure valley.
    """
    rng = random.Random(seed)

    # 1. Craggy Obsidian Meteorite Rock Body
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=0.38)

    fissure_verts = []
    for v in bm.verts:
        p = v.co.copy()
        u = p.normalized()
        disp = rock_displacement(u, seed)
        # Asymmetric jagged spire taper (top sharper, base heavier/broader)
        taper = 1.15 - 0.52 * ((max(0.0, u.z)) ** 1.35) - 0.22 * ((max(0.0, -u.z)) ** 1.5)
        v.co = Vector((
            u.x * 0.38 * disp * taper * scale_xyz[0],
            u.y * 0.38 * disp * taper * scale_xyz[1],
            u.z * 0.42 * (0.85 + 0.28 * disp) * scale_xyz[2],
        ))
        fissure_val = abs(u.x * 0.72 + u.y * 0.58 + 0.18 * math.sin(u.z * 3.2 + seed))
        if (fissure_val < 0.22 or (u.y < -0.55 and abs(u.x) < 0.35)) and abs(u.z) < 0.65:
            fissure_verts.append((v.co.copy(), u.copy()))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj.location = location
    obj.rotation_euler = rotation
    attach(obj, name, smooth=False, bevel_w=0.0032, bevel_seg=1)

    # 2. Bold Sculpted Hexagonal Stand-Ore Crystal Clusters rooted inside the fissure valley
    if fissure_verts:
        fissure_verts.sort(key=lambda item: item[0].z)
        if "Hero" in name:
            picks = [
                fissure_verts[len(fissure_verts) // 5],
                fissure_verts[(len(fissure_verts) * 2) // 5],
                fissure_verts[(len(fissure_verts) * 3) // 5],
                fissure_verts[(len(fissure_verts) * 4) // 5],
            ]
        else:
            # Just 2 tasteful smaller ore clusters on each flanking shard
            picks = [
                fissure_verts[len(fissure_verts) // 3],
                fissure_verts[(len(fissure_verts) * 2) // 3],
            ]
        for c_idx, (pos, nrm) in enumerate(picks):
            for sub in range(3):
                rad = rng.uniform(0.036, 0.058)
                h = rng.uniform(0.14, 0.24)
                c_pos = pos - nrm * 0.04 + Vector((rng.uniform(-0.025, 0.025), rng.uniform(-0.025, 0.025), rng.uniform(-0.025, 0.025)))
                tilt_dir = (nrm + Vector((rng.uniform(-0.42, 0.42), rng.uniform(-0.42, 0.42), rng.uniform(0.05, 0.45)))).normalized()

                c_mesh = bpy.data.meshes.new(f"{name}_OreCrystal_{c_idx}_{sub}")
                c_obj = bpy.data.objects.new(f"{name}_OreCrystal_{c_idx}_{sub}", c_mesh)
                scene.collection.objects.link(c_obj)
                bm_c = bmesh.new()
                bmesh.ops.create_cone(
                    bm_c,
                    cap_ends=True,
                    cap_tris=False,
                    segments=6,
                    radius1=rad,
                    radius2=rad * 0.68,
                    depth=h * 0.65,
                )
                top_verts = [v for v in bm_c.verts if v.co.z > 0]
                tip_v = bm_c.verts.new((0.0, 0.0, h * 0.65 * 0.5 + h * 0.35))
                top_faces = [f for f in bm_c.faces if all(v in top_verts for v in f.verts)]
                for tf in top_faces:
                    bm_c.faces.remove(tf)
                top_sorted = sorted(top_verts, key=lambda v: math.atan2(v.co.y, v.co.x))
                for i in range(len(top_sorted)):
                    j = (i + 1) % len(top_sorted)
                    bm_c.faces.new([top_sorted[i], top_sorted[j], tip_v])
                bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
                bm_c.to_mesh(c_mesh)
                bm_c.free()

                c_obj.location = c_pos + tilt_dir * (h * 0.34)
                c_obj.rotation_euler = tilt_dir.to_track_quat("Z", "Y").to_euler()
                c_obj.parent = obj
                attach(c_obj, f"{name}_OreCrystal_{c_idx}_{sub}", smooth=False, bevel_w=0.0018, bevel_seg=1)

    return obj


# =========================================================
# 1. BUILD 3 CRAGGY METEORITE SHARDS + 6 ORBITING SPLINTERS
# =========================================================
make_craggy_meteor_shard(
    "Meteor_Shard_Hero",
    seed=11,
    scale_xyz=(0.86, 0.76, 1.72),
    location=(0.0, 0.0, 0.04),
    rotation=(math.radians(10), math.radians(-14), math.radians(16)),
    subdivisions=3,
)

make_craggy_meteor_shard(
    "Meteor_Shard_Left",
    seed=27,
    scale_xyz=(0.64, 0.56, 1.24),
    location=(-0.78, 0.24, -0.22),
    rotation=(math.radians(-16), math.radians(24), math.radians(-28)),
    subdivisions=3,
)

make_craggy_meteor_shard(
    "Meteor_Shard_Right",
    seed=43,
    scale_xyz=(0.58, 0.52, 1.12),
    location=(0.78, -0.20, 0.22),
    rotation=(math.radians(20), math.radians(-26), math.radians(36)),
    subdivisions=3,
)

# 6 Orbiting Jagged Splinters (well-spaced around the 3 primary shards, zero overlap)
splinter_configs = [
    (101, 0.095, (-0.54, -0.40, 0.68)),
    (102, 0.080, (0.52, 0.36, -0.62)),
    (103, 0.072, (-1.04, -0.24, 0.40)),
    (104, 0.090, (1.06, 0.28, -0.34)),
    (105, 0.068, (0.12, -0.48, -0.88)),
    (106, 0.075, (-0.28, 0.46, 0.90)),
]
for idx, (sd, rad, loc) in enumerate(splinter_configs):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rad, location=loc)
    sp = bpy.context.active_object
    sp.scale = (0.72, 1.12, 1.48)
    sp.rotation_euler = (sd * 0.4, sd * 0.7, sd * 0.2)
    bpy.ops.object.transform_apply(scale=True)
    attach(sp, f"Meteor_Splinter_{idx+1}", smooth=False, bevel_w=0.0018, bevel_seg=1)

# =========================================================
# 2. AUDIT & 4 DETAIL QA RENDERS
# =========================================================
bpy.context.view_layer.update()
total_verts = sum(len(o.data.vertices) for o in parts)
total_polys = sum(len(o.data.polygons) for o in parts)
print("=== REFINE AUDIT: METEORITE SHARDS STEP 3 ===")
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


add_area_light("Key_Light", (3.2, -3.6, 2.5), (0, 0, 0), 330.0, 2.2, (1.0, 0.99, 0.96))
add_area_light("Fill_Light", (-3.5, -2.4, 0.4), (0, 0, 0), 130.0, 3.2, (0.88, 0.93, 1.0))
add_area_light("Rim_Light", (-1.5, 3.8, 2.0), (0, 0, 0), 280.0, 2.0, (0.96, 0.98, 1.0))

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


def render_view(filename, location, target, ortho=True, ortho_scale=2.55, lens=50.0):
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


render_view("meteor_01_front.png", (0.0, -4.8, 0.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=2.55)
render_view("meteor_02_side.png", (4.8, 0.0, 0.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=2.55)
render_view("meteor_03_three_quarter.png", (2.5, -3.4, 1.35), (0.0, 0.0, 0.0), ortho=False, lens=50.0)
render_view("meteor_04_fissure_closeup.png", (0.58, -1.38, 0.25), (0.0, 0.0, 0.04), ortho=False, lens=65.0)
print("=== DONE METEORITE STEP 3 REFINE ===")
