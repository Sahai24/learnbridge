import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, GapTag, GradeSelect, Loading, useFetch } from "../components/bits.jsx";
import { DayBars, Kpis, LabelStacks } from "../components/charts.jsx";
import PageHead from "../components/PageHead.jsx";
import Panel from "../components/Panel.jsx";
import NextStepCard from "../components/NextStepCard.jsx";
import { getTeacherNextStep } from "../nextStep.js";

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
      <PageHead
        kicker="Dashboard"
        title="Teacher dashboard"
        lede={data ? `Signed in as ${data.user}. Updates by itself every few seconds${updated ? `; last at ${updated}` : ""}.` : "Overview of your classes and learners."}
        actions={
          data && !data.is_demo ? (
            <button
              type="button"
              className={showNewClass ? "btn small quiet" : "btn small"}
              onClick={() => setShowNewClass(!showNewClass)}
              aria-expanded={showNewClass}
            >
              {showNewClass ? "Close form" : "New class"}
            </button>
          ) : null
        }
      />
      {loading && !data && <Loading />}
      {error && <ErrorNote error={error} onRetry={reload} />}
      {data && (
        <>
          <NextStepCard
            nextStep={getTeacherNextStep(data)}
            onAction={(step) => {
              if (step.actionTarget) {
                setShowNewClass(true);
                setTimeout(() => {
                  const targetId = step.actionTarget.replace(/^#/, "");
                  const el = document.getElementById(targetId);
                  el?.scrollIntoView({ behavior: "smooth" });
                  const focusable = el?.matches("input, select, textarea, button") ? el : el?.querySelector("input, select, textarea, button");
                  focusable?.focus();
                }, 50);
              }
            }}
          />

          <Panel kicker="Key metrics" title="At a glance">
            <Kpis items={[
              { value: data.totals.classes, label: data.totals.classes === 1 ? "class" : "classes" },
              { value: data.totals.learners, label: "learners" },
              { value: data.totals.active_week, label: "active this week" },
              { value: data.totals.not_started, label: "not started yet" },
              { value: data.totals.answers, label: "answers so far" },
            ]} />
          </Panel>

          <Panel kicker="Classes" title="Your classes">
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
          </Panel>

          <Panel kicker="Urgent" title="Needs your attention" aside={data.attention_total === 0 ? "Nobody flagged" : `${data.attention_total} learners flagged`}>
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
          </Panel>

          <Panel kicker="Trends" title="Activity" aside="Last 14 days">
            <p className="muted" style={{ marginBottom: "14px" }}>Questions answered per day over the last two weeks, across all your classes.</p>
            <DayBars data={data.daily} />
          </Panel>

          <Panel kicker="Curriculum" title="Skills across your classes">
            <p className="muted" style={{ marginBottom: "14px" }}>Where help is needed most, whichever class the learner is in.</p>
            <LabelStacks rows={data.distribution} />
          </Panel>
        </>
      )}
    </main>
  );
}
