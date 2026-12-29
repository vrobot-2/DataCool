// DataCool tabletop mock-up, Arduino Uno R3. Needs no libraries.
// Shows two made-up temperatures and runs 20 lights: bubbles in the tank, red out to the cooler, blue back.
// The 3D page runs this same program in a simulated Arduino (see poc/firmware.mjs).
#include <avr/sleep.h>

// ---------- things you may want to change ----------
const byte CHIP_CLK = 2, CHIP_DIO = 3, WATER_CLK = 4, WATER_DIO = 5; // display wires
const byte CHIP_TEMP = 66, WATER_TEMP = 40;  // made-up values in Celsius; there are no sensors
const byte DISPLAY_BRIGHTNESS = 2;           // 0 to 7
const int LED_LIMIT_MA = 250;                // most the lights may draw from USB; use 200 if the Uno restarts

// The strip's data wire is on D6. sendLeds() below writes to that pin directly.
const byte LEDS = 20;
byte leds[LEDS * 3]; // green, red, blue for each light, in the order they are wired

// ---------- lights ----------
void setLed(byte i, float k, byte r, byte g, byte b) {
  leds[i * 3] = g * k; leds[i * 3 + 1] = r * k; leds[i * 3 + 2] = b * k;
}

void limitCurrent() { // each colour draws up to 20 mA, and each light about 1 mA when dark
  unsigned long sum = 0;
  for (byte i = 0; i < sizeof leds; i++) sum += leds[i];
  unsigned long most = (LED_LIMIT_MA - LEDS) * 255UL / 20;
  if (sum > most) for (byte i = 0; i < sizeof leds; i++) leds[i] = leds[i] * most / sum;
}

void sendLeds() { // 20 clock ticks a bit at 16 MHz: high for 5 means 0, high for 13 means 1
  byte *p = leds, left = sizeof leds, bits, value;
  noInterrupts();
  byte hi = PORTD | _BV(6), lo = PORTD & ~_BV(6);
  asm volatile(
    "1: ld %[v], %a[p]+ \n ldi %[n], 8 \n"
    "2: out %[port], %[hi] \n nop \n nop \n nop \n sbrs %[v], 7 \n out %[port], %[lo] \n"
    "   lsl %[v] \n nop \n nop \n nop \n nop \n nop \n nop \n out %[port], %[lo] \n"
    "   nop \n nop \n nop \n dec %[n] \n brne 2b \n"
    "   dec %[left] \n brne 1b \n"
    : [p] "+e"(p), [left] "+r"(left), [n] "=&d"(bits), [v] "=&r"(value)
    : [port] "I"(_SFR_IO_ADDR(PORTD)), [hi] "r"(hi), [lo] "r"(lo));
  interrupts();
}

float glow(float distance, float width) { return distance < 0 || distance > width ? 0 : 1 - distance / width; }

void drawLights(float t) {
  for (byte i = 0; i < 12; i++) { // the tank: three columns of four; the middle one is wired top to bottom
    byte column = i / 4, row = column == 1 ? 3 - i % 4 : i % 4;
    float head = fmod(t * 2.2 + column * 1.7, 5.5) - 0.7;
    float k = glow(fabs(row - head), 1.2);
    setLed(i, 0.04 + 0.96 * k * k, 170, 200, 255);
  }
  float head = fmod(t * 4, 4);
  for (byte i = 0; i < 4; i++) { // both tubes are wired in the direction the water runs
    float k = 0.06 + 0.94 * glow(fmod(head - i + 4, 4), 2.5);
    setLed(12 + i, k, 255, 24, 8);
    setLed(16 + i, k, 10, 40, 255);
  }
  limitCurrent(); sendLeds();
}

// ---------- displays (TM1637) ----------
const byte DIGITS[10] = {0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F};
const byte DEGREE = 0x63, LETTER_C = 0x39;

// Wires are only ever pulled down or let go: resistors on the display board pull them back up, slowly, hence the waits.
void low(byte pin) { pinMode(pin, OUTPUT); delayMicroseconds(100); }
void release(byte pin) { pinMode(pin, INPUT); delayMicroseconds(100); }

void start(byte clk, byte dio) { release(clk); release(dio); low(dio); low(clk); }
void stop(byte clk, byte dio) { low(clk); low(dio); release(clk); release(dio); }
void send(byte clk, byte dio, byte value) {
  for (byte i = 0; i < 8; i++, value >>= 1) { low(clk); if (value & 1) release(dio); else low(dio); release(clk); }
  low(clk); release(dio); release(clk); low(clk); // ninth tick: the display answers
}
void showTemp(byte clk, byte dio, byte temp) {
  start(clk, dio); send(clk, dio, 0x40); stop(clk, dio);
  start(clk, dio); send(clk, dio, 0xC0);
  send(clk, dio, DIGITS[temp / 10]); send(clk, dio, DIGITS[temp % 10]); send(clk, dio, DEGREE); send(clk, dio, LETTER_C);
  stop(clk, dio);
  start(clk, dio); send(clk, dio, 0x88 | DISPLAY_BRIGHTNESS); stop(clk, dio);
}

// ---------- main program ----------
void setup() {
  pinMode(6, OUTPUT); // the display pins start out let go
}

void loop() {
  static unsigned long nextFrame = 0, nextTemps = 0;
  static bool chipTurn = true;
  unsigned long now = millis();
  if ((long)(now - nextFrame) >= 0) { nextFrame = now + 33; drawLights(now / 1000.0); }
  if ((long)(now - nextTemps) >= 0) { // drift by a degree so the numbers look alive
    nextTemps = now + 250; // the displays take turns, so the lights never pause for long
    float t = now / 1000.0;
    if (chipTurn) showTemp(CHIP_CLK, CHIP_DIO, CHIP_TEMP + round(sin(t / 4)));
    else showTemp(WATER_CLK, WATER_DIO, WATER_TEMP + round(sin(t / 4 - 1)));
    chipTurn = !chipTurn;
  }
  sleep_mode(); // rest until the next clock tick, about a millisecond away
}
