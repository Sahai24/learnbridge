import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, GapTag, Loading, SubjectTabs, useFetch } from "../components/bits.jsx";
import ClassHeader from "../components/ClassHeader.jsx";

export default function LearnerView() {
  const { code, id } = useParams();
  const [subject, setSubject] = useState(null);
  const { data, error, loading, reload } = useFetch(`/api/teacher/classes/${code}/learners/${id}/${subject ? `?subject=${subject}` : ""}`);
  const [note, setNote] = useState(null);
  const [saveError, setSaveError] = useState(null);

  useEffect(() => {
    document.title = data ? `${data.learner.name}: ${data.class.name} · LearnBridge` : "Learner · LearnBridge";
  }, [data]);

  async function setKind(skillName, skill, kind) {
    setSaveError(null);
    try {
      await api.post(`/api/teacher/classes/${code}/learners/${id}/`, { skill, kind });
      setNote(kind === "auto" ? `${skillName}: back to automatic.` : `${skillName}: recommendation changed.`);
      reload();
    } catch (e) {
      setSaveError(e.message);
    }
  }

  return (
    <main id="main" className="page">
      {loading && !data && <Loading />}
      {error && <ErrorNote error={error} onRetry={reload} />}
      {data && (
        <>
          <ClassHeader classInfo={data.class} currentPage={data.learner.name} />
          <h1>{data.learner.name}</h1>
          <p className="muted">Class {data.learner.grade} · {data.learner.answers} answers · {data.learner.phase === "diagnostic" ? "still in the quick check for this subject" : "practising this subject"} · most comfortable in {data.strong}</p>
          <p><Link className="btn" to={`/teacher/class/${code}/learner/${id}/report`}>Open the full report</Link></p>
          <SubjectTabs subjects={data.subjects} value={data.subject} onChange={setSubject} />

          <section className="band">
            <h2>Topics and next step</h2>
            <ul className="rows tall">
              {data.rows.map((r) => (
                <li key={r.skill}>
                  <div>
                    <b className="skillname">{r.name}</b>{" "}
                    <GapTag label={r.label} text={r.text} />
                    <p>{r.action}</p>
                    {r.weak_lang && <p className="muted small">Weaker language: {r.weak_lang}</p>}
                  </div>
                  <div className="override">
                    <label htmlFor={`o-${r.skill}`} className="muted small">Recommendation</label>
                    <select id={`o-${r.skill}`} value={r.override || "auto"} onChange={(e) => setKind(r.name, r.skill, e.target.value)}>
                      {data.kinds.map((k) => <option key={k.value} value={k.value}>{k.name}</option>)}
                    </select>
                  </div>
                </li>
              ))}
            </ul>
            <p className="notice" role="status" hidden={!note}>{note}</p>
            {saveError && <p className="error" role="alert">{saveError}</p>}
          </section>

          <section className="band">
            <h2>Language confidence</h2>
            <p className="muted">The strongest language sits at the right edge. Shorter bars mean more help is needed in that language.</p>
            <div className="langbars">
              {data.langs.map((l) => (
                <div key={l.name} className="langbar">
                  <span>{l.name}</span>
                  <div className="meter" role="img" aria-label={`${l.name} confidence ${l.lam}`}><i style={{ width: `${l.bar}%` }} /></div>
                  <span className="muted small">{l.n} answers</span>
                </div>
              ))}
            </div>
          </section>

          <section className="band">
            <h2>Recent answers</h2>
            <div className="scroll">
              <table className="plain">
                <thead><tr><th>When</th><th>Topic</th><th>Language</th><th>Result</th><th>Notes</th></tr></thead>
                <tbody>
                  {data.history.map((h, i) => (
                    <tr key={i}>
                      <td>{h.when}</td><td>{h.subject}: {h.skill}</td><td>{h.lang}</td>
                      <td>{h.correct ? "Right" : "Wrong"}</td>
                      <td className="muted">{[{ diagnostic: "quick check", test: "test", self: "self study" }[h.phase] || "practice", h.switched ? "changed language" : null, h.support ? "word help" : null].filter(Boolean).join(", ")}</td>
                    </tr>
                  ))}
                  {data.history.length === 0 && <tr><td colSpan="5" className="muted">No answers yet.</td></tr>}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </main>
  );
}
