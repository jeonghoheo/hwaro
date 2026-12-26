#!/usr/bin/env python3
"""hwaro S4 scene lock (C0-C3) — stdlib-only verifier for the 5-field scene lock record.

Subcommands
  candidate  write a status="candidate", g1_approval=null record with the 5 hashes
  lock       upgrade a candidate record to status="locked"; requires --approval "DATE|APPROVER|ARTIFACT"
  verify     re-hash the files named by a record and compare (fail-closed; no render is ever run)

5 lock fields (all sha256 hex):
  glb.sha256             whole GLB file bytes
  geometry.sha256        mesh primitive accessor bytes in canonical order:
                         for each mesh, primitive: indices, then attributes in the order
                         POSITION, NORMAL, TEXCOORD_0, JOINTS_0, WEIGHTS_0, then any other
                         attribute keys sorted; then morph targets in array order, each target's
                         attributes sorted by key. Each entry is (tag, length, bytes) fed to sha256.
  skin.sha256            canonical JSON of doc["skins"] + raw bytes of each inverseBindMatrices accessor
  material.sha256        canonical JSON of doc["materials"]
  initial_camera.sha256  each hw.kit.camera( ... ) call region in the scene file, in file order,
                         whitespace-collapsed; error if no call is found

Only hashlib/json/struct/re/os/sys/argparse are imported: no network, no subprocess, no render.
Paths given on the command line: absolute as-is, relative to the stage3 root (parent of tools/).
"""
import argparse
import hashlib
import json
import os
import re
import struct
import sys

TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOL_DIR)
DEF_GLB = "assets/Box.glb"
DEF_SCENE = "scenes/gltf_scene.js"
DEF_RECORD = "state/scene_lock.json"
CONTRACT = "hwaro-scene-lock/v1"
FIELDS = ("glb", "geometry", "skin", "material", "initial_camera")
COMP_SIZE = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
TYPE_N = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}
ATTR_ORDER = ("POSITION", "NORMAL", "TEXCOORD_0", "JOINTS_0", "WEIGHTS_0")
CAM_RE = re.compile(r"hw\s*\.\s*kit\s*\.\s*camera\s*\(")
QUOTES = '"' + "'" + chr(96)


class LockError(Exception):
    pass


def canon_json(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def resolve(p):
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def display_path(p):
    ap = os.path.abspath(p)
    try:
        rel = os.path.relpath(ap, ROOT)
        if not rel.startswith(".."):
            return rel
    except ValueError:
        pass
    return ap


def parse_glb_bytes(data, path):
    if len(data) < 20 or data[:4] != b"glTF":
        raise LockError("not a GLB file (bad magic): %s" % path)
    version, total = struct.unpack("<II", data[4:12])
    if version != 2:
        raise LockError("GLB version %d is not 2" % version)
    if total != len(data):
        raise LockError("GLB header length %d != file size %d" % (total, len(data)))
    off = 12
    doc = None
    bin_chunk = None
    while off + 8 <= len(data):
        clen, ctype = struct.unpack("<II", data[off:off + 8])
        off += 8
        if off + clen > len(data):
            raise LockError("GLB chunk overruns file (%d+%d > %d)" % (off, clen, len(data)))
        chunk = data[off:off + clen]
        off += clen
        if ctype == 0x4E4F534A and doc is None:
            try:
                doc = json.loads(chunk.rstrip(b"\x00 \t\r\n").decode("utf-8"))
            except Exception as e:
                raise LockError("GLB JSON chunk unparseable: %s" % e)
        elif ctype == 0x004E4942 and bin_chunk is None:
            bin_chunk = chunk
    if doc is None:
        raise LockError("GLB has no JSON chunk")
    return doc, (bin_chunk if bin_chunk is not None else b"")


def accessor_bytes(doc, bin_chunk, idx, what):
    accs = doc.get("accessors")
    if not isinstance(accs, list) or not isinstance(idx, int) or not (0 <= idx < len(accs)):
        raise LockError("%s: accessor %r missing" % (what, idx))
    a = accs[idx]
    if a.get("sparse") is not None:
        raise LockError("%s: accessor %d uses sparse storage (not supported)" % (what, idx))
    bvi = a.get("bufferView")
    if not isinstance(bvi, int):
        raise LockError("%s: accessor %d has no bufferView" % (what, idx))
    views = doc.get("bufferViews") or []
    if not (0 <= bvi < len(views)):
        raise LockError("%s: bufferView %d missing" % (what, bvi))
    bv = views[bvi]
    ct = a.get("componentType")
    ty = a.get("type")
    if ct not in COMP_SIZE or ty not in TYPE_N:
        raise LockError("%s: accessor %d unexpected componentType/type %r/%r" % (what, idx, ct, ty))
    count = int(a.get("count", 0))
    elem = COMP_SIZE[ct] * TYPE_N[ty]
    stride = bv.get("byteStride") or elem
    if stride < elem:
        raise LockError("%s: accessor %d byteStride %d < element size %d" % (what, idx, stride, elem))
    v_start = int(bv.get("byteOffset", 0))
    v_end = v_start + int(bv.get("byteLength", 0))
    start = v_start + int(a.get("byteOffset", 0))
    if v_end > len(bin_chunk):
        raise LockError("%s: bufferView %d overruns BIN chunk" % (what, bvi))
    if count == 0:
        return b""
    if start + (count - 1) * stride + elem > v_end:
        raise LockError("%s: accessor %d reads past its bufferView" % (what, idx))
    if stride == elem:
        return bytes(bin_chunk[start:start + elem * count])
    out = bytearray()
    for i in range(count):
        b = start + i * stride
        out += bin_chunk[b:b + elem]
    return bytes(out)


def geometry_hash(doc, bin_chunk):
    h = hashlib.sha256()
    h.update(b"geometry.v1\x00")

    def feed(tag, data):
        h.update(b"entry\x00" + tag.encode("utf-8") + b"\x00" + struct.pack("<Q", len(data)) + data)

    for mi, mesh in enumerate(doc.get("meshes") or []):
        for pi, prim in enumerate(mesh.get("primitives") or []):
            base = "mesh%d.prim%d" % (mi, pi)
            if "indices" in prim:
                tag = base + ".indices"
                feed(tag, accessor_bytes(doc, bin_chunk, prim["indices"], tag))
            attrs = prim.get("attributes") or {}
            keys = [k for k in ATTR_ORDER if k in attrs] + sorted(k for k in attrs if k not in ATTR_ORDER)
            for k in keys:
                tag = base + ".attr." + k
                feed(tag, accessor_bytes(doc, bin_chunk, attrs[k], tag))
            for ti, tgt in enumerate(prim.get("targets") or []):
                for k in sorted(tgt):
                    tag = "%s.target%d.%s" % (base, ti, k)
                    feed(tag, accessor_bytes(doc, bin_chunk, tgt[k], tag))
    return h.hexdigest()


def skin_hash(doc, bin_chunk):
    skins = doc.get("skins") or []
    h = hashlib.sha256()
    h.update(b"skin.v1\x00")
    h.update(canon_json(skins).encode("utf-8"))
    for si, skin in enumerate(skins):
        ibm = skin.get("inverseBindMatrices")
        if ibm is not None:
            data = accessor_bytes(doc, bin_chunk, ibm, "skin%d.inverseBindMatrices" % si)
            h.update(b"\x00ibm%d\x00" % si + struct.pack("<Q", len(data)) + data)
    return h.hexdigest()


def material_hash(doc):
    h = hashlib.sha256()
    h.update(b"material.v1\x00")
    h.update(canon_json(doc.get("materials") or []).encode("utf-8"))
    return h.hexdigest()


def extract_paren_region(text, open_idx):
    depth = 0
    i = open_idx
    quote = None
    esc = False
    while i < len(text):
        c = text[i]
        if quote is not None:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == quote:
                quote = None
        else:
            if c in QUOTES:
                quote = c
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    return text[open_idx:i + 1]
        i += 1
    raise LockError("unterminated hw.kit.camera( call")


def camera_hash(scene_path):
    with open(scene_path, "r", encoding="utf-8") as f:
        text = f.read()
    regions = []
    for m in CAM_RE.finditer(text):
        ls = text.rfind("\n", 0, m.start()) + 1
        if "//" in text[ls:m.start()]:
            continue
        region = extract_paren_region(text, m.end() - 1)
        regions.append(re.sub(r"\s+", " ", region).strip())
    if not regions:
        raise LockError("no hw.kit.camera( ... ) call found in scene file: %s" % scene_path)
    h = hashlib.sha256()
    h.update(b"camera.v1\x00" + struct.pack("<Q", len(regions)) + b"\x00")
    for i, r in enumerate(regions):
        b = r.encode("utf-8")
        h.update(b"call%d\x00" % i + struct.pack("<Q", len(b)) + b)
    return h.hexdigest()


def compute_hashes(glb_bytes, glb_path, scene_path):
    out = {"glb": hashlib.sha256(glb_bytes).hexdigest()}
    doc, bin_chunk = parse_glb_bytes(glb_bytes, glb_path)
    out["geometry"] = geometry_hash(doc, bin_chunk)
    out["skin"] = skin_hash(doc, bin_chunk)
    out["material"] = material_hash(doc)
    out["initial_camera"] = camera_hash(scene_path)
    return out


def load_record(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            rec = json.load(f)
    except Exception as e:
        raise LockError("cannot read record %s: %s" % (path, e))
    if not isinstance(rec, dict):
        raise LockError("record %s is not a JSON object" % path)
    return rec


def write_record(path, rec):
    d = os.path.dirname(os.path.abspath(path))
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=2, ensure_ascii=False, sort_keys=True)
        f.write("\n")


def record_hashes(rec):
    out = {}
    for fld in FIELDS:
        v = rec.get(fld)
        out[fld] = v.get("sha256") if isinstance(v, dict) else None
    return out


def build_candidate(glb_path, scene_path):
    with open(glb_path, "rb") as f:
        glb_bytes = f.read()
    h = compute_hashes(glb_bytes, glb_path, scene_path)
    return {
        "contract": CONTRACT,
        "status": "candidate",
        "glb": {"path": display_path(glb_path), "sha256": h["glb"]},
        "geometry": {"sha256": h["geometry"]},
        "skin": {"sha256": h["skin"]},
        "material": {"sha256": h["material"]},
        "initial_camera": {"sha256": h["initial_camera"]},
        "scene": {"path": display_path(scene_path)},
        "g1_approval": None,
    }


def fmt_hashes(h):
    return " ".join("%s=%s" % (k, h[k]) for k in FIELDS)


def cmd_candidate(a):
    glb = resolve(a.glb)
    scene = resolve(a.scene)
    rec_path = resolve(a.record)
    try:
        rec = build_candidate(glb, scene)
    except (LockError, OSError) as e:
        sys.stderr.write("ERROR candidate: %s\n" % e)
        return 2
    write_record(rec_path, rec)
    print("CANDIDATE OK %s status=candidate g1_approval=null record=%s" % (fmt_hashes(record_hashes(rec)), display_path(rec_path)))
    return 0


def parse_approval(s):
    if not s:
        raise LockError("--approval 'DATE|APPROVER|ARTIFACT' is required (3 non-empty fields)")
    parts = s.split("|")
    if len(parts) != 3 or any(not p.strip() for p in parts):
        raise LockError("--approval must be 'DATE|APPROVER|ARTIFACT' with 3 non-empty fields, got %r" % s)
    return {"date": parts[0].strip(), "approver": parts[1].strip(), "artifact": parts[2].strip()}


def cmd_lock(a):
    rec_path = resolve(a.record)
    try:
        approval = parse_approval(a.approval)
        rec = load_record(rec_path)
        glb = resolve(a.glb or (rec.get("glb") or {}).get("path") or DEF_GLB)
        scene = resolve(a.scene or (rec.get("scene") or {}).get("path") or DEF_SCENE)
        with open(glb, "rb") as f:
            glb_bytes = f.read()
        obs = compute_hashes(glb_bytes, glb, scene)
    except (LockError, OSError) as e:
        sys.stderr.write("ERROR lock: %s\n" % e)
        return 2
    exp = record_hashes(rec)
    bad = [fld for fld in FIELDS if exp.get(fld) != obs[fld]]
    for fld in bad:
        sys.stderr.write("FAIL %s.sha256: expected=%s observed=%s\n" % (fld, exp.get(fld), obs[fld]))
    if bad:
        sys.stderr.write("ERROR lock: candidate record does not match current files; refusing to lock\n")
        return 3
    rec["status"] = "locked"
    rec["g1_approval"] = approval
    write_record(rec_path, rec)
    print("LOCKED OK %s g1_approval=%s|%s|%s record=%s" % (fmt_hashes(obs), approval["date"], approval["approver"], approval["artifact"], display_path(rec_path)))
    return 0


def cmd_verify(a):
    rec_path = resolve(a.record)
    try:
        rec = load_record(rec_path)
    except LockError as e:
        sys.stderr.write("ERROR verify: %s\n" % e)
        return 2
    exp = record_hashes(rec)
    glb = resolve(a.glb or (rec.get("glb") or {}).get("path") or DEF_GLB)
    scene = resolve(a.scene or (rec.get("scene") or {}).get("path") or DEF_SCENE)
    obs = {}
    try:
        with open(glb, "rb") as f:
            glb_bytes = f.read()
        obs["glb"] = hashlib.sha256(glb_bytes).hexdigest()
        doc, bin_chunk = parse_glb_bytes(glb_bytes, glb)
        obs["geometry"] = geometry_hash(doc, bin_chunk)
        obs["skin"] = skin_hash(doc, bin_chunk)
        obs["material"] = material_hash(doc)
    except (LockError, OSError) as e:
        for k in ("glb", "geometry", "skin", "material"):
            obs.setdefault(k, "ERROR:%s" % e)
    try:
        obs["initial_camera"] = camera_hash(scene)
    except (LockError, OSError) as e:
        obs["initial_camera"] = "ERROR:%s" % e

    hash_bad = 0
    for fld in FIELDS:
        if exp.get(fld) != obs.get(fld):
            hash_bad += 1
            sys.stderr.write("FAIL %s.sha256: expected=%s observed=%s\n" % (fld, exp.get(fld), obs.get(fld)))

    state_bad = 0
    if rec.get("status") != "locked":
        state_bad += 1
        sys.stderr.write("FAIL status: expected=locked observed=%s\n" % rec.get("status"))
    g1 = rec.get("g1_approval")
    g1_ok = isinstance(g1, dict) and all(isinstance(g1.get(k), str) and g1.get(k).strip() for k in ("date", "approver", "artifact"))
    if not g1_ok:
        state_bad += 1
        sys.stderr.write("FAIL g1_approval: locked record has no approval (G1 통과 전 잠금 금지) observed=%s\n" % canon_json(g1))

    if hash_bad:
        return 3
    if state_bad:
        return 4
    print("LOCK OK %s record=%s" % (fmt_hashes(obs), display_path(rec_path)))
    return 0


def main(argv):
    p = argparse.ArgumentParser(prog="scene_lock.py", description="hwaro S4 5-field scene lock (stdlib only, no render)")
    sub = p.add_subparsers(dest="cmd")

    pc = sub.add_parser("candidate", help="write a candidate record (status=candidate, g1_approval=null)")
    pc.add_argument("--glb", default=DEF_GLB)
    pc.add_argument("--scene", default=DEF_SCENE)
    pc.add_argument("--record", default=DEF_RECORD)

    pl = sub.add_parser("lock", help="upgrade a candidate record to status=locked (needs --approval)")
    pl.add_argument("--approval", default=None, help="'DATE|APPROVER|ARTIFACT' - required")
    pl.add_argument("--glb", default=None)
    pl.add_argument("--scene", default=None)
    pl.add_argument("--record", default=DEF_RECORD)

    pv = sub.add_parser("verify", help="verify a locked record against current files (fail-closed, no render)")
    pv.add_argument("--record", default=DEF_RECORD)
    pv.add_argument("--glb", default=None)
    pv.add_argument("--scene", default=None)

    a = p.parse_args(argv[1:])
    if a.cmd == "candidate":
        return cmd_candidate(a)
    if a.cmd == "lock":
        return cmd_lock(a)
    if a.cmd == "verify":
        return cmd_verify(a)
    p.print_usage(sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
