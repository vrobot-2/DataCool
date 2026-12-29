// Draws the model's one-piece sticker. Makes app2d/public/mockup/sticker.svg, which the 3D model wears, and
// labels.pdf, the real-size sheet to print. Uses Microsoft Edge. Run from the repo root: node poc/labels.mjs
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
const here = (p) => fileURLToPath(new URL(p, import.meta.url)), out = (f) => here(`../app2d/public/mockup/${f}`);
const face = (pkg, w, name) => `@font-face{font-family:"${name}";font-weight:${w};src:url(data:font/woff2;base64,${readFileSync(here(`../app2d/node_modules/@fontsource/${pkg}/files/${pkg}-latin-${w}-normal.woff2`), 'base64')}) format("woff2")}`;
const fonts = face('barlow-semi-condensed', 700, 'Sticker Title') + face('barlow', 600, 'Sticker') + face('barlow', 500, 'Sticker');

// Millimetres. The base is 240 wide and 40 high; the sticker stops 0.5 short of its edges. x 0 is the middle.
// y runs down: 0 to 31 lies on top of the base, the fold is at 31, and 31 to 70.5 is the front.
const W = 239, TOP = 31, H = TOP + 39.5, MID = TOP + 21; // MID: height of the display windows
const WIN = [32.2, 16], WY = MID - 0.25; // display cut-outs; the openings in the plastic are 31 x 14.7, centred 20.75 below the top edge
const DIAL = [-108.2, 16]; // the load dial: its hole is 8 wide, the knob covers up to about 16
const words = (t, x, y, size, { font = 'Sticker', weight = 600, gap = 0, at = 'middle' } = {}) => `<text x="${x}" y="${y}" font-family="${font}" font-weight="${weight}" font-size="${size}" letter-spacing="${gap}" text-anchor="${at}">${t}</text>`;
// The original DataCool letters. The logo stacks DATA over COOL; the sticker sets the two words side by side.
const LOGO = readFileSync(here('../app2d/public/brand/datacool-logo.svg'), 'utf8').match(/<(path|polygon)[^>]*>/g).map((s) => s.replace(' class="cls-1"', ''));
const [DATA, COOL] = [[0, 1, 2, 6], [3, 4, 5, 7]].map((n) => n.map((i) => LOGO[i]).join(''));
const BADGE = readFileSync(here('../app2d/public/favicon.svg'), 'utf8').replace('#0B0E13', '#000').replace('#9AA6FF', '#fff');
const logo = (x, y, wide) => `<g fill="#000" transform="translate(${x} ${y}) scale(${wide / 1994}) translate(-1047 -388.6)">${DATA}<g transform="translate(1014 -301.5)">${COOL}</g></g>`; // 70 units between the words
const arrow = (x0, x1, y) => { const s = Math.sign(x1 - x0); return `<path d="M${x0} ${y}H${x1 - s * 2.5}" stroke="#111" stroke-width="1.1" fill="none"/><path d="M${x1} ${y}l${-s * 4.6} -2.7v5.4z"/>`; };
const art = `<g fill="#111">
${logo(0, MID, 102)}
<rect x="${-W / 2 + 1.3}" y="${TOP + 1.3}" width="${W - 2.6}" height="${H - TOP - 2.6}" rx="1.2" fill="none" stroke="#111" stroke-width=".7"/>
${[['CHIP', -75], ['WATER', 75]].map(([t, x]) => words(t, x + 0.4, MID - 10.3, 6.6, { gap: 0.8 })).join('')}
${words('DATACENTER', -61, 18.4, 6.6, { gap: 0.35 })}${words('COOLER', 93, 18.4, 6.6, { gap: 0.35 })}
${Array.from({ length: 11 }, (_, i) => { const a = (i * 30 - 150) * Math.PI / 180, r = 9.6 + (i % 5 ? 0 : 0.5), q = (k) => `${(DIAL[0] + Math.sin(a) * k).toFixed(2)} ${(DIAL[1] - Math.cos(a) * k).toFixed(2)}`; return `<path d="M${q(8.6)}L${q(r)}" stroke="#000" stroke-width="${(0.35 + i * 0.07).toFixed(2)}"/>`; }).join('')}${words('LOAD', DIAL[0], 29.6, 5, { gap: 0.3 })}
${words('HEAT OUT', -12, 12.4, 6.6, { gap: 0.35, at: 'start' })}${arrow(22, 72, 10)}
${words('COOL WATER BACK', 72, 24.4, 6.6, { gap: 0.35, at: 'end' })}${arrow(8.5, -12, 22)}</g>`;
const windows = [-75, 75].map((x) => `<rect x="${x - WIN[0] / 2}" y="${WY - WIN[1] / 2}" width="${WIN[0]}" height="${WIN[1]}"/>`).join('') + `<circle cx="${DIAL[0]}" cy="${DIAL[1]}" r="4"/>`;
writeFileSync(out('sticker.svg'), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${-W / 2} 0 ${W} ${H}" width="${W * 16}" height="${H * 16}"><style>${fonts}</style><mask id="m"><rect x="${-W / 2}" width="${W}" height="${H}" fill="#fff"/><g fill="#000">${windows}</g></mask><rect x="${-W / 2}" width="${W}" height="${H}" fill="#fff" mask="url(#m)"/>${art}</svg>`);

// Everything on the sheet is pure black and white: it is printed on a black and white printer.
// Server fronts: one strip per server, 5.8 x 40.2, for the shallow beds in the plastic. 4 units, 10.2 apart, counted from the top.
const SW = 5.8, SH = 40.2, UNIT = 10.2;
const strip = (n) => `<g><rect width="${SW}" height="${SH}" fill="#000"/>${[0, 1, 2, 3].map((u) => {
  const y = u * UNIT - (u ? 0.1 : 0), id = String(n * 4 + u + 1).padStart(2, '0'), busy = (n * 3 + u * 5) % 4;
  return `<g transform="translate(0 ${y})">${u ? `<rect y="-.1" width="${SW}" height=".2" fill="#fff"/>` : ''}
<text x=".55" y="2.4" font-family="Sticker" font-weight="600" font-size="1.7" fill="#fff">SRV ${id}</text>
${[0, 1, 2].map((d) => `<rect x=".55" y="${3.5 + d * 1.75}" width="3.5" height="1.35" rx=".2" fill="#000" stroke="#fff" stroke-width=".18"/><rect x="3.1" y="${3.95 + d * 1.75}" width=".65" height=".45" fill="#fff"/>`).join('')}
${[0, 1, 2].map((d) => `<circle cx="4.9" cy="${4.17 + d * 1.75}" r=".36" fill="${d === busy ? '#000' : '#fff'}" stroke="#fff" stroke-width=".18"/>`).join('')}</g>`;
}).join('')}</g>`;
const strips = [0, 1, 2, 3].map((n) => `<g transform="translate(${n * 6} 0)">${strip(n)}</g>`).join('');
writeFileSync(out('servers.svg'), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 ${SH}" width="${24 * 40}" height="${SH * 40}"><style>${fonts}</style>${strips}</svg>`);
const rack = `<svg viewBox="0 0 170 13" style="width:170mm;height:13mm;display:block">${[0, 1].map((r) => [0, 1, 2, 3].map((n) => `<g transform="translate(${n * 42.5} ${r * 7 + SW}) rotate(-90)">${strip(n)}</g>`).join('')).join('')}</svg>`;

// The card for the side stand, 74 x 90, with a QR code to the site.
const SITE = 'app2d.vercel.app', { encode } = await import(pathToFileURL(createRequire(here('../app2d/package.json')).resolve('uqr')).href);
const { data: qr, size: QN } = encode(`https://${SITE}`, { ecc: 'M', border: 0 }), QS = 33 / QN;
const code = `<path transform="translate(6 49) scale(${QS})" fill="#000" shape-rendering="crispEdges" d="${qr.flatMap((row, y) => row.map((on, x) => (on ? `M${x} ${y}h1v1h-1z` : ''))).join('')}"/>`;
const lines = (list, x, y, size, step, o) => list.map((s, i) => words(s, x, y + i * step, size, { at: 'start', weight: 500, ...o })).join('');
const card = `<g fill="#000"><rect x="1.3" y="1.3" width="71.4" height="87.4" rx="1.2" fill="none" stroke="#000" stroke-width=".7"/>
${logo(37, 11.6, 50)}${words('Cooled by boiling', 6, 25.4, 6.4, { at: 'start', font: 'Sticker Title', weight: 700 })}
${lines(['The chips sit in a liquid that boils on them.', 'Vapour carries the heat up to a copper coil,', 'turns back to liquid and drips down. Water', 'takes the heat outside.'], 6, 31.2, 3.15, 4.1)}
${code}${words('Turn the dial.', 43, 54, 4, { at: 'start', weight: 600 })}${lines(['More load means', 'more bubbles.'], 43, 58.6, 3.15, 4.1)}
${words('Try it in 3D', 43, 71.5, 4, { at: 'start', weight: 600 })}${lines(['Scan the code or', 'visit', SITE], 43, 76.1, 3.15, 2.05 * 2)}</g>`;
writeFileSync(out('card.svg'), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 74 90" width="${74 * 24}" height="${90 * 24}"><style>${fonts}</style><rect width="74" height="90" fill="#fff"/>${card}</svg>`);
const cards = [0, 1, 2].map(() => `<svg viewBox="-.5 -.5 75 91" style="width:75mm;height:91mm">${card}<rect width="74" height="90" fill="none" stroke="#777" stroke-width=".2" stroke-dasharray="1.6 1.2"/></svg>`).join('');

const guide = `<g fill="none" stroke="#777" stroke-width=".2" stroke-dasharray="1.6 1.2"><rect x="${-W / 2}" width="${W}" height="${H}"/></g>
<defs><pattern id="hatch" width="2.4" height="2.4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0V2.4" stroke="#999" stroke-width=".5"/></pattern></defs><g fill="url(#hatch)" stroke="#111" stroke-width=".3">${windows}</g>
${[-75, 75].map((x) => `<rect x="${x - 10}" y="${MID - 3}" width="20" height="6" fill="#fff"/>` + words('CUT OUT', x, MID + 1.4, 4)).join('')}
<g stroke="#111" stroke-width=".3">${[-1, 1].map((s) => `<path d="M${s * (W / 2 + 1)} ${TOP}h${s * 5}"/>`).join('')}</g>
<g fill="#111" font-family="Sticker" font-weight="600" font-size="3.2" text-anchor="middle"><text x="${-W / 2 - 4}" y="${TOP - 1.4}">fold</text><text x="${W / 2 + 4}" y="${TOP - 1.4}">fold</text></g>`;
const sheet = `<svg viewBox="${-W / 2 - 8} -0.5 ${W + 16} ${H + 1}" style="width:${W + 16}mm;height:${H + 1}mm;display:block;margin:0 auto">${art}${guide}</svg>`;
const page = `<!DOCTYPE html><meta charset="utf-8"><title>DataCool sticker</title><style>${fonts}
@page{size:11in 8.5in;margin:0}section{break-before:page;padding:12mm 20mm}section div{display:flex;gap:7mm;margin-top:8mm}body{margin:0;width:279.4mm;font:500 9.6pt/1.35 Sticker;color:#111;padding:7mm 0 0;box-sizing:border-box}
header{width:239mm;margin:0 auto 4mm;display:grid;grid-template-columns:auto 1fr 100mm;gap:7mm}h1{font:700 15pt/1.1 "Sticker Title";margin:0 0 1.5mm}ol{margin:0;padding-left:5mm}
.rule{width:100mm;height:3mm;border:solid #111;border-width:0 .3mm .3mm;margin-top:1.5mm}p{margin:0}.spare{width:239mm;margin:2mm auto .5mm;font-weight:600}.rack{width:239mm;margin:2mm auto 0;display:flex;gap:5mm;align-items:center;font-size:8.5pt;line-height:1.25}.rack p{flex:1}.rack svg{flex:none}</style>
<header>${BADGE.replace('<svg ', '<svg role="img" aria-label="DataCool" style="width:20mm;height:20mm;display:block" ')}<div><h1>Front sticker</h1><ol><li>Print sideways (landscape) at 100% or “Actual size”.</li><li>Cut along the dashed outline, then cut out both striped windows and the round hole with a craft knife.</li><li>Crease it between the two fold marks.</li></ol></div>
<div><ol start="4"><li>Line the crease up with the top front edge of the base.</li><li>Smooth down the front, then fold the rest onto the top.</li></ol><p style="margin-top:1.5mm">This line must be exactly 100 mm (10 cm) long:</p><div class="rule"></div></div></header>
${sheet}<p class="spare">Spare</p>${sheet}<div class="rack"><p><b>Server fronts</b>, two sets.<br>Cut out 4 strips. Stick 01 on the left server, then 05, 09 and 13.</p>${rack}</div>
<section><h1>Card for the side stand</h1><p>Print at 100%. Cut along a dashed line and stick the card into the shallow bed on the front of the stand. Two spares.</p><div>${cards}</div></section>`;
// Edge's own sandbox can hang when the live server starts it; the only page it opens is the one written here.
const dir = mkdtempSync(join(tmpdir(), 'labels-')), html = join(dir, 'sheet.html'); writeFileSync(html, page);
execFileSync('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', ['--headless', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer', `--user-data-dir=${join(dir, 'edge')}`, `--print-to-pdf=${out('labels.pdf')}`, pathToFileURL(html).href], { stdio: 'ignore', timeout: 40000 });
try { rmSync(dir, { recursive: true, force: true }); } catch {} // Edge can still hold it for a moment
