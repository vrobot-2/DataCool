/**
 * Camera for the 2D film: a scroll-driven pan/zoom across one long "world".
 * t runs 0..8 (one integer per phase). Between waypoints we ease with a dwell
 * so every shot holds still for a moment, then moves.
 *
 * Each shot is framed so its subject sits clear of the copy panel (left on even
 * phases, right on odd ones) and above the big figure.
 */
export interface Waypoint {
  /** world-space centre */
  x: number;
  y: number;
  /** visible world width at 16:9 (zoom: smaller = closer) */
  w: number;
  /** centre x on portrait screens, where the panel sits above the drawing */
  xm?: number;
}

export const WORLD = { groundY: 700 };

export const WAYPOINTS: Waypoint[] = [
  { x: 330, y: 470, w: 2750, xm: 780 }, // 0 intro: the row of tanks
  { x: 276, y: 497, w: 1000, xm: 260 }, // 1 tank: chips in the bath
  { x: 786, y: 430, w: 1700, xm: 780 }, // 2 condenser + headers
  { x: 860, y: 500, w: 2100, xm: 780 }, // 3 data hall row
  { x: 1850, y: 550, w: 1400, xm: 1940 }, // 4 plant room + exchanger
  { x: 2760, y: 840, w: 1600 }, // 5 follow the pipe out and down
  { x: 3560, y: 1010, w: 1900 }, // 6 underground main
  { x: 3850, y: 690, w: 2900 }, // 7 the city
  { x: 2500, y: 700, w: 5600 }, // 8 close: whole story
];

const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));
const smooth = (x: number) => x * x * (3 - 2 * x);

/** Dwell: hold the shot for the first 28 % and last 12 %, move in between. */
export function shotEase(f: number) {
  return smooth(clamp((f - 0.28) / 0.6, 0, 1));
}

export function cameraAt(t: number, portrait = false): { x: number; y: number; w: number } {
  const tt = clamp(t, 0, WAYPOINTS.length - 1);
  const i = Math.min(WAYPOINTS.length - 2, Math.floor(tt));
  const s = shotEase(tt - i);
  const a = WAYPOINTS[i];
  const b = WAYPOINTS[i + 1];
  const ax = portrait ? (a.xm ?? a.x) : a.x;
  const bx = portrait ? (b.xm ?? b.x) : b.x;
  return {
    x: ax + (bx - ax) * s,
    y: a.y + (b.y - a.y) * s,
    w: Math.exp(Math.log(a.w) + (Math.log(b.w) - Math.log(a.w)) * s),
  };
}
