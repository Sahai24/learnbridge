import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, GapTag, GradeSelect, Loading, useFetch } from "../components/bits.jsx";
import { DayBars, Kpis, LabelStacks } from "../components/charts.jsx";

export default function TeacherHome() {
  const { data, error, loading, updated, reload } = useFetch("/api/teacher/overview/", { every: 20000 });
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [grade, setGrade] = useState(4);
  const [formError, setFormError] = useState(null);
  const [showNewClass, setShowNewClass] = useState(false);

  useEffect(() => {
    document.title = "Teacher dashboard · LearnBridge";
  }, []);

  useEffect(() => {
    if (data && data.classes.length === 0) {
      setShowNewClass(true);
    }
  }, [data]);

  async function create(e) {
    e.preventDefault();
    setFormError(null);
    try {
      const r = await api.post("/api/teacher/classes/", { name, grade });
      window.dispatchEvent(new CustomEvent("lb:class-created"));
      navigate(`/teacher/class/${r.code}`);
    } catch (err) {
      setFormError(err.message);
    }
  }

  const classes = data?.classes || [];
  const primaryClass = classes[0];
  const multipleClasses = classes.length > 1;

  return (
    <main id="main" className="page">
      <div className="head-row">
        <div>
          <h1>Teacher dashboard</h1>
          {data && <p className="muted">Signed in as {data.user}. Updates by itself every few seconds{updated ? `; last at ${updated}` : ""}.</p>}
        </div>
      </div>
      {loading && !data && <Loading />}
      {error && <ErrorNote error={error} onRetry={reload} />}
      {data && (
        <>
          <section className="band quick-actions-panel" style={{ padding: "18px 20px", background: "var(--white)", borderRadius: "8px", border: "1.5px solid var(--line)", marginBottom: "20px" }}>
            <span className="badge">Quick actions</span>
            <h2 style={{ fontSize: "1.25rem", margin: "6px 0 10px" }}>Next step</h2>
            <div className="action-row" style={{ marginTop: "8px", display: "flex", gap: "10px", flexWrap: "wrap" }}>
              {!data.is_demo && <Link className="btn small" to="/teacher/books">Upload textbook</Link>}
              {!data.is_demo && (
                <Link className="btn small quiet" to="/teacher/tests">
                  Set a test
                </Link>
              )}
              {!data.is_demo && (
                <button
                  type="button"
                  className="btn small quiet"
                  onClick={() => {
                    setShowNewClass(true);
                    document.getElementById("new-class-form")?.scrollIntoView({ behavior: "smooth" });
                  }}
                >
                  New class
                </button>
              )}
              {primaryClass && (
                <Link className={data.is_demo ? "btn small" : "btn small quiet"} to={`/teacher/class/${primaryClass.code}/report`}>
                  {multipleClasses ? `View class report (${primaryClass.name})` : "View class report"}
                </Link>
              )}
              {data.is_demo && (
                <Link className="btn small quiet" to="/teacher/books">
                  Textbooks
                </Link>
              )}
            </div>
          </section>

          <section className="band tight">
            <Kpis items={[
              { value: data.totals.classes, label: data.totals.classes === 1 ? "class" : "classes" },
              { value: data.totals.learners, label: "learners" },
              { value: data.totals.active_week, label: "active this week" },
              { value: data.totals.not_started, label: "not started yet" },
              { value: data.totals.answers, label: "answers so far" },
            ]} />
          </section>

          <section className="band">
            <div className="head-row">
              <div>
                <h2>Your classes</h2>
              </div>
              {!data.is_demo && (
                <button
                  type="button"
                  className={showNewClass ? "btn small quiet" : "btn small"}
                  onClick={() => setShowNewClass(!showNewClass)}
                  aria-expanded={showNewClass}
                >
                  {showNewClass ? "Close form" : "New class"}
                </button>
              )}
            </div>

            {!data.is_demo && showNewClass && (
              <form id="new-class-form" onSubmit={create} className="form" style={{ marginBottom: "20px" }}>
                <h3>New class</h3>
                <label htmlFor="n">Name</label>
                <input id="n" value={name} onChange={(e) => setName(e.target.value)} maxLength={80} placeholder="4 B, morning batch" required />
                <label htmlFor="g">School class (1 to 10)</label>
                <GradeSelect id="g" value={grade} onChange={setGrade} grades={data.grades} />
                <p className="muted small">Questions for your learners are matched to this class. Learners who join with the code are placed in it.</p>
                {formError && <p className="error" role="alert">{formError}</p>}
                <div className="actions">
                  <button className="btn" disabled={!name.trim()}>Create class</button>
                  {data.classes.length > 0 && (
                    <button type="button" className="btn quiet" onClick={() => setShowNewClass(false)}>Cancel</button>
                  )}
                </div>
              </form>
            )}

            {data.classes.length === 0 ? (
              <p className="lede">No classes yet. Create one above, then give its code to your learners.</p>
            ) : (
              <ul className="rows tall">
                {data.classes.map((c) => (
                  <li key={c.code}>
                    <div>
                      <b className="skillname"><Link to={`/teacher/class/${c.code}`}>{c.name}</Link></b>
                      <p className="muted">
                        Class {c.grade} · {c.n} {c.n === 1 ? "learner" : "learners"} · {c.active} active this week · code <b className="code">{c.code}</b>
                        {c.is_demo ? " · simulated learners" : ""}
                      </p>
                      <p className="classgaps">
                        {c.secure_pct !== null && <span><b>{c.secure_pct}%</b> of skills secure</span>}
                        {c.gaps.skill > 0 && <GapTag label="skill" text={`${c.gaps.skill} skill`} />}
                        {c.gaps.language > 0 && <GapTag label="language" text={`${c.gaps.language} language`} />}
                        {c.gaps.both > 0 && <GapTag label="both" text={`${c.gaps.both} both`} />}
                      </p>
                    </div>
                    <Link className="btn quiet small" to={`/teacher/class/${c.code}`}>Open</Link>
                  </li>
                ))}
              </ul>
            )}
            {data.is_demo && <p className="muted">You are looking at the demo account. It can't create classes.</p>}
          </section>

          <section className="band two">
            <div>
              <h2>Needs your attention</h2>
              <p className="muted">
                {data.attention_total === 0
                  ? "Nobody is flagged right now."
                  : `${data.attention_total} ${data.attention_total === 1 ? "learner has" : "learners have"} a gap or ${data.attention_total === 1 ? "has" : "have"} gone quiet. The most urgent come first.`}
              </p>
            </div>
            {data.attention.length === 0 ? (
              <p className="muted">When a learner shows a skill or language gap, they will appear here with what to do.</p>
            ) : (
              <ul className="rows">
                {data.attention.map((a) => (
                  <li key={a.id}>
                    <div>
                      <b><Link to={`/teacher/class/${a.code}/learner/${a.id}`}>{a.name}</Link></b>
                      <span className="muted small"> · {a.class}</span>
                      <p>{a.reason}{a.more ? ` and ${a.more} more` : ""}</p>
                    </div>
                    {a.idle && <span className="gap gap-unknown">Quiet this week</span>}
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="band two">
            <div>
              <h2>Activity</h2>
              <p className="muted">Questions answered per day over the last two weeks, across all your classes.</p>
            </div>
            <DayBars data={data.daily} />
          </section>

          <section className="band two">
            <div>
              <h2>Skills across your classes</h2>
              <p className="muted">Where help is needed most, whichever class the learner is in.</p>
            </div>
            <LabelStacks rows={data.distribution} />
          </section>
        </>
      )}
    </main>
  );
}
