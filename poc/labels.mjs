// Turns poc/labels.html into a real-size PDF for the site, using Microsoft Edge: node poc/labels.mjs
import { execFileSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
const profile = mkdtempSync(join(tmpdir(), 'labels-'));
execFileSync('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', ['--headless', '--disable-gpu', '--no-pdf-header-footer', `--user-data-dir=${profile}`,
  `--print-to-pdf=${fileURLToPath(new URL('../app2d/public/mockup/labels.pdf', import.meta.url))}`, new URL('labels.html', import.meta.url).href], { stdio: 'ignore', timeout: 40000 });
try { rmSync(profile, { recursive: true, force: true }); } catch {} // Edge can still hold it for a moment
