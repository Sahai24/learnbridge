import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, GapTag, GradeSelect, Loading, useFetch } from "../components/bits.jsx";
import { DayBars, Kpis, LabelStacks } from "../components/charts.jsx";
import PageHead from "../components/PageHead.jsx";
import Panel from "../components/Panel.jsx";
import NextStepCard from "../components/NextStepCard.jsx";
import { getTeacherNextStep } from "../nextStep.js";

function isSampleClass(c) {
  return c?.is_demo || (c?.name && (c.name.includes("Sample data") || c.name.includes("simulated learners")));
}

export default function TeacherHome() {
  const { data, error, loading, reload } = useFetch("/api/teacher/overview/", { every: 20000 });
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
      navigate(`/teacher/class/${r.code}?created=1`);
    } catch (err) {
      setFormError(err.message);
    }
  }

  const openTests = data?.open_tests || [];
  const unapprovedCount = data?.unapproved_count ?? (data?.totals?.pending_approval || 0);

  return (
    <main id="main" className="page">
      <PageHead
        kicker="Dashboard"
        title="Teacher dashboard"
        lede={data ? `Signed in as ${data.user}.` : "Overview of your classes and learners."}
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

          {!data.is_demo && showNewClass && (
            <Panel kicker="New" title="Create a class">
              <form id="new-class-form" onSubmit={create} className="form" style={{ marginBottom: "10px" }}>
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
            </Panel>
          )}

          {/* 1. Who needs help */}
          <Panel kicker="Urgent" title="Who needs help" aside={data.attention_total === 0 ? "Nobody flagged" : `${data.attention_total} learners flagged`}>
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

          {/* 2. Open tests and how many have taken them */}
          <Panel kicker="Assessments" title="Open tests" aside={openTests.length === 0 ? "None open" : `${openTests.length} open`}>
            {openTests.length === 0 ? (
              <p className="muted">No class tests are currently open. You can set a test anytime from any class page.</p>
            ) : (
              <ul className="rows tall">
                {openTests.map((t) => (
                  <li key={t.id}>
                    <div>
                      <b><Link to={`/teacher/class/${t.class_code}?tab=tests`}>{t.title}</Link></b>
                      <p className="muted small">
                        Class {t.grade} ({t.class_name}) · {t.questions} questions · created {t.created}
                      </p>
                      <p style={{ marginTop: "4px" }}>
                        <b>{t.done} of {t.learners}</b> {t.learners === 1 ? "student" : "students"} completed
                      </p>
                    </div>
                    <Link className="btn small quiet" to={`/teacher/class/${t.class_code}?tab=tests`}>
                      Open test
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </Panel>

          {/* 3. Questions waiting */}
          <Panel kicker="Review" title="Questions waiting for approval" aside={unapprovedCount === 0 ? "0 waiting" : `${unapprovedCount} waiting`}>
            {unapprovedCount === 0 ? (
              <p className="muted">No questions are waiting for review. Questions generated from textbooks or curriculum will appear here for your approval.</p>
            ) : (
              <div>
                <p className="lede">
                  <b>{unapprovedCount}</b> {unapprovedCount === 1 ? "question is" : "questions are"} waiting for your check before students see them.
                </p>
                <div className="actions" style={{ marginTop: "12px" }}>
                  <Link className="btn" to="/teacher/tests?review=1">
                    Review questions ({unapprovedCount})
                  </Link>
                </div>
              </div>
            )}
          </Panel>

          <Panel kicker="Classes" title="Your classes">
            {data.classes.length === 0 ? (
              <p className="lede">No classes yet. Create one above, then give its code to your learners.</p>
            ) : (
              <ul className="rows tall">
                {data.classes.map((c) => {
                  const isSample = isSampleClass(c);
                  return (
                    <li key={c.code}>
                      <div>
                        <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
                          <b className="skillname"><Link to={`/teacher/class/${c.code}`}>{c.name}</Link></b>
                          {isSample && <span className="badge small">Sample data</span>}
                        </div>
                        <p className="muted">
                          Class {c.grade} · {c.n} {c.n === 1 ? "learner" : "learners"} · {c.active} active this week · code <b className="code">{c.code}</b>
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
                  );
                })}
              </ul>
            )}
            {data.is_demo && <p className="muted" style={{ marginTop: "12px" }}>You are looking at the demo account. It can't create classes.</p>}
          </Panel>

          <Panel kicker="Key metrics" title="At a glance">
            <Kpis items={[
              { value: data.totals.classes, label: data.totals.classes === 1 ? "class" : "classes" },
              { value: data.totals.learners, label: "learners" },
              { value: data.totals.active_week, label: "active this week" },
              { value: data.totals.not_started, label: "not started yet" },
              { value: data.totals.answers, label: "answers so far" },
            ]} />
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
