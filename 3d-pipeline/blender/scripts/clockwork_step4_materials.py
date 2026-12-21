import os
import bpy
from mathutils import Vector

# =========================================================
# MODEL 2 — STEP 4: CLOCKWORK ASTROLABE — PBR MATERIALS
# Opens locked Step 3 geometry (clockwork_step3_refine.blend),
# applies 7-tier astronomical PBR materials (blued gunmetal steel,
# antique gold, brushed platinum silver, aged bronze, and Over Heaven
# sapphire Chronos crystal), then renders 4 PBR + 1 Grayscale check.
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SCENE_IN = os.path.join(PIPELINE_DIR, "blender", "scenes", "clockwork_step3_refine.blend")
SCENE_OUT = os.path.join(PIPELINE_DIR, "blender", "scenes", "clockwork_step4_materials.blend")
RENDER_DIR = os.path.join(PIPELINE_DIR, "renders", "step4-materials")
os.makedirs(RENDER_DIR, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=SCENE_IN)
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


def make_procedural_metal(name, hex_light, hex_dark, metallic=0.95, rough_min=0.18, rough_max=0.32, noise_scale=85.0, bump_str=0.018):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.28
    cr.color_ramp.elements[0].color = hex_rgba(hex_dark)
    cr.color_ramp.elements[1].position = 0.78
    cr.color_ramp.elements[1].color = hex_rgba(hex_light)

    rr = nt.nodes.new("ShaderNodeValToRGB")
    rr.color_ramp.elements[0].position = 0.25
    rr.color_ramp.elements[0].color = (rough_min, rough_min, rough_min, 1.0)
    rr.color_ramp.elements[1].position = 0.80
    rr.color_ramp.elements[1].color = (rough_max, rough_max, rough_max, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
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


def make_crystal_material(name, base_hex, emit_hex, emit_strength=0.45):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = hex_rgba(base_hex)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.05
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.45
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.77
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.02
    bsdf.inputs["Emission Color"].default_value = hex_rgba(emit_hex)
    bsdf.inputs["Emission Strength"].default_value = emit_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# 1. Define 7-Tier Astronomical Clockwork Materials
mat_celestial_steel = make_procedural_metal(
    "MAT_Celestial_Obsidian_Steel", "#3B4261", "#222638", metallic=0.92, rough_min=0.24, rough_max=0.35, noise_scale=88.0, bump_str=0.020
)
mat_antique_gold = make_procedural_metal(
    "MAT_Antique_Gold_Dial", "#F2D074", "#C79836", metallic=0.96, rough_min=0.17, rough_max=0.27, noise_scale=90.0, bump_str=0.016
)
mat_platinum_silver = make_procedural_metal(
    "MAT_Satin_Silver_Platinum", "#D8DFEB", "#9DA7BA", metallic=0.96, rough_min=0.18, rough_max=0.28, noise_scale=95.0, bump_str=0.014
)
mat_royal_gold = make_procedural_metal(
    "MAT_Royal_Gold_Gear", "#FFE694", "#D4A137", metallic=0.97, rough_min=0.14, rough_max=0.22, noise_scale=105.0, bump_str=0.014
)
mat_aged_bronze = make_procedural_metal(
    "MAT_Aged_Bronze_Hub", "#6E4F26", "#422C12", metallic=0.90, rough_min=0.28, rough_max=0.38, noise_scale=95.0, bump_str=0.022
)
mat_polished_hands = make_procedural_metal(
    "MAT_Polished_Gold_Hands", "#FFF1BA", "#E8BA4E", metallic=0.98, rough_min=0.11, rough_max=0.18, noise_scale=110.0, bump_str=0.010
)
mat_chronos_crystal = make_crystal_material(
    "MAT_OverHeaven_Chronos_Crystal", base_hex="#1348B8", emit_hex="#3E96FF", emit_strength=0.45
)

assigned = {}


def set_mat(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    assigned[mat.name] = assigned.get(mat.name, 0) + 1


for obj in bpy.data.objects:
    if obj.type != "MESH":
        continue
    n = obj.name
    if n.startswith("Chronos_Crystal") or n.startswith("Cardinal_Gem_"):
        set_mat(obj, mat_chronos_crystal)
    elif n in ("Clock_Hand_Hour", "Clock_Hand_Minute", "MinuteHand_BreguetMoon"):
        set_mat(obj, mat_polished_hands)
    elif n in ("Ring_Outer_Celestial", "Back_Gear_Bridge"):
        set_mat(obj, mat_celestial_steel)
    elif n.startswith("Ring_Inner_Gimbal") or n.startswith("Gimbal_Pivot") or n.startswith("Gear_Upper_Right") or n.startswith("Gear_Lower_Left"):
        set_mat(obj, mat_platinum_silver)
    elif n.startswith("Gear_Center_Main") or n.startswith("Hour_Marker_") or n.startswith("Bridge_"):
        set_mat(obj, mat_royal_gold)
    elif n.startswith("Center_Hub_") or n.startswith("Gear_Axle_"):
        set_mat(obj, mat_aged_bronze)
    else:
        set_mat(obj, mat_antique_gold)

print("=== STEP 4 CLOCKWORK MATERIAL ASSIGNMENT ===")
for k, v in sorted(assigned.items()):
    print(f"  {k:30s}: {v} parts")

# 2. Studio IBL & 3-Point Lighting
world = scene.world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_tc = wn.new("ShaderNodeTexCoord")
w_sep = wn.new("ShaderNodeSeparateXYZ")
w_ramp = wn.new("ShaderNodeValToRGB")
w_ramp.color_ramp.elements[0].position = 0.0
w_ramp.color_ramp.elements[0].color = hex_rgba("#0D0F1C")
e1 = w_ramp.color_ramp.elements.new(0.46)
e1.color = hex_rgba("#302B48")
e2 = w_ramp.color_ramp.elements.new(0.56)
e2.color = hex_rgba("#5A452A")
w_ramp.color_ramp.elements[3].position = 1.0
w_ramp.color_ramp.elements[3].color = hex_rgba("#121526")
w_bg.inputs["Strength"].default_value = 0.95
wl.new(w_tc.outputs["Generated"], w_sep.inputs["Vector"])
wl.new(w_sep.outputs["Z"], w_ramp.inputs["Fac"])
wl.new(w_ramp.outputs["Color"], w_bg.inputs["Color"])
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

for lobj in list(bpy.data.objects):
    if lobj.type == "LIGHT":
        bpy.data.objects.remove(lobj, do_unlink=True)


def add_area_light(name, location, target, energy, size, hex_col):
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


add_area_light("Key_Warm", (3.2, -3.8, 2.5), (0, 0, 0), 380.0, 2.5, "#FFF3DC")
add_area_light("Fill_Indigo", (-3.6, -2.6, 0.5), (0, 0, 0), 170.0, 3.5, "#A8BEFF")
add_area_light("Rim_Back", (-1.5, 3.8, 2.0), (0, 0, 0), 310.0, 2.4, "#FFE7BA")
add_area_light("Grazing_Front", (0.0, -3.5, -1.6), (0, 0, 0), 140.0, 3.0, "#D8E4FF")

scene.cycles.samples = 48
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

bpy.ops.wm.save_as_mainfile(filepath=SCENE_OUT)
print(f"Saved blend : {SCENE_OUT}")

cam_obj = scene.camera
cam_data = cam_obj.data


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


render_view("clockwork_01_front_pbr.png", (0.0, -5.0, 0.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=2.85)
render_view("clockwork_02_three_quarter_pbr.png", (2.6, -3.5, 1.45), (0.0, 0.0, 0.0), ortho=False, lens=50.0)
render_view("clockwork_03_center_closeup_pbr.png", (0.45, -1.95, 0.25), (0.0, 0.0, 0.0), ortho=False, lens=65.0)
render_view("clockwork_04_back_gears_pbr.png", (-0.85, 2.25, 0.35), (0.0, 0.25, 0.0), ortho=False, lens=58.0)
print("=== DONE CLOCKWORK STEP 4 MATERIALS ===")
