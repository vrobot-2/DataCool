/**
 * Single source of truth for the Spec Sheet.
 * Copy, $ figures (from calc.ts), colours, metrics and camera waypoints live here.
 *
 * UPDATED for polish round: 9 scroll sections (intro, rack, manifold, hall, plant,
 * follow, underground, city, close) + calculator section. Camera driven by shots.ts,
 * but placeholder cameras kept here until ts-stage delivers the spline rig.
 */

/**
 * Coordinate convention: three.js Y-up metres. Blender (x, y, z) → three (x, z, −y).
 * Camera waypoints are placeholders until ts-stage replaces them with shots.ts.
 */
export type Vec3 = [number, number, number];

export interface CameraKey {
  position: Vec3;
  target: Vec3;
}

export interface Shot {
  id: string;
  position: Vec3;
  target: Vec3;
  /** Hold zone fraction (0..1) where camera is almost still. */
  hold?: number;
  /** Anchor point for the hero figure in 3D. */
  heroAnchor?: Vec3;
  /** Field of view override (default 34°). */
  fov?: number;
}

export interface Metric {
  label: string;
  value: number;
  unit: string;
  decimals?: number;
  /** Shown before the number, e.g. "$". */
  prefix?: string;
}

export interface SpecRow {
  key: string;
  text: string;
}

export interface PhaseData {
  /** DOM id + stable key. */
  id: string;
  /** Display index (0..8). */
  index: number;
  /** Maps to Shot index in shots.ts; placeholder cameras here until delivered. */
  shotIndex: number;
  eyebrowNo: string;
  eyebrow: string;
  /** Logical lines; rendered joined with <br>. */
  title: string[];
  lede: string;
  specs: SpecRow[];
  accent: string;
  stripTitle: string;
  metrics: [Metric, Metric];
  /** Placeholder camera until shots.ts replaces it. */
  camera: CameraKey;
}

/**
 * Re-derive all numbers from calc(DEFAULTS) so the scroll story and calculator agree.
 * Import calc for the hero figures and calculator; keep this derive() for the phases
 * array until we fully switch to importing calc outputs.
 */
import { calc, DEFAULTS, fmtUsd, fmtNum, roundTens } from './calc';

const M = calc(DEFAULTS);
const A = DEFAULTS;

const rnd = (v: number, d = 0) => Math.round(v * 10 ** d) / 10 ** d;
const fmt = (v: number, d = 0) => fmtNum(v, d);
const usd = (v: number) => fmtUsd(v);
const pct = (v: number, d = 0) => `${fmt(v * 100, d)} %`;
const $metric = (label: string, v: number, d = 1): Metric => ({
  label,
  prefix: '$',
  value: rnd(v / 1e6, d),
  unit: 'M / yr',
  decimals: d,
});

/**
 * Nine scroll sections (0..8) mapping to 9 shots (intro, rack, manifold, hall,
 * plant, follow, underground, city, close). cameraT runs continuously 0..8.
 * The calculator section follows (no 3D shot).
 */
export const PHASES: PhaseData[] = [
  {
    id: 'intro',
    index: 0,
    shotIndex: 0,
    eyebrowNo: '00',
    eyebrow: 'System overview',
    title: ['Chips in a bath.', 'Heat boils away.'],
    lede: `Two-phase immersion cooling in a sealed tank. On a ${A.itMW} MW campus we model PUE falling from ${M.pueBefore.toFixed(2)} to ${M.pueAfter.toFixed(2)}.`,
    specs: [
      { key: '01', text: 'PFAS-free fluid blends boil right at the chip' },
      { key: '02', text: `Modelled PUE ${M.pueBefore.toFixed(2)} → ${M.pueAfter.toFixed(2)}, cooling overhead only` },
      { key: '03', text: `${usd(M.operatorCashUsd)} / yr modelled · ${fmt(M.paybackYears, 1)} yr payback` },
    ],
    accent: '#7C8BFF',
    stripTitle: 'System overview',
    metrics: [
      { label: 'IT load', value: A.itMW, unit: 'MW' },
      { label: 'PUE reduction', value: rnd(M.pueCut * 100, 1), unit: '%', decimals: 1 },
    ],
    camera: { position: [4.4, 1.6, 3.9], target: [0, 0.9, 0] },
  },
  {
    id: 'rack',
    index: 1,
    shotIndex: 1,
    eyebrowNo: '01',
    eyebrow: 'The tank',
    title: ['Two-phase immersion'],
    lede: `Servers sit in a volatile dielectric fluid. It boils at the hot silicon and the vapour carries the heat away, with no server fans and no room air-conditioning for that heat.`,
    specs: [
      { key: '01', text: 'Servers fully submerged in a sealed tank' },
      { key: '02', text: 'Design target: more than 1,000 W/cm² of heat removal' },
      { key: '03', text: `${fmt(M.coolingSavedMWh)} MWh / yr of cooling electricity avoided (modelled)` },
    ],
    accent: '#FF6B57',
    stripTitle: 'Immersion tank',
    metrics: [
      { label: 'Heat flux target', prefix: '>', value: 1000, unit: 'W/cm²' },
      $metric('Cooling saved', M.coolingSavedUsd),
    ],
    camera: { position: [-3.2, 1.35, -3.55], target: [-3.2, 1.2, -2.2] },
  },
  {
    id: 'manifold',
    index: 2,
    shotIndex: 2,
    eyebrowNo: '02',
    eyebrow: 'Recovery',
    title: ['Sealed vapour recovery'],
    lede: `Vapour rises to a condenser coil, turns back to liquid and rains into the bath. A separate water loop carries the heat away, ${fmt(M.heatMWth, 1)} MW of it recovered for reuse.`,
    specs: [
      { key: '01', text: 'Condense, drip back, boil again' },
      { key: '02', text: 'Design targets: no PFAS, GWP below 1, no ozone depletion' },
      { key: '03', text: `Loop pumping ${fmt(M.pumpKW, 0)} kW · ${usd(M.pumpUsd)} / yr` },
    ],
    accent: '#8FA2FF',
    stripTitle: 'Vapour recovery',
    metrics: [
      { label: 'GWP target', prefix: '<', value: 1, unit: '' },
      $metric('Pumping cost', M.pumpUsd, 2),
    ],
    camera: { position: [-3.2, 1.35, 2.35], target: [-3.2, 1.15, -1.5] },
  },
  {
    id: 'hall',
    index: 3,
    shotIndex: 3,
    eyebrowNo: '03',
    eyebrow: 'Data hall',
    title: ['At scale'],
    lede: `Row after row of sealed tanks. Their condensers feed overhead headers that collect ${fmt(M.capturedMWth, 1)} MW and route it to the plant room.`,
    specs: [
      { key: '01', text: 'Built for AI and LLM training halls and large cloud sites' },
      { key: '02', text: `${fmt(M.capturedMWth, 1)} MW of heat recovered from the tanks` },
      { key: '03', text: 'Overhead insulated headers carry it to the exchanger' },
    ],
    accent: '#7C8BFF',
    stripTitle: 'Data hall',
    metrics: [
      { label: 'Heat recovered', value: rnd(M.capturedMWth, 1), unit: 'MW' },
      { label: 'PUE (modelled)', value: rnd(M.pueAfter, 2), unit: '', decimals: 2 },
    ],
    camera: { position: [-10, 2, -8], target: [-3, 1, -2] },
  },
  {
    id: 'plant',
    index: 4,
    shotIndex: 4,
    eyebrowNo: '04',
    eyebrow: 'Exchange',
    title: ['A second life for heat'],
    lede: `Optional heat reuse: the condenser loop hands ${pct(0.964, 1)} of its heat across a metal plate to a district loop. The two never mix.`,
    specs: [
      { key: '01', text: 'Counter-flow plate core, 72 plates' },
      { key: '02', text: `${fmt(M.heatMWh)} MWh / yr sold at $${A.heatUsdPerMWh} / MWh` },
      { key: '03', text: `${usd(M.heatRevenueUsd)} / yr heat revenue` },
    ],
    accent: '#FFC266',
    stripTitle: 'The exchange',
    metrics: [
      { label: 'Effectiveness', value: 96.4, unit: '%', decimals: 1 },
      $metric('Heat revenue', M.heatRevenueUsd),
    ],
    camera: { position: [1.5, 2.2, 2.35], target: [0, 0.85, 0] },
  },
  {
    id: 'follow',
    index: 5,
    shotIndex: 5,
    eyebrowNo: '05',
    eyebrow: 'Pipe-follow',
    title: ['Into the ground'],
    lede: `Where a district network can use it, the supply main carries ${fmt(M.heatDeliveredMWh)} MWh / yr of heat through the wall, into the earth and under the street.`,
    specs: [
      { key: '01', text: 'Insulated supply main from plant room to mains' },
      { key: '02', text: `${fmt(M.heatDeliveredMWh)} MWh / yr delivered to the city` },
      { key: '03', text: 'Two pipes: heat out, cooled water back' },
    ],
    accent: '#FFB45C',
    stripTitle: 'Pipe-follow',
    metrics: [
      { label: 'Heat delivered', value: rnd(M.heatDeliveredMWh / 1000, 1), unit: 'GWh / yr' },
      { label: 'Mains length', value: rnd(M.mainsKm, 1), unit: 'km', decimals: 1 },
    ],
    camera: { position: [2, -3, 1], target: [0, -6, 0] },
  },
  {
    id: 'underground',
    index: 6,
    shotIndex: 6,
    eyebrowNo: '06',
    eyebrow: 'Underground',
    title: ['The mains'],
    lede: `Warm mains fan out under the street at −6 m. About ${fmt(M.mainsKm, 1)} km of pipe, glowing with heat, ready to deliver to ${fmt(roundTens(M.homes))} homes.`,
    specs: [
      { key: '01', text: `≈ ${fmt(M.mainsKm, 1)} km of insulated district heating mains` },
      { key: '02', text: `${fmt(M.co2Tonnes)} t CO₂ / yr avoided vs. gas boilers` },
      { key: '03', text: `${usd(M.gasAvoidedUsd)} / yr city gas bill avoided` },
    ],
    accent: '#FFB45C',
    stripTitle: 'Underground',
    metrics: [
      { label: 'Mains', value: rnd(M.mainsKm, 1), unit: 'km' },
      $metric('Gas avoided', M.gasAvoidedUsd),
    ],
    camera: { position: [15, -6, 10], target: [0, -6, 0] },
  },
  {
    id: 'city',
    index: 7,
    shotIndex: 7,
    eyebrowNo: '07',
    eyebrow: 'Reuse',
    title: ['District energy'],
    lede: `As the heat arrives, buildings light up. About ${fmt(roundTens(M.homes))} homes get heat, and the city stops burning ${usd(M.gasAvoidedUsd)} of gas a year.`,
    specs: [
      { key: '01', text: `${fmt(roundTens(M.homes))} homes heated with recovered data-centre heat` },
      { key: '02', text: `${fmt(M.co2Tonnes)} t CO₂ / yr avoided` },
      { key: '03', text: `${usd(M.carbonUsd)} / yr carbon value at $${A.carbonUsdPerT} / t` },
    ],
    accent: '#FFB45C',
    stripTitle: 'District energy',
    metrics: [
      { label: 'Homes heated', value: roundTens(M.homes), unit: '' },
      $metric('Carbon value', M.carbonUsd),
    ],
    camera: { position: [90, 110, 80], target: [-30, 0, -30] },
  },
  {
    id: 'close',
    index: 8,
    shotIndex: 8,
    eyebrowNo: '—',
    eyebrow: 'The case',
    title: [`PUE ${M.pueBefore.toFixed(2)} → ${M.pueAfter.toFixed(2)}.`, `${usd(M.operatorCashUsd)} / yr.`],
    lede: `Cooling saved ${usd(M.coolingSavedUsd)} + heat sold ${usd(M.heatRevenueUsd)} − pumping ${usd(M.pumpUsd)} = ${usd(M.operatorCashUsd)} / yr. Payback in ${fmt(M.paybackYears, 1)} years.`,
    specs: [
      { key: '→', text: 'Modelled · assumptions editable in calculator' },
    ],
    accent: '#FFB45C',
    stripTitle: 'The case',
    metrics: [
      { label: 'Payback', value: rnd(M.paybackYears, 1), unit: 'yr', decimals: 1 },
      $metric('Annual cash', M.operatorCashUsd),
    ],
    camera: { position: [90, 110, 80], target: [-30, 0, -30] },
  },
];

/**
 * Placeholder: Nine camera keys (one per shot). ts-stage will replace this with
 * a spline rig driven by shots.ts waypoints and hold zones.
 */
export const SHOTS: Shot[] = PHASES.map((p) => ({
  id: p.id,
  position: p.camera.position,
  target: p.camera.target,
  hold: 0.35,
}));

/** Continuous camera parameter runs 0..8 across the 9 scroll sections. */
export const PHASE_COUNT = 9;
