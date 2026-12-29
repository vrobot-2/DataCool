import { CONSTANTS, fmtNum, fmtUsd, fmtYears, type CalcOutputs } from '../../data/calc';
import './charts.css';

interface Row {
  label: string;
  value: number;
  text: string;
  /** Baseline or cost rows are drawn in neutral grey. */
  muted?: boolean;
}

/** Labelled horizontal bars from a shared zero. Every value is printed. */
function Bars({ title, sub, rows }: { title: string; sub: string; rows: Row[] }) {
  const max = Math.max(...rows.map((r) => r.value), 1e-9);
  return (
    <div className="chart">
      <h3 className="chart-title">{title}</h3>
      <p className="chart-sub">{sub}</p>
      <dl className="hb">
        {rows.map((r) => (
          <div key={r.label}>
            <dt>{r.label}</dt>
            <dd>
              <i className={r.muted ? 'is-muted' : undefined} style={{ width: `${(Math.max(0, r.value) / max) * 76}%` }} />
              <span>{r.text}</span>
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

function Sensitivity({ outputs }: { outputs: CalcOutputs }) {
  const rows = outputs.sensitivity
    .map((s) => ({ ...s, min: Math.min(s.low, s.high), max: Math.max(s.low, s.high) }))
    .filter((s) => Number.isFinite(s.max))
    .sort((a, b) => b.max - b.min - (a.max - a.min));
  const base = outputs.paybackYears;
  const lo = Math.min(base, ...rows.map((r) => r.min));
  const hi = Math.max(base, ...rows.map((r) => r.max));
  const pos = (v: number) => 14 + ((v - lo) / (hi - lo || 1)) * 72;
  return (
    <div className="chart">
      <h3 className="chart-title">What moves the payback</h3>
      <p className="chart-sub">Payback in years when one input changes by 20 % either way. The line marks today's {fmtYears(base)}.</p>
      <dl className="hb hb--range">
        {rows.map((r) => (
          <div key={r.key}>
            <dt>{r.label}</dt>
            <dd>
              <u style={{ left: `${pos(base)}%` }} />
              <i style={{ left: `${pos(r.min)}%`, width: `${pos(r.max) - pos(r.min)}%` }} />
              <span style={{ right: `${100 - pos(r.min) + 1.5}%` }}>{fmtNum(r.min, 1)}</span>
              <span style={{ left: `${pos(r.max) + 1.5}%` }}>{fmtNum(r.max, 1)}</span>
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

export function Charts({ outputs: o }: { outputs: CalcOutputs }) {
  const before = o.inputs.coolingKWperKWBefore;
  const after = CONSTANTS.coolingKWperKWAfter;
  return (
    <div className="charts-grid">
      <Bars
        title="Cooling energy"
        sub="kW of cooling for each kW of computing"
        rows={[
          { label: 'Today', value: before, text: before.toFixed(2), muted: true },
          { label: 'DataCool target', value: after, text: after.toFixed(2) },
        ]}
      />
      <Bars
        title="Annual cash"
        sub={`${fmtUsd(o.operatorCashUsd)} a year after pumping cost`}
        rows={[
          { label: 'Cooling saved', value: o.coolingSavedUsd, text: fmtUsd(o.coolingSavedUsd) },
          { label: 'Heat sold', value: o.heatRevenueUsd, text: fmtUsd(o.heatRevenueUsd) },
          { label: 'Pumping cost', value: o.pumpUsd, text: `−${fmtUsd(o.pumpUsd)}`, muted: true },
        ]}
      />
      <Sensitivity outputs={o} />
    </div>
  );
}
