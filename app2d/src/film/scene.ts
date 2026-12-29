import { calc, DEFAULTS, fmtNum } from '../data/calc';
import { WORLD } from './camera';

/**
 * The film as one engineering schematic, described as plain data. Both renderers
 * (pixi/world.ts and Film.tsx) draw exactly this, so they cannot drift apart.
 *
 * Drawing rules: flat fills, one outline colour for equipment, colour only for fluids
 * (cool / hot / district heat), and every part that matters carries a label.
 */

export type P = [number, number];

export const INK = {
  bg: '#0b0e13',
  soil: '#101319',
  fill: '#141a23',
  well: '#0d1117',
  part: '#1d2531',
  line: '#7f8ba0',
  faint: '#3a4556',
  text: '#edeff3',
  sub: '#a3adbd',
  cool: '#7c8bff',
  hot: '#ff6b57',
  heat: '#ffb45c',
} as const;

export type Prim =
  | { k: 'rect'; x: number; y: number; w: number; h: number; r?: number; fill?: string; fa?: number; stroke?: string; sw?: number }
  | { k: 'line'; pts: P[]; stroke: string; sw: number; sa?: number }
  | { k: 'dot'; x: number; y: number; r: number; fill: string; stroke?: string; sw?: number }
  | { k: 'text'; s: string; x: number; y: number; size: number; fill: string; mono?: boolean; weight?: number; anchor?: 0 | 0.5 | 1 };

export interface Pipe {
  pts: P[];
  color: string;
  width: number;
}

/** A small mark that loops from y0 to y1 (bubbles rise, droplets fall, channel flow). */
export interface Mover {
  x: number;
  y0: number;
  y1: number;
  r: number;
  dur: number;
  off: number;
  color: string;
}

/** Labels that only show while the camera is on their shot. */
export interface LabelGroup {
  from: number;
  to: number;
  prims: Prim[];
}

const GROUND = WORLD.groundY;

/* ------------------------------------------------------------------ helpers */

const rect = (x: number, y: number, w: number, h: number, fill: string, o: { r?: number; fa?: number; stroke?: string; sw?: number } = {}): Prim => ({
  k: 'rect',
  x,
  y,
  w,
  h,
  fill,
  ...o,
});
const line = (pts: P[], stroke: string, sw: number, sa = 1): Prim => ({ k: 'line', pts, stroke, sw, sa });
const label = (s: string, x: number, y: number, size: number, anchor: 0 | 0.5 | 1 = 0, fill: string = INK.text): Prim => ({
  k: 'text',
  s,
  x,
  y,
  size,
  fill,
  anchor,
  weight: 600,
});
const note = (s: string, x: number, y: number, size: number, anchor: 0 | 0.5 | 1 = 0): Prim => ({ k: 'text', s, x, y, size, fill: INK.sub, anchor, weight: 450 });

/* ------------------------------------------------------------------ tanks */

const TANK = { w: 220, h: 340 };
const TANK_XS = [150, 410, 670, 930, 1190];
const TANK_Y = GROUND - TANK.h;
const FLUID_Y = 130; // liquid surface, tank-local
const BOARDS = [30, 74, 118, 162]; // tank-local x of each server board
const CHIP_Y = [192, 250];
const SUP_Y = 70;
const RET_Y = 104;
const SUP_DX = 40;
const RET_DX = 196;

function tank(x: number): Prim[] {
  const y = TANK_Y;
  return [
    rect(x, y, TANK.w, TANK.h, INK.fill, { r: 4, stroke: INK.line, sw: 2 }),
    // sealed interior: vapour above, fluid below
    rect(x + 12, y + 28, 196, 298, INK.well, { stroke: INK.faint, sw: 1 }),
    rect(x + 12, y + 28, 196, FLUID_Y - 28, INK.hot, { fa: 0.06 }),
    rect(x + 12, y + FLUID_Y, 196, 326 - FLUID_Y, INK.cool, { fa: 0.16 }),
    line([[x + 12, y + FLUID_Y], [x + 208, y + FLUID_Y]], INK.cool, 2),
    // server boards: two processors and a few memory rows
    ...BOARDS.flatMap((bx): Prim[] => [
      rect(x + bx, y + 164, 28, 150, INK.part, { r: 1.5, stroke: INK.faint, sw: 1 }),
      ...CHIP_Y.map((cy) => rect(x + bx + 5, y + cy, 18, 18, INK.hot, { r: 1.5 })),
      ...[222, 228, 280, 286, 292].map((my) => rect(x + bx + 5, y + my, 18, 2.5, INK.faint)),
    ]),
    // condenser coil: cool water in on the left, warm water out on the right
    line(
      [
        [x + SUP_DX, y],
        [x + SUP_DX, y + 48],
        [x + 176, y + 48],
        [x + 176, y + 62],
        [x + SUP_DX, y + 62],
        [x + SUP_DX, y + 76],
        [x + RET_DX, y + 76],
      ],
      INK.cool,
      4,
    ),
    line([[x + RET_DX, y + 76], [x + RET_DX, y]], INK.hot, 4),
    // sealed lid
    rect(x - 6, y - 8, TANK.w + 12, 16, INK.part, { r: 2, stroke: INK.line, sw: 2 }),
  ];
}

/* ------------------------------------------------------------------ plant + exchanger */

const PLANT = { x: 1540, y: 210, w: 880 };
const EX = { x: 1760, y: 380, w: 360, h: 300 };
const CHANNELS = 10;
const CH_W = (EX.w - 60) / CHANNELS;
const IN_Y = EX.y + 60;
const OUT_Y = EX.y + 240;

function exchanger(): Prim[] {
  const out: Prim[] = [];
  for (let i = 0; i < CHANNELS; i++) {
    out.push(rect(EX.x + 30 + i * CH_W, EX.y + 12, CH_W, EX.h - 24, i % 2 === 0 ? INK.hot : INK.heat, { fa: i % 2 === 0 ? 0.34 : 0.24 }));
  }
  for (let i = 0; i <= CHANNELS; i++) {
    const x = EX.x + 30 + i * CH_W;
    out.push(line([[x, EX.y + 12], [x, EX.y + EX.h - 12]], INK.line, 2));
  }
  out.push(rect(EX.x, EX.y, 30, EX.h, INK.part, { r: 2, stroke: INK.line, sw: 2 }));
  out.push(rect(EX.x + EX.w - 30, EX.y, 30, EX.h, INK.part, { r: 2, stroke: INK.line, sw: 2 }));
  return out;
}

/** Standard pump symbol: circle with a triangle pointing along the flow. */
const pump = (x: number, y: number, dir: 'up' | 'right'): Prim[] => [
  { k: 'dot', x, y, r: 18, fill: INK.fill, stroke: INK.line, sw: 2 },
  line(dir === 'up' ? [[x - 12, y + 7], [x, y - 14], [x + 12, y + 7], [x - 12, y + 7]] : [[x - 7, y - 12], [x + 14, y], [x - 7, y + 12], [x - 7, y - 12]], INK.line, 2),
];

/* ------------------------------------------------------------------ city */

export interface Building {
  x: number;
  w: number;
  h: number;
  /** 0..1 position of the heat front at which its windows light. */
  thr: number;
  windows: P[];
}

const HEIGHTS = [190, 310, 230, 420, 260, 170, 350, 240, 460, 200, 290, 380, 210, 330, 250];
export const WINDOW = { w: 16, h: 18 };
export const CITY: Building[] = HEIGHTS.map((h, i) => {
  const x = 2640 + i * 172;
  const w = 124;
  const windows: P[] = [];
  for (let y = 26; y < h - 46; y += 40) for (let c = 0; c < 3; c++) windows.push([x + 20 + c * 34, GROUND - h + y]);
  return { x, w, h, thr: i / HEIGHTS.length, windows };
});
const CITY_END = 2640 + (HEIGHTS.length - 1) * 172 + 124;
const MAIN_Y = 900;
const MAIN_RET_Y = 970;

/* ------------------------------------------------------------------ the drawing */

const X0 = -3200;
const X1 = 7600;

/** Drawn under the pipes. */
export const BACK: Prim[] = [
  rect(X0, -2400, X1 - X0, GROUND + 2400, INK.bg),
  rect(X0, GROUND, X1 - X0, 3600, INK.soil),
  line([[X0, GROUND], [X1, GROUND]], INK.line, 2),
  // data hall and plant room envelopes
  line([[-150, GROUND], [-150, 10], [1470, 10], [1470, GROUND]], INK.faint, 2),
  rect(PLANT.x, PLANT.y, PLANT.w, GROUND - PLANT.y, INK.well, { stroke: INK.faint, sw: 2 }),
  ...CITY.flatMap((b): Prim[] => [
    rect(b.x, GROUND - b.h, b.w, b.h, INK.fill, { stroke: INK.faint, sw: 2 }),
    ...b.windows.map(([x, y]) => rect(x, y, WINDOW.w, WINDOW.h, INK.part)),
    rect(b.x + b.w / 2 - 10, GROUND - 28, 20, 28, INK.part),
  ]),
];

export const PIPES: Pipe[] = [
  // supply header and drops, return drops and header
  { pts: [[1650, SUP_Y], [TANK_XS[0] + SUP_DX, SUP_Y]], color: INK.cool, width: 14 },
  ...TANK_XS.map((x): Pipe => ({ pts: [[x + SUP_DX, SUP_Y], [x + SUP_DX, TANK_Y]], color: INK.cool, width: 8 })),
  ...TANK_XS.map((x): Pipe => ({ pts: [[x + RET_DX, TANK_Y], [x + RET_DX, RET_Y]], color: INK.hot, width: 8 })),
  { pts: [[TANK_XS[0] + RET_DX, RET_Y], [1700, RET_Y], [1700, IN_Y], [EX.x, IN_Y]], color: INK.hot, width: 14 },
  { pts: [[EX.x, OUT_Y], [1650, OUT_Y], [1650, SUP_Y]], color: INK.cool, width: 14 },
  // district loop
  { pts: [[EX.x + EX.w, IN_Y], [2540, IN_Y], [2540, MAIN_Y], [CITY_END, MAIN_Y]], color: INK.heat, width: 18 },
  { pts: [[CITY_END, MAIN_RET_Y], [2470, MAIN_RET_Y], [2470, OUT_Y], [EX.x + EX.w, OUT_Y]], color: INK.cool, width: 14 },
  ...CITY.map((b): Pipe => ({ pts: [[b.x + b.w / 2, MAIN_Y], [b.x + b.w / 2, GROUND]], color: INK.heat, width: 7 })),
];

/** Drawn over the pipes. */
export const FRONT: Prim[] = [...TANK_XS.flatMap(tank), ...exchanger(), ...pump(1650, 300, 'up'), ...pump(2290, IN_Y, 'right')];

export const MOVERS: Mover[] = [
  ...TANK_XS.flatMap((tx, n) => [
    ...BOARDS.flatMap((bx, b) =>
      Array.from({ length: 6 }, (_, k): Mover => ({
        x: tx + bx + 9 + ((k * 5 + b * 3) % 11),
        y0: TANK_Y + CHIP_Y[k % 2],
        y1: TANK_Y + FLUID_Y + 3,
        r: 1.5 + (k % 3) * 0.6,
        dur: k % 2 ? 3.2 : 2.1,
        off: k * 0.53 + b * 0.37 + n * 0.21,
        color: INK.text,
      })),
    ),
    ...Array.from({ length: 5 }, (_, k): Mover => ({
      x: tx + 52 + k * 29,
      y0: TANK_Y + 80,
      y1: TANK_Y + FLUID_Y - 2,
      r: 1.6,
      dur: 1.5,
      off: k * 0.67 + n * 0.3,
      color: INK.cool,
    })),
  ]),
  // counter-flow in the exchanger channels
  ...Array.from({ length: CHANNELS }, (_, i) =>
    Array.from({ length: 5 }, (_, k): Mover => ({
      x: EX.x + 30 + (i + 0.5) * CH_W,
      y0: i % 2 === 0 ? EX.y + 18 : EX.y + EX.h - 18,
      y1: i % 2 === 0 ? EX.y + EX.h - 18 : EX.y + 18,
      r: 2.4,
      dur: 5,
      off: k,
      color: INK.text,
    })),
  ).flat(),
];

/** Callout to the left of the first tank, with a leader line to the part. */
function callout(title: string, sub: string, y: number, to: P): Prim[] {
  return [
    label(title, 104, y - 7, 12, 1),
    note(sub, 104, y + 7, 9, 1),
    line([[110, y], [132, y], to], INK.line, 1),
    { k: 'dot', x: to[0], y: to[1], r: 2.6, fill: INK.text },
  ];
}

const M = calc(DEFAULTS);
const T0 = TANK_XS[0];
const T2 = TANK_XS[2];

export const LABELS: LabelGroup[] = [
  { from: -1, to: 0.6, prims: [label('Sealed immersion tanks', 780, -75, 34, 0.5), note('cool water in, warm water out', 780, -32, 24, 0.5)] },
  {
    from: 0.6,
    to: 1.5,
    prims: [
      ...callout('Condenser coil', 'vapour turns back to liquid', TANK_Y + 40, [T0 + SUP_DX, TANK_Y + 55]),
      ...callout('Vapour space', 'sealed under the lid', TANK_Y + 92, [T0 + 24, TANK_Y + 104]),
      ...callout('Dielectric fluid', 'servers fully submerged', TANK_Y + 144, [T0 + 21, TANK_Y + 150]),
      ...callout('Processors', 'fluid boils on the hot surface', TANK_Y + 196, [T0 + BOARDS[0] + 6, TANK_Y + CHIP_Y[0] + 9]),
    ],
  },
  {
    from: 1.5,
    to: 2.6,
    prims: [
      label('Cool water supply', 985, SUP_Y - 28, 18),
      label('Warm return', 985, RET_Y + 30, 18),
      label('Cool in', T2 + SUP_DX + 14, 240, 18),
      label('Warm out', T2 + RET_DX + 14, 240, 18),
    ],
  },
  {
    from: 2.6,
    to: 3.5,
    prims: [label('Cool water supply', 170, SUP_Y - 28, 20), label('Warm return', 462, RET_Y + 34, 20)],
  },
  {
    from: 3.5,
    to: 4.6,
    prims: [
      label('From the tanks', EX.x, EX.y - 52, 18),
      note('flows down, gives up heat', EX.x, EX.y - 28, 13),
      label('To the city', EX.x + EX.w, EX.y - 52, 18, 1),
      note('flows up, picks up heat', EX.x + EX.w, EX.y - 28, 13, 1),
      label('Pump', 1622, 300, 15, 1),
      label('Pump', 2290, IN_Y - 36, 15, 0.5),
    ],
  },
  {
    from: 4.6,
    to: 6.6,
    prims: [
      label('Upper pipe: heat out to the city', 3440, MAIN_RET_Y + 42, 22),
      label('Lower pipe: cooled water back', 3440, MAIN_RET_Y + 76, 22),
    ],
  },
  { from: 6.6, to: 7.6, prims: [label(`${fmtNum(M.heatDeliveredMWh / 1000, 0)} GWh a year through one main`, 3950, MAIN_RET_Y + 50, 26, 0.5)] },
];

/** 0..1 visibility of a label group at film time t. */
export function labelAlpha(g: LabelGroup, t: number): number {
  const f = 0.18;
  return Math.min(1, Math.max(0, Math.min((t - g.from) / f, (g.to - t) / f)));
}

/** 0..1 how lit a building is at film time t. */
export function litAt(b: Building, t: number): number {
  const front = Math.max(0, (t - 5.9) / 2) * 1.25;
  return Math.min(1, Math.max(0, (front - b.thr) * 5));
}
