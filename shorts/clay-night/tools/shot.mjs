#!/usr/bin/env node
// tools/shot.mjs — headless Chrome으로 특정 시각 스틸 캡처 (개발/스파이크용)
// usage: node tools/shot.mjs <name> <t1> [t2 ...] [--ss=1.5] [--q=...]
import { launch } from './cdp.mjs';
import { startServer } from './serve.mjs';
import { mkdir, writeFile } from 'node:fs/promises';

const args = process.argv.slice(2);
const name = args[0] || 'still';
const times = args.slice(1).filter(a => !a.startsWith('--')).map(Number).filter(Number.isFinite);
const ss = (args.find(a => a.startsWith('--ss=')) || '--ss=1').split('=')[1];
const aiw = (args.find(a => a.startsWith('--aiwindow=')) || '').split('=')[1];
if (!times.length) times.push(0.8);
const PORT = +(process.env.PORT || 8123), CDP_PORT = +(process.env.CDP_PORT || 9333);
try { await startServer(PORT); } catch (e) {}
const b = await launch({ url: 'http://127.0.0.1:' + PORT + '/src/index.html?ss=' + ss + (aiw !== undefined ? '&aiwindow=' + aiw : ''), headless: true, port: CDP_PORT });
const errs = [];
b.page.on('Runtime.exceptionThrown', (p) => errs.push('EXC ' + (p.exceptionDetails?.exception?.description || p.exceptionDetails?.text)));
b.page.on('Runtime.consoleAPICalled', (p) => { if (p.type === 'error' || p.type === 'warning') errs.push(p.type.toUpperCase() + ' ' + p.args.map(a => a.value ?? a.description ?? '').join(' ').slice(0, 300)); });
const t0 = Date.now();
try {
  let info = null;
  for (let i = 0; i < 180; i++) {
    await new Promise(r => setTimeout(r, 500));
    info = await b.page.evaluate('window.__info || null').catch(() => null);
    if (info) break;
  }
  console.log('info', JSON.stringify(info));
  let logs = await b.page.evaluate('window.__logs || []').catch(() => []);
  if (logs?.length) console.log(logs.join('\n'));
  if (!info?.ready) {
    console.log('errors:', errs.slice(-12).join('\n'));
  } else {
    await mkdir('out/shots', { recursive: true });
    for (const t of times) {
      const st = await b.page.evaluate('window.__renderAt(' + t + ')');
      const shot = await b.page.send('Page.captureScreenshot', { format: 'png', fromSurface: true, clip: { x: 0, y: 0, width: 1920, height: 1080, scale: 1 } });
      const file = 'out/shots/' + name + '_t' + String(t).replace('.', '_') + '.png';
      await writeFile(file, Buffer.from(shot.data, 'base64'));
      console.log(file, JSON.stringify(st));
    }
    const bench = await b.page.evaluate('window.__bench()').catch(e => 'bench err ' + e.message);
    console.log('bench(ms)', JSON.stringify(bench));
    const extraLogs = await b.page.evaluate('window.__logs || []').catch(() => []);
    console.log('--- logs tail ---\n' + extraLogs.slice(-8).join('\n'));
  }
  if (errs.length) console.log('--- console errors/warnings ---\n' + errs.slice(0, 10).join('\n'));
} finally {
  await b.close();
  process.exit(0);
}
