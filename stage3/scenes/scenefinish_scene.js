// Stage 5 scene: the scene-finish units, one frame per opt-in step.
//
//   t=0  default material   - no specular/shininess at all (the pre-S5 reference frame)
//   t=1  specular: 0        - the same frame, opted out explicitly: must be md5-identical to t=0
//   t=2  specular: 0.8      - the highlight appears on the sphere
//   t=3  specular: 0.8, light moved - the highlight travels, the dark side stays put
//
//   unit S5-B (HDR finish: exposure / tonemap / bloom), appended behind S5-A so t=0..3 keep
//   their meaning:
//   t=4  no postFX          - the opt-out reference: grey box, legacy 8-bit path
//   t=5  postFX(cv, {})     - the same frame through the prelude defaults: md5-identical to t=4
//   t=6  exposure 1         - grey box (base 0.4, lit to exactly 0.4) on the 8-bit path
//   t=7  exposure 2         - the same box, x2: 0.8 -> ~204, the analytic mirror checks it
//   t=8  tonemap reinhard   - box base 4.0 (k=1): 4/5 = 0.8 -> ~204 instead of a 255 clip
//   t=9  tonemap none       - the same 4.0 clips to 255: reihard is doing the compression
//   t=10 tonemap aces       - ACES(4) ~ 0.973 -> ~248, distinct from reinhard
//   t=11 bloom 0            - a 1.0+1.0 emissive box (rgb 2.0) on a dark clear, reinhard only
//   t=12 bloom 1            - the same frame + bloom: a halo lifts the pixels just outside the
//                             silhouette while the far corner stays at the clear colour
//
//   unit S5-C (directional shadows: 1024x1024 Depth32Float map + 3x3 PCF), appended behind S5-B
//   so t=0..12 keep their meaning:
//   t=13 shadow omitted     - a lit floor with a floating box, no shadow: the off reference
//   t=14 shadow: true       - the box drops a shadow on the floor (strength 1, bias 0.002)
//   t=15 shadow: {strength: 0.5} - the same shadow, half strength
//   t=16 shadow: true, light moved - the shadow mask travels with the light
//   t=17 shadow: false      - explicit opt-out: must be md5-identical to t=13
//   t=18 light state round trip - hw.kit.light({shadow:true}) then hw.kit.light(L): md5 == t=14
//   t=19 specular + shadow + HDR(reinhard) + bloom - the combination frame (self-check waiver)
//
// kit only (no hw.tri / hw.reset), one canvas at params.width x params.height, one frame per step.
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.02, 0.02, 0.04, 1.0];

const cv = hw.canvas(W, H, CLEAR);

// a sphere to carry the highlight, and a floor so the frame is a scene and not a floating ball
const sph = hw.kit.mesh({ geom: hw.kit.primitives.sphere(0.8, 24) });
const floor = hw.kit.mesh({ geom: hw.kit.primitives.plane(6, 6) });
// S5-B: a box facing the camera with the light straight on (+z), so the front face carries
// base * light * k with k = 0.25 + 0.75 * 1 * 1 = exactly 1.0 and the analytic mirror is exact.
const box = hw.kit.mesh({ geom: hw.kit.primitives.box(1, 1, 1) });

const cam = hw.kit.camera({ fov: 50, pos: [0, 0.55, 3.1], lookAt: [0, 0, 0] });
const camB = hw.kit.camera({ fov: 50, pos: [0, 0, 3], lookAt: [0, 0, 0] });

// S5-C: a 4x4 floor with a box floating over it, seen from slightly above so the shadow lands on
// the visible floor and the lit floor beside it stays in frame. The floor's material is bright
// enough that ambient-only (the shadowed value) and lit stay far apart in 8 bits.
const sfloor = hw.kit.mesh({ geom: hw.kit.primitives.plane(4, 4) });
const sbox = hw.kit.mesh({ geom: hw.kit.primitives.box(1, 1, 1) });
const camC = hw.kit.camera({ fov: 50, pos: [0, 2.8, 5.0], lookAt: [0, 0.1, 0] });
// light comes from the upper front left; LIGHT_D mirrors it from the right so the shadow travels
const LIGHT_C = [-0.4, 0.8, 0.45];
const LIGHT_D = [0.55, 0.70, 0.45];
const SFLOOR = [0.6, 0.62, 0.66];
const SBOX = [0.95, 0.55, 0.3];
const SBOX_HOT = [2, 2, 2];

// the light comes from the upper front left, so the highlight sits up-left of the sphere centre and
// the lower right of the ball keeps only the ambient term (the dark area the smoke samples)
const LIGHT_A = [-0.35, 0.80, 0.50];
const LIGHT_B = [-0.85, 0.30, 0.45];

// a mid-dark base keeps the highlight under the 8-bit ceiling at specular 0.8 (no clipped plateau)
const BASE = [0.35, 0.36, 0.38];
const FLOOR = [0.20, 0.22, 0.26];

// S5-B material colours. GREY is the exposure probe, BRIGHT carries a >1 value into the HDR target
// and EMIT adds emissive so the box sums to 2.0 under the straight-on light (the bloom probe).
const GREY = [0.4, 0.4, 0.4];
const BRIGHT = [4, 4, 4];
const EMIT = [1, 1, 1];

// the floor never takes the highlight: its material is set once, before the loop. Kit draws are
// per frame, so the floor is drawn inside the loop right below.
hw.kit.material({ mesh: floor, color: FLOOR, emissive: 0 });

// one entry per frame. specular/shininess undefined means "the field is not written at all".
const STEPS = [
  { unit: "S5-A", note: "default", specular: undefined, shininess: undefined, light: LIGHT_A },
  { unit: "S5-A", note: "specular=0", specular: 0, shininess: 32, light: LIGHT_A },
  { unit: "S5-A", note: "specular on", specular: 0.8, shininess: 32, light: LIGHT_A },
  { unit: "S5-A", note: "light moved", specular: 0.8, shininess: 32, light: LIGHT_B },
  { unit: "S5-B", note: "no postFX", base: GREY, emissive: 0, fx: null },
  { unit: "S5-B", note: "postFX default", base: GREY, emissive: 0, fx: {} },
  { unit: "S5-B", note: "exposure 1", base: GREY, emissive: 0, fx: { exposure: 1 } },
  { unit: "S5-B", note: "exposure 2", base: GREY, emissive: 0, fx: { exposure: 2 } },
  { unit: "S5-B", note: "reinhard", base: BRIGHT, emissive: 0, fx: { tonemap: "reinhard" } },
  { unit: "S5-B", note: "no tonemap", base: BRIGHT, emissive: 0, fx: { tonemap: "none" } },
  { unit: "S5-B", note: "aces", base: BRIGHT, emissive: 0, fx: { tonemap: "aces" } },
  { unit: "S5-B", note: "bloom 0", base: EMIT, emissive: 1, fx: { tonemap: "reinhard", bloom: 0, bloomThreshold: 1 } },
  { unit: "S5-B", note: "bloom 1", base: EMIT, emissive: 1, fx: { tonemap: "reinhard", bloom: 1, bloomThreshold: 1 } },
  { unit: "S5-C", note: "shadow off", dir: LIGHT_C, shadow: undefined },
  { unit: "S5-C", note: "shadow on", dir: LIGHT_C, shadow: true },
  { unit: "S5-C", note: "strength 0.5", dir: LIGHT_C, shadow: { strength: 0.5 } },
  { unit: "S5-C", note: "light moved", dir: LIGHT_D, shadow: true },
  { unit: "S5-C", note: "shadow false", dir: LIGHT_C, shadow: false },
  { unit: "S5-C", note: "light state round trip", dir: LIGHT_C, shadow: true, roundtrip: true },
  { unit: "S5-C", note: "spec+shadow+hdr+bloom", dir: LIGHT_C, shadow: true, specular: 0.8,
    box: SBOX_HOT, emissive: 0.5, fx: { tonemap: "reinhard", bloom: 1, bloomThreshold: 1 } }
];

// The S5-B frames all use the same straight-on light and one box, so every difference between
// them is the postFX setting and nothing else. fx === null means "do not call postFX at all"
// (t=4: the legacy reference); {} means "call it with the prelude defaults" (t=5).
// S5-C: one floor + one floating box, light from s.dir. fx is always set explicitly ({} on the pure
// shadow frames) so the S5-B HDR state of t=12 cannot leak into a frame whose arithmetic the smoke
// checks in 8 bits. roundtrip re-pushes the returned light state, which is the state-carrying path.
function drawS5C(s) {
  hw.kit.postFX(cv, s.fx || {});
  const opts = { dir: s.dir, color: [1, 1, 1], intensity: 1, ambient: 0.25 };
  if (s.shadow !== undefined) opts.shadow = s.shadow;
  const L = hw.kit.light(opts);
  if (s.roundtrip) hw.kit.light(L);
  hw.kit.material({ mesh: sfloor, color: SFLOOR, emissive: 0 });
  const mbox = { mesh: sbox, color: s.box || SBOX, emissive: s.emissive || 0 };
  if (s.specular !== undefined) mbox.specular = s.specular;
  hw.kit.material(mbox);
  hw.kit.draw(cv, { mesh: sfloor, camera: camC, pos: [0, 0, 0] });
  hw.kit.draw(cv, { mesh: sbox, camera: camC, pos: [0, 1.1, 0] });
  return L;
}

function drawS5B(s) {
  hw.kit.light({ dir: [0, 0, 1], color: [1, 1, 1], intensity: 1, ambient: 0.25 });
  hw.kit.material({ mesh: box, color: s.base, emissive: s.emissive });
  hw.kit.draw(cv, { mesh: box, camera: camB, pos: [0, 0, 0] });
  if (s.fx) hw.kit.postFX(cv, s.fx);
}

for (let t = 0; t < N; t++) {
  const s = STEPS[t % STEPS.length];
  hw.kit.tick(t);
  let extra;
  if (s.unit === "S5-B") {
    drawS5B(s);
    const keys = s.fx ? Object.keys(s.fx).sort() : [];
    extra = " fx=" + (s.fx ? "{" + keys.map(function (k) { return k + ":" + String(s.fx[k]); }).join(",") + "}" : "none") +
      " base=" + s.base.join(",") + " emissive=" + s.emissive;
  } else if (s.unit === "S5-C") {
    const L = drawS5C(s);
    // the effective light state, read back from hw.kit.light, so the smoke computes its expected
    // pixel from the same numbers the shader received instead of a constant copied from here
    const keys = s.fx ? Object.keys(s.fx).sort() : [];
    extra = " shadow=" + (L.shadow.on ? "on" : "off") + " strength=" + L.shadow.strength +
      " bias=" + L.shadow.bias + " dir=" + L.dir.join(",") + " ambient=" + L.ambient +
      " intensity=" + L.intensity + " color=" + L.color.join(",") + " base=" + SFLOOR.join(",") +
      " fx=" + (s.fx ? "{" + keys.map(function (k) { return k + ":" + String(s.fx[k]); }).join(",") + "}" : "none");
  } else {
    hw.kit.light({ dir: s.light, color: [1, 1, 1], intensity: 1, ambient: 0.25 });
    const mat = { mesh: sph, color: BASE, emissive: 0 };
    if (s.specular !== undefined) mat.specular = s.specular;
    if (s.shininess !== undefined) mat.shininess = s.shininess;
    hw.kit.material(mat);
    hw.kit.draw(cv, { mesh: floor, camera: cam, pos: [0, -0.8, 0] });
    hw.kit.draw(cv, { mesh: sph, camera: cam });
    extra = " specular=" + (s.specular === undefined ? "default" : String(s.specular)) +
      " shininess=" + (s.shininess === undefined ? "default" : String(s.shininess)) +
      " dir=" + s.light.join(",");
  }
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("SCENEFINISH t=" + t + " unit=" + s.unit + " note=" + s.note + extra +
    " center=" + info.center.join(","));
}
console.log("scenefinish scene done frames=" + N + " sphere=" + sph + " floor=" + floor + " box=" + box + " cam=" + cam + " camB=" + camB + " sfloor=" + sfloor + " sbox=" + sbox + " camC=" + camC);
