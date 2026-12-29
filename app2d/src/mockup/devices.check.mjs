// Runs the Arduino program on the simulated parts and checks what they receive: bun app2d/src/mockup/devices.check.mjs
import assert from 'node:assert';
import { startDevices } from './devices.js';
const d = startDevices(), t0 = performance.now(); let most = 0, moves = 0, last = '';
for (let i = 0; i < 600; i++) { d.run(1 / 60); most = Math.max(most, d.strip.mA); const now = d.strip.rgb.join(); moves += now !== last; last = now; }
const ms = performance.now() - t0;
console.log({ chip: d.chip.digits.map((v) => v.toString(16)), water: d.water.digits.map((v) => v.toString(16)), level: d.chip.level, most: +most.toFixed(1), moves, badPulses: d.strip.bad, msFor10s: Math.round(ms) });
assert.deepEqual(d.chip.digits.slice(2), [0x63, 0x39]); assert.deepEqual(d.water.digits.slice(2), [0x63, 0x39]);
assert.ok([0x6D, 0x7D, 0x07].includes(d.chip.digits[1]) && d.chip.digits[0] === 0x7D); assert.equal(d.chip.level, 2);
assert.equal(d.strip.bad, 0); assert.ok(most <= 251 && most > 60); assert.ok(moves > 200);
console.log('all good');
