import { bakeTextures } from './textures.js';
try {
  const { packs, info } = await bakeTextures((m) => console.log(m));
  const out = {};
  for (const [k, v] of Object.entries(packs)) {
    let sum = 0; for (let i = 0; i < v.data.length; i += 97) sum = (sum + v.data[i]) % 1000000007;
    out[k] = { bytes: v.data.length, checksum: sum };
  }
  window.__texResult = { ok: true, info, out, hasGPU: !!navigator.gpu };
} catch (e) {
  window.__texResult = { ok: false, error: String(e && e.stack || e), hasGPU: !!navigator.gpu };
}
