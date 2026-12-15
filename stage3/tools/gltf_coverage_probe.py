#!/usr/bin/env python3
"""Khronos glTF-Sample-Assets coverage probe for hwarod (Stage 6 hardening baseline).

Downloads (or reuses cached) representative GLB samples into the ignored directory
stage3/run/gltf_probe/samples/, parses each GLB JSON chunk with the Python stdlib,
starts a standalone hwarod on its own root/socket under stage3/run/gltf_probe/, submits
one minimal one-frame scene per model, and writes:
  stage3/run/gltf_probe/coverage.json  (machine-readable results)
  stage3/run/gltf_probe/probe.log      (full stdout transcript)
  stage3/run/gltf_probe/daemon.log     (standalone daemon stdout/stderr)

Python standard library only. No repository GLB is written outside the ignored run dir.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

STAGE3 = Path(__file__).resolve().parents[1]
REPO = STAGE3.parent
PROBE_DIR = STAGE3 / "run" / "gltf_probe"
SAMPLES_DIR = PROBE_DIR / "samples"
SOCK_PATH = PROBE_DIR / "daemon" / "hwaro.sock"
DAEMON_ROOT = PROBE_DIR / "daemon"
DAEMON_LOG = PROBE_DIR / "daemon.log"
PROBE_LOG = PROBE_DIR / "probe.log"
COVERAGE_JSON = PROBE_DIR / "coverage.json"
HWAROD = STAGE3 / "target" / "release" / "hwarod"

REPO_URL = "https://github.com/KhronosGroup/glTF-Sample-Assets"
RAW_BASE = "https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models"
MAIN_API = "https://api.github.com/repos/KhronosGroup/glTF-Sample-Assets/commits/main"

SAMPLE_NAMES = [
    "Duck",
    "Avocado",
    "BoomBox",
    "DamagedHelmet",
    "WaterBottle",
    "Lantern",
    "CesiumMilkTruck",
    "Fox",
    "AnimatedMorphCube",
    "AlphaBlendModeTest",
]

W, H, FRAMES = 160, 120, 1
SEED = 20261214


class TeeLog:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.f = open(path, "w", encoding="utf-8")

    def __call__(self, msg=""):
        print(msg, flush=True)
        self.f.write(str(msg) + "\n")
        self.f.flush()

    def close(self):
        self.f.close()


def md5_file(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download_sample(name, force, log):
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    path = SAMPLES_DIR / (name + ".glb")
    url = "%s/%s/glTF-Binary/%s.glb" % (RAW_BASE, name, name)
    if path.exists() and path.stat().st_size > 0 and not force:
        log("SAMPLE %s cached bytes=%d md5=%s" % (name, path.stat().st_size, md5_file(path)))
        return path, url, "cached"
    tmp = path.with_suffix(".glb.part")
    req = urllib.request.Request(url, headers={"User-Agent": "hwaro-gltf-coverage-probe/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        tmp.write_bytes(data)
        os.replace(tmp, path)
        log("SAMPLE %s downloaded bytes=%d md5=%s url=%s" % (name, len(data), md5_file(path), url))
        return path, url, "downloaded"
    except Exception as e:
        try:
            tmp.unlink()
        except OSError:
            pass
        log("SAMPLE %s DOWNLOAD_FAIL %s: %s url=%s" % (name, type(e).__name__, e, url))
        return None, url, "failed: %s: %s" % (type(e).__name__, e)


def fetch_main_sha(log):
    req = urllib.request.Request(MAIN_API, headers={"User-Agent": "hwaro-gltf-coverage-probe/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.loads(r.read().decode("utf-8"))
        sha = d.get("sha")
        date = (d.get("commit") or {}).get("committer", {}).get("date")
        log("SOURCE main_sha=%s main_commit_date=%s" % (sha, date))
        return {"sha": sha, "date": date, "error": None}
    except Exception as e:
        msg = "%s: %s" % (type(e).__name__, e)
        log("SOURCE main_sha unavailable (%s)" % msg)
        return {"sha": None, "date": None, "error": msg}


def parse_glb_json(path):
    data = path.read_bytes()
    if len(data) < 12:
        raise ValueError("not a GLB file: %d bytes is shorter than the 12-byte header" % len(data))
    magic, version, total = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67:
        raise ValueError("not a GLB file: magic 0x%08x (expected 0x46546c67)" % magic)
    if version != 2:
        raise ValueError("glb version %d is not supported (only 2)" % version)
    if total > len(data):
        raise ValueError("glb header declares %d bytes but the file holds %d" % (total, len(data)))
    off = 12
    json_chunk = None
    while off + 8 <= min(total, len(data)):
        clen, ctype = struct.unpack_from("<II", data, off)
        start = off + 8
        if start + clen > len(data):
            raise ValueError("glb chunk at %d is truncated" % off)
        if ctype == 0x4E4F534A:
            json_chunk = data[start:start + clen]
        off = start + clen + ((4 - (clen % 4)) % 4)
    if json_chunk is None:
        raise ValueError("glb has no JSON chunk")
    return json.loads(json_chunk.decode("utf-8"))


def extract_features(path):
    feats = {"parse_ok": False, "parse_error": None}
    try:
        doc = parse_glb_json(path)
    except Exception as e:
        feats["parse_error"] = "%s: %s" % (type(e).__name__, e)
        return feats
    feats["parse_ok"] = True
    feats["asset"] = doc.get("asset", {})
    feats["extensionsUsed"] = doc.get("extensionsUsed", []) or []
    feats["extensionsRequired"] = doc.get("extensionsRequired", []) or []

    images = doc.get("images", []) or []
    mimes = Counter()
    image_records = []
    for im in images:
        mime = im.get("mimeType", "(none)")
        mimes[mime] += 1
        rec = {"mimeType": mime}
        if "uri" in im:
            rec["uri"] = im.get("uri")
        if "bufferView" in im:
            rec["bufferView"] = im.get("bufferView")
        if "name" in im:
            rec["name"] = im.get("name")
        image_records.append(rec)
    feats["images_count"] = len(images)
    feats["images_by_mime"] = dict(sorted(mimes.items()))
    feats["images"] = image_records
    feats["images_external_uri"] = sum(1 for im in images if "uri" in im)

    textures = doc.get("textures", []) or []
    feats["textures_count"] = len(textures)
    feats["samplers_count"] = len(doc.get("samplers", []) or [])

    materials = doc.get("materials", []) or []
    slot_mats = Counter({k: 0 for k in ("baseColor", "metallicRoughness", "normal", "occlusion", "emissive")})
    slot_refs = Counter({k: 0 for k in ("baseColor", "metallicRoughness", "normal", "occlusion", "emissive")})
    alpha_modes = Counter()
    double_sided = 0
    emissive_nonzero = 0
    mat_extensions = Counter()
    for m in materials:
        pbr = m.get("pbrMetallicRoughness", {}) or {}
        slots = {
            "baseColor": "baseColorTexture" in pbr,
            "metallicRoughness": "metallicRoughnessTexture" in pbr,
            "normal": "normalTexture" in m,
            "occlusion": "occlusionTexture" in m,
            "emissive": "emissiveTexture" in m,
        }
        for k, used in slots.items():
            if used:
                slot_mats[k] += 1
                slot_refs[k] += 1
        alpha_modes[m.get("alphaMode", "OPAQUE")] += 1
        if m.get("doubleSided", False):
            double_sided += 1
        ef = m.get("emissiveFactor", [0.0, 0.0, 0.0])
        if any(abs(float(v)) > 1e-12 for v in ef):
            emissive_nonzero += 1
        for ek in (m.get("extensions") or {}).keys():
            mat_extensions[ek] += 1
    feats["materials_count"] = len(materials)
    feats["material_texture_slot_materials"] = dict(slot_mats)
    feats["material_alpha_modes"] = dict(alpha_modes)
    feats["materials_double_sided"] = double_sided
    feats["materials_emissive_nonzero"] = emissive_nonzero
    feats["material_extensions"] = dict(mat_extensions)

    feats["skins_count"] = len(doc.get("skins", []) or [])
    anims = doc.get("animations", []) or []
    feats["animations_count"] = len(anims)
    feats["animation_channels"] = sum(len(a.get("channels", []) or []) for a in anims)
    feats["animation_morph_weight_channels"] = sum(
        1
        for a in anims
        for c in (a.get("channels", []) or [])
        if (c.get("target") or {}).get("path") == "weights"
    )
    feats["cameras_count"] = len(doc.get("cameras", []) or [])

    meshes = doc.get("meshes", []) or []
    prims = 0
    modes = Counter()
    attrs = Counter()
    morph_prims = 0
    morph_targets = 0
    for mesh in meshes:
        for p in mesh.get("primitives", []) or []:
            prims += 1
            modes[str(p.get("mode", 4))] += 1
            for k in (p.get("attributes") or {}).keys():
                attrs[k] += 1
            tg = p.get("targets", []) or []
            if tg:
                morph_prims += 1
                morph_targets += len(tg)
    feats["meshes_count"] = len(meshes)
    feats["primitives_count"] = prims
    feats["primitive_modes"] = dict(modes)
    feats["primitives_non_triangle_mode"] = sum(v for k, v in modes.items() if k != "4")
    feats["attributes"] = dict(attrs)
    feats["morph_primitive_count"] = morph_prims
    feats["morph_targets_total"] = morph_targets
    feats["nodes_count"] = len(doc.get("nodes", []) or [])
    feats["scenes_count"] = len(doc.get("scenes", []) or [])
    feats["scene_node_refs"] = sum(len(s.get("nodes", []) or []) for s in (doc.get("scenes", []) or []))

    accessors = doc.get("accessors", []) or []
    feats["accessors_count"] = len(accessors)
    feats["sparse_accessors_count"] = sum(1 for a in accessors if "sparse" in a)
    buffers = doc.get("buffers", []) or []
    feats["buffers_external_uri"] = sum(1 for b in buffers if "uri" in b)
    feats["buffer_views_count"] = len(doc.get("bufferViews", []) or [])

    bbox = compute_mesh_bbox(doc)
    # auto-fit must account for node TRS scales (e.g. AnimatedMorphCube node scale 100) so the
    # probe's draw scale stays inside hw.kit.draw's 0..1000 range.
    node_scale_max = 1.0
    for n in doc.get("nodes", []) or []:
        sc = n.get("scale")
        if isinstance(sc, list) and len(sc) >= 3:
            for v in sc[:3]:
                try:
                    av = abs(float(v))
                except (TypeError, ValueError):
                    continue
                if av > node_scale_max:
                    node_scale_max = av
    feats["node_scale_max"] = node_scale_max
    feats["bbox_center"] = bbox["center"]
    feats["bbox_extent"] = bbox["extent"]
    feats["bbox_max_extent"] = bbox["max_extent"]
    feats["bbox_primitives"] = bbox["primitive_count"]
    feats["bbox_world_max_extent"] = bbox["max_extent"] * node_scale_max
    feats["fit_scale"] = fit_scale_for(bbox["max_extent"] * node_scale_max)
    return feats


def compute_mesh_bbox(doc):
    """Union of every mesh primitive POSITION accessor min/max (mesh-local, glTF units)."""
    accessors = doc.get("accessors", []) or []
    lo = [float("inf")] * 3
    hi = [float("-inf")] * 3
    prim_count = 0
    for mesh in doc.get("meshes", []) or []:
        for prim in mesh.get("primitives", []) or []:
            attrs = prim.get("attributes") or {}
            pos_idx = attrs.get("POSITION")
            if not isinstance(pos_idx, int) or pos_idx < 0 or pos_idx >= len(accessors):
                continue
            acc = accessors[pos_idx]
            mn = acc.get("min")
            mx = acc.get("max")
            if not (isinstance(mn, list) and isinstance(mx, list) and len(mn) >= 3 and len(mx) >= 3):
                continue
            try:
                vals_lo = [float(mn[i]) for i in range(3)]
                vals_hi = [float(mx[i]) for i in range(3)]
            except (TypeError, ValueError):
                continue
            for i in range(3):
                if vals_lo[i] < lo[i]:
                    lo[i] = vals_lo[i]
                if vals_hi[i] > hi[i]:
                    hi[i] = vals_hi[i]
            prim_count += 1
    if prim_count == 0:
        return {"center": [0.0, 0.0, 0.0], "extent": [0.0, 0.0, 0.0],
                "max_extent": 0.0, "primitive_count": 0}
    center = [(lo[i] + hi[i]) * 0.5 for i in range(3)]
    extent = [hi[i] - lo[i] for i in range(3)]
    return {
        "center": center,
        "extent": extent,
        "max_extent": max(extent),
        "primitive_count": prim_count,
    }


def fit_scale_for(max_extent):
    return 1.6 / max(float(max_extent), 1e-6)


SCENE_TEMPLATE = r'''const W = params.width;
const H = params.height;
const S = __S__;
const CX = __CX__;
const CY = __CY__;
const CZ = __CZ__;
const cv = hw.canvas(W, H, [0.03, 0.04, 0.06, 1.0]);
const model = hw.kit.gltf("run/gltf_probe/samples/__NAME__.glb");
if (!model.nodes.length) throw new Error("PROBE_EMPTY_NODES: model.nodes is empty");
const cam = hw.kit.camera({ fov: 50, pos: [CX * S, CY * S, CZ * S + 3.2], lookAt: [CX * S, CY * S, CZ * S] });
hw.kit.light({ dir: [0.35, 0.55, 0.75], color: [1, 1, 1], intensity: 1, ambient: 0.3 });
let drawn = 0;
for (const n of model.nodes) {
  hw.kit.draw(cv, { mesh:n.mesh, camera:cam, pos:[n.pos[0]*S, n.pos[1]*S, n.pos[2]*S], rot:n.rot, scale:n.scale*S });
  drawn += 1;
}
console.log("PROBE_MODEL path=" + model.path + " bytes=" + model.bytes + " prims=" + model.prims.length +
  " nodes=" + model.nodes.length + " animations=" + model.animations.length +
  " duration=" + model.duration + " fit_scale=" + S + " center=" + CX + "," + CY + "," + CZ +
  " nodes_drawn=" + drawn);
const info = hw.renderFramePng(cv, "frame_%04d.png");
console.log("PROBE_FRAME ok=" + info.ok + " center=" + info.center.join(",") +
  " expected=" + info.expected.join(",") + " corner=" + info.corner.join(",") +
  " nodes_drawn=" + drawn);
if (!info.ok) {
  throw new Error("PROBE_PIXEL_SELF_CHECK failed center=" + info.center.join(",") +
    " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
}
'''


def _js_num(v):
    return repr(float(v))


def scene_for(name, framing):
    center = framing.get("bbox_center") or framing.get("center") or [0.0, 0.0, 0.0]
    scale = framing.get("fit_scale")
    if scale is None:
        scale = fit_scale_for(framing.get("bbox_max_extent") or 0.0)
    return (
        SCENE_TEMPLATE.replace("__NAME__", name)
        .replace("__S__", _js_num(scale))
        .replace("__CX__", _js_num(center[0]))
        .replace("__CY__", _js_num(center[1]))
        .replace("__CZ__", _js_num(center[2]))
    )


def daemon_call(sock, req, timeout=30.0):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect(str(sock))
        payload = json.dumps(req, ensure_ascii=False).encode("utf-8") + b"\n"
        s.sendall(payload)
        buf = b""
        while b"\n" not in buf:
            chunk = s.recv(65536)
            if not chunk:
                break
            buf += chunk
        if not buf.strip():
            raise RuntimeError("empty response (daemon closed the connection)")
        line = buf.split(b"\n", 1)[0].decode("utf-8")
        return json.loads(line)
    finally:
        s.close()


def build_daemon(log):
    log("BUILD cargo build --release --bins --examples (cwd=%s)" % STAGE3)
    p = subprocess.run(
        ["cargo", "build", "--release", "--bins", "--examples"],
        cwd=str(STAGE3),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=300,
    )
    lines = p.stdout.splitlines()
    if lines:
        log("BUILD last: " + lines[-1])
    if p.returncode != 0:
        log("BUILD FAIL exit=%d" % p.returncode)
        for line in lines[-30:]:
            log("BUILD  " + line)
        return False
    return True


def start_daemon(log):
    PROBE_DIR.mkdir(parents=True, exist_ok=True)
    if DAEMON_ROOT.exists():
        shutil.rmtree(DAEMON_ROOT)
    DAEMON_ROOT.mkdir(parents=True, exist_ok=True)
    try:
        if SOCK_PATH.exists():
            SOCK_PATH.unlink()
    except OSError:
        pass
    dlog = open(DAEMON_LOG, "w", encoding="utf-8")
    proc = subprocess.Popen(
        [str(HWAROD), "daemon", "--root", str(DAEMON_ROOT), "--sock", str(SOCK_PATH)],
        cwd=str(STAGE3),
        stdout=dlog,
        stderr=subprocess.STDOUT,
    )
    log("DAEMON start pid=%d root=%s sock=%s" % (proc.pid, DAEMON_ROOT, SOCK_PATH))
    ready = False
    deadline = time.time() + 20.0
    while time.time() < deadline:
        if proc.poll() is not None:
            break
        try:
            r = daemon_call(SOCK_PATH, {"op": "ping"}, timeout=2.0)
            if r.get("ok"):
                ready = True
                break
        except Exception:
            time.sleep(0.1)
    if not ready:
        log("DAEMON not ready (exit=%r)" % proc.poll())
        try:
            dlog.close()
        except Exception:
            pass
        try:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=5)
        except Exception:
            pass
        return None, None, dlog
    log("DAEMON ready")
    return proc, dlog, dlog


def stop_daemon(proc, dlog, log):
    if proc is not None:
        try:
            if proc.poll() is None:
                try:
                    daemon_call(SOCK_PATH, {"op": "shutdown"}, timeout=10.0)
                except Exception as e:
                    log("DAEMON shutdown call error: %s" % e)
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=5)
            log("DAEMON stopped exit=%r" % proc.returncode)
        finally:
            try:
                if SOCK_PATH.exists():
                    SOCK_PATH.unlink()
                    log("DAEMON socket removed")
            except OSError as e:
                log("DAEMON socket removal failed: %s" % e)
    if dlog is not None:
        try:
            dlog.close()
        except Exception:
            pass


def probe_model(sock, name, features, log):
    res = {
        "scene_submitted": False,
        "session_id": None,
        "job_id": None,
        "job_status": None,
        "error": None,
        "error_core": None,
        "render_ok": False,
        "artifacts_dir": None,
        "frame_png": None,
        "frame_png_bytes": 0,
        "result_json": None,
        "result_status": None,
        "mp4": None,
        "mp4_bytes": 0,
        "js_log": [],
    }
    try:
        scene = scene_for(name, features or {})
        req = {
            "op": "create_session",
            "script": scene,
            "seed": SEED,
            "params": {"width": W, "height": H, "frames": FRAMES, "fps": 24},
        }
        cr = daemon_call(sock, req, timeout=30.0)
        if not cr.get("ok"):
            res["error"] = "create_session rejected: " + json.dumps(cr, ensure_ascii=False, sort_keys=True)
            log("PROBE %s CREATE_FAIL %s" % (name, res["error"]))
            return res
        sid = cr.get("session_id")
        res["session_id"] = sid
        sr = daemon_call(sock, {"op": "submit", "session_id": sid}, timeout=30.0)
        if not sr.get("ok"):
            res["error"] = "submit rejected: " + json.dumps(sr, ensure_ascii=False, sort_keys=True)
            log("PROBE %s SUBMIT_FAIL %s" % (name, res["error"]))
            return res
        jid = sr.get("job_id")
        res["job_id"] = jid
        res["scene_submitted"] = True
        log("PROBE %s session=%s job=%s submitted" % (name, sid, jid))
        deadline = time.time() + 60.0
        job = None
        while time.time() < deadline:
            st = daemon_call(sock, {"op": "status", "job_id": jid}, timeout=30.0)
            if not st.get("ok"):
                res["error"] = "status rejected: " + json.dumps(st, ensure_ascii=False, sort_keys=True)
                log("PROBE %s STATUS_FAIL %s" % (name, res["error"]))
                return res
            job = st.get("job") or {}
            state = job.get("status")
            if state in ("done", "failed", "canceled"):
                break
            time.sleep(0.1)
        if job is None:
            res["error"] = "probe timeout before status"
            log("PROBE %s TIMEOUT" % name)
            return res
        state = job.get("status")
        res["job_status"] = state
        if state != "done":
            res["error"] = job.get("error")
            res["error_core"] = extract_error_core(res["error"])
            log("PROBE %s status=%s error=%s" % (name, state, res["error"]))
            if res["error_core"]:
                log("PROBE %s error_core=%s" % (name, res["error_core"]))
            return res
        log("PROBE %s status=done frames_done=%s elapsed_ms=%s" % (name, job.get("frames_done"), job.get("elapsed_ms")))
        rr = daemon_call(sock, {"op": "result", "job_id": jid}, timeout=30.0)
        if rr.get("ok"):
            rjob = rr.get("job") or {}
            res["mp4"] = rjob.get("mp4")
            res["mp4_bytes"] = rjob.get("mp4_bytes") or 0
            res["result_json"] = rjob.get("result_json")
        art = DAEMON_ROOT / "artifacts" / str(jid)
        res["artifacts_dir"] = str(art)
        png = art / "frame_0000.png"
        if png.exists():
            res["frame_png"] = str(png)
            res["frame_png_bytes"] = png.stat().st_size
        rj = art / "result.json"
        if rj.exists():
            try:
                rd = json.loads(rj.read_text(encoding="utf-8"))
                res["result_status"] = rd.get("status")
                res["js_log"] = rd.get("js_log") or []
            except Exception as e:
                res["error"] = "result.json read failed: %s: %s" % (type(e).__name__, e)
        res["render_ok"] = bool(state == "done" and res["frame_png_bytes"] > 0 and res["result_status"] == "done")
        log(
            "PROBE %s render_ok=%s png_bytes=%d result_status=%s mp4_bytes=%s"
            % (name, res["render_ok"], res["frame_png_bytes"], res["result_status"], res["mp4_bytes"])
        )
        if res["frame_png"]:
            log("PROBE %s frame_png=%s" % (name, res["frame_png"]))
        for line in res["js_log"]:
            log("PROBE %s js_log: %s" % (name, line))
        return res
    except Exception as e:
        res["error"] = "%s: %s" % (type(e).__name__, e)
        log("PROBE %s EXCEPTION %s" % (name, res["error"]))
        return res


def extract_error_core(error):
    if not error:
        return None
    m = re.search(r'Error:\s*(.*?)(?:\\n|", location:)', str(error))
    if m:
        return m.group(1).strip()
    return str(error).split("\n", 1)[0].strip()


def classify_failure(error, features=None):
    if not error:
        return None
    e = error
    low = e.lower()
    features = features or {}
    if "extensions" in low:
        return "extensions"
    if "skins" in low:
        return "skins"
    if "cameras" in low:
        return "cameras"
    if "image/jpeg" in low or "jpeg" in low:
        return "JPEG image"
    if "image/webp" in low or "webp" in low:
        return "WebP image"
    if "alphamode" in low:
        return "alphaMode"
    if "metallicroughness" in low:
        return "metallicRoughness texture"
    if "occlusion" in low:
        return "occlusion texture"
    if "normal" in low and "texture" in low:
        return "normal texture"
    if "emissivetexture" in low or "emissive texture" in low:
        return "emissive texture"
    if "emissivefactor" in low:
        return "emissiveFactor"
    if "morph" in low or "targets" in low or "weights" in low:
        return "morph targets/weights"
    if ("scalar" in low and "output accessor" in low and "vec3" in low) and (
        features.get("animation_morph_weight_channels", 0) > 0
        or features.get("morph_targets_total", 0) > 0
    ):
        return "morph targets/weights"
    if "sparse" in low:
        return "sparse accessor"
    if "external" in low or "uri" in low:
        return "external buffer/image URI"
    if "mode" in low:
        return "primitive mode"
    if "texture_budget" in low:
        return "texture budget"
    if "node" in low or "transform" in low or "scale" in low:
        return "node transform/scale"
    return "other"


def main():
    ap = argparse.ArgumentParser(description="Probe Khronos glTF sample coverage against hwarod")
    ap.add_argument("--download", action="store_true", help="force re-download even if cached")
    ap.add_argument("--no-build", action="store_true", help="skip cargo build (assume release binary exists)")
    args = ap.parse_args()

    PROBE_DIR.mkdir(parents=True, exist_ok=True)
    log = TeeLog(PROBE_LOG)
    log("== glTF coverage probe date=%s stage3=%s" % (datetime.date.today().isoformat(), STAGE3))
    source = fetch_main_sha(log)

    if not args.no_build:
        if not build_daemon(log):
            log("RESULT FAIL build")
            log.close()
            return 1
    if not HWAROD.exists():
        log("ERROR hwarod binary missing: %s" % HWAROD)
        log("RESULT FAIL missing binary")
        log.close()
        return 1

    samples = []
    for name in SAMPLE_NAMES:
        path, url, state = download_sample(name, args.download, log)
        rec = {
            "name": name,
            "url": url,
            "file": str(path) if path else None,
            "download": state,
            "bytes": path.stat().st_size if (path and path.exists()) else 0,
            "md5": md5_file(path) if (path and path.exists()) else None,
            "features": extract_features(path) if (path and path.exists()) else {
                "parse_ok": False, "parse_error": "file missing",
            },
            "probe": None,
            "failure_class": None,
        }
        if rec["features"].get("parse_ok"):
            f = rec["features"]
            log(
                "FEATURES %s bytes=%d md5=%s images=%d mimes=%s textures=%d materials=%d slots=%s "
                "alpha=%s doubleSided=%d extUsed=%s extReq=%s skins=%d anims=%d morphPrims=%d "
                "morphTargets=%d cameras=%d prims=%d modes=%s sparse=%d extent=%s fit_scale=%s center=%s"
                % (
                    name, rec["bytes"], rec["md5"], f["images_count"], f["images_by_mime"],
                    f["textures_count"], f["materials_count"], f["material_texture_slot_materials"],
                    f["material_alpha_modes"], f["materials_double_sided"],
                    f["extensionsUsed"], f["extensionsRequired"], f["skins_count"],
                    f["animations_count"], f["morph_primitive_count"], f["morph_targets_total"],
                    f["cameras_count"], f["primitives_count"], f["primitive_modes"],
                    f["sparse_accessors_count"], f.get("bbox_extent"), f.get("fit_scale"),
                    f.get("bbox_center"),
                )
            )
        else:
            log("FEATURES %s parse_ok=False error=%s" % (name, rec["features"].get("parse_error")))
        samples.append(rec)

    proc, dlog, _ = start_daemon(log)
    if proc is None:
        log("RESULT FAIL daemon did not start")
        log.close()
        return 1
    try:
        for rec in samples:
            if rec["file"] and Path(rec["file"]).exists():
                rec["probe"] = probe_model(SOCK_PATH, rec["name"], rec.get("features"), log)
                rec["failure_class"] = classify_failure(rec["probe"].get("error"), rec.get("features"))
            else:
                rec["probe"] = {
                    "scene_submitted": False, "job_status": None,
                    "error": "sample file missing (download failed)", "render_ok": False,
                    "frame_png_bytes": 0, "result_status": None,
                }
                rec["failure_class"] = "download failed"
    finally:
        stop_daemon(proc, dlog, log)

    n = len(samples)
    passed = [r["name"] for r in samples if (r.get("probe") or {}).get("render_ok")]
    failed = [r["name"] for r in samples if not (r.get("probe") or {}).get("render_ok")]

    axis = {
        "images_by_mime": {},
        "images_total_by_mime": {},
        "material_slot_totals": {
            "baseColor": 0, "metallicRoughness": 0, "normal": 0, "occlusion": 0, "emissive": 0,
        },
        "baseColorTexture_materials": 0,
        "metallicRoughnessTexture_materials": 0,
        "normalTexture_materials": 0,
        "occlusionTexture_materials": 0,
        "emissiveTexture_materials": 0,
        "any_material_texture": 0,
        "alphaMode_non_opaque": 0,
        "alphaMode_MASK": 0,
        "alphaMode_BLEND": 0,
        "doubleSided": 0,
        "extensionsUsed": 0,
        "extensionsRequired": 0,
        "skins": 0,
        "animations": 0,
        "morph_targets": 0,
        "cameras": 0,
        "sparse_accessors": 0,
        "non_triangle_mode": 0,
        "emissiveFactor_nonzero": 0,
        "external_uri": 0,
    }
    for r in samples:
        f = r.get("features") or {}
        if not f.get("parse_ok"):
            continue
        for mime, cnt in (f.get("images_by_mime") or {}).items():
            axis["images_by_mime"][mime] = axis["images_by_mime"].get(mime, 0) + 1
            axis["images_total_by_mime"][mime] = axis["images_total_by_mime"].get(mime, 0) + int(cnt)
        slots = f.get("material_texture_slot_materials") or {}
        for sk in ("baseColor", "metallicRoughness", "normal", "occlusion", "emissive"):
            axis["material_slot_totals"][sk] += int(slots.get(sk, 0))
        if slots.get("baseColor", 0) > 0:
            axis["baseColorTexture_materials"] += 1
        if slots.get("metallicRoughness", 0) > 0:
            axis["metallicRoughnessTexture_materials"] += 1
        if slots.get("normal", 0) > 0:
            axis["normalTexture_materials"] += 1
        if slots.get("occlusion", 0) > 0:
            axis["occlusionTexture_materials"] += 1
        if slots.get("emissive", 0) > 0:
            axis["emissiveTexture_materials"] += 1
        if any(slots.get(k, 0) > 0 for k in ("baseColor", "metallicRoughness", "normal", "occlusion", "emissive")):
            axis["any_material_texture"] += 1
        am = f.get("material_alpha_modes") or {}
        if am.get("MASK", 0) > 0:
            axis["alphaMode_MASK"] += 1
        if am.get("BLEND", 0) > 0:
            axis["alphaMode_BLEND"] += 1
        if am.get("MASK", 0) > 0 or am.get("BLEND", 0) > 0:
            axis["alphaMode_non_opaque"] += 1
        if f.get("materials_double_sided", 0) > 0:
            axis["doubleSided"] += 1
        if f.get("materials_emissive_nonzero", 0) > 0:
            axis["emissiveFactor_nonzero"] += 1
        if f.get("extensionsUsed"):
            axis["extensionsUsed"] += 1
        if f.get("extensionsRequired"):
            axis["extensionsRequired"] += 1
        if f.get("skins_count", 0) > 0:
            axis["skins"] += 1
        if f.get("animations_count", 0) > 0:
            axis["animations"] += 1
        if f.get("morph_targets_total", 0) > 0:
            axis["morph_targets"] += 1
        if f.get("cameras_count", 0) > 0:
            axis["cameras"] += 1
        if f.get("sparse_accessors_count", 0) > 0:
            axis["sparse_accessors"] += 1
        if f.get("primitives_non_triangle_mode", 0) > 0:
            axis["non_triangle_mode"] += 1
        if f.get("images_external_uri", 0) > 0 or f.get("buffers_external_uri", 0) > 0:
            axis["external_uri"] += 1

    failure_classes = Counter(r["failure_class"] for r in samples if r.get("failure_class"))
    coverage = {
        "date": datetime.date.today().isoformat(),
        "source": {
            "repo_url": REPO_URL,
            "raw_base": RAW_BASE,
            "main_commit_sha": source.get("sha"),
            "main_commit_date": source.get("date"),
            "main_sha_error": source.get("error"),
        },
        "probe": {
            "hwarod": str(HWAROD),
            "daemon_root": str(DAEMON_ROOT),
            "sock": str(SOCK_PATH),
            "width": W,
            "height": H,
            "frames": FRAMES,
            "scene": "hw.canvas + hw.kit.gltf(run/gltf_probe/samples/<Name>.glb) + all nodes drawn with auto-fit scale/center + 1 frame",
        },
        "samples": samples,
        "summary": {
            "total": n,
            "render_ok": len(passed),
            "passed": passed,
            "failed": failed,
            "failure_classes": dict(sorted(failure_classes.items())),
            "axes_sample_counts": axis,
        },
    }
    COVERAGE_JSON.write_text(json.dumps(coverage, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    log("")
    log("== SUMMARY total=%d render_ok=%d failed=%d" % (n, len(passed), len(failed)))
    log("PASSED %s" % ",".join(passed))
    log("FAILED %s" % ",".join(failed))
    log("FAILURE_CLASSES %s" % json.dumps(dict(sorted(failure_classes.items())), ensure_ascii=False))
    log("AXES %s" % json.dumps(axis, ensure_ascii=False, sort_keys=True))
    for r in samples:
        p = r.get("probe") or {}
        log(
            "ROW %s bytes=%s md5=%s render_ok=%s status=%s png_bytes=%s result_status=%s error=%s"
            % (
                r["name"], r["bytes"], r["md5"], p.get("render_ok"), p.get("job_status"),
                p.get("frame_png_bytes"), p.get("result_status"),
                json.dumps(p.get("error"), ensure_ascii=False),
            )
        )
    log("")
    log("JSON_SUMMARY " + json.dumps({
        "date": coverage["date"],
        "source": coverage["source"],
        "summary": coverage["summary"],
        "rows": [
            {
                "name": r["name"],
                "bytes": r["bytes"],
                "md5": r["md5"],
                "render_ok": (r.get("probe") or {}).get("render_ok"),
                "job_status": (r.get("probe") or {}).get("job_status"),
                "error": (r.get("probe") or {}).get("error"),
                "error_core": (r.get("probe") or {}).get("error_core"),
                "failure_class": r.get("failure_class"),
            }
            for r in samples
        ],
    }, ensure_ascii=False, indent=2))
    log("WROTE %s" % COVERAGE_JSON)
    log("WROTE %s" % PROBE_LOG)
    log.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
