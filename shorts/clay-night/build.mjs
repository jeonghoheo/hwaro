// build.mjs — esbuild + unplugin-typegpu
import { build } from 'esbuild';
import typegpu from 'unplugin-typegpu';
import { stat } from 'node:fs/promises';

const entry = process.argv[2] || 'src/main.js';
const outfile = process.argv[3] || 'dist/app.js';
const t0 = Date.now();
await build({
  entryPoints: [entry],
  bundle: true,
  format: 'esm',
  target: 'es2022',
  outfile,
  plugins: [typegpu.esbuild()],
  sourcemap: false,
  logLevel: 'warning',
  loader: { '.png': 'dataurl', '.jpg': 'dataurl', '.webp': 'dataurl' },
  define: { 'process.env.NODE_ENV': '"production"' },
});
const st = await stat(outfile);
console.log('[build] ' + entry + ' -> ' + outfile + ' bytes=' + st.size + ' ms=' + (Date.now() - t0));
