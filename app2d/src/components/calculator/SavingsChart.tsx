import { useEffect, useRef } from 'react';
import { fmtNum, fmtUsd, type CalcOutputs } from '../../data/calc';

const W = 720;
const H = 320;
const PAD = { top: 24, right: 24, bottom: 40, left: 68 };

/** Round tick values covering [min, max]. */
function ticks(min: number, max: number, count = 5): number[] {
  const raw = (max - min) / count || 1;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = ([1, 2, 5, 10].find((m) => m * mag >= raw) ?? 10) * mag;
  const out: number[] = [];
  for (let v = Math.floor(min / step) * step; v < max + step; v += step) out.push(Math.round(v / step) * step);
  return out;
}

/**
 * Where the heat goes (four steps, in MW) and the running cash position year by year.
 * The year can be played, dragged on the slider or read off by pointing at the chart.
 */
export function SavingsChart({
  outputs,
  year,
  onYearChange,
  playing,
  onPlay,
  onPause,
  onPlayComplete,
}: {
  outputs: CalcOutputs;
  year: number;
  onYearChange: (y: number) => void;
  playing: boolean;
  onPlay: () => void;
  onPause: () => void;
  onPlayComplete: () => void;
}) {
  const { series, energy, capexUsd, operatorCashUsd, paybackYears } = outputs;
  const maxYear = Math.max(1, series.length - 1);
  const at = Math.min(year, maxYear);
  const net = -capexUsd + at * operatorCashUsd;

  // latest values in refs so the animation loop never restarts mid-play
  const yearRef = useRef(year);
  yearRef.current = year;
  const cb = useRef({ onYearChange, onPlayComplete });
  cb.current = { onYearChange, onPlayComplete };
  useEffect(() => {
    if (!playing) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      cb.current.onYearChange(maxYear);
      cb.current.onPlayComplete();
      return;
    }
    let raf = 0;
    let last = 0;
    const step = (now: number) => {
      const dt = last ? Math.min(0.1, (now - last) / 1000) : 0;
      last = now;
      const next = Math.min(maxYear, yearRef.current + dt * 2.5);
      yearRef.current = next;
      cb.current.onYearChange(next);
      if (next >= maxYear) cb.current.onPlayComplete();
      else raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [playing, maxYear]);

  const end = series[series.length - 1].cumNetUsd;
  const yt = ticks(Math.min(-capexUsd, end), Math.max(0, end));
  const lo = yt[0];
  const hi = yt[yt.length - 1];
  const x = (v: number) => PAD.left + (v / maxYear) * (W - PAD.left - PAD.right);
  const y = (v: number) => PAD.top + ((hi - v) / (hi - lo || 1)) * (H - PAD.top - PAD.bottom);
  const pays = paybackYears <= maxYear;
  const finished = at >= maxYear - 0.001;

  const steps = [
    { name: 'Servers', mw: energy.itMW, text: 'heat produced' },
    { name: 'Immersion tanks', mw: energy.capturedMW, text: 'recovered for reuse' },
    { name: 'Heat exchanger', mw: energy.exchangedMW, text: 'passed to the city loop' },
    { name: 'City', mw: energy.deliveredMW, text: 'used for heating' },
  ];

  return (
    <div className="sv">
      <h3 className="sv-title">Where the heat goes</h3>
      <ol className="sv-flow">
        {steps.map((s) => (
          <li key={s.name}>
            <span>{s.name}</span>
            <b>{fmtNum(s.mw, 1)} MW</b>
            <small>{s.text}</small>
          </li>
        ))}
      </ol>

      <div className="sv-head">
        <h3 className="sv-title">Running cash position</h3>
        <p>
          Year {fmtNum(at, 1)}: <b>{fmtUsd(net)}</b> {net < 0 ? 'still to recover' : 'ahead'}
        </p>
      </div>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="sv-chart"
        role="img"
        aria-label={`Cash position starts at ${fmtUsd(-capexUsd)} and reaches ${fmtUsd(end)} after ${maxYear} years. ${pays ? `Payback at year ${fmtNum(paybackYears, 1)}.` : 'It does not pay back in this period.'}`}
        onPointerMove={(e) => {
          const box = e.currentTarget.getBoundingClientRect();
          const v = ((((e.clientX - box.left) / box.width) * W - PAD.left) / (W - PAD.left - PAD.right)) * maxYear;
          if (playing) onPause();
          onYearChange(Math.min(maxYear, Math.max(0, v)));
        }}
      >
        {yt.map((v) => (
          <g key={v}>
            <line x1={PAD.left} x2={W - PAD.right} y1={y(v)} y2={y(v)} className={v === 0 ? 'sv-zero' : 'sv-grid'} />
            <text x={PAD.left - 10} y={y(v)} textAnchor="end" dominantBaseline="central">
              {v === 0 ? '$0' : fmtUsd(v, 0)}
            </text>
          </g>
        ))}
        {series.map((p) => (
          <text key={p.year} x={x(p.year)} y={H - 16} textAnchor="middle">
            {p.year === 0 ? 'Start' : p.year}
          </text>
        ))}
        <line x1={x(0)} y1={y(-capexUsd)} x2={x(maxYear)} y2={y(end)} className="sv-line sv-line--rest" />
        <line x1={x(0)} y1={y(-capexUsd)} x2={x(at)} y2={y(net)} className="sv-line" />
        {pays && (
          <g>
            <circle cx={x(paybackYears)} cy={y(0)} r={5} className="sv-pay" />
            <text x={x(paybackYears) - 12} y={y(0) - 16} textAnchor="end" className="sv-strong">
              Payback, year {fmtNum(paybackYears, 1)}
            </text>
          </g>
        )}
        <line x1={x(at)} x2={x(at)} y1={PAD.top} y2={H - PAD.bottom} className="sv-cursor" />
        <circle cx={x(at)} cy={y(net)} r={6} className="sv-dot" />
      </svg>

      <div className="fc-controls">
        <button
          type="button"
          className="fc-play"
          onClick={() => {
            if (playing) return onPause();
            if (finished) onYearChange(0);
            onPlay();
          }}
        >
          {playing ? 'Pause' : finished ? 'Replay' : 'Play the years'}
        </button>
        <input
          type="range"
          min={0}
          max={maxYear}
          step={0.1}
          value={at}
          onChange={(e) => {
            onPause();
            onYearChange(parseFloat(e.target.value));
          }}
          className="fc-slider"
          aria-label="Year"
        />
        <span className="fc-year">
          Year {fmtNum(at, 1)} of {maxYear}
        </span>
      </div>

      <details className="sv-table">
        <summary>Show as a table</summary>
        <table>
          <thead>
            <tr>
              <th scope="col">Year</th>
              <th scope="col">Cash position</th>
            </tr>
          </thead>
          <tbody>
            {series.map((p) => (
              <tr key={p.year}>
                <td>{p.year}</td>
                <td>{fmtUsd(p.cumNetUsd)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  );
}
