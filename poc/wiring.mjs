// Draws the wiring diagram, app2d/public/mockup/wiring.svg, on an Uno R4 WiFi drawn to scale. Run from the repo root: node poc/wiring.mjs
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
const here = (p) => fileURLToPath(new URL(p, import.meta.url));
const face = (w) => `@font-face{font-family:Barlow;font-weight:${w};src:url(data:font/woff2;base64,${readFileSync(here(`../app2d/node_modules/@fontsource/barlow/files/barlow-latin-${w}-normal.woff2`), 'base64')}) format("woff2")}`;
const C = { red: '#d3261b', black: '#16181b', yellow: '#d99a00', green: '#1c8f49' };
const t = (s, x, y, { size = 20, w = 500, at = 'middle', fill = '#1b1e22', turn } = {}) => `<text x="${x}" y="${y}" font-size="${size}" font-weight="${w}" text-anchor="${at}" fill="${fill}"${turn ? ` transform="rotate(${turn} ${x} ${y})"` : ''}>${s}</text>`;
const box = (x, y, w, h, fill, r = 10) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}"/>`;
const wire = (c, d) => `<path d="${d}" fill="none" stroke="#fff" stroke-width="10"/><path d="${d}" fill="none" stroke="${C[c]}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>`;
const pad = (x, y) => `<circle cx="${x}" cy="${y}" r="7" fill="#e2c06a" stroke="#7d6420" stroke-width="1.5"/>`;
const PINS = ['CLK', 'DIO', 'VCC', 'GND'], out = [];

// ---- the Uno, seen from its parts side. Millimetres from the corner by the USB socket, times S.
const UX = 500, UY = 350, S = 9, X = (mm) => +(UX + mm * S).toFixed(1), Y = (mm) => +(UY + mm * S).toFixed(1);
const part = (x, y, w, h, fill, r = 3) => box(X(x), Y(y), w * S, h * S, fill, r);
const TOPPINS = ['SCL', 'SDA', 'AREF', 'GND', '13', '12', '11', '10', '9', '8'].map((n, i) => [n, 18.8 + i * 2.54]).concat([7, 6, 5, 4, 3, 2, 1, 0].map((n, i) => [`${n}`, 45.72 + i * 2.54]));
const LOWPINS = ['', 'IOREF', 'RESET', '3.3V', '5V', 'GND', 'GND', 'VIN'].map((n, i) => [n, 27.94 + i * 2.54]).concat([0, 1, 2, 3, 4, 5].map((n, i) => [`A${n}`, 50.8 + i * 2.54]));
const TY = 2.54, LY = 50.8, ICSP = [66.17, 22.86];
const top = (n) => X(TOPPINS.find(([p]) => p === n)[1]), low = (i) => X(LOWPINS[i][1]);
const P = { D2: top('2'), D3: top('3'), D4: top('4'), D5: top('5'), D6: top('6'), GND: top('GND'), IOREF: low(1), V5: low(4), D7: top('7'), D8: top('8'), A5: low(13), GND1: low(5), GND2: low(6) };
const board = `<path d="M${X(0)} ${Y(0)}H${X(64.5)}L${X(66.04)} ${Y(1.5)}V${Y(12.95)}L${X(68.58)} ${Y(15.5)}V${Y(48.3)}L${X(66.04)} ${Y(50.8)}V${Y(53.34)}H${X(0)}Z" fill="#0f5f8a"/>`;
const socket = (x) => `<rect x="${x - 6}" y="-6" width="12" height="12" rx="1.5" fill="#050607"/>`;
const header = (x0, x1, y) => part(x0 - 1.27, y - 1.27, x1 - x0 + 2.54, 2.54, '#1b1d20', 2);
const holes = (list, y) => list.map(([, x]) => `<g transform="translate(${X(x)} ${Y(y)})">${socket(0)}</g>`).join('');
out.push(board, ...[[15.24, 2.54], [13.97, 50.8], [66.04, 17.78], [66.04, 45.72]].map(([x, y]) => `<circle cx="${X(x)}" cy="${Y(y)}" r="${1.6 * S}" fill="#fff"/>`),
  part(-0.5, 11, 7.9, 8.9, '#c2c7cc', 8), part(-2.1, 40.3, 14.6, 9, '#1b1d20'), part(2.9, 0.73, 6.4, 6.4, '#c2c7cc'), `<circle cx="${X(6.1)}" cy="${Y(3.93)}" r="13" fill="#30343a"/>`,
  part(0.2, 24.1, 20.7, 15.6, '#23272c'), part(6.8, 24.7, 13.6, 14.3, '#c2c7cc'), part(47.2, 12, 11.2, 11, '#17191c'), part(33.4, 25.8, 25.1, 16.8, '#0b4668'),
  ...Array.from({ length: 96 }, (_, i) => part(34 + (i % 12) * 2.1, 26.4 + Math.floor(i / 12) * 2.1, 0.8, 0.8, '#ff8a78', 1)),
  header(18.8, 41.66, TY), header(45.72, 63.5, TY), header(27.94, 45.72, LY), header(50.8, 63.5, LY), holes(TOPPINS, TY), holes(LOWPINS, LY),
  part(62.36, 21.59, 5.08, 7.62, '#1b1d20', 2), ...[63.63, 66.17].flatMap((x) => [22.86, 25.4, 27.94].map((y) => `<circle cx="${X(x)}" cy="${Y(y)}" r="4.5" fill="#cfae5c"/>`)),
  t('USB-C', X(3.45), Y(16), { size: 20, w: 600 }), t('WiFi', X(13.6), Y(32.4), { size: 18, w: 600 }), t('LED matrix', X(29.2), Y(35), { size: 15, fill: '#dbe9f2' }), t('power jack', X(5.4), Y(45.2), { size: 15, fill: '#fff' }), t('not used', X(5.4), Y(47.2), { size: 15, fill: '#fff' }), t('reset', X(6.5), Y(9 - 0.4), { size: 13, fill: '#dbe9f2' }),
  t('Uno R4 WiFi', X(33.6), Y(17.2), { size: 34, w: 600, fill: '#fff' }), t('seen from the side with the parts', X(33.6), Y(19.9), { size: 15, fill: '#dbe9f2' }));
const USED_TOP = ['GND', '8', '7', '6', '5', '4', '3', '2'], USED_LOW = [1, 4, 5, 6, 13];
TOPPINS.forEach(([n, x]) => { const u = USED_TOP.includes(n); out.push(t(n, X(x) + 5, Y(4.7), { size: u ? 18 : 13, w: 600, at: 'end', fill: u ? '#ffd866' : '#a9c9dc', turn: -90 })); });
LOWPINS.forEach(([n, x], i) => { const u = USED_LOW.includes(i); out.push(t(n, X(x) + 5, Y(48.7), { size: u ? 18 : 13, w: 600, at: 'start', fill: u ? '#ffd866' : '#a9c9dc', turn: -90 })); });
out.push(t('ICSP pin 2', X(61.8), Y(25), { size: 18, w: 600, at: 'end', fill: '#ffd866' }), t('DIGITAL', X(54.6), Y(10.6), { size: 14, fill: '#a9c9dc' }), t('POWER', X(22.5), Y(47.6), { size: 14, fill: '#a9c9dc' }), t('ANALOG IN', X(57.2), Y(44.8), { size: 14, fill: '#a9c9dc' }));

// ---- displays, seen from the front
const display = (x, y, name, value) => { out.push(box(x, y, 310, 200, '#164a94'), box(x + 28, y + 45, 205, 110, '#121315', 4), t(value, x + 130, y + 119, { size: 56, w: 600, fill: '#ff4a36' }), t(name, x, y - 14, { size: 24, w: 600, at: 'start' })); };
const DL = [50, 100], DR = [1240, 100], pin = (d, i) => [d[0] + 303, d[1] + 40 + i * 40], ends = [];
const run = (c, x, y, d, x2, y2) => { out.push(wire(c, `M${x} ${y}${d}`)); ends.push([x, y], [x2, y2]); };
const wl = (i, c, d, x2, y2) => run(c, ...pin(DL, i), d, x2, y2), wr = (i, c, d, x2, y2) => run(c, ...pin(DR, i), d, x2, y2);
const ty = Y(TY), ly = Y(LY), SY = 985, SX = 130;
wl(0, 'yellow', `H${P.D2}V${ty}`, P.D2, ty); wl(1, 'green', `H${P.D3}V${ty}`, P.D3, ty); wl(3, 'black', `H${P.GND}V${ty}`, P.GND, ty); wl(2, 'red', `H425V865H${P.IOREF}V${ly}`, P.IOREF, ly);
wr(0, 'yellow', `H1572V46H${P.D4}V${ty}`, P.D4, ty); wr(1, 'green', `H1594V22H${P.D5}V${ty}`, P.D5, ty);
wr(2, 'red', `H1572V${Y(ICSP[1])}H${X(ICSP[0])}`, X(ICSP[0]), Y(ICSP[1])); wr(3, 'black', `H1594V865H${P.GND2}V${ly}`, P.GND2, ly);
run('black', P.GND1, ly, `V888H40V${SY + 110}H${SX + 8}`, SX + 8, SY + 110);
run('green', P.D6, ty, `V318H400V912H68V${SY + 70}H${SX + 8}`, SX + 8, SY + 70);
run('red', P.V5, ly, `V936H96V${SY + 30}H${SX + 8}`, SX + 8, SY + 30);
// ---- load dial, seen from the knob side, turned so its pins point left
run('red', P.D8, ty, 'V334H1160V750H1326', 1326, 750); run('black', P.D7, ty, 'V346H1190V650H1326', 1326, 650); run('yellow', P.A5, ly, 'V835H1290V700H1326', 1326, 700);
out.push(box(1326, 638, 40, 24, '#c2c7cc', 3), box(1326, 688, 40, 24, '#c2c7cc', 3), box(1326, 738, 40, 24, '#c2c7cc', 3), `<circle cx="1430" cy="700" r="78" fill="#c2c7cc"/><circle cx="1430" cy="700" r="58" fill="#24272b"/><path d="M1448 700h36" stroke="#fff" stroke-width="7"/>`,
  t('Load dial, 10k linear', 1430, 602, { size: 24, w: 600 }), t('from the knob side', 1430, 806, { size: 18 }), t('Turns the wrong way? Swap D7 and D8.', 1430, 830, { size: 18 }));
out.push(box(560, 306, 78, 24, '#d9b98a', 11), box(576, 306, 7, 24, '#e07a1f', 0), box(590, 306, 7, 24, '#e07a1f', 0), box(604, 306, 7, 24, '#7a4a23', 0), t('330 Ω resistor', 600, 296, { size: 18, w: 600 }));
display(...DL, 'Chip display (left)', '66°C'); display(...DR, 'Water display (right)', '40°C');
for (const d of [DL, DR]) PINS.forEach((p, i) => out.push(t(p, d[0] + 290, d[1] + 47 + i * 40, { size: 17, w: 600, at: 'end', fill: '#fff' })));

// ---- LED chain
const STRIPS = [['1. Tank, left', 'runs bottom to top'], ['2. Tank, middle', 'runs top to bottom'], ['3. Tank, right', 'runs bottom to top'], ['4. Red tube', 'tank to cooler'], ['5. Blue tube', 'cooler to tank']], SW = 226, GAP = 62;
STRIPS.forEach((_, i) => { if (i < 4) ['red', 'green', 'black'].forEach((c, r) => out.push(wire(c, `M${SX + i * (SW + GAP) + SW - 8} ${SY + 30 + r * 40}H${SX + (i + 1) * (SW + GAP) + 8}`))); });
STRIPS.forEach(([a, b], i) => { const x = SX + i * (SW + GAP); out.push(box(x, SY, SW, 140, '#1a1c1f', 6), t(a, x, SY + 170, { size: 21, w: 600, at: 'start' }), t(b, x, SY + 195, { size: 18, at: 'start' }));
  ['5V', 'IN', 'GND'].forEach((p, r) => out.push(pad(x + 8, SY + 30 + r * 40), pad(x + SW - 8, SY + 30 + r * 40), t(p, x + 22, SY + 36 + r * 40, { size: 15, w: 600, at: 'start', fill: '#fff' }), t(p === 'IN' ? 'OUT' : p, x + SW - 22, SY + 36 + r * 40, { size: 15, w: 600, at: 'end', fill: '#fff' })));
  for (let k = 0; k < 4; k++) out.push(`<rect x="${x + 62 + k * 28}" y="${SY + 59}" width="20" height="20" rx="3" fill="${i === 3 ? '#ff6a55' : i === 4 ? '#6b8cff' : '#eef3ff'}"/>`); });
ends.forEach(([x, y]) => out.push(pad(x, y)));
const NOTES = ['Unplug USB before you change any wire. Follow the names printed on your boards, not the wire colours.', 'Inside the model the Uno hangs upside down. Turn the model over and match the USB-C socket to this picture.', 'ICSP pin 2 is the outer corner pin nearest D0 to D13. Check with a meter that it reads 5 V to GND before you use it.', 'On the LED strips, the printed arrows must point from IN to OUT. Cover solder joints with electrical tape or heat-shrink so they cannot touch.'];
NOTES.forEach((n, i) => out.push(t(n, 40, SY + 245 + i * 30, { size: 19, at: 'start' })));
[['red', '5 V'], ['black', 'GND'], ['green', 'Data'], ['yellow', 'Clock, dial']].forEach(([c, n], i) => out.push(`<path d="M${1170 + i * 105} ${SY + 239}h26" stroke="${C[c]}" stroke-width="6"/>`, t(n, 1202 + i * 105, SY + 245, { size: 18, at: 'start' })));
const H = SY + 360;
writeFileSync(here('../app2d/public/mockup/wiring.svg'), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1620 ${H}" width="1620" height="${H}" font-family="Barlow,Arial,sans-serif"><title>DataCool wiring diagram</title><style>${face(500)}${face(600)}</style><rect width="1620" height="${H}" fill="#fff"/>${out.join('')}</svg>`);
