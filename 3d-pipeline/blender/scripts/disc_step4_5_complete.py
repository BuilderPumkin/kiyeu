import os
import math
import bpy
import bmesh
from mathutils import Vector

# =========================================================
# MODEL 4 — STEPS 4 & 5: 90s CD MEMORY DISC (PBR + 360° POLISH)
# Maps crisp 1024x1024 printed CD label onto the flat glossy
# front (-Y) face, applies 90s iridescent CD-ROM mirror chrome
# onto the back (+Y) data face, clear polycarbonate to the
# inner hub, and renders Step 4 + Step 5 Turntable & Space Hero.
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SCENE_IN = os.path.join(PIPELINE_DIR, "blender", "scenes", "disc_step3_refine.blend")
TEX_PATH = os.path.join(PIPELINE_DIR, "blender", "scenes", "cd_label_texture.png")
SCENE_4 = os.path.join(PIPELINE_DIR, "blender", "scenes", "disc_step4_materials.blend")
SCENE_5 = os.path.join(PIPELINE_DIR, "blender", "scenes", "disc_step5_polish.blend")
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


# 1. Material 0: Glossy Printed 90s CD Label (Front -Y face)
mat_label = bpy.data.materials.new(name="MAT_CD_Printed_Label")
mat_label.use_nodes = True
nt = mat_label.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
tex_img = nt.nodes.new("ShaderNodeTexImage")
tex_img.image = bpy.data.images.load(TEX_PATH)
tex_img.extension = "CLIP"
bsdf.inputs["Metallic"].default_value = 0.25
bsdf.inputs["Roughness"].default_value = 0.14
if "Coat Weight" in bsdf.inputs:
    bsdf.inputs["Coat Weight"].default_value = 1.0
    bsdf.inputs["Coat Roughness"].default_value = 0.04
nt.links.new(tex_img.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# 2. Material 1: 90s CD-ROM Iridescent Mirror Data Face (Back +Y face & outer rim)
mat_mirror = bpy.data.materials.new(name="MAT_CD_Iridescent_Mirror")
mat_mirror.use_nodes = True
nt2 = mat_mirror.node_tree
nt2.nodes.clear()
out2 = nt2.nodes.new("ShaderNodeOutputMaterial")
bsdf2 = nt2.nodes.new("ShaderNodeBsdfPrincipled")
bsdf2.inputs["Base Color"].default_value = hex_rgba("#D8DFEE")
bsdf2.inputs["Metallic"].default_value = 0.99
bsdf2.inputs["Roughness"].default_value = 0.07
if "Coat Weight" in bsdf2.inputs:
    bsdf2.inputs["Coat Weight"].default_value = 1.0
    bsdf2.inputs["Coat Roughness"].default_value = 0.02
    if "Coat IOR" in bsdf2.inputs:
        bsdf2.inputs["Coat IOR"].default_value = 1.58
# Blender 5.x native thin-film iridescence on Principled BSDF!
if "Coat Tint" in bsdf2.inputs:
    pass
# Add subtle radial rainbow sheen via Layer Weight -> ColorRamp -> Specular Tint / Base Color mix
lw = nt2.nodes.new("ShaderNodeLayerWeight")
lw.inputs["Blend"].default_value = 0.35
ir_ramp = nt2.nodes.new("ShaderNodeValToRGB")
ir_ramp.color_ramp.elements[0].position = 0.0
ir_ramp.color_ramp.elements[0].color = hex_rgba("#DCE6F7")
e_c1 = ir_ramp.color_ramp.elements.new(0.32)
e_c1.color = hex_rgba("#8CD8FF")
e_c2 = ir_ramp.color_ramp.elements.new(0.56)
e_c2.color = hex_rgba("#D8A6FF")
e_c3 = ir_ramp.color_ramp.elements.new(0.78)
e_c3.color = hex_rgba("#FFE294")
ir_ramp.color_ramp.elements[4].position = 1.0
ir_ramp.color_ramp.elements[4].color = hex_rgba("#B5D0FF")
nt2.links.new(lw.outputs["Facing"], ir_ramp.inputs["Fac"])
nt2.links.new(ir_ramp.outputs["Color"], bsdf2.inputs["Base Color"])
nt2.links.new(bsdf2.outputs["BSDF"], out2.inputs["Surface"])

# 3. Material 2: Clear Glossy Polycarbonate Center Hub (90s CD transparent ring)
mat_poly = bpy.data.materials.new(name="MAT_CD_Clear_Polycarbonate")
mat_poly.use_nodes = True
nt3 = mat_poly.node_tree
nt3.nodes.clear()
out3 = nt3.nodes.new("ShaderNodeOutputMaterial")
bsdf3 = nt3.nodes.new("ShaderNodeBsdfPrincipled")
bsdf3.inputs["Base Color"].default_value = hex_rgba("#DDE4F2")
bsdf3.inputs["Metallic"].default_value = 0.0
bsdf3.inputs["Roughness"].default_value = 0.08
if "Transmission Weight" in bsdf3.inputs:
    bsdf3.inputs["Transmission Weight"].default_value = 0.82
if "IOR" in bsdf3.inputs:
    bsdf3.inputs["IOR"].default_value = 1.58
nt3.links.new(bsdf3.outputs["BSDF"], out3.inputs["Surface"])

# 4. Material 3: Fine Gold Hairline Rim
mat_gold = bpy.data.materials.new(name="MAT_CD_Gold_Hairline")
mat_gold.use_nodes = True
bsdf4 = mat_gold.node_tree.nodes.get("Principled BSDF")
if bsdf4:
    bsdf4.inputs["Base Color"].default_value = hex_rgba("#E8C56E")
    bsdf4.inputs["Metallic"].default_value = 0.98
    bsdf4.inputs["Roughness"].default_value = 0.14

# Assign Materials & Planar UV Map on CD_Platter_Main
platter = bpy.data.objects.get("CD_Platter_Main")
if platter:
    platter.data.materials.clear()
    platter.data.materials.append(mat_label)   # slot 0: Front printed label
    platter.data.materials.append(mat_mirror)  # slot 1: Back iridescent CD mirror

    bm = bmesh.new()
    bm.from_mesh(platter.data)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if f.normal.y < -0.5:
            f.material_index = 0
        else:
            f.material_index = 1
        for loop in f.loops:
            co = loop.vert.co
            u = 0.5 + co.x * 0.5
            v = 0.5 + co.z * 0.5
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(platter.data)
    bm.free()

hub = bpy.data.objects.get("CD_Center_Polycarbonate")
if hub:
    hub.data.materials.clear()
    hub.data.materials.append(mat_poly)

for obj in bpy.data.objects:
    if obj.type == "MESH" and obj.name.startswith("CD_PrintBorder_"):
        obj.data.materials.clear()
        obj.data.materials.append(mat_gold)
    if obj.type == "MESH" and any(abs(s - 1.0) > 1e-4 for s in obj.scale):
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

# World IBL + Sparse Space Starfield (#06060B)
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
w_ramp.color_ramp.elements[0].color = hex_rgba("#0E101C")
e1 = w_ramp.color_ramp.elements.new(0.46)
e1.color = hex_rgba("#38345C")
e2 = w_ramp.color_ramp.elements.new(0.56)
e2.color = hex_rgba("#6E5434")
w_ramp.color_ramp.elements[3].position = 1.0
w_ramp.color_ramp.elements[3].color = hex_rgba("#181D34")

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
w_bg.inputs["Strength"].default_value = 1.05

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


add_area_light("Key_Warm", (2.8, -3.4, 2.2), (0, 0, 0), 310.0, 2.8, "#FFF5E4")
add_area_light("Fill_Indigo", (-3.2, -2.5, 0.4), (0, 0, 0), 170.0, 3.6, "#B4C8FF")
add_area_light("Rim_Back_L", (-2.2, 3.4, 1.6), (0, 0, 0), 280.0, 2.8, "#FFE7BA")
add_area_light("Rim_Back_R", (2.2, 3.2, 1.2), (0, 0, 0), 240.0, 2.8, "#C6D4FF")

scene.cycles.samples = 48
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

bpy.ops.wm.save_as_mainfile(filepath=SCENE_4)
bpy.ops.wm.save_as_mainfile(filepath=SCENE_5)
print(f"Saved blends: {SCENE_4} & {SCENE_5}")

cam_obj = scene.camera
cam_data = cam_obj.data


def render_to(folder, filename, location, target, ortho=False, ortho_scale=2.35, lens=50.0):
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


# Step 4 Front Printed Label + Back Iridescent Mirror
render_to(RENDER_4, "disc_01_front_pbr.png", (0.0, -4.5, 0.0), (0.0, 0.0, 0.0), ortho=True, ortho_scale=2.35)
render_to(RENDER_4, "disc_02_back_iridescent_pbr.png", (1.4, 3.1, 0.9), (0.0, 0.0, 0.0), ortho=False, lens=50.0)

# Step 5 360° Turntable + Hero Space Composition
for deg, lbl in [(0, "000_front"), (90, "090_side"), (180, "180_back")]:
    rad = math.radians(deg)
    loc = (3.8 * math.sin(rad), -3.8 * math.cos(rad), 0.20)
    render_to(RENDER_5, f"disc_01_turntable_{lbl}.png", loc, (0.0, 0.0, 0.0), ortho=False, lens=50.0)

root = bpy.data.objects.get("MemoryDisc_Root")
if root:
    root.rotation_euler = (math.radians(18), math.radians(-28), math.radians(14))
render_to(RENDER_5, "disc_04_hero_space_composition.png", (1.4, -3.2, 0.95), (0.0, 0.0, 0.0), ortho=False, lens=48.0)

print("=== DONE 90s CD DISC STEPS 4 & 5 ===")
