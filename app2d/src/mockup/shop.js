// What to buy. This is the only place with prices: change one here and the table and the total follow.
// price: a number was seen on Amazon on 29 December 2026 (that date is also in index.html); [low, high] is an estimate. extra: not in the total.
export const PARTS = [ // name, what to check, how many, Amazon id, price, extra
  ['Arduino Uno R4 WiFi', 'ABX00087; no cable included', 1, 'B0C8V88Z9D', 27.5],
  ['Yuuhseel TM1637 displays, 6-pack', '0.36 inch, 42 × 24 mm board; the rest are spares', 2, 'B0FQNP3B4C', 9.99],
  ['SEZO WS2812B LED strip, 1 m', '5 V, 60 per metre, 10 mm wide, IP30', '20 LEDs', 'B097BX7LRT', 8.99],
  ['EDGELEC jumper wires', 'choose 30 cm, mixed ends; one needs a socket at both ends', 14, 'B07GD2PGY4', 8.99],
  ['330 Ω resistors, 10-pack', '1/4 W, in the LED data line; if it is out of stock, <a href="https://www.amazon.com/dp/B071YZ1D3H" target="_blank" rel="noopener noreferrer">try this one</a>', 1, 'B00CVZ4134', [4, 6]],
  ['ALLECIN potentiometers with knobs', '10k linear (B10K), 6 mm shaft, 15 mm long, M7 thread; 35 pieces in all', 1, 'B0D6WB7SZJ', 8.99],
  ['uxcell clear tube, 305 mm', '16 mm outside, 12 mm inside; cut two 79 mm pieces', 1, 'B0FC1J6BM6', 6.79],
  ['Tenn Well craft wire, copper tone', '3 mm, for the coil', '310 mm', 'B0B11NQRFP', 11.99],
  ['Full-sheet sticker paper, letter size', 'plain white, for laser and inkjet; you need 2 or 3 of the 100 sheets', '2–3 sheets', 'B07Q61L831', 13.9],
  ['Stick-on rubber feet, 1/2 inch', 'optional, for the bottom plate; not in the total', 4, 'B08118NL2B', 6.99, true],
  ['BaYiToo aluminium knobs', 'only if the included knobs don’t fit; 6 mm hole, at most 16 mm wide; not in the total', 1, 'B0F7LPVD6Y', 9.99, true],
];
export const forClearTubes = (name) => name.includes('clear tube'); // not needed with printed tubes
export const link = (id) => `https://www.amazon.com/dp/${id}`;
export const cost = (p) => (Array.isArray(p) ? `about $${p[0]}–${p[1]}` : `$${p.toFixed(2)}`);
export const total = (tubes) => `$${Math.round(PARTS.reduce((sum, [name, , , , p, extra]) => sum + (extra || (tubes === 'printed' && forClearTubes(name)) ? 0 : Array.isArray(p) ? (p[0] + p[1]) / 2 : p), 0))}`; // an estimate counts as its middle
