import os
import math
import random
import bpy
from mathutils import Vector

# =========================================================
# STEP 5: STAND ARROW (REQUIEM) — FINAL POLISH & 360° TURNTABLE QA
# Opens stand_arrow_step4_materials.blend, balances rim/fill lighting
# across all 360° angles against a sparse cosmic starfield (#06060B),
# verifies clean transforms/scale for glTF 2.0 export, and renders:
#   - 01_turntable_000_front.png
#   - 02_turntable_090_side.png
#   - 03_turntable_180_back.png
#   - 04_turntable_270_side.png
#   - 05_hero_space_composition.png (diagonal web hero angle)
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SCENE_IN = os.path.join(PIPELINE_DIR, "blender", "scenes", "stand_arrow_step4_materials.blend")
SCENE_OUT = os.path.join(PIPELINE_DIR, "blender", "scenes", "stand_arrow_step5_polish.blend")
RENDER_DIR = os.path.join(PIPELINE_DIR, "renders", "step5-polish")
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


# 1. Verify & Freeze Clean Scale (1,1,1) on All Mesh Parts for glTF 2.0 Readiness
root = bpy.data.objects.get("StandArrow_Root")
mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
non_unit_scale = 0
for obj in mesh_objs:
    if any(abs(s - 1.0) > 1e-4 for s in obj.scale):
        non_unit_scale += 1
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

print(f"=== STEP 5 POLISH AUDIT ===")
print(f"Mesh parts          : {len(mesh_objs)}")
print(f"Non-unit scale fixed: {non_unit_scale}")

# 2. Add Sparse Deep-Space Starfield World (#06060B + faint stars + soft studio IBL)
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

# Balanced IBL gradient so dark gunmetal & dark ebony never crush to pure black at 90°/180°/270°
w_ramp.color_ramp.elements[0].position = 0.0
w_ramp.color_ramp.elements[0].color = hex_rgba("#090A14")
e1 = w_ramp.color_ramp.elements.new(0.45)
e1.color = hex_rgba("#26223C")
e2 = w_ramp.color_ramp.elements.new(0.55)
e2.color = hex_rgba("#52402A")
w_ramp.color_ramp.elements[3].position = 1.0
w_ramp.color_ramp.elements[3].color = hex_rgba("#0E1122")

# Camera rays see clean deep space (#06060B) + sparse stars; glossy/diffuse rays see balanced studio IBL!
w_lp = wnodes.new("ShaderNodeLightPath")
w_mix = wnodes.new("ShaderNodeMixShader")
w_space_bg = wnodes.new("ShaderNodeBackground")

# Sparse procedural stars for camera background
w_vor = wnodes.new("ShaderNodeTexVoronoi")
w_vor.inputs["Scale"].default_value = 95.0
w_star_ramp = wnodes.new("ShaderNodeValToRGB")
w_star_ramp.color_ramp.elements[0].position = 0.0
w_star_ramp.color_ramp.elements[0].color = hex_rgba("#D8DFEE")
w_star_ramp.color_ramp.elements[1].position = 0.055
w_star_ramp.color_ramp.elements[1].color = hex_rgba("#06060B")

w_space_bg.inputs["Strength"].default_value = 1.0
w_bg.inputs["Strength"].default_value = 1.05

wlinks.new(w_tc.outputs["Generated"], w_sep.inputs["Vector"])
wlinks.new(w_sep.outputs["Z"], w_ramp.inputs["Fac"])
wlinks.new(w_ramp.outputs["Color"], w_bg.inputs["Color"])

wlinks.new(w_tc.outputs["Generated"], w_vor.inputs["Vector"])
wlinks.new(w_vor.outputs["Distance"], w_star_ramp.inputs["Fac"])
wlinks.new(w_star_ramp.outputs["Color"], w_space_bg.inputs["Color"])

wlinks.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wlinks.new(w_bg.outputs["Background"], w_mix.inputs[1])
wlinks.new(w_space_bg.outputs["Background"], w_mix.inputs[2])
wlinks.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# 3. Balanced 360° Studio Lighting (prevents left/right crushing on back/side turns)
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


add_area_light("Key_Warm", (3.2, -3.6, 2.4), (0, 0, 0.2), energy=360.0, size=2.6, hex_col="#FFF3DC")
add_area_light("Fill_Indigo", (-3.8, -2.6, 0.3), (0, 0, 0.0), energy=190.0, size=3.6, hex_col="#A8BEFF")
add_area_light("Rim_Back_L", (-2.6, 3.6, 1.8), (0, 0, 0.2), energy=260.0, size=2.8, hex_col="#FFE7BA")
add_area_light("Rim_Back_R", (2.6, 3.4, 1.2), (0, 0, 0.1), energy=220.0, size=2.8, hex_col="#C6D4FF")
add_area_light("Grazing_Gold", (0.0, -3.2, -1.6), (0, 0, 0.4), energy=130.0, size=3.0, hex_col="#F5D07A")

scene.cycles.samples = 48
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

bpy.ops.wm.save_as_mainfile(filepath=SCENE_OUT)
print(f"Saved blend         : {SCENE_OUT}")

cam_obj = scene.camera
cam_data = cam_obj.data


def render_turntable(filename, deg, dist=5.4, z_cam=0.35, lens=52.0):
    rad = math.radians(deg)
    # 0 deg is -Y (front), +90 deg is +X (right side), 180 deg is +Y (back), 270 deg is -X (left side)
    x = dist * math.sin(rad)
    y = -dist * math.cos(rad)
    cam_data.type = "PERSP"
    cam_data.lens = lens
    cam_obj.location = (x, y, z_cam)
    direction = Vector((0.0, 0.0, 0.05)) - Vector((x, y, z_cam))
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    out_path = os.path.join(RENDER_DIR, filename)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"Rendered            : {out_path}")


render_turntable("01_turntable_000_front.png", 0)
render_turntable("02_turntable_090_side.png", 90)
render_turntable("03_turntable_180_back.png", 180)
render_turntable("04_turntable_270_side.png", 270)

# 5. Diagonal Hero Space Composition (how it floats across Chapter 00 Prologue)
if root:
    root.rotation_euler = (math.radians(16.0), math.radians(-26.0), math.radians(-14.0))
render_turntable("05_hero_space_composition.png", 18, dist=4.7, z_cam=0.55, lens=48.0)

print("=== DONE STEP 5 POLISH ===")
