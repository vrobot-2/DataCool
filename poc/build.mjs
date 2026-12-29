// Copies the CAD model and the print files to the site, then packs the 3D model page into one file that opens by double-click.
// Run from the repo root: node poc/build.mjs
import { createRequire } from 'node:module';
import { copyFileSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
const here = (p) => fileURLToPath(new URL(p, import.meta.url));
const { buildSync } = createRequire(createRequire(here('../app2d/package.json')).resolve('vite'))('esbuild');
const cad = here('cad/datacool-model.glb'); copyFileSync(cad, here('../app2d/public/mockup/datacool-model.glb'));
const ino = here('arduino/datacool/datacool.ino'); copyFileSync(ino, here('../app2d/public/mockup/datacool.ino'));
const model = `data:model/gltf-binary;base64,${readFileSync(cad, 'base64')}`;
const partsTo = '../app2d/public/mockup/parts/'; rmSync(here(partsTo), { recursive: true, force: true }); mkdirSync(here(partsTo), { recursive: true });
const parts = {};
for (const f of readdirSync(here('cad/stl')).filter((n) => n.endsWith('.stl'))) {
  copyFileSync(here(`cad/stl/${f}`), here(partsTo + f)); parts[f.slice(0, -4)] = `data:model/stl;base64,${readFileSync(here(`cad/stl/${f}`), 'base64')}`;
}
const js = buildSync({ entryPoints: [here('../app2d/src/mockup/model.js')], bundle: true, minify: true, format: 'iife', write: false })
  .outputFiles[0].text.replace(/<\/script/g, '<\\/script');
const page = readFileSync(here('../app2d/index.html'), 'utf8').replace(/<link rel="icon"[^>]*>\n/, '');
const tag = '<script type="module" src="/src/mockup/model.js"></script>';
if (!page.includes(tag)) throw new Error('script tag not found in app2d/index.html');
writeFileSync(here('mockup.html'), page.replace(tag, () => `<script>globalThis.DATACOOL_MODEL='${model}';globalThis.DATACOOL_PARTS=${JSON.stringify(parts)}</script>\n<script>${js}</script>`).replace('href="/mockup/datacool-model.glb"', () => `href="${model}"`).replace('href="/mockup/labels.pdf" download', () => `href="data:application/pdf;base64,${readFileSync(here('../app2d/public/mockup/labels.pdf'), 'base64')}" download="datacool-labels.pdf"`).replace('href="/mockup/datacool.ino" download', () => `href="data:text/plain;base64,${readFileSync(ino, 'base64')}" download="datacool.ino"`));
console.log('poc/mockup.html', Math.round((js.length + 2 * model.length) / 1024), 'kB');
