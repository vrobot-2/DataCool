// The mock-up's electronics, simulated. An emulated ATmega328P (the Uno R3's chip; nothing emulates the R4's in a
// browser) runs the same Arduino program, compiled for that chip. The LED matrix picture is read from its memory. The
// displays and LED strip below read the signals on its pins, as the real parts would.
import { CPU, AVRADC, AVRIOPort, AVRTimer, adcConfig, avrInstruction, portBConfig, portDConfig, timer0Config, PinState } from 'avr8js';
import hex, { DOTS_AT } from './firmware.js';

const MHZ = 16, SLEEP = 0x9588;

function loadHex(text) {
  const bytes = new Uint8Array(0x8000);
  for (const line of text.split('\n')) if (line[0] === ':' && line.slice(7, 9) === '00') {
    const n = parseInt(line.slice(1, 3), 16), at = parseInt(line.slice(3, 7), 16);
    for (let i = 0; i < n; i++) bytes[at + i] = parseInt(line.slice(9 + i * 2, 11 + i * 2), 16);
  }
  return new Uint16Array(bytes.buffer);
}

// TM1637: starts when DIO falls while CLK is high, stops when it rises, reads a bit each time CLK rises.
class Display {
  constructor(answer) { this.answer = answer; this.clk = this.dio = true; this.bit = -1; this.byte = 0; this.first = true; this.addr = 0; this.ram = new Uint8Array(6); this.on = false; this.level = 0; }
  wires(clk, dio) {
    if (clk && this.clk && dio !== this.dio) {
      if (!dio) { this.bit = 0; this.byte = 0; this.first = true; } else this.bit = -1;
    } else if (this.bit >= 0 && clk !== this.clk) {
      if (clk) { if (this.bit < 8) this.byte |= dio << this.bit; this.bit++; }
      else if (this.bit === 8) { this.answer(false); this.take(this.byte); } // got it: hold DIO down for the ninth tick
      else if (this.bit === 9) { this.answer(true); this.bit = 0; this.byte = 0; }
    }
    this.clk = clk; this.dio = dio;
  }
  take(b) {
    if (!this.first) { if (this.addr < 6) this.ram[this.addr++] = b; return; }
    this.first = false;
    if (b >> 6 === 3) this.addr = b & 7; else if (b >> 6 === 2) { this.on = !!(b & 8); this.level = b & 7; }
  }
  get digits() { return this.on ? [...this.ram.subarray(0, 4)] : [0, 0, 0, 0]; }
}

// WS2812B strip: a long pulse is 1, a short one 0; a pause shows the colours received so far.
class Strip {
  constructor(n) { this.n = n; this.rgb = Array.from({ length: n }, () => [0, 0, 0]); this.bits = []; this.up = 0; this.down = 0; this.high = false; this.bad = 0; }
  wire(high, cycle) {
    if (high === this.high) return; this.high = high;
    if (high) { if ((cycle - this.down) / MHZ > 50) this.bits.length = 0; this.up = cycle; return; }
    const us = (cycle - this.up) / MHZ; this.down = cycle;
    if (us < 0.2 || us > 1 || (us > 0.4 && us < 0.58)) this.bad++; // outside what the chip accepts
    this.bits.push(us > 0.5 ? 1 : 0);
    if (this.bits.length === this.n * 24) this.show();
  }
  show() {
    const byte = (i) => this.bits.slice(i * 8, i * 8 + 8).reduce((v, b) => v * 2 + b, 0);
    for (let i = 0; i < this.n; i++) this.rgb[i] = [byte(i * 3 + 1), byte(i * 3), byte(i * 3 + 2)]; // sent as green, red, blue
  }
  get mA() { return this.n + this.rgb.flat().reduce((a, v) => a + v, 0) * 20 / 255; }
}

export function startDevices() {
  const program = loadHex(hex); let cpu, timer, adc, portB, portD; const dev = { load: 0.5 }; // load: how far the dial is turned, 0 to 1
  dev.reset = () => {
    cpu = new CPU(program); timer = new AVRTimer(cpu, timer0Config); const port = portD = new AVRIOPort(cpu, portDConfig); portB = new AVRIOPort(cpu, portBConfig); adc = new AVRADC(cpu, adcConfig);
    dev.chip = new Display((v) => port.setPin(3, v)); dev.water = new Display((v) => port.setPin(5, v)); dev.strip = new Strip(20);
    for (let pin = 2; pin <= 5; pin++) port.setPin(pin, true); // the displays' own resistors hold the wires up
    const up = (pin) => port.pinState(pin) !== PinState.Low;
    port.addListener(() => {
      dev.chip.wires(up(2), up(3)); dev.water.wires(up(4), up(5));
      dev.strip.wire(port.pinState(6) === PinState.High, cpu.cycles);
    });
    dev.cpu = cpu; dev.timer = timer; dev.dots = cpu.data.subarray(DOTS_AT, DOTS_AT + 96); // [x][y], 8 by 12
  };
  dev.run = (seconds) => {
    const end = cpu.cycles + seconds * MHZ * 1e6, volts = (port, pin) => port.pinState(pin) === PinState.High ? 5 : 0;
    const left = volts(portB, 0), right = volts(portD, 7); adc.channelValues[5] = right + (left - right) * dev.load; // the dial, between D8 and D7, on A5
    while (cpu.cycles < end) {
      const asleep = program[cpu.pc] === SLEEP; avrInstruction(cpu); const pc = cpu.pc; cpu.tick();
      while (asleep && cpu.pc === pc && cpu.nextClockEvent && cpu.cycles < end) { // nothing runs until an interrupt wakes it
        cpu.cycles = Math.max(cpu.cycles, cpu.nextClockEvent.cycles); cpu.tick();
      }
    }
  };
  dev.reset(); return dev;
}
