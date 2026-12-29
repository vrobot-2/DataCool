import { memo, useEffect, useRef, type MutableRefObject } from 'react';
import { cameraAt } from './camera';
import { BACK, CITY, FRONT, INK, LABELS, MOVERS, PIPES, WINDOW, labelAlpha, litAt, type P, type Prim } from './scene';
import './film.css';

/** SVG drawing of film/scene.ts: the fallback when WebGL is unavailable (?renderer=svg). */

const points = (pts: P[]) => pts.map((p) => p.join(',')).join(' ');

function Shape({ p }: { p: Prim }) {
  switch (p.k) {
    case 'rect':
      return <rect x={p.x} y={p.y} width={p.w} height={p.h} rx={p.r} fill={p.fill ?? 'none'} fillOpacity={p.fa} stroke={p.stroke} strokeWidth={p.sw} />;
    case 'line':
      return (
        <polyline points={points(p.pts)} fill="none" stroke={p.stroke} strokeWidth={p.sw} strokeOpacity={p.sa} strokeLinecap="round" strokeLinejoin="round" />
      );
    case 'dot':
      return <circle cx={p.x} cy={p.y} r={p.r} fill={p.fill} stroke={p.stroke} strokeWidth={p.sw} />;
    case 'text':
      return (
        <text
          x={p.x}
          y={p.y}
          fill={p.fill}
          fontSize={p.size}
          fontWeight={p.weight}
          fontFamily={p.mono ? 'var(--mono)' : 'var(--sans)'}
          textAnchor={p.anchor === 1 ? 'end' : p.anchor === 0.5 ? 'middle' : 'start'}
          dominantBaseline="central"
        >
          {p.s}
        </text>
      );
  }
}

const Shapes = ({ prims }: { prims: Prim[] }) => (
  <>
    {prims.map((p, i) => (
      <Shape key={i} p={p} />
    ))}
  </>
);

const World = memo(function World() {
  return (
    <>
      <Shapes prims={BACK} />
      {CITY.map((b) => (
        <g key={b.x} data-lit>
          {b.windows.map(([x, y]) => (
            <rect key={`${x} ${y}`} x={x} y={y} width={WINDOW.w} height={WINDOW.h} fill={INK.heat} />
          ))}
        </g>
      ))}
      {PIPES.map((p, i) => (
        <g key={i} fill="none" strokeLinecap="round" strokeLinejoin="round">
          <polyline points={points(p.pts)} stroke={INK.bg} strokeWidth={p.width + 8} />
          <polyline points={points(p.pts)} stroke={p.color} strokeWidth={p.width} strokeOpacity={0.35} />
          <polyline points={points(p.pts)} stroke={p.color} strokeWidth={p.width * 0.4} />
          <polyline points={points(p.pts)} stroke={INK.text} strokeWidth={p.width * 0.34} className="flow" />
        </g>
      ))}
      <Shapes prims={FRONT} />
      {MOVERS.map((m, i) => (
        <circle key={i} cx={m.x} cy={m.y0} r={m.r} fill={m.color}>
          <animate attributeName="cy" values={`${m.y0};${m.y1}`} dur={`${m.dur}s`} begin={`${-m.off}s`} repeatCount="indefinite" />
          <animate attributeName="opacity" values="0;.85;.85;0" keyTimes="0;.12;.88;1" dur={`${m.dur}s`} begin={`${-m.off}s`} repeatCount="indefinite" />
        </circle>
      ))}
      {LABELS.map((g, i) => (
        <g key={i} data-label>
          <Shapes prims={g.prims} />
        </g>
      ))}
    </>
  );
});

export function Film({ cameraT }: { cameraT: MutableRefObject<number> }) {
  const svg = useRef<SVGSVGElement | null>(null);

  useEffect(() => {
    const el = svg.current;
    if (!el) return;
    const lit = Array.from(el.querySelectorAll<SVGGElement>('[data-lit]'));
    const labels = Array.from(el.querySelectorAll<SVGGElement>('[data-label]'));
    let raf = 0;
    let t = 0;
    const tick = () => {
      t += (cameraT.current - t) * 0.14;
      if (Math.abs(cameraT.current - t) < 0.0005) t = cameraT.current;
      const aspect = (el.clientWidth || 1440) / (el.clientHeight || 900);
      const cam = cameraAt(t, aspect < 1);
      const h = cam.w * 0.5625; // keep the landscape vertical framing; crop horizontally
      const w = h * aspect;
      el.setAttribute('viewBox', `${(cam.x - w / 2).toFixed(2)} ${(cam.y - h / 2).toFixed(2)} ${w.toFixed(2)} ${h.toFixed(2)}`);
      lit.forEach((g, i) => (g.style.opacity = litAt(CITY[i], t).toFixed(3)));
      labels.forEach((g, i) => (g.style.opacity = labelAlpha(LABELS[i], t).toFixed(3)));
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [cameraT]);

  return (
    <svg ref={svg} className="film" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" role="img" aria-label="Schematic of the DataCool loop: immersion tanks, heat exchanger, district heating">
      <World />
    </svg>
  );
}
