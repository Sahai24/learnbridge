import { calculateStudentRail } from "../studentRail.js";

// Student progress rail on Dashboard:
// Shows quick check, practice, tests, with done/current/waiting states said in words.
export default function StudentRail({ stages, data }) {
  const steps = stages || calculateStudentRail(data) || [];
  const doneCount = steps.filter((s) => s.state === "done").length;

  return (
    <div className="student-rail-card" role="region" aria-label="Student progress">
      <div className="student-rail-header">
        <span className="badge">Learning progress</span>{" "}
        <span className="student-rail-count" aria-hidden="true">
          <b>{doneCount}</b> of {steps.length} stages complete
        </span>
      </div>

      <ol className="student-rail-list" aria-label="Progress stages">
        {steps.map((s) => (
          <li key={s.key} className={`student-rail-item is-${s.state}`} data-state={s.state}>
            <div className="rail-marker-wrap">
              <span className={`rail-marker ${s.state}`} aria-hidden="true">
                {s.state === "done" ? "✓" : s.number}
              </span>
              <span className="rail-connector" aria-hidden="true" />
            </div>
            <div className="rail-content">
              <div className="rail-title-row">
                <span className="rail-title">{s.title}</span>{" "}
                <span className={`rail-badge ${s.state}`}>
                  {s.label}
                </span>
              </div>
              <p className="rail-detail">{s.detail}</p>
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}
