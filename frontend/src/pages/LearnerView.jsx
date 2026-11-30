import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, GapTag, Loading, SubjectTabs, useFetch } from "../components/bits.jsx";
import ClassHeader from "../components/ClassHeader.jsx";

export default function LearnerView() {
  const { code, id } = useParams();
  const navigate = useNavigate();
  const [subject, setSubject] = useState(null);
  const { data, error, loading, reload } = useFetch(`/api/teacher/classes/${code}/learners/${id}/${subject ? `?subject=${subject}` : ""}`);
  const [note, setNote] = useState(null);
  const [saveError, setSaveError] = useState(null);
  const [deleteError, setDeleteError] = useState(null);
  const [confirmingDelete, setConfirmingDelete] = useState(false);
  const [deleteConfirmName, setDeleteConfirmName] = useState("");
  const [deleteBusy, setDeleteBusy] = useState(false);

  const [editingPin, setEditingPin] = useState(false);
  const [newPin, setNewPin] = useState("");
  const [pinBusy, setPinBusy] = useState(false);
  const [pinNote, setPinNote] = useState(null);
  const [pinError, setPinError] = useState(null);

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

  async function executeDeleteLearner(e) {
    if (e) e.preventDefault();
    if (!data) return;
    setDeleteError(null);
    if (deleteConfirmName.trim().toLowerCase() !== data.learner.name.trim().toLowerCase()) {
      setDeleteError(`Name did not match. Type "${data.learner.name}" exactly to delete.`);
      return;
    }
    setDeleteBusy(true);
    try {
      await api.post(`/api/teacher/classes/${code}/learners/${id}/delete/`, { confirm_name: deleteConfirmName });
      navigate(`/teacher/class/${code}`);
    } catch (e) {
      setDeleteError(e.message);
      setDeleteBusy(false);
    }
  }

  async function executeSetPin(e) {
    if (e) e.preventDefault();
    setPinError(null);
    setPinNote(null);
    if (newPin.length < 4 || newPin.length > 6 || !/^\d+$/.test(newPin)) {
      setPinError("PIN must be 4 to 6 digits.");
      return;
    }
    setPinBusy(true);
    try {
      await api.post(`/api/teacher/classes/${code}/learners/${id}/pin/`, { pin: newPin });
      setPinNote("PIN updated and any lockout cleared.");
      setNewPin("");
      setEditingPin(false);
      reload();
    } catch (err) {
      setPinError(err.message);
    } finally {
      setPinBusy(false);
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
          <div className="btn-row" style={{ gap: "0.5rem", marginBottom: "1rem" }}>
            <Link className="btn" to={`/teacher/class/${code}/learner/${id}/report`}>Open the full report</Link>
            <a className="btn outline" href={`/api/teacher/classes/${code}/learners/${id}/export/`} download>Export data (JSON)</a>
          </div>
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

          <section className="band">
            <h2>Student data & privacy</h2>
            <p className="muted">Manage {data.learner.name}&rsquo;s PIN, download their records, or delete their profile and answers permanently.</p>

            <div style={{ marginBottom: "1.25rem" }}>
              <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", flexWrap: "wrap" }}>
                <span><strong>PIN:</strong> {data.learner.has_pin ? "Protected with a PIN" : "No PIN set"}</span>
                {!editingPin ? (
                  <button
                    type="button"
                    className="btn outline small"
                    onClick={() => { setEditingPin(true); setNewPin(""); setPinError(null); setPinNote(null); }}
                  >
                    {data.learner.has_pin ? "Change student PIN" : "Set student PIN"}
                  </button>
                ) : (
                  <form onSubmit={executeSetPin} style={{ display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
                    <label htmlFor="teacher-set-pin" className="sr-only">New 4–6 digit PIN</label>
                    <input
                      id="teacher-set-pin"
                      type="password"
                      inputMode="numeric"
                      maxLength={6}
                      placeholder="New 4–6 digit PIN"
                      value={newPin}
                      onChange={(e) => setNewPin(e.target.value.replace(/\D/g, ""))}
                      style={{ maxWidth: "180px" }}
                      autoFocus
                      required
                    />
                    <button className="btn small" disabled={pinBusy || newPin.length < 4}>
                      {pinBusy ? "Saving..." : "Save PIN"}
                    </button>
                    <button
                      type="button"
                      className="btn outline small"
                      onClick={() => { setEditingPin(false); setNewPin(""); setPinError(null); }}
                    >
                      Cancel
                    </button>
                  </form>
                )}
              </div>
              {pinNote && <p className="success small" role="status" style={{ marginTop: "0.5rem" }}>{pinNote}</p>}
              {pinError && <p className="error small" role="alert" style={{ marginTop: "0.5rem" }}>{pinError}</p>}
            </div>

            {!confirmingDelete ? (
              <div className="btn-row" style={{ gap: "1rem" }}>
                <a className="btn outline" href={`/api/teacher/classes/${code}/learners/${id}/export/`} download>
                  Export data (JSON)
                </a>
                <button
                  className="btn quiet"
                  style={{ color: "var(--red-7, #c53030)" }}
                  type="button"
                  onClick={() => { setConfirmingDelete(true); setDeleteConfirmName(""); setDeleteError(null); }}
                >
                  Delete student
                </button>
              </div>
            ) : (
              <div className="band tight" role="region" aria-label="Confirm student deletion" style={{ marginTop: "1rem", borderColor: "var(--red-5, #e53e3e)" }}>
                <p style={{ fontWeight: 650, color: "var(--red-8, #9b2c2c)", margin: "0 0 0.5rem" }}>
                  Permanently delete {data.learner.name}&rsquo;s profile and answers?
                </p>
                <p className="small muted" style={{ margin: "0 0 0.75rem" }}>
                  This action cannot be undone. To confirm, type <strong>{data.learner.name}</strong> below:
                </p>
                <form onSubmit={executeDeleteLearner} style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center" }}>
                  <label htmlFor="confirm-del-name" className="sr-only">Confirm student name to delete</label>
                  <input
                    id="confirm-del-name"
                    type="text"
                    value={deleteConfirmName}
                    onChange={(e) => setDeleteConfirmName(e.target.value)}
                    placeholder={`Type "${data.learner.name}"`}
                    style={{ maxWidth: "260px" }}
                    autoFocus
                    required
                  />
                  <button
                    className="btn"
                    style={{ background: "var(--red-7, #c53030)", color: "#fff", borderColor: "var(--red-7, #c53030)" }}
                    disabled={deleteBusy || deleteConfirmName.trim().toLowerCase() !== data.learner.name.trim().toLowerCase()}
                  >
                    {deleteBusy ? "Deleting..." : "Delete permanently"}
                  </button>
                  <button
                    className="btn outline"
                    type="button"
                    onClick={() => { setConfirmingDelete(false); setDeleteConfirmName(""); setDeleteError(null); }}
                  >
                    Cancel
                  </button>
                </form>
                {deleteError && <p className="error" role="alert" style={{ marginTop: "0.5rem" }}>{deleteError}</p>}
              </div>
            )}
          </section>
        </>
      )}
    </main>
  );
}
