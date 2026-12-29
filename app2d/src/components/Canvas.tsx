import './canvas.css';

/** Business case from the DataCool lean canvas, between the film and the calculator. */

const ALTERNATIVES = [
  { name: 'Air cooling', how: 'Fans and chillers move heat through room air', limit: 'High power draw; often relies on evaporating water' },
  { name: 'Single-phase immersion', how: 'Servers in a liquid that warms but never boils', limit: 'Fluid has to be pumped past every chip' },
  { name: 'Direct-to-chip', how: 'Liquid cold plates on the processors', limit: 'The rest of the server still needs air cooling' },
  { name: 'Fluorochemical two-phase', how: 'Boiling fluorinated fluids', limit: 'Restricted by PFAS and climate rules' },
  { name: 'DataCool', how: 'Boiling PFAS-free blends in a sealed tank', limit: 'Designed to the targets above', us: true },
];

const WHO = [
  { title: 'Large cloud providers', text: 'Operators such as AWS, GCP and Azure building large-scale data centres.' },
  { title: 'AI and LLM training centres', text: 'Dense accelerator halls, for example NVIDIA Blackwell deployments.' },
  { title: 'Early adopters', text: 'Newly constructed data centres and server hardware OEMs.' },
];

const SELL = [
  { title: 'Fluid', text: 'Initial fill and recurring B2B supply of our blends.' },
  { title: 'Hardware', text: 'Compatible tank and vapour-recovery systems.' },
  { title: 'Engineering', text: 'Thermal consulting and custom implementation.' },
];

const REACH = [
  'Direct enterprise sales to data centre developers',
  'Co-development with server hardware manufacturers',
  'Industry showcases and thermal engineering conferences',
];

function Cards({ items }: { items: { title: string; text: string }[] }) {
  return (
    <ul className="cv-cards">
      {items.map((c) => (
        <li key={c.title}>
          <h4>{c.title}</h4>
          <p>{c.text}</p>
        </li>
      ))}
    </ul>
  );
}

export function Canvas() {
  return (
    <section className="canvas" id="canvas" aria-labelledby="canvas-title">
      <div className="cv-wrap">
        <p className="cv-eyebrow">The problem</p>
        <h2 id="canvas-title">Data centres drain water and power from communities.</h2>
        <p className="cv-lede">
          Some large facilities consume up to 5 million gallons of water a day. Tightening international rules on
          fluorochemicals have closed off traditional two-phase cooling for many operators, pushing them to less
          efficient single-phase methods.
        </p>

        <h3>Two-phase performance, without PFAS</h3>
        <p className="cv-lede">
          Proprietary low-GWP fluid blends paired with a sealed-tank vapour-recovery system. Design targets: more than
          1,000 W/cm² of heat removal, no PFAS, GWP below 1 and no ozone depletion.
        </p>

        <div className="cv-table">
          <table>
            <thead>
              <tr>
                <th scope="col">Approach</th>
                <th scope="col">How it cools</th>
                <th scope="col">Where it stands</th>
              </tr>
            </thead>
            <tbody>
              {ALTERNATIVES.map((a) => (
                <tr key={a.name} className={a.us ? 'us' : undefined}>
                  <th scope="row">{a.name}</th>
                  <td>{a.how}</td>
                  <td>{a.limit}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <h3>Who it is for</h3>
        <Cards items={WHO} />

        <h3>What we sell</h3>
        <Cards items={SELL} />

        <h3>How we work with you</h3>
        <ul className="cv-list">
          {REACH.map((r) => (
            <li key={r}>{r}</li>
          ))}
        </ul>
        <p className="cv-note">
          Our edge: proprietary chemical formulations, and the research and regulatory work needed to match them.
        </p>
      </div>
    </section>
  );
}
