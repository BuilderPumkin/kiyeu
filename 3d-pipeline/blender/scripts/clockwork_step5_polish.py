import os
import math
import bpy
from mathutils import Vector

# =========================================================
# MODEL 2 — STEP 5: CLOCKWORK ASTROLABE — FINAL POLISH & 360° QA
# Opens clockwork_step4_materials.blend, freezes clean unit scale
# across all 100 mesh parts for glTF 2.0 readiness, balances 360°
# lighting against the sparse cosmic starfield (#06060B), and renders
# 4 turntable angles + 1 dramatic Chapter I web hero composition.
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SCENE_IN = os.path.join(PIPELINE_DIR, "blender", "scenes", "clockwork_step4_materials.blend")
SCENE_OUT = os.path.join(PIPELINE_DIR, "blender", "scenes", "clockwork_step5_polish.blend")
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


# 1. Freeze clean (1,1,1) scale on all mesh objects
root = bpy.data.objects.get("Clockwork_Root")
mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
non_unit = 0
for obj in mesh_objs:
    if any(abs(s - 1.0) > 1e-4 for s in obj.scale):
        non_unit += 1
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

print("=== STEP 5 CLOCKWORK POLISH AUDIT ===")
print(f"Mesh parts          : {len(mesh_objs)}")
print(f"Non-unit scale fixed: {non_unit}")

# 2. Sparse Deep-Space Starfield (#06060B) + Studio IBL for reflections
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
w_ramp.color_ramp.elements[0].color = hex_rgba("#0A0C16")
e1 = w_ramp.color_ramp.elements.new(0.45)
e1.color = hex_rgba("#2B2642")
e2 = w_ramp.color_ramp.elements.new(0.55)
e2.color = hex_rgba("#58442C")
w_ramp.color_ramp.elements[3].position = 1.0
w_ramp.color_ramp.elements[3].color = hex_rgba("#101424")

w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
w_space_bg = wn.new("ShaderNodeBackground")

w_vor = wn.new("ShaderNodeTexVoronoi")
w_vor.inputs["Scale"].default_value = 95.0
w_star_ramp = wn.new("ShaderNodeValToRGB")
w_star_ramp.color_ramp.elements[0].position = 0.0
w_star_ramp.color_ramp.elements[0].color = hex_rgba("#D8DFEE")
w_star_ramp.color_ramp.elements[1].position = 0.055
w_star_ramp.color_ramp.elements[1].color = hex_rgba("#06060B")

w_space_bg.inputs["Strength"].default_value = 1.0
w_bg.inputs["Strength"].default_value = 1.0

wl.new(w_tc.outputs["Generated"], w_sep.inputs["Vector"])
wl.new(w_sep.outputs["Z"], w_ramp.inputs["Fac"])
wl.new(w_ramp.outputs["Color"], w_bg.inputs["Color"])

wl.new(w_tc.outputs["Generated"], w_vor.inputs["Vector"])
wl.new(w_vor.outputs["Distance"], w_star_ramp.inputs["Fac"])
wl.new(w_star_ramp.outputs["Color"], w_space_bg.inputs["Color"])

wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg.outputs["Background"], w_mix.inputs[1])
wl.new(w_space_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# 3. Balanced 360° Studio Lighting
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


add_area_light("Key_Warm", (3.2, -3.8, 2.5), (0, 0, 0), 360.0, 2.6, "#FFF3DC")
add_area_light("Fill_Indigo", (-3.8, -2.6, 0.4), (0, 0, 0), 190.0, 3.6, "#A8BEFF")
add_area_light("Rim_Back_L", (-2.6, 3.6, 1.8), (0, 0, 0), 260.0, 2.8, "#FFE7BA")
add_area_light("Rim_Back_R", (2.6, 3.4, 1.2), (0, 0, 0), 230.0, 2.8, "#C6D4FF")
add_area_light("Grazing_Front", (0.0, -3.5, -1.6), (0, 0, 0), 135.0, 3.0, "#D8E4FF")

scene.cycles.samples = 48
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

bpy.ops.wm.save_as_mainfile(filepath=SCENE_OUT)
print(f"Saved blend         : {SCENE_OUT}")

cam_obj = scene.camera
cam_data = cam_obj.data


def render_turntable(filename, deg, dist=4.6, z_cam=0.25, lens=50.0):
    rad = math.radians(deg)
    x = dist * math.sin(rad)
    y = -dist * math.cos(rad)
    cam_data.type = "PERSP"
    cam_data.lens = lens
    cam_obj.location = (x, y, z_cam)
    direction = Vector((0.0, 0.0, 0.0)) - Vector((x, y, z_cam))
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    out_path = os.path.join(RENDER_DIR, filename)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"Rendered            : {out_path}")


render_turntable("clockwork_01_turntable_000_front.png", 0)
render_turntable("clockwork_02_turntable_090_side.png", 90)
render_turntable("clockwork_03_turntable_180_back.png", 180)
render_turntable("clockwork_04_turntable_270_side.png", 270)

# Chapter I Hero Space Composition
if root:
    root.rotation_euler = (math.radians(14.0), math.radians(-20.0), math.radians(10.0))
render_turntable("clockwork_05_hero_space_composition.png", 24, dist=4.2, z_cam=0.65, lens=48.0)

print("=== DONE CLOCKWORK STEP 5 POLISH ===")
