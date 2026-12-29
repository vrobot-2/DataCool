// DataCool tabletop mock-up, Arduino Uno R4 WiFi.
// Needs one library: in the Arduino IDE open Library Manager, search "Adafruit NeoPixel" and install it.
// Shows two made-up temperatures and runs 20 lights: bubbles in the tank, red out to the cooler, blue back.
// The dial sets how hard the made-up servers work: more load, more bubbles, more heat, faster water.
// The board's own LED matrix shows bubbles and a snowflake through the window in the bottom plate.
// The 3D page runs this same program in a simulated Arduino. No simulator for the R4 runs in a web page, so there it is
// compiled for the older Uno R3; the few lines that differ are marked with #ifdef (see poc/firmware.mjs).
#ifdef ARDUINO_ARCH_RENESAS
#include <Adafruit_NeoPixel.h>
#include <Arduino_LED_Matrix.h> // comes with the board
#else
#include <avr/sleep.h>
#endif

// ---------- things you may want to change ----------
const byte CHIP_CLK = 2, CHIP_DIO = 3, WATER_CLK = 4, WATER_DIO = 5; // display wires
const bool DIAL = true;                      // false: no dial fitted, the load stays at half
const byte CHIP_IDLE = 48, CHIP_FULL = 82, WATER_IDLE = 30, WATER_FULL = 50; // made-up values in Celsius; there are no sensors
const byte DISPLAY_BRIGHTNESS = 2;           // 0 to 7
const float BOOT = 5.6;                      // length of the start-up show in seconds; 0 for none
const int LED_LIMIT_MA = 200;                // most the lights may draw from USB; use 150 if the Uno restarts

// how fast the dots move without load and at full load, in lights per second
const float BUBBLES_IDLE = 0.5, BUBBLES_FULL = 3.2, FLOW_IDLE = 1.0, FLOW_FULL = 3.8;

// The dial is a 10k potentiometer. Its ends are fed from two pins, so it needs no 5V or GND of its own.
const byte DIAL_HIGH = 8, DIAL_LOW = 7, DIAL_PIN = A5;
float load = 0.5, heat = 0.5;    // 0 to 1. The heat follows the load slowly, as in a real tank
float boiled = 0, flowed = 0;    // how far the dots have moved so far, in lights

// The strip's data wire is on D6.
const byte LEDS = 20;
byte leds[LEDS * 3]; // green, red, blue for each light, in the order they are wired

// ---------- lights ----------
void setLed(byte i, float k, byte r, byte g, byte b) {
  leds[i * 3] = g * k + 0.5; leds[i * 3 + 1] = r * k + 0.5; leds[i * 3 + 2] = b * k + 0.5;
}

void limitCurrent() { // each colour draws up to 20 mA, and each light about 1 mA when dark
  unsigned long sum = 0;
  for (byte i = 0; i < sizeof leds; i++) sum += leds[i];
  unsigned long most = (LED_LIMIT_MA - LEDS) * 255UL / 20;
  if (sum > most) for (byte i = 0; i < sizeof leds; i++) leds[i] = leds[i] * most / sum;
}

#ifdef ARDUINO_ARCH_RENESAS
Adafruit_NeoPixel strip(LEDS, 6, NEO_GRB + NEO_KHZ800);
void sendLeds() {
  for (byte i = 0; i < LEDS; i++) strip.setPixelColor(i, leds[i * 3 + 1], leds[i * 3], leds[i * 3 + 2]);
  strip.show();
}
#else
void sendLeds() { // Uno R3: 20 clock ticks a bit at 16 MHz: high for 5 means 0, high for 13 means 1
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
#endif

// How bright a light is when the middle of a moving dot is this far past it (negative: still on its way). In lights.
// It eases in over `front` and out over `tail`. Squared at the end, because eyes see dim light as brighter than it is.
float glow(float past, float front, float tail) {
  float k = 1 - (past < 0 ? -past / front : past / tail);
  if (k <= 0) return 0;
  k = k * k * (3 - 2 * k);
  return k * k;
}

void readDial(float seconds) { // seconds since the last time
  float now = DIAL ? constrain((analogRead(DIAL_PIN) - 10) / 1003.0, 0, 1) : 0.5; // both ends of the dial are a little dead
  load += (now - load) * min(1, seconds * 8); // smooth, so a scratchy dial does not flicker
  heat += (load - heat) * min(1, seconds / 3);
  boiled += seconds * (BUBBLES_IDLE + (BUBBLES_FULL - BUBBLES_IDLE) * load);
  flowed += seconds * (FLOW_IDLE + (FLOW_FULL - FLOW_IDLE) * load);
}

float ease(float k) { k = constrain(k, 0, 1); return k * k * (3 - 2 * k); }

// Start-up: the tank fills from the bottom, then red runs out to the cooler and blue comes back. Then it blends into the normal show.
float bootLight(byte i, float t) {
  float from = i < 12 ? 0.9 + 0.3 * (i / 4 == 1 ? 3 - i % 4 : i % 4) : i < 16 ? 2.2 + 0.25 * (i - 12) : 3.2 + 0.25 * (i - 16);
  float k = ease((t - from) / 0.5); return k * k * (i < 12 ? 0.3 : 0.8); // the tank stays softer, or its 12 lights use up the current
}

void drawLights(float t) {
  float strong = 0.3 + 0.7 * load, hot = 0.35 + 0.65 * heat;
  for (byte i = 0; i < 12; i++) { // the tank: three columns of four; the middle one is wired top to bottom
    byte column = i / 4, row = column == 1 ? 3 - i % 4 : i % 4;
    float head = fmod(boiled + column * 2.1, 6.4) - 1.6; // starts and ends out of sight
    setLed(i, 0.03 + 0.97 * strong * glow(head - row, 1.6, 1.8), 170, 200, 255);
  }
  float head = fmod(flowed, 4);
  for (byte i = 0; i < 4; i++) { // both tubes are wired in the direction the water runs
    float past = fmod(head - i + 5.5, 4) - 1.5; // the next dot fades in at the start while this one leaves at the end
    float k = 0.04 + 0.96 * glow(past, 1.5, 2.5);
    setLed(12 + i, k * hot, 255, 24, 8);
    setLed(16 + i, k, 10, 40, 255);
  }
  if (t < BOOT) {
    float mix = ease((t - BOOT + 1.2) / 1.2);
    for (byte i = 0; i < LEDS; i++) {
      byte g = leds[i * 3], r = leds[i * 3 + 1], b = leds[i * 3 + 2]; float k = bootLight(i, t);
      if (i < 12) setLed(i, k, 170, 200, 255); else if (i < 16) setLed(i, k, 255, 24, 8); else setLed(i, k, 10, 40, 255);
      leds[i * 3] += (g - leds[i * 3]) * mix; leds[i * 3 + 1] += (r - leds[i * 3 + 1]) * mix; leds[i * 3 + 2] += (b - leds[i * 3 + 2]) * mix;
    }
  }
  limitCurrent(); sendLeds();
}

// ---------- displays (TM1637) ----------
const byte DIGITS[10] = {0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F};
const byte DEGREE = 0x63, LETTER_C = 0x39;

// Wires are only ever pulled down or let go: resistors on the display board pull them back up, slowly, hence the waits.
void low(byte pin) { pinMode(pin, OUTPUT); digitalWrite(pin, LOW); delayMicroseconds(100); }
void release(byte pin) { pinMode(pin, INPUT); delayMicroseconds(100); }

void start(byte clk, byte dio) { release(clk); release(dio); low(dio); low(clk); }
void stop(byte clk, byte dio) { low(clk); low(dio); release(clk); release(dio); }
void send(byte clk, byte dio, byte value) {
  for (byte i = 0; i < 8; i++, value >>= 1) { low(clk); if (value & 1) release(dio); else low(dio); release(clk); }
  low(clk); release(dio); release(clk); low(clk); // ninth tick: the display answers
}
void show(byte clk, byte dio, const byte *four) {
  start(clk, dio); send(clk, dio, 0x40); stop(clk, dio);
  start(clk, dio); send(clk, dio, 0xC0);
  for (byte i = 0; i < 4; i++) send(clk, dio, four[i]);
  stop(clk, dio);
  start(clk, dio); send(clk, dio, 0x88 | DISPLAY_BRIGHTNESS); stop(clk, dio);
}

void showTemp(byte clk, byte dio, byte temp) {
  const byte four[4] = {DIGITS[temp / 10], DIGITS[temp % 10], DEGREE, LETTER_C}; show(clk, dio, four);
}
void showBoot(byte clk, byte dio, float t) { // a line runs round the display, then every segment lights up as a test
  const byte SEGMENT[12] = {0x01, 0x01, 0x01, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08, 0x08, 0x10, 0x20}, DIGIT[12] = {0, 1, 2, 3, 3, 3, 3, 2, 1, 0, 0, 0};
  byte four[4] = {0, 0, 0, 0};
  for (byte i = 0; i < 12; i++) if (t > i * 0.13) four[DIGIT[i]] |= SEGMENT[i];
  if (t > 1.8) for (byte i = 0; i < 4; i++) four[i] = 0x7F;
  show(clk, dio, four);
}

// ---------- the Uno's own LED matrix, 12 x 8 ----------
// Tip the model back and look at its underside: x runs 0 to 7 from left to right, y 0 to 11 from the back edge up.
#ifdef ARDUINO_ARCH_RENESAS
ArduinoLEDMatrix matrix;
#endif
byte dots[8][12];
const byte SNOWFLAKE[8] = {0x99, 0x5A, 0x3C, 0xFF, 0xFF, 0x3C, 0x5A, 0x99};

void drawMatrix(float t) {
  bool snow = t > BOOT ? fmod(t - BOOT, 10) > 7.5 : t > 2.4 && t < 4.4; // bubbles for 7.5 seconds, then a snowflake for 2.5
  for (byte x = 0; x < 8; x++) {
    float bubble = fmod(boiled * (1.7 + x * 5 % 8 * 0.25) + x * 5 % 8 * 1.7, 13) - 2; // each column boils at its own speed
    int surface = min(9, t * 6) + round(sin(t * 3 + x * 0.9)); // at start-up the liquid rises first
    for (byte y = 0; y < 12; y++)
      dots[x][y] = snow ? y >= 2 && y < 10 && (SNOWFLAKE[y - 2] >> x & 1) : y == surface || (y < surface - 1 && y == floor(bubble));
  }
#ifdef ARDUINO_ARCH_RENESAS
  matrix.renderBitmap(dots, 8, 12);
#endif
}

// ---------- main program ----------
void setup() {
  pinMode(6, OUTPUT); // the display pins start out let go
  pinMode(DIAL_HIGH, OUTPUT); digitalWrite(DIAL_HIGH, HIGH); pinMode(DIAL_LOW, OUTPUT); digitalWrite(DIAL_LOW, LOW);
#ifdef ARDUINO_ARCH_RENESAS
  strip.begin(); matrix.begin();
#endif
}

void loop() {
  static unsigned long nextFrame = 0, nextTemps = 0, nextDots = 0, last = 0;
  static bool chipTurn = true;
  unsigned long now = millis();
  float t = now / 1000.0;
  if ((long)(now - nextFrame) >= 0) { nextFrame = now + 20; readDial((now - last) / 1000.0); last = now; drawLights(t); }
  if ((long)(now - nextDots) >= 0) { nextDots = now + 100; drawMatrix(t); }
  if ((long)(now - nextTemps) >= 0) { // drift by a degree so the numbers look alive
    nextTemps = now + (now < BOOT * 1000 ? 65 : 500); // seldom, and one display at a time, so the lights never pause for long
    float up = BOOT > 0 ? ease((t - 2.6) / 2.4) : 1; // at start-up the numbers climb from 20
    float chip = CHIP_IDLE + (CHIP_FULL - CHIP_IDLE) * heat + sin(t / 4), water = WATER_IDLE + (WATER_FULL - WATER_IDLE) * heat + sin(t / 4 - 1);
    byte clk = chipTurn ? CHIP_CLK : WATER_CLK, dio = chipTurn ? CHIP_DIO : WATER_DIO;
    if (BOOT > 0 && t < 2.6) showBoot(clk, dio, t); else showTemp(clk, dio, round(20 + ((chipTurn ? chip : water) - 20) * up));
    chipTurn = !chipTurn;
  }
#ifndef ARDUINO_ARCH_RENESAS
  sleep_mode(); // rest until the next clock tick, about a millisecond away
#endif
}
