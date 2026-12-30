"""Build a fitted 3D choker, necklace chain, and sculpted Hindu Om (ॐ) pendant in Blender 5.1.2."""

from __future__ import annotations

import math
import pathlib
import shutil

import bpy
from mathutils import Euler, Vector

ROOT = pathlib.Path(__file__).resolve().parents[1]
REF_VRM = ROOT / ".scratch" / "vrm_inspect" / "AvatarSample_A.vrm"
REF_GLB = ROOT / ".scratch" / "vrm_inspect" / "AvatarSample_A_ref.glb"
OUT_GLB = ROOT / ".scratch" / "vrm_inspect" / "pendant.glb"
PREVIEW_PNG = ROOT / ".scratch" / "vrm_inspect" / "pendant_blender_preview.png"


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_material(
    name: str,
    base_color: tuple[float, float, float, float],
    metallic: float,
    roughness: float,
    emission: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = base_color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emission and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def shade_smooth(obj: bpy.types.Object) -> None:
    for poly in obj.data.polygons:
        poly.use_smooth = True


def main() -> None:
    clear_scene()
    if not REF_GLB.exists():
        shutil.copyfile(REF_VRM, REF_GLB)
    bpy.ops.import_scene.gltf(filepath=str(REF_GLB))

    body = next(
        (o for o in bpy.data.objects if o.type == "MESH" and "body" in o.name.lower()), None
    )
    if body is None:
        raise RuntimeError("Could not find Body mesh")

    # Measure actual neck & chest coordinates on Body mesh (filtering out wide cardigan sleeves)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_body = body.evaluated_get(depsgraph)

    def ray_front(z_height: float, x_pos: float = 0.0) -> Vector:
        ok, loc, _, _ = eval_body.ray_cast(Vector((x_pos, 0.8, z_height)), Vector((0.0, -1.0, 0.0)))
        return loc if ok else Vector((x_pos, 0.08, z_height))

    neck_front = ray_front(1.306, 0.0)
    # Body.baked includes the back collar; neck skin front is +0.0225 (~44mm radius)
    neck_rx = 0.0470
    neck_ry = 0.0470
    neck_center_y = neck_front.y - 0.0435
    print(f"Neck front={neck_front.y:.4f} center_y={neck_center_y:.4f} rx={neck_rx:.4f}")

    chest_sternum = ray_front(1.196, 0.0)
    collar_mid = ray_front(1.242, 0.0)

    mat_choker = make_material(
        "MayChokerLeather", (0.014, 0.012, 0.016, 1.0), metallic=0.12, roughness=0.45
    )
    mat_silver = make_material(
        "MaySilverMetal", (0.85, 0.82, 0.86, 1.0), metallic=0.96, roughness=0.16
    )
    mat_onyx = make_material(
        "MayOnyxPlate", (0.018, 0.012, 0.016, 1.0), metallic=0.35, roughness=0.25
    )
    mat_om = make_material(
        "MayOmGoldCrimson",
        (0.95, 0.78, 0.42, 1.0),
        metallic=0.95,
        roughness=0.16,
        emission=(1.0, 0.14, 0.28, 1.0),
        emission_strength=0.45,
    )

    created_objs: list[bpy.types.Object] = []

    # 1. Fitted Gothic Choker Band snugly around neck
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=64,
        radius=1.0,
        depth=0.019,
        end_fill_type="NOTHING",
        location=(0.0, neck_center_y, 1.306),
    )
    choker = bpy.context.active_object
    choker.name = "May_Choker"
    choker.scale = (neck_rx, neck_ry, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    solid = choker.modifiers.new("Solidify", "SOLIDIFY")
    solid.thickness = 0.0028
    solid.offset = 1.0
    bpy.ops.object.modifier_apply(modifier=solid.name)
    shade_smooth(choker)
    choker.data.materials.append(mat_choker)
    created_objs.append(choker)

    # Small crimson-silver O-ring clasp on choker front
    clasp_y = neck_center_y + neck_ry + 0.0035
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.0062,
        minor_radius=0.0015,
        major_segments=32,
        minor_segments=14,
        location=(0.0, clasp_y, 1.304),
        rotation=(math.radians(90), 0.0, 0.0),
    )
    clasp = bpy.context.active_object
    clasp.name = "May_ChokerRing"
    shade_smooth(clasp)
    clasp.data.materials.append(mat_silver)
    created_objs.append(clasp)

    # 2. Delicate curved necklace chain hugging collarbone down to Om medallion
    pendant_z = 1.196
    pendant_y = chest_sternum.y + 0.0085
    chain_pts = [
        Vector((-neck_rx * 0.86, neck_center_y + 0.005, 1.298)),
        Vector((-0.038, ray_front(1.268, -0.038).y + 0.0045, 1.268)),
        Vector((-0.022, collar_mid.y + 0.006, 1.236)),
        Vector((-0.008, pendant_y + 0.002, pendant_z + 0.019)),
        Vector((0.0, pendant_y + 0.001, pendant_z + 0.0165)),
        Vector((0.008, pendant_y + 0.002, pendant_z + 0.019)),
        Vector((0.022, collar_mid.y + 0.006, 1.236)),
        Vector((0.038, ray_front(1.268, 0.038).y + 0.0045, 1.268)),
        Vector((neck_rx * 0.86, neck_center_y + 0.005, 1.298)),
    ]
    curve_data = bpy.data.curves.new("MayChainCurve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 0.00105
    curve_data.bevel_resolution = 4
    spline = curve_data.splines.new("NURBS")
    spline.points.add(len(chain_pts) - 1)
    for idx, pt in enumerate(chain_pts):
        spline.points[idx].co = (pt.x, pt.y, pt.z, 1.0)
    spline.use_endpoint_u = True
    chain_obj = bpy.data.objects.new("May_NecklaceChain", curve_data)
    bpy.context.collection.objects.link(chain_obj)
    bpy.context.view_layer.objects.active = chain_obj
    chain_obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    shade_smooth(chain_obj)
    chain_obj.data.materials.append(mat_silver)
    created_objs.append(chain_obj)

    # 3. 3D Hindu Om (ॐ) Medallion with Onyx Backing + Silver Bezel + Raised Om Relief
    tilt_rad = math.radians(-78)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=48,
        radius=0.0138,
        depth=0.0016,
        location=(0.0, pendant_y - 0.0005, pendant_z),
        rotation=(tilt_rad, 0.0, 0.0),
    )
    disc = bpy.context.active_object
    disc.name = "May_OmDisc"
    shade_smooth(disc)
    disc.data.materials.append(mat_onyx)
    created_objs.append(disc)

    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.0142,
        minor_radius=0.0016,
        major_segments=48,
        minor_segments=14,
        location=(0.0, pendant_y, pendant_z),
        rotation=(tilt_rad, 0.0, 0.0),
    )
    bezel = bpy.context.active_object
    bezel.name = "May_OmBezel"
    shade_smooth(bezel)
    bezel.data.materials.append(mat_silver)
    created_objs.append(bezel)

    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.0028,
        minor_radius=0.0009,
        major_segments=24,
        minor_segments=10,
        location=(0.0, pendant_y + 0.0025, pendant_z + 0.0155),
        rotation=(0.0, math.radians(90), 0.0),
    )
    bail = bpy.context.active_object
    bail.name = "May_OmBail"
    shade_smooth(bail)
    bail.data.materials.append(mat_silver)
    created_objs.append(bail)

    bpy.ops.object.text_add(location=(0.0, pendant_y + 0.0014, pendant_z - 0.0015))
    om_txt = bpy.context.active_object
    om_txt.name = "May_OmSymbol"
    om_txt.data.body = "\u0950"
    font_path = r"C:\Windows\Fonts\Nirmala.ttc"
    if pathlib.Path(font_path).is_file():
        om_txt.data.font = bpy.data.fonts.load(font_path)
    om_txt.data.align_x = "CENTER"
    om_txt.data.align_y = "CENTER"
    om_txt.data.size = 0.022
    om_txt.data.extrude = 0.0013
    om_txt.data.bevel_depth = 0.00035
    om_txt.data.bevel_resolution = 2
    om_txt.rotation_euler = Euler((math.radians(78), 0.0, math.pi), "XYZ")
    bpy.ops.object.convert(target="MESH")
    om_txt.data.materials.append(mat_om)
    created_objs.append(om_txt)

    # Render close-up preview
    bpy.ops.object.light_add(type="AREA", location=(0.25, 0.7, 1.45))
    key = bpy.context.active_object
    key.data.energy = 35
    key.rotation_euler = Euler((math.radians(70), 0.0, math.radians(195)), "XYZ")

    bpy.ops.object.light_add(type="POINT", location=(-0.3, -0.35, 1.35))
    rim = bpy.context.active_object
    rim.data.color = (1.0, 0.12, 0.25)
    rim.data.energy = 28

    bpy.ops.object.camera_add(location=(0.0, 0.40, 1.265))
    cam = bpy.context.active_object
    cam.rotation_euler = Euler((math.radians(90), 0.0, math.pi), "XYZ")
    cam.data.lens = 55
    bpy.context.scene.camera = cam
    bpy.context.scene.render.engine = (
        "BLENDER_EEVEE"
        if "BLENDER_EEVEE"
        in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
        else "BLENDER_EEVEE_NEXT"
    )
    bpy.context.scene.render.resolution_x = 768
    bpy.context.scene.render.resolution_y = 768
    bpy.context.scene.render.filepath = str(PREVIEW_PNG)
    bpy.ops.render.render(write_still=True)

    # Bake all transforms into mesh vertices so grafted nodes need zero local rotation
    bpy.ops.object.select_all(action="DESELECT")
    for obj in created_objs:
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        obj.select_set(False)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in created_objs:
        obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        use_selection=True,
        export_format="GLB",
        export_apply=True,
    )
    print("EXPORTED fitted pendant.glb cleanly.")


if __name__ == "__main__":
    main()
