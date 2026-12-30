"""Build black ribbon bow choker with tails, standalone 3D Om pendant, and lace strap in Blender."""

from __future__ import annotations

import math
import pathlib
import shutil

import bpy
from mathutils import Euler, Vector

ROOT = pathlib.Path(__file__).resolve().parents[1]
REF_VRM = ROOT / ".scratch" / "vrm_inspect" / "AvatarSample_A.vrm"
SCULPTED_GLB = ROOT / ".scratch" / "vrm_inspect" / "may_sculpted_temp.glb"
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


def add_ribbon_curve(
    name: str,
    points: list[tuple[float, float, float]],
    width: float,
    extrude: float,
    mat: bpy.types.Material,
) -> bpy.types.Object:
    curve = bpy.data.curves.new(f"{name}_Curve", type="CURVE")
    curve.dimensions = "3D"
    curve.extrude = extrude
    curve.bevel_depth = width
    curve.bevel_resolution = 2
    spline = curve.splines.new("NURBS")
    spline.points.add(len(points) - 1)
    for i, p in enumerate(points):
        spline.points[i].co = (p[0], p[1], p[2], 1.0)
    spline.use_endpoint_u = True
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    shade_smooth(obj)
    obj.data.materials.append(mat)
    return obj


def main() -> None:
    clear_scene()
    if SCULPTED_GLB.exists():
        bpy.ops.import_scene.gltf(filepath=str(SCULPTED_GLB))
    else:
        if not REF_GLB.exists():
            shutil.copyfile(REF_VRM, REF_GLB)
        bpy.ops.import_scene.gltf(filepath=str(REF_GLB))

    body = next(
        (o for o in bpy.data.objects if o.type == "MESH" and "body" in o.name.lower()), None
    )
    if body is None:
        raise RuntimeError("Could not find Body mesh")

    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_body = body.evaluated_get(depsgraph)

    def ray_front(z_height: float, x_pos: float = 0.0) -> Vector:
        ok, loc, _, _ = eval_body.ray_cast(Vector((x_pos, 0.8, z_height)), Vector((0.0, -1.0, 0.0)))
        return loc if ok else Vector((x_pos, 0.08, z_height))

    # Blender Z-up aligns directly with glTF Y-up (glTF -Z front maps to Blender +Y)
    neck_front = ray_front(1.304, 0.0)
    neck_rx = 0.0455
    neck_ry = 0.0455
    neck_center_y = neck_front.y - 0.0432

    # Rest 3D Om pendant right inside the D-cup cleavage above the scooped crimson sweater
    pendant_z = 1.182
    pendant_y = ray_front(1.182, 0.0).y + 0.012

    mat_ribbon = make_material(
        "MayBlackRibbon", (0.015, 0.012, 0.016, 1.0), metallic=0.06, roughness=0.38
    )
    mat_silver = make_material(
        "MaySilverMetal", (0.90, 0.88, 0.92, 1.0), metallic=0.98, roughness=0.14
    )
    mat_om = make_material(
        "MayOmMetallic",
        (0.95, 0.86, 0.78, 1.0),
        metallic=0.98,
        roughness=0.14,
        emission=(0.95, 0.16, 0.28, 1.0),
        emission_strength=0.28,
    )

    created_objs: list[bpy.types.Object] = []

    # 1. Black Satin Ribbon Choker around neck
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=64,
        radius=1.0,
        depth=0.014,
        end_fill_type="NOTHING",
        location=(0.0, neck_center_y, 1.303),
    )
    choker = bpy.context.active_object
    choker.name = "May_Choker"
    choker.scale = (neck_rx, neck_ry, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    solid = choker.modifiers.new("Solidify", "SOLIDIFY")
    solid.thickness = 0.0022
    solid.offset = 1.0
    bpy.ops.object.modifier_apply(modifier=solid.name)
    shade_smooth(choker)
    choker.data.materials.append(mat_ribbon)
    created_objs.append(choker)

    bow_y = neck_center_y + neck_ry + 0.004
    # Bow loops (left & right satin loops like reference image)
    for side, sx, rot_z in (("L", -0.014, -0.22), ("R", 0.014, 0.22)):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.012,
            minor_radius=0.0038,
            major_segments=28,
            minor_segments=10,
            location=(sx, bow_y + 0.003, 1.302),
            rotation=(math.radians(82), math.radians(15 if sx < 0 else -15), rot_z),
        )
        loop = bpy.context.active_object
        loop.name = f"May_ChokerBow_{side}"
        loop.scale = (1.15, 0.65, 0.55)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        shade_smooth(loop)
        loop.data.materials.append(mat_ribbon)
        created_objs.append(loop)

    # Small metallic pearl/clasp knot at center of bow
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=20,
        ring_count=12,
        radius=0.0048,
        location=(0.0, bow_y + 0.006, 1.301),
    )
    knot = bpy.context.active_object
    knot.name = "May_ChokerKnot"
    shade_smooth(knot)
    knot.data.materials.append(mat_silver)
    created_objs.append(knot)

    # Slender black satin ribbon tails hugging sculpted bust & crimson sweater (+7mm)
    tail_z_levels = (1.296, 1.262, 1.224, 1.186, 1.150, 1.118)
    tail_x_spread = (0.008, 0.020, 0.029, 0.034, 0.033, 0.030)
    for side_tag, sign in (("L", -1.0), ("R", 1.0)):
        pts = []
        for tz, tx in zip(tail_z_levels, tail_x_spread, strict=True):
            px = sign * tx
            surf = ray_front(tz, px)
            pts.append((px, surf.y + 0.007, tz))
        created_objs.append(
            add_ribbon_curve(
                f"May_ChokerTail_{side_tag}", pts, width=0.0014, extrude=0.0028, mat=mat_ribbon
            )
        )

    # 2. Delicate Silver Necklace Chain + Standalone 3D Om (ॐ) Pendant nestled in cleavage
    chain_pts = [
        (-neck_rx * 0.85, neck_center_y + 0.005, 1.297),
        (-0.036, ray_front(1.268, -0.036).y + 0.006, 1.268),
        (-0.022, ray_front(1.236, -0.022).y + 0.006, 1.236),
        (-0.008, ray_front(pendant_z + 0.020, -0.008).y + 0.008, pendant_z + 0.020),
        (0.0, pendant_y + 0.002, pendant_z + 0.018),
        (0.008, ray_front(pendant_z + 0.020, 0.008).y + 0.008, pendant_z + 0.020),
        (0.022, ray_front(1.236, 0.022).y + 0.006, 1.236),
        (0.036, ray_front(1.268, 0.036).y + 0.006, 1.268),
        (neck_rx * 0.85, neck_center_y + 0.005, 1.297),
    ]
    chain_obj = add_ribbon_curve(
        "May_NecklaceChain", chain_pts, width=0.0010, extrude=0.0, mat=mat_silver
    )
    created_objs.append(chain_obj)

    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.0026,
        minor_radius=0.0009,
        major_segments=24,
        minor_segments=10,
        location=(0.0, pendant_y + 0.002, pendant_z + 0.017),
        rotation=(0.0, math.radians(90), 0.0),
    )
    bail = bpy.context.active_object
    bail.name = "May_OmBail"
    shade_smooth(bail)
    bail.data.materials.append(mat_silver)
    created_objs.append(bail)

    bpy.ops.object.text_add(location=(0.0, pendant_y + 0.002, pendant_z - 0.002))
    om_txt = bpy.context.active_object
    om_txt.name = "May_OmSymbol"
    om_txt.data.body = "\u0950"
    font_path = r"C:\Windows\Fonts\Nirmala.ttc"
    if pathlib.Path(font_path).is_file():
        om_txt.data.font = bpy.data.fonts.load(font_path)
    om_txt.data.align_x = "CENTER"
    om_txt.data.align_y = "CENTER"
    om_txt.data.size = 0.034
    om_txt.data.extrude = 0.0026
    om_txt.data.bevel_depth = 0.00065
    om_txt.data.bevel_resolution = 3
    om_txt.rotation_euler = Euler((math.radians(80), 0.0, math.pi), "XYZ")
    bpy.ops.object.convert(target="MESH")
    shade_smooth(om_txt)
    om_txt.data.materials.append(mat_om)
    created_objs.append(om_txt)

    # 3. Black Lace Bra Strap on viewer's LEFT (+X) curving smoothly into lace cup
    def ray_shoulder(x_pos: float, y_pos: float) -> Vector:
        ok, loc, _, _ = eval_body.ray_cast(Vector((x_pos, y_pos, 1.285)), Vector((0.0, 0.0, -1.0)))
        if ok and 1.20 < loc.z < 1.28:
            return loc
        return Vector((x_pos, y_pos, 1.252))

    cb_back = ray_shoulder(0.082, -0.015)
    cb_top = ray_shoulder(0.074, 0.018)
    ch_upper = ray_front(1.226, 0.066)
    ch_mid = ray_front(1.196, 0.063)
    ch_cup = ray_front(1.173, 0.062)
    strap = add_ribbon_curve(
        "May_LaceStrap_L",
        [
            (0.082, -0.015, cb_back.z + 0.008),
            (0.074, 0.018, cb_top.z + 0.009),
            (0.066, ch_upper.y + 0.009, 1.226),
            (0.063, ch_mid.y + 0.008, 1.196),
            (0.062, ch_cup.y + 0.005, 1.173),
        ],
        width=0.0011,
        extrude=0.0014,
        mat=mat_ribbon,
    )
    created_objs.append(strap)

    # Whisper-thin matte black scalloped lace bra cup peek nestled cleanly inside crimson neckline
    mat_lace = make_material(
        "MayBlackLace", (0.007, 0.005, 0.009, 1.0), metallic=0.0, roughness=0.86
    )
    rows, cols = 9, 9
    cup_verts: list[tuple[float, float, float]] = []
    cup_faces: list[tuple[int, int, int, int]] = []
    for ri in range(rows):
        v = ri / (rows - 1)  # 0 at neckline, 1 at top apex
        z_cur = 1.142 + v * (1.175 - 1.142)
        half_w = (1.0 - v * 0.90) * 0.022
        for ci in range(cols):
            u = (ci / (cols - 1)) * 2.0 - 1.0  # -1..+1
            x_cur = 0.062 + u * half_w
            surf = ray_front(z_cur, x_cur)
            scallop = 0.0008 * math.sin(v * math.pi * 5.0) if abs(u) > 0.72 else 0.0
            cup_verts.append((x_cur, surf.y + 0.0020 + scallop, z_cur))
    for ri in range(rows - 1):
        for ci in range(cols - 1):
            a = ri * cols + ci
            b = a + 1
            c = a + cols + 1
            d = a + cols
            cup_faces.append((a, b, c, d))

    cup_mesh = bpy.data.meshes.new("May_LaceCupMesh")
    cup_mesh.from_pydata(cup_verts, [], cup_faces)
    cup_mesh.update()
    cup_obj = bpy.data.objects.new("May_LaceCupPeek_L", cup_mesh)
    bpy.context.collection.objects.link(cup_obj)
    shade_smooth(cup_obj)
    cup_obj.data.materials.append(mat_lace)
    solid_cup = cup_obj.modifiers.new("Solidify", "SOLIDIFY")
    solid_cup.thickness = 0.0007
    solid_cup.offset = 1.0
    bpy.context.view_layer.objects.active = cup_obj
    bpy.ops.object.modifier_apply(modifier=solid_cup.name)
    created_objs.append(cup_obj)

    # Bake transforms directly into vertices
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
    print("EXPORTED black bow choker, ribbon tails, lace strap, and standalone Om pendant.")


if __name__ == "__main__":
    main()
