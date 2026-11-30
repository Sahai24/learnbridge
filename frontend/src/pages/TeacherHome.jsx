import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, GapTag, GradeSelect, Loading, useFetch } from "../components/bits.jsx";
import { DayBars, Kpis, LabelStacks } from "../components/charts.jsx";

export default function TeacherHome() {
  const { data, error, loading, updated } = useFetch("/api/teacher/overview/", { every: 20000 });
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [grade, setGrade] = useState(4);
  const [formError, setFormError] = useState(null);

  async function create(e) {
    e.preventDefault();
    setFormError(null);
    try {
      const r = await api.post("/api/teacher/classes/", { name, grade });
      navigate(`/teacher/class/${r.code}`);
    } catch (err) {
      setFormError(err.message);
    }
  }

  return (
    <main className="page">
      <div className="head-row">
        <div>
          <h1>Teacher dashboard</h1>
          {data && <p className="muted">Signed in as {data.user}. Updates by itself every few seconds{updated ? `; last at ${updated}` : ""}.</p>}
        </div>
      </div>
      {loading && <Loading />}
      {error && <ErrorNote error={error} />}
      {data && (
        <>
          <section className="band tight">
            <Kpis items={[
              { value: data.totals.classes, label: data.totals.classes === 1 ? "class" : "classes" },
              { value: data.totals.learners, label: "learners" },
              { value: data.totals.active_week, label: "active this week" },
              { value: data.totals.not_started, label: "not started yet" },
              { value: data.totals.answers, label: "answers so far" },
            ]} />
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

          <section className="band">
            <h2>Your classes</h2>
            {data.classes.length === 0 ? (
              <p className="lede">No classes yet. Create one below, then give its code to your learners.</p>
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
            {!data.is_demo && (
              <form onSubmit={create} className="form">
                <h3>New class</h3>
                <label htmlFor="n">Name</label>
                <input id="n" value={name} onChange={(e) => setName(e.target.value)} maxLength={80} placeholder="4 B, morning batch" required />
                <label htmlFor="g">School class (1 to 10)</label>
                <GradeSelect id="g" value={grade} onChange={setGrade} grades={data.grades} />
                <p className="muted small">Questions for your learners are matched to this class. Learners who join with the code are placed in it.</p>
                {formError && <p className="error" role="alert">{formError}</p>}
                <button className="btn" disabled={!name.trim()}>Create class</button>
              </form>
            )}
            {data.is_demo && <p className="muted">You are looking at the demo account. It can't create classes.</p>}
          </section>
        </>
      )}
    </main>
  );
}
