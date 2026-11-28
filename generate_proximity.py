#!/usr/bin/env python3
"""
Proximity — One-of-a-Kind Super-HD Windows Cursor Collection (Cross Series Lineage).

Generates 7 complete Super-HD multi-size (32x32, 48x48, 64x64 + HiDPI 96/128/256px) cursor packs
with 60 FPS (JifRate=1) animations and one-click size switching (`Apply-Cursor.ps1 -Size 32|48|64`):

  1. Proximity-Dot-White & Proximity-Dot-Black   (.)  — Special Dynamic Morphing Dot (zero crosshairs, 60 FPS metaball SDF morphing)
  2. Proximity-Invert                            (+)  — Proximity Tapered Cross in True 1bpp Hardware XOR Invert up to 256x256
  3. Proximity-Solid-White & Proximity-Solid-Black (+) — Proximity Tapered Cross in pure Solid White / Solid Black Super-HD RGBA
  4. Proximity-Acrylic-Frost & Proximity-Acrylic-Smoke (+) — Proximity Tapered Cross in translucent Windows 11 Frosted Acrylic Glass

Every pack includes all 17 Windows cursor roles (13 static .cur + 4 60 FPS .ani),
Install.inf, zero-UAC Apply-Cursor.ps1 (with -Size 32|48|64 and -RestoreDefault),
and 4 Full-HD 1920x1080 animated showcase GIFs & lossless PNGs.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import io
import math
import os
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFont

CUR_SIZES = (256, 128, 96, 64, 48, 32)
ANI_SIZES = (128, 96, 64, 48, 32)

TRANS = 0
INVERT = 1


@dataclass(frozen=True)
class SolidStyle:
    key: str
    label: str
    core_rgb: tuple[float, float, float]
    rim_rgb: tuple[float, float, float]
    shadow_rgb: tuple[float, float, float]
    shadow_alpha: float
    dot_accent_rgb: tuple[float, float, float]


@dataclass(frozen=True)
class AcrylicStyle:
    key: str
    label: str
    glass_top: tuple[float, float, float]
    glass_bot: tuple[float, float, float]
    glass_alpha: float
    rim_light: tuple[float, float, float]
    rim_dark: tuple[float, float, float]
    rim_light_a: float
    rim_dark_a: float
    core_dot: tuple[float, float, float]
    core_dot_rim: tuple[float, float, float]
    shadow_alpha: float


SOLID_WHITE = SolidStyle(
    key="White",
    label="Solid White",
    core_rgb=(255.0, 255.0, 255.0),
    rim_rgb=(12.0, 14.0, 22.0),
    shadow_rgb=(2.0, 4.0, 12.0),
    shadow_alpha=0.34,
    dot_accent_rgb=(255.0, 255.0, 255.0),
)

SOLID_BLACK = SolidStyle(
    key="Black",
    label="Solid Black",
    core_rgb=(14.0, 15.0, 21.0),
    rim_rgb=(255.0, 255.0, 255.0),
    shadow_rgb=(0.0, 2.0, 10.0),
    shadow_alpha=0.38,
    dot_accent_rgb=(14.0, 15.0, 21.0),
)

ACRYLIC_FROST = AcrylicStyle(
    key="Frost",
    label="Acrylic Frost",
    glass_top=(248.0, 252.0, 255.0),
    glass_bot=(178.0, 218.0, 252.0),
    glass_alpha=0.62,
    rim_light=(255.0, 255.0, 255.0),
    rim_dark=(16.0, 26.0, 48.0),
    rim_light_a=0.92,
    rim_dark_a=0.58,
    core_dot=(255.0, 255.0, 255.0),
    core_dot_rim=(16.0, 28.0, 52.0),
    shadow_alpha=0.34,
)

ACRYLIC_SMOKE = AcrylicStyle(
    key="Smoke",
    label="Acrylic Smoke",
    glass_top=(46.0, 58.0, 82.0),
    glass_bot=(12.0, 16.0, 28.0),
    glass_alpha=0.68,
    rim_light=(232.0, 244.0, 255.0),
    rim_dark=(6.0, 10.0, 20.0),
    rim_light_a=0.88,
    rim_dark_a=0.62,
    core_dot=(125.0, 211.0, 252.0),
    core_dot_rim=(10.0, 14.0, 24.0),
    shadow_alpha=0.40,
)


# ---------------------------------------------------------------------------
# Binary Encoders: PNG-in-CUR (32-bit RGBA), 1bpp Hardware XOR DIB, RIFF .ANI
# ---------------------------------------------------------------------------

def encode_png(img_rgba: Image.Image) -> bytes:
    buf = io.BytesIO()
    img_rgba.save(buf, format="PNG", compress_level=9, optimize=False)
    return buf.getvalue()


def encode_cur(entries: Sequence[tuple[Image.Image, tuple[int, int]]]) -> bytes:
    blobs = [encode_png(im) for im, _ in entries]
    count = len(entries)
    out = bytearray(struct.pack("<HHH", 0, 2, count))
    offset = 6 + count * 16
    for (im, (hx, hy)), blob in zip(entries, blobs):
        w, h = im.size
        bw = w if w < 256 else 0
        bh = h if h < 256 else 0
        out.extend(struct.pack("<BBBBHHII", bw, bh, 0, 0, hx, hy, len(blob), offset))
        offset += len(blob)
    for blob in blobs:
        out.extend(blob)
    return bytes(out)


def encode_1bpp_dib(grid: np.ndarray) -> bytes:
    h, w = grid.shape
    row_bytes = ((w + 31) // 32) * 4
    g = grid[::-1]
    xor_bits = g == INVERT
    and_bits = (g == TRANS) | (g == INVERT)
    xor_p = np.packbits(xor_bits, axis=1, bitorder="big")
    and_p = np.packbits(and_bits, axis=1, bitorder="big")
    pad = row_bytes - xor_p.shape[1]
    if pad > 0:
        z = np.zeros((h, pad), dtype=np.uint8)
        xor_p = np.hstack([xor_p, z])
        and_p = np.hstack([and_p, z])
    xb, ab = xor_p.tobytes(), and_p.tobytes()
    header = struct.pack("<IiiHHIIiiII", 40, w, h * 2, 1, 1, 0, len(xb) + len(ab), 0, 0, 0, 0)
    palette = struct.pack("<BBBBBBBB", 0, 0, 0, 0, 255, 255, 255, 0)
    return header + palette + xb + ab


def encode_cur_1bpp(entries: Sequence[tuple[np.ndarray, tuple[int, int]]]) -> bytes:
    dibs = [encode_1bpp_dib(g) for g, _ in entries]
    count = len(entries)
    out = bytearray(struct.pack("<HHH", 0, 2, count))
    offset = 6 + count * 16
    for (g, (hx, hy)), dib in zip(entries, dibs):
        h, w = g.shape
        bw = w if w < 256 else 0
        bh = h if h < 256 else 0
        out.extend(struct.pack("<BBBBHHII", bw, bh, 2, 0, hx, hy, len(dib), offset))
        offset += len(dib)
    for dib in dibs:
        out.extend(dib)
    return bytes(out)


def riff_chunk(fourcc: bytes, payload: bytes) -> bytes:
    pad = b"\x00" if (len(payload) & 1) else b""
    return fourcc + struct.pack("<I", len(payload)) + payload + pad


def encode_ani(frames: Sequence[bytes], jif_rate: int = 1, name: str = "Proximity", author: str = "dotarma/proximity") -> bytes:
    n = len(frames)
    anih_payload = struct.pack("<9I", 36, n, n, 0, 0, 32, 1, jif_rate, 0x1)
    info = riff_chunk(
        b"LIST",
        b"INFO"
        + riff_chunk(b"INAM", name.encode("ascii") + b"\x00")
        + riff_chunk(b"IART", author.encode("ascii") + b"\x00"),
    )
    fram = bytearray(b"fram")
    for cur in frames:
        fram.extend(riff_chunk(b"icon", cur))
    body = b"ACON" + info + riff_chunk(b"anih", anih_payload) + riff_chunk(b"LIST", bytes(fram))
    return b"RIFF" + struct.pack("<I", len(body)) + body


# ---------------------------------------------------------------------------
# Analytical SDF + Smooth-Minimum (Metaball Liquid Morphing) Primitives
# ---------------------------------------------------------------------------

_GRID_CACHE: dict[int, tuple[np.ndarray, np.ndarray, float]] = {}
_NOISE_CACHE: dict[int, np.ndarray] = {}


def get_grid(size: int) -> tuple[np.ndarray, np.ndarray, float]:
    if size not in _GRID_CACHE:
        scale = size / 32.0
        c = size / 2.0 - 0.5
        p = np.arange(size, dtype=np.float32)
        lx = ((p[None, :] - c) / scale).astype(np.float32)
        ly = ((p[:, None] - c) / scale).astype(np.float32)
        _GRID_CACHE[size] = (lx, ly, scale)
    return _GRID_CACHE[size]


def get_acrylic_grain(size: int) -> np.ndarray:
    """Deterministic subtle frosted acrylic micro-grain (zero animation flicker)."""
    if size not in _NOISE_CACHE:
        rng = np.random.default_rng(20260529)
        _NOISE_CACHE[size] = rng.uniform(-1.0, 1.0, size=(size, size)).astype(np.float32)
    return _NOISE_CACHE[size]


def smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def sd_circle(lx: np.ndarray, ly: np.ndarray, cx: float, cy: float, r: float) -> np.ndarray:
    return np.hypot(lx - cx, ly - cy) - r


def sd_ring(lx: np.ndarray, ly: np.ndarray, cx: float, cy: float, r: float, ht: float) -> np.ndarray:
    return np.abs(np.hypot(lx - cx, ly - cy) - r) - ht


def sd_capsule(lx: np.ndarray, ly: np.ndarray, x0: float, y0: float, x1: float, y1: float, r: float) -> np.ndarray:
    pax, pay = lx - x0, ly - y0
    bax, bay = x1 - x0, y1 - y0
    denom = bax * bax + bay * bay
    if denom < 1e-12:
        return np.hypot(pax, pay) - r
    h = np.clip((pax * bax + pay * bay) / denom, 0.0, 1.0)
    return np.hypot(pax - bax * h, pay - bay * h) - r


def sd_tapered_seg(
    lx: np.ndarray,
    ly: np.ndarray,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    r0: float,
    r1: float,
) -> np.ndarray:
    """Sculpted tapered needle/wedge segment — radius smoothly narrows from r0 to r1!"""
    pax, pay = lx - x0, ly - y0
    bax, bay = x1 - x0, y1 - y0
    denom = bax * bax + bay * bay
    if denom < 1e-12:
        return np.hypot(pax, pay) - max(r0, r1)
    h = np.clip((pax * bax + pay * bay) / denom, 0.0, 1.0)
    local_r = r0 + (r1 - r0) * h
    return np.hypot(pax - bax * h, pay - bay * h) - local_r


def sd_rbox(lx: np.ndarray, ly: np.ndarray, cx: float, cy: float, hx: float, hy: float, r: float = 0.0) -> np.ndarray:
    qx = np.abs(lx - cx) - (hx - r)
    qy = np.abs(ly - cy) - (hy - r)
    return np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0)) + np.minimum(np.maximum(qx, qy), 0.0) - r


def sd_sq_box(lx: np.ndarray, ly: np.ndarray, cx: float, cy: float, hx: float, hy: float, ang: float = 0.0) -> np.ndarray:
    if abs(ang) > 1e-6:
        rx, ry = rot_xy(lx, ly, cx, cy, ang)
        return sd_rbox(rx, ry, 0.0, 0.0, hx, hy, 0.0)
    return sd_rbox(lx, ly, cx, cy, hx, hy, 0.0)


def sd_sq_seg(lx: np.ndarray, ly: np.ndarray, x0: float, y0: float, x1: float, y1: float, half_t: float) -> np.ndarray:
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    if length < 1e-9:
        return sd_sq_box(lx, ly, cx, cy, half_t, half_t)
    return sd_sq_box(lx, ly, cx, cy, length * 0.5 + half_t, half_t, math.atan2(dy, dx))


def sd_sq_ring(lx: np.ndarray, ly: np.ndarray, cx: float, cy: float, half_size: float, half_t: float) -> np.ndarray:
    return sd_sub(
        sd_sq_box(lx, ly, cx, cy, half_size + half_t, half_size + half_t),
        sd_sq_box(lx, ly, cx, cy, half_size - half_t, half_size - half_t),
    )


def sd_sq_question_mark(lx: np.ndarray, ly: np.ndarray, bx: float, by: float, t: float = 0.76) -> np.ndarray:
    return sd_union(
        sd_sq_box(lx, ly, bx, by - 4.4, 2.55, t),
        sd_sq_box(lx, ly, bx - 1.85, by - 3.6, t, 1.5),
        sd_sq_box(lx, ly, bx + 1.85, by - 2.3, t, 2.75),
        sd_sq_box(lx, ly, bx + 0.92, by - 0.25, 1.65, t),
        sd_sq_box(lx, ly, bx, by + 0.95, t, 1.45),
        sd_sq_box(lx, ly, bx, by + 4.15, t * 1.12, t * 1.12),
    )


def sd_sq_pin_badge(lx: np.ndarray, ly: np.ndarray, px: float = 7.0, py: float = 4.2) -> np.ndarray:
    head = sd_sq_ring(lx, ly, px, py, 2.45, 1.05)
    lv = sd_sq_seg(lx, ly, px - 2.5, py + 2.8, px, py + 7.2, 0.85)
    rv = sd_sq_seg(lx, ly, px + 2.5, py + 2.8, px, py + 7.2, 0.85)
    ct = sd_sq_seg(lx, ly, px, py + 3.0, px, py + 7.2, 0.88)
    return sd_union(head, lv, rv, ct)


def sd_sq_person_badge(lx: np.ndarray, ly: np.ndarray, ux: float = 6.8, uy: float = 3.2) -> np.ndarray:
    return sd_union(
        sd_sq_box(lx, ly, ux, uy, 2.15, 2.15),
        sd_sq_box(lx, ly, ux, uy + 5.75, 4.15, 2.15),
        sd_sq_box(lx, ly, ux, uy + 3.45, 2.75, 0.75),
    )


def sd_union(*sdfs: np.ndarray) -> np.ndarray:
    res = sdfs[0]
    for d in sdfs[1:]:
        res = np.minimum(res, d)
    return res


def sd_sub(d_base: np.ndarray, d_cut: np.ndarray) -> np.ndarray:
    return np.maximum(d_base, -d_cut)


def sd_smin(a: np.ndarray, b: np.ndarray, k: float = 1.6) -> np.ndarray:
    """Polynomial smooth-minimum (liquid metaball SDF blending for Proximity-Dot morphing!)."""
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def rot_xy(lx: np.ndarray, ly: np.ndarray, cx: float, cy: float, ang: float) -> tuple[np.ndarray, np.ndarray]:
    ca, sa = math.cos(ang), math.sin(ang)
    rx, ry = lx - cx, ly - cy
    return rx * ca + ry * sa, -rx * sa + ry * ca


def sd_chevron(lx: np.ndarray, ly: np.ndarray, tip_x: float, tip_y: float, dx: float, dy: float, wing: float, r: float) -> np.ndarray:
    mag = math.hypot(dx, dy)
    ux, uy = dx / mag, dy / mag
    px, py = -uy, ux
    return np.minimum(
        sd_capsule(lx, ly, tip_x, tip_y, tip_x - ux * wing + px * wing, tip_y - uy * wing + py * wing, r),
        sd_capsule(lx, ly, tip_x, tip_y, tip_x - ux * wing - px * wing, tip_y - uy * wing - py * wing, r),
    )


def sd_proximity_cross(
    lx: np.ndarray,
    ly: np.ndarray,
    cx: float = 0.0,
    cy: float = 0.0,
    outer: float = 10.8,
    inner_gap: float = 3.2,
    outer_r: float = 1.25,
    inner_r: float = 0.42,
    dot_r: float = 1.12,
    angle_rad: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Signature Proximity Cross Geometry:
      - 4 sculptural tapered magnetic needle-arms converging inward toward a floating center dot (.)
      - Returns (d_arms, d_center_dot) so Acrylic shader can render translucent frosted arms
        around a razor-clear luminous pinpoint core!
    """
    if abs(angle_rad) > 1e-6:
        rx, ry = rot_xy(lx, ly, cx, cy, angle_rad)
    else:
        rx, ry = lx - cx, ly - cy

    d_arms = sd_union(
        sd_tapered_seg(rx, ry, -outer, 0.0, -inner_gap, 0.0, outer_r, inner_r),
        sd_tapered_seg(rx, ry, outer, 0.0, inner_gap, 0.0, outer_r, inner_r),
        sd_tapered_seg(rx, ry, 0.0, -outer, 0.0, -inner_gap, outer_r, inner_r),
        sd_tapered_seg(rx, ry, 0.0, outer, 0.0, inner_gap, outer_r, inner_r),
    )
    d_dot = sd_circle(rx, ry, 0.0, 0.0, dot_r)
    return d_arms, d_dot


def sd_question_mark(lx: np.ndarray, ly: np.ndarray, bx: float, by: float, r: float = 0.72) -> np.ndarray:
    ax, ay = bx, by - 2.35
    dx, dy = lx - ax, ly - ay
    ang = np.degrees(np.arctan2(dy, dx))
    in_arc = (ang <= 45.0) | (ang >= 165.0)
    clamped = np.where(in_arc, ang, np.where(ang > 105.0, 165.0, 45.0))
    cl_rad = np.radians(clamped)
    d_arc = np.hypot(lx - (ax + 2.15 * np.cos(cl_rad)), ly - (ay + 2.15 * np.sin(cl_rad))) - r
    ex = ax + 2.15 * math.cos(math.radians(45.0))
    ey = ay + 2.15 * math.sin(math.radians(45.0))
    return sd_union(
        d_arc,
        sd_capsule(lx, ly, ex, ey, bx, by + 0.15, r),
        sd_capsule(lx, ly, bx, by + 0.15, bx, by + 1.55, r),
        sd_circle(lx, ly, bx, by + 3.95, r * 1.12),
    )


def sd_pin_badge(lx: np.ndarray, ly: np.ndarray, px: float = 7.0, py: float = 4.4) -> np.ndarray:
    head = sd_circle(lx, ly, px, py, 3.55)
    tail = sd_capsule(lx, ly, px, py + 1.4, px, py + 7.1, 0.92)
    l_s = sd_capsule(lx, ly, px - 2.55, py + 1.8, px, py + 7.1, 0.82)
    r_s = sd_capsule(lx, ly, px + 2.55, py + 1.8, px, py + 7.1, 0.82)
    return sd_sub(sd_union(head, tail, l_s, r_s), sd_circle(lx, ly, px, py, 1.42))


def sd_person_badge(lx: np.ndarray, ly: np.ndarray, ux: float = 6.8, uy: float = 3.4) -> np.ndarray:
    head = sd_circle(lx, ly, ux, uy, 2.32)
    sh = np.hypot((lx - ux) / 4.35, (ly - (uy + 7.2)) / 3.8) * 3.8 - 3.8
    sh = np.maximum(sh, ly - (uy + 7.4))
    sh = np.maximum(sh, (uy + 3.6) - ly)
    return sd_union(head, sh)


def sd_tapered_comet_xor(
    lx: np.ndarray,
    ly: np.ndarray,
    radius: float,
    max_ht: float,
    min_ht: float,
    head_deg: float,
    tail_deg: float = 215.0,
) -> np.ndarray:
    r = np.hypot(lx, ly)
    ang = np.degrees(np.arctan2(lx, -ly)) % 360.0
    behind = (head_deg - ang) % 360.0
    in_tail = behind <= tail_deg
    norm = np.clip(1.0 - behind / tail_deg, 0.0, 1.0)
    ht = min_ht + (max_ht - min_ht) * (norm ** 1.15)
    d_arc = np.where(in_tail, np.abs(r - radius) - ht, 100.0)
    hr = math.radians(head_deg)
    d_head = np.hypot(lx - radius * math.sin(hr), ly + radius * math.cos(hr)) - max_ht * 1.15
    return np.minimum(d_arc, d_head)


# ---------------------------------------------------------------------------
# Shaders: Solid Super-HD | Translucent Frosted Acrylic Glass | 1bpp XOR
# ---------------------------------------------------------------------------

def alpha_over(dst_rgb: np.ndarray, dst_a: np.ndarray, src_rgb, src_a: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    sa = np.clip(src_a, 0.0, 1.0)[..., None]
    da = np.clip(dst_a, 0.0, 1.0)[..., None]
    out_a = sa + da * (1.0 - sa)
    s = np.array(src_rgb, dtype=np.float32)[None, None, :] if isinstance(src_rgb, tuple) else src_rgb
    out_pre = s * sa + dst_rgb * da * (1.0 - sa)
    out_rgb = np.where(out_a > 1e-6, out_pre / np.maximum(out_a, 1e-6), 0.0)
    return out_rgb, out_a[..., 0]


def comet_arc(
    lx: np.ndarray,
    ly: np.ndarray,
    size: int,
    radius: float,
    half_t: float,
    head_deg: float,
    tail_deg: float = 215.0,
    track_alpha: float = 0.12,
) -> tuple[np.ndarray, np.ndarray]:
    scale = size / 32.0
    aa = 0.62 / scale
    r = np.hypot(lx, ly)
    ring_cov = smoothstep(half_t + aa, half_t - aa, np.abs(r - radius))
    ring_rim = smoothstep(half_t + 0.70 + aa, half_t + 0.70 - aa, np.abs(r - radius))
    ang = np.degrees(np.arctan2(lx, -ly)) % 360.0
    behind = (head_deg - ang) % 360.0
    in_tail = behind <= tail_deg
    norm = np.clip(1.0 - behind / tail_deg, 0.0, 1.0)
    tail_s = np.where(in_tail, norm ** 1.55, 0.0)

    hr = math.radians(head_deg)
    d_cap = np.hypot(lx - radius * math.sin(hr), ly + radius * math.cos(hr))
    head_cap = smoothstep(half_t * 1.15 + aa, half_t * 1.15 - aa, d_cap)
    head_rim = smoothstep(half_t * 1.15 + 0.70 + aa, half_t * 1.15 + 0.70 - aa, d_cap)

    core_a = np.maximum(ring_cov * np.maximum(tail_s * 0.96, track_alpha), head_cap * 0.98)
    rim_a = np.maximum(ring_rim * np.maximum(tail_s * 0.74, track_alpha * 0.60), head_rim * 0.84)
    return core_a.astype(np.float32), rim_a.astype(np.float32)


def shade_solid(
    size: int,
    d_body: np.ndarray,
    d_shadow: np.ndarray,
    st: SolidStyle,
    comet: tuple[np.ndarray, np.ndarray] | None = None,
    rim_width: float = 0.80,
) -> Image.Image:
    _, _, scale = get_grid(size)
    aa = 0.60 / scale
    rim_w = max(rim_width, 0.92 / scale)

    rgb = np.zeros((size, size, 3), dtype=np.float32)
    alpha = np.zeros((size, size), dtype=np.float32)

    sigma = 1.55
    ds = np.maximum(d_shadow - rim_w * 0.5, 0.0)
    sh_a = st.shadow_alpha * np.exp(-(ds * ds) / (2.0 * sigma * sigma))
    sh_a = np.where(sh_a > 0.012, sh_a, 0.0)
    rgb, alpha = alpha_over(rgb, alpha, st.shadow_rgb, sh_a)

    if comet is not None:
        c_core, c_rim = comet
        rgb, alpha = alpha_over(rgb, alpha, st.rim_rgb, c_rim)
        rgb, alpha = alpha_over(rgb, alpha, st.core_rgb, c_core)

    rim_cov = smoothstep(rim_w + aa, rim_w - aa, d_body)
    rgb, alpha = alpha_over(rgb, alpha, st.rim_rgb, rim_cov)

    core_cov = smoothstep(aa, -aa, d_body)
    rgb, alpha = alpha_over(rgb, alpha, st.core_rgb, core_cov)

    rgba = np.empty((size, size, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    rgba[..., 3] = np.clip(np.round(alpha * 255.0), 0, 255).astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA")


def shade_acrylic(
    size: int,
    d_glass: np.ndarray,
    d_glass_sh: np.ndarray,
    d_dot: np.ndarray | None,
    d_dot_sh: np.ndarray | None,
    st: AcrylicStyle,
    comet: tuple[np.ndarray, np.ndarray] | None = None,
    rim_width: float = 0.78,
) -> Image.Image:
    """
    True Windows 11 Frosted Acrylic Glass Shader:
      - Soft floating elevation shadow
      - Translucent frosted crystal fill (alpha ~0.62-0.68) with diagonal specular sheen & deterministic micro-grain
      - Dual-tone directional refractive bevel (luminous top-left white catchlight + deep bottom-right contrast rim)
      - Crisp solid luminous center dot (.) so exact click target stays razor-visible over any background!
    """
    lx, ly, scale = get_grid(size)
    aa = 0.60 / scale
    rim_w = max(rim_width, 0.90 / scale)
    grain = get_acrylic_grain(size)

    rgb = np.zeros((size, size, 3), dtype=np.float32)
    alpha = np.zeros((size, size), dtype=np.float32)

    # 1) Soft floating ambient shadow
    d_all_sh = d_glass_sh if d_dot_sh is None else np.minimum(d_glass_sh, d_dot_sh)
    sigma = 1.70
    ds = np.maximum(d_all_sh - rim_w * 0.4, 0.0)
    sh_a = st.shadow_alpha * np.exp(-(ds * ds) / (2.0 * sigma * sigma))
    sh_a = np.where(sh_a > 0.012, sh_a, 0.0)
    rgb, alpha = alpha_over(rgb, alpha, (2.0, 6.0, 18.0), sh_a)

    # 2) Optional translucent frosted comet trail
    if comet is not None:
        c_core, c_rim = comet
        rgb, alpha = alpha_over(rgb, alpha, st.rim_dark, c_rim * 0.55)
        rgb, alpha = alpha_over(rgb, alpha, st.glass_top, c_core * 0.76)

    # 3) Outer crisp contrast hairline for legibility on BOTH Light & Dark wallpapers
    outer_rim = smoothstep(rim_w + aa, rim_w - aa, d_glass) * (1.0 - smoothstep(aa, -aa, d_glass))
    # Directional light factor along top-left (-1, -1) vs bottom-right (+1, +1)
    light_dir = np.clip((-lx - ly + 18.0) / 36.0, 0.0, 1.0)
    rim_rgb = (
        np.array(st.rim_light, dtype=np.float32)[None, None, :] * light_dir[..., None]
        + np.array(st.rim_dark, dtype=np.float32)[None, None, :] * (1.0 - light_dir[..., None])
    )
    rim_a = outer_rim * (st.rim_light_a * light_dir + st.rim_dark_a * (1.0 - light_dir))
    rgb, alpha = alpha_over(rgb, alpha, rim_rgb, rim_a)

    # 4) Translucent Frosted Acrylic Glass Core + Diagonal Specular Sheen + Micro-Grain
    glass_cov = smoothstep(aa, -aa, d_glass)
    grad_t = np.clip((lx * 0.45 + ly * 0.55 + 14.0) / 28.0, 0.0, 1.0)[..., None]
    glass_rgb = (
        np.array(st.glass_top, dtype=np.float32)[None, None, :] * (1.0 - grad_t)
        + np.array(st.glass_bot, dtype=np.float32)[None, None, :] * grad_t
    )
    # Soft diagonal specular reflection band sweeping across the frosted acrylic
    diag = (lx + ly + 3.5) / 5.2
    sheen = np.exp(-(diag * diag)) * 0.34
    glass_rgb = np.clip(glass_rgb + sheen[..., None] * 255.0 + grain[..., None] * 9.0, 0.0, 255.0)
    # Inner bright specular lip just inside top-left edges of the acrylic geometry
    inner_lip = smoothstep(0.65 + aa, 0.65 - aa, np.abs(d_glass + 0.45)) * glass_cov * light_dir * 0.52
    glass_a = glass_cov * np.clip(st.glass_alpha + sheen * 0.22, 0.0, 0.90)
    rgb, alpha = alpha_over(rgb, alpha, glass_rgb, glass_a)
    rgb, alpha = alpha_over(rgb, alpha, (255.0, 255.0, 255.0), inner_lip)

    # 5) Crisp luminous solid center dot (.) pinpoint so clicking is always laser-accurate!
    if d_dot is not None:
        dot_rim = smoothstep(rim_w * 0.85 + aa, rim_w * 0.85 - aa, d_dot)
        rgb, alpha = alpha_over(rgb, alpha, st.core_dot_rim, dot_rim * 0.92)
        dot_cov = smoothstep(aa, -aa, d_dot)
        rgb, alpha = alpha_over(rgb, alpha, st.core_dot, dot_cov)

    rgba = np.empty((size, size, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    rgba[..., 3] = np.clip(np.round(alpha * 255.0), 0, 255).astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA")


def hotspot_px(size: int, lx: float = 0.0, ly: float = 0.0) -> tuple[int, int]:
    scale = size / 32.0
    c = size / 2.0 - 0.5
    return (
        max(0, min(size - 1, int(round(c + lx * scale)))),
        max(0, min(size - 1, int(round(c + ly * scale)))),
    )


def sh_xy(size: int, dx: float = 0.50, dy: float = 0.95) -> tuple[np.ndarray, np.ndarray]:
    lx, ly, _ = get_grid(size)
    return lx - dx, ly - dy


# ---------------------------------------------------------------------------
# 1. PROXIMITY CROSS SHAPE BUILDER (Used by Solid, Acrylic, and Invert HD!)
# ---------------------------------------------------------------------------

def proximity_cross_sdfs(
    role_key: str,
    x: np.ndarray,
    y: np.ndarray,
    t: float,
    for_invert: bool = False,
) -> tuple[np.ndarray, np.ndarray | None, tuple[float, float]]:
    """
    Returns (d_arms_or_body, d_center_dot_optional, (hot_lx, hot_ly)).
    All 17 roles preserve the signature Proximity tapered-arm + floating center dot (.) DNA!
    """
    if role_key == "normal":
        arms, dot = sd_proximity_cross(x, y, 0, 0, outer=10.8, inner_gap=3.2, outer_r=1.28, inner_r=0.45, dot_r=1.18)
        return arms, dot, (0.0, 0.0)

    if role_key == "precision":
        arms, dot = sd_proximity_cross(x, y, 0, 0, outer=12.4, inner_gap=3.6, outer_r=0.72, inner_r=0.36, dot_r=0.78)
        return arms, dot, (0.0, 0.0)

    if role_key == "text":
        top = sd_tapered_seg(x, y, 0.0, -10.2, 0.0, -2.8, 0.95, 0.45)
        bot = sd_tapered_seg(x, y, 0.0, 10.2, 0.0, 2.8, 0.95, 0.45)
        cap_t = sd_capsule(x, y, -3.8, -10.2, 3.8, -10.2, 0.78)
        cap_b = sd_capsule(x, y, -3.8, 10.2, 3.8, 10.2, 0.78)
        dot = sd_circle(x, y, 0.0, 0.0, 0.96)
        return sd_union(top, bot, cap_t, cap_b), dot, (0.0, 0.0)

    if role_key == "unavailable":
        ring = sd_ring(x, y, 0, 0, 9.8, 1.05)
        s1 = sd_tapered_seg(x, y, -6.4, -6.4, -2.2, -2.2, 1.05, 0.46)
        s2 = sd_tapered_seg(x, y, 6.4, 6.4, 2.2, 2.2, 1.05, 0.46)
        dot = sd_circle(x, y, 0.0, 0.0, 1.02)
        return sd_union(ring, s1, s2), dot, (0.0, 0.0)

    if role_key == "vertical":
        u_s = sd_tapered_seg(x, y, 0.0, -10.6, 0.0, -2.9, 1.05, 0.46)
        d_s = sd_tapered_seg(x, y, 0.0, 10.6, 0.0, 2.9, 1.05, 0.46)
        up = sd_chevron(x, y, 0.0, -11.6, 0.0, -1.0, 3.6, 0.88)
        dn = sd_chevron(x, y, 0.0, 11.6, 0.0, 1.0, 3.6, 0.88)
        dot = sd_circle(x, y, 0.0, 0.0, 1.15)
        return sd_union(u_s, d_s, up, dn), dot, (0.0, 0.0)

    if role_key == "horizontal":
        l_s = sd_tapered_seg(x, y, -10.8, 0.0, -2.9, 0.0, 1.05, 0.46)
        r_s = sd_tapered_seg(x, y, 10.8, 0.0, 2.9, 0.0, 1.05, 0.46)
        lt = sd_chevron(x, y, -11.8, 0.0, -1.0, 0.0, 3.6, 0.88)
        rt = sd_chevron(x, y, 11.8, 0.0, 1.0, 0.0, 3.6, 0.88)
        dot = sd_circle(x, y, 0.0, 0.0, 1.15)
        return sd_union(l_s, r_s, lt, rt), dot, (0.0, 0.0)

    if role_key in ("diagonal1", "diagonal2"):
        s = 1.0 if role_key == "diagonal1" else -1.0
        a_s = sd_tapered_seg(x, y, -8.6 * s, -8.6, -2.4 * s, -2.4, 1.05, 0.46)
        b_s = sd_tapered_seg(x, y, 8.6 * s, 8.6, 2.4 * s, 2.4, 1.05, 0.46)
        c1 = sd_chevron(x, y, -9.7 * s, -9.7, -1.0 * s, -1.0, 3.6, 0.88)
        c2 = sd_chevron(x, y, 9.7 * s, 9.7, 1.0 * s, 1.0, 3.6, 0.88)
        dot = sd_circle(x, y, 0.0, 0.0, 1.15)
        return sd_union(a_s, b_s, c1, c2), dot, (0.0, 0.0)

    if role_key == "move":
        arms, dot = sd_proximity_cross(x, y, 0, 0, outer=10.4, inner_gap=3.0, outer_r=0.98, inner_r=0.45, dot_r=1.18)
        ch = sd_union(
            sd_chevron(x, y, -11.4, 0, -1, 0, 3.2, 0.84),
            sd_chevron(x, y, 11.4, 0, 1, 0, 3.2, 0.84),
            sd_chevron(x, y, 0, -11.4, 0, -1, 3.2, 0.84),
            sd_chevron(x, y, 0, 11.4, 0, 1, 3.2, 0.84),
        )
        return sd_union(arms, ch), dot, (0.0, 0.0)

    if role_key == "alternate":
        u_s = sd_tapered_seg(x, y, 0.0, -9.8, 0.0, 0.4, 1.05, 0.55)
        d_s = sd_tapered_seg(x, y, 0.0, 10.6, 0.0, 5.4, 1.05, 0.55)
        head = sd_chevron(x, y, 0.0, -11.2, 0.0, -1.0, 4.6, 0.90)
        dot = sd_circle(x, y, 0.0, 3.0, 1.18)
        return sd_union(u_s, d_s, head), dot, (0.0, -11.2)

    if role_key == "handwriting":
        barrel = sd_capsule(x, y, -6.2, 6.2, 8.0, -8.0, 1.55)
        nib = sd_tapered_seg(x, y, -6.0, 6.0, -10.4, 10.4, 1.15, 0.52)
        collar = sd_capsule(x, y, 2.8, -6.8, 6.8, -2.8, 0.68)
        pen = sd_sub(sd_union(barrel, nib), collar)
        dot = sd_circle(x, y, -7.2, -5.2, 1.15)
        return pen, dot, (-10.4, 10.4)

    if role_key in ("pin", "person"):
        hx, hy = -3.8, -4.2
        arms, dot = sd_proximity_cross(x, y, hx, hy, outer=7.2, inner_gap=2.4, outer_r=1.08, inner_r=0.40, dot_r=0.96)
        badge = sd_pin_badge(x, y) if role_key == "pin" else sd_person_badge(x, y)
        return sd_union(arms, badge), dot, (hx, hy)

    if role_key == "working":
        head_deg = (t * 360.0) % 360.0
        arms, dot = sd_proximity_cross(x, y, 0, 0, outer=7.4, inner_gap=2.6, outer_r=1.06, inner_r=0.40, dot_r=1.08)
        if for_invert:
            cm = sd_tapered_comet_xor(x, y, radius=11.5, max_ht=1.10, min_ht=0.30, head_deg=head_deg, tail_deg=215.0)
            return sd_union(arms, cm), dot, (0.0, 0.0)
        return arms, dot, (0.0, 0.0)

    if role_key == "busy":
        sine_ease = 0.5 * (1.0 - math.cos(math.pi * t))
        u = 0.25 * t + 0.75 * sine_ease
        angle = u * (math.pi / 2.0)
        pulse = math.sin(math.pi * u)
        # Signature Proximity radial magnetic breathing + smooth 90-deg spin!
        gap = 2.6 + 1.5 * pulse
        outer = 10.4 + 0.8 * pulse
        arms, dot = sd_proximity_cross(x, y, 0, 0, outer=outer, inner_gap=gap, outer_r=1.22, inner_r=0.42, dot_r=1.28 + 0.25 * pulse, angle_rad=angle)
        return arms, dot, (0.0, 0.0)

    if role_key == "link":
        breath = 0.5 * (1.0 - math.cos(2.0 * math.pi * t))
        # Magnetic inward proximity snap + corner lock ticks!
        gap = 3.4 - 1.1 * breath
        outer = 8.4 - 0.8 * breath
        arms, dot = sd_proximity_cross(x, y, 0, 0, outer=outer, inner_gap=gap, outer_r=1.12, inner_r=0.42, dot_r=1.18 + 0.22 * breath)
        dist = 11.4 - 1.5 * breath
        pips = [sd_circle(x, y, sx_i * dist, sy_i * dist, 0.82 + 0.18 * breath) for sx_i in (-1, 1) for sy_i in (-1, 1)]
        return sd_union(arms, *pips), dot, (0.0, 0.0)

    if role_key == "help":
        hx, hy = -3.8, -4.2
        bob = -1.15 * math.sin(2.0 * math.pi * t)
        arms, dot = sd_proximity_cross(x, y, hx, hy, outer=7.2, inner_gap=2.4, outer_r=1.08, inner_r=0.40, dot_r=0.96)
        qm = sd_question_mark(x, y, 7.2, 6.2 + bob, r=0.76)
        return sd_union(arms, qm), dot, (hx, hy)

    raise ValueError(f"Unknown role_key: {role_key}")


# ---------------------------------------------------------------------------
# 2. PROXIMITY-DOT SPECIAL (ZERO CROSSHAIRS — DYNAMIC MORPHING DOT `.`!)
# ---------------------------------------------------------------------------

def proximity_dot_sdf(
    role_key: str,
    x: np.ndarray,
    y: np.ndarray,
    t: float,
) -> tuple[np.ndarray, tuple[float, float]]:
    """
    Pure Dynamic Morphing Dot (.) cursor system — zero crosshairs!
    Uses polynomial smooth-minimum (`sd_smin`) liquid metaball SDFs for hypnotic 60 FPS morphing.
    """
    if role_key == "normal":
        # Pure iconic floating singular precision dot (.)!
        return sd_circle(x, y, 0.0, 0.0, 3.6), (0.0, 0.0)

    if role_key == "precision":
        # Ultra-precise surgical pinpoint dot + subtle thin concentric proximity ring
        return sd_union(sd_circle(x, y, 0.0, 0.0, 1.35), sd_ring(x, y, 0.0, 0.0, 7.6, 0.62)), (0.0, 0.0)

    if role_key == "text":
        # Dot stretched smoothly into a sleek vertical pill I-beam with subtle center bead!
        stem = sd_capsule(x, y, 0.0, -8.8, 0.0, 8.8, 0.92)
        bead = sd_circle(x, y, 0.0, 0.0, 1.65)
        top = sd_circle(x, y, 0.0, -9.6, 1.32)
        bot = sd_circle(x, y, 0.0, 9.6, 1.32)
        return sd_smin(sd_union(top, bot), sd_smin(stem, bead, 1.2), 0.9), (0.0, 0.0)

    if role_key == "unavailable":
        # Hollow expanded dot-ring + crisp slash
        return sd_union(sd_ring(x, y, 0.0, 0.0, 8.6, 1.18), sd_capsule(x, y, -5.8, -5.8, 5.8, 5.8, 1.05)), (0.0, 0.0)

    if role_key == "vertical":
        # Morphed vertical droplet pill + twin orbital end-dots!
        core = sd_capsule(x, y, 0.0, -4.6, 0.0, 4.6, 1.65)
        d1 = sd_circle(x, y, 0.0, -9.4, 1.55)
        d2 = sd_circle(x, y, 0.0, 9.4, 1.55)
        return sd_union(core, d1, d2), (0.0, 0.0)

    if role_key == "horizontal":
        core = sd_capsule(x, y, -4.6, 0.0, 4.6, 0.0, 1.65)
        d1 = sd_circle(x, y, -9.4, 0.0, 1.55)
        d2 = sd_circle(x, y, 9.4, 0.0, 1.55)
        return sd_union(core, d1, d2), (0.0, 0.0)

    if role_key in ("diagonal1", "diagonal2"):
        s = 1.0 if role_key == "diagonal1" else -1.0
        core = sd_capsule(x, y, -3.5 * s, -3.5, 3.5 * s, 3.5, 1.65)
        d1 = sd_circle(x, y, -7.4 * s, -7.4, 1.55)
        d2 = sd_circle(x, y, 7.4 * s, 7.4, 1.55)
        return sd_union(core, d1, d2), (0.0, 0.0)

    if role_key == "move":
        # Central dot surrounded by 4 cardinal magnetic satellites!
        c = sd_circle(x, y, 0.0, 0.0, 2.8)
        sats = sd_union(
            sd_circle(x, y, -7.8, 0.0, 1.65),
            sd_circle(x, y, 7.8, 0.0, 1.65),
            sd_circle(x, y, 0.0, -7.8, 1.65),
            sd_circle(x, y, 0.0, 7.8, 1.65),
        )
        return sd_union(c, sats), (0.0, 0.0)

    if role_key == "alternate":
        # Upward liquid teardrop morphing toward an apex dot!
        tip = sd_circle(x, y, 0.0, -9.2, 1.55)
        body = sd_tapered_seg(x, y, 0.0, 4.2, 0.0, -4.2, 3.2, 1.35)
        return sd_smin(body, tip, 1.1), (0.0, -9.2)

    if role_key == "handwriting":
        # Sleek tapered liquid stylus ending in a precision dot
        nib = sd_circle(x, y, -9.6, 9.6, 1.35)
        shaft = sd_tapered_seg(x, y, 6.6, -6.6, -5.8, 5.8, 2.05, 0.92)
        return sd_union(shaft, nib), (-9.6, 9.6)

    if role_key in ("pin", "person"):
        hx, hy = -3.8, -4.0
        dot = sd_circle(x, y, hx, hy, 3.1)
        badge = sd_pin_badge(x, y) if role_key == "pin" else sd_person_badge(x, y)
        return sd_union(dot, badge), (hx, hy)

    if role_key == "working":
        # 60 FPS Liquid Metaball Orbit: primary dot gently pulled by an orbiting liquid satellite!
        ang = t * 2.0 * math.pi
        orb_r = 7.4 + 1.0 * math.sin(2.0 * ang)
        sx_o, sy_o = orb_r * math.sin(ang), -orb_r * math.cos(ang)
        # Subtle gravitational tug on the primary dot toward the orbiting droplet
        main_dot = sd_circle(x, y, sx_o * 0.12, sy_o * 0.12, 3.45)
        sat_dot = sd_circle(x, y, sx_o, sy_o, 2.05)
        # Smooth metaball surface tension when near!
        return sd_smin(main_dot, sat_dot, 2.8), (0.0, 0.0)

    if role_key == "busy":
        # 60 FPS Hypnotic Liquid Morph: single dot <-> stretched spinning twin droplets <-> diamond orb!
        ang = t * math.pi
        split = 0.5 * (1.0 - math.cos(2.0 * math.pi * t))  # 0 -> 1 -> 0 seamlessly!
        sep = 6.2 * split
        ca, sa = math.cos(ang), math.sin(ang)
        r_lobe = 3.55 - 0.85 * split
        d1 = sd_circle(x, y, sep * ca, sep * sa, r_lobe)
        d2 = sd_circle(x, y, -sep * ca, -sep * sa, r_lobe)
        # Secondary orthogonal micro-droplets emerge at peak split for a silky fluid morph!
        d3 = sd_circle(x, y, -sep * 0.62 * sa, sep * 0.62 * ca, 1.95 * split + 0.01)
        d4 = sd_circle(x, y, sep * 0.62 * sa, -sep * 0.62 * ca, 1.95 * split + 0.01)
        merged = sd_smin(sd_smin(d1, d2, 3.4), sd_smin(d3, d4, 2.8), 2.8)
        return merged, (0.0, 0.0)

    if role_key == "link":
        # 60 FPS VisionOS/iPadOS Magnetic Hover Morph: solid dot <-> breathing luminous halo ring + pinpoint!
        m = 0.5 * (1.0 - math.cos(2.0 * math.pi * t))
        outer_r = 4.2 + 4.4 * m
        cut_r = max(0.0, 5.8 * m - 0.4)
        shell = sd_circle(x, y, 0.0, 0.0, outer_r)
        if cut_r > 0.25:
            shell = sd_sub(shell, sd_circle(x, y, 0.0, 0.0, cut_r))
        pinpoint = sd_circle(x, y, 0.0, 0.0, 1.35 + 0.55 * (1.0 - m))
        return sd_union(shell, pinpoint), (0.0, 0.0)

    if role_key == "help":
        hx, hy = -3.8, -4.0
        bob = -1.15 * math.sin(2.0 * math.pi * t)
        return sd_union(sd_circle(x, y, hx, hy, 3.1), sd_question_mark(x, y, 7.2, 6.2 + bob, r=0.76)), (hx, hy)

    raise ValueError(f"Unknown role_key: {role_key}")


# ---------------------------------------------------------------------------
# 2B. PROXIMITY-DOT SQUARE SPECIAL (100% SQUARE DYNAMIC MORPHING DOT ▪!)
# ---------------------------------------------------------------------------

def _sq_perimeter_xy(u: float, radius: float) -> tuple[float, float]:
    """Clockwise point on square perimeter [-R, +R]^2 starting at top-center (0, -R)."""
    s = (u % 1.0) * (8.0 * radius)
    if s < radius:
        return s, -radius
    if s < 3.0 * radius:
        return radius, -radius + (s - radius)
    if s < 5.0 * radius:
        return radius - (s - 3.0 * radius), radius
    if s < 7.0 * radius:
        return -radius, radius - (s - 5.0 * radius)
    return -radius + (s - 7.0 * radius), -radius


def proximity_dot_square_sdf(
    role_key: str,
    x: np.ndarray,
    y: np.ndarray,
    t: float,
) -> tuple[np.ndarray, tuple[float, float]]:
    """
    100% Square / Orthogonal Dynamic Morphing Dot (▪) — zero circles, zero round caps!
    """
    if role_key == "normal":
        return sd_sq_box(x, y, 0.0, 0.0, 3.35, 3.35), (0.0, 0.0)

    if role_key == "precision":
        return sd_union(sd_sq_box(x, y, 0.0, 0.0, 1.32, 1.32), sd_sq_ring(x, y, 0.0, 0.0, 7.4, 0.62)), (0.0, 0.0)

    if role_key == "text":
        return sd_union(
            sd_sq_box(x, y, 0.0, 0.0, 0.92, 9.2),
            sd_sq_box(x, y, 0.0, 0.0, 1.75, 1.75),
            sd_sq_box(x, y, 0.0, -9.6, 2.8, 0.95),
            sd_sq_box(x, y, 0.0, 9.6, 2.8, 0.95),
        ), (0.0, 0.0)

    if role_key == "unavailable":
        return sd_union(
            sd_sq_ring(x, y, 0.0, 0.0, 8.4, 1.15),
            sd_sq_seg(x, y, -5.8, -5.8, 5.8, 5.8, 1.02),
        ), (0.0, 0.0)

    if role_key == "vertical":
        return sd_union(
            sd_sq_box(x, y, 0.0, 0.0, 1.55, 5.0),
            sd_sq_box(x, y, 0.0, -9.4, 1.55, 1.55),
            sd_sq_box(x, y, 0.0, 9.4, 1.55, 1.55),
        ), (0.0, 0.0)

    if role_key == "horizontal":
        return sd_union(
            sd_sq_box(x, y, 0.0, 0.0, 5.0, 1.55),
            sd_sq_box(x, y, -9.4, 0.0, 1.55, 1.55),
            sd_sq_box(x, y, 9.4, 0.0, 1.55, 1.55),
        ), (0.0, 0.0)

    if role_key in ("diagonal1", "diagonal2"):
        s = 1.0 if role_key == "diagonal1" else -1.0
        ang = math.pi / 4.0 * s
        return sd_union(
            sd_sq_seg(x, y, -3.5 * s, -3.5, 3.5 * s, 3.5, 1.52),
            sd_sq_box(x, y, -7.4 * s, -7.4, 1.52, 1.52, ang),
            sd_sq_box(x, y, 7.4 * s, 7.4, 1.52, 1.52, ang),
        ), (0.0, 0.0)

    if role_key == "move":
        return sd_union(
            sd_sq_box(x, y, 0.0, 0.0, 2.75, 2.75),
            sd_sq_box(x, y, -7.8, 0.0, 1.55, 1.55),
            sd_sq_box(x, y, 7.8, 0.0, 1.55, 1.55),
            sd_sq_box(x, y, 0.0, -7.8, 1.55, 1.55),
            sd_sq_box(x, y, 0.0, 7.8, 1.55, 1.55),
        ), (0.0, 0.0)

    if role_key == "alternate":
        return sd_union(
            sd_sq_box(x, y, 0.0, -9.2, 1.55, 1.55),
            sd_sq_box(x, y, 0.0, -4.6, 1.95, 2.6),
            sd_sq_box(x, y, 0.0, 1.6, 3.25, 3.25),
        ), (0.0, -9.2)

    if role_key == "handwriting":
        nib = sd_sq_box(x, y, -9.6, 9.6, 1.32, 1.32, math.pi / 4.0)
        shaft = sd_sq_seg(x, y, 6.8, -6.8, -5.6, 5.6, 1.65)
        collar = sd_sq_seg(x, y, 2.4, -6.2, 6.2, -2.4, 0.65)
        return sd_union(sd_sub(shaft, collar), nib), (-9.6, 9.6)

    if role_key in ("pin", "person"):
        hx, hy = -3.8, -4.0
        sq = sd_sq_box(x, y, hx, hy, 2.95, 2.95)
        badge = sd_sq_pin_badge(x, y) if role_key == "pin" else sd_sq_person_badge(x, y)
        return sd_union(sq, badge), (hx, hy)

    if role_key == "working":
        # 60 FPS Square-Orbit Proximity: satellite square glides around 90-degree square track, tugging central ▪!
        sx_o, sy_o = _sq_perimeter_xy(t, 7.8)
        main_sq = sd_sq_box(x, y, sx_o * 0.14, sy_o * 0.14, 3.25, 3.25)
        sat_sq = sd_sq_box(x, y, sx_o, sy_o, 1.85, 1.85)
        # Subtle trailing micro-square 12% behind along the square track
        tx_o, ty_o = _sq_perimeter_xy(t - 0.11, 7.8)
        trail_sq = sd_sq_box(x, y, tx_o, ty_o, 1.05, 1.05)
        return sd_union(main_sq, sat_sq, trail_sq), (0.0, 0.0)

    if role_key == "busy":
        # 60 FPS Kinetic Square Morph: singular ▪ splits & rotates into twin/quad orthogonal blocks and coalesces!
        ang = t * (math.pi / 2.0)
        split = 0.5 * (1.0 - math.cos(2.0 * math.pi * t))
        sep = 5.6 * split
        ca, sa = math.cos(ang), math.sin(ang)
        r_main = 3.35 - 0.85 * split
        b1 = sd_sq_box(x, y, sep * ca, sep * sa, r_main, r_main, ang)
        b2 = sd_sq_box(x, y, -sep * ca, -sep * sa, r_main, r_main, ang)
        r_sub = 1.95 * split
        if r_sub > 0.25:
            b3 = sd_sq_box(x, y, -sep * 0.72 * sa, sep * 0.72 * ca, r_sub, r_sub, ang)
            b4 = sd_sq_box(x, y, sep * 0.72 * sa, -sep * 0.72 * ca, r_sub, r_sub, ang)
            return sd_union(b1, b2, b3, b4), (0.0, 0.0)
        return sd_union(b1, b2), (0.0, 0.0)

    if role_key == "link":
        # 60 FPS Magnetic Square Halo Morph: solid ▪ <-> breathing hollow square frame □ + center ▪!
        m = 0.5 * (1.0 - math.cos(2.0 * math.pi * t))
        outer_h = 3.8 + 4.4 * m
        cut_h = max(0.0, 5.8 * m - 0.4)
        shell = sd_sq_box(x, y, 0.0, 0.0, outer_h, outer_h)
        if cut_h > 0.25:
            shell = sd_sub(shell, sd_sq_box(x, y, 0.0, 0.0, cut_h, cut_h))
        pinpoint = sd_sq_box(x, y, 0.0, 0.0, 1.25 + 0.55 * (1.0 - m), 1.25 + 0.55 * (1.0 - m))
        return sd_union(shell, pinpoint), (0.0, 0.0)

    if role_key == "help":
        hx, hy = -3.8, -4.0
        bob = -1.15 * math.sin(2.0 * math.pi * t)
        return sd_union(sd_sq_box(x, y, hx, hy, 2.95, 2.95), sd_sq_question_mark(x, y, 7.2, 6.2 + bob, t=0.76)), (hx, hy)

    raise ValueError(f"Unknown role_key: {role_key}")


# ---------------------------------------------------------------------------
# High-Level Pack Renderers
# ---------------------------------------------------------------------------

def render_edition_frame(
    edition: str,
    role_key: str,
    size: int,
    frame: int = 0,
    total: int = 1,
) -> tuple[Image.Image, tuple[int, int]]:
    lx, ly, _ = get_grid(size)
    sx, sy = sh_xy(size)
    t = frame / max(1, total)

    if edition in ("dot_white", "dot_black"):
        st = SOLID_WHITE if edition == "dot_white" else SOLID_BLACK
        d_b, (hx, hy) = proximity_dot_sdf(role_key, lx, ly, t)
        d_s, _ = proximity_dot_sdf(role_key, sx, sy, t)
        return shade_solid(size, d_b, d_s, st, rim_width=0.82), hotspot_px(size, hx, hy)

    if edition in ("dot_sq_white", "dot_sq_black"):
        st = SOLID_WHITE if edition == "dot_sq_white" else SOLID_BLACK
        d_b, (hx, hy) = proximity_dot_square_sdf(role_key, lx, ly, t)
        d_s, _ = proximity_dot_square_sdf(role_key, sx, sy, t)
        return shade_solid(size, d_b, d_s, st, rim_width=0.82), hotspot_px(size, hx, hy)

    if edition in ("solid_white", "solid_black"):
        st = SOLID_WHITE if edition == "solid_white" else SOLID_BLACK
        arms_b, dot_b, (hx, hy) = proximity_cross_sdfs(role_key, lx, ly, t)
        arms_s, dot_s, _ = proximity_cross_sdfs(role_key, sx, sy, t)
        d_b = arms_b if dot_b is None else np.minimum(arms_b, dot_b)
        d_s = arms_s if dot_s is None else np.minimum(arms_s, dot_s)
        cm = comet_arc(lx, ly, size, 11.4, 0.86, (t * 360.0) % 360.0) if role_key == "working" else None
        return shade_solid(size, d_b, d_s, st, comet=cm, rim_width=0.78), hotspot_px(size, hx, hy)

    if edition in ("acrylic_frost", "acrylic_smoke"):
        st = ACRYLIC_FROST if edition == "acrylic_frost" else ACRYLIC_SMOKE
        arms_b, dot_b, (hx, hy) = proximity_cross_sdfs(role_key, lx, ly, t)
        arms_s, dot_s, _ = proximity_cross_sdfs(role_key, sx, sy, t)
        cm = comet_arc(lx, ly, size, 11.4, 0.86, (t * 360.0) % 360.0) if role_key == "working" else None
        return shade_acrylic(size, arms_b, arms_s, dot_b, dot_s, st, comet=cm, rim_width=0.78), hotspot_px(size, hx, hy)

    raise ValueError(f"Unknown RGBA edition: {edition}")


def render_invert_frame(role_key: str, size: int, frame: int = 0, total: int = 1) -> tuple[np.ndarray, tuple[int, int]]:
    lx, ly, _ = get_grid(size)
    t = frame / max(1, total)
    arms, dot, (hx, hy) = proximity_cross_sdfs(role_key, lx, ly, t, for_invert=True)
    d = arms if dot is None else np.minimum(arms, dot)
    grid = np.where(d <= 0.0, INVERT, TRANS).astype(np.uint8)
    return grid, hotspot_px(size, hx, hy)


# ---------------------------------------------------------------------------
# Pack Specs, Multi-Size (32/48/64px) Installers, and 1920x1080 Previews
# ---------------------------------------------------------------------------

CURSOR_SPECS = [
    ("normal.cur",      "Arrow",       "Normal Select",         "cur", "normal",      1, 0),
    ("help.ani",        "Help",        "Help Select",           "ani", "help",       60, 1),
    ("working.ani",     "AppStarting", "Working in Background", "ani", "working",    48, 1),
    ("busy.ani",        "Wait",        "Busy",                  "ani", "busy",       48, 1),
    ("precision.cur",   "Crosshair",   "Precision Select",      "cur", "precision",   1, 0),
    ("text.cur",        "IBeam",       "Text Select",           "cur", "text",        1, 0),
    ("handwriting.cur", "NWPen",       "Handwriting",           "cur", "handwriting", 1, 0),
    ("unavailable.cur", "No",          "Unavailable",           "cur", "unavailable", 1, 0),
    ("vertical.cur",    "SizeNS",      "Vertical Resize",       "cur", "vertical",    1, 0),
    ("horizontal.cur",  "SizeWE",      "Horizontal Resize",     "cur", "horizontal",  1, 0),
    ("diagonal1.cur",   "SizeNWSE",    "Diagonal Resize 1",     "cur", "diagonal1",   1, 0),
    ("diagonal2.cur",   "SizeNESW",    "Diagonal Resize 2",     "cur", "diagonal2",   1, 0),
    ("move.cur",        "SizeAll",     "Move",                  "cur", "move",        1, 0),
    ("alternate.cur",   "UpArrow",     "Alternate Select",      "cur", "alternate",   1, 0),
    ("link.ani",        "Hand",        "Link Select",           "ani", "link",       48, 1),
    ("pin.cur",         "Pin",         "Location Select",       "cur", "pin",         1, 0),
    ("person.cur",      "Person",      "Person Select",         "cur", "person",      1, 0),
]


def write_install_inf(out_dir: Path, scheme_name: str, folder_name: str) -> None:
    keys = [
        ("pointer", "normal.cur"), ("help", "help.ani"), ("work", "working.ani"), ("busy", "busy.ani"),
        ("cross", "precision.cur"), ("text", "text.cur"), ("hand", "handwriting.cur"), ("unavailiable", "unavailable.cur"),
        ("vert", "vertical.cur"), ("horz", "horizontal.cur"), ("dgn1", "diagonal1.cur"), ("dgn2", "diagonal2.cur"),
        ("move", "move.cur"), ("alternate", "alternate.cur"), ("link", "link.ani"), ("pin", "pin.cur"), ("person", "person.cur"),
    ]
    scheme_list = ",".join(f"%10%\\%CUR_DIR%\\%{k}%" for k, _ in keys)
    copy_lines = "\n".join(f"%{k}%" for k, _ in keys)
    str_lines = "\n".join(f'{k:<13} = "{fn}"' for k, fn in keys)
    inf = f"""; {scheme_name} - Proximity Super-HD Multi-Size (32/48/64/96/128/256px) Cursor Scheme
; Right-click -> Install (Windows 11: Show more options -> Install)

[Version]
signature="$CHICAGO$"

[DefaultInstall]
CopyFiles = Scheme.Cur
AddReg    = Scheme.Reg

[DestinationDirs]
Scheme.Cur = 10,"%CUR_DIR%"

[Scheme.Reg]
HKCU,"Control Panel\\Cursors\\Schemes","%SCHEME_NAME%",,"{scheme_list}"

[Scheme.Cur]
{copy_lines}

[Strings]
CUR_DIR       = "Cursors\\{folder_name}"
SCHEME_NAME   = "{scheme_name}"
{str_lines}
"""
    (out_dir / "Install.inf").write_text(inf, encoding="utf-8", newline="\r\n")


def write_apply_ps1(out_dir: Path, scheme_name: str, folder_name: str) -> None:
    reg_entries = "\n".join(f'    "{role}" = Join-Path $InstallDir "{fn}"' for fn, role, _, _, _, _, _ in CURSOR_SPECS)
    scheme_order = ", ".join(f'"{fn}"' for fn, _, _, _, _, _, _ in CURSOR_SPECS)
    ps1 = f"""<#
.SYNOPSIS
    Installs and activates "{scheme_name}" with selectable native size (32, 48, or 64 px — no Admin required).
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\\Apply-Cursor.ps1
    powershell -ExecutionPolicy Bypass -File .\\Apply-Cursor.ps1 -Size 48
    powershell -ExecutionPolicy Bypass -File .\\Apply-Cursor.ps1 -Size 64
    powershell -ExecutionPolicy Bypass -File .\\Apply-Cursor.ps1 -RestoreDefault
#>
param(
    [ValidateSet(32, 48, 64)]
    [int]$Size = 32,
    [switch]$RestoreDefault
)

$ErrorActionPreference = "Stop"

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class CursorRefresh {{
    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool SystemParametersInfo(uint uiAction, uint uiParam, IntPtr pvParam, uint fWinIni);
    public static void Reload() {{
        SystemParametersInfo(0x0057, 0, IntPtr.Zero, 0x01 | 0x02);
    }}
}}
"@

$RegPath = "HKCU:\\Control Panel\\Cursors"

if ($RestoreDefault) {{
    $roles = @("Arrow","Help","AppStarting","Wait","Crosshair","IBeam","NWPen","No","SizeNS","SizeWE","SizeNWSE","SizeNESW","SizeAll","UpArrow","Hand","Pin","Person")
    foreach ($r in $roles) {{ Set-ItemProperty -Path $RegPath -Name $r -Value "" -Type ExpandString }}
    Set-ItemProperty -Path $RegPath -Name "(Default)" -Value "Windows Default"
    Set-ItemProperty -Path $RegPath -Name "Scheme Source" -Value 0
    Set-ItemProperty -Path $RegPath -Name "CursorBaseSize" -Value 32 -Type DWord
    [CursorRefresh]::Reload()
    Write-Host "Restored Windows Default cursor scheme (32px)." -ForegroundColor Green
    exit 0
}}

$SrcDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$InstallDir = Join-Path $env:LOCALAPPDATA "Cursors\\{folder_name}"
New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null

$Files = @({scheme_order})
foreach ($f in $Files) {{ Copy-Item -Path (Join-Path $SrcDir $f) -Destination (Join-Path $InstallDir $f) -Force }}

$Map = @{{
{reg_entries}
}}
foreach ($kv in $Map.GetEnumerator()) {{ Set-ItemProperty -Path $RegPath -Name $kv.Key -Value $kv.Value -Type ExpandString }}

$SchemePath = "HKCU:\\Control Panel\\Cursors\\Schemes"
if (-not (Test-Path $SchemePath)) {{ New-Item -Path $SchemePath -Force | Out-Null }}
$SchemeValue = ($Files | ForEach-Object {{ Join-Path $InstallDir $_ }}) -join ","
Set-ItemProperty -Path $SchemePath -Name "{scheme_name}" -Value $SchemeValue -Type ExpandString
Set-ItemProperty -Path $RegPath -Name "(Default)" -Value "{scheme_name}"
Set-ItemProperty -Path $RegPath -Name "Scheme Source" -Value 1
Set-ItemProperty -Path $RegPath -Name "CursorBaseSize" -Value $Size -Type DWord

[CursorRefresh]::Reload()
Write-Host "Applied '{scheme_name}' at ${{Size}}x${{Size}} px! Installed to: $InstallDir" -ForegroundColor Cyan
"""
    (out_dir / "Apply-Cursor.ps1").write_text(ps1, encoding="utf-8")


def _load_font(candidates: Sequence[str], size: int):
    fonts_dir = Path(r"C:\Windows\Fonts")
    for name in candidates:
        p = fonts_dir / name
        if p.exists():
            return ImageFont.truetype(str(p), size=size)
    return ImageFont.load_default()


def render_dual_showcase_1080p(
    title: str,
    subtitle: str,
    badge_left: str,
    badge_mid: str,
    left_ed: str,
    right_ed: str,
    left_96: list[tuple[str, str, str, list[Image.Image], int]],
    right_96: list[tuple[str, str, str, list[Image.Image], int]],
    out_gif: Path,
    out_png: Path,
    acrylic_bg: bool = False,
) -> None:
    W, H = 1920, 1080
    total_steps = 48

    f_title = _load_font(["segoeuib.ttf", "arialbd.ttf"], 34)
    f_sub = _load_font(["segoeui.ttf", "arial.ttf"], 16)
    f_pill = _load_font(["segoeuib.ttf", "arialbd.ttf"], 13)
    f_label = _load_font(["segoeuib.ttf", "arialbd.ttf"], 18)
    f_file = _load_font(["CascadiaMono.ttf", "consola.ttf", "segoeui.ttf"], 14)
    f_footer = _load_font(["segoeui.ttf", "arial.ttf"], 14)

    bg_col = (11, 13, 19)
    card_bg = (20, 23, 33)
    border_dim = (40, 47, 64)
    border_ani = (125, 211, 252)
    text_main = (242, 246, 252)
    text_muted = (142, 154, 176)
    accent = (125, 211, 252)

    base = Image.new("RGBA", (W, H), bg_col + (255,))
    draw = ImageDraw.Draw(base)

    emblem, _ = render_edition_frame(left_ed, "normal", 48)
    base.alpha_composite(emblem, (54, 32))
    draw.text((112, 27), title, fill=text_main, font=f_title)
    draw.text((112, 68), f"{subtitle}  |  Multi-Size 32/48/64–256px Super-HD  |  60 FPS .ani", fill=text_muted, font=f_sub)

    pills = [
        (badge_left, (28, 35, 50), text_main),
        (badge_mid, (24, 42, 60), accent),
        ("32 / 48 / 64px", (28, 35, 50), text_main),
    ]
    px_right = W - 55
    for ptext, pfill, ptcol in reversed(pills):
        bb = draw.textbbox((0, 0), ptext, font=f_pill)
        pw = (bb[2] - bb[0]) + 24
        px0 = px_right - pw
        draw.rounded_rectangle([px0, 41, px_right, 71], radius=15, fill=pfill, outline=(66, 76, 98))
        draw.text((px0 + 12, 47), ptext, fill=ptcol, font=f_pill)
        px_right = px0 - 10
    draw.line([(55, 102), (W - 55, 102)], fill=(30, 36, 50), width=1)

    cols = 6
    start_x, start_y = 55, 118
    gap_x, gap_y = 20, 20
    card_w, card_h = 285, 294
    stage_pad = 14
    stage_w = card_w - 2 * stage_pad
    stage_h = 196
    half_w = stage_w // 2

    ani_slots = []

    def draw_stage_bg(sx0: int, sy0: int, is_macro: bool):
        if is_macro:
            if acrylic_bg:
                # Colorful wallpaper gradient stripe so frosted acrylic translucency visibly shines through!
                qw = stage_w // 4
                cols_band = [(22, 74, 156), (48, 152, 212), (218, 92, 138), (242, 198, 72)]
                for bi, cb in enumerate(cols_band):
                    bx0 = sx0 + bi * qw
                    bx1 = sx0 + stage_w - 1 if bi == 3 else bx0 + qw - 1
                    draw.rectangle([bx0, sy0, bx1, sy0 + stage_h - 1], fill=cb)
            else:
                draw.rectangle([sx0, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], fill=(128, 132, 144))
            draw.rectangle([sx0, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], outline=border_ani, width=1)
        else:
            if acrylic_bg:
                # Deep cobalt-dark on left (showing Frost glass) + soft pastel-light on right (showing Smoke glass)
                draw.rectangle([sx0, sy0, sx0 + half_w - 1, sy0 + stage_h - 1], fill=(16, 28, 52))
                draw.rectangle([sx0 + half_w, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], fill=(232, 240, 250))
                # Subtle diagonal accent stripes behind acrylic to prove true translucency!
                draw.line([(sx0 + 14, sy0 + stage_h - 18), (sx0 + half_w - 14, sy0 + 18)], fill=(38, 108, 182), width=10)
                draw.line([(sx0 + half_w + 14, sy0 + stage_h - 18), (sx0 + stage_w - 14, sy0 + 18)], fill=(182, 210, 242), width=10)
            else:
                draw.rectangle([sx0, sy0, sx0 + half_w - 1, sy0 + stage_h - 1], fill=(16, 18, 26))
                draw.rectangle([sx0 + half_w, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], fill=(242, 245, 250))
            draw.rectangle([sx0, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], outline=(46, 54, 72), width=1)

    def draw_chrome(slot_idx: int, label: str, sublabel: str, is_ani: bool = False, is_macro: bool = False):
        r, c = divmod(slot_idx, cols)
        x0 = start_x + c * (card_w + gap_x)
        y0 = start_y + r * (card_h + gap_y)
        draw.rounded_rectangle(
            [x0, y0, x0 + card_w, y0 + card_h],
            radius=14,
            fill=card_bg,
            outline=border_ani if (is_ani or is_macro) else border_dim,
            width=1,
        )
        sx0, sy0 = x0 + stage_pad, y0 + stage_pad
        draw_stage_bg(sx0, sy0, is_macro)

        if is_ani:
            bx1, by0 = sx0 + stage_w - 8, sy0 + 8
            bb = draw.textbbox((0, 0), "60 FPS", font=f_pill)
            bw = (bb[2] - bb[0]) + 14
            draw.rounded_rectangle([bx1 - bw, by0, bx1, by0 + 22], radius=6, fill=(20, 26, 38), outline=(96, 114, 144))
            draw.text((bx1 - bw + 7, by0 + 2), "60 FPS", fill=text_main, font=f_pill)

        cx_card = x0 + card_w // 2
        lb = draw.textbbox((0, 0), label, font=f_label)
        draw.text((cx_card - (lb[2] - lb[0]) // 2, y0 + stage_pad + stage_h + 14), label, fill=text_main, font=f_label)
        sb = draw.textbbox((0, 0), sublabel, font=f_file)
        draw.text((cx_card - (sb[2] - sb[0]) // 2, y0 + stage_pad + stage_h + 44), sublabel, fill=accent if (is_ani or is_macro) else text_muted, font=f_file)
        return sx0, sy0

    cur_size = 96
    for idx, ((fn, label, kind, l_imgs, jif), (_, _, _, r_imgs, _)) in enumerate(zip(left_96, right_96)):
        is_ani = kind == "ani"
        sub = f"{fn}  ({60 // jif}fps)" if is_ani else fn
        sx0, sy0 = draw_chrome(idx, label, sub, is_ani=is_ani)
        lx_p = sx0 + (half_w - cur_size) // 2
        rx_p = sx0 + half_w + ((stage_w - half_w) - cur_size) // 2
        cy = sy0 + (stage_h - cur_size) // 2
        if not is_ani:
            base.alpha_composite(l_imgs[0], (lx_p, cy))
            base.alpha_composite(r_imgs[0], (rx_p, cy))
        else:
            ani_slots.append((lx_p, rx_p, cy, l_imgs, r_imgs))

    # Slot #18: Macro showcase (Multi-size 32/48/64px comparison OR Translucent Acrylic Color Band!)
    macro_title = "Acrylic Glass Translucency" if acrylic_bg else "32 · 48 · 64px Native Sizes"
    macro_sub = "Frost & Smoke over Color" if acrylic_bg else "Live 60 FPS Morph Macro"
    m_sx0, m_sy0 = draw_chrome(17, macro_title, macro_sub, is_macro=True)
    m_sz = 116
    l_macro = [render_edition_frame(left_ed, "busy", 128, f, total_steps)[0].resize((m_sz, m_sz), Image.Resampling.LANCZOS) for f in range(total_steps)]
    r_macro = [render_edition_frame(right_ed, "busy", 128, f, total_steps)[0].resize((m_sz, m_sz), Image.Resampling.LANCZOS) for f in range(total_steps)]
    m_lx, m_rx = m_sx0 + 10, m_sx0 + stage_w - m_sz - 10
    m_cy = m_sy0 + (stage_h - m_sz) // 2

    ftxt = f"github.com/dotarma/proximity   |   {title}   |   Native 32×32, 48×48, 64×64 up to 256×256 Super-HD"
    fb = draw.textbbox((0, 0), ftxt, font=f_footer)
    draw.text(((W - (fb[2] - fb[0])) // 2, H - 30), ftxt, fill=(104, 116, 138), font=f_footer)

    def compose_step(step: int) -> Image.Image:
        fr = base.copy()
        for lx_p, rx_p, cy_p, l_im, r_im in ani_slots:
            fi = int((step / total_steps) * len(l_im)) % len(l_im)
            fr.alpha_composite(l_im[fi], (lx_p, cy_p))
            fr.alpha_composite(r_im[fi], (rx_p, cy_p))
        fr.alpha_composite(l_macro[step], (m_lx, m_cy))
        fr.alpha_composite(r_macro[step], (m_rx, m_cy))
        return fr.convert("RGB")

    still_rgb = compose_step(12)
    still_rgb.save(out_png, optimize=True)
    pal_img = still_rgb.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    gif_frames = [compose_step(s).quantize(palette=pal_img, dither=Image.Dither.NONE) for s in range(total_steps)]
    gif_frames[0].save(out_gif, save_all=True, append_images=gif_frames[1:], duration=20, loop=0, optimize=True, disposal=1)


def render_invert_showcase_1080p(
    grids_96: list[tuple[str, str, str, list[np.ndarray], int]],
    out_gif: Path,
    out_png: Path,
) -> None:
    W, H = 1920, 1080
    total_steps = 48

    f_title = _load_font(["segoeuib.ttf", "arialbd.ttf"], 34)
    f_sub = _load_font(["segoeui.ttf", "arial.ttf"], 16)
    f_pill = _load_font(["segoeuib.ttf", "arialbd.ttf"], 13)
    f_label = _load_font(["segoeuib.ttf", "arialbd.ttf"], 18)
    f_file = _load_font(["CascadiaMono.ttf", "consola.ttf", "segoeui.ttf"], 14)
    f_footer = _load_font(["segoeui.ttf", "arial.ttf"], 14)

    bg_col = (11, 13, 19)
    card_bg = (20, 23, 33)
    border_dim = (40, 47, 64)
    border_ani = (125, 211, 252)
    dark_bg = (14, 16, 22)
    light_bg = (244, 246, 250)
    text_main = (242, 246, 252)
    text_muted = (142, 154, 176)
    accent = (125, 211, 252)

    base = Image.new("RGB", (W, H), bg_col)
    draw = ImageDraw.Draw(base)
    draw.rectangle([54, 32, 78, 80], fill=dark_bg)
    draw.rectangle([78, 32, 102, 80], fill=light_bg)
    draw.rectangle([54, 32, 102, 80], outline=(80, 90, 114))
    emblem_g, _ = render_invert_frame("normal", 48)

    draw.text((114, 27), "Proximity — Invert HD", fill=text_main, font=f_title)
    draw.text((114, 68), "Sculpted Tapered Proximity Cross in True 1bpp Hardware XOR  |  32/48/64–256px  |  60 FPS .ani", fill=text_muted, font=f_sub)

    pills = [("True Hardware XOR", (24, 40, 58), accent), ("32 / 48 / 64–256px", (28, 35, 50), text_main), ("60 FPS .ani", (28, 35, 50), text_main)]
    px_right = W - 55
    for ptext, pfill, ptcol in reversed(pills):
        bb = draw.textbbox((0, 0), ptext, font=f_pill)
        pw = (bb[2] - bb[0]) + 24
        px0 = px_right - pw
        draw.rounded_rectangle([px0, 41, px_right, 71], radius=15, fill=pfill, outline=(66, 76, 98))
        draw.text((px0 + 12, 47), ptext, fill=ptcol, font=f_pill)
        px_right = px0 - 10
    draw.line([(55, 102), (W - 55, 102)], fill=(30, 36, 50), width=1)

    def apply_xor(arr: np.ndarray, grid: np.ndarray, x0: int, y0: int):
        h, w = grid.shape
        reg = arr[y0:y0 + h, x0:x0 + w]
        m = grid == INVERT
        reg[m] = 255 - reg[m]

    base_arr = np.array(base, dtype=np.uint8)
    apply_xor(base_arr, emblem_g, 54, 32)
    base = Image.fromarray(base_arr, mode="RGB")
    draw = ImageDraw.Draw(base)

    cols, start_x, start_y, gap_x, gap_y = 6, 55, 118, 20, 20
    card_w, card_h, stage_pad, stage_h = 285, 294, 14, 196
    stage_w = card_w - 2 * stage_pad
    half_w = stage_w // 2
    ani_slots, static_ops = [], []

    def draw_chrome(slot_idx: int, label: str, sublabel: str, is_ani: bool = False, is_rgb: bool = False):
        r, c = divmod(slot_idx, cols)
        x0, y0 = start_x + c * (card_w + gap_x), start_y + r * (card_h + gap_y)
        draw.rounded_rectangle([x0, y0, x0 + card_w, y0 + card_h], radius=14, fill=card_bg, outline=border_ani if (is_ani or is_rgb) else border_dim, width=1)
        sx0, sy0 = x0 + stage_pad, y0 + stage_pad
        if not is_rgb:
            draw.rectangle([sx0, sy0, sx0 + half_w - 1, sy0 + stage_h - 1], fill=dark_bg)
            draw.rectangle([sx0 + half_w, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], fill=light_bg)
            draw.rectangle([sx0, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], outline=(46, 54, 72), width=1)
        else:
            qw, qh = stage_w // 2, stage_h // 2
            draw.rectangle([sx0, sy0, sx0 + qw - 1, sy0 + qh - 1], fill=(220, 48, 64))
            draw.rectangle([sx0 + qw, sy0, sx0 + stage_w - 1, sy0 + qh - 1], fill=(32, 130, 235))
            draw.rectangle([sx0, sy0 + qh, sx0 + qw - 1, sy0 + stage_h - 1], fill=(24, 178, 96))
            draw.rectangle([sx0 + qw, sy0 + qh, sx0 + stage_w - 1, sy0 + stage_h - 1], fill=(242, 196, 36))
            draw.rectangle([sx0, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], outline=border_ani, width=1)
        if is_ani:
            bx1, by0 = sx0 + stage_w - 8, sy0 + 8
            bb = draw.textbbox((0, 0), "60 FPS", font=f_pill)
            bw = (bb[2] - bb[0]) + 14
            draw.rounded_rectangle([bx1 - bw, by0, bx1, by0 + 22], radius=6, fill=(20, 26, 38), outline=(96, 114, 144))
            draw.text((bx1 - bw + 7, by0 + 2), "60 FPS", fill=text_main, font=f_pill)
        cx_c = x0 + card_w // 2
        lb = draw.textbbox((0, 0), label, font=f_label)
        draw.text((cx_c - (lb[2] - lb[0]) // 2, y0 + stage_pad + stage_h + 14), label, fill=text_main, font=f_label)
        sb = draw.textbbox((0, 0), sublabel, font=f_file)
        draw.text((cx_c - (sb[2] - sb[0]) // 2, y0 + stage_pad + stage_h + 44), sublabel, fill=accent if (is_ani or is_rgb) else text_muted, font=f_file)
        return sx0, sy0

    for idx, (fn, label, kind, g_list, jif) in enumerate(grids_96):
        is_ani = kind == "ani"
        sx0, sy0 = draw_chrome(idx, label, f"{fn}  ({60 // jif}fps)" if is_ani else fn, is_ani=is_ani)
        cx, cy = sx0 + (stage_w - 96) // 2, sy0 + (stage_h - 96) // 2
        if not is_ani:
            static_ops.append((g_list[0], cx, cy))
        else:
            ani_slots.append((cx, cy, g_list))

    m_sx0, m_sy0 = draw_chrome(17, "Live RGB Hardware XOR", "128px Native Radial Spin", is_rgb=True)
    m_grids = [render_invert_frame("busy", 128, f, total_steps)[0] for f in range(total_steps)]
    m_cx, m_cy = m_sx0 + (stage_w - 128) // 2, m_sy0 + (stage_h - 128) // 2

    ftxt = "github.com/dotarma/proximity   |   Proximity-Invert: True 1bpp Hardware XOR (~ScreenColor) · 32 / 48 / 64–256px"
    fb = draw.textbbox((0, 0), ftxt, font=f_footer)
    draw.text(((W - (fb[2] - fb[0])) // 2, H - 30), ftxt, fill=(104, 116, 138), font=f_footer)

    base_arr = np.array(base, dtype=np.uint8)
    for g, cx, cy in static_ops:
        apply_xor(base_arr, g, cx, cy)

    def compose_step(step: int) -> Image.Image:
        arr = base_arr.copy()
        for cx, cy, g_list in ani_slots:
            fi = int((step / total_steps) * len(g_list)) % len(g_list)
            apply_xor(arr, g_list[fi], cx, cy)
        apply_xor(arr, m_grids[step], m_cx, m_cy)
        return Image.fromarray(arr, mode="RGB")

    still_rgb = compose_step(12)
    still_rgb.save(out_png, optimize=True)
    pal_img = still_rgb.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    gif_frames = [compose_step(s).quantize(palette=pal_img, dither=Image.Dither.NONE) for s in range(total_steps)]
    gif_frames[0].save(out_gif, save_all=True, append_images=gif_frames[1:], duration=20, loop=0, optimize=True, disposal=1)


# ---------------------------------------------------------------------------
# Parallel Job Runners
# ---------------------------------------------------------------------------

def _build_rgba_pack(root: Path, edition: str, folder: str, scheme: str) -> list[tuple[str, str, str, list[Image.Image], int]]:
    out_dir = root / folder
    out_dir.mkdir(parents=True, exist_ok=True)
    imgs_96 = []
    for fn, _role, label, kind, role_key, n_frames, jif_rate in CURSOR_SPECS:
        target = out_dir / fn
        if kind == "cur":
            entries = [render_edition_frame(edition, role_key, s) for s in CUR_SIZES]
            target.write_bytes(encode_cur(entries))
            imgs_96.append((fn, label, kind, [entries[2][0]], jif_rate))
        else:
            ani_frames, preview96 = [], []
            for f in range(n_frames):
                entries = [render_edition_frame(edition, role_key, s, f, n_frames) for s in ANI_SIZES]
                ani_frames.append(encode_cur(entries))
                preview96.append(entries[1][0])
            target.write_bytes(encode_ani(ani_frames, jif_rate=jif_rate, name=f"{scheme} - {label}", author="dotarma/proximity"))
            imgs_96.append((fn, label, kind, preview96, jif_rate))
    write_install_inf(out_dir, scheme, folder)
    write_apply_ps1(out_dir, scheme, folder)
    return imgs_96


def _job_dual_group(args_t: tuple[Path, str, str, str, str, str, str, str, str, str, str, str, bool]) -> str:
    root, prev_key, title, subtitle, b_left, b_mid, l_ed, l_dir, l_sc, r_ed, r_dir, r_sc, is_acrylic = args_t
    prev_dir = root / "previews"
    prev_dir.mkdir(parents=True, exist_ok=True)
    l96 = _build_rgba_pack(root, l_ed, l_dir, l_sc)
    r96 = _build_rgba_pack(root, r_ed, r_dir, r_sc)
    render_dual_showcase_1080p(
        title, subtitle, b_left, b_mid, l_ed, r_ed, l96, r96,
        prev_dir / f"{prev_key}_1920x1080.gif",
        prev_dir / f"{prev_key}_1920x1080.png",
        acrylic_bg=is_acrylic,
    )
    return f"Built {l_dir} & {r_dir} + 1080p preview"


def _job_invert(root: Path) -> str:
    folder, scheme = "Proximity-Invert", "Proximity Invert HD"
    out_dir = root / folder
    out_dir.mkdir(parents=True, exist_ok=True)
    prev_dir = root / "previews"
    prev_dir.mkdir(parents=True, exist_ok=True)
    g96 = []
    for fn, _role, label, kind, role_key, n_frames, jif_rate in CURSOR_SPECS:
        target = out_dir / fn
        if kind == "cur":
            entries = [render_invert_frame(role_key, s) for s in CUR_SIZES]
            target.write_bytes(encode_cur_1bpp(entries))
            g96.append((fn, label, kind, [entries[2][0]], jif_rate))
        else:
            ani_frames, p96 = [], []
            for f in range(n_frames):
                entries = [render_invert_frame(role_key, s, f, n_frames) for s in ANI_SIZES]
                ani_frames.append(encode_cur_1bpp(entries))
                p96.append(entries[1][0])
            target.write_bytes(encode_ani(ani_frames, jif_rate=jif_rate, name=f"{scheme} - {label}", author="dotarma/proximity"))
            g96.append((fn, label, kind, p96, jif_rate))
    write_install_inf(out_dir, scheme, folder)
    write_apply_ps1(out_dir, scheme, folder)
    render_invert_showcase_1080p(g96, prev_dir / "proximity_invert_1920x1080.gif", prev_dir / "proximity_invert_1920x1080.png")
    return f"Built {folder} (1bpp Hardware XOR up to 256px) + 1080p preview"


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Proximity Super-HD Multi-Size Cursor Collection.")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--workers", type=int, default=min(4, max(1, os.cpu_count() or 4)))
    parser.add_argument("--only-dot-square", action="store_true", help="Only build Proximity-Dot-Square packs")
    args = parser.parse_args()

    dot_sq_job = (
        args.out, "proximity_dot_square",
        "Proximity Dot Square — Dynamic Morphing",
        "100% Square Orthogonal Dynamic Dot (▪) with 60 FPS Kinetic Morphing — Zero Circles",
        "Square Dot (▪)", "100% Square Morph",
        "dot_sq_white", "Proximity-Dot-Square-White", "Proximity Dot Square White",
        "dot_sq_black", "Proximity-Dot-Square-Black", "Proximity Dot Square Black",
        False,
    )

    dual_jobs = [
        (
            args.out, "proximity_dot",
            "Proximity Dot — Dynamic Morphing",
            "Pure Dynamic Dot (.) with 60 FPS Liquid Metaball SDF Morphing — Zero Crosshairs",
            "Dynamic Dot (.)", "Liquid SDF Morph",
            "dot_white", "Proximity-Dot-White", "Proximity Dot White",
            "dot_black", "Proximity-Dot-Black", "Proximity Dot Black",
            False,
        ),
        dot_sq_job,
        (
            args.out, "proximity_solid",
            "Proximity Cross — Solid Monochrome",
            "Sculpted Tapered Cross Arms Hovering in Magnetic Proximity Around Floating Core (.)",
            "Solid White & Black", "Tapered Cross SDF",
            "solid_white", "Proximity-Solid-White", "Proximity Solid White",
            "solid_black", "Proximity-Solid-Black", "Proximity Solid Black",
            False,
        ),
        (
            args.out, "proximity_acrylic",
            "Proximity Cross — Frosted Acrylic",
            "Translucent Windows 11 Frosted Acrylic Glass with Specular Catchlight & Luminous Core (.)",
            "Frost & Smoke Glass", "Frosted Acrylic RGBA",
            "acrylic_frost", "Proximity-Acrylic-Frost", "Proximity Acrylic Frost",
            "acrylic_smoke", "Proximity-Acrylic-Smoke", "Proximity Acrylic Smoke",
            True,
        ),
    ]

    if args.only_dot_square:
        print("Building Proximity-Dot-Square (2 packs, 34 cursors) + 1080p preview...")
        print("  [OK]", _job_dual_group(dot_sq_job), flush=True)
        return

    print(f"Building Proximity collection (9 packs, 153 cursors) with {args.workers} workers...")
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(_job_dual_group, j) for j in dual_jobs]
        futs.append(ex.submit(_job_invert, args.out))
        for fut in concurrent.futures.as_completed(futs):
            print("  [OK]", fut.result(), flush=True)
    print("All Proximity packs and 1920x1080 previews generated successfully!")


if __name__ == "__main__":
    main()
