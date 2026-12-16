# Shared MPFB2 CC0 base/target/rig/weights helpers for the teaser body B0 build (2026-12-16).
# Pure stdlib (gzip/json/math/hashlib); deterministic. Used by build_teaser_body.py and tests.
# Base mesh, targets, rig and weights data are CC0 1.0
# (MPFB2 @ 232321450cb8f1090efb30dd70465c6749dc94d6). Add-on code is NOT executed.
import gzip
import hashlib
import json
import math
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
STAGE3 = os.path.abspath(os.path.join(HERE, "..", ".."))
REPO = os.path.abspath(os.path.join(STAGE3, ".."))
SRC_ROOT = os.path.join(STAGE3, "run", "teaser_body_src", "mpfb2")
DATA = os.path.join(SRC_ROOT, "src", "mpfb", "data")
BASE_OBJ = os.path.join(DATA, "3dobjs", "base.obj")
TARGET_DIR = os.path.join(DATA, "targets")
GROUPS_PATH = os.path.join(DATA, "mesh_metadata", "basemesh_vertex_groups.json")
RIG_PATH = os.path.join(DATA, "rigs", "standard", "rig.default.json")
WEIGHTS_PATH = os.path.join(DATA, "rigs", "standard", "weights.default.json")
REF_HEADS_META = os.path.join(STAGE3, "run", "teaser_body_ref", "heads", "build_meta.json")
MPFB_URL = "https://github.com/makehumancommunity/mpfb2"
MPFB_COMMIT = "232321450cb8f1090efb30dd70465c6749dc94d6"
LICENSE = "CC0 1.0 (assets: base.obj, targets/**, mesh_metadata/**, rigs/standard/rig.default.json + weights.default.json)"
SCALE_FROM_DM = 0.10876

FACE_BONE_PREFIXES = (
    "eye", "jaw", "levator", "oculi", "orbicularis", "oris", "risorius",
    "special", "temporalis", "tongue",
)


def load_obj_all(path=None):
    """Parse base.obj: all vertices, all vt, faces per group as [(vidx, vtidx_or_-1), ...]."""
    path = path or BASE_OBJ
    verts = []
    vts = []
    groups = {}
    cur = None
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("v "):
                p = line.split()
                verts.append([float(p[1]), float(p[2]), float(p[3])])
            elif line.startswith("vt "):
                p = line.split()
                vts.append((float(p[1]), float(p[2])))
            elif line.startswith("g "):
                cur = line.split()[1]
                groups.setdefault(cur, [])
            elif line.startswith("f "):
                corners = []
                for t in line.split()[1:]:
                    parts = t.split("/")
                    vi = int(parts[0]) - 1
                    ti = int(parts[1]) - 1 if len(parts) > 1 and parts[1] else -1
                    corners.append((vi, ti))
                groups.setdefault(cur, []).append(tuple(corners))
    return verts, vts, groups


def load_groups(path=None):
    with open(path or GROUPS_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_rig(path=None):
    with open(path or RIG_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_weights(path=None):
    with open(path or WEIGHTS_PATH, "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    return doc["weights"]


def body_bone_names(rig):
    return sorted(
        b for b in rig
        if not any(b == p or b.startswith(p) for p in FACE_BONE_PREFIXES)
    )


def face_bone_names(rig):
    return sorted(b for b in rig if b not in set(body_bone_names(rig)))


def load_target(rel_name, nverts):
    path = os.path.join(TARGET_DIR, rel_name + ".target.gz")
    info = {"name": rel_name, "exists": os.path.isfile(path), "deltas": 0, "out_of_range": 0, "nonfinite": 0}
    if not info["exists"]:
        return {}, info
    d = {}
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for raw in fh:
            s = raw.strip()
            if not s or s.startswith("#"):
                continue
            p = s.split()
            if len(p) != 4:
                continue
            idx = int(p[0])
            dx, dy, dz = float(p[1]), float(p[2]), float(p[3])
            if not (math.isfinite(dx) and math.isfinite(dy) and math.isfinite(dz)):
                info["nonfinite"] += 1
                continue
            if idx < 0 or idx >= nverts:
                info["out_of_range"] += 1
                continue
            d[idx] = (dx, dy, dz)
    info["deltas"] = len(d)
    return d, info


def apply_spec(base_verts, spec, nverts):
    """Additive weighted sum of CC0 target deltas (full-mesh, no mask)."""
    v = [list(p) for p in base_verts]
    used = []
    skipped_empty = []
    missing = []
    oor_total = 0
    nonfin_total = 0
    for rel, weight in spec:
        if weight == 0.0:
            continue
        d, info = load_target(rel, nverts)
        if not info["exists"]:
            missing.append(rel)
            used.append({"name": rel, "weight": round(weight, 5), "deltas": 0, "exists": False})
            continue
        if info["deltas"] == 0:
            skipped_empty.append(rel)
            continue
        info = dict(info)
        info["weight"] = round(weight, 5)
        used.append(info)
        oor_total += info["out_of_range"]
        nonfin_total += info["nonfinite"]
        for idx, (dx, dy, dz) in d.items():
            v[idx][0] += dx * weight
            v[idx][1] += dy * weight
            v[idx][2] += dz * weight
    nan_inf = sum(1 for p in v if not (math.isfinite(p[0]) and math.isfinite(p[1]) and math.isfinite(p[2])))
    integrity = {
        "nan_inf_vertices": nan_inf,
        "target_out_of_range": oor_total,
        "target_nonfinite": nonfin_total,
        "missing_targets": missing,
        "empty_targets_skipped": skipped_empty,
        "targets_applied": len(used),
    }
    return v, used, integrity


def centroid(v, groups_json, name):
    idxs = []
    for r in groups_json[name]:
        idxs.extend(range(r[0], r[1] + 1))
    n = len(idxs)
    return [sum(v[i][a] for i in idxs) / n for a in range(3)]


def resolve_bone_points(final_pts, rig, groups_json):
    """Resolve every rig bone head/tail from its strategy (CUBE/VERTEX/MEAN) in final coordinates.
    final_pts: list of [x, y, z] (hw frame, meters) for all base.obj vertices (body + helpers)."""
    out = {}
    for bname in sorted(rig):
        d = rig[bname]
        entry = {"parent": d.get("parent")}
        for side in ("head", "tail"):
            e = d[side]
            st = e.get("strategy")
            if st == "CUBE":
                name = e["cube_name"]
                idxs = []
                for r in groups_json[name]:
                    idxs.extend(range(r[0], r[1] + 1))
                p = [sum(final_pts[i][a] for i in idxs) / len(idxs) for a in range(3)]
            elif st == "VERTEX":
                p = list(final_pts[int(e["vertex_index"])])
            elif st == "MEAN":
                idxs = list(e["vertex_indices"])
                p = [sum(final_pts[i][a] for i in idxs) / len(idxs) for a in range(3)]
            else:
                raise ValueError("unknown rig strategy %r on %s.%s" % (st, bname, side))
            entry[side] = p
        out[bname] = entry
    return out


def select_digit_bones(rig):
    fingers = {}
    toes = {}
    for b in sorted(rig):
        if b.startswith("finger"):
            name, side = b.rsplit(".", 1)
            digit = int(name.split("-")[0].replace("finger", ""))
            fingers.setdefault(side, {}).setdefault(digit, []).append(name + "-" + name.split("-")[1])
        elif b.startswith("toe"):
            name, side = b.rsplit(".", 1)
            digit = int(name.split("-")[0].replace("toe", ""))
            toes.setdefault(side, {}).setdefault(digit, []).append(name + "-" + name.split("-")[1])
    return fingers, toes


def md5_file(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def hull_xz(points):
    """Convex hull of 2D points, CCW list."""
    P = sorted(set((round(p[0], 6), round(p[1], 6)) for p in points))
    if len(P) < 3:
        return P

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo = []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    up = []
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def hull_perimeter(points):
    h = hull_xz(points)
    if len(h) < 3:
        return 0.0
    return sum(math.dist(h[i], h[(i + 1) % len(h)]) for i in range(len(h)))


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, sort_keys=True, ensure_ascii=False)
        fh.write("\n")
