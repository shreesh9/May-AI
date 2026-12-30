"""Build the customized May AI VRM avatar matching reference outfit, D-cup bust, and physics."""

from __future__ import annotations

import io
import json
import pathlib
import struct
import sys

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
    """Style jet-black anime hair with crisp soft dark highlights."""
    arr = np.array(im, dtype=np.float32)
    lum = (0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]) / 255.0
    r = np.clip(11.0 + (lum**1.6) * 46.0, 0, 255)
    g = np.clip(10.0 + (lum**1.7) * 38.0, 0, 255)
    b = np.clip(14.0 + (lum**1.7) * 42.0, 0, 255)
    return Image.fromarray(np.stack([r, g, b, arr[..., 3]], axis=-1).astype(np.uint8), mode="RGBA")


def style_crimson_iris(im: Image.Image) -> Image.Image:
    """Shift iris texture into luminous ruby-crimson eyes matching reference."""
    arr = np.array(im, dtype=np.float32)
    rgb = arr[..., :3]
    alpha = arr[..., 3]
    lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]) / 255.0
    r = np.clip(lum * 270.0 + 40.0 * (lum > 0.12), 0, 255)
    g = np.clip((lum**2.4) * 125.0, 0, 255)
    b = np.clip((lum**2.2) * 135.0 + 18.0 * (lum > 0.12), 0, 255)
    return Image.fromarray(np.stack([r, g, b, alpha], axis=-1).astype(np.uint8), mode="RGBA")


def style_dark_liner(im: Image.Image) -> Image.Image:
    arr = np.array(im, dtype=np.float32)
    arr[..., 0] = np.clip(arr[..., 0] * 0.14, 0, 255)
    arr[..., 1] = np.clip(arr[..., 1] * 0.10, 0, 255)
    arr[..., 2] = np.clip(arr[..., 2] * 0.12, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


def style_face_reference(im: Image.Image) -> tuple[Image.Image, np.ndarray]:
    """Pale porcelain anime skin with soft natural blush; also returns exact RGB skin tone."""
    arr = np.array(im, dtype=np.float32)
    arr[..., 0] = np.clip(arr[..., 0] * 0.99, 0, 255)
    arr[..., 1] = np.clip(arr[..., 1] * 0.95, 0, 255)
    arr[..., 2] = np.clip(arr[..., 2] * 0.96, 0, 255)
    h, w, _ = arr.shape
    skin_rgb = np.median(
        arr[int(h * 0.58) : int(h * 0.68), int(w * 0.30) : int(w * 0.42), :3],
        axis=(0, 1),
    )
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA"), skin_rgb


def _read_prim_pos_uv_tris(
    gltf: dict, bin_blob: bytearray, prim: dict
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    def _read(attr: str) -> np.ndarray:
        acc = gltf["accessors"][prim["attributes"][attr]]
        bv = gltf["bufferViews"][acc["bufferView"]]
        nc = 3 if acc["type"] == "VEC3" else 2
        st = bv.get("byteStride", nc * 4)
        off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        raw = np.frombuffer(bin_blob[off : off + acc["count"] * st], dtype=np.uint8).reshape(
            acc["count"], st
        )
        return np.frombuffer(raw[:, : nc * 4].tobytes(), dtype=np.float32).reshape(-1, nc)

    ia = gltf["accessors"][prim["indices"]]
    ibv = gltf["bufferViews"][ia["bufferView"]]
    ioff = ibv.get("byteOffset", 0) + ia.get("byteOffset", 0)
    dt = np.uint16 if ia["componentType"] == 5123 else np.uint32
    tris = np.frombuffer(
        bin_blob[ioff : ioff + ia["count"] * (2 if dt == np.uint16 else 4)], dtype=dt
    ).reshape(-1, 3)
    return _read("POSITION"), _read("TEXCOORD_0"), tris


def style_body_cleavage_skin(
    im: Image.Image, skin_rgb: np.ndarray, gltf: dict, bin_blob: bytearray
) -> Image.Image:
    """Match face porcelain skin across shoulders & cleavage with soft bust contour shading."""
    arr = np.array(im, dtype=np.float32)
    w, h = im.size

    # Blend entire upper body UV (v < 0.48) smoothly toward exact face porcelain tone
    y_cut = int(h * 0.48)
    orig = arr[:y_cut, :, :3]
    lum = (0.299 * orig[..., 0] + 0.587 * orig[..., 1] + 0.114 * orig[..., 2]) / 255.0
    # Keep chest/shoulders bright porcelain matching the face seamlessly
    shade = np.clip(0.99 + (lum - 0.88) * 0.18, 0.94, 1.03)
    for c in range(3):
        arr[:y_cut, :, c] = np.clip(skin_rgb[c] * shade, 0, 255)

    # Clear original camisole torso block completely so bare cleavage is pure smooth skin
    arr[: int(h * 0.46), int(w * 0.24) : int(w * 0.76), :3] = skin_rgb

    # Paint anatomical cleavage contour + delicate black lace bra cup peek directly on 3D chest UVs
    pos, uv, tris = _read_prim_pos_uv_tris(gltf, bin_blob, gltf["meshes"][1]["primitives"][0])
    tp = pos[tris].mean(axis=1)
    tu = uv[tris].mean(axis=1)
    chest_tris = (
        (tp[:, 2] < -0.02) & (tp[:, 1] > 1.07) & (tp[:, 1] < 1.28) & (np.abs(tp[:, 0]) < 0.16)
    )

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    shadow_col = (
        int(max(0, skin_rgb[0] * 0.72)),
        int(max(0, skin_rgb[1] * 0.56)),
        int(max(0, skin_rgb[2] * 0.56)),
    )
    for idx in np.flatnonzero(chest_tris):
        x3, y3, _ = tp[idx]
        u3, v3 = tu[idx]
        px = int(np.clip(u3, 0.0, 1.0) * (w - 1))
        py = int(np.clip(v3, 0.0, 1.0) * (h - 1))
        # Deep D-cup cleavage hollow line + upper rounded inner bust curve
        cleav_w = np.exp(-((x3 / 0.014) ** 2)) * np.exp(-(((y3 - 1.158) / 0.040) ** 2))
        clav_w = np.exp(-(((y3 - 1.240) / 0.009) ** 2)) * (
            np.clip(1.0 - np.abs(np.abs(x3) - 0.052) / 0.045, 0.0, 1.0)
        )
        bust_w = 0.0
        for sgn in (-1.0, 1.0):
            dx = (x3 - sgn * 0.042) / 0.036
            dy = (y3 - 1.136) / 0.024
            bust_w = max(bust_w, float(np.exp(-(dx * dx + dy * dy))))
        alpha = int(np.clip(cleav_w * 230.0 + clav_w * 52.0 + bust_w * 85.0, 0, 235))
        if alpha > 8:
            r_px = max(6, w // 95)
            draw.ellipse([px - r_px, py - r_px, px + r_px, py + r_px], fill=(*shadow_col, alpha))

    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=max(10, w // 85)))
    base = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    comp = Image.alpha_composite(base, overlay)

    # Mask Body skin alpha=0 well underneath the crimson sweater so bust bounce never pokes skin out
    comp_arr = np.array(comp, dtype=np.float32)
    p3_b = pos[tris]
    u3_b = uv[tris]
    hide_cut = _scoop_neck_y(p3_b[..., 0], p3_b[..., 2]) - 0.026
    below_sweater = (hide_cut - p3_b[..., 1]) * (np.abs(p3_b[..., 0]) < 0.145)
    body_hide = np.max(below_sweater, axis=1) > -0.005
    for ti in np.flatnonzero(body_hide):
        tu_v = np.clip(u3_b[ti, :, 0], 0.0, 1.0) * (w - 1)
        tv_v = np.clip(u3_b[ti, :, 1], 0.0, 1.0) * (h - 1)
        x0, x1 = max(0, int(np.floor(tu_v.min())) - 1), min(w - 1, int(np.ceil(tu_v.max())) + 1)
        y0, y1 = max(0, int(np.floor(tv_v.min())) - 1), min(h - 1, int(np.ceil(tv_v.max())) + 1)
        denom = (tv_v[1] - tv_v[2]) * (tu_v[0] - tu_v[2]) + (tu_v[2] - tu_v[1]) * (
            tv_v[0] - tv_v[2]
        )
        if x1 < x0 or y1 < y0 or abs(denom) < 1e-4:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        w0 = ((tv_v[1] - tv_v[2]) * (gx - tu_v[2]) + (tu_v[2] - tu_v[1]) * (gy - tu_v[2])) / denom
        w1 = ((tv_v[2] - tv_v[0]) * (gx - tu_v[2]) + (tu_v[0] - tu_v[2]) * (gy - tu_v[2])) / denom
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -0.04) & (w1 >= -0.04) & (w2 >= -0.04)
        if not np.any(inside):
            continue
        xw = w0[inside] * p3_b[ti, 0, 0] + w1[inside] * p3_b[ti, 1, 0] + w2[inside] * p3_b[ti, 2, 0]
        yw = w0[inside] * p3_b[ti, 0, 1] + w1[inside] * p3_b[ti, 1, 1] + w2[inside] * p3_b[ti, 2, 1]
        zw = w0[inside] * p3_b[ti, 0, 2] + w1[inside] * p3_b[ti, 1, 2] + w2[inside] * p3_b[ti, 2, 2]
        covered = (yw < (_scoop_neck_y(xw, zw) - 0.026)) & (yw > 0.84) & (np.abs(xw) < 0.142)
        if np.any(covered):
            comp_arr[gy[inside][covered], gx[inside][covered], 3] = 0.0
    return Image.fromarray(comp_arr.astype(np.uint8), mode="RGBA")


def style_smooth_normal_map(im: Image.Image) -> Image.Image:
    """Replace bumpy shirt/camisole normal maps with silky smooth knit/skin normals."""
    w, h = im.size
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    arr[..., 0] = 128
    arr[..., 1] = 128
    arr[..., 2] = 255
    arr[..., 3] = 255
    return Image.fromarray(arr, mode="RGBA")


def _scoop_neck_y(x: np.ndarray, z: np.ndarray) -> np.ndarray:
    """Compute exact 3D off-shoulder sweater neckline Y(x, z) matching May reference image."""
    ax = np.abs(x)
    # Smooth off-shoulder scoop dipping to y=1.132 at center cleavage;
    # gentle curve rounds smoothly into opaque sleeves by |x|=0.152 with no sharp corner peak!
    t = np.clip(ax / 0.122, 0.0, 1.0)
    u_curve = t * t * (1.55 - 0.55 * t)
    front_y = np.where(
        x > 0.0,
        1.132 + 0.044 * u_curve,
        1.132 + 0.062 * u_curve,
    )
    back_y = 1.205 + 0.022 * np.clip(ax / 0.122, 0.0, 1.0)
    is_back = np.clip((z - 0.012) / 0.024, 0.0, 1.0)
    torso_y = front_y * (1.0 - is_back) + back_y * is_back
    ab = np.clip((ax - 0.104) / 0.048, 0.0, 1.0)
    arm_blend = ab * ab * (3.0 - 2.0 * ab)
    return torso_y * (1.0 - arm_blend) + 1.288 * arm_blend


def style_crimson_knit_sweater(im: Image.Image, gltf: dict, bin_blob: bytearray) -> Image.Image:
    """Paint Tops_01 as smooth deep crimson sweater with pixel-clean off-shoulder scoop neckline."""
    arr = np.array(im, dtype=np.float32)
    h, w, _ = arr.shape
    a = arr[..., 3]

    # Subtle vertical knit rib texture (zero buttons/plackets!)
    xx = np.arange(w, dtype=np.float32)[None, :]
    yy = np.arange(h, dtype=np.float32)[:, None]
    rib = np.sin(xx * (2.0 * np.pi / 7.0)) * 0.022 + np.sin(yy * (2.0 * np.pi / 16.0)) * 0.010

    out_r = np.clip(186.0 + rib * 260.0, 0, 255)
    out_g = np.clip(14.0 + rib * 40.0, 0, 255)
    out_b = np.clip(26.0 + rib * 50.0, 0, 255)

    # Fill opaque across torso/center V so no cardigan slit exists
    in_center_v = (
        (yy > int(h * 0.44)) & (yy < int(h * 0.96)) & (xx > int(w * 0.30)) & (xx < int(w * 0.70))
    )
    out_a = np.where(in_center_v | (a > 8), 255.0, 0.0)

    # Rasterize 3D Tops triangles into UV space so neckline cut & soft cuff fold are razor-clean
    pos, uv, tris = _read_prim_pos_uv_tris(gltf, bin_blob, gltf["meshes"][1]["primitives"][4])
    keep_mask = np.ones((h, w), dtype=np.float32)
    edge_shade = np.zeros((h, w), dtype=np.float32)

    p3 = pos[tris]
    u3 = uv[tris]
    y_cut_v = _scoop_neck_y(p3[..., 0], p3[..., 2])
    above_cut = p3[..., 1] - y_cut_v  # > 0 means exposed skin; <= 0 means keep crimson sweater

    # Only inspect triangles near torso/upper sleeves where above_cut could be > -0.025
    near_neck = np.max(above_cut, axis=1) > -0.025
    for ti in np.flatnonzero(near_neck):
        tu = np.clip(u3[ti, :, 0], 0.0, 1.0) * (w - 1)
        tv = np.clip(u3[ti, :, 1], 0.0, 1.0) * (h - 1)
        x0 = max(0, int(np.floor(tu.min())) - 1)
        x1 = min(w - 1, int(np.ceil(tu.max())) + 1)
        y0 = max(0, int(np.floor(tv.min())) - 1)
        y1 = min(h - 1, int(np.ceil(tv.max())) + 1)
        if x1 < x0 or y1 < y0:
            continue
        denom = (tv[1] - tv[2]) * (tu[0] - tu[2]) + (tu[2] - tu[1]) * (tv[0] - tv[2])
        if abs(denom) < 1e-4:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        w0 = ((tv[1] - tv[2]) * (gx - tu[2]) + (tu[2] - tu[1]) * (gy - tv[2])) / denom
        w1 = ((tv[2] - tv[0]) * (gx - tu[2]) + (tu[0] - tu[2]) * (gy - tv[2])) / denom
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -0.04) & (w1 >= -0.04) & (w2 >= -0.04)
        if not np.any(inside):
            continue
        val = (
            w0[inside] * above_cut[ti, 0]
            + w1[inside] * above_cut[ti, 1]
            + w2[inside] * above_cut[ti, 2]
        )
        py_i, px_i = gy[inside], gx[inside]
        keep_mask[py_i, px_i] = np.where(val > 0.0, 0.0, keep_mask[py_i, px_i])
        # Soft ribbed cuff fold band 0..9mm below neckline
        fold = np.clip(1.0 - np.abs(val + 0.0045) / 0.0055, 0.0, 1.0) * (val <= 0.0)
        edge_shade[py_i, px_i] = np.maximum(edge_shade[py_i, px_i], fold)

    out_a = np.where(keep_mask > 0.5, out_a, 0.0)
    out_r = np.clip(out_r * (1.0 - 0.24 * edge_shade), 0, 255)
    out_g = np.clip(out_g * (1.0 - 0.30 * edge_shade), 0, 255)
    out_b = np.clip(out_b * (1.0 - 0.24 * edge_shade), 0, 255)

    return Image.fromarray(
        np.stack([out_r, out_g, out_b, out_a], axis=-1).astype(np.uint8),
        mode="RGBA",
    )


def style_black_skirt(im: Image.Image) -> Image.Image:
    """Keep pleated skirt deep obsidian black."""
    arr = np.array(im, dtype=np.float32)
    lum = (0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]) / 255.0
    out_r = np.clip(lum * 42.0, 0, 255)
    out_g = np.clip(lum * 38.0, 0, 255)
    out_b = np.clip(lum * 44.0, 0, 255)
    return Image.fromarray(
        np.stack([out_r, out_g, out_b, arr[..., 3]], axis=-1).astype(np.uint8),
        mode="RGBA",
    )


def clip_off_shoulder_sweater(gltf: dict, bin_blob: bytearray) -> None:
    """Remove back hood/collar on Body.baked prim 4 and expand sleeves slightly over arm skin."""
    prim = gltf["meshes"][1]["primitives"][4]
    pos_acc = gltf["accessors"][prim["attributes"]["POSITION"]]
    pos_bv = gltf["bufferViews"][pos_acc["bufferView"]]
    stride = pos_bv.get("byteStride", 12)
    off = pos_bv.get("byteOffset", 0) + pos_acc.get("byteOffset", 0)
    cnt = pos_acc["count"]
    raw = (
        np.frombuffer(bin_blob[off : off + cnt * stride], dtype=np.uint8)
        .reshape(cnt, stride)
        .copy()
    )
    pos = np.frombuffer(raw[:, :12].tobytes(), dtype=np.float32).reshape(cnt, 3).copy()

    # Remove collar & back hood triangles; curved neckline cut itself is in UV alpha
    idx_acc = gltf["accessors"][prim["indices"]]
    idx_bv = gltf["bufferViews"][idx_acc["bufferView"]]
    idx_off = idx_bv.get("byteOffset", 0) + idx_acc.get("byteOffset", 0)
    is_u16 = idx_acc["componentType"] == 5123
    dt = np.uint16 if is_u16 else np.uint32
    idx_bytes = idx_acc["count"] * (2 if is_u16 else 4)
    tris = np.frombuffer(bin_blob[idx_off : idx_off + idx_bytes], dtype=dt).reshape(-1, 3)

    tri_pos = pos[tris]
    cx = tri_pos[:, :, 0].mean(axis=1)
    cy = tri_pos[:, :, 1].mean(axis=1)

    # Remove HoodString & Hood skinned triangles completely so no strings swing across cleavage
    joints_list = gltf["skins"][0]["joints"]
    hood_j = [
        ji
        for ji, nidx in enumerate(joints_list)
        if "hood" in gltf["nodes"][nidx].get("name", "").lower()
    ]
    j_acc = gltf["accessors"][prim["attributes"]["JOINTS_0"]]
    j_bv = gltf["bufferViews"][j_acc["bufferView"]]
    j_st = j_bv.get("byteStride", 8)
    j_off = j_bv.get("byteOffset", 0) + j_acc.get("byteOffset", 0)
    j_dt = np.uint16 if j_acc["componentType"] == 5123 else np.uint8
    j_nc = 8 if j_dt == np.uint16 else 4
    j_raw = np.frombuffer(bin_blob[j_off : j_off + cnt * j_st], dtype=np.uint8).reshape(cnt, j_st)
    j_arr = np.frombuffer(j_raw[:, :j_nc].tobytes(), dtype=j_dt).reshape(cnt, 4)
    w_acc = gltf["accessors"][prim["attributes"]["WEIGHTS_0"]]
    w_bv = gltf["bufferViews"][w_acc["bufferView"]]
    w_st = w_bv.get("byteStride", 16)
    w_off = w_bv.get("byteOffset", 0) + w_acc.get("byteOffset", 0)
    w_raw = np.frombuffer(bin_blob[w_off : w_off + cnt * w_st], dtype=np.uint8).reshape(cnt, w_st)
    w_arr = np.frombuffer(w_raw[:, :16].tobytes(), dtype=np.float32).reshape(cnt, 4)
    is_hs_v = np.any(np.isin(j_arr, hood_j) & (w_arr > 0.05), axis=1)
    is_hs_tri = np.any(is_hs_v[tris], axis=1)

    is_hood = ((cy > 1.272) & (np.abs(cx) < 0.145)) | is_hs_tri
    keep = ~is_hood
    kept_tris = tris[keep].astype(dt)
    bv_idx = append_bytes(gltf, bin_blob, kept_tris.tobytes())
    idx_acc["bufferView"] = bv_idx
    idx_acc["byteOffset"] = 0
    idx_acc["count"] = int(keep.sum()) * 3

    # Body.baked prim 0..6 share one POSITION accessor, so only move prim 4 vertices
    tops_v = np.unique(tris)
    is_tops = np.zeros(cnt, dtype=bool)
    is_tops[tops_v] = True

    x, y, z = pos[:, 0], pos[:, 1], pos[:, 2]
    arm_mask = is_tops & (np.abs(x) > 0.14) & (y > 1.13) & (y < 1.32)
    if np.any(arm_mask):
        dy = y[arm_mask] - 1.238
        dz = z[arm_mask] - 0.004
        rad = np.sqrt(dy * dy + dz * dz) + 1e-6
        pos[arm_mask, 1] += 0.0075 * (dy / rad)
        pos[arm_mask, 2] += 0.0075 * (dz / rad)

    torso_puff = is_tops & (np.abs(x) <= 0.16) & (y > 0.85) & (y < 1.26)
    if np.any(torso_puff):
        pos[torso_puff, 2] += np.where(z[torso_puff] < 0.0, -0.009, 0.006)

    raw[:, :12] = np.frombuffer(pos.astype(np.float32).tobytes(), dtype=np.uint8).reshape(cnt, 12)
    bin_blob[off : off + cnt * stride] = raw.tobytes()
    pos_acc["min"] = [float(pos[:, 0].min()), float(pos[:, 1].min()), float(pos[:, 2].min())]
    pos_acc["max"] = [float(pos[:, 0].max()), float(pos[:, 1].max()), float(pos[:, 2].max())]


def sculpt_d_cup_bust(gltf: dict, bin_blob: bytearray) -> None:
    """Sculpt D-cup bust & deep cleavage on Body while keeping Tops slightly clear."""

    # Collect vertex indices of Tops (prim 4) vs Skin (prim 0..3) in the shared vertex buffer
    def _prim_verts(pi: int) -> np.ndarray:
        pr = gltf["meshes"][1]["primitives"][pi]
        ia = gltf["accessors"][pr["indices"]]
        ibv = gltf["bufferViews"][ia["bufferView"]]
        ioff = ibv.get("byteOffset", 0) + ia.get("byteOffset", 0)
        dt = np.uint16 if ia["componentType"] == 5123 else np.uint32
        return np.unique(
            np.frombuffer(
                bin_blob[ioff : ioff + ia["count"] * (2 if dt == np.uint16 else 4)], dtype=dt
            )
        )

    tops_verts = set(_prim_verts(4).tolist())

    edited: set[int] = set()
    for pi in (0, 1, 2, 3, 4):
        prim = gltf["meshes"][1]["primitives"][pi]
        acc_idx = prim["attributes"]["POSITION"]
        if acc_idx in edited:
            continue
        edited.add(acc_idx)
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

        is_tops_arr = np.zeros(cnt, dtype=bool)
        if tops_verts:
            is_tops_arr[list(tops_verts)] = True

        # Full rounded D-cup bust with deep cleavage valley
        for side in (-1.0, 1.0):
            cx = side * 0.050
            cy = 1.158
            cz = -0.098
            dx = (pos[:, 0] - cx) / 0.062
            dy = (pos[:, 1] - cy) / 0.066
            dz = (pos[:, 2] - cz) / 0.078
            dist2 = dx * dx + dy * dy + dz * dz
            mask = (dist2 < 1.0) & (pos[:, 2] < -0.036) & (pos[:, 0] * side > 0.005)
            if np.any(mask):
                w = (1.0 - dist2[mask]) ** 1.10
                # Tops receives +6mm extra forward bust clearance so skin never pokes through
                extra = np.where(is_tops_arr[mask], 0.006, 0.0)
                pos[mask, 2] -= 0.068 * w + extra
                pos[mask, 0] += side * 0.006 * w
                pos[mask, 1] -= 0.003 * w

        raw[:, :12] = np.frombuffer(pos.astype(np.float32).tobytes(), dtype=np.uint8).reshape(
            cnt, 12
        )
        bin_blob[off : off + cnt * stride] = raw.tobytes()
        acc["min"] = [float(pos[:, 0].min()), float(pos[:, 1].min()), float(pos[:, 2].min())]
        acc["max"] = [float(pos[:, 0].max()), float(pos[:, 1].max()), float(pos[:, 2].max())]


def tune_spring_physics(gltf: dict) -> None:
    """Tune VRM SpringBone physics for responsive Wuthering-Waves-style bust and hair motion."""
    sec = gltf.get("extensions", {}).get("VRM", {}).get("secondaryAnimation", {})
    for grp in sec.get("boneGroups", []):
        comment = (grp.get("comment") or "").lower()
        if "bust" in comment:
            grp["stiffiness"] = 0.32
            grp["gravityPower"] = 0.05
            grp["dragForce"] = 0.14
            grp["hitRadius"] = 0.032
        elif not comment:
            # Keep hair fluid & bouncy without letting bangs/crown fly off head
            grp["stiffiness"] = 0.56
            grp["gravityPower"] = 0.04
            grp["dragForce"] = 0.32


def lengthen_straight_hair(gltf: dict, bin_blob: bytearray) -> None:
    """Smoothly lengthen back/side straight hair down past shoulders while keeping bangs crisp."""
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

        y = pos[:, 1]
        z = pos[:, 2]
        mask = (y < 1.40) & (z > -0.045)
        if np.any(mask):
            t = np.clip((1.40 - y[mask]) / 0.11, 0.0, 1.9)
            pos[mask, 1] = y[mask] - 0.26 * t
            pos[mask, 2] = z[mask] + 0.024 * t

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
    """Attach Blender-sculpted bow choker, ribbon tails, lace strap, and standalone Om pendant."""
    neck_idx = next(i for i, n in enumerate(gltf["nodes"]) if n.get("name") == "J_Bip_C_Neck")
    chest_idx = next(
        i for i, n in enumerate(gltf["nodes"]) if n.get("name") == "J_Bip_C_UpperChest"
    )
    neck_world = node_world_translation(gltf, neck_idx)
    chest_world = node_world_translation(gltf, chest_idx)

    mat_map: dict[int, int] = {}
    for mi, mat in enumerate(p_gltf.get("materials", [])):
        new_mat = dict(mat)
        new_mat["name"] = f"MayAccessory_{mat.get('name', mi)}"
        mat_map[mi] = len(gltf["materials"])
        gltf["materials"].append(new_mat)

    def copy_accessor(acc_idx: int, transform_pos: np.ndarray | None = None) -> int:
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

    for p_node in p_gltf.get("nodes", []):
        if "mesh" not in p_node:
            continue
        nm = p_node.get("name", "AccessoryPart")
        low_nm = nm.lower()
        is_neck_band = ("choker" in low_nm) and ("tail" not in low_nm)
        parent_idx = neck_idx if is_neck_band else chest_idx
        parent_world = neck_world if is_neck_band else chest_world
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


SCULPTED_TEMP = ROOT / ".scratch" / "vrm_inspect" / "may_sculpted_temp.glb"


def main() -> None:
    gltf, bin_blob = unpack_glb(BASE_VRM)

    # 1. Sculpt off-shoulder sweater sleeves + D-cup bust + long straight hair first
    clip_off_shoulder_sweater(gltf, bin_blob)
    sculpt_d_cup_bust(gltf, bin_blob)
    lengthen_straight_hair(gltf, bin_blob)
    tune_spring_physics(gltf)

    # 2. Style textures (sampling exact face skin & rasterizing 3D sweater neckline curve)
    for idx in (20, 24, 25, 26):
        replace_image(gltf, bin_blob, idx, style_black_hair(read_image(gltf, bin_blob, idx)))
    replace_image(gltf, bin_blob, 8, style_black_hair(read_image(gltf, bin_blob, 8)))
    replace_image(gltf, bin_blob, 9, style_crimson_iris(read_image(gltf, bin_blob, 9)))
    replace_image(gltf, bin_blob, 5, style_dark_liner(read_image(gltf, bin_blob, 5)))
    replace_image(gltf, bin_blob, 7, style_dark_liner(read_image(gltf, bin_blob, 7)))

    face_img, skin_rgb = style_face_reference(read_image(gltf, bin_blob, 11))
    replace_image(gltf, bin_blob, 11, face_img)
    replace_image(
        gltf,
        bin_blob,
        15,
        style_body_cleavage_skin(read_image(gltf, bin_blob, 15), skin_rgb, gltf, bin_blob),
    )
    replace_image(gltf, bin_blob, 16, style_smooth_normal_map(read_image(gltf, bin_blob, 16)))
    replace_image(gltf, bin_blob, 1, style_smooth_normal_map(read_image(gltf, bin_blob, 1)))
    replace_image(
        gltf,
        bin_blob,
        17,
        style_crimson_knit_sweater(read_image(gltf, bin_blob, 17), gltf, bin_blob),
    )
    replace_image(gltf, bin_blob, 18, style_black_skirt(read_image(gltf, bin_blob, 18)))
    replace_image(gltf, bin_blob, 19, style_black_skirt(read_image(gltf, bin_blob, 19)))

    if "--stage-pre" in sys.argv:
        pack_glb(gltf, bin_blob, SCULPTED_TEMP)
        print(f"STAGED {SCULPTED_TEMP}")
        return

    # 3. Graft black bow choker, ribbon tails, lace strap, and standalone 3D Om pendant
    p_gltf, p_bin = unpack_glb(PENDANT_GLB)
    graft_pendant_meshes(gltf, bin_blob, p_gltf, p_bin)

    meta = gltf.get("extensions", {}).get("VRM", {}).get("meta", {})
    if meta:
        meta["title"] = "May"
        meta["author"] = "May AI Contributors"

    pack_glb(gltf, bin_blob, OUT_VRM)
    print(f"BUILT {OUT_VRM} ({OUT_VRM.stat().st_size / 1048576:.2f} MB)")


if __name__ == "__main__":
    main()
