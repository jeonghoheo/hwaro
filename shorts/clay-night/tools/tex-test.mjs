import { launch } from './cdp.mjs';
import { startServer } from './serve.mjs';
const server = await startServer(8125);
const b = await launch({ url: 'http://127.0.0.1:8125/src/textest.html', headless: true, port: 9334 });
try {
  let res = null;
  for (let i = 0; i < 60; i++) {
    await new Promise(r => setTimeout(r, 500));
    res = await b.page.evaluate('window.__texResult || null');
    if (res) break;
  }
  console.log(JSON.stringify(res, null, 1));
} finally { await b.close(); server.close(); }
