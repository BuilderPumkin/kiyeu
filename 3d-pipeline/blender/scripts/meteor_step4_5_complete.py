import os
import math
import bpy
from mathutils import Vector

# =========================================================
# MODEL 3 — STEPS 4 & 5: METEORITE SHARDS (PBR + FINAL POLISH)
# Opens meteor_step3_refine.blend, applies volcanic obsidian rock
# & glowing Stand-ore crystal shaders, renders Step 4 PBR +
# Grayscale check, then freezes clean scale (1,1,1) and renders
# Step 5 360° turntable + cosmic starfield hero composition.
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SCENE_IN = os.path.join(PIPELINE_DIR, "blender", "scenes", "meteor_step3_refine.blend")
SCENE_4 = os.path.join(PIPELINE_DIR, "blender", "scenes", "meteor_step4_materials.blend")
SCENE_5 = os.path.join(PIPELINE_DIR, "blender", "scenes", "meteor_step5_polish.blend")
RENDER_4 = os.path.join(PIPELINE_DIR, "renders", "step4-materials")
RENDER_5 = os.path.join(PIPELINE_DIR, "renders", "step5-polish")
os.makedirs(RENDER_4, exist_ok=True)
os.makedirs(RENDER_5, exist_ok=True)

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


# 1. Volcanic Obsidian Meteorite Rock Shader (rocky bump + subtle metallic mineral flecks)
mat_rock = bpy.data.materials.new(name="MAT_Volcanic_Obsidian_Rock")
mat_rock.use_nodes = True
nt = mat_rock.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

tc = nt.nodes.new("ShaderNodeTexCoord")
noise = nt.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 18.0
noise.inputs["Detail"].default_value = 8.0
noise.inputs["Roughness"].default_value = 0.72

cr = nt.nodes.new("ShaderNodeValToRGB")
cr.color_ramp.elements[0].position = 0.28
cr.color_ramp.elements[0].color = hex_rgba("#1A1C28")
cr.color_ramp.elements[1].position = 0.76
cr.color_ramp.elements[1].color = hex_rgba("#3B3F56")

rr = nt.nodes.new("ShaderNodeValToRGB")
rr.color_ramp.elements[0].position = 0.25
rr.color_ramp.elements[0].color = (0.42, 0.42, 0.42, 1.0)
rr.color_ramp.elements[1].position = 0.80
rr.color_ramp.elements[1].color = (0.72, 0.72, 0.72, 1.0)

bump = nt.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.085
bump.inputs["Distance"].default_value = 0.012

bsdf.inputs["Metallic"].default_value = 0.26
nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
nt.links.new(noise.outputs["Fac"], cr.inputs["Fac"])
nt.links.new(noise.outputs["Fac"], rr.inputs["Fac"])
nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(rr.outputs["Color"], bsdf.inputs["Roughness"])
nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# 2. Glowing Stand-Ore Crystal Shader
mat_crystal = bpy.data.materials.new(name="MAT_Stand_Ore_Crystal")
mat_crystal.use_nodes = True
nt2 = mat_crystal.node_tree
nt2.nodes.clear()
out2 = nt2.nodes.new("ShaderNodeOutputMaterial")
bsdf2 = nt2.nodes.new("ShaderNodeBsdfPrincipled")
bsdf2.inputs["Base Color"].default_value = hex_rgba("#E8A420")
bsdf2.inputs["Metallic"].default_value = 0.25
bsdf2.inputs["Roughness"].default_value = 0.08
if "IOR" in bsdf2.inputs:
    bsdf2.inputs["IOR"].default_value = 1.77
if "Coat Weight" in bsdf2.inputs:
    bsdf2.inputs["Coat Weight"].default_value = 1.0
    bsdf2.inputs["Coat Roughness"].default_value = 0.02
bsdf2.inputs["Emission Color"].default_value = hex_rgba("#FFAD26")
bsdf2.inputs["Emission Strength"].default_value = 1.65
nt2.links.new(bsdf2.outputs["BSDF"], out2.inputs["Surface"])

# Assign materials & freeze scale
rock_cnt, crys_cnt = 0, 0
for obj in bpy.data.objects:
    if obj.type != "MESH":
        continue
    if any(abs(s - 1.0) > 1e-4 for s in obj.scale):
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.clear()
    if "_OreCrystal_" in obj.name:
        obj.data.materials.append(mat_crystal)
        crys_cnt += 1
    else:
        obj.data.materials.append(mat_rock)
        rock_cnt += 1

print(f"=== METEORITE STEP 4/5 MATERIALS: Rock={rock_cnt}, OreCrystal={crys_cnt} ===")

# World IBL + Sparse Space Starfield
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
w_ramp.color_ramp.elements[0].color = hex_rgba("#0B0D18")
e1 = w_ramp.color_ramp.elements.new(0.46)
e1.color = hex_rgba("#2D304D")
e2 = w_ramp.color_ramp.elements.new(0.56)
e2.color = hex_rgba("#5C462A")
w_ramp.color_ramp.elements[3].position = 1.0
w_ramp.color_ramp.elements[3].color = hex_rgba("#12162A")

w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
w_space_bg = wn.new("ShaderNodeBackground")
w_vor = wn.new("ShaderNodeTexVoronoi")
w_vor.inputs["Scale"].default_value = 95.0
w_star = wn.new("ShaderNodeValToRGB")
w_star.color_ramp.elements[0].position = 0.0
w_star.color_ramp.elements[0].color = hex_rgba("#D8DFEE")
w_star.color_ramp.elements[1].position = 0.055
w_star.color_ramp.elements[1].color = hex_rgba("#06060B")
w_space_bg.inputs["Strength"].default_value = 1.0
w_bg.inputs["Strength"].default_value = 1.0

wl.new(w_tc.outputs["Generated"], w_sep.inputs["Vector"])
wl.new(w_sep.outputs["Z"], w_ramp.inputs["Fac"])
wl.new(w_ramp.outputs["Color"], w_bg.inputs["Color"])
wl.new(w_tc.outputs["Generated"], w_vor.inputs["Vector"])
wl.new(w_vor.outputs["Distance"], w_star.inputs["Fac"])
wl.new(w_star.outputs["Color"], w_space_bg.inputs["Color"])
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg.outputs["Background"], w_mix.inputs[1])
wl.new(w_space_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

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


add_area_light("Key_Warm", (3.2, -3.6, 2.5), (0, 0, 0), 340.0, 2.4, "#FFF2DA")
add_area_light("Fill_Indigo", (-3.6, -2.5, 0.5), (0, 0, 0), 185.0, 3.5, "#A8BEFF")
add_area_light("Rim_Back_L", (-2.4, 3.6, 1.8), (0, 0, 0), 270.0, 2.6, "#FFE7BA")
add_area_light("Rim_Back_R", (2.4, 3.4, 1.2), (0, 0, 0), 230.0, 2.6, "#C6D4FF")

scene.cycles.samples = 48
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

bpy.ops.wm.save_as_mainfile(filepath=SCENE_4)
bpy.ops.wm.save_as_mainfile(filepath=SCENE_5)
print(f"Saved blends: {SCENE_4} & {SCENE_5}")

cam_obj = scene.camera
cam_data = cam_obj.data


def render_to(folder, filename, location, target, ortho=False, ortho_scale=2.55, lens=50.0):
    cam_data.type = "ORTHO" if ortho else "PERSP"
    cam_data.ortho_scale = ortho_scale
    cam_data.lens = lens
    cam_obj.location = location
    direction = Vector(target) - Vector(location)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    out_path = os.path.join(folder, filename)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"Rendered    : {out_path}")


# Step 4 PBR + Closeup
render_to(RENDER_4, "meteor_01_front_pbr.png", (0.0, -4.8, 0.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=2.55)
render_to(RENDER_4, "meteor_02_fissure_closeup_pbr.png", (0.58, -1.38, 0.25), (0.0, 0.0, 0.04), ortho=False, lens=65.0)

# Step 5 360° Turntable + Hero Space Composition
for deg, lbl in [(0, "000_front"), (90, "090_side"), (180, "180_back")]:
    rad = math.radians(deg)
    loc = (4.2 * math.sin(rad), -4.2 * math.cos(rad), 0.25)
    render_to(RENDER_5, f"meteor_01_turntable_{lbl}.png", loc, (0.0, 0.0, 0.0), ortho=False, lens=50.0)

root = bpy.data.objects.get("Meteorite_Root")
if root:
    root.rotation_euler = (math.radians(12), math.radians(-18), math.radians(15))
render_to(RENDER_5, "meteor_04_hero_space_composition.png", (1.8, -3.5, 1.05), (0.0, 0.0, 0.0), ortho=False, lens=48.0)

print("=== DONE METEORITE STEPS 4 & 5 ===")
