# Teaser body B1 outfit + atlas builders (procedural, deterministic, own work; no external assets).
# hw frame: x right, y up (m), +z front. All outfit vertices are skinned to the 104-bone MPFB body rig.
# Used by build_teaser_body.py; pure stdlib + numpy (atlas array) inside Blender headless.
import math

TAU = 2.0 * math.pi


def clamp(x, lo, hi):
    return lo if x < lo else (hi if x > hi else x)


def ss(e0, e1, x):
    if e0 == e1:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def lin_to_srgb(c):
    c = clamp(c, 0.0, 1.0)
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1.0 / 2.4)) - 0.055


def enc_rgb(rgb):
    return tuple(lin_to_srgb(c) for c in rgb)


# Display-calibrated sRGB palette (plan teaser-body-b1-plan.md section 2, same names/values as Stage 12 leads).
PALETTE_DISPLAY = [
    ("coat_jh", (0.48, 0.53, 0.44)),
    ("coat_jh_dk", (0.34, 0.38, 0.31)),
    ("coat_jh_lining", (0.68, 0.58, 0.40)),
    ("shearling", (0.99, 0.91, 0.78)),
    ("shearling_dk", (0.89, 0.79, 0.65)),
    ("knit_cream", (1.0, 0.97, 0.89)),
    ("knit_cream_sh", (0.95, 0.90, 0.80)),
    ("scarf_navy", (0.32, 0.42, 0.62)),
    ("scarf_navy_dk", (0.23, 0.31, 0.48)),
    ("pants_jh", (0.34, 0.37, 0.46)),
    ("pants_jh_dk", (0.26, 0.28, 0.36)),
    ("glove_jh", (0.32, 0.34, 0.42)),
    ("glove_jh_dk", (0.24, 0.26, 0.33)),
    ("boot_jh", (0.46, 0.31, 0.20)),
    ("boot_jh_dk", (0.30, 0.20, 0.13)),
    ("sole", (0.14, 0.13, 0.12)),
    ("lace", (0.76, 0.65, 0.49)),
    ("zip", (0.86, 0.84, 0.78)),
    ("mint", (0.61, 0.87, 0.76)),
    ("mint_dk", (0.43, 0.69, 0.58)),
    ("mint_lt", (0.74, 0.94, 0.86)),
    ("pearl", (0.99, 0.975, 0.94)),
    ("leg_lena", (0.22, 0.19, 0.26)),
    ("leg_lena_dk", (0.16, 0.14, 0.19)),
    ("boot_lena", (0.52, 0.33, 0.20)),
    ("boot_lena_dk", (0.36, 0.22, 0.13)),
    ("fur", (0.95, 0.88, 0.75)),
    ("fur_dk", (0.84, 0.74, 0.60)),
    ("glove_lena", (0.97, 0.93, 0.84)),
    ("glove_lena_dk", (0.88, 0.82, 0.71)),
    ("silver", (0.788, 0.800, 0.831)),
    ("silver_dk", (0.620, 0.639, 0.675)),
]
PALETTE = {n: rgb for n, rgb in PALETTE_DISPLAY}
PAL_IDX = {n: i for i, (n, _) in enumerate(PALETTE_DISPLAY)}
ATLAS_CELLS = 16
ATLAS_CELL_PX = 32
ATLAS_SIZE = ATLAS_CELLS * ATLAS_CELL_PX
ATLAS_UNUSED_DISPLAY = 0.5


def build_atlas_rgba():
    """Returns (rgba float32 [512,512,4] in stored enc space, metadata)."""
    import numpy as np
    size = ATLAS_SIZE
    cpx = ATLAS_CELL_PX
    img = np.zeros((size, size, 4), np.float32)
    img[..., 3] = 1.0
    xs = np.arange(cpx, dtype=np.float32)[None, :]
    ys = np.arange(cpx, dtype=np.float32)[:, None]
    meta_cells = {}
    for ci, (name, rgb) in enumerate(PALETTE_DISPLAY):
        cx = ci % ATLAS_CELLS
        cy = ci // ATLAS_CELLS
        base = np.array(rgb, np.float32)
        delta = np.zeros((cpx, cpx), np.float32)
        if any(k in name for k in ("shearling", "fur")):
            clump = np.sin(xs * 1.15 + ci * 0.7) * np.sin(ys * 1.05 + ci * 1.3) * 0.5 + 0.5
            delta = (clump - 0.5) * 0.040
        elif any(k in name for k in ("knit", "glove", "scarf", "mint")):
            weave = (np.sin(xs * TAU * 4.0 / cpx) * 0.5 + 0.5) * (np.sin(ys * TAU * 4.0 / cpx) * 0.5 + 0.5)
            delta = (weave - 0.5) * 0.014
        elif any(k in name for k in ("boot", "sole", "lace", "zip", "silver", "pearl")):
            delta = (np.sin(xs * 1.7 + ys * 2.3 + ci) * 0.5) * 0.008
        else:
            # calm clay colour plane (leads/heads style): near-flat cell
            delta = np.sin((xs + ys) * TAU * 3.0 / cpx) * 0.006
        hsh = ((xs.astype(np.int64) * 73856093) ^ (ys.astype(np.int64) * 19349663) ^ (ci * 83492791)) & 0xffff
        noise = ((hsh % 65536).astype(np.float32) / 65535.0 - 0.5) * 0.024
        delta = delta + noise
        delta = delta - float(delta.mean())
        disp = np.clip(base[None, None, :] + delta[..., None], 0.0, 1.0)
        enc = np.where(disp <= 0.0031308, disp * 12.92, 1.055 * np.power(disp, 1.0 / 2.4) - 0.055)
        img[cy * cpx:(cy + 1) * cpx, cx * cpx:(cx + 1) * cpx, :3] = enc.astype(np.float32)
        meta_cells[name] = {"index": ci, "cell": [cx, cy], "display_rgb": [round(float(v), 4) for v in rgb],
                            "stored_rgb": [round(lin_to_srgb(v), 5) for v in rgb]}
    unused = np.array([lin_to_srgb(ATLAS_UNUSED_DISPLAY)] * 3, np.float32)
    for ci in range(len(PALETTE_DISPLAY), ATLAS_CELLS * ATLAS_CELLS):
        cx = ci % ATLAS_CELLS
        cy = ci // ATLAS_CELLS
        img[cy * cpx:(cy + 1) * cpx, cx * cpx:(cx + 1) * cpx, :3] = unused
    meta = {
        "size": size,
        "cells": ATLAS_CELLS,
        "cell_px": cpx,
        "encoding": "lin_to_srgb(display palette) stored in PNG (hwaro sRGB-texture->linear->RGBA8 convention)",
        "unused_cell_display": ATLAS_UNUSED_DISPLAY,
        "unused_cell_stored": round(lin_to_srgb(ATLAS_UNUSED_DISPLAY), 5),
        "used_cells": len(PALETTE_DISPLAY),
        "palette_order": [n for n, _ in PALETTE_DISPLAY],
        "cells_meta": meta_cells,
    }
    return img, meta


def cell_uv(name, lu=0.5, lv=0.5):
    ci = PAL_IDX[name]
    cx = ci % ATLAS_CELLS
    cy = ci // ATLAS_CELLS
    lu = clamp(lu, 0.0, 1.0)
    lv = clamp(lv, 0.0, 1.0)
    u = (cx + 0.5 + (lu - 0.5) * 0.24) / ATLAS_CELLS
    v = (cy + 0.5 + (lv - 0.5) * 0.24) / ATLAS_CELLS
    return (u, v)


# ---------------------------------------------------------------- vector / matrix helpers
def vadd(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def vsub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def vmul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def vdot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def vcross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def vlen(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def vnorm(a):
    l = vlen(a)
    if l < 1e-12:
        return (0.0, 0.0, 1.0)
    return (a[0] / l, a[1] / l, a[2] / l)


def vlerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def lobe(v, e):
    return math.copysign(abs(v) ** e, v) if v != 0.0 else 0.0


def mat_mul(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def mat_apply(m, p):
    return (m[0][0] * p[0] + m[0][1] * p[1] + m[0][2] * p[2],
            m[1][0] * p[0] + m[1][1] * p[1] + m[1][2] * p[2],
            m[2][0] * p[0] + m[2][1] * p[1] + m[2][2] * p[2])


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return ((1.0, 0.0, 0.0), (0.0, c, -s), (0.0, s, c))


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, 0.0, s), (0.0, 1.0, 0.0), (-s, 0.0, c))


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, -s, 0.0), (s, c, 0.0), (0.0, 0.0, 1.0))


def make_rot(rx=0.0, ry=0.0, rz=0.0):
    m = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    if rz != 0.0:
        m = mat_mul(rot_z(rz), m)
    if ry != 0.0:
        m = mat_mul(rot_y(ry), m)
    if rx != 0.0:
        m = mat_mul(rot_x(rx), m)
    return m


def ensure_outward(verts, faces, center):
    s = 0.0
    for f in faces:
        n = len(f)
        nx = ny = nz = 0.0
        cx = cy = cz = 0.0
        for k in range(n):
            a = verts[f[k]]
            b = verts[f[(k + 1) % n]]
            nx += (a[1] - b[1]) * (a[2] + b[2])
            ny += (a[2] - b[2]) * (a[0] + b[0])
            nz += (a[0] - b[0]) * (a[1] + b[1])
            cx += a[0]
            cy += a[1]
            cz += a[2]
        cx /= n
        cy /= n
        cz /= n
        c = center((cx, cy, cz)) if callable(center) else center
        s += nx * (cx - c[0]) + ny * (cy - c[1]) + nz * (cz - c[2])
    if s < 0.0:
        faces = [tuple(reversed(f)) for f in faces]
    return faces


def sample_catmull(ctrl, n):
    pts = [tuple(p) for p in ctrl]
    if len(pts) == 2:
        return [vlerp(pts[0], pts[1], i / (n - 1.0)) for i in range(n)]
    ext = [pts[0]] + pts + [pts[-1]]
    segs = len(pts) - 1
    out = []
    for k in range(n):
        u = (k / (n - 1.0)) * segs
        i = min(int(u), segs - 1)
        t = u - i
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        t2 = t * t
        t3 = t2 * t
        out.append(tuple(0.5 * ((2.0 * p1[c]) + (-p0[c] + p2[c]) * t
                                + (2.0 * p0[c] - 5.0 * p1[c] + 4.0 * p2[c] - p3[c]) * t2
                                + (-p0[c] + 3.0 * p1[c] - 3.0 * p2[c] + p3[c]) * t3) for c in range(3)))
    return out


# ---------------------------------------------------------------- geometry generators (hw frame)
def ellipsoid(c, r, su=12, sv=8, e=1.0, rot=None):
    rx, ry, rz = r
    rows = []
    for i in range(1, sv):
        lat = -math.pi / 2.0 + math.pi * i / sv
        cl = math.cos(lat)
        sl = math.sin(lat)
        row = []
        for j in range(su):
            lon = TAU * j / su
            x = rx * lobe(cl, e) * lobe(math.sin(lon), e)
            y = ry * lobe(sl, e)
            z = rz * lobe(cl, e) * lobe(math.cos(lon), e)
            row.append((x, y, z))
        rows.append(row)
    local = [(0.0, -ry, 0.0)]
    for row in rows:
        local.extend(row)
    north = len(local)
    local.append((0.0, ry, 0.0))
    faces = []
    r0 = 1
    for j in range(su):
        j1 = (j + 1) % su
        faces.append((0, r0 + j1, r0 + j))
    for i in range(len(rows) - 1):
        a = 1 + i * su
        b = 1 + (i + 1) * su
        for j in range(su):
            j1 = (j + 1) % su
            faces.append((a + j, a + j1, b + j1, b + j))
    last = 1 + (len(rows) - 1) * su
    for j in range(su):
        j1 = (j + 1) % su
        faces.append((north, last + j, last + j1))
    if rot is not None:
        local = [mat_apply(rot, p) for p in local]
    verts = [(c[0] + p[0], c[1] + p[1], c[2] + p[2]) for p in local]
    faces = ensure_outward(verts, faces, (c[0], c[1], c[2]))
    return verts, faces


def loft_path(points, rx, ry=None, seg=12, ref=(0.0, 0.0, 1.0), e=1.0, close_start=True, close_end=True):
    n = len(points)
    if ry is None:
        ry = rx
    if not isinstance(rx, (list, tuple)):
        rx = [rx] * n
    if not isinstance(ry, (list, tuple)):
        ry = [ry] * n
    pts = [tuple(p) for p in points]
    verts = []
    faces = []
    rings = []
    for i in range(n):
        if i == 0:
            T = vnorm(vsub(pts[1], pts[0]))
        elif i == n - 1:
            T = vnorm(vsub(pts[-1], pts[-2]))
        else:
            T = vnorm(vsub(pts[i + 1], pts[i - 1]))
        n1 = vcross(T, ref)
        if vlen(n1) < 1e-5:
            n1 = vcross(T, (0.0, 1.0, 0.0))
            if vlen(n1) < 1e-5:
                n1 = vcross(T, (1.0, 0.0, 0.0))
        n1 = vnorm(n1)
        n2 = vnorm(vcross(T, n1))
        ring = []
        for j in range(seg):
            a = TAU * j / seg
            cb = lobe(math.cos(a), e)
            sb = lobe(math.sin(a), e)
            ring.append((pts[i][0] + n1[0] * cb * rx[i] + n2[0] * sb * ry[i],
                         pts[i][1] + n1[1] * cb * rx[i] + n2[1] * sb * ry[i],
                         pts[i][2] + n1[2] * cb * rx[i] + n2[2] * sb * ry[i]))
        rings.append(ring)
    base = len(verts)
    for ring in rings:
        verts.extend(ring)
    for i in range(n - 1):
        a = base + i * seg
        b = base + (i + 1) * seg
        for j in range(seg):
            j1 = (j + 1) % seg
            faces.append((a + j, a + j1, b + j1, b + j))
    if close_start:
        c0 = len(verts)
        verts.append(pts[0])
        for j in range(seg):
            j1 = (j + 1) % seg
            faces.append((c0, base + j1, base + j))
    if close_end:
        c1 = len(verts)
        verts.append(pts[-1])
        last = base + (n - 1) * seg
        for j in range(seg):
            j1 = (j + 1) % seg
            faces.append((c1, last + j, last + j1))
    cen = pts[len(pts) // 2]
    faces = ensure_outward(verts, faces, cen)
    return verts, faces


def tube_curve(ctrl, r0, r1, seg=6, n=8, ref=(0.0, 0.0, 1.0)):
    pts = sample_catmull(ctrl, n)
    radii = [r0 + (r1 - r0) * (i / max(1.0, n - 1.0)) for i in range(n)]
    return loft_path(pts, radii, radii, seg=seg, ref=ref)


def ellipse_band(center, u, v, rx, ry, radial_t, half_h, seg_ring=32, seg_sec=8,
                 ribs=0, rib_amp=0.0, e_sec=1.0, tilt=0.0, skip_arc=None):
    axis = vnorm(vcross(u, v))
    rings = []
    closed = skip_arc is None
    if closed:
        angles = [TAU * i / seg_ring for i in range(seg_ring)]
    else:
        a0, a1, nseg = skip_arc
        angles = [a0 + (a1 - a0) * i / (nseg - 1.0) for i in range(nseg)]
    for a in angles:
        sa = math.sin(a)
        ca = math.cos(a)
        base_p = (center[0] + u[0] * rx * sa + v[0] * ry * ca,
                  center[1] + u[1] * rx * sa + v[1] * ry * ca,
                  center[2] + u[2] * rx * sa + v[2] * ry * ca)
        n1 = vnorm((u[0] * sa / max(rx, 1e-4) + v[0] * ca / max(ry, 1e-4),
                    u[1] * sa / max(rx, 1e-4) + v[1] * ca / max(ry, 1e-4),
                    u[2] * sa / max(rx, 1e-4) + v[2] * ca / max(ry, 1e-4)))
        rib = rib_amp * math.cos(ribs * a) if ribs > 0 else 0.0
        ring = []
        for j in range(seg_sec):
            b = TAU * j / seg_sec
            cb = lobe(math.cos(b), e_sec)
            sb = lobe(math.sin(b), e_sec)
            rr = radial_t * cb + rib
            hh = half_h * sb + tilt * sa
            ring.append((base_p[0] + n1[0] * rr + axis[0] * hh,
                         base_p[1] + n1[1] * rr + axis[1] * hh,
                         base_p[2] + n1[2] * rr + axis[2] * hh))
        rings.append(ring)
    verts = []
    faces = []
    base = 0
    for ring in rings:
        verts.extend(ring)
    nr = len(rings)
    if closed:
        for i in range(nr):
            i1 = (i + 1) % nr
            a = base + i * seg_sec
            b = base + i1 * seg_sec
            for j in range(seg_sec):
                j1 = (j + 1) % seg_sec
                faces.append((a + j, a + j1, b + j1, b + j))
    else:
        for i in range(nr - 1):
            a = base + i * seg_sec
            b = base + (i + 1) * seg_sec
            for j in range(seg_sec):
                j1 = (j + 1) % seg_sec
                faces.append((a + j, a + j1, b + j1, b + j))
        c0 = len(verts)
        verts.append(tuple(sum(verts[base + j][k] for j in range(seg_sec)) / seg_sec for k in range(3)))
        for j in range(seg_sec):
            j1 = (j + 1) % seg_sec
            faces.append((c0, base + j1, base + j))
        lastb = base + (nr - 1) * seg_sec
        c1 = len(verts)
        verts.append(tuple(sum(verts[lastb + j][k] for j in range(seg_sec)) / seg_sec for k in range(3)))
        for j in range(seg_sec):
            j1 = (j + 1) % seg_sec
            faces.append((c1, lastb + j, lastb + j1))
    faces = ensure_outward(verts, faces, center)
    return verts, faces


def slab_loft(slices, bevel_frac=0.28):
    rings = []
    for (z, xc, hw, y0, y1) in slices:
        h = max(y1 - y0, 1e-4)
        b = min(hw, h) * bevel_frac
        ring = [
            (xc - hw, y0 + b, z), (xc - hw + b, y0, z), (xc + hw - b, y0, z), (xc + hw, y0 + b, z),
            (xc + hw, y1 - b, z), (xc + hw - b, y1, z), (xc - hw + b, y1, z), (xc - hw, y1 - b, z),
        ]
        rings.append(ring)
    verts = []
    faces = []
    for ring in rings:
        verts.extend(ring)
    ns = 8
    for i in range(len(rings) - 1):
        a = i * ns
        b = (i + 1) * ns
        for j in range(ns):
            j1 = (j + 1) % ns
            faces.append((a + j, a + j1, b + j1, b + j))
    c0 = len(verts)
    verts.append((sum(p[0] for p in rings[0]) / ns, sum(p[1] for p in rings[0]) / ns, rings[0][0][2]))
    for j in range(ns):
        j1 = (j + 1) % ns
        faces.append((c0, j1, j))
    lb = (len(rings) - 1) * ns
    c1 = len(verts)
    verts.append((sum(p[0] for p in rings[-1]) / ns, sum(p[1] for p in rings[-1]) / ns, rings[-1][0][2]))
    for j in range(ns):
        j1 = (j + 1) % ns
        faces.append((c1, lb + j, lb + j1))
    cen = (sum(p[0] for p in verts) / len(verts), sum(p[1] for p in verts) / len(verts), sum(p[2] for p in verts) / len(verts))
    faces = ensure_outward(verts, faces, cen)
    return verts, faces


def loft_rings(rings, cap_start=False, cap_end=False):
    verts = []
    faces = []
    for ring in rings:
        verts.extend(ring)
    seg = len(rings[0])
    for i in range(len(rings) - 1):
        a = i * seg
        b = (i + 1) * seg
        for j in range(seg):
            j1 = (j + 1) % seg
            faces.append((a + j, a + j1, b + j1, b + j))
    if cap_start:
        c0 = len(verts)
        verts.append(tuple(sum(p[k] for p in rings[0]) / seg for k in range(3)))
        for j in range(seg):
            j1 = (j + 1) % seg
            faces.append((c0, j1, j))
    if cap_end:
        c1 = len(verts)
        verts.append(tuple(sum(p[k] for p in rings[-1]) / seg for k in range(3)))
        lb = (len(rings) - 1) * seg
        for j in range(seg):
            j1 = (j + 1) % seg
            faces.append((c1, lb + j, lb + j1))
    return verts, faces


# ---------------------------------------------------------------- weights
def norm_weights(d):
    items = [(b, float(w)) for b, w in d.items() if w > 1e-6]
    if not items:
        raise RuntimeError("empty weight dict")
    items.sort(key=lambda t: (-t[1], t[0]))
    items = items[:4]
    s = sum(w for _, w in items)
    out = {}
    for b, w in items:
        out[b] = w / s
    return out


def chain_w_t(t, bounds, bones, bw):
    out = {}
    n = len(bones)
    for i in range(n):
        lo = None if i == 0 else bounds[i - 1]
        hi = None if i == n - 1 else bounds[i]
        a = 1.0 if lo is None else clamp((t - (lo - bw * 0.5)) / bw, 0.0, 1.0)
        b = 1.0 if hi is None else clamp(((hi + bw * 0.5) - t) / bw, 0.0, 1.0)
        w = min(a, b)
        if w > 1e-5:
            out[bones[i]] = out.get(bones[i], 0.0) + w
    return norm_weights(out)


def _project_polyline(p, pts):
    best_d2 = 1e18
    best_acc = 0.0
    acc = 0.0
    for i in range(len(pts) - 1):
        a = pts[i]
        b = pts[i + 1]
        ab = vsub(b, a)
        l2 = vdot(ab, ab)
        l = math.sqrt(l2)
        if l < 1e-9:
            continue
        t = clamp(vdot(vsub(p, a), ab) / l2, 0.0, 1.0)
        q = vadd(a, vmul(ab, t))
        d2 = vdot(vsub(p, q), vsub(p, q))
        if d2 < best_d2:
            best_d2 = d2
            best_acc = acc + t * l
        acc += l
    return best_acc, best_d2


class WeightBook:
    def __init__(self, ctx):
        self.ctx = ctx
        rig = ctx["rig"]
        self.rig = rig
        self.shoulder_y = rig["upperarm01.L"]["head"][1]
        self.hip_y = rig["upperleg01.L"]["head"][1]
        self.neck01_y = rig["neck01"]["head"][1]
        self.neck02_y = rig["neck02"]["head"][1]
        self.neck03_y = rig["neck03"]["head"][1]
        self.spine_bones = ["spine05", "spine04", "spine03", "spine02", "spine01"]
        self.spine_bounds = [rig["spine04"]["head"][1], rig["spine03"]["head"][1],
                             rig["spine02"]["head"][1], rig["spine01"]["head"][1]]
        arm_pts = [rig["upperarm01.L"]["head"], rig["upperarm01.L"]["tail"], rig["upperarm02.L"]["tail"],
                   rig["lowerarm01.L"]["tail"], rig["lowerarm02.L"]["tail"], rig["wrist.L"]["tail"]]
        self.arm_pts = {"L": arm_pts, "R": [(-p[0], p[1], p[2]) for p in arm_pts]}
        self.arm_bones = ["upperarm01", "upperarm02", "lowerarm01", "lowerarm02", "wrist"]
        self.arm_cum = self._cumlen(arm_pts)
        leg_pts_l = [rig["upperleg01.L"]["head"], rig["upperleg01.L"]["tail"], rig["upperleg02.L"]["tail"],
                     rig["lowerleg01.L"]["tail"], rig["lowerleg02.L"]["tail"], rig["foot.L"]["tail"]]
        leg_pts_r = [(-p[0], p[1], p[2]) for p in leg_pts_l]
        self.leg_pts = {"L": leg_pts_l, "R": leg_pts_r}
        self.leg_bones = ["upperleg01", "upperleg02", "lowerleg01", "lowerleg02", "foot"]
        self.leg_cum = self._cumlen(leg_pts_l)

    @staticmethod
    def _cumlen(pts):
        acc = 0.0
        out = []
        for i in range(len(pts) - 1):
            acc += vlen(vsub(pts[i + 1], pts[i]))
            out.append(acc)
        return out

    def w_torso(self, p):
        x, y = p[0], p[1]
        w = chain_w_t(y, self.spine_bounds, self.spine_bones, 0.06)
        if y < self.hip_y + 0.05 and abs(x) > 0.03:
            f = 0.55 * ss(self.hip_y + 0.05, self.hip_y - 0.09, y) * ss(0.03, 0.14, abs(x))
            if f > 1e-4:
                side = "L" if x >= 0 else "R"
                w = {b: v * (1.0 - f) for b, v in w.items()}
                w["pelvis." + side] = w.get("pelvis." + side, 0.0) + f
        if y > self.shoulder_y - 0.13 and abs(x) > 0.055:
            f = 0.55 * ss(self.shoulder_y - 0.13, self.shoulder_y - 0.015, y) * ss(0.055, 0.17, abs(x))
            if y > self.shoulder_y + 0.04:
                f *= ss(self.shoulder_y + 0.10, self.shoulder_y + 0.02, y)
            if f > 1e-4:
                side = "L" if x >= 0 else "R"
                w = {b: v * (1.0 - f) for b, v in w.items()}
                w["clavicle." + side] = w.get("clavicle." + side, 0.0) + f * 0.7
                w["shoulder01." + side] = w.get("shoulder01." + side, 0.0) + f * 0.3
        return norm_weights(w)

    def w_neck(self, p):
        y = p[1]
        bones = ["spine01", "neck01", "neck02", "neck03"]
        bounds = [self.neck01_y - 0.035, self.neck02_y, self.neck03_y]
        return chain_w_t(y, bounds, bones, 0.095)

    def w_arm(self, p, side):
        s, _ = _project_polyline(p, self.arm_pts[side])
        bones = [b + "." + side for b in self.arm_bones]
        return chain_w_t(s, self.arm_cum, bones, 0.055)

    def w_leg(self, p, side):
        s, _ = _project_polyline(p, self.leg_pts[side])
        bones = [b + "." + side for b in self.leg_bones]
        return chain_w_t(s, self.leg_cum, bones, 0.070)

    def w_foot(self, p, side):
        return {"foot." + side: 1.0}


# ---------------------------------------------------------------- outfit container
class Outfit:
    def __init__(self):
        self.verts = []
        self.uvs = []
        self.weights = []
        self.faces = []
        self.parts = {}
        self.part_order = []

    def add(self, part, color, verts, faces, wfn, weight_method):
        if not faces or not verts:
            return
        if color not in PAL_IDX:
            raise RuntimeError("unknown palette color " + str(color))
        if part not in self.parts:
            self.part_order.append(part)
            self.parts[part] = {"name": part, "colors": [], "weight_method": weight_method,
                                "vert_ranges": [], "face_ranges": [], "chunks": 0}
        info = self.parts[part]
        if color not in info["colors"]:
            info["colors"].append(color)
        base = len(self.verts)
        cidx = PAL_IDX[color]
        list_w = isinstance(wfn, (list, tuple))
        for i, v in enumerate(verts):
            if callable(wfn):
                w = wfn(v)
            elif list_w:
                w = wfn[i]
            else:
                w = wfn
            w = norm_weights(w)
            self.verts.append((float(v[0]), float(v[1]), float(v[2])))
            self.weights.append(w)
            h1 = (i * 374761393 + base * 668265263 + cidx * 2246822519) & 0xffffffff
            h2 = (((i + 7) * 668265263) ^ (base * 1274126177) ^ (cidx * 374761393)) & 0xffffffff
            lu = clamp(0.5 + ((h1 & 0xffff) / 65535.0 - 0.5) * 0.22, 0.38, 0.62)
            lv = clamp(0.5 + ((h2 & 0xffff) / 65535.0 - 0.5) * 0.22, 0.38, 0.62)
            self.uvs.append(cell_uv(color, lu, lv))
        fstart = len(self.faces)
        for f in faces:
            self.faces.append(tuple(base + int(k) for k in f))
        info["vert_ranges"].append([base, len(self.verts)])
        info["face_ranges"].append([fstart, len(self.faces)])
        info["chunks"] += 1

    def add_rigid(self, part, color, verts, faces, wdict, weight_method):
        self.add(part, color, verts, faces, norm_weights(wdict), weight_method)


# ---------------------------------------------------------------- Catmull-Clark subdiv (positions + weights)
def _wcomb(pairs):
    out = {}
    for d, coef in pairs:
        for b, w in d.items():
            out[b] = out.get(b, 0.0) + w * coef
    return out


def cc_subdivide(verts, weights, faces):
    n = len(verts)
    fpts = []
    fw = []
    for f in faces:
        L = len(f)
        px = sum(verts[i][0] for i in f) / L
        py = sum(verts[i][1] for i in f) / L
        pz = sum(verts[i][2] for i in f) / L
        fpts.append((px, py, pz))
        wsum = {}
        for i in f:
            for b, w in weights[i].items():
                wsum[b] = wsum.get(b, 0.0) + w / L
        fw.append(norm_weights(wsum))
    edges = {}
    for fi, f in enumerate(faces):
        L = len(f)
        for k in range(L):
            a = f[k]
            b = f[(k + 1) % L]
            key = (a, b) if a < b else (b, a)
            edges.setdefault(key, []).append(fi)
    bneigh = {}
    for (a, b), fs in edges.items():
        if len(fs) == 1:
            bneigh.setdefault(a, []).append(b)
            bneigh.setdefault(b, []).append(a)
    vert_faces = {}
    for fi, f in enumerate(faces):
        for i in f:
            vert_faces.setdefault(i, []).append(fi)
    new_verts = [None] * n
    new_w = [None] * n
    for vi in range(n):
        if vi in bneigh:
            ns = bneigh[vi]
            if len(ns) == 2:
                p = (0.75 * verts[vi][0] + 0.125 * (verts[ns[0]][0] + verts[ns[1]][0]),
                     0.75 * verts[vi][1] + 0.125 * (verts[ns[0]][1] + verts[ns[1]][1]),
                     0.75 * verts[vi][2] + 0.125 * (verts[ns[0]][2] + verts[ns[1]][2]))
                w = norm_weights(_wcomb([(weights[vi], 0.75), (weights[ns[0]], 0.125), (weights[ns[1]], 0.125)]))
                new_verts[vi] = p
                new_w[vi] = w
            else:
                new_verts[vi] = verts[vi]
                new_w[vi] = weights[vi]
            continue
        adjf = vert_faces.get(vi, [])
        if not adjf:
            new_verts[vi] = verts[vi]
            new_w[vi] = weights[vi]
            continue
        nf = len(adjf)
        F = (sum(fpts[fi][0] for fi in adjf) / nf, sum(fpts[fi][1] for fi in adjf) / nf, sum(fpts[fi][2] for fi in adjf) / nf)
        wF = {}
        for fi in adjf:
            for b, w in fw[fi].items():
                wF[b] = wF.get(b, 0.0) + w / nf
        nbrs = set()
        for fi in adjf:
            for i in faces[fi]:
                if i != vi:
                    nbrs.add(i)
        nn = len(nbrs) if nbrs else 1
        R = (sum(0.5 * (verts[vi][0] + verts[u][0]) for u in nbrs) / nn,
             sum(0.5 * (verts[vi][1] + verts[u][1]) for u in nbrs) / nn,
             sum(0.5 * (verts[vi][2] + verts[u][2]) for u in nbrs) / nn)
        wR = {}
        for u in nbrs:
            for b, w in _wcomb([(weights[vi], 0.5), (weights[u], 0.5)]).items():
                wR[b] = wR.get(b, 0.0) + w / nn
        P = verts[vi]
        new_verts[vi] = ((F[0] + 2.0 * R[0] + (nf - 3.0) * P[0]) / nf,
                         (F[1] + 2.0 * R[1] + (nf - 3.0) * P[1]) / nf,
                         (F[2] + 2.0 * R[2] + (nf - 3.0) * P[2]) / nf)
        wP = weights[vi]
        comb = {}
        for b in set(list(wF.keys()) + list(wR.keys()) + list(wP.keys())):
            comb[b] = (wF.get(b, 0.0) + 2.0 * wR.get(b, 0.0) + (nf - 3.0) * wP.get(b, 0.0)) / nf
        new_w[vi] = norm_weights(comb)
    edge_idx = {}
    for key in sorted(edges.keys()):
        a, b = key
        fs = edges[key]
        if len(fs) == 1:
            p = (0.5 * (verts[a][0] + verts[b][0]), 0.5 * (verts[a][1] + verts[b][1]), 0.5 * (verts[a][2] + verts[b][2]))
            w = norm_weights(_wcomb([(weights[a], 0.5), (weights[b], 0.5)]))
        else:
            f0, f1 = fs[0], fs[1]
            p = (0.25 * (verts[a][0] + verts[b][0] + fpts[f0][0] + fpts[f1][0]),
                 0.25 * (verts[a][1] + verts[b][1] + fpts[f0][1] + fpts[f1][1]),
                 0.25 * (verts[a][2] + verts[b][2] + fpts[f0][2] + fpts[f1][2]))
            w = norm_weights(_wcomb([(weights[a], 0.25), (weights[b], 0.25), (fw[f0], 0.25), (fw[f1], 0.25)]))
        edge_idx[key] = len(new_verts)
        new_verts.append(p)
        new_w.append(w)
    face_idx = []
    for fi in range(len(faces)):
        face_idx.append(len(new_verts))
        new_verts.append(fpts[fi])
        new_w.append(fw[fi])
    new_faces = []
    for fi, f in enumerate(faces):
        L = len(f)
        for k in range(L):
            vi = f[k]
            prev = f[(k - 1) % L]
            nxt = f[(k + 1) % L]
            e_prev = edge_idx[(vi, prev) if vi < prev else (prev, vi)]
            e_next = edge_idx[(vi, nxt) if vi < nxt else (nxt, vi)]
            new_faces.append((face_idx[fi], e_prev, vi, e_next))
    return new_verts, new_w, new_faces


# ---------------------------------------------------------------- body context helpers
def build_vertex_normals(pts, faces, center=(0.0, 0.75, -0.10)):
    acc = {}
    for f in faces:
        L = len(f)
        nx = ny = nz = 0.0
        for k in range(L):
            a = pts[f[k]]
            b = pts[f[(k + 1) % L]]
            nx += (a[1] - b[1]) * (a[2] + b[2])
            ny += (a[2] - b[2]) * (a[0] + b[0])
            nz += (a[0] - b[0]) * (a[1] + b[1])
        for vi in f:
            if vi not in acc:
                acc[vi] = [0.0, 0.0, 0.0]
            acc[vi][0] += nx
            acc[vi][1] += ny
            acc[vi][2] += nz
    s = 0.0
    normals = {}
    for vi, v in acc.items():
        l = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) or 1.0
        n = (v[0] / l, v[1] / l, v[2] / l)
        normals[vi] = n
        p = pts[vi]
        s += vdot(n, vsub(p, center))
    if s < 0.0:
        normals = {vi: (-n[0], -n[1], -n[2]) for vi, n in normals.items()}
    return normals


def dom_bone(weights):
    if not weights:
        return None
    items = weights.items() if isinstance(weights, dict) else weights
    return sorted(items, key=lambda kv: (-kv[1], kv[0]))[0][0]


def relax_verts(verts, faces, iters=2, factor=0.5):
    n = len(verts)
    nbr = [set() for _ in range(n)]
    ecount = {}
    for f in faces:
        L = len(f)
        for k in range(L):
            a = f[k]
            b = f[(k + 1) % L]
            nbr[a].add(b)
            nbr[b].add(a)
            key = (a, b) if a < b else (b, a)
            ecount[key] = ecount.get(key, 0) + 1
    boundary = set()
    for (a, b), c in ecount.items():
        if c == 1:
            boundary.add(a)
            boundary.add(b)
    for _ in range(iters):
        new = []
        for i, p in enumerate(verts):
            ns = nbr[i]
            if not ns or i in boundary:
                new.append(p)
                continue
            k = float(len(ns))
            av = (sum(verts[j][0] for j in ns) / k, sum(verts[j][1] for j in ns) / k, sum(verts[j][2] for j in ns) / k)
            new.append((p[0] + (av[0] - p[0]) * factor, p[1] + (av[1] - p[1]) * factor, p[2] + (av[2] - p[2]) * factor))
        verts = new
    return verts


def smooth_weights(weights, faces, iters=2, factor=0.5):
    n = len(weights)
    nbr = [set() for _ in range(n)]
    for f in faces:
        L = len(f)
        for k in range(L):
            a = f[k]
            b = f[(k + 1) % L]
            nbr[a].add(b)
            nbr[b].add(a)
    for _ in range(iters):
        new = []
        for i in range(n):
            acc = {}
            for b, w in weights[i].items():
                acc[b] = acc.get(b, 0.0) + w * (1.0 - factor)
            ns = nbr[i]
            if ns:
                kk = factor / float(len(ns))
                for j in ns:
                    for b, w in weights[j].items():
                        acc[b] = acc.get(b, 0.0) + w * kk
            new.append(norm_weights(acc))
        weights = new
    return weights


def fold_scale_map(ctx, used):
    pts = ctx["pts"]
    faces = ctx["body_faces"]
    normals = ctx["normals"]
    nbr = {}
    for f in faces:
        L = len(f)
        for k in range(L):
            a = f[k]
            b = f[(k + 1) % L]
            nbr.setdefault(a, set()).add(b)
            nbr.setdefault(b, set()).add(a)
    scale = {}
    for vi in used:
        p = pts[vi]
        n = normals.get(vi, (0.0, 0.0, 1.0))
        ns = nbr.get(vi, [])
        if not ns:
            scale[vi] = 1.0
            continue
        k = float(len(ns))
        av = (sum(pts[j][0] for j in ns) / k, sum(pts[j][1] for j in ns) / k, sum(pts[j][2] for j in ns) / k)
        dv = (av[0] - p[0], av[1] - p[1], av[2] - p[2])
        L = vlen(dv)
        c = vdot(n, dv) / L if L > 1e-9 else 0.0
        if c > 0.15:
            scale[vi] = max(0.12, 1.0 - 2.8 * (c - 0.15))
        else:
            scale[vi] = 1.0
    return scale


def derive_shell(ctx, select_fn, offset_fn, subdiv=1, clamp_fn=None, relax=0, dir_fn=None, scale_fn=None):
    pts = ctx["pts"]
    faces = ctx["body_faces"]
    dom = ctx["dom"]
    weights = ctx["src_weights"]
    normals = ctx["normals"]
    sel = []
    for f in faces:
        cs = [pts[vi] for vi in f]
        L = len(cs)
        cen = (sum(c[0] for c in cs) / L, sum(c[1] for c in cs) / L, sum(c[2] for c in cs) / L)
        ds = [dom.get(vi) for vi in f]
        if select_fn(cen, ds, cs):
            sel.append(f)
    vidx = {}
    order = []
    for f in sel:
        for vi in f:
            if vi not in vidx:
                vidx[vi] = len(order)
                order.append(vi)
    sverts = []
    sw = []
    for vi in order:
        p = pts[vi]
        n = normals.get(vi, (0.0, 0.0, 1.0))
        off = offset_fn(p, dom.get(vi))
        if scale_fn is not None:
            off *= scale_fn.get(vi, 1.0)
        dn = dir_fn(p) if dir_fn is not None else n
        q = (p[0] + dn[0] * off, p[1] + dn[1] * off, p[2] + dn[2] * off)
        if clamp_fn is not None:
            q = clamp_fn(q)
        sverts.append(q)
        sw.append(dict(weights[vi]))
    sfaces = [tuple(vidx[vi] for vi in f) for f in sel]
    for _ in range(subdiv):
        sverts, sw, sfaces = cc_subdivide(sverts, sw, sfaces)
        if clamp_fn is not None:
            sverts = [clamp_fn(p) for p in sverts]
    if relax > 0:
        sverts = relax_verts(sverts, sfaces, iters=relax, factor=0.5)
        if clamp_fn is not None:
            sverts = [clamp_fn(p) for p in sverts]
    return sverts, sw, sfaces, len(sel)


def slice_stats(ctx, y, side, prefixes, band=0.022):
    pts = ctx["pts"]
    dom = ctx["dom"]
    used = ctx["used_verts"]
    xs = []
    zs = []
    for vi in used:
        p = pts[vi]
        if abs(p[1] - y) > band:
            continue
        if side > 0 and p[0] < 0.0:
            continue
        if side < 0 and p[0] > 0.0:
            continue
        d = dom.get(vi) or ""
        if prefixes and not any(d.startswith(pre) for pre in prefixes):
            continue
        xs.append(p[0])
        zs.append(p[2])
    if not xs:
        return None
    xmin, xmax = min(xs), max(xs)
    zmin, zmax = min(zs), max(zs)
    return {"xc": (xmin + xmax) * 0.5, "zc": (zmin + zmax) * 0.5,
            "rx": (xmax - xmin) * 0.5, "rz": (zmax - zmin) * 0.5,
            "zmin": zmin, "zmax": zmax, "xmin": xmin, "xmax": xmax}


def limb_radii(ctx, center, axis, side, prefixes, axial_half=0.030):
    pts = ctx["pts"]
    dom = ctx["dom"]
    used = ctx["used_verts"]
    axis = vnorm(axis)
    tmp = (0.0, 1.0, 0.0) if abs(axis[1]) < 0.9 else (1.0, 0.0, 0.0)
    u = vnorm(vcross(axis, tmp))
    v = vnorm(vcross(axis, u))
    pts_uv = []
    for vi in used:
        p = pts[vi]
        if side > 0 and p[0] < 0.0:
            continue
        if side < 0 and p[0] > 0.0:
            continue
        d = dom.get(vi) or ""
        if prefixes and not any(d.startswith(pre) for pre in prefixes):
            continue
        rel = vsub(p, center)
        t = vdot(rel, axis)
        if abs(t) > axial_half:
            continue
        if vlen(rel) > 0.16:
            continue
        pts_uv.append((vdot(rel, u), vdot(rel, v), t))
    if not pts_uv:
        return center, u, v, 0.035, 0.035
    umin = min(p[0] for p in pts_uv)
    umax = max(p[0] for p in pts_uv)
    vmin = min(p[1] for p in pts_uv)
    vmax = max(p[1] for p in pts_uv)
    uc = (umin + umax) * 0.5
    vc = (vmin + vmax) * 0.5
    tc = sum(p[2] for p in pts_uv) / len(pts_uv)
    ru = max(1e-4, (umax - umin) * 0.5)
    rv = max(1e-4, (vmax - vmin) * 0.5)
    c2 = vadd(center, vadd(vadd(vmul(u, uc), vmul(v, vc)), vmul(axis, tc)))
    return c2, u, v, ru, rv


# ---------------------------------------------------------------- coat profile
class CoatProfile:
    def __init__(self, ys, zc, rx, ry, e=0.90):
        self.ys = ys
        self.zc = zc
        self.rx = rx
        self.ry = ry
        self.e = e

    def idx_at(self, y):
        ys = self.ys
        if y <= ys[0]:
            return 0, 0.0
        if y >= ys[-1]:
            return len(ys) - 2, 1.0
        lo = 0
        hi = len(ys) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if ys[mid] <= y:
                lo = mid
            else:
                hi = mid
        t = (y - ys[lo]) / (ys[hi] - ys[lo]) if ys[hi] > ys[lo] else 0.0
        return lo, t

    def at(self, y):
        i, t = self.idx_at(y)
        j = min(i + 1, len(self.ys) - 1)
        return (lerp(self.zc[i], self.zc[j], t), lerp(self.rx[i], self.rx[j], t), lerp(self.ry[i], self.ry[j], t))

    def surface(self, y, a, out=0.0):
        zc, rx, ry = self.at(y)
        rx = max(0.015, rx + out)
        ry = max(0.015, ry + out)
        sx = lobe(math.sin(a), self.e)
        sz = lobe(math.cos(a), self.e)
        return (rx * sx, y, zc + ry * sz)

    def front_z(self, y, x=0.0, out=0.0):
        zc, rx, ry = self.at(y)
        rx = max(1e-4, rx + out)
        ry = max(1e-4, ry + out)
        t = clamp(abs(x) / rx, 0.0, 0.999)
        sa = t ** (1.0 / self.e)
        ca = math.sqrt(max(0.0, 1.0 - sa * sa))
        return zc + ry * (ca ** self.e)


def smooth_list(arr, passes=2, pinned_edges=True):
    a = arr[:]
    for _ in range(passes):
        b = a[:]
        for i in range(1, len(arr) - 1):
            b[i] = (a[i - 1] + 2.0 * a[i] + a[i + 1]) * 0.25
        if not pinned_edges:
            b[0] = (a[0] * 2.0 + a[1]) / 3.0
            b[-1] = (a[-1] * 2.0 + a[-2]) / 3.0
        a = b
    return a


def build_coat_profile(ctx, hem_y, top_y, ease_fn):
    pts = ctx["pts"]
    dom = ctx["dom"]
    used = ctx["used_verts"]
    rig = ctx["rig"]
    shoulder_y = rig["upperarm01.L"]["head"][1]
    hip_y = rig["upperleg01.L"]["head"][1]
    ring_c = ctx["ring_center"]
    neck_r = ctx["neck_r"]
    TORSO_PREFIX = ("spine", "pelvis", "breast", "clavicle", "root")
    LEG_PREFIX = ("upperleg", "lowerleg")

    def allowed(d, y):
        if not d:
            return False
        if d.startswith(TORSO_PREFIX):
            return True
        if y < hip_y + 0.06 and d.startswith(LEG_PREFIX):
            return True
        return False

    # Measure only torso below the shoulder joint; the yoke above is a smooth blend to the neck collar.
    y_meas_top = top_y - 0.008
    ys = []
    y = hem_y
    while y <= y_meas_top + 1e-6:
        ys.append(round(y, 5))
        y += 0.02
    if ys[-1] < y_meas_top - 0.004:
        ys.append(round(y_meas_top, 5))
    zcs = []
    rxs = []
    rys = []
    for y in ys:
        band = 0.030 if y <= shoulder_y - 0.02 else max(0.010, 0.030 - (y - (shoulder_y - 0.02)) / 0.06 * 0.020)
        selp = []
        for vi in used:
            p = pts[vi]
            if abs(p[1] - y) <= band and abs(p[0]) <= 0.32 and (
                    allowed(dom.get(vi), y) or (y >= shoulder_y - 0.04 and abs(p[0]) <= 0.26)):
                selp.append(p)
        if not selp:
            for vi in used:
                p = pts[vi]
                if abs(p[1] - y) <= band * 2.2 and abs(p[0]) <= 0.32 and (
                        allowed(dom.get(vi), y) or (y >= shoulder_y - 0.04 and abs(p[0]) <= 0.26)):
                    selp.append(p)
        if not selp:
            selp = [(0.0, y, -0.10)]
        zmin = min(p[2] for p in selp)
        zmax = max(p[2] for p in selp)
        zc = (zmin + zmax) * 0.5
        ease = ease_fn(y)
        ry = max(0.045, (zmax - zmin) * 0.5 + ease)
        rx = 0.03
        for p in selp:
            dz = abs(p[2] - zc)
            if dz < ry * 0.985:
                q = math.sqrt(max(0.03, 1.0 - (dz / ry) ** 2))
                rx = max(rx, abs(p[0]) / q)
        rx += ease
        zcs.append(zc)
        rxs.append(rx)
        rys.append(ry)
    zcs = smooth_list(zcs, 2)
    rxs = smooth_list(rxs, 2)
    rys = smooth_list(rys, 2)
    prof = CoatProfile(ys, zcs, rxs, rys)
    y_meas_end = ys[-1]
    rx_top = neck_r + 0.036
    ry_top = neck_r + 0.036
    neck_zc = ring_c[1]
    y_end = y_meas_end
    zc_e2, rx_e2, ry_e2 = CoatProfile(ys, zcs, rxs, rys).at(y_end)
    if top_y > y_end + 0.004:
        steps = max(9, int(round((top_y - y_end) / 0.006)))
        for k in range(1, steps + 1):
            t = k / float(steps)
            s = 0.35 * t + 0.65 * ss(0.0, 1.0, t)
            ys.append(lerp(y_end, top_y, t))
            zcs.append(lerp(zc_e2, neck_zc, s))
            rxs.append(lerp(rx_e2, rx_top, s))
            rys.append(lerp(ry_e2, ry_top, s))
        prof = CoatProfile(ys, zcs, rxs, rys)

    def max_ratio_now():
        mr = 0.0
        bad = []
        for vi in used:
            p = pts[vi]
            if p[1] < ys[0] - 0.004 or p[1] > top_y + 0.002:
                continue
            d_vi = dom.get(vi)
            if not (allowed(d_vi, p[1]) or (p[1] >= shoulder_y - 0.04 and abs(p[0]) <= 0.26)):
                continue
            if abs(p[0]) > 0.32:
                continue
            zc, rx, ry = prof.at(p[1])
            e = prof.e
            nx = abs(p[0]) / max(rx, 1e-4)
            nz = abs(p[2] - zc) / max(ry, 1e-4)
            r = (nx ** (2.0 / e) + nz ** (2.0 / e)) ** (e * 0.5)
            if r > mr:
                mr = r
            if r > 0.955:
                bad.append((p[1], r))
        return mr, bad

    for _ in range(5):
        mr, bad = max_ratio_now()
        if not bad:
            break
        for (py, r) in bad:
            si = min(range(len(ys)), key=lambda i: abs(ys[i] - py))
            fac = max(1.012, min(1.12, r * 1.06))
            rxs[si] *= fac
            rys[si] *= fac
        zcs = smooth_list(zcs, 1)
        rxs = smooth_list(rxs, 1)
        rys = smooth_list(rys, 1)
        prof = CoatProfile(ys, zcs, rxs, rys)
    max_ratio, _ = max_ratio_now()
    info = {
        "grid_points": len(ys),
        "grid_step_m": 0.02,
        "y_min_m": round(ys[0], 4),
        "y_max_m": round(ys[-1], 4),
        "top_ring_y_m": round(ys[-1], 4),
        "ease_at_hem_m": round(ease_fn(hem_y), 4),
        "ease_at_top_m": round(ease_fn(ys[-1]), 4),
        "max_body_containment_ratio": round(max_ratio, 4),
        "superellipse_exp": prof.e,
        "hem_rx_m": round(prof.at(hem_y)[1], 4),
        "hem_ry_m": round(prof.at(hem_y)[2], 4),
        "top_rx_m": round(prof.at(ys[-1])[1], 4),
        "top_ry_m": round(prof.at(ys[-1])[2], 4),
    }
    return prof, info


# ---------------------------------------------------------------- shared builders
def ease_from_keys(keys, y):
    if y <= keys[0][0]:
        return keys[0][1]
    if y >= keys[-1][0]:
        return keys[-1][1]
    for i in range(len(keys) - 1):
        y0, v0 = keys[i]
        y1, v1 = keys[i + 1]
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0) if y1 > y0 else 0.0
            t = t * t * (3.0 - 2.0 * t)
            return v0 + (v1 - v0) * t
    return keys[-1][1]


def surface_patch(profile, y0, y1, xc_fn, hw_fn, out, thick, nv=8, nu=3):
    verts = []
    faces = []
    cols = nu + 1
    for layer, off in ((0, out), (1, out - thick)):
        for iv in range(nv + 1):
            y = lerp(y0, y1, iv / float(nv))
            xc = xc_fn(y)
            hw = hw_fn(y)
            zc, rx, ry = profile.at(y)
            for iu in range(cols):
                u = -1.0 + 2.0 * iu / nu
                x = clamp(xc + u * hw, -rx * 0.94, rx * 0.94)
                z = profile.front_z(y, x, out=off)
                verts.append((x, y, z))
    n1 = (nv + 1) * cols

    def idx(layer, iv, iu):
        return layer * n1 + iv * cols + iu

    for iv in range(nv):
        for iu in range(nu):
            faces.append((idx(0, iv, iu), idx(0, iv, iu + 1), idx(0, iv + 1, iu + 1), idx(0, iv + 1, iu)))
            faces.append((idx(1, iv, iu), idx(1, iv + 1, iu), idx(1, iv + 1, iu + 1), idx(1, iv, iu + 1)))
    for iu in range(nu):
        faces.append((idx(0, 0, iu), idx(1, 0, iu), idx(1, 0, iu + 1), idx(0, 0, iu + 1)))
        faces.append((idx(0, nv, iu), idx(0, nv, iu + 1), idx(1, nv, iu + 1), idx(1, nv, iu)))
    for iv in range(nv):
        faces.append((idx(0, iv, 0), idx(0, iv + 1, 0), idx(1, iv + 1, 0), idx(1, iv, 0)))
        faces.append((idx(0, iv, nu), idx(1, iv, nu), idx(1, iv + 1, nu), idx(0, iv + 1, nu)))
    ymid = (y0 + y1) * 0.5
    zc_m = profile.at(ymid)[0]
    faces = ensure_outward(verts, faces, (0.0, ymid, zc_m))
    return verts, faces


def surface_normal_yaw(profile, y, x):
    zc, rx, ry = profile.at(y)
    e = profile.e
    zf = profile.front_z(y, x, out=0.0)
    dx = clamp(abs(x) / max(rx, 1e-4), 1e-3, 0.999)
    dz = clamp(abs(zf - zc) / max(ry, 1e-4), 1e-3, 0.999)
    gx = (1.0 if x >= 0.0 else -1.0) * (dx ** (2.0 / e - 1.0)) / max(rx, 1e-4)
    gz = (dz ** (2.0 / e - 1.0)) / max(ry, 1e-4)
    return math.atan2(gx, gz)


def add_coat_shell(OUT, WB, prof, hem_y, top_y, shell_col, lining_col, seg=44):
    rings = []
    for y in prof.ys:
        rings.append([prof.surface(y, TAU * j / seg, 0.0) for j in range(seg)])
    verts, faces = loft_rings(rings)
    center_fn = lambda p: (0.0, p[1], prof.at(p[1])[0])
    faces = ensure_outward(verts, faces, center_fn)
    OUT.add("coat_body", shell_col, verts, faces, WB.w_torso, "procedural_torso_spine_pelvis_clavicle")
    # inner lining shell (visible through bottom hem opening)
    lining_top = min(top_y - 0.02, hem_y + 0.26)
    lys = [y for y in prof.ys if hem_y + 0.0005 <= y <= lining_top + 0.002]
    if len(lys) < 2:
        lys = [hem_y, lining_top]
    t = 0.012
    rings_in = []
    for y in lys:
        zc, rx, ry = prof.at(y)
        rxi = max(0.02, rx - t)
        ryi = max(0.02, ry - t)
        rings_in.append([(rxi * lobe(math.sin(TAU * j / seg), prof.e), y,
                          zc + ryi * lobe(math.cos(TAU * j / seg), prof.e)) for j in range(seg)])
    iv, ifaces = loft_rings(rings_in)
    ifaces = ensure_outward(iv, ifaces, center_fn)
    ifaces = [tuple(reversed(f)) for f in ifaces]
    OUT.add("coat_lining", lining_col, iv, ifaces, WB.w_torso, "procedural_torso_spine_pelvis_clavicle")
    # hem rim annulus (outer ring0 -> inner ring0)
    outer0 = rings[0]
    inner0 = rings_in[0]
    rimv = list(outer0) + list(inner0)
    rimf = []
    for j in range(seg):
        j1 = (j + 1) % seg
        rimf.append((j, seg + j, seg + j1, j1))
    rimf = ensure_outward(rimv, rimf, (0.0, hem_y + 0.5, prof.at(hem_y)[0]))
    OUT.add("coat_lining", lining_col, rimv, rimf, WB.w_torso, "procedural_torso_spine_pelvis_clavicle")


def add_profile_band(OUT, WB, prof, part, color, y, out_extra, radial_t, half_h, rings=32, sec=8,
                     ribs=0, rib_amp=0.0, weight_fn=None, weight_method="procedural_torso_spine_pelvis_clavicle"):
    zc, rx, ry = prof.at(y)
    center = (0.0, y, zc)
    v, f = ellipse_band(center, (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), rx + out_extra, ry + out_extra,
                        radial_t, half_h, seg_ring=rings, seg_sec=sec, ribs=ribs, rib_amp=rib_amp)
    OUT.add(part, color, v, f, weight_fn if weight_fn else WB.w_torso, weight_method)


def add_coat_seams(OUT, WB, prof, hem_y, top_y, color, part="coat_seams"):
    for a in (math.pi * 0.5, math.pi * 1.5, math.pi):
        ctrl = []
        n = 13
        for k in range(n):
            y = lerp(hem_y + 0.012, top_y - 0.012, k / float(n - 1))
            ctrl.append(prof.surface(y, a, out=0.0022))
        v, f = tube_curve(ctrl, 0.0022, 0.0019, seg=6, n=n, ref=(0.0, 0.0, 1.0))
        OUT.add(part, color, v, f, WB.w_torso, "procedural_torso_spine_pelvis_clavicle")


def add_pocket(OUT, WB, prof, part, color, y, x, w, h, d, button_part=None, button_color=None):
    yaw = surface_normal_yaw(prof, y, x)
    zf = prof.front_z(y, x, out=0.0) + d * 0.35
    c = (x, y, zf)
    rot = make_rot(0.0, yaw, 0.0)
    v, f = ellipsoid(c, (w * 0.5, h * 0.5, d * 0.5), su=14, sv=9, e=2.6, rot=rot)
    OUT.add(part, color, v, f, WB.w_torso(c), "rigid_procedural_torso")
    if button_part:
        by = y + h * 0.10
        bz = prof.front_z(by, x, out=0.0) + d * 0.85 + 0.002
        bc = (x, by, bz)
        bv, bf = ellipsoid(bc, (0.0068, 0.0068, 0.0048), su=10, sv=7)
        OUT.add(button_part, button_color, bv, bf, WB.w_torso(bc), "rigid_procedural_torso")


def add_buttons(OUT, WB, prof, part, color, ys, x, r=(0.0082, 0.0082, 0.0052), out=0.006):
    for y in ys:
        zc, rx, ry = prof.at(y)
        z = prof.front_z(y, x, out=out)
        c = (x, y, z)
        v, f = ellipsoid(c, r, su=12, sv=8)
        OUT.add(part, color, v, f, WB.w_torso(c), "rigid_procedural_torso")


def add_scarf(OUT, WB, prof, seam_zc, neck_r, seam_y, cfg):
    side = cfg["knot_side"]
    kn = (side * cfg["knot_x"], cfg["knot_y"], 0.0)
    z_loop = seam_zc + (neck_r + cfg["knot_r_pad"])
    z_coat = prof.front_z(cfg["knot_y"], side * cfg["knot_x"], out=0.020) if cfg["knot_y"] <= prof.ys[-1] else seam_zc
    knot_z = max(z_loop, z_coat)
    knot_c = (side * cfg["knot_x"], cfg["knot_y"], knot_z)
    for (yc, rad_off, rt, hh, ribs, ramp, col, part) in cfg["loops"]:
        center = (0.0, yc, seam_zc)
        rx = neck_r + rad_off
        if yc <= prof.ys[-1] + 0.004:
            # keep the scarf roll visible in front of the coat surface instead of burying it
            rx = max(rx, prof.front_z(min(yc, prof.ys[-1]), 0.0, out=0.010) - seam_zc + 0.008)
        v, f = ellipse_band(center, (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), rx, rx, rt, hh,
                            seg_ring=36, seg_sec=10, ribs=ribs, rib_amp=ramp)
        OUT.add(part, col, v, f, WB.w_neck, "procedural_neck_chain")
    kv, kf = ellipsoid(knot_c, cfg["knot_r"], su=14, sv=9, e=0.95)
    OUT.add("scarf_knot", cfg["knot_col"], kv, kf, WB.w_neck(knot_c), "rigid_procedural_neck")
    # tail hanging down the coat front (smooth Catmull-spaced ribbon, no segmented tube look)
    n = 13
    ctrl = []
    for k in range(5):
        t = k / 4.0
        y = lerp(cfg["knot_y"] - 0.012, cfg["tail_end_y"], t)
        x = side * (cfg["knot_x"] + 0.006 * t + 0.004 * math.sin(t * 3.1))
        z = prof.front_z(y, x, out=0.016) + 0.008 + 0.004 * (1.0 - t)
        ctrl.append((x, y, z))
    pts = sample_catmull(ctrl, n)
    rxs = []
    rys = []
    for k in range(n):
        t = k / float(n - 1)
        grow = 1.0 + 0.08 * math.sin(math.pi * t)
        rxs.append(cfg["tail_w"] * 0.5 * (1.0 - 0.16 * t) * grow)
        rys.append(cfg["tail_t"] * 0.5 * (1.0 - 0.16 * t) * grow)
    tv, tf = loft_path(pts, rxs, rys, seg=12, ref=(0.0, 0.0, 1.0))
    OUT.add("scarf_tail", cfg["tail_col"], tv, tf, WB.w_torso, "procedural_torso_spine_pelvis_clavicle")
    endp = pts[-1]
    for k in range(4):
        fx = endp[0] + (k - 1.5) * 0.011
        ctrl = [(fx, endp[1] + 0.002, endp[2]), (fx + 0.002, endp[1] - 0.012, endp[2] + 0.001),
                (fx + 0.001, endp[1] - 0.024, endp[2])]
        fv, ff = tube_curve(ctrl, 0.0026, 0.0014, seg=6, n=4, ref=(0.0, 0.0, 1.0))
        OUT.add("scarf_fringe", cfg["fringe_col"], fv, ff, WB.w_torso((fx, endp[1] - 0.012, endp[2])),
                "rigid_procedural_torso")


def add_fur_cluster(OUT, WB, center, rx_e, rz_e, yc, n_puffs, tr0, tr1, part, c1, c2, wfn, seed=0):
    for k in range(n_puffs):
        a = TAU * k / n_puffs
        h = ((k * 92837111 + 12345 + seed * 7919) & 0xffff) / 65535.0 - 0.5
        trx = rx_e + 0.007 * h
        trz = rz_e + 0.007 * h
        tr = tr0 + (tr1 - tr0) * (0.5 + 0.5 * math.sin(k * 2.3 + 0.5 + seed))
        px = center[0] + trx * math.sin(a)
        pz = center[2] + trz * math.cos(a)
        py = yc + 0.008 * math.sin(k * 1.7 + seed) + 0.006 * h
        c = (px, py, pz)
        v, f = ellipsoid(c, (tr * 1.05, tr * 0.92, tr), su=10, sv=7, e=0.95)
        OUT.add(part, c1 if k % 3 else c2, v, f, wfn(c), "rigid_procedural_limb")


# ---------------------------------------------------------------- limbwear (shells, soles, cuffs, seams)
def build_limbwear(OUT, ctx, WB, name, cfg):
    rig = ctx["rig"]
    seam_y = ctx["seam_y"]
    hip_y = rig["upperleg01.L"]["head"][1]
    knee_y = rig["lowerleg01.L"]["head"][1]
    ankle_y = rig["foot.L"]["head"][1]
    boot_top = ankle_y + cfg["boot_top_dy"]
    shells = getattr(OUT, "shell_info", None)
    if shells is None:
        shells = {}
        OUT.shell_info = shells

    def side_of_cen(cen):
        return "L" if cen[0] >= 0.0 else "R"

    # ---- gloves shell
    def is_hand_face(cen, ds, cs):
        side = side_of_cen(cen)
        for d in ds:
            if not d:
                return False
            if d.endswith(".L") and side == "R":
                return False
            if d.endswith(".R") and side == "L":
                return False
        wp = rig["wrist." + side]["head"]
        wd = math.dist(cen, wp)
        for d in ds:
            if d.startswith("wrist.") or d.startswith("metacarpal") or d.startswith("finger"):
                continue
            if d.startswith("lowerarm02.") and wd < 0.135:
                continue
            return False
        return True

    def off_hand(p, d):
        if d and d.startswith("finger"):
            return 0.0022
        if d and d.startswith("lowerarm02"):
            return 0.0060
        return 0.0040

    gv, gw, gf, gn = derive_shell(ctx, is_hand_face, off_hand, subdiv=1)
    OUT.add("gloves", cfg["glove"], gv, gf, gw, "body_inherit_top4_normalized_cc1")
    shells["gloves"] = {"source_faces": gn}

    # ---- boots shell
    def is_boot_face(cen, ds, cs):
        side = side_of_cen(cen)
        for d in ds:
            if not d:
                return False
            if d.endswith(".L") and side == "R":
                return False
            if d.endswith(".R") and side == "L":
                return False
        all_foot = True
        for d in ds:
            if not (d.startswith("foot.") or d.startswith("toe")) or not d.endswith("." + side):
                all_foot = False
                break
        if all_foot:
            return True
        for d in ds:
            if not (d.startswith("upperleg") or d.startswith("lowerleg") or d.startswith("foot.") or d.startswith("toe")):
                return False
            if not d.endswith("." + side):
                return False
        return 0.01 < cen[1] <= boot_top

    def off_boot(p, d):
        return 0.013

    def clamp_boot(p):
        y = p[1]
        if y < 0.016:
            y = 0.016
        if y > seam_y - 0.0004:
            y = seam_y - 0.0004
        return (p[0], y, p[2])

    bv, bw, bf, bn = derive_shell(ctx, is_boot_face, off_boot, subdiv=1, clamp_fn=clamp_boot)
    OUT.add("boots", cfg["boot"], bv, bf, bw, "body_inherit_top4_normalized_cc1")
    shells["boots"] = {"source_faces": bn}

    # ---- pants / leggings shell
    waist_top = rig["spine03"]["head"][1] + 0.02
    # end the trousers inside the boot shaft so the boots cover the lower leg
    leg_bottom = boot_top - 0.020

    def is_leg_face(cen, ds, cs):
        if cen[1] > waist_top or cen[1] < leg_bottom:
            return False
        for d in ds:
            if not d:
                return False
            if d.startswith("upperleg") or d.startswith("lowerleg"):
                continue
            if d in ("pelvis.L", "pelvis.R", "spine05", "spine04"):
                continue
            return False
        return True

    def off_leg(p, d):
        return cfg["leg_off"]

    lv, lw, lf, ln = derive_shell(ctx, is_leg_face, off_leg, subdiv=1)
    OUT.add(cfg["leg_part"], cfg["leg_color"], lv, lf, lw, "body_inherit_top4_normalized_cc1")
    shells[cfg["leg_part"]] = {"source_faces": ln}

    # ---- arm sleeves (smooth procedural tube along the arm chain; avoids body elbow-fold pinch)
    sleeve_end = 0.052
    for side_name, side in (("L", 1), ("R", -1)):
        shoulder = rig["upperarm01." + side_name]["head"]
        elbow = rig["lowerarm01." + side_name]["head"]
        wrist = rig["wrist." + side_name]["head"]
        l1 = math.dist(shoulder, elbow)
        l2 = math.dist(elbow, wrist)
        total = l1 + l2
        s0 = 0.025
        s1 = total - sleeve_end
        nst = max(8, int(round((s1 - s0) / 0.024)))
        centers = []
        tangents = []
        for k in range(nst + 1):
            s = s0 + (s1 - s0) * k / float(nst)
            if s <= l1:
                t = s / l1
                centers.append(vlerp(shoulder, elbow, t))
                tangents.append(vnorm(vsub(elbow, shoulder)))
            else:
                t = (s - l1) / l2
                centers.append(vlerp(elbow, wrist, t))
                tangents.append(vnorm(vsub(wrist, elbow)))
        pp = []
        rxs = []
        rys = []
        for c, d in zip(centers, tangents):
            c2, u, v, ru, rv = limb_radii(ctx, c, d, side, ("upperarm", "lowerarm"), axial_half=0.018)
            pp.append(c2)
            # loft n1 lies in the x-y plane (limb v), loft n2 lies along z (limb -u)
            rxs.append(min(0.085, rv) + cfg["sleeve_off"])
            rys.append(min(0.085, ru) + cfg["sleeve_off"])
        for _ in range(4):
            rxs = [rxs[0]] + [0.25 * rxs[i - 1] + 0.5 * rxs[i] + 0.25 * rxs[i + 1] for i in range(1, len(rxs) - 1)] + [rxs[-1]]
            rys = [rys[0]] + [0.25 * rys[i - 1] + 0.5 * rys[i] + 0.25 * rys[i + 1] for i in range(1, len(rys) - 1)] + [rys[-1]]
            pp = [pp[0]] + [tuple(0.25 * pp[i - 1][j] + 0.5 * pp[i][j] + 0.25 * pp[i + 1][j] for j in range(3))
                            for i in range(1, len(pp) - 1)] + [pp[-1]]
        sv, sf = loft_path(pp, rxs, rys, seg=28, ref=(0.0, 0.0, 1.0), close_start=True, close_end=False)
        seg_n = 28
        sw_list = []
        for k in range(nst + 1):
            s = s0 + (s1 - s0) * k / float(nst)
            a = ss(0.03, 0.11, s)
            b = ss(l1 - 0.30, l1 + 0.30, s)
            wring = {}
            wring["upperarm01." + side_name] = (1.0 - a)
            wring["upperarm02." + side_name] = a * (1.0 - b)
            wring["lowerarm01." + side_name] = a * b
            wring = norm_weights(wring)
            for _j in range(seg_n):
                sw_list.append(wring)
        s_cap = s0
        a = ss(0.03, 0.11, s_cap)
        b = ss(l1 - 0.30, l1 + 0.30, s_cap)
        sw_list.append(norm_weights({"upperarm01." + side_name: 1.0 - a,
                                      "upperarm02." + side_name: a * (1.0 - b),
                                      "lowerarm01." + side_name: a * b}))
        OUT.add("sleeves", cfg["coat_color"], sv, sf, sw_list, "procedural_arm_chain_by_ring")
        # rounded shoulder ball matching the deltoid/coat slope, bridging torso yoke and sleeve tube
        cap_c = (shoulder[0] - side * 0.010, shoulder[1] - 0.020, shoulder[2] + 0.002)
        cap_r = (0.054, 0.044, 0.056)
        cv, cf = ellipsoid(cap_c, cap_r, su=18, sv=12, e=0.96)
        OUT.add("shoulder_caps", cfg["coat_color"], cv, cf,
                {"upperarm01." + side_name: 0.5, "clavicle." + side_name: 0.5},
                "rigid_procedural_shoulder_blend")
    shells["sleeves"] = {"method": "procedural_arm_tube", "stations": nst + 1, "segments": 28}

    # ---- soles + heels from foot footprint slices
    def foot_slices(side_name, side, margin, sole_h, heel_h):
        sel = []
        for vi in ctx["used_verts"]:
            p = ctx["pts"][vi]
            d = ctx["dom"].get(vi) or ""
            if not (d.startswith("foot.") or d.startswith("toe")):
                continue
            if not d.endswith("." + side_name):
                continue
            if p[0] * side <= 0.0:
                continue
            sel.append(p)
        if not sel:
            return [], []
        zmin = min(p[2] for p in sel)
        zmax = max(p[2] for p in sel)
        span = max(zmax - zmin, 1e-3)
        nb = 11
        bins = [[] for _ in range(nb)]
        for p in sel:
            bi = int(clamp((p[2] - zmin) / span, 0.0, 0.9999) * nb)
            bins[bi].append(p)
        rows = []
        for i in range(nb):
            bp = bins[i] if bins[i] else sel
            zc = zmin + (i + 0.5) / nb * span
            xmin = min(p[0] for p in bp)
            xmax = max(p[0] for p in bp)
            rows.append([zc, (xmin + xmax) * 0.5, (xmax - xmin) * 0.5])
        nr = []
        for i in range(nb):
            a = rows[max(0, i - 1)]
            b = rows[i]
            c = rows[min(nb - 1, i + 1)]
            nr.append([b[0], (a[1] + 2.0 * b[1] + c[1]) * 0.25, (a[2] + 2.0 * b[2] + c[2]) * 0.25])
        rows = nr
        full = []
        full.append((zmin - 0.018, rows[0][1], max(0.012, (rows[0][2] + margin) * 0.84), 0.0, sole_h))
        for r in rows:
            full.append((r[0], r[1], r[2] + margin, 0.0, sole_h))
        full.append((zmax + 0.018, rows[-1][1], max(0.014, (rows[-1][2] + margin) * 0.92), 0.0, sole_h))
        full.append((zmax + 0.030, rows[-1][1], max(0.012, (rows[-1][2] + margin) * 0.72), 0.0, sole_h))
        heel = []
        for k in range(4):
            r = full[k]
            heel.append((r[0] - (0.003 if k == 0 else 0.0), r[1], max(0.010, r[2] * 0.80), 0.0, heel_h))
        return full, heel

    for side_name, side in (("L", 1), ("R", -1)):
        full, heel = foot_slices(side_name, side, cfg["sole_margin"], cfg["sole_h"], cfg["sole_h"] + 0.014)
        if full:
            v, f = slab_loft(full)
            OUT.add("boot_soles", cfg["sole_col"], v, f, {"foot." + side_name: 1.0}, "rigid_foot_bone")
        if heel:
            v, f = slab_loft(heel)
            OUT.add("boot_heels", cfg["sole_col"], v, f, {"foot." + side_name: 1.0}, "rigid_foot_bone")
        # smooth rounded toe box over the forefoot (hides individual toe bumps -> winter boot toe)
        sel = []
        for vi in ctx["used_verts"]:
            q = ctx["pts"][vi]
            dd = ctx["dom"].get(vi) or ""
            if not (dd.startswith("foot.") or dd.startswith("toe")):
                continue
            if not dd.endswith("." + side_name):
                continue
            if q[0] * side <= 0.0:
                continue
            sel.append(q)
        if sel:
            # smooth rounded boot last (heel->toe) over the whole foot: hides toe bumps and the
            # jagged foot shell completely; margins clear the +0.013 shell offset on every side
            fzmin = min(q[2] for q in sel)
            fzmax = max(q[2] for q in sel)
            Lf = max(fzmax - fzmin, 1e-3)
            ns = 17
            xcs, hws, tops = [], [], []
            for i in range(ns):
                zc = lerp(fzmin, fzmax, i / float(ns - 1))
                bp = [q for q in sel if abs(q[2] - zc) <= 0.018]
                if not bp:
                    bp = [min(sel, key=lambda q: abs(q[2] - zc))]
                xmn = min(q[0] for q in bp)
                xmx = max(q[0] for q in bp)
                xcs.append((xmn + xmx) * 0.5)
                hws.append((xmx - xmn) * 0.5 + 0.020)
                tops.append(max(max(q[1] for q in bp) + 0.019, cfg["sole_h"] + 0.040))
            for _ in range(3):
                xcs = [xcs[0]] + [0.25 * xcs[i - 1] + 0.5 * xcs[i] + 0.25 * xcs[i + 1] for i in range(1, ns - 1)] + [xcs[-1]]
                hws = [hws[0]] + [0.25 * hws[i - 1] + 0.5 * hws[i] + 0.25 * hws[i + 1] for i in range(1, ns - 1)] + [hws[-1]]
                tops = [tops[0]] + [0.25 * tops[i - 1] + 0.5 * tops[i] + 0.25 * tops[i + 1] for i in range(1, ns - 1)] + [tops[-1]]

            def prof_at(u):
                f = clamp(u, 0.0, 1.0) * (ns - 1)
                i0 = int(clamp(math.floor(f), 0, ns - 2))
                w = f - i0
                return (lerp(xcs[i0], xcs[i0 + 1], w), lerp(hws[i0], hws[i0 + 1], w),
                        lerp(tops[i0], tops[i0 + 1], w))

            ext_b = 0.022
            ext_f = 0.032
            zlo = fzmin - ext_b * 0.995
            zhi = fzmax + ext_f * 0.995
            nrow = 26
            rows = []
            for i in range(nrow):
                s = 0.5 * (1.0 - math.cos(math.pi * i / float(nrow - 1)))
                zc = lerp(zlo, zhi, s)
                xc, hw0, top0 = prof_at((zc - fzmin) / Lf)
                if zc < fzmin:
                    d = (fzmin - zc) / ext_b
                    cap = math.sqrt(max(0.0, 1.0 - d * d))
                elif zc > fzmax:
                    d = (zc - fzmax) / ext_f
                    cap = math.sqrt(max(0.0, 1.0 - d * d))
                else:
                    cap = 1.0
                y_bot = max(0.0, cfg["sole_h"] - 0.006)
                yc = (y_bot + top0) * 0.5
                hh = (top0 - y_bot) * 0.5 * cap
                rows.append((xc, yc, zc, hw0 * cap, hh))
            pts = [(r[0], r[1], r[2]) for r in rows]
            hws_r = [r[3] for r in rows]
            hhs_r = [r[4] for r in rows]
            tv_, tf_ = loft_path(pts, hws_r, hhs_r, seg=28, ref=(0.0, 1.0, 0.0), close_start=True, close_end=True)
            tv_ = [(q[0], max(q[1], 0.006), q[2]) for q in tv_]
            OUT.add("boot_foot_boxes", cfg["boot"], tv_, tf_, {"foot." + side_name: 1.0}, "rigid_foot_bone")

    # ---- per-side boot top band / fur (wraps the boot shaft edge, no floating ring)
    for side_name, side in (("L", 1), ("R", -1)):
        st = slice_stats(ctx, boot_top - 0.028, side, ("lowerleg", "foot."), band=0.040)
        if st is not None:
            center = (st["xc"], boot_top - 0.024, st["zc"])
            if cfg.get("fur_ring"):
                v, f = ellipse_band(center, (1.0, 0.0, 0.0), (0.0, 0.0, 1.0),
                                    st["rx"] + 0.020, st["rz"] + 0.020, 0.026, 0.028,
                                    seg_ring=32, seg_sec=9, ribs=16, rib_amp=0.004)
                OUT.add("fur_rings", "fur", v, f, lambda p, sn=side_name: WB.w_leg(p, sn), "procedural_leg_chain")
                add_fur_cluster(OUT, WB, center, st["rx"] + 0.034, st["rz"] + 0.034, boot_top - 0.012,
                                20, 0.018, 0.025, "fur_clusters", "fur", "fur_dk",
                                lambda p, sn=side_name: WB.w_leg(p, sn), seed=3 if side > 0 else 11)
            else:
                v, f = ellipse_band(center, (1.0, 0.0, 0.0), (0.0, 0.0, 1.0),
                                    st["rx"] + 0.018, st["rz"] + 0.018, 0.011, 0.028, seg_ring=28, seg_sec=8)
                OUT.add("boot_cuffs", cfg["boot_dk"], v, f, lambda p, sn=side_name: WB.w_leg(p, sn),
                        "procedural_leg_chain")
        # boot tongue + laces (jeongho)
        if cfg.get("laces"):
            st = slice_stats(ctx, ankle_y + 0.055, side, ("foot.", "toe", "lowerleg02"), band=0.032)
            if st is not None:
                tc = (st["xc"], ankle_y + 0.070, st["zmax"] + 0.006)
                v, f = ellipsoid(tc, (0.024, 0.058, 0.010), su=12, sv=8, e=0.72)
                OUT.add("boot_tongues", cfg["boot_dk"], v, f, WB.w_leg(tc, side_name), "rigid_procedural_leg")
            for ly in (ankle_y - 0.012, ankle_y + 0.030, ankle_y + 0.072, ankle_y + 0.114):
                st = slice_stats(ctx, ly, side, ("foot.", "toe", "lowerleg02"), band=0.018)
                if st is None:
                    continue
                xc = st["xc"]
                hw = max(0.022, st["rx"] * 0.68)
                zf = st["zmax"] + 0.013
                pts = [(xc - hw, ly - 0.004, zf - 0.002), (xc - hw * 0.35, ly + 0.002, zf + 0.005),
                       (xc + hw * 0.35, ly + 0.002, zf + 0.005), (xc + hw, ly - 0.004, zf - 0.002)]
                v, f = tube_curve(pts, 0.0024, 0.0024, seg=6, n=8, ref=(0.0, 0.0, 1.0))
                mid = (xc, ly, zf)
                OUT.add("boot_laces", "lace", v, f, WB.w_leg(mid, side_name), "rigid_procedural_leg")

    # ---- arm cuffs: overlapping solid cylindrical bands (no skin gap, no floating ring)
    def arm_band(side_name, sgn, d0, d1, pad, nring=6):
        elbow = rig["lowerarm01." + side_name]["head"]
        wrist = rig["wrist." + side_name]["head"]
        axis = vnorm(vsub(wrist, elbow))
        centers = []
        radii = []
        for k in range(nring):
            t = k / float(nring - 1)
            dist = lerp(d0, d1, t)
            c0 = vsub(wrist, vmul(axis, dist))
            c2, u, v, ru, rv = limb_radii(ctx, c0, axis, sgn, ("lowerarm01", "lowerarm02"), axial_half=0.022)
            centers.append(vsub(wrist, vmul(axis, dist)))
            radii.append(max(ru, rv) + pad)
        return loft_path(centers, radii, radii, seg=24, ref=(0.0, 0.0, 1.0), close_start=True, close_end=True)

    for side_name, sgn in (("L", 1), ("R", -1)):
        bands = [
            ("glove_wrist_bands", cfg["glove"], -0.020, 0.018, 0.009),
        ]
        if cfg.get("knit_cuff"):
            bands.append(("glove_knit_cuffs", cfg["knit_cuff"], 0.008, 0.050, 0.012))
        else:
            bands.append(("glove_cuffs", cfg["glove_dk"], 0.008, 0.052, 0.012))
        bands.append(("sleeve_cuffs", cfg["cuff_col"], 0.045, 0.090, cfg["sleeve_off"] + 0.006))
        for (part, color, d0, d1, pad) in bands:
            verts, faces = arm_band(side_name, sgn, d0, d1, pad)
            OUT.add(part, color, verts, faces,
                    lambda p, sn=side_name: WB.w_arm(p, sn), "procedural_arm_chain")


# ---------------------------------------------------------------- jeongho outfit
def build_jh_outfit(OUT, ctx, WB, cfg):
    rig = ctx["rig"]
    seam_y = ctx["seam_y"]
    ring_c = ctx["ring_center"]
    neck_r = ctx["neck_r"]
    shoulder_y = rig["upperarm01.L"]["head"][1]
    hip_y = rig["upperleg01.L"]["head"][1]
    hem_y = 0.73
    top_y = seam_y - 0.014
    ease_keys = [(hem_y, 0.048), (hip_y, 0.036), (shoulder_y, 0.038), (top_y, 0.034)]
    ease_fn = lambda y: ease_from_keys(ease_keys, y)
    prof, prof_info = build_coat_profile(ctx, hem_y, top_y, ease_fn)
    add_coat_shell(OUT, WB, prof, hem_y, top_y, "coat_jh", "coat_jh_lining")
    add_profile_band(OUT, WB, prof, "hem_band", "coat_jh_dk", hem_y + 0.020, 0.004, 0.009, 0.018, rings=40)
    add_coat_seams(OUT, WB, prof, hem_y, top_y, "coat_jh_dk", part="coat_seams")
    # front placket + zipper
    pv, pf = surface_patch(prof, hem_y + 0.008, top_y - 0.008, lambda y: 0.0, lambda y: 0.030,
                           0.005, 0.005, nv=12, nu=3)
    OUT.add("placket", "coat_jh_dk", pv, pf, WB.w_torso, "procedural_torso_spine_pelvis_clavicle")
    zc_pts = []
    for k in range(12):
        y = lerp(hem_y + 0.03, top_y - 0.03, k / 11.0)
        zc_pts.append((0.0, y, prof.front_z(y, 0.0, out=0.011)))
    zv, zf_ = tube_curve(zc_pts, 0.0024, 0.0024, seg=6, n=16, ref=(0.0, 1.0, 0.0))
    OUT.add("zipper", "zip", zv, zf_, WB.w_torso, "procedural_torso_spine_pelvis_clavicle")
    zp_c = (0.0, top_y - 0.115, prof.front_z(top_y - 0.115, 0.0, out=0.014))
    zpv, zpf = ellipsoid(zp_c, (0.006, 0.010, 0.0045), su=10, sv=7, e=0.8)
    OUT.add("zipper", "zip", zpv, zpf, WB.w_torso(zp_c), "rigid_procedural_torso")
    # 4 buttons along the placket edge
    btn_ys = [lerp(hem_y + 0.13, top_y - 0.12, i / 3.0) for i in range(4)]
    for y in btn_ys:
        x = 0.036
        zc, rx, ry = prof.at(y)
        c = (x, y, prof.front_z(y, x, out=0.007))
        v, f = ellipsoid(c, (0.0082, 0.0082, 0.0054), su=12, sv=8)
        OUT.add("buttons", "coat_jh_lining", v, f, WB.w_torso(c), "rigid_procedural_torso")
    # 2 toggles near the hem
    for s in (-1.0, 1.0):
        y = hem_y + 0.058
        x = s * 0.050
        c = (x, y, prof.front_z(y, x, out=0.007))
        v, f = ellipsoid(c, (0.009, 0.007, 0.0052), su=10, sv=7, e=0.85)
        OUT.add("toggles", "coat_jh_lining", v, f, WB.w_torso(c), "rigid_procedural_torso")
        loop = [(x, y, c[2] + 0.002), (s * 0.032, y + 0.004, prof.front_z(y + 0.004, s * 0.032, out=0.010)),
                (s * 0.014, y + 0.002, prof.front_z(y + 0.002, s * 0.014, out=0.010))]
        v, f = tube_curve(loop, 0.0018, 0.0016, seg=5, n=5, ref=(0.0, 0.0, 1.0))
        OUT.add("toggles", "coat_jh_lining", v, f, WB.w_torso(c), "rigid_procedural_torso")
    # flap pockets + snaps + slanted welt lines
    y_pk = hip_y - 0.02
    zc_pk, rx_pk, ry_pk = prof.at(y_pk)
    for s in (-1.0, 1.0):
        x = s * min(0.66 * rx_pk, 0.150)
        add_pocket(OUT, WB, prof, "pockets", "coat_jh_dk", y_pk, x, 0.090, 0.054, 0.028,
                   "pocket_snaps", "coat_jh_lining")
        x1 = s * min(0.58 * rx_pk, 0.130)
        y1 = y_pk + 0.135
        y2 = y_pk + 0.020
        x2 = s * min(0.78 * rx_pk, 0.175)
        p1 = (x1, y1, prof.front_z(y1, x1, out=0.004))
        pm = ((x1 + x2) * 0.5, (y1 + y2) * 0.5, prof.front_z((y1 + y2) * 0.5, (x1 + x2) * 0.5, out=0.005))
        p2 = (x2, y2, prof.front_z(y2, x2, out=0.004))
        v, f = tube_curve([p1, pm, p2], 0.0032, 0.0026, seg=6, n=7, ref=(0.0, 0.0, 1.0))
        OUT.add("pockets", "coat_jh_dk", v, f, WB.w_torso(pm), "rigid_procedural_torso")
    # draped hood resting on the upper back / behind the neck (larger, no small hump)
    zc_h, rx_h, ry_h = prof.at(min(shoulder_y + 0.03, top_y))
    hood_y = min(shoulder_y + 0.026, seam_y - 0.100)
    hood_rx, hood_ry, hood_rz = 0.126, 0.070, 0.066
    hood_z = zc_h - ry_h - 0.016
    hood_c = (0.0, hood_y, hood_z)
    hv, hf = ellipsoid(hood_c, (hood_rx, hood_ry, hood_rz), su=20, sv=11, e=0.95)
    OUT.add("hood", "coat_jh", hv, hf, WB.w_torso(hood_c), "rigid_procedural_torso")
    hs = []
    for hx, hy in ((-0.082, 0.012), (-0.045, 0.044), (0.0, 0.056), (0.045, 0.044), (0.082, 0.012)):
        q = max(0.02, 1.0 - (hx / hood_rx) ** 2 - (hy / hood_ry) ** 2)
        hz = hood_z - hood_rz * math.sqrt(q) - 0.006
        hs.append((hx, hood_y + hy, hz))
    hv, hf = tube_curve(hs, 0.0032, 0.0028, seg=6, n=10, ref=(0.0, 0.0, 1.0))
    OUT.add("hood_seam", "coat_jh_dk", hv, hf, WB.w_torso(hood_c), "rigid_procedural_torso")
    # turtleneck knit collar (two ribbed bands around the neck)
    neck_z = ring_c[1]
    t_specs = [
        ("turtleneck", "knit_cream_sh", seam_y - 0.078, neck_r + 0.024, 0.010, 0.028, 26, 0.0015),
        ("turtleneck", "knit_cream", seam_y - 0.030, neck_r + 0.020, 0.009, 0.026, 28, 0.0016),
    ]
    for (part, color, yc, rx, rt, hh, ribs, ramp) in t_specs:
        v, f = ellipse_band((0.0, yc, neck_z), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), rx, rx, rt, hh,
                            seg_ring=36, seg_sec=9, ribs=ribs, rib_amp=ramp)
        OUT.add(part, color, v, f, WB.w_neck, "procedural_neck_chain")
    # shearling collar: compact band + full-circle fluffy puffs (front gap only around the scarf knot)
    col_y = seam_y - 0.028
    col_r = neck_r + 0.040
    cv, cf = ellipse_band((0.0, col_y, neck_z), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), col_r, col_r, 0.019, 0.022,
                          seg_sec=10, skip_arc=(0.46, TAU - 0.46, 28))
    OUT.add("shearling_collar", "shearling_dk", cv, cf, WB.w_neck, "procedural_neck_chain")
    n_puff = 30
    for k in range(n_puff):
        a = 0.50 + (TAU - 1.00) * k / float(n_puff - 1)
        h = ((k * 73428767 + 9871) & 0xffff) / 65535.0 - 0.5
        a += 0.055 * h
        rr = col_r + 0.004 + 0.012 * (0.5 + 0.5 * math.sin(k * 2.7 + 0.3))
        px = rr * math.sin(a)
        pz = neck_z + rr * math.cos(a)
        py = col_y + 0.006 * math.sin(k * 2.1) + 0.006 * h
        tr = 0.016 + 0.008 * (0.5 + 0.5 * math.sin(k * 1.31 + 0.4))
        c = (px, min(py, seam_y - 0.003 - tr * 0.88), pz)
        v, f = ellipsoid(c, (tr * 0.98, tr * 0.88, tr * 0.98), su=10, sv=7, e=0.95)
        OUT.add("shearling_puffs", "shearling" if k % 4 else "shearling_dk", v, f,
                WB.w_neck(c), "rigid_procedural_neck")
    # navy scarf: two loops + knot + tail + fringe
    scarf_cfg = {
        "knot_side": 1.0, "knot_x": 0.046, "knot_y": 1.420, "knot_r_pad": 0.052,
        "knot_r": (0.030, 0.024, 0.024), "knot_col": "scarf_navy",
        "loops": [
            (1.422, 0.040, 0.017, 0.020, 14, 0.0015, "scarf_navy", "scarf_loop"),
            (1.450, 0.034, 0.015, 0.017, 14, 0.0013, "scarf_navy_dk", "scarf_loop_dk"),
        ],
        "tail_end_y": 1.190, "tail_w": 0.058, "tail_t": 0.020, "tail_col": "scarf_navy",
        "fringe_col": "scarf_navy_dk",
    }
    add_scarf(OUT, WB, prof, neck_z, neck_r, seam_y, scarf_cfg)
    # limbwear
    limb_cfg = {
        "glove": "glove_jh", "glove_dk": "glove_jh_dk", "knit_cuff": "knit_cream",
        "leg_part": "pants", "leg_color": "pants_jh", "leg_off": 0.009,
        "boot": "boot_jh", "boot_dk": "boot_jh_dk", "boot_top_dy": 0.210,
        "fur_ring": False, "laces": True,
        "sole_col": "sole", "sole_h": 0.034, "sole_margin": 0.036,
        "coat_color": "coat_jh", "sleeve_off": 0.010, "cuff_col": "coat_jh_dk",
    }
    build_limbwear(OUT, ctx, WB, "jeongho", limb_cfg)
    return {
        "coat_profile": prof_info,
        "coat_hem_y_m": hem_y, "coat_top_y_m": round(top_y, 4),
        "coat_colors": ["coat_jh", "coat_jh_dk", "coat_jh_lining"],
    }


# ---------------------------------------------------------------- lena outfit
def build_lena_outfit(OUT, ctx, WB, cfg):
    rig = ctx["rig"]
    seam_y = ctx["seam_y"]
    ring_c = ctx["ring_center"]
    neck_r = ctx["neck_r"]
    shoulder_y = rig["upperarm01.L"]["head"][1]
    hip_y = rig["upperleg01.L"]["head"][1]
    hem_y = 0.64
    top_y = seam_y - 0.014
    ease_keys = [(hem_y, 0.062), (hip_y, 0.030), (shoulder_y, 0.040), (top_y, 0.036)]
    ease_fn = lambda y: ease_from_keys(ease_keys, y)
    prof, prof_info = build_coat_profile(ctx, hem_y, top_y, ease_fn)
    add_coat_shell(OUT, WB, prof, hem_y, top_y, "mint", "mint_lt")
    add_profile_band(OUT, WB, prof, "hem_band", "mint_dk", hem_y + 0.020, 0.004, 0.008, 0.018, rings=40)
    add_coat_seams(OUT, WB, prof, hem_y, top_y, "mint_dk", part="coat_seams")
    # front overlap edge strip
    ev, ef = surface_patch(prof, hem_y + 0.008, top_y - 0.012, lambda y: 0.008, lambda y: 0.009,
                           0.004, 0.004, nv=12, nu=2)
    OUT.add("front_edge", "mint_dk", ev, ef, WB.w_torso, "procedural_torso_spine_pelvis_clavicle")
    # find waist (min rx along torso)
    y0w = hip_y + 0.03
    y1w = shoulder_y - 0.10
    best_y = y0w
    best_rx = 9.0
    for k in range(61):
        y = lerp(y0w, y1w, k / 60.0)
        rr = prof.at(y)[1]
        if rr < best_rx:
            best_rx = rr
            best_y = y
    belt_y = best_y
    # lapels
    lap_top = top_y - 0.030
    lap_bot = belt_y + 0.035
    for s in (-1.0, 1.0):
        def xc_fn(y, s=s):
            t = clamp((y - lap_bot) / max(lap_top - lap_bot, 1e-4), 0.0, 1.0)
            return s * (0.020 + 0.050 * t)

        def hw_fn(y):
            t = clamp((y - lap_bot) / max(lap_top - lap_bot, 1e-4), 0.0, 1.0)
            return 0.018 + 0.016 * t

        lv_, lf_ = surface_patch(prof, lap_bot, lap_top, xc_fn, hw_fn, 0.006, 0.005, nv=8, nu=3)
        OUT.add("lapels", "mint_dk", lv_, lf_, WB.w_torso, "procedural_torso_spine_pelvis_clavicle")
    # collar band around the back of the neck
    cv, cf = ellipse_band((0.0, top_y - 0.012, ring_c[1]), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0),
                          neck_r + 0.042, neck_r + 0.042, 0.014, 0.024, seg_sec=9,
                          skip_arc=(0.75, TAU - 0.75, 24))
    OUT.add("collar_band", "mint_dk", cv, cf, WB.w_neck, "procedural_neck_chain")
    # belt + buckle + pearl
    add_profile_band(OUT, WB, prof, "belt", "mint_dk", belt_y, 0.009, 0.0075, 0.021, rings=40)
    zc_b, rx_b, ry_b = prof.at(belt_y)
    bz = prof.front_z(belt_y, 0.0, out=0.016)
    bc = (0.0, belt_y, bz)
    bv, bf = ellipsoid(bc, (0.030, 0.027, 0.009), su=14, sv=8, e=3.4)
    OUT.add("buckle", "silver_dk", bv, bf, WB.w_torso(bc), "rigid_procedural_torso")
    pc = (0.0, belt_y, bz + 0.007)
    pv, pf = ellipsoid(pc, (0.014, 0.013, 0.0055), su=12, sv=8)
    OUT.add("buckle_pearl", "pearl", pv, pf, WB.w_torso(pc), "rigid_procedural_torso")
    # 5 pearl buttons (3 above belt, 2 below)
    ys_above = [lerp(belt_y + 0.060, top_y - 0.080, i / 2.0) for i in range(3)]
    ys_below = [lerp(hem_y + 0.110, belt_y - 0.060, i / 1.0) for i in range(2)]
    for y in ys_above + ys_below:
        x = 0.010
        z = prof.front_z(y, x, out=0.008)
        c = (x, y, z)
        v, f = ellipsoid(c, (0.0100, 0.0100, 0.0045), su=12, sv=8)
        OUT.add("pearl_buttons", "pearl", v, f, WB.w_torso(c), "rigid_procedural_torso")
    # pockets + pearl pocket buttons
    y_pk = max(hem_y + 0.10, belt_y - 0.165)
    zc_pk, rx_pk, ry_pk = prof.at(y_pk)
    for s in (-1.0, 1.0):
        x = s * min(0.64 * rx_pk, 0.150)
        add_pocket(OUT, WB, prof, "pockets", "mint_dk", y_pk, x, 0.086, 0.052, 0.026,
                   "pocket_buttons", "pearl")
    # cream knit scarf: two loops + knot + tail + fringe
    scarf_cfg = {
        "knot_side": -1.0, "knot_x": 0.046, "knot_y": seam_y - 0.070, "knot_r_pad": 0.050,
        "knot_r": (0.026, 0.021, 0.022), "knot_col": "knit_cream",
        "loops": [
            (seam_y - 0.064, 0.040, 0.019, 0.022, 14, 0.0018, "knit_cream", "scarf_loop"),
            (seam_y - 0.024, 0.034, 0.016, 0.019, 14, 0.0015, "knit_cream_sh", "scarf_loop_dk"),
        ],
        "tail_end_y": 1.060, "tail_w": 0.054, "tail_t": 0.019, "tail_col": "knit_cream",
        "fringe_col": "knit_cream_sh",
    }
    add_scarf(OUT, WB, prof, ring_c[1], neck_r, seam_y, scarf_cfg)
    # limbwear
    limb_cfg = {
        "glove": "glove_lena", "glove_dk": "glove_lena_dk", "knit_cuff": None,
        "leg_part": "leggings", "leg_color": "leg_lena", "leg_off": 0.006,
        "boot": "boot_lena", "boot_dk": "boot_lena_dk", "boot_top_dy": 0.190,
        "fur_ring": True, "laces": False,
        "sole_col": "sole", "sole_h": 0.030, "sole_margin": 0.036,
        "coat_color": "mint", "sleeve_off": 0.009, "cuff_col": "mint_dk",
    }
    build_limbwear(OUT, ctx, WB, "lena", limb_cfg)
    return {
        "coat_profile": prof_info,
        "coat_hem_y_m": hem_y, "coat_top_y_m": round(top_y, 4),
        "belt_y_m": round(belt_y, 4),
        "coat_colors": ["mint", "mint_dk", "mint_lt"],
    }


def build_outfit(name, cfg, ctx):
    ctx = dict(ctx)
    used = sorted(set(vi for f in ctx["body_faces"] for vi in f))
    ctx["used_verts"] = used
    ctx["dom"] = {vi: dom_bone(ctx["src_weights"].get(vi)) for vi in used}
    ctx["normals"] = build_vertex_normals(ctx["pts"], ctx["body_faces"])
    WB = WeightBook(ctx)
    OUT = Outfit()
    if name == "jeongho":
        info = build_jh_outfit(OUT, ctx, WB, cfg)
    else:
        info = build_lena_outfit(OUT, ctx, WB, cfg)
    seam_y = ctx["seam_y"]
    # safety clamp: never rise above the neck seam cut plane, never drop below y=0
    clamped = 0
    verts = []
    ymax = -9.0
    ymin = 9.0
    for v in OUT.verts:
        x, y, z = v
        if y > seam_y - 0.00025:
            y = seam_y - 0.00025
            clamped += 1
        if y < 0.0 and y > -1e-6:
            y = 0.0
        ymax = max(ymax, y)
        ymin = min(ymin, y)
        verts.append((x, y, z))
    OUT.verts = verts
    parts_meta = []
    weight_hist = {}
    for pname in OUT.part_order:
        p = OUT.parts[pname]
        nverts = 0
        ntris = 0
        vids = []
        for a, b in p["vert_ranges"]:
            nverts += b - a
            vids.extend(range(a, b))
        for a, b in p["face_ranges"]:
            for fi in range(a, b):
                ntris += len(OUT.faces[fi]) - 2
        max_inf = 0
        min_inf = 9
        min_pos = 9.0
        zeros = 0
        ssum_min = 9.0
        ssum_max = 0.0
        for vi in vids:
            w = OUT.weights[vi]
            pos = [x for x in w.values() if x > 1e-6]
            if not pos:
                zeros += 1
                continue
            max_inf = max(max_inf, len(pos))
            min_inf = min(min_inf, len(pos))
            min_pos = min(min_pos, min(pos))
            s = sum(w.values())
            ssum_min = min(ssum_min, s)
            ssum_max = max(ssum_max, s)
            weight_hist[len(pos)] = weight_hist.get(len(pos), 0) + 1
        parts_meta.append({
            "name": pname,
            "colors": p["colors"],
            "vertices": nverts,
            "triangles": ntris,
            "chunks": p["chunks"],
            "weight_method": p["weight_method"],
            "weights": {
                "max_influences": max_inf,
                "min_influences": min_inf if min_inf < 9 else 0,
                "zero_weight_vertices": zeros,
                "min_positive_weight": round(min_pos, 6) if min_pos < 9 else 0.0,
                "sum_min": round(ssum_min, 6),
                "sum_max": round(ssum_max, 6),
            },
        })
    res_meta = {
        "character": name,
        "vertices": len(OUT.verts),
        "triangles": sum(len(f) - 2 for f in OUT.faces),
        "parts_count": len(parts_meta),
        "parts": parts_meta,
        "isolated_components_note": "single skinned mesh with 2 material slots (skin + outfit atlas)",
        "outfit_bounds_hw": {
            "min": [round(min(v[0] for v in OUT.verts), 5), round(ymin, 5), round(min(v[2] for v in OUT.verts), 5)],
            "max": [round(max(v[0] for v in OUT.verts), 5), round(ymax, 5), round(max(v[2] for v in OUT.verts), 5)],
        },
        "seam_clamp": {"clamped_vertices": clamped, "seam_limit_y_m": round(seam_y - 0.00025, 5)},
        "shell_info": getattr(OUT, "shell_info", {}),
        "weight_histogram": {str(k): v for k, v in sorted(weight_hist.items())},
    }
    res_meta.update(info)
    return {
        "verts": OUT.verts,
        "uvs": OUT.uvs,
        "faces": OUT.faces,
        "weights": OUT.weights,
        "parts": parts_meta,
        "part_order": OUT.part_order,
        "part_meta": OUT.parts,
        "meta": res_meta,
    }
