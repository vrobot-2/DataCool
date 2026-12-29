import { Container, Graphics, Text } from 'pixi.js';
import { BACK, CITY, FRONT, INK, LABELS, MOVERS, PIPES, WINDOW, labelAlpha, litAt, type Prim } from '../scene';
import { makePath, pathAt, type P } from './util';

/** WebGL drawing of film/scene.ts. */
export interface World {
  root: Container;
  update(t: number, time: number): void;
  destroy(): void;
}

const MONO = '"IBM Plex Mono", ui-monospace, Consolas, monospace';
const SANS = 'Archivo, ui-sans-serif, system-ui, sans-serif';
const FLOW_SPEED = 45; // world units / second
const FLOW_GAP = 44;

function draw(layer: Container, prims: Prim[]) {
  let g = new Graphics();
  layer.addChild(g);
  for (const p of prims) {
    if (p.k === 'rect') {
      const shape = () => (p.r ? g.roundRect(p.x, p.y, p.w, p.h, p.r) : g.rect(p.x, p.y, p.w, p.h));
      if (p.fill) shape().fill({ color: p.fill, alpha: p.fa ?? 1 });
      if (p.stroke) shape().stroke({ width: p.sw ?? 1, color: p.stroke });
    } else if (p.k === 'line') {
      g.moveTo(p.pts[0][0], p.pts[0][1]);
      for (const [x, y] of p.pts.slice(1)) g.lineTo(x, y);
      g.stroke({ width: p.sw, color: p.stroke, alpha: p.sa ?? 1, cap: 'round', join: 'round' });
    } else if (p.k === 'dot') {
      g.circle(p.x, p.y, p.r).fill(p.fill);
      if (p.stroke) g.circle(p.x, p.y, p.r).stroke({ width: p.sw ?? 1, color: p.stroke });
    } else {
      const t = new Text({
        text: p.s,
        style: { fontFamily: p.mono ? MONO : SANS, fontSize: p.size, fontWeight: String(p.weight ?? 500) as '500', fill: p.fill },
      });
      t.resolution = 5;
      t.anchor.set(p.anchor ?? 0, 0.5);
      t.position.set(p.x, p.y);
      layer.addChild(t);
      g = new Graphics(); // keep paint order: anything after the text goes above it
      layer.addChild(g);
    }
  }
}

export function buildWorld(): World {
  const root = new Container();
  const layer = () => root.addChild(new Container());

  draw(layer(), BACK);

  // windows that light up as heat arrives
  const windows = layer();
  const lit = CITY.map((b) => {
    const g = new Graphics();
    for (const [x, y] of b.windows) g.rect(x, y, WINDOW.w, WINDOW.h);
    g.fill(INK.heat);
    windows.addChild(g);
    return g;
  });

  const pipes = layer();
  const flows = PIPES.map((p) => {
    draw(pipes, [
      { k: 'line', pts: p.pts, stroke: INK.bg, sw: p.width + 8 },
      { k: 'line', pts: p.pts, stroke: p.color, sw: p.width, sa: 0.35 },
      { k: 'line', pts: p.pts, stroke: p.color, sw: p.width * 0.4 },
    ]);
    const path = makePath(p.pts);
    const n = Math.max(1, Math.round(path.length / FLOW_GAP));
    const dots = Array.from({ length: n }, () => {
      const g = new Graphics().circle(0, 0, p.width * 0.17).fill(INK.text);
      pipes.addChild(g);
      return g;
    });
    return { path, dots };
  });

  draw(layer(), FRONT);

  const moving = layer();
  const movers = MOVERS.map((m) => {
    const g = new Graphics().circle(0, 0, m.r).fill(m.color);
    g.x = m.x;
    moving.addChild(g);
    return g;
  });

  const labels = LABELS.map((group) => {
    const c = layer();
    draw(c, group.prims);
    return c;
  });

  const at: P = [0, 0];
  return {
    root,
    update(t, time) {
      lit.forEach((g, i) => (g.alpha = litAt(CITY[i], t)));
      labels.forEach((c, i) => {
        c.alpha = labelAlpha(LABELS[i], t);
        c.visible = c.alpha > 0;
      });
      MOVERS.forEach((m, i) => {
        const f = ((time + m.off) / m.dur) % 1;
        movers[i].y = m.y0 + (m.y1 - m.y0) * f;
        movers[i].alpha = 0.85 * Math.min(1, f * 8, (1 - f) * 8);
      });
      for (const { path, dots } of flows) {
        const gap = path.length / dots.length;
        dots.forEach((d, i) => {
          pathAt(path, (time * FLOW_SPEED + i * gap) % path.length, at);
          d.position.set(at[0], at[1]);
        });
      }
    },
    destroy() {
      root.destroy({ children: true });
    },
  };
}
