import { launch } from './cdp.mjs';
import { startServer } from './serve.mjs';
const headless = process.argv.includes('--headless');
const server = await startServer(8124);
const b = await launch({ url: 'http://127.0.0.1:8124/src/gpu-probe.html', headless, port: 9333 });
const b2 = b;
try {
  const out = await b.page.evaluate(`(async () => {
    const res = { ua: navigator.userAgent, hasGPU: !!navigator.gpu, secure: isSecureContext };
    if (navigator.gpu) {
      try {
        const ad = await navigator.gpu.requestAdapter();
        res.adapter = ad ? { info: ad.info ? { vendor: ad.info.vendor, architecture: ad.info.architecture, device: ad.info.device, description: ad.info.description } : null, features: [...ad.features].slice(0, 12) } : null;
        if (ad) { const dev = await ad.requestDevice(); res.device = !!dev; res.limits = { maxStorageBufferBindingSize: dev.limits.maxStorageBufferBindingSize, maxBufferSize: dev.limits.maxBufferSize }; }
      } catch (e) { res.err = String(e); }
    }
    return res;
  })()`);
  console.log(JSON.stringify({ headless, out }, null, 1));
} finally { await b.close(); server.close(); }
