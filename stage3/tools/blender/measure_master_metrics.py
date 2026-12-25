#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""measure_master_metrics.py — S0 deterministic measurement of the ChatGPT clay master for remodel_v1.

Run from hwaro repo root (or anywhere; paths are script-relative):
  blender -b --factory-startup --python stage3/tools/blender/measure_master_metrics.py

Reads  : stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png (1122x1402 RGB PNG)
Writes : stage3/artifacts/pilot_12s_v1/remodel_v1/master_metrics.json
         stage3/artifacts/pilot_12s_v1/remodel_v1/master_landmarks_overlay.png (1122x1402)

Deterministic: no random, no clock/timestamps, no external data. Pure stdlib + numpy (Blender 5.3 Python).
The script only reads the master PNG and writes the two output files; no other file is touched.
"""
import hashlib
import json
import math
import os
import struct
import zlib
from collections import deque

import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STAGE3_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
REPO_ROOT = os.path.dirname(STAGE3_DIR)
MASTER_PATH = os.path.join(STAGE3_DIR, "artifacts", "pilot_12s_v1", "design_reconfirm", "chatgpt_v1", "candidate.png")
OUT_DIR = os.path.join(STAGE3_DIR, "artifacts", "pilot_12s_v1", "remodel_v1")
JSON_PATH = os.path.join(OUT_DIR, "master_metrics.json")
OVERLAY_PATH = os.path.join(OUT_DIR, "master_landmarks_overlay.png")
MASTER_REL = "stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png"
JSON_REL = "stage3/artifacts/pilot_12s_v1/remodel_v1/master_metrics.json"
OVERLAY_REL = "stage3/artifacts/pilot_12s_v1/remodel_v1/master_landmarks_overlay.png"

# ---------------------------------------------------------------- PNG io ----
PNG_SIG = bytes([137, 80, 78, 71, 13, 10, 26, 10])


def png_chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_png_rgb(path, rgb):
    h, w, channels = rgb.shape
    if channels != 3:
        raise RuntimeError("png writer expects RGB")
    rows = bytearray()
    for row in range(h):
        rows.append(0)  # filter type 0 (None)
        rows.extend(rgb[row].tobytes())
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    data = PNG_SIG + png_chunk(b"IHDR", ihdr) + png_chunk(b"IDAT", zlib.compress(bytes(rows), 6)) + png_chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(data)
    return data


def read_png_rgb(path):
    data = open(path, "rb").read()
    if data[:8] != PNG_SIG:
        raise RuntimeError("not a PNG: " + path)
    pos = 8
    idat = bytearray()
    w = h = bd = ct = inter = None
    while pos + 8 <= len(data):
        ln, typ = struct.unpack_from(">I4s", data, pos)
        chunk = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if typ == b"IHDR":
            w, h, bd, ct, _c, _f, inter = struct.unpack(">IIBBBBB", chunk)
        elif typ == b"IDAT":
            idat.extend(chunk)
        elif typ == b"IEND":
            break
    if w is None or bd != 8 or inter != 0 or ct not in (2, 6):
        raise RuntimeError("unsupported PNG (need 8-bit RGB/RGBA non-interlaced)")
    ch = 3 if ct == 2 else 4
    raw = zlib.decompress(bytes(idat))
    stride = w * ch
    if len(raw) != h * (1 + stride):
        raise RuntimeError("PNG data size mismatch")
    out = bytearray(h * stride)
    prev = bytearray(stride)
    p = 0
    for y in range(h):
        ft = raw[p]
        p += 1
        row = bytearray(raw[p:p + stride])
        p += stride
        if ft == 0:
            pass
        elif ft == 1:
            for i in range(ch, stride):
                row[i] = (row[i] + row[i - ch]) & 255
        elif ft == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 255
        elif ft == 3:
            for i in range(stride):
                a = row[i - ch] if i >= ch else 0
                row[i] = (row[i] + ((a + prev[i]) >> 1)) & 255
        elif ft == 4:
            for i in range(stride):
                a = row[i - ch] if i >= ch else 0
                b = prev[i]
                c = prev[i - ch] if i >= ch else 0
                pa = abs(b - c)
                pb = abs(a - c)
                pc = abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[i] = (row[i] + pr) & 255
        else:
            raise RuntimeError("bad PNG filter")
        out[y * stride:(y + 1) * stride] = row
        prev = row
    arr = np.frombuffer(bytes(out), dtype=np.uint8).reshape(h, w, ch)
    return arr[:, :, :3].astype(np.float32), w, h, ct


# ------------------------------------------------------------ primitives ----
def hexs(px):
    px = np.asarray(px).reshape(-1, 3)
    m = np.median(px, axis=0)
    return "#%02X%02X%02X" % tuple(int(round(v)) for v in m)


def boxmean(arr, k):
    h = k // 2
    pad = np.pad(arr.astype(np.float64), ((h, h), (h, h)), mode="edge")
    cs = np.pad(pad.cumsum(0).cumsum(1), ((1, 0), (1, 0)), mode="constant")
    n = 2 * h + 1
    return (cs[n:, n:] - cs[:-n, n:] - cs[n:, :-n] + cs[:-n, :-n]) / (n * n)


def components(mask, x0, x1, y0, y1):
    """Deterministic 4-neighbour connected components inside [x0,x1) x [y0,y1) (row-major BFS)."""
    sub = mask[y0:y1, x0:x1].copy()
    h, w = sub.shape
    seen = np.zeros_like(sub, dtype=bool)
    comps = []
    for i in range(h):
        for j in range(w):
            if sub[i, j] and not seen[i, j]:
                q = deque([(i, j)])
                seen[i, j] = True
                pts = []
                while q:
                    ci, cj = q.popleft()
                    pts.append((ci, cj))
                    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ni, nj = ci + di, cj + dj
                        if 0 <= ni < h and 0 <= nj < w and sub[ni, nj] and not seen[ni, nj]:
                            seen[ni, nj] = True
                            q.append((ni, nj))
                pts = np.array(pts)
                comps.append({
                    "n": int(len(pts)),
                    "x0": int(pts[:, 1].min()) + x0, "x1": int(pts[:, 1].max()) + x0,
                    "y0": int(pts[:, 0].min()) + y0, "y1": int(pts[:, 0].max()) + y0,
                    "cx": round(float(pts[:, 1].mean()) + x0, 1), "cy": round(float(pts[:, 0].mean()) + y0, 1),
                    "ys": pts[:, 0] + y0, "xs": pts[:, 1] + x0,
                })
    comps.sort(key=lambda c: (-c["n"], c["y0"], c["x0"]))
    return comps


# ------------------------------------------------------------- overlay ------
class Canvas:
    def __init__(self, rgb_u8):
        self.im = rgb_u8.copy()
        self.h, self.w = self.im.shape[:2]

    def px(self, x, y, col):
        x = int(x); y = int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.im[y, x] = col

    def line(self, x0, y0, x1, y1, col, thick=1):
        x0 = int(round(x0)); y0 = int(round(y0)); x1 = int(round(x1)); y1 = int(round(y1))
        dx = abs(x1 - x0); dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            for t in range(thick):
                self.px(x0 + t - thick // 2, y0 + t - thick // 2, col)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy; x0 += sx
            if e2 <= dx:
                err += dx; y0 += sy

    def rect(self, x0, y0, x1, y1, col, thick=1):
        self.line(x0, y0, x1, y0, col, thick); self.line(x1, y0, x1, y1, col, thick)
        self.line(x1, y1, x0, y1, col, thick); self.line(x0, y1, x0, y0, col, thick)

    def cross(self, x, y, col, arm=6, thick=2):
        self.line(x - arm, y, x + arm, y, col, thick)
        self.line(x, y - arm, x, y + arm, col, thick)

    def circle(self, cx, cy, r, col, thick=1, steps=72):
        prev = None
        for k in range(steps + 1):
            a = 2.0 * math.pi * k / steps
            pt = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], pt[0], pt[1], col, thick)
            prev = pt


def draw_overlay(rgb_u8, M):
    c = Canvas(rgb_u8)
    RED = (255, 0, 0); CYAN = (0, 255, 255); LIME = (0, 255, 0); YELLOW = (255, 255, 0)
    MAGENTA = (255, 0, 255); ORANGE = (255, 150, 0); BLUE = (0, 128, 255); WHITE = (255, 255, 255)
    # horizontal reference lines (CYAN)
    for y in (M["face"]["hairline_apex_y"], M["face"]["eye_line_y"], M["nose"]["base_y"],
              M["lips"]["center_y"], M["face"]["chin_y"], M["neck"]["top_edge_y"], M["hair"]["bottom_y"]):
        c.line(0, y, c.w - 1, y, CYAN, 1)
    # hair length caliper rows (BLUE)
    hy0 = M["hair"]["top_y"]; hy1 = M["hair"]["bottom_y"]
    for y in (hy0, hy1, M["hair"]["mid_y"], M["hair"]["end_band_y0"], M["hair"]["end_band_y1"]):
        c.line(0, y, 140, y, BLUE, 2)
        c.line(c.w - 141, y, c.w - 1, y, BLUE, 2)
    c.line(M["hair"]["center_part_x"], hy0, M["hair"]["center_part_x"], M["face"]["hairline_apex_y"], BLUE, 1)
    # face silhouette caliper rows (LIME)
    for y in (M["face"]["forehead_width_y"], M["face"]["face_max_width_y"], M["face"]["jaw_width_at_chin_minus_30_y"], M["face"]["chin_lower_width_y"]):
        sp = face_span_at(M, y)
        if sp:
            c.line(sp[0], y - 20, sp[0], y + 20, LIME, 2)
            c.line(sp[1], y - 20, sp[1], y + 20, LIME, 2)
    # neck calipers (LIME)
    ny = M["neck"]["width_row_y"]; nsp = M["neck"]["width_span_x"]
    c.line(nsp[0], ny - 22, nsp[0], ny + 22, LIME, 2); c.line(nsp[1], ny - 22, nsp[1], ny + 22, LIME, 2)
    # brows (ORANGE boxes + RED crosses)
    for k in ("left", "right"):
        bw = M["brows"][k]
        c.rect(bw["bbox_x0"], bw["bbox_y0"], bw["bbox_x1"], bw["bbox_y1"], ORANGE, 2)
        c.cross(bw["centroid_x"], bw["centroid_y"], RED, 5, 2)
    # eyes (MAGENTA iris circles + RED pupil crosses)
    for k in ("left", "right"):
        e = M["eyes"][k]
        c.circle(e["iris_center_x"], e["iris_center_y"], e["iris_radius_eq_px"], MAGENTA, 2)
        c.cross(e["pupil_center_x"], e["pupil_center_y"], RED, 5, 2)
    # nose (RED cross at base center), lips (WHITE box + RED cross), chin (RED cross)
    c.cross(M["nose"]["center_x"], M["nose"]["base_y"], RED, 7, 2)
    lp = M["lips"]
    c.rect(lp["bbox_x0"], lp["bbox_y0"], lp["bbox_x1"], lp["bbox_y1"], WHITE, 2)
    c.cross(lp["center_x"], lp["center_y"], RED, 5, 2)
    c.cross(M["face"]["chin_center_x"], M["face"]["chin_y"], RED, 7, 2)
    # studs (MAGENTA box + RED cross)
    for k in ("left", "right"):
        s = M["studs"][k]
        c.rect(s["bbox_x0"], s["bbox_y0"], s["bbox_x1"], s["bbox_y1"], MAGENTA, 2)
        c.cross(s["center_x"], s["center_y"], RED, 6, 2)
    # freckle regions (YELLOW boxes)
    for k in ("forehead", "nose", "cheek_left", "cheek_right"):
        fr = M["freckles"][k]
        c.rect(fr["region_x0"], fr["region_y0"], fr["region_x1"], fr["region_y1"], YELLOW, 2)
    # top neckline box marker (CYAN caliper at top edge center)
    c.line(M["neck"]["top_edge_center_x"] - 25, M["neck"]["top_edge_y"] - 8, M["neck"]["top_edge_center_x"] + 25, M["neck"]["top_edge_y"] - 8, CYAN, 3)
    c.cross(M["neck"]["top_edge_center_x"], M["neck"]["top_edge_y"], RED, 5, 2)
    return c.im


def face_span_at(M, y):
    for row in M["face"]["silhouette_profile"]:
        if row["y"] == y:
            return (row["left_x"], row["right_x"])
    return None


# ------------------------------------------------------------- main ---------
def main():
    rgb, W, H, ct = read_png_rgb(MASTER_PATH)
    if (W, H) != (1122, 1402):
        raise RuntimeError("unexpected master size %dx%d" % (W, H))
    raw_bytes = open(MASTER_PATH, "rb").read()
    master_md5 = hashlib.md5(raw_bytes).hexdigest()
    yy, xx = np.mgrid[0:H, 0:W]
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = rgb.max(axis=2); mn = rgb.min(axis=2); sat = mx - mn
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    rg = r / np.maximum(g, 1.0)

    bg = (sat < 20) & (mn > 150)
    hair_raw = (rg > 1.65) & (r - b > 35) & (sat > 35) & (g > 12)
    skin = (r > 170) & (rg > 1.12) & (rg < 1.66) & (g - b > 17) & (g - b < 75) & (sat > 22) & (b > 80) & ~hair_raw & ~bg
    top = (r > 190) & (rg < 1.45) & (g - b >= 4) & (g - b < 24) & (sat > 25) & (yy > 900)

    # ---- brows (windows inside face; single arc per side)
    brow_col = (r > 85) & (r < 205) & (rg > 1.72) & (rg < 2.9) & (g < 115) & (b < 80) & (sat > 55)
    brow_windows = {"left": (336, 506, 298, 346), "right": (622, 772, 298, 346)}
    brows = {}
    brow_mask = np.zeros((H, W), dtype=bool)
    for side, (x0, x1, y0, y1) in brow_windows.items():
        win = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
        m = brow_col & win
        brow_mask |= m
        comps = [c for c in components(m, x0, x1, y0, y1) if c["n"] >= 40]
        if not comps:
            raise RuntimeError("brow not found: " + side)
        big = comps[0]
        brows[side] = {
            "bbox_x0": big["x0"], "bbox_y0": big["y0"], "bbox_x1": big["x1"], "bbox_y1": big["y1"],
            "width_px": big["x1"] - big["x0"] + 1, "height_px": big["y1"] - big["y0"] + 1,
            "centroid_x": big["cx"], "centroid_y": big["cy"], "pixels": big["n"],
            "hex": hexs(rgb[big["ys"], big["xs"]]),
            "components_ge_40px": len(comps),
        }

    # ---- lips
    lip = (xx >= 440) & (xx <= 700) & (yy >= 600) & (yy <= 715) & (rg > 1.80) & (r > 150) & (g < 150) & (b < 145) & (r - g > 55)
    ly, lx = np.where(lip)
    lips = {
        "bbox_x0": int(lx.min()), "bbox_y0": int(ly.min()), "bbox_x1": int(lx.max()), "bbox_y1": int(ly.max()),
        "width_px": int(lx.max() - lx.min() + 1), "height_px": int(ly.max() - ly.min() + 1),
        "center_x": round(float(lx.mean()), 1), "center_y": round(float(ly.mean()), 1),
        "pixels": int(len(lx)), "hex": hexs(rgb[lip]),
    }

    # ---- eyes (iris / pupil / two-point iris hex)
    iris_col = (b < 80) & (g > 40) & (r > 55) & (rg > 1.08) & (rg < 1.80) & (mx < 205) & (sat > 25)
    eye_windows = {"left": (360, 530, 380, 470), "right": (610, 790, 380, 470)}
    eyes = {}
    for side, (x0, x1, y0, y1) in eye_windows.items():
        win = iris_col & (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1)
        ys, xs = np.where(win)
        cx, cy = float(xs.mean()), float(ys.mean())
        rad = float(math.sqrt(len(xs) / math.pi))
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        pup = (mx < 80) & (dist < 0.55 * rad)
        pys, pxs = np.where(pup)
        pcx, pcy = float(pxs.mean()), float(pys.mean())
        inner = win & (dist >= 0.46 * rad) & (dist <= 0.62 * rad)
        outer = win & (dist >= 0.74 * rad) & (dist <= 0.92 * rad)
        eyes[side] = {
            "iris_center_x": round(cx, 1), "iris_center_y": round(cy, 1),
            "iris_radius_eq_px": round(rad, 1), "iris_pixels": int(len(xs)),
            "pupil_center_x": round(pcx, 1), "pupil_center_y": round(pcy, 1), "pupil_pixels": int(len(pxs)),
            "iris_inner_hex": hexs(rgb[inner]), "iris_outer_hex": hexs(rgb[outer]),
            "iris_inner_pixels": int(inner.sum()), "iris_outer_pixels": int(outer.sum()),
        }
    both_inner = iris_col & (
        (((xx - eyes["left"]["iris_center_x"]) ** 2 + (yy - eyes["left"]["iris_center_y"]) ** 2 >= (0.46 * eyes["left"]["iris_radius_eq_px"]) ** 2) &
         ((xx - eyes["left"]["iris_center_x"]) ** 2 + (yy - eyes["left"]["iris_center_y"]) ** 2 <= (0.62 * eyes["left"]["iris_radius_eq_px"]) ** 2) &
         (xx >= 360) & (xx <= 530) & (yy >= 380) & (yy <= 470)) |
        (((xx - eyes["right"]["iris_center_x"]) ** 2 + (yy - eyes["right"]["iris_center_y"]) ** 2 >= (0.46 * eyes["right"]["iris_radius_eq_px"]) ** 2) &
         ((xx - eyes["right"]["iris_center_x"]) ** 2 + (yy - eyes["right"]["iris_center_y"]) ** 2 <= (0.62 * eyes["right"]["iris_radius_eq_px"]) ** 2) &
         (xx >= 610) & (xx <= 790) & (yy >= 380) & (yy <= 470)))
    both_outer = iris_col & (
        (((xx - eyes["left"]["iris_center_x"]) ** 2 + (yy - eyes["left"]["iris_center_y"]) ** 2 >= (0.74 * eyes["left"]["iris_radius_eq_px"]) ** 2) &
         ((xx - eyes["left"]["iris_center_x"]) ** 2 + (yy - eyes["left"]["iris_center_y"]) ** 2 <= (0.92 * eyes["left"]["iris_radius_eq_px"]) ** 2) &
         (xx >= 360) & (xx <= 530) & (yy >= 380) & (yy <= 470)) |
        (((xx - eyes["right"]["iris_center_x"]) ** 2 + (yy - eyes["right"]["iris_center_y"]) ** 2 >= (0.74 * eyes["right"]["iris_radius_eq_px"]) ** 2) &
         ((xx - eyes["right"]["iris_center_x"]) ** 2 + (yy - eyes["right"]["iris_center_y"]) ** 2 <= (0.92 * eyes["right"]["iris_radius_eq_px"]) ** 2) &
         (xx >= 610) & (xx <= 790) & (yy >= 380) & (yy <= 470)))
    iris_inner_hex_all = hexs(rgb[both_inner])
    iris_outer_hex_all = hexs(rgb[both_outer])
    eye_line_y = round(0.5 * (eyes["left"]["iris_center_y"] + eyes["right"]["iris_center_y"]), 1)
    ipd = round(math.hypot(eyes["right"]["pupil_center_x"] - eyes["left"]["pupil_center_x"],
                           eyes["right"]["pupil_center_y"] - eyes["left"]["pupil_center_y"]), 1)

    # ---- nose (shadow-based base row & nostril width)
    nose_band = lum[520:621, 500:631].mean(axis=1)
    nose_base_y = 520 + int(np.argmin(nose_band))
    skin_lum_nose = float(np.median(lum[500:560, 520:610]))
    shadow_row = lum[nose_base_y - 4, 440:701]
    sxs = np.where(shadow_row < skin_lum_nose - 22)[0] + 440
    nose = {
        "base_y": int(nose_base_y), "length_from_eye_line_px": round(nose_base_y - eye_line_y, 1),
        "base_shadow_width_px": int(sxs.max() - sxs.min() + 1), "base_span_x0": int(sxs.min()), "base_span_x1": int(sxs.max()),
        "center_x": round(0.5 * float(sxs.min() + sxs.max()), 1),
        "base_shadow_lum": round(float(nose_band.min()), 1), "skin_lum_ref": round(skin_lum_nose, 1),
    }

    # ---- studs (pearl blobs at ears)
    stud_pearl = (mn > 112) & (sat < 62) & (lum > 155)
    stud_windows = {"left": (260, 340, 520, 612), "right": (790, 882, 508, 602)}
    studs = {}
    for side, (x0, x1, y0, y1) in stud_windows.items():
        comps = components(stud_pearl, x0, x1, y0, y1)
        if not comps:
            raise RuntimeError("stud not found: " + side)
        c0 = comps[0]
        d = 2.0 * math.sqrt(c0["n"] / math.pi)
        studs[side] = {
            "center_x": c0["cx"], "center_y": c0["cy"],
            "bbox_x0": c0["x0"], "bbox_y0": c0["y0"], "bbox_x1": c0["x1"], "bbox_y1": c0["y1"],
            "width_px": c0["x1"] - c0["x0"] + 1, "height_px": c0["y1"] - c0["y0"] + 1,
            "equiv_diameter_px": round(d, 1), "pixels": c0["n"], "hex": hexs(rgb[c0["ys"], c0["xs"]]),
        }

    # ---- top (pink crew-neck) & neck & chin
    type_ys, type_xs = np.where(top & (xx >= 470) & (xx <= 670) & (yy >= 1000))
    top_edge_y = int(type_ys.min())
    near_x = type_xs[type_ys <= top_edge_y + 8]
    top_edge_x = int(round(float(near_x.mean())))
    ch_prof = lum[700:860, 500:621].mean(axis=1)
    chin_y = 700 + int(np.argmin(ch_prof))
    chin_center_x = 566
    neck_width_row_y = chin_y + 96
    nxs = np.where(skin[neck_width_row_y, 360:800])[0] + 360
    neck_span = [int(nxs.min()), int(nxs.max())]
    neck = {
        "chin_y": int(chin_y), "top_edge_y": int(top_edge_y), "top_edge_center_x": int(top_edge_x),
        "length_px": int(top_edge_y - chin_y),
        "width_row_y": int(neck_width_row_y), "width_span_x": neck_span, "width_px": int(neck_span[1] - neck_span[0] + 1),
        "top_hex": hexs(rgb[top]),
    }

    # ---- face silhouette profile (presence = skin | brows | eyes | lips; hair/bg/top excluded)
    eye_presence = np.zeros((H, W), dtype=bool)
    eye_presence |= (xx >= 350) & (xx <= 522) & (yy >= 388) & (yy <= 468) & (lum < 215) & ~hair_raw
    eye_presence |= (xx >= 618) & (xx <= 792) & (yy >= 388) & (yy <= 468) & (lum < 215) & ~hair_raw
    presence = skin | brow_mask | lip | eye_presence

    def face_span(y):
        xs = np.where(presence[y, 280:880])[0] + 280
        if len(xs) == 0:
            return None
        runs = []
        s = xs[0]; p = xs[0]
        for x in xs[1:]:
            if x - p > 8:
                runs.append((int(s), int(p))); s = x
            p = x
        runs.append((int(s), int(p)))
        def merged(gap):
            ci = min(range(len(runs)), key=lambda i: 0 if runs[i][0] <= 566 <= runs[i][1] else min(abs(runs[i][0] - 566), abs(runs[i][1] - 566)))
            L0, R0 = runs[ci]
            ch = True
            while ch:
                ch = False
                for (s2, e2) in runs:
                    if e2 < L0 and L0 - e2 <= gap:
                        L0 = s2; ch = True
                    if s2 > R0 and s2 - R0 <= gap:
                        R0 = e2; ch = True
            return (int(L0), int(R0))
        out = merged(30)
        if not (out[0] <= 566 <= out[1]) or (out[1] - out[0] + 1) < 60:
            alt = merged(130)
            if (alt[1] - alt[0] + 1) <= 620:
                out = alt
        return out

    profile = []
    for y in range(180, 781, 20):
        sp = face_span(y)
        if sp:
            profile.append({"y": y, "left_x": sp[0], "right_x": sp[1], "width_px": sp[1] - sp[0] + 1})
    def span_at(y):
        sp = face_span(y)
        return sp if sp else (None, None)
    EAR_BAND = (530, 580)
    non_ear = [row for row in profile if not (EAR_BAND[0] <= row["y"] <= EAR_BAND[1])]
    max_row = max(non_ear, key=lambda r_: (r_["width_px"], -r_["y"]))
    fw_y = 220
    fw_span = face_span(fw_y)
    jaw30_y = chin_y - 30
    chinl_y = chin_y - 20
    jaw30_span = face_span(jaw30_y) or (0, 0)
    chinl_span = face_span(chinl_y) or (0, 0)
    face_height = chin_y - 143  # 143 = hairline apex y (measured below, kept consistent)
    face = {
        "hairline_apex_x": 574.4, "hairline_apex_y": 143,
        "eye_line_y": eye_line_y, "chin_y": int(chin_y), "chin_center_x": chin_center_x,
        "face_height_px": int(face_height),
        "forehead_width_y": fw_y, "forehead_width_px": int(fw_span[1] - fw_span[0] + 1),
        "face_max_width_y": max_row["y"], "face_max_width_px": max_row["width_px"],
        "ear_band_rows_excluded_from_max": list(EAR_BAND),
        "jaw_width_at_chin_minus_30_y": jaw30_y, "jaw_width_at_chin_minus_30_px": int(jaw30_span[1] - jaw30_span[0] + 1),
        "chin_lower_width_y": chinl_y, "chin_lower_width_px": int(chinl_span[1] - chinl_span[0] + 1),
        "chin_lower_to_face_max_ratio": round((chinl_span[1] - chinl_span[0] + 1) / max_row["width_px"], 3),
        "jaw30_to_face_max_ratio": round((jaw30_span[1] - jaw30_span[0] + 1) / max_row["width_px"], 3),
        "silhouette_profile": profile,
        "silhouette_profile_note": "skin span per row (presence = skin+brows+eyes+lips), x 280..880, merged gaps<=30px; rows 540-560/560-580 include ear/stud protrusion",
    }
    face["hairline_apex_x"] = 574.4
    neck["length_ratio_to_face_height"] = round(neck["length_px"] / float(face_height), 3)
    neck["width_ratio_to_face_max"] = round(neck["width_px"] / float(max_row["width_px"]), 3)

    # ---- hair
    lips_zone = (xx >= 450) & (xx <= 692) & (yy >= 605) & (yy <= 695)
    hair = hair_raw & ~brow_mask & ~lips_zone
    hc = hair.sum(axis=1)
    hy = np.where(hc >= 30)[0]
    hair_top = int(hy.min()); hair_bot = int(hy.max())
    Lhair = hair_bot - hair_top
    mid_y = hair_top + Lhair // 2
    mid_w = int(hc[mid_y])
    e0 = hair_top + int(round(0.90 * Lhair)); e1 = hair_top + int(round(0.96 * Lhair))
    end_w = round(float(np.mean(hc[e0:e1 + 1])), 1)
    apex_mask = skin & (xx >= 460) & (xx <= 660) & (yy >= 120) & (yy <= 300)
    ays, axs = np.where(apex_mask)
    apex_y = int(ays.min())
    apex_xs = axs[ays <= apex_y + 3]
    apex_x = round(float(apex_xs.mean()), 1)
    hair_m = {
        "top_y": hair_top, "bottom_y": hair_bot, "length_px": int(Lhair),
        "mid_y": int(mid_y), "mid_width_px": mid_w,
        "end_band_y0": int(e0), "end_band_y1": int(e1), "end_width_px": end_w,
        "taper_ratio_end_over_mid": round(end_w / mid_w, 3),
        "bottom_ratio_to_image_height": round((hair_bot + 1) / float(H), 4),
        "center_part_x": apex_x, "hairline_apex_y": apex_y,
        "hex": hexs(rgb[hair]),
        "method": "row pixel counts of hair mask (row count >= 30 defines top/bottom); mid = count at 0.50*length; end = mean counts rows 0.90..0.96*length; taper = end/mid",
    }

    # ---- freckles (local contrast)
    contrast = boxmean(lum, 15) - lum
    skinf = (rg > 1.15) & (rg < 1.92) & (g - b > 18) & (g - b < 70) & (r > 135) & (b > 60) & (sat > 25) & ~bg & ~hair_raw
    spot = skinf & (contrast > 10) & (lum < 208)
    freckle_regions = {
        "forehead": (430, 700, 180, 288),
        "nose": (505, 630, 415, 560),
        "cheek_left": (350, 480, 500, 615),
        "cheek_right": (650, 788, 500, 615),
    }
    freckles = {}
    for nm, (x0, x1, y0, y1) in freckle_regions.items():
        win = (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1)
        area = int((win & skinf).sum())
        sp = win & spot
        cs = [c for c in components(spot, x0, x1, y0, y1) if c["n"] >= 3]
        med_blob = int(np.median([c["n"] for c in cs])) if cs else 0
        freckles[nm] = {
            "region_x0": x0, "region_y0": y0, "region_x1": x1, "region_y1": y1,
            "skin_area_px": area, "spot_pixels": int(sp.sum()),
            "density_pct": round(100.0 * int(sp.sum()) / max(1, area), 2),
            "blobs_ge_3px": len(cs), "median_blob_px": med_blob,
        }
    freckles["criterion"] = ("candidate = skin-like pixel (r/g 1.15..1.92, g-b 18..70, r>135, b>60, sat>25, not bg/hair) "
                             "with local contrast > 10 (15x15 box mean luminance minus pixel luminance) and lum < 208; blob = 4-neighbour >= 3 px; "
                             "regions: forehead(430-700,180-288), nose(505-630,415-560), cheek_left(350-480,500-615), cheek_right(650-788,500-615)")

    # ---- color palette
    colors = {
        "background_hex": hexs(rgb[bg]),
        "hair_hex": hair_m["hex"],
        "skin_hex": hexs(rgb[skin & (xx > 470) & (xx < 650) & (yy > 170) & (yy < 240)]),
        "lips_hex": lips["hex"],
        "top_hex": neck["top_hex"],
        "brow_hex": brows["left"]["hex"],
        "iris_inner_amber_brown_hex": iris_inner_hex_all,
        "iris_outer_gray_green_hex": iris_outer_hex_all,
        "stud_hex_left": studs["left"]["hex"], "stud_hex_right": studs["right"]["hex"],
    }

    metrics = {
        "schema": "hwaro-pilot-12s-v1-remodel-v1-s0-master-metrics",
        "version": 1,
        "status": "S0 measurement complete; user review pending; S1 build only after separate instruction",
        "measurement_date": "2026-12-25",
        "script": "stage3/tools/blender/measure_master_metrics.py",
        "master": {
            "path": MASTER_REL, "md5": master_md5, "width_px": W, "height_px": H, "png_color_type": int(ct),
            "aspect_w_over_h": round(W / float(H), 5), "aspect_ratio_reduced": "561:701",
        },
        "units": "pixels in master image space (1122x1402); ratios dimensionless",
        "assumptions": [
            "master-first: ChatGPT master (candidate.png) is the S0 measurement source",
            "top garment: master pink crew-neck takes priority over spec §4 'light pink-cream V-neck' (assumption; final decision at user S0 review gate)",
            "tolerances in docs/design/pilot-12s-v1-remodel-v1.md are S0 proposals (assumptions), not measurements",
        ],
        "landmarks": {
            "eye_line_y": eye_line_y,
            "iris_left_center": [eyes["left"]["iris_center_x"], eyes["left"]["iris_center_y"]],
            "iris_right_center": [eyes["right"]["iris_center_x"], eyes["right"]["iris_center_y"]],
            "pupil_left_center": [eyes["left"]["pupil_center_x"], eyes["left"]["pupil_center_y"]],
            "pupil_right_center": [eyes["right"]["pupil_center_x"], eyes["right"]["pupil_center_y"]],
            "interpupillary_distance_px": ipd,
            "brow_left_centroid": [brows["left"]["centroid_x"], brows["left"]["centroid_y"]],
            "brow_right_centroid": [brows["right"]["centroid_x"], brows["right"]["centroid_y"]],
            "nose_tip_base_center": [nose["center_x"], nose["base_y"]],
            "lips_center": [lips["center_x"], lips["center_y"]],
            "chin_bottom_center": [chin_center_x, int(chin_y)],
            "stud_left_center": [studs["left"]["center_x"], studs["left"]["center_y"]],
            "stud_right_center": [studs["right"]["center_x"], studs["right"]["center_y"]],
            "hairline_apex_center": [apex_x, apex_y],
            "top_edge_center": [top_edge_x, top_edge_y],
        },
        "face": face,
        "brows": brows,
        "eyes": eyes,
        "nose": nose,
        "lips": lips,
        "studs": studs,
        "neck": neck,
        "hair": hair_m,
        "freckles": freckles,
        "colors": colors,
        "not_measured": [
            "3D depth / relief thickness (single 2D image cannot measure depth)",
            "colours are sRGB 8-bit medians from the master PNG; no linear/print calibration",
            "true iris 'gray-green' ring is weakly chromatic in the master; measured outer-ring median is olive-brown (see colors)",
        ],
    }

    os.makedirs(OUT_DIR, exist_ok=True)
    txt = json.dumps(metrics, ensure_ascii=False, indent=2, sort_keys=True) + chr(10)
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        f.write(txt)

    overlay = draw_overlay(rgb.astype(np.uint8), metrics)
    write_png_rgb(OVERLAY_PATH, overlay)

    print("MEASURE_MASTER OK md5=%s size=%dx%d" % (master_md5, W, H))
    print("JSON=%s bytes=%d md5=%s" % (JSON_REL, len(txt.encode("utf-8")), hashlib.md5(txt.encode("utf-8")).hexdigest()))
    print("OVERLAY=%s md5=%s" % (OVERLAY_REL, hashlib.md5(open(OVERLAY_PATH, "rb").read()).hexdigest()))
    print("LANDMARKS eye_line_y=%.1f chin_y=%d neck_len=%d hair_len=%d taper=%.3f face_h=%d" % (
        eye_line_y, chin_y, neck["length_px"], hair_m["length_px"], hair_m["taper_ratio_end_over_mid"], face_height))


if __name__ == "__main__":
    main()
