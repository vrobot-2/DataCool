// Compiles poc/arduino/datacool for the classic Uno (R3), whose chip can be simulated in a browser, and saves it where the 3D page's simulated Arduino loads it.
// Run from the repo root after changing the sketch: node poc/firmware.mjs   (needs PlatformIO's Uno tools)
import { execFile, execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { homedir, tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';
const run = promisify(execFile), here = (p) => fileURLToPath(new URL(p, import.meta.url));
const pio = join(homedir(), '.platformio/packages'), bin = (n) => join(pio, 'toolchain-atmelavr/bin', `avr-${n}`);
const fw = join(pio, 'framework-arduino-avr'), core = join(fw, 'cores/arduino'), out = mkdtempSync(join(tmpdir(), 'datacool-'));
const flags = ['-mmcu=atmega328p', '-DF_CPU=16000000L', '-DARDUINO=10819', '-DARDUINO_AVR_UNO', '-DARDUINO_ARCH_AVR', '-Os', '-ffunction-sections', '-fdata-sections', '-I', core, '-I', join(fw, 'variants/standard')];
const cpp = ['-std=gnu++11', '-fno-exceptions', '-fno-threadsafe-statics', '-fpermissive'];
try {
  const ino = here('arduino/datacool/datacool.ino'), objs = [];
  const jobs = [[ino, ['-Wall', '-x', 'c++', '-include', 'Arduino.h', ...cpp]], ...readdirSync(core).filter((f) => /\.(c|cpp|S)$/.test(f)).map((f) => [join(core, f), f.endsWith('.cpp') ? cpp : f.endsWith('.S') ? ['-x', 'assembler-with-cpp'] : []])];
  const queue = jobs.map(([src, more], i) => { objs.push(join(out, `${i}.o`)); return [...flags, ...more, '-c', src, '-o', objs[i]]; });
  await Promise.all([1, 2, 3, 4].map(async () => { for (let a; (a = queue.pop());) { const { stderr } = await run(bin('gcc'), a); if (stderr && a.includes(ino)) console.log(stderr); } }));
  const elf = join(out, 'a.elf'), hex = join(out, 'a.hex');
  execFileSync(bin('gcc'), ['-mmcu=atmega328p', '-Os', '-Wl,--gc-sections', ...objs, '-lm', '-o', elf]);
  execFileSync(bin('objcopy'), ['-O', 'ihex', '-R', '.eeprom', elf, hex]);
  console.log(execFileSync(bin('size'), [elf], { encoding: 'utf8' }));
  const at = parseInt(execFileSync(bin('nm'), [elf], { encoding: 'utf8' }).match(/^(\w+) \w dots$/m)[1], 16) - 0x800000; // where the matrix picture sits in memory
  writeFileSync(here('../app2d/src/mockup/firmware.js'), `// Made by poc/firmware.mjs from poc/arduino/datacool/datacool.ino. Do not edit.\nexport const DOTS_AT = ${at};\nexport default \`${readFileSync(hex, 'utf8').replace(/\r/g, '')}\`;\n`);
} finally { rmSync(out, { recursive: true, force: true }); }
