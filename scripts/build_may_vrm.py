"""Build the customized May AI VRM avatar from CC0 base textures + Blender 3D Om pendant."""

from __future__ import annotations

import io
import json
import pathlib
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE_VRM = ROOT / ".scratch" / "vrm_inspect" / "AvatarSample_A.vrm"
PENDANT_GLB = ROOT / ".scratch" / "vrm_inspect" / "pendant.glb"
OUT_VRM = ROOT / "apps" / "desktop" / "public" / "models" / "may.vrm"


def unpack_glb(path: pathlib.Path) -> tuple[dict, bytearray]:
    data = path.read_bytes()
    magic, version, _ = struct.unpack("<III", data[:12])
    if magic != 0x46546C67 or version != 2:
        raise ValueError(f"Invalid GLB/VRM header in {path}")
    c0_len, c0_type = struct.unpack("<II", data[12:20])
    assert c0_type == 0x4E4F534A
    gltf = json.loads(data[20 : 20 + c0_len].decode("utf-8"))
    c1_off = 20 + c0_len
    c1_len, c1_type = struct.unpack("<II", data[c1_off : c1_off + 8])
    assert c1_type == 0x004E4942
    bin_blob = bytearray(data[c1_off + 8 : c1_off + 8 + c1_len])
    return gltf, bin_blob


def pack_glb(gltf: dict, bin_blob: bytearray, out_path: pathlib.Path) -> None:
    while len(bin_blob) % 4 != 0:
        bin_blob.append(0)
    gltf["buffers"][0]["byteLength"] = len(bin_blob)

    json_bytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total_len))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(bin_blob), 0x004E4942))
        f.write(bin_blob)


def read_image(gltf: dict, bin_blob: bytearray, img_idx: int) -> Image.Image:
    bv = gltf["bufferViews"][gltf["images"][img_idx]["bufferView"]]
    off = bv.get("byteOffset", 0)
    raw = bytes(bin_blob[off : off + bv["byteLength"]])
    return Image.open(io.BytesIO(raw)).convert("RGBA")


def append_bytes(gltf: dict, bin_blob: bytearray, raw: bytes) -> int:
    while len(bin_blob) % 4 != 0:
        bin_blob.append(0)
    off = len(bin_blob)
    bin_blob.extend(raw)
    bv_idx = len(gltf["bufferViews"])
    gltf["bufferViews"].append({"buffer": 0, "byteOffset": off, "byteLength": len(raw)})
    return bv_idx


def replace_image(gltf: dict, bin_blob: bytearray, img_idx: int, im: Image.Image) -> None:
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    bv_idx = append_bytes(gltf, bin_blob, buf.getvalue())
    gltf["images"][img_idx]["bufferView"] = bv_idx
    gltf["images"][img_idx]["mimeType"] = "image/png"


def style_black_hair(im: Image.Image) -> Image.Image:
    """Style jet obsidian-black hair with subtle crimson sheen on highlights."""
    arr = np.array(im, dtype=np.float32)
    h, _w, _ = arr.shape
    lum = (0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]) / 255.0
    y_grad = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]

    # Deep jet-black base with faint crimson-wine tint in glossy highlights
    r = np.clip(10.0 + (lum**1.6) * 58.0 + y_grad * 10.0, 0, 255)
    g = np.clip(9.0 + (lum**2.1) * 26.0, 0, 255)
    b = np.clip(12.0 + (lum**2.0) * 30.0, 0, 255)
    out = np.stack([r, g, b, arr[..., 3]], axis=-1).astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def style_crimson_rim_matcap(im: Image.Image) -> Image.Image:
    """Tint hair rim matcap into dark crimson sheen."""
    arr = np.array(im, dtype=np.float32)
    lum = (0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]) / 255.0
    r = np.clip(lum * 220.0, 0, 255)
    g = np.clip(lum * 20.0, 0, 255)
    b = np.clip(lum * 38.0, 0, 255)
    out = np.stack([r, g, b, arr[..., 3]], axis=-1).astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def style_crimson_iris(im: Image.Image) -> Image.Image:
    arr = np.array(im, dtype=np.float32)
    rgb = arr[..., :3]
    alpha = arr[..., 3]
    lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]) / 255.0
    # Preserve white/highlight pixels, shift iris pigment into glowing crimson-ruby
    r = np.clip(lum * 265.0 + 35.0 * (lum > 0.15), 0, 255)
    g = np.clip((lum**2.3) * 145.0, 0, 255)
    b = np.clip((lum**2.1) * 155.0 + 18.0 * (lum > 0.15), 0, 255)
    out = np.stack([r, g, b, alpha], axis=-1).astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def style_dark_liner(im: Image.Image) -> Image.Image:
    arr = np.array(im, dtype=np.float32)
    # Darken lashes/liner to deep obsidian black with higher contrast
    arr[..., 0] = np.clip(arr[..., 0] * 0.16, 0, 255)
    arr[..., 1] = np.clip(arr[..., 1] * 0.12, 0, 255)
    arr[..., 2] = np.clip(arr[..., 2] * 0.14, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


def style_face_gothic(im: Image.Image) -> Image.Image:
    # Cool porcelain skin + subtle gothic lower-eye shadow + dark black-plum lipstick
    arr = np.array(im, dtype=np.float32)
    # Slightly cooler pale gothic skin tone
    arr[..., 0] = np.clip(arr[..., 0] * 0.96, 0, 255)
    arr[..., 1] = np.clip(arr[..., 1] * 0.93, 0, 255)
    arr[..., 2] = np.clip(arr[..., 2] * 0.95, 0, 255)
    base = Image.fromarray(arr.astype(np.uint8), mode="RGBA")

    w, h = base.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    # Lip region on VRoid Face_00 UV (centered near x=0.50*w, y=0.752*h)
    lx, ly = int(w * 0.50), int(h * 0.754)
    draw.ellipse(
        [lx - int(w * 0.044), ly - int(h * 0.010), lx + int(w * 0.044), ly + int(h * 0.010)],
        fill=(14, 5, 10, 245),
    )
    # Subtle gothic undereye smokiness
    for ex in (int(w * 0.355), int(w * 0.645)):
        ey = int(h * 0.585)
        draw.ellipse(
            [ex - int(w * 0.052), ey - int(h * 0.014), ex + int(w * 0.052), ey + int(h * 0.017)],
            fill=(18, 6, 12, 115),
        )
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=max(2, w // 280)))
    return Image.alpha_composite(base, overlay)


def style_body_porcelain(im: Image.Image) -> Image.Image:
    arr = np.array(im, dtype=np.float32)
    arr[..., 0] = np.clip(arr[..., 0] * 0.95, 0, 255)
    arr[..., 1] = np.clip(arr[..., 1] * 0.92, 0, 255)
    arr[..., 2] = np.clip(arr[..., 2] * 0.94, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


def style_gothic_top(im: Image.Image) -> Image.Image:
    arr = np.array(im, dtype=np.float32)
    r, g, b, a = arr[..., 0], arr[..., 1], arr[..., 2], arr[..., 3]
    # Detect teal/blue ribbons (b substantially higher than r) -> turn rich crimson
    is_ribbon = (b > r + 18) & (b > 50)
    # Turn warm cream fabric into matte obsidian black preserving cloth fold shading
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    cloth_r = np.clip(lum * 38.0, 0, 255)
    cloth_g = np.clip(lum * 28.0, 0, 255)
    cloth_b = np.clip(lum * 34.0, 0, 255)

    rib_r = np.clip(lum * 260.0 + 35.0, 0, 255)
    rib_g = np.clip(lum * 22.0, 0, 255)
    rib_b = np.clip(lum * 42.0, 0, 255)

    out_r = np.where(is_ribbon, rib_r, cloth_r)
    out_g = np.where(is_ribbon, rib_g, cloth_g)
    out_b = np.where(is_ribbon, rib_b, cloth_b)
    out = np.stack([out_r, out_g, out_b, a], axis=-1).astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def style_gothic_skirt(im: Image.Image) -> Image.Image:
    """Style black gothic skirt with crimson-silver belt accents."""
    arr = np.array(im, dtype=np.float32)
    r, g, b, a = arr[..., 0], arr[..., 1], arr[..., 2], arr[..., 3]
    is_brown_belt = (r > b + 15) & (r > 60)
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    out_r = np.where(is_brown_belt, np.clip(lum * 220.0 + 30.0, 0, 255), np.clip(r * 0.65, 0, 255))
    out_g = np.where(is_brown_belt, np.clip(lum * 18.0, 0, 255), np.clip(g * 0.55, 0, 255))
    out_b = np.where(is_brown_belt, np.clip(lum * 36.0, 0, 255), np.clip(b * 0.62, 0, 255))
    return Image.fromarray(
        np.stack([out_r, out_g, out_b, a], axis=-1).astype(np.uint8), mode="RGBA"
    )


def lengthen_straight_hair(gltf: dict, bin_blob: bytearray) -> None:
    """Smoothly lengthen back/side straight hair down past shoulders while keeping bangs intact."""
    hair_mesh = gltf["meshes"][2]
    modified_accessors: set[int] = set()
    for prim in hair_mesh["primitives"]:
        acc_idx = prim["attributes"]["POSITION"]
        if acc_idx in modified_accessors:
            continue
        modified_accessors.add(acc_idx)
        acc = gltf["accessors"][acc_idx]
        bv = gltf["bufferViews"][acc["bufferView"]]
        stride = bv.get("byteStride", 12)
        off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        cnt = acc["count"]
        raw = (
            np.frombuffer(bin_blob[off : off + cnt * stride], dtype=np.uint8)
            .reshape(cnt, stride)
            .copy()
        )
        pos = np.frombuffer(raw[:, :12].tobytes(), dtype=np.float32).reshape(cnt, 3).copy()

        # Bangs stay forward (z < -0.045); back & side hair lengthens smoothly down
        y = pos[:, 1]
        z = pos[:, 2]
        mask = (y < 1.40) & (z > -0.045)
        if np.any(mask):
            t = np.clip((1.40 - y[mask]) / 0.11, 0.0, 1.8)
            pos[mask, 1] = y[mask] - 0.25 * t
            pos[mask, 2] = z[mask] + 0.022 * t

        raw[:, :12] = np.frombuffer(pos.astype(np.float32).tobytes(), dtype=np.uint8).reshape(
            cnt, 12
        )
        bin_blob[off : off + cnt * stride] = raw.tobytes()
        acc["min"] = [float(pos[:, 0].min()), float(pos[:, 1].min()), float(pos[:, 2].min())]
        acc["max"] = [float(pos[:, 0].max()), float(pos[:, 1].max()), float(pos[:, 2].max())]


def node_world_translation(gltf: dict, target_idx: int) -> np.ndarray:
    parents: dict[int, int] = {}
    for i, n in enumerate(gltf["nodes"]):
        for ch in n.get("children", []):
            parents[ch] = i
    pos = np.zeros(3, dtype=np.float32)
    cur: int | None = target_idx
    while cur is not None:
        t = gltf["nodes"][cur].get("translation")
        if t:
            pos += np.array(t, dtype=np.float32)
        cur = parents.get(cur)
    return pos


def graft_pendant_meshes(gltf: dict, bin_blob: bytearray, p_gltf: dict, p_bin: bytearray) -> None:
    """Copy Blender-sculpted choker, Om pendant, and earrings onto VRM skeleton."""
    head_idx = next(i for i, n in enumerate(gltf["nodes"]) if n.get("name") == "J_Bip_C_Head")
    neck_idx = next(i for i, n in enumerate(gltf["nodes"]) if n.get("name") == "J_Bip_C_Neck")
    chest_idx = next(
        i for i, n in enumerate(gltf["nodes"]) if n.get("name") == "J_Bip_C_UpperChest"
    )
    head_world = node_world_translation(gltf, head_idx)
    neck_world = node_world_translation(gltf, neck_idx)
    chest_world = node_world_translation(gltf, chest_idx)

    # Copy materials from pendant.glb
    mat_map: dict[int, int] = {}
    for mi, mat in enumerate(p_gltf.get("materials", [])):
        new_mat = dict(mat)
        new_mat["name"] = f"MayPendant_{mat.get('name', mi)}"
        mat_map[mi] = len(gltf["materials"])
        gltf["materials"].append(new_mat)

    def copy_accessor(
        acc_idx: int, transform_pos: np.ndarray | None = None, flip_z: bool = False
    ) -> int:
        src_acc = p_gltf["accessors"][acc_idx]
        src_bv = p_gltf["bufferViews"][src_acc["bufferView"]]
        stride = src_bv.get("byteStride")
        off = src_bv.get("byteOffset", 0) + src_acc.get("byteOffset", 0)
        cnt = src_acc["count"]
        comp_bytes = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}[
            src_acc["componentType"]
        ]
        ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[src_acc["type"]]
        elem_size = comp_bytes * ncomp

        if stride and stride != elem_size:
            raw = (
                np.frombuffer(p_bin[off : off + cnt * stride], dtype=np.uint8)
                .reshape(cnt, stride)[:, :elem_size]
                .tobytes()
            )
        else:
            raw = bytes(p_bin[off : off + cnt * elem_size])

        new_acc = {
            "componentType": src_acc["componentType"],
            "count": cnt,
            "type": src_acc["type"],
        }
        if src_acc["type"] == "VEC3" and src_acc["componentType"] == 5126:
            arr = np.frombuffer(raw, dtype=np.float32).reshape(cnt, 3).copy()
            if transform_pos is not None:
                arr -= transform_pos[None, :]
            raw = arr.astype(np.float32).tobytes()
            new_acc["min"] = [
                float(arr[:, 0].min()),
                float(arr[:, 1].min()),
                float(arr[:, 2].min()),
            ]
            new_acc["max"] = [
                float(arr[:, 0].max()),
                float(arr[:, 1].max()),
                float(arr[:, 2].max()),
            ]
        elif "min" in src_acc and "max" in src_acc:
            new_acc["min"] = src_acc["min"]
            new_acc["max"] = src_acc["max"]

        bv_idx = append_bytes(gltf, bin_blob, raw)
        new_acc["bufferView"] = bv_idx
        out_idx = len(gltf["accessors"])
        gltf["accessors"].append(new_acc)
        return out_idx

    # Traverse pendant.glb nodes
    for p_node in p_gltf.get("nodes", []):
        if "mesh" not in p_node:
            continue
        nm = p_node.get("name", "PendantPart")
        low_nm = nm.lower()
        if "earring" in low_nm:
            parent_idx = head_idx
            parent_world = head_world
        elif "choker" in low_nm:
            parent_idx = neck_idx
            parent_world = neck_world
        else:
            parent_idx = chest_idx
            parent_world = chest_world

        # Account for node translation on p_node (baked transforms default to zero)
        node_trans = np.array(p_node.get("translation", [0.0, 0.0, 0.0]), dtype=np.float32)
        src_mesh = p_gltf["meshes"][p_node["mesh"]]
        new_prims = []
        for prim in src_mesh["primitives"]:
            new_attrs = {}
            for attr_name, acc_idx in prim["attributes"].items():
                if attr_name == "POSITION":
                    new_attrs[attr_name] = copy_accessor(
                        acc_idx, transform_pos=(parent_world - node_trans)
                    )
                else:
                    new_attrs[attr_name] = copy_accessor(acc_idx)
            new_prim: dict = {"attributes": new_attrs, "mode": prim.get("mode", 4)}
            if "indices" in prim:
                new_prim["indices"] = copy_accessor(prim["indices"])
            if "material" in prim:
                new_prim["material"] = mat_map[prim["material"]]
            new_prims.append(new_prim)

        mesh_idx = len(gltf["meshes"])
        gltf["meshes"].append({"name": nm, "primitives": new_prims})
        node_idx = len(gltf["nodes"])
        new_node: dict = {"name": nm, "mesh": mesh_idx}
        if "rotation" in p_node:
            new_node["rotation"] = p_node["rotation"]
        gltf["nodes"].append(new_node)
        gltf["nodes"][parent_idx].setdefault("children", []).append(node_idx)


def main() -> None:
    gltf, bin_blob = unpack_glb(BASE_VRM)
    p_gltf, p_bin = unpack_glb(PENDANT_GLB)

    # 1. Repaint character textures to black hair + red-and-black goth aesthetic
    for idx in (20, 24, 25, 26):
        replace_image(gltf, bin_blob, idx, style_black_hair(read_image(gltf, bin_blob, idx)))
    replace_image(gltf, bin_blob, 22, style_crimson_rim_matcap(read_image(gltf, bin_blob, 22)))
    replace_image(gltf, bin_blob, 8, style_black_hair(read_image(gltf, bin_blob, 8)))
    replace_image(gltf, bin_blob, 9, style_crimson_iris(read_image(gltf, bin_blob, 9)))
    replace_image(gltf, bin_blob, 5, style_dark_liner(read_image(gltf, bin_blob, 5)))
    replace_image(gltf, bin_blob, 7, style_dark_liner(read_image(gltf, bin_blob, 7)))
    replace_image(gltf, bin_blob, 11, style_face_gothic(read_image(gltf, bin_blob, 11)))
    replace_image(gltf, bin_blob, 15, style_body_porcelain(read_image(gltf, bin_blob, 15)))
    replace_image(gltf, bin_blob, 17, style_gothic_top(read_image(gltf, bin_blob, 17)))
    replace_image(gltf, bin_blob, 18, style_gothic_skirt(read_image(gltf, bin_blob, 18)))
    replace_image(gltf, bin_blob, 19, style_gothic_top(read_image(gltf, bin_blob, 19)))

    # 2. Lengthen back/side hair cleanly into long straight crimson locks
    lengthen_straight_hair(gltf, bin_blob)

    # 3. Graft Blender-sculpted 3D choker + Hindu Om pendant onto skeleton
    graft_pendant_meshes(gltf, bin_blob, p_gltf, p_bin)

    # 4. Update VRM metadata cleanly
    meta = gltf.get("extensions", {}).get("VRM", {}).get("meta", {})
    if meta:
        meta["title"] = "May"
        meta["author"] = "May AI Contributors"

    pack_glb(gltf, bin_blob, OUT_VRM)
    print(f"BUILT {OUT_VRM} ({OUT_VRM.stat().st_size / 1048576:.2f} MB)")


if __name__ == "__main__":
    main()
