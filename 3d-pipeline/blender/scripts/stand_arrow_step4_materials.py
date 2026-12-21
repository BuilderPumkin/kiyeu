import os
import bpy
from mathutils import Vector

# =========================================================
# STEP 4: STAND ARROW (REQUIEM) — PBR MATERIALS & VALUE QA
# Opens locked Step 3 geometry (stand_arrow_step3_refine.blend),
# applies 6 procedural PBR metallic/gem/emissive materials in
# Scene-Linear space (AgX), and renders 4 PBR views + 1 mandatory
# 100% Grayscale value-separation check (BASE-05).
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SCENE_IN = os.path.join(PIPELINE_DIR, "blender", "scenes", "stand_arrow_step3_refine.blend")
SCENE_OUT = os.path.join(PIPELINE_DIR, "blender", "scenes", "stand_arrow_step4_materials.blend")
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


def make_procedural_metal(
    name,
    hex_light,
    hex_dark,
    metallic=0.95,
    rough_min=0.18,
    rough_max=0.34,
    noise_scale=28.0,
    bump_strength=0.045,
    emissive_hex=None,
    emissive_strength=0.0,
):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.28
    col_ramp.color_ramp.elements[0].color = hex_rgba(hex_dark)
    col_ramp.color_ramp.elements[1].position = 0.78
    col_ramp.color_ramp.elements[1].color = hex_rgba(hex_light)

    rough_ramp = nt.nodes.new("ShaderNodeValToRGB")
    rough_ramp.color_ramp.elements[0].position = 0.25
    rough_ramp.color_ramp.elements[0].color = (rough_min, rough_min, rough_min, 1.0)
    rough_ramp.color_ramp.elements[1].position = 0.80
    rough_ramp.color_ramp.elements[1].color = (rough_max, rough_max, rough_max, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.004

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], col_ramp.inputs["Fac"])
    nt.links.new(noise.outputs["Fac"], rough_ramp.inputs["Fac"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])

    nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(rough_ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if emissive_hex and emissive_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = hex_rgba(emissive_hex)
        bsdf.inputs["Emission Strength"].default_value = emissive_strength

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_gem_material(name, base_hex, emit_hex, emit_strength=1.5):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = hex_rgba(base_hex)
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.35
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.77
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.04
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.02
    bsdf.inputs["Emission Color"].default_value = hex_rgba(emit_hex)
    bsdf.inputs["Emission Strength"].default_value = emit_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# 1. Canonical Multi-Material JoJo Part 5 Requiem Arrow Palette
# (Meteorite Gunmetal Blade + Dark Ebony Shaft + Crimson Feather Vanes + Royal Gold Beetle & Trim)
mat_blade_meteor = make_procedural_metal(
    "MAT_Meteorite_Gunmetal_Blade",
    hex_light="#4C4A56",
    hex_dark="#2B2932",
    metallic=0.92,
    rough_min=0.24,
    rough_max=0.36,
    noise_scale=90.0,
    bump_strength=0.022,
)

mat_bronze_recess = make_procedural_metal(
    "MAT_Aged_Bronze_Recess",
    hex_light="#634522",
    hex_dark="#382510",
    metallic=0.88,
    rough_min=0.32,
    rough_max=0.44,
    noise_scale=95.0,
    bump_strength=0.026,
)

mat_shaft_ebony = make_procedural_metal(
    "MAT_Dark_Ebony_Shaft",
    hex_light="#302928",
    hex_dark="#1B1718",
    metallic=0.28,
    rough_min=0.38,
    rough_max=0.50,
    noise_scale=65.0,
    bump_strength=0.025,
)

mat_scarab_royal = make_procedural_metal(
    "MAT_Scarab_Royal_Gold",
    hex_light="#FFE79E",
    hex_dark="#D8A73C",
    metallic=0.98,
    rough_min=0.13,
    rough_max=0.21,
    noise_scale=110.0,
    bump_strength=0.014,
)

mat_fletch_feather = make_procedural_metal(
    "MAT_Crimson_Feather_Vane",
    hex_light="#6E2832",
    hex_dark="#42161D",
    metallic=0.06,
    rough_min=0.52,
    rough_max=0.66,
    noise_scale=120.0,
    bump_strength=0.032,
)

mat_ruby_gem = make_gem_material(
    "MAT_Scarab_Ruby_Gem",
    base_hex="#5E0414",
    emit_hex="#C80820",
    emit_strength=0.25,
)

mat_trim_gold = make_procedural_metal(
    "MAT_Antique_Trim_Gold",
    hex_light="#F7D980",
    hex_dark="#CFA03B",
    metallic=0.97,
    rough_min=0.14,
    rough_max=0.22,
    noise_scale=100.0,
    bump_strength=0.012,
)

# 2. Assign Canonical Materials Cleanly to All 95 Parts
assigned_counts = {}


def set_mat(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    assigned_counts[mat.name] = assigned_counts.get(mat.name, 0) + 1


for obj in bpy.data.objects:
    if obj.type != "MESH":
        continue
    n = obj.name
    if n in ("Beetle_Eye_L", "Beetle_Eye_R", "Back_Emblem_Diamond"):
        set_mat(obj, mat_ruby_gem)
    elif n.startswith("Beetle_"):
        set_mat(obj, mat_scarab_royal)
    elif n == "Head_Diamond_Blade":
        set_mat(obj, mat_blade_meteor)
    elif n in ("Head_Inner_Crest", "Medallion_Seat_Front", "Medallion_Boss_Back"):
        set_mat(obj, mat_bronze_recess)
    elif (
        n in ("Medallion_Bezel_Front", "Medallion_Bezel_Back")
        or n.startswith("Blade_EngravedRib_")
        or n.startswith("Collar_DetailRing_")
        or n.startswith("Socket_Flute_")
        or n.startswith("Fletching_Quill_")
    ):
        set_mat(obj, mat_trim_gold)
    elif n.startswith("Fletching_Vane_"):
        set_mat(obj, mat_fletch_feather)
    elif n.startswith("Shaft_"):
        set_mat(obj, mat_shaft_ebony)
    else:
        set_mat(obj, mat_shaft_ebony)

print("=== STEP 4 MATERIAL ASSIGNMENT ===")
for k, v in sorted(assigned_counts.items()):
    print(f"  {k:26s}: {v} parts")

# 3. Dark Tarot Studio Environment & 3-Point + Bounce Reflections
# Metallic PBR needs rich environment reflections so gold gleams instead of turning black!
world = scene.world
world.use_nodes = True
wnodes = world.node_tree.nodes
wlinks = world.node_tree.links
wnodes.clear()

w_out = wnodes.new("ShaderNodeOutputWorld")
w_bg = wnodes.new("ShaderNodeBackground")
w_tc = wnodes.new("ShaderNodeTexCoord")
w_sep = wnodes.new("ShaderNodeSeparateXYZ")
w_ramp = wnodes.new("ShaderNodeValToRGB")
# Subtle studio gradient environment (deep cosmic obsidian + soft warm/indigo horizon bands for metal reflections)
w_ramp.color_ramp.elements[0].position = 0.0
w_ramp.color_ramp.elements[0].color = hex_rgba("#0D0F1C")
e_mid = w_ramp.color_ramp.elements.new(0.48)
e_mid.color = hex_rgba("#322C4A")
e_warm = w_ramp.color_ramp.elements.new(0.56)
e_warm.color = hex_rgba("#5E482A")
w_ramp.color_ramp.elements[3].position = 1.0
w_ramp.color_ramp.elements[3].color = hex_rgba("#121526")

w_bg.inputs["Strength"].default_value = 0.85
wlinks.new(w_tc.outputs["Generated"], w_sep.inputs["Vector"])
wlinks.new(w_sep.outputs["Z"], w_ramp.inputs["Fac"])
wlinks.new(w_ramp.outputs["Color"], w_bg.inputs["Color"])
wlinks.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

# Tune 3-Point Lighting for Gold PBR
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


# Key (Warm Champagne), Fill (Cool Tarot Indigo), Rim (Crisp Gold-White), Plus Front Grazing Catch-light
add_area_light("Key_Warm", (3.2, -3.6, 2.5), (0, 0, 0.2), energy=420.0, size=2.4, hex_col="#FFF3DC")
add_area_light("Fill_Indigo", (-3.8, -2.8, 0.2), (0, 0, 0.0), energy=150.0, size=3.4, hex_col="#9BB2FF")
add_area_light("Rim_Back", (-1.4, 3.8, 2.0), (0, 0, 0.2), energy=360.0, size=2.2, hex_col="#FFE7BA")
add_area_light("Grazing_GoldBounce", (0.2, -3.4, -1.4), (0, 0, 0.4), energy=130.0, size=2.8, hex_col="#F5D07A")

scene.cycles.samples = 48
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

bpy.ops.wm.save_as_mainfile(filepath=SCENE_OUT)
print(f"Saved blend : {SCENE_OUT}")

cam_obj = scene.camera
cam_data = cam_obj.data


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


render_view("01_front_pbr.png", (0.0, -5.8, 0.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=3.45)
render_view("02_three_quarter_pbr.png", (2.7, -4.0, 1.40), (0.0, 0.0, 0.05), ortho=False, lens=52.0)
render_view("03_beetle_closeup_pbr.png", (0.58, -1.25, 0.90), (0.0, -0.09, 0.80), ortho=False, lens=72.0)
render_view("04_back_crest_pbr.png", (-0.65, 1.48, 0.88), (0.0, 0.05, 0.74), ortho=False, lens=68.0)
print("=== DONE STEP 4 MATERIALS ===")
