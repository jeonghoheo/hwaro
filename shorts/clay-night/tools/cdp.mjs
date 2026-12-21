// tools/cdp.mjs — Chrome for Testing(또는 Chromium) + 원시 CDP 유틸 (의존성 0, Node 22 WebSocket)
import { spawn } from 'node:child_process';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

export const CHROME = process.env.CHROME_BIN || '/Users/heojeongho/Library/Caches/ms-playwright/chromium-1217/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing';
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

export async function launch({ url = 'about:blank', port = 9333, headless = false, width = 1920, height = 1080, extra = [] } = {}) {
  const profile = await mkdtemp(join(tmpdir(), 'claynight-chrome-'));
  const args = [
    '--remote-debugging-port=' + port, '--remote-allow-origins=*', '--user-data-dir=' + profile,
    '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--hide-scrollbars',
    '--mute-audio', '--force-device-scale-factor=1', '--window-size=' + width + ',' + height,
    '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows',
    '--enable-unsafe-webgpu', '--enable-features=WebGPU',
    // macOS 헤드리스에서 디스플레이 슬립/오클루전 시 rAF 가 멈추는 경우를 방지 (캡처 결정론에는 영향 없음)
    '--disable-gpu-vsync', '--disable-frame-rate-limit',
    ...(headless ? ['--headless=new'] : []), ...extra, url,
  ];
  const proc = spawn(CHROME, args, { stdio: ['ignore', 'pipe', 'pipe'] });
  let stderr = '';
  proc.stderr.on('data', (d) => { stderr += d.toString(); if (stderr.length > 20000) stderr = stderr.slice(-10000); });
  proc.on('error', (e) => { stderr += 'spawn error: ' + e.message; });
  let version = null;
  for (let i = 0; i < 80; i++) {
    await sleep(250);
    try { version = await (await fetch('http://127.0.0.1:' + port + '/json/version')).json(); break; } catch {}
  }
  if (!version) { proc.kill('SIGKILL'); throw new Error('chrome devtools not reachable: ' + stderr.slice(-600)); }
  let target = null;
  for (let i = 0; i < 40; i++) {
    const list = await (await fetch('http://127.0.0.1:' + port + '/json/list')).json();
    target = list.find(t => t.type === 'page' && t.url !== 'about:blank') || list.find(t => t.type === 'page');
    if (target) break;
    await sleep(200);
  }
  if (!target) { proc.kill('SIGKILL'); throw new Error('no page target'); }
  const page = await connect(target.webSocketDebuggerUrl);
  await page.send('Page.enable');
  await page.send('Runtime.enable');
  await page.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
  return {
    port, proc, page, profile, version,
    async close() {
      try { await page.send('Browser.close'); } catch {}
      await sleep(300);
      try { proc.kill('SIGKILL'); } catch {}
      await rm(profile, { recursive: true, force: true }).catch(() => {});
    },
  };
}

export async function connect(wsUrl) {
  const ws = new WebSocket(wsUrl);
  const wait = (ms) => new Promise(r => setTimeout(r, ms));
  let seq = 0;
  const pending = new Map();
  const listeners = new Map();
  ws.addEventListener('message', (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id) {
      const p = pending.get(msg.id);
      if (!p) return;
      pending.delete(msg.id);
      msg.error ? p.reject(new Error(p.method + ': ' + JSON.stringify(msg.error))) : p.resolve(msg.result);
    } else if (msg.method) {
      for (const fn of listeners.get(msg.method) || []) fn(msg.params);
    }
  });
  await new Promise((res, rej) => {
    ws.addEventListener('open', res);
    ws.addEventListener('error', () => rej(new Error('cdp ws connect failed')));
  });
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++seq;
    pending.set(id, { resolve, reject, method });
    ws.send(JSON.stringify({ id, method, params }));
  });
  const evaluate = async (expression) => {
    const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error('page eval: ' + (r.exceptionDetails.exception?.description || r.exceptionDetails.text));
    return r.result.value;
  };
  const on = (method, fn) => { if (!listeners.has(method)) listeners.set(method, []); listeners.get(method).push(fn); };
  return { ws, send, evaluate, on, close: () => ws.close() };
}
