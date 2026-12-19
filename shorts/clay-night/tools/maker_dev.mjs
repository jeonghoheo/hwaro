#!/usr/bin/env node
// tools/maker_dev.mjs — 개발용 메이커 근접 뷰 캡처 (타임라인 포즈 + 카메라 오버라이드)
// usage: node tools/maker_dev.mjs --tag=dev --t=0.5,1.33 --views=front,face
import { launch } from './cdp.mjs';
import { startServer } from './serve.mjs';
import { mkdir, writeFile } from 'node:fs/promises';

const args = process.argv.slice(2);
const opt = (k, d) => { const a = args.find(s => s.startsWith('--' + k + '=')); return a ? a.split('=').slice(1).join('=') : d; };
const tag = opt('tag', 'dev');
const times = opt('t', '0.5,1.33,8.5,9.5').split(',').map(Number);
const views = opt('views', 'front,face').split(',');
const PORT = +(process.env.PORT || 8123), CDP_PORT = +(process.env.CDP_PORT || 9333);
try { await startServer(PORT); } catch (e) {}
const VIEWS = {
  front: { p: [-1.02, 1.36, 1.55], l: [-1.74, 1.02, -1.20], fov: 34, focal: 3.0, bokeh: 1.3 },
  face:  { p: [-1.40, 1.56, 0.22], l: [-1.75, 1.46, -1.21], fov: 26, focal: 2.4, bokeh: 1.4 },
  three: { p: [-2.95, 1.50, 0.30], l: [-1.75, 1.25, -1.22], fov: 31, focal: 2.6, bokeh: 1.3 },
  hands: { p: [-1.42, 0.86, 0.58], l: [-1.70, 0.30, -0.72], fov: 34, focal: 2.2, bokeh: 1.3 },
};
for (const v of views) if (!VIEWS[v]) { console.error('unknown view', v); process.exit(1); }
const b = await launch({ url: 'http://127.0.0.1:' + PORT + '/src/index.html?ss=1', headless: true, port: CDP_PORT });
const errs = [];
b.page.on('Runtime.exceptionThrown', (p) => errs.push('EXC ' + (p.exceptionDetails?.exception?.description || p.exceptionDetails?.text)));
b.page.on('Runtime.consoleAPICalled', (p) => { if (p.type === 'error') errs.push('ERR ' + p.args.map(a => a.value ?? a.description ?? '').join(' ').slice(0, 300)); });
try {
  let info = null;
  for (let i = 0; i < 180; i++) {
    await new Promise(r => setTimeout(r, 400));
    info = await b.page.evaluate('window.__info || null').catch(() => null);
    if (info) break;
  }
  if (!info?.ready) { console.log('boot fail', JSON.stringify(info), errs.join('\n')); process.exit(1); }
  await mkdir('out/maker_dev', { recursive: true });
  for (const t of times) {
    await b.page.evaluate('window.__renderAt(' + t + ')');
    for (const vn of views) {
      const v = VIEWS[vn];
      const focus = Math.hypot(v.p[0] - v.l[0], v.p[1] - v.l[1], v.p[2] - v.l[2]);
      await b.page.evaluate('(() => { const v = ' + JSON.stringify(v) + ', focus = ' + focus + '; const c = window.__ctx;' +
        'c.camera.position.set(v.p[0], v.p[1], v.p[2]); c.camera.lookAt(v.l[0], v.l[1], v.l[2]); c.camera.fov = v.fov; c.camera.updateProjectionMatrix();' +
        'c.dof.focus.value = focus; c.dof.focal.value = v.focal; c.dof.bokeh.value = v.bokeh; c.renderPipeline.render(); })()');
      await b.page.evaluate('new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))');
      const shot = await b.page.send('Page.captureScreenshot', { format: 'png', fromSurface: true, clip: { x: 0, y: 0, width: 1920, height: 1080, scale: 1 } });
      const file = 'out/maker_dev/' + tag + '_' + vn + '_t' + String(t).replace('.', '_') + '.png';
      await writeFile(file, Buffer.from(shot.data, 'base64'));
      console.log(file);
    }
  }
  if (errs.length) console.log('errors:', errs.slice(0, 6).join('\n'));
} catch (e) { console.error('ERR', e && e.stack || e); await b.close(); process.exit(1); }
await b.close(); process.exit(0);
