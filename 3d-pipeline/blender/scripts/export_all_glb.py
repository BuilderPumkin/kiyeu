import os
import bpy

# =========================================================
# STEP 6: EXPORT ALL 5 FINALIZED BLENDER MODELS TO GLB
# Converts procedural Noise->ColorRamp PBR materials into
# clean glTF 2.0 scalar Principled BSDF values while preserving
# real Image Texture nodes (cd_label_texture.png) and exact
# object hierarchy/pivots for independent 3D animation in Three.js.
# =========================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
PROJECT_DIR = os.path.abspath(os.path.join(PIPELINE_DIR, ".."))
SCENES_DIR = os.path.join(PIPELINE_DIR, "blender", "scenes")
OUT_DIR = os.path.join(PROJECT_DIR, "public", "models")
os.makedirs(OUT_DIR, exist_ok=True)


def srgb_to_linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    return (
        srgb_to_linear(int(h[0:2], 16) / 255.0),
        srgb_to_linear(int(h[2:4], 16) / 255.0),
        srgb_to_linear(int(h[4:6], 16) / 255.0),
        alpha,
    )


# Explicit glTF-safe fallback values matching our approved Step 4/5 Blender renders!
MAT_OVERRIDES = {
    # Model 1: Stand Arrow
    "MAT_Meteorite_Gunmetal_Blade": dict(color="#3B3844", metallic=0.92, roughness=0.30),
    "MAT_Aged_Bronze_Recess": dict(color="#4F3719", metallic=0.88, roughness=0.38),
    "MAT_Dark_Ebony_Shaft": dict(color="#252020", metallic=0.30, roughness=0.44),
    "MAT_Scarab_Royal_Gold": dict(color="#F0C65E", metallic=0.98, roughness=0.17),
    "MAT_Crimson_Feather_Vane": dict(color="#5A1E26", metallic=0.06, roughness=0.58),
    "MAT_Scarab_Ruby_Gem": dict(color="#7A0618", metallic=0.0, roughness=0.05, emit="#C80820", emit_str=0.35),
    "MAT_Antique_Trim_Gold": dict(color="#E8C262", metallic=0.97, roughness=0.18),
    # Model 2: Clockwork Astrolabe
    "MAT_Celestial_Obsidian_Steel": dict(color="#2E344D", metallic=0.92, roughness=0.29),
    "MAT_Antique_Gold_Dial": dict(color="#DFB858", metallic=0.96, roughness=0.22),
    "MAT_Satin_Silver_Platinum": dict(color="#BCC5D6", metallic=0.96, roughness=0.22),
    "MAT_Royal_Gold_Gear": dict(color="#ECC566", metallic=0.97, roughness=0.18),
    "MAT_Aged_Bronze_Hub": dict(color="#5A3F1D", metallic=0.90, roughness=0.33),
    "MAT_Polished_Gold_Hands": dict(color="#F7D980", metallic=0.98, roughness=0.14),
    "MAT_OverHeaven_Chronos_Crystal": dict(color="#1E6BFF", metallic=0.05, roughness=0.06, emit="#3E96FF", emit_str=0.65),
    # Model 3: Meteorite Shards
    "MAT_Volcanic_Obsidian_Rock": dict(color="#282B3D", metallic=0.26, roughness=0.58),
    "MAT_Stand_Ore_Crystal": dict(color="#E8A420", metallic=0.25, roughness=0.08, emit="#FFAD26", emit_str=1.5),
    # Model 4: 90s CD Memory DISC (MAT_CD_Printed_Label keeps its Image Texture!)
    "MAT_CD_Iridescent_Mirror": dict(color="#DCE6F7", metallic=0.99, roughness=0.07),
    "MAT_CD_Clear_Polycarbonate": dict(color="#DDE4F2", metallic=0.10, roughness=0.08, alpha=0.45),
    "MAT_CD_Gold_Hairline": dict(color="#E8C56E", metallic=0.98, roughness=0.14),
    # Model 5: Arcane Tarot Ring
    "MAT_Arcane_Obsidian_Steel": dict(color="#2E344D", metallic=0.92, roughness=0.28),
    "MAT_Arcane_Antique_Gold": dict(color="#E4BD5E", metallic=0.97, roughness=0.19),
    "MAT_Arcane_Stand_Gem": dict(color="#FFB84D", metallic=0.0, roughness=0.06, emit="#FFAE33", emit_str=1.5),
}

EXPORTS = [
    ("stand_arrow_step5_polish.blend", "StandArrow_Root", "stand-arrow.glb"),
    ("clockwork_step5_polish.blend", "Clockwork_Root", "clockwork.glb"),
    ("meteor_step5_polish.blend", "Meteorite_Root", "meteorite.glb"),
    ("disc_step5_polish.blend", "MemoryDisc_Root", "memory-disc.glb"),
    ("arcane_ring_step5_polish.blend", "ArcaneRing_Root", "arcane-ring.glb"),
]


def prepare_materials_for_gltf():
    for mat in bpy.data.materials:
        if mat.name not in MAT_OVERRIDES:
            continue
        spec = MAT_OVERRIDES[mat.name]
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = hex_rgba(spec["color"], spec.get("alpha", 1.0))
        bsdf.inputs["Metallic"].default_value = spec["metallic"]
        bsdf.inputs["Roughness"].default_value = spec["roughness"]
        if "alpha" in spec and spec["alpha"] < 1.0:
            bsdf.inputs["Alpha"].default_value = spec["alpha"]
            if hasattr(mat, "blend_method"):
                mat.blend_method = "BLEND"
        if "emit" in spec:
            bsdf.inputs["Emission Color"].default_value = hex_rgba(spec["emit"])
            bsdf.inputs["Emission Strength"].default_value = spec.get("emit_str", 1.0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


for blend_name, root_name, glb_name in EXPORTS:
    blend_path = os.path.join(SCENES_DIR, blend_name)
    out_path = os.path.join(OUT_DIR, glb_name)
    print(f"\n=== EXPORTING {blend_name} -> {glb_name} ===")
    bpy.ops.wm.open_mainfile(filepath=blend_path)

    # Reset root preview tilt so exported .glb sits cleanly upright facing -Y (becomes +Z/-Z in glTF Y-up)
    root = bpy.data.objects.get(root_name)
    if root:
        root.rotation_euler = (0.0, 0.0, 0.0)
        root.location = (0.0, 0.0, 0.0)

    prepare_materials_for_gltf()

    # Select only root + mesh children (exclude cameras & lights)
    bpy.ops.object.select_all(action="DESELECT")
    selected_cnt = 0
    for obj in bpy.data.objects:
        if obj.type in ("MESH", "EMPTY"):
            obj.select_set(True)
            selected_cnt += 1

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    size_kb = os.path.getsize(out_path) / 1024.0
    print(f"Exported {glb_name}: {selected_cnt} objects, {size_kb:.1f} KB")

print("\n=== ALL 5 GLB EXPORTS COMPLETE ===")
