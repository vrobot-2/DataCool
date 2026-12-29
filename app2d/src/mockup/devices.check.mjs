// Runs the Arduino program on the simulated parts and checks what they receive: bun app2d/src/mockup/devices.check.mjs
import assert from 'node:assert';
import { startDevices } from './devices.js';
const d = startDevices();
// the start-up show: every device takes part, in order, and it ends in the normal show without a jump
const lit = { matrix: 0, display: 0, tank: 0, red: 0, blue: 0 }; let test = 0, first = 0, before = null, leap = 0;
for (let i = 1; i <= 360; i++) { d.run(1 / 60); const s = i / 60, rgb = d.strip.rgb, on = (a, b) => rgb.slice(a, b).every((v) => Math.max(...v) > 60);
  if (d.dots.some(Boolean)) lit.matrix ||= s; if (d.chip.digits.some(Boolean) && d.water.digits.some(Boolean)) lit.display ||= s;
  if (on(0, 12)) lit.tank ||= s; if (on(12, 16)) lit.red ||= s; if (on(16, 20)) lit.blue ||= s; test += [...d.chip.digits, ...d.water.digits].every((v) => v === 0x7F);
  const all = rgb.flat(); if (before) all.forEach((v, n) => { leap = Math.max(leap, Math.abs(v - before[n])); }); before = all; assert.ok(d.strip.mA <= 201); }
console.log('start-up, seconds:', lit, 'all segments for', test, 'frames, biggest step', leap);
assert.ok(lit.matrix > 0 && lit.matrix < 0.5 && lit.display > 0 && lit.display < 0.5 && lit.tank > 0.9 && lit.red > lit.tank && lit.blue > lit.red && lit.blue < 5 && test > 20 && leap < 50);
const t0 = performance.now(); let most = 0, moves = 0, last = '', jump = 0, was = null, snow = 0; const looks = new Set();
for (let i = 0; i < 600; i++) { d.run(1 / 60); most = Math.max(most, d.strip.mA); const now = d.strip.rgb.join(); moves += now !== last; last = now;
  const dots = d.dots.join(''); looks.add(dots); snow += /^0010011001000001/.test(dots);
  const all = d.strip.rgb.flat(); if (was && i > 30) all.forEach((v, n) => { jump = Math.max(jump, Math.abs(v - was[n])); }); was = all; }
const ms = performance.now() - t0;
console.log({ chip: d.chip.digits.map((v) => v.toString(16)), water: d.water.digits.map((v) => v.toString(16)), level: d.chip.level, most: +most.toFixed(1), moves, jump, badPulses: d.strip.bad, msFor10s: Math.round(ms) });
assert.deepEqual(d.chip.digits.slice(2), [0x63, 0x39]); assert.deepEqual(d.water.digits.slice(2), [0x63, 0x39]);
 assert.equal(d.chip.level, 2);
assert.equal(d.strip.bad, 0); assert.ok(most <= 201 && most > 60); assert.ok(moves > 200);
assert.ok(jump < 50, `a light jumps by ${jump} of 255 in one step`); // they must fade
assert.ok(looks.size > 40, 'the LED matrix moves'); assert.ok([...looks].every((v) => /^[01]{96}$/.test(v)));
assert.ok(snow > 100 && snow < 200, `snowflake for ${snow} of 600 frames`);
// the dial: turn it all the way down and up, and see what follows
const DIGITS = [0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F], temp = (x) => DIGITS.indexOf(x.digits[0]) * 10 + DIGITS.indexOf(x.digits[1]);
const at = (load) => { d.load = load; d.run(18); let bright = 0, crossed = 0, high = false, max = 0; for (let i = 0; i < 600; i++) { d.run(1 / 60); const v = d.strip.rgb[0][2]; bright = Math.max(bright, v); if (v > 40 !== high) { high = !high; crossed += high; } max = Math.max(max, d.strip.mA); } return { chip: temp(d.chip), water: temp(d.water), bubbles: crossed, bright, mA: Math.round(max) }; };
const [idle, half, full] = [0, 0.5, 1].map(at); console.log({ idle, half, full });
for (const k of ['chip', 'water', 'bubbles', 'bright']) assert.ok(idle[k] < half[k] && half[k] <= full[k] && idle[k] < full[k], `${k} follows the dial`);
assert.ok(Math.abs(idle.chip - 48) <= 1 && Math.abs(full.chip - 82) <= 1 && Math.abs(idle.water - 30) <= 1 && Math.abs(full.water - 50) <= 1);
assert.ok(full.mA <= 201); assert.equal(d.strip.bad, 0);
console.log('all good');
