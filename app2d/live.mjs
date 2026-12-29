// Live edits for `bun run dev`. Saving a file listed here updates the page by itself:
//   poc/cad/src/*.sculta  rebuilds the 3D model as a preview. It never writes to poc/cad or public, and skips the print
//                         checks, so the STL files stay the last checked ones until poc/cad/build.py is run.
//   labels, wiring, .ino  run their script, which writes to public/mockup.
import { execFile } from 'node:child_process';
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const at = (p) => resolve(fileURLToPath(new URL('..', import.meta.url)), p);
const MADE = at('app2d/public/mockup'), CAD = at('poc/cad/src'), TMP = at('app2d/node_modules/.live'), MODEL = resolve(TMP, 'model.glb');
const INO = at('poc/arduino/datacool/datacool.ino');
// The scripts get a temp folder in here, because the system's may be closed to a server the app started.
const node = (args) => new Promise((ok, bad) => execFile('node', args, { cwd: at('.'), env: { ...process.env, TEMP: TMP, TMP, TMPDIR: TMP }, timeout: 120000, maxBuffer: 1 << 26 }, (err, out, said) => (err ? bad(new Error(said || out || err.message)) : ok(out))));

async function buildModel() {
  const text = readdirSync(CAD).filter((f) => f.endsWith('.sculta')).sort().map((f) => readFileSync(resolve(CAD, f), 'utf8') + '\n').join('');
  const src = resolve(TMP, 'model.sculta'), next = resolve(TMP, 'next.glb'); writeFileSync(src, text);
  await node([at('poc/cad/tools/node_modules/sculta-3d/bin/sculta.mjs'), 'eval', '--strict', '--unit', 'mm', '--scene', '--out', next, src]);
  renameSync(next, MODEL);
}

export const live = () => ({
  name: 'datacool-live', apply: 'serve',
  configureServer({ watcher, ws, config, middlewares }) {
    rmSync(TMP, { recursive: true, force: true }); mkdirSync(TMP, { recursive: true });
    const tell = (text, bad = false) => ws.send({ type: 'custom', event: 'datacool:live', data: { text, bad } });
    let soon; const reload = () => { clearTimeout(soon); soon = setTimeout(() => ws.send({ type: 'full-reload' }), 150); };
    const job = (name, work) => {
      let timer, busy = false, again = false;
      const run = async () => {
        if (busy) { again = true; return; }
        busy = true; tell(`Updating ${name}…`);
        try { await work(); config.logger.info(`${name} updated`, { timestamp: true }); if (!again) reload(); }
        catch (e) { const why = e.message.replace(/\x1b\[\d+m/g, '').split('\n').filter((l) => l.trim() && !/^\s+at |^Node\.js/.test(l)).join('\n').slice(0, 400); config.logger.error(`${name}: ${why}`); if (!again) tell(`The ${name} did not update, so this is the last good one.\n${why}`, true); }
        busy = false; if (again) { again = false; run(); }
      };
      return () => { clearTimeout(timer); timer = setTimeout(run, 300); };
    };
    const model = job('3D model', buildModel);
    const jobs = new Map([
      [at('poc/labels.mjs'), job('sticker', () => node([at('poc/labels.mjs')]))],
      [at('poc/wiring.mjs'), job('wiring diagram', () => node([at('poc/wiring.mjs')]))],
      [INO, job('Arduino program', async () => { await node([at('poc/firmware.mjs')]); copyFileSync(INO, resolve(MADE, 'datacool.ino')); })],
    ]);
    watcher.add([CAD, ...jobs.keys()]); model();
    watcher.on('all', (event, file) => {
      const path = resolve(file);
      if (path.startsWith(CAD) && path.endsWith('.sculta')) model();
      else if (event === 'change' && jobs.has(path)) jobs.get(path)();
      else if (event === 'change' && path.startsWith(MADE)) reload();
    });
    middlewares.use((req, res, next) => {
      if (req.url?.split('?')[0] !== '/mockup/datacool-model.glb' || !existsSync(MODEL)) { next(); return; }
      res.setHeader('Content-Type', 'model/gltf-binary'); res.setHeader('Cache-Control', 'no-store'); res.end(readFileSync(MODEL)); // not a stream: a cancelled one would keep the file open, and Windows then refuses to replace it
    });
  },
});
