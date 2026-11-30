import { Link } from "react-router-dom";
import { GapLegend, GapTag } from "./bits.jsx";

export function SkillBars({ summary }) {
  return (
    <div className="skillbars">
      {summary.map((s) => (
        <div key={s.skill} className="skillbar">
          <div className="skillbar-name">{s.name}</div>
          <div className="stack" role="img" aria-label={s.parts.filter((p) => p.n).map((p) => `${p.n} ${p.text}`).join(", ") || "No data"}>
            {s.parts.filter((p) => p.n > 0).map((p) => (
              <span key={p.label} className={`gap gap-${p.label}`} style={{ width: `${p.pct}%` }} title={`${p.text}: ${p.n}`} />
            ))}
          </div>
          <div className="skillbar-text muted small">
            {s.parts.filter((p) => p.n > 0 && p.label !== "secure").map((p) => `${p.n} ${p.text.toLowerCase()}`).join(" · ") || "Everyone secure or not yet assessed"}
          </div>
        </div>
      ))}
      <GapLegend />
    </div>
  );
}

export function GapMap({ data, linkLearners = true }) {
  return (
    <div className="scroll">
      <table className="map">
        <thead>
          <tr>
            <th scope="col">Learner</th>
            {data.skills.map((s) => <th key={s.key} scope="col">{s.name}</th>)}
          </tr>
        </thead>
        <tbody>
          {data.rows.length === 0 && (
            <tr><td colSpan={data.skills.length + 1} className="muted">No learners yet. Share the class code <b>{data.class.code}</b>.</td></tr>
          )}
          {data.rows.map((r) => (
            <tr key={r.learner.id}>
              <th scope="row">
                <div className="gapmap-learner">
                  {linkLearners ? (
                    <Link to={`/teacher/class/${data.class.code}/learner/${r.learner.id}`}>{r.learner.name}</Link>
                  ) : (
                    r.learner.name
                  )}
                  <small className="muted">{r.learner.n} answers</small>
                  {linkLearners && (
                    <Link
                      className="textlink small report-link no-print"
                      to={`/teacher/class/${data.class.code}/learner/${r.learner.id}/report`}
                    >
                      Report
                    </Link>
                  )}
                </div>
              </th>
              {r.cells.map((c) => (
                <td key={c.skill}>
                  <GapTag label={c.label} text={c.text} />
                  {c.label !== "unknown" && <small className="muted">{c.conf}% sure</small>}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
