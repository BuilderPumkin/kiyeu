import os
import math
import bpy
import bmesh
from mathutils import Vector

# =========================================================
# MODEL 5 — ARCANE TAROT RING (CHAPTER II CAROUSEL STAGE)
# Steps 1->5 complete build:
#   - Stepped dark obsidian steel outer ring (R: 1.48..1.62)
#   - Slender inner golden ring (R: 1.06..1.15)
#   - 5-pointed beveled golden chord pentagon frame
#   - 5 Stand Arcana Station Nodes (72° apart) with JoJo 4-point
#     star finials & luminous crystal cabochons
#   - 25 astronomical degree ticks
# Saves step3_refine, step4_materials, step5_polish .blends
# and renders Clay, PBR, Grayscale, and Tilted Space Stage views.
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SCENE_3 = os.path.join(PIPELINE_DIR, "blender", "scenes", "arcane_ring_step3_refine.blend")
SCENE_4 = os.path.join(PIPELINE_DIR, "blender", "scenes", "arcane_ring_step4_materials.blend")
SCENE_5 = os.path.join(PIPELINE_DIR, "blender", "scenes", "arcane_ring_step5_polish.blend")
RENDER_3 = os.path.join(PIPELINE_DIR, "renders", "step3-refine")
RENDER_4 = os.path.join(PIPELINE_DIR, "renders", "step4-materials")
RENDER_5 = os.path.join(PIPELINE_DIR, "renders", "step5-polish")
for d in [os.path.dirname(SCENE_3), RENDER_3, RENDER_4, RENDER_5]:
    os.makedirs(d, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def srgb_to_linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    r = srgb_to_linear(int(h[0:2], 16) / 255.0)
    g = srgb_to_linear(int(h[2:4], 16) / 255.0)
    b = srgb_to_linear(int(h[4:6], 16) / 255.0)
    return (r, g, b, alpha)


clay_mat = bpy.data.materials.new(name="MAT_ClayRefine")
clay_mat.use_nodes = True
bsdf_c = clay_mat.node_tree.nodes.get("Principled BSDF")
if bsdf_c:
    bsdf_c.inputs["Base Color"].default_value = (0.25, 0.25, 0.258, 1.0)
    bsdf_c.inputs["Roughness"].default_value = 0.42

root = bpy.data.objects.new("ArcaneRing_Root", None)
scene.collection.objects.link(root)
parts = []


def attach(obj, name, smooth=False, bevel_w=0.0):
    obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(clay_mat)
    if bevel_w > 0.0:
        mod = obj.modifiers.new(name="Bevel", type="BEVEL")
        mod.width = bevel_w
        mod.segments = 2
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


def make_profile_ring(name, profile_ry, segments=88, smooth=True):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bm = bmesh.new()
    m = len(profile_ry)
    rings = []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        ca, sa = math.cos(ang), math.sin(ang)
        rings.append([bm.verts.new((r * ca, y, r * sa)) for (r, y) in profile_ry])
    for i in range(segments):
        inext = (i + 1) % segments
        for k in range(m):
            kn = (k + 1) % m
            bm.faces.new([rings[i][k], rings[inext][k], rings[inext][kn], rings[i][kn]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return attach(obj, name, smooth=smooth)


def make_extruded_xz(name, pts_xz, half_y, location=(0, 0, 0), rotation=(0, 0, 0), bevel_w=0.0022):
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
    return attach(obj, name, smooth=False, bevel_w=bevel_w)


# =========================================================
# 1. GEOMETRY BUILD (STEP 3 REFINE)
# =========================================================
# Outer Stepped Ring (R: 1.48 .. 1.62)
outer_prof = [
    (1.48, -0.022),
    (1.50, -0.036),
    (1.60, -0.036),
    (1.62, -0.020),
    (1.62, 0.020),
    (1.60, 0.036),
    (1.50, 0.036),
    (1.48, 0.022),
]
make_profile_ring("Arcane_Outer_Ring", outer_prof, segments=96, smooth=True)

# Dual raised gold trim toruses on outer ring
for y_s, lbl in [(-0.037, "Front"), (0.037, "Back")]:
    bpy.ops.mesh.primitive_torus_add(
        major_radius=1.55, minor_radius=0.007, major_segments=96, minor_segments=10, location=(0, y_s, 0), rotation=(math.pi / 2, 0, 0)
    )
    attach(bpy.context.active_object, f"Arcane_OuterTrim_{lbl}", smooth=True)

# Inner Slender Ring (R: 1.08 .. 1.15)
inner_prof = [
    (1.08, -0.016),
    (1.095, -0.024),
    (1.135, -0.024),
    (1.15, -0.016),
    (1.15, 0.016),
    (1.135, 0.024),
    (1.095, 0.024),
    (1.08, 0.016),
]
make_profile_ring("Arcane_Inner_Ring", inner_prof, segments=84, smooth=True)

# 5-Pointed Arcane Star / Pentagon Chord Frame connecting the 5 Stand nodes (72° apart)
r_star = 1.50
for i in range(5):
    a0 = math.radians(i * 72.0)
    a1 = math.radians(((i + 2) % 5) * 72.0)  # Pentagram star chord!
    p0 = Vector((r_star * math.sin(a0), 0.0, r_star * math.cos(a0)))
    p1 = Vector((r_star * math.sin(a1), 0.0, r_star * math.cos(a1)))
    mid = (p0 + p1) * 0.5
    vec = p1 - p0
    length = vec.length
    ang = math.atan2(vec.x, vec.z)
    chord_pts = [(-0.014, -length * 0.5), (0.014, -length * 0.5), (0.014, length * 0.5), (-0.014, length * 0.5)]
    make_extruded_xz(
        f"Arcane_StarChord_{i+1}",
        chord_pts,
        half_y=0.012,
        location=(mid.x, 0.0, mid.z),
        rotation=(0.0, ang, 0.0),
        bevel_w=0.0018,
    )

# 5 Stand Arcana Station Nodes (72° apart) with JoJo 4-point star finials & glowing gems
node_pts = [(-0.068, -0.095), (0.068, -0.095), (0.082, 0.0), (0.045, 0.095), (0.0, 0.145), (-0.045, 0.095), (-0.082, 0.0)]
for i in range(5):
    ang = math.radians(i * 72.0)
    r_n = 1.55
    make_extruded_xz(
        f"Arcane_Node_{i+1}",
        node_pts,
        half_y=0.046,
        location=(r_n * math.sin(ang), 0.0, r_n * math.cos(ang)),
        rotation=(0.0, -ang, 0.0),
        bevel_w=0.0026,
    )
    for y_s, lbl in [(-1, "Front"), (1, "Back")]:
        bpy.ops.mesh.primitive_cone_add(
            vertices=4,
            radius1=0.032,
            radius2=0.004,
            depth=0.020,
            location=(r_n * math.sin(ang), y_s * 0.052, r_n * math.cos(ang)),
            rotation=(y_s * math.pi / 2, -ang, 0.0),
        )
        attach(bpy.context.active_object, f"Arcane_NodeGem_{i+1}_{lbl}", smooth=False, bevel_w=0.0016)

# 25 Astronomical Degree Ticks (every 12°, skipping 72° multiples)
tick_pts = [(-0.011, -0.038), (0.011, -0.038), (0.009, 0.038), (-0.009, 0.038)]
for idx in range(30):
    deg = idx * 12.0
    if deg % 72 == 0:
        continue
    ang = math.radians(deg)
    make_extruded_xz(
        f"Arcane_Tick_{idx+1}",
        tick_pts,
        half_y=0.040,
        location=(1.55 * math.sin(ang), 0.0, 1.55 * math.cos(ang)),
        rotation=(0.0, -ang, 0.0),
        bevel_w=0.0015,
    )

bpy.context.view_layer.update()
print(f"=== ARCANE RING AUDIT: {len(parts)} parts, {sum(len(o.data.polys if hasattr(o.data,'polys') else o.data.polygons) for o in parts)} polys ===")

# Setup lighting & camera for Step 3 Clay Render
world = bpy.data.worlds.new("Arcane_World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value = (0.038, 0.040, 0.054, 1.0)
    bg.inputs["Strength"].default_value = 1.0


def add_area_light(name, location, target, energy, size, hex_col="#FFFFFF"):
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.energy = energy
    ldata.size = size
    ldata.color = hex_rgba(hex_col)[:3]
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    scene.collection.objects.link(lobj)
    lobj.location = location
    direction = Vector(target) - Vector(location)
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lobj


add_area_light("Key_Light", (3.6, -4.4, 2.8), (0, 0, 0), 340.0, 2.6, "#FFF3DC")
add_area_light("Fill_Light", (-3.8, -2.8, 0.5), (0, 0, 0), 150.0, 3.6, "#A8BEFF")
add_area_light("Rim_Light", (-1.8, 4.2, 2.2), (0, 0, 0), 280.0, 2.4, "#FFE7BA")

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

bpy.ops.wm.save_as_mainfile(filepath=SCENE_3)


def render_to(folder, filename, location, target, ortho=False, ortho_scale=3.75, lens=48.0):
    cam_data.type = "ORTHO" if ortho else "PERSP"
    cam_data.ortho_scale = ortho_scale
    cam_data.lens = lens
    cam_obj.location = location
    direction = Vector(target) - Vector(location)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    out_path = os.path.join(folder, filename)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"Rendered: {out_path}")


render_to(RENDER_3, "arcane_01_front_clay.png", (0.0, -6.0, 0.0), (0, 0, 0), ortho=True, ortho_scale=3.75)

# =========================================================
# 2. STEP 4 PBR MATERIALS + STEP 5 SPACE POLISH
# =========================================================
def make_metal(name, hex_l, hex_d, metallic=0.95, r_min=0.16, r_max=0.28):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 90.0
    noise.inputs["Detail"].default_value = 6.0
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.28
    cr.color_ramp.elements[0].color = hex_rgba(hex_d)
    cr.color_ramp.elements[1].position = 0.78
    cr.color_ramp.elements[1].color = hex_rgba(hex_l)
    rr = nt.nodes.new("ShaderNodeValToRGB")
    rr.color_ramp.elements[0].position = 0.25
    rr.color_ramp.elements[0].color = (r_min, r_min, r_min, 1.0)
    rr.color_ramp.elements[1].position = 0.80
    rr.color_ramp.elements[1].color = (r_max, r_max, r_max, 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.015
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(noise.outputs["Fac"], rr.inputs["Fac"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(rr.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


mat_steel = make_metal("MAT_Arcane_Obsidian_Steel", "#3B4261", "#222638", metallic=0.92, r_min=0.24, r_max=0.34)
mat_gold = make_metal("MAT_Arcane_Antique_Gold", "#F5D780", "#C89835", metallic=0.97, r_min=0.14, r_max=0.24)
mat_gem = bpy.data.materials.new(name="MAT_Arcane_Stand_Gem")
mat_gem.use_nodes = True
bsdf_g = mat_gem.node_tree.nodes.get("Principled BSDF")
if bsdf_g:
    bsdf_g.inputs["Base Color"].default_value = hex_rgba("#FFB84D")
    bsdf_g.inputs["Roughness"].default_value = 0.06
    bsdf_g.inputs["Emission Color"].default_value = hex_rgba("#FFAE33")
    bsdf_g.inputs["Emission Strength"].default_value = 1.6

for obj in parts:
    obj.data.materials.clear()
    if "_NodeGem_" in obj.name:
        obj.data.materials.append(mat_gem)
    elif obj.name == "Arcane_Outer_Ring":
        obj.data.materials.append(mat_steel)
    else:
        obj.data.materials.append(mat_gold)

# Sparse cosmic starfield world + IBL
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_tc = wn.new("ShaderNodeTexCoord")
w_sep = wn.new("ShaderNodeSeparateXYZ")
w_ramp = wn.new("ShaderNodeValToRGB")
w_ramp.color_ramp.elements[0].position = 0.0
w_ramp.color_ramp.elements[0].color = hex_rgba("#0B0D18")
e1 = w_ramp.color_ramp.elements.new(0.46)
e1.color = hex_rgba("#2E2A4A")
e2 = w_ramp.color_ramp.elements.new(0.56)
e2.color = hex_rgba("#5C462C")
w_ramp.color_ramp.elements[3].position = 1.0
w_ramp.color_ramp.elements[3].color = hex_rgba("#12162A")
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
w_sp = wn.new("ShaderNodeBackground")
w_vor = wn.new("ShaderNodeTexVoronoi")
w_vor.inputs["Scale"].default_value = 95.0
w_st = wn.new("ShaderNodeValToRGB")
w_st.color_ramp.elements[0].position = 0.0
w_st.color_ramp.elements[0].color = hex_rgba("#D8DFEE")
w_st.color_ramp.elements[1].position = 0.055
w_st.color_ramp.elements[1].color = hex_rgba("#06060B")
w_sp.inputs["Strength"].default_value = 1.0
w_bg.inputs["Strength"].default_value = 1.0
wl.new(w_tc.outputs["Generated"], w_sep.inputs["Vector"])
wl.new(w_sep.outputs["Z"], w_ramp.inputs["Fac"])
wl.new(w_ramp.outputs["Color"], w_bg.inputs["Color"])
wl.new(w_tc.outputs["Generated"], w_vor.inputs["Vector"])
wl.new(w_vor.outputs["Distance"], w_st.inputs["Fac"])
wl.new(w_st.outputs["Color"], w_sp.inputs["Color"])
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg.outputs["Background"], w_mix.inputs[1])
wl.new(w_sp.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

bpy.ops.wm.save_as_mainfile(filepath=SCENE_4)
bpy.ops.wm.save_as_mainfile(filepath=SCENE_5)

render_to(RENDER_4, "arcane_01_front_pbr.png", (0.0, -6.0, 0.0), (0, 0, 0), ortho=True, ortho_scale=3.75)

# Step 5 Tilted Carousel Stage Perspective Preview
root.rotation_euler = (math.radians(52), 0.0, math.radians(18))
render_to(RENDER_5, "arcane_02_tilted_stage_space.png", (0.0, -4.6, 1.45), (0, 0, 0), ortho=False, lens=45.0)
print("=== DONE ARCANE RING COMPLETE ===")
