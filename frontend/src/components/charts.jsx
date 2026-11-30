import { GapLegend } from "./bits.jsx";

export function Kpis({ items }) {
  return (
    <dl className="kpis">
      {items.map((k) => (
        <div key={k.label}>
          <dd>{k.value}</dd>
          <dt>{k.label}</dt>
          {k.note && <dd className="note">{k.note}</dd>}
        </div>
      ))}
    </dl>
  );
}

// Vertical bars over time (answers per day).
export function DayBars({ data, label = "Answers per day" }) {
  const max = Math.max(1, ...data.map((d) => d.n));
  const W = 560, H = 150, pad = 22, gap = 5;
  const bw = (W - gap * (data.length - 1)) / data.length;
  const total = data.reduce((a, d) => a + d.n, 0);
  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${W} ${H + pad}`} role="img" aria-label={`${label}: ${total} in total over ${data.length} days`}>
        {data.map((d, i) => {
          const h = Math.round((d.n / max) * (H - 18));
          const x = i * (bw + gap);
          return (
            <g key={i}>
              <rect x={x} y={H - h} width={bw} height={Math.max(h, d.n ? 2 : 0)} rx="2" className={d.n ? "bar" : "bar zero"}>
                <title>{`${d.date}: ${d.n}`}</title>
              </rect>
              {d.n > 0 && h > 14 && <text x={x + bw / 2} y={H - h - 4} textAnchor="middle" className="val">{d.n}</text>}
              {(i % Math.ceil(data.length / 7) === 0 || i === data.length - 1) && (
                <text x={x + bw / 2} y={H + 15} textAnchor="middle" className="tick">{d.date}</text>
              )}
            </g>
          );
        })}
        <line x1="0" x2={W} y1={H} y2={H} className="axis" />
      </svg>
    </figure>
  );
}

// Accuracy over the last answers (each point = 5 answers).
export function AccuracyLine({ points }) {
  const pts = points.filter((p) => p.accuracy !== null);
  if (pts.length < 2)
    return <p className="muted">Answer a few more questions and your progress line will appear here.</p>;
  const W = 560, H = 160, L = 34, B = 24, T = 10, R = 12;
  const x = (i) => L + (i / (pts.length - 1)) * (W - L - R);
  const y = (v) => T + (1 - v / 100) * (H - T - B);
  const path = pts.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p.accuracy).toFixed(1)}`).join(" ");
  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Accuracy from ${pts[0].accuracy}% to ${pts[pts.length - 1].accuracy}% over your last answers`}>
        {[0, 50, 100].map((g) => (
          <g key={g}>
            <line x1={L} x2={W - R} y1={y(g)} y2={y(g)} className="grid" />
            <text x={L - 6} y={y(g) + 4} textAnchor="end" className="tick">{g}%</text>
          </g>
        ))}
        <path d={path} className="line" fill="none" />
        {pts.map((p, i) => (
          <g key={i}>
            <circle cx={x(i)} cy={y(p.accuracy)} r="4.5" className="dot"><title>{`Answers up to ${p.upto}: ${p.accuracy}% right`}</title></circle>
            <text x={x(i)} y={H - 6} textAnchor="middle" className="tick">{p.upto}</text>
          </g>
        ))}
      </svg>
      <figcaption className="muted small">Share of answers right, in steps of 5 answers. The number under each dot is how many answers you had done by then.</figcaption>
    </figure>
  );
}

// One horizontal bar per row with the value written at the end.
export function HBars({ rows, unit = "%", max = 100 }) {
  return (
    <div className="hbars">
      {rows.map((r) => (
        <div key={r.name} className="hbar">
          <span>{r.name}</span>
          <div className="meter" role="img" aria-label={`${r.name}: ${r.value === null ? "no answers" : r.value + unit}`}>
            {r.value !== null && <i style={{ width: `${Math.min(100, (r.value / max) * 100)}%` }} />}
          </div>
          <b>{r.value === null ? "none yet" : `${r.value}${unit}`}</b>
          {r.note && <span className="muted small hnote">{r.note}</span>}
        </div>
      ))}
    </div>
  );
}

// Share of each label for one skill (or the whole platform).
export function LabelStack({ name, parts }) {
  const total = parts.reduce((a, p) => a + p.n, 0) || 1;
  return (
    <div className="skillbar">
      <div className="skillbar-name">{name}</div>
      <div className="stack" role="img" aria-label={parts.filter((p) => p.n).map((p) => `${p.n} ${p.text}`).join(", ") || "No data"}>
        {parts.filter((p) => p.n > 0).map((p) => (
          <span key={p.label} className={`gap gap-${p.label}`} style={{ width: `${(p.n / total) * 100}%` }} title={`${p.text}: ${p.n}`} />
        ))}
      </div>
      <div className="skillbar-text muted small">
        {parts.filter((p) => p.n > 0 && p.label !== "secure").map((p) => `${p.n} ${p.text.toLowerCase()}`).join(" · ") || "Nothing flagged"}
      </div>
    </div>
  );
}

export function LabelStacks({ rows }) {
  return (
    <div className="skillbars">
      {rows.map((r) => <LabelStack key={r.skill || r.name} name={r.skill || r.name} parts={r.parts} />)}
      <GapLegend />
    </div>
  );
}

export function Pips({ level, of = 5 }) {
  return (
    <span className="pips" role="img" aria-label={level ? `Level ${level} of ${of}` : "Not started"}>
      {Array.from({ length: of }, (_, i) => <i key={i} className={i < level ? "on" : ""} />)}
    </span>
  );
}
