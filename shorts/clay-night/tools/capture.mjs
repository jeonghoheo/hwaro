#!/usr/bin/env node
// tools/capture.mjs — 288프레임(12s)을 결정론적으로 렌더·CDP 캡처 (headless Chrome for Testing, WebGPU)
// usage: node tools/capture.mjs [--ss=1.5] [--aiwindow=vista] [--from=0 --to=288] [--dir=out/frames] [--selftest]
import { launch } from './cdp.mjs';
import { startServer } from './serve.mjs';
import { mkdir, writeFile, readdir, rm } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { resolve } from 'node:path';

const args = process.argv.slice(2);
const opt = (k, d) => { const a = args.find(s => s.startsWith('--' + k + '=')); return a ? a.split('=').slice(1).join('=') : d; };
const SS = opt('ss', '1.5');
const AIW = opt('aiwindow', 'vista');
const FROM = +(opt('from', 0)), TO = +(opt('to', 288));
const DIR = resolve(opt('dir', 'out/frames'));
const SELFTEST = args.includes('--selftest');
const PORT = +(process.env.PORT || 8123), CDP_PORT = +(process.env.CDP_PORT || 9333);
const FPS = 24, W = 1920, H = 1080;
const sha = (buf) => createHash('sha256').update(buf).digest('hex');

try { await startServer(PORT); } catch (e) {}

async function session() {
  const b = await launch({ url: 'http://127.0.0.1:' + PORT + '/src/index.html?ss=' + SS + '&aiwindow=' + AIW, headless: true, port: CDP_PORT });
  const errs = [];
  b.page.on('Runtime.exceptionThrown', (p) => errs.push('EXC ' + (p.exceptionDetails?.exception?.description || p.exceptionDetails?.text)));
  let info = null;
  for (let i = 0; i < 180; i++) {
    await new Promise(r => setTimeout(r, 400));
    info = await b.page.evaluate('window.__info || null').catch(() => null);
    if (info) break;
  }
  if (!info?.ready) { await b.close(); throw new Error('boot failed: ' + JSON.stringify(info) + ' ' + errs.join('; ')); }
  return { b, info, errs };
}
async function grab(b, frame) {
  const st = await b.page.evaluate('window.__renderFrame(' + frame + ')');
  const shot = await b.page.send('Page.captureScreenshot', { format: 'png', fromSurface: true, clip: { x: 0, y: 0, width: W, height: H, scale: 1 } });
  return { buf: Buffer.from(shot.data, 'base64'), st };
}

const WARM_FRAMES = [0, 3, 34, 46, 70, 92, 112, 120, 136, 140, 156, 158, 170, 180, 190, 204, 228, 250, 266, 270, 282];
async function warmup(b) {
  for (const f of WARM_FRAMES) await b.page.evaluate('window.__renderFrame(' + f + ')');
  for (const f of [3, 34, 140, 228, 282]) await grab(b, f);
}

const t0 = Date.now();
const { b, info, errs } = await session();
try {
  console.log('info', JSON.stringify(info));
  // 워밍업: 첫 캡처·마스코트/포털 첫 등장 시 지연 파이프라인 컴파일 편차를 미리 소진하고 버린다
  await warmup(b);
  if (SELFTEST) {
    const base = [3, 34, 46, 70, 92, 112, 120, 140, 156, 158, 180, 190, 204, 228, 250, 266, 282];
    const seq = [...base, ...[...base].reverse()];
    const hashes = {};
    for (const f of seq) {
      const { buf } = await grab(b, f);
      const h = sha(buf);
      (hashes[f] ||= []).push(h);
    }
    const s1 = Object.entries(hashes).map(([f, hs]) => ({ frame: +f, sha: hs[0].slice(0, 16), match: hs.every(x => x === hs[0]) }));
    console.log('SELFTEST session1 (forward+reverse)', JSON.stringify(s1));
    await b.close();
    const s2run = await session();
    await warmup(s2run.b);
    const s2 = [];
    for (const f of base) {
      const { buf } = await grab(s2run.b, f);
      const h = sha(buf);
      s2.push({ frame: f, sha: h.slice(0, 16), match: h === hashes[f][0] });
    }
    await s2run.b.close();
    console.log('SELFTEST session2 (new browser)', JSON.stringify(s2));
    console.log('SELFTEST RESULT', [...s1, ...s2].every(r => r.match) ? 'PASS' : 'FAIL');
    console.log('elapsed_s', ((Date.now() - t0) / 1000).toFixed(1));
    process.exit(0);
  }
  await mkdir(DIR, { recursive: true });
  const msList = []; let bytes = 0;
  const hashes = [];
  for (let f = FROM; f < TO; f++) {
    const { buf, st } = await grab(b, f);
    await writeFile(DIR + '/frame_' + String(f).padStart(4, '0') + '.png', buf);
    bytes += buf.length; msList.push(st.ms); hashes.push(sha(buf));
    if (f % 20 === 0 || f === TO - 1) console.log('frame', f, 'render_ms', st.ms, 't', st.t.toFixed(3), 'p', (Date.now() - t0) / 1000);
  }
  const logs = await b.page.evaluate('window.__logs || []');
  const sum = {
    info, from: FROM, to: TO, frames: TO - FROM, ss: +SS, aiwindow: AIW, dir: DIR,
    wall_s: +((Date.now() - t0) / 1000).toFixed(2), render_ms: { avg: +(msList.reduce((a, b) => a + b, 0) / msList.length).toFixed(1), max: Math.max(...msList), min: Math.min(...msList) },
    bytes, sha_first: hashes[0] || null, sha_last: hashes[hashes.length - 1] || null, logs_tail: logs.slice(-6), errors: errs,
  };
  await writeFile(resolve('out/capture_summary_' + FROM + '_' + TO + '.json'), JSON.stringify(sum, null, 1));
  console.log('DONE', JSON.stringify({ frames: sum.frames, wall_s: sum.wall_s, render_ms: sum.render_ms, bytes }));
} finally {
  await b.close();
  process.exit(0);
}
