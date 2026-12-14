// Stage 4 S4-B scene: the three opt-in texture features, one frame each. Every texture call here
// is either the historic shape ("path") or adds one option, so the default path stays untouched.
//   frame 0: mip off  - a 512px noise field minified into ~64px, straight from level 0 (aliases)
//   frame 1: mip on   - the same texture with a full mip chain and trilinear sampling
//   frame 2: sRGB off - the 64px checker as Rgba8Unorm (historic)
//   frame 3: sRGB on  - the same file as Rgba8UnormSrgb (linearly decoded, so darker)
//   frame 4: detail   - base * detail, detail sampled at uv*2 with repeat
//   frame 5: mip+srgb - both flags at once: the sRGB mip blit path (levels built through the sRGB
//                       pipeline, so every level stays Rgba8UnormSrgb and filters in linear light)
//   frame 6: srgb base + detail - an sRGB base times a unorm detail (the linear/unorm mix)
// The smoke decodes these frames and asserts on the numbers; the host logs one TEXTURE line per
// upload (mip_levels / format / bytes) and those land in result.json's js_log.
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.02, 0.02, 0.04, 1.0];

const cv = hw.canvas(W, H, CLEAR);

const texBigPlain = hw.kit.texture("assets/tex_hf512.png");
const texBigMip = hw.kit.texture("assets/tex_hf512.png", { mip: true });
const texPlain = hw.kit.texture("assets/tex_checker.png");
const texSrgb = hw.kit.texture("assets/tex_checker.png", { srgb: true });
const texBigMipSrgb = hw.kit.texture("assets/tex_hf512.png", { mip: true, srgb: true });

const plane = hw.kit.mesh({ shape: "plane", size: 1 });
const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 3], lookAt: [0, 0, 0] });
// one flat face, so the lambert term is constant: any brightness change is the texture's
hw.kit.light({ dir: [0.1, 0.3, 0.95], color: [1, 1, 1], intensity: 1, ambient: 0.5 });

const ROT = [Math.PI / 2, 0, 0]; // plane normal +Y -> +Z: square on to the camera
const steps = [
  { scale: 0.75, tex: texBigPlain, detail: undefined, note: "mip=off" },
  { scale: 0.75, tex: texBigMip, detail: undefined, note: "mip=on" },
  { scale: 1.6, tex: texPlain, detail: undefined, note: "srgb=off" },
  { scale: 1.6, tex: texSrgb, detail: undefined, note: "srgb=on" },
  { scale: 1.6, tex: texPlain, detail: texPlain, note: "detail" },
  { scale: 0.75, tex: texBigMipSrgb, detail: undefined, note: "mip=on srgb=on" },
  { scale: 1.6, tex: texSrgb, detail: texPlain, note: "srgb base + detail" }
];

for (let t = 0; t < N; t++) {
  const s = steps[t % steps.length];
  hw.kit.tick(t);
  hw.kit.material({ mesh: plane, color: [1, 1, 1], emissive: 0, texture: s.tex, detail: s.detail });
  hw.kit.draw(cv, { mesh: plane, camera: cam, rot: ROT, scale: s.scale });
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " corner=" + info.corner.join(","));
  }
  console.log("MULTITEX t=" + t + " " + s.note + " scale=" + s.scale +
    " center=" + info.center.join(","));
}
console.log("multitex scene done frames=" + N + " textures=" +
  [texBigPlain, texBigMip, texPlain, texSrgb, texBigMipSrgb].join(",") + " plane=" + plane);
