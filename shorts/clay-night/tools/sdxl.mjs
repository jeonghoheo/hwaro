#!/usr/bin/env node
// tools/sdxl.mjs — ComfyUI + Draw Things 확장(gRPC)으로 로컬 SDXL 1장 생성 (0원)
// usage: node tools/sdxl.mjs --out <png> --prompt "<text>" [--neg "<text>"] [--w 1024 --h 1024 --steps 20 --seed 1] [--prefix claynight]
import { writeFile, mkdir } from 'node:fs/promises';
import { dirname } from 'node:path';

const args = Object.fromEntries(process.argv.slice(2).reduce((a, v, i, arr) => {
  if (v.startsWith('--')) a.push([v.slice(2), arr[i + 1] && !arr[i + 1].startsWith('--') ? arr[i + 1] : true]);
  return a;
}, []));
const prompt = args.prompt;
if (!prompt) { console.error('need --prompt'); process.exit(2); }
const OUT = args.out || 'out/sdxl.png';
const W = +(args.w || 1024), H = +(args.h || 1024), STEPS = +(args.steps || 20), SEED = +(args.seed || 20261218);
const CFG = +(args.cfg || 7.0), PREFIX = args.prefix || ('claynight_' + Date.now());
const NEG = args.neg || 'text, watermark, logo, signature, blurry, low quality, deformed, extra limbs, photo, 3d render, digital art';
const BASE = process.env.COMFY_URL || 'http://127.0.0.1:8188';

async function main() {
  const info = await (await fetch(BASE + '/object_info')).json();
  const req = info.DrawThingsSampler.input.required;
  const defaults = {};
  for (const [k, v] of Object.entries(req)) {
    if (Array.isArray(v[0])) defaults[k] = v[1]?.default ?? v[0][0];
    else defaults[k] = v[1]?.default ?? null;
  }
  // draw-things gRPC 클라이언트의 연결된 모델명 — files_info로 확인
  const fi = await (await fetch(BASE + '/dt_grpc/files_info', { method: 'POST', headers: { 'content-type': 'application/x-www-form-urlencoded' }, body: new URLSearchParams({ server: 'localhost', port: '7859', use_tls: 'true' }) })).json();
  const modelObj = (fi.models || []).find(m => m.file === (args.model || 'sd_xl_base_1.0_f16.ckpt')) || (fi.models || [])[0];
  if (!modelObj) { console.error('no Draw Things model available', JSON.stringify(fi).slice(0, 400)); process.exit(1); }
  const modelName = modelObj.file;
  const sampler = {
    ...defaults,
    settings: 'Basic', server: 'localhost', port: '7859', use_tls: true,
    model: { value: modelObj }, strength: 1, seed: SEED, seed_mode: 'ScaleAlike',
    width: W, height: H, steps: STEPS, num_frames: 1, cfg: CFG,
    sampler_name: args.sampler || 'Euler A', batch_size: 1,
    speed_up: true, guidance_embed: CFG, clip_skip: 1, sharpness: 0.6,
    positive: ['1', 0], negative: ['2', 0],
    clip_l_text: '', open_clip_g_text: '',
  };
  // undefined defaults(예: separate_clip_l 용 텍스트)는 보내지 않는다
  for (const k of Object.keys(sampler)) if (sampler[k] === null || sampler[k] === undefined) delete sampler[k];
  const graph = {
    '1': { class_type: 'DrawThingsPositive', inputs: { positive: prompt } },
    '2': { class_type: 'DrawThingsNegative', inputs: { negative: NEG } },
    '3': { class_type: 'DrawThingsSampler', inputs: sampler },
    '4': { class_type: 'SaveImage', inputs: { images: ['3', 0], filename_prefix: PREFIX } },
  };
  const t0 = Date.now();
  const pr = await (await fetch(BASE + '/prompt', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ prompt: graph, client_id: 'clay-night-sdxl' }) })).json();
  if (!pr.prompt_id) { console.error('prompt error', JSON.stringify(pr).slice(0, 800)); process.exit(1); }
  console.log('queued', pr.prompt_id, W + 'x' + H, STEPS + ' steps', 'seed', SEED);
  let hist = null;
  const deadline = Date.now() + 15 * 60 * 1000;
  while (Date.now() < deadline) {
    await new Promise(r => setTimeout(r, 4000));
    const h = await (await fetch(BASE + '/history/' + pr.prompt_id)).json();
    if (h[pr.prompt_id]) {
      const st = h[pr.prompt_id].status;
      if (st?.status_str === 'error') { console.error('exec error', JSON.stringify(st).slice(0, 1200)); process.exit(1); }
      if (h[pr.prompt_id].outputs?.['4']?.images?.length) { hist = h[pr.prompt_id]; break; }
    }
    if (args.verbose) console.log('waiting', Math.round((Date.now() - t0) / 1000) + 's');
  }
  if (!hist) { console.error('timeout'); process.exit(1); }
  const img = hist.outputs['4'].images[0];
  const url = BASE + '/view?filename=' + encodeURIComponent(img.filename) + '&subfolder=' + encodeURIComponent(img.subfolder || '') + '&type=' + (img.type || 'output');
  const buf = Buffer.from(await (await fetch(url)).arrayBuffer());
  await mkdir(dirname(OUT), { recursive: true });
  await writeFile(OUT, buf);
  const msgs = hist.status?.messages || [];
  const start = msgs.find(m => m[0] === 'execution_start')?.[1]?.timestamp;
  const end = msgs.find(m => m[0] === 'execution_success')?.[1]?.timestamp;
  console.log(JSON.stringify({ out: OUT, bytes: buf.length, comfy_file: img.filename, exec_ms: start && end ? end - start : null, wall_ms: Date.now() - t0 }));
}
main().catch(e => { console.error(e); process.exit(1); });
