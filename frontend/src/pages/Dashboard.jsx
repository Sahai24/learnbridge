import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, GapTag, GradeSelect, Loading, ScriptSwitch, SubjectTabs, useFetch } from "../components/bits.jsx";
import { AccuracyLine, HBars, Kpis, Pips } from "../components/charts.jsx";
import PageHead from "../components/PageHead.jsx";
import Panel from "../components/Panel.jsx";
import NextStepCard from "../components/NextStepCard.jsx";
import StudentRail from "../components/StudentRail.jsx";
import { getStudentNextStep } from "../nextStep.js";
import { calculateStudentRail } from "../studentRail.js";

const LEVELS = [
  ["easy", "Easy", "Start gently"],
  ["medium", "Medium", "Right in the middle"],
  ["hard", "Hard", "A real challenge"],
];

function isSampleClass(c) {
  return c?.is_demo || (c?.name && (c.name.includes("Sample data") || c.name.includes("simulated learners")));
}

function SetPinPrompt({ onSaved, inline = false }) {
  const [pin, setPin] = useState("");
  const [pinConfirm, setPinConfirm] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function savePin(e) {
    e.preventDefault();
    if (pin.length < 4 || pin.length > 6 || !/^\d+$/.test(pin)) {
      setError("PIN must be 4 to 6 digits.");
      return;
    }
    if (pin !== pinConfirm) {
      setError("PINs do not match.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await api.post("/api/learner/pin/", { pin, pin_confirm: pinConfirm });
      onSaved();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  const formBody = (
    <form onSubmit={savePin} className="inline-form pin-form-inline" style={{ flexWrap: "wrap", gap: "0.5rem", alignItems: "center" }}>
      <label htmlFor="set-pin" className="sr-only">Choose a 4–6 digit PIN</label>
      <input
        id="set-pin"
        type="password"
        inputMode="numeric"
        maxLength={6}
        placeholder="4–6 digit PIN"
        value={pin}
        onChange={(e) => setPin(e.target.value.replace(/\D/g, ""))}
        autoComplete="new-password"
        required
      />
      <label htmlFor="set-pin-confirm" className="sr-only">Confirm PIN</label>
      <input
        id="set-pin-confirm"
        type="password"
        inputMode="numeric"
        maxLength={6}
        placeholder="Confirm PIN"
        value={pinConfirm}
        onChange={(e) => setPinConfirm(e.target.value.replace(/\D/g, ""))}
        autoComplete="new-password"
        required
      />
      <button className="btn next-step-btn" disabled={busy || pin.length < 4 || pinConfirm.length < 4}>
        {busy ? "Saving..." : "Save PIN"} <span aria-hidden="true">→</span>
      </button>
      {error && <span className="error small" role="alert">{error}</span>}
    </form>
  );

  if (inline) {
    return (
      <div id="sec-pin">
        {formBody}
      </div>
    );
  }

  return (
    <div id="sec-pin" className="band tight pin-prompt-box" role="region" aria-label="Set student PIN">
      <p className="pin-prompt-title">
        Set a PIN to protect your class account
      </p>
      <p className="small muted pin-prompt-desc">
        Choose a 4 to 6 digit PIN so you can resume your class progress anytime with "I have been here before".
      </p>
      {formBody}
    </div>
  );
}

function JoinClass({ onJoined }) {
  const [code, setCode] = useState("");
  const [pin, setPin] = useState("");
  const [pinConfirm, setPinConfirm] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function join(e) {
    e.preventDefault();
    setError(null);
    if (pin.length < 4 || pin.length > 6 || !/^\d+$/.test(pin)) {
      setError("PIN must be 4 to 6 digits.");
      return;
    }
    if (pin !== pinConfirm) {
      setError("PINs do not match.");
      return;
    }
    setBusy(true);
    try {
      await api.post("/api/learner/join/", { code, pin, pin_confirm: pinConfirm });
      onJoined();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <form onSubmit={join} className="inline-form" style={{ flexWrap: "wrap", gap: "0.5rem", alignItems: "center" }}>
      <label htmlFor="jc" className="sr-only">Class code</label>
      <input
        id="jc"
        value={code}
        onChange={(e) => setCode(e.target.value.toUpperCase())}
        maxLength={8}
        placeholder="Class code"
        autoComplete="off"
        required
      />
      <label htmlFor="jc-pin" className="sr-only">Choose a 4–6 digit PIN</label>
      <input
        id="jc-pin"
        type="password"
        inputMode="numeric"
        maxLength={6}
        placeholder="4–6 digit PIN"
        value={pin}
        onChange={(e) => setPin(e.target.value.replace(/\D/g, ""))}
        autoComplete="new-password"
        required
      />
      <label htmlFor="jc-pin-confirm" className="sr-only">Confirm PIN</label>
      <input
        id="jc-pin-confirm"
        type="password"
        inputMode="numeric"
        maxLength={6}
        placeholder="Confirm PIN"
        value={pinConfirm}
        onChange={(e) => setPinConfirm(e.target.value.replace(/\D/g, ""))}
        autoComplete="new-password"
        required
      />
      <button className="btn small" disabled={busy || !code.trim() || pin.length < 4 || pinConfirm.length < 4}>
        {busy ? "Joining..." : "Join class"}
      </button>
      {error && <span className="error small" role="alert">{error}</span>}
    </form>
  );
}

function SelfStudy({ data, preset, onStart }) {
  const own = data.learner.grade;
  const [grade, setGrade] = useState(own);
  const topics = data.options.topics_by_grade[String(grade)] || [];
  const [skill, setSkill] = useState(preset || (data.mode && data.mode.skill) || topics[0]?.key);
  const [lang, setLang] = useState(data.mode ? data.mode.lang : data.options.langs[0].code);
  const [level, setLevel] = useState(data.mode ? data.mode.level : "medium");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const chosen = topics.some((t) => t.key === skill) ? skill : topics[0]?.key;

  async function go() {
    setBusy(true);
    setError(null);
    try {
      await onStart({ subject: data.subject, skill: chosen, lang, level, grade });
    } catch (e) {
      setError(e.message);
      setBusy(false);
    }
  }
  return (
    <div className="selfstudy" id="self-study-form" style={{ marginTop: "12px" }}>
      {data.options.grades.length > 1 && (
        <div className="field-row">
          <label className="field-label" htmlFor="sg">Class level</label>
          <GradeSelect id="sg" value={grade} onChange={setGrade} grades={data.options.grades} />
          {grade !== own && <span className="muted small">{grade > own ? "A step up from your class." : "A step back to build a base."}</span>}
        </div>
      )}
      <div className="field-row">
        <span className="field-label" id="sk-l">Topic</span>
        <div className="choices" role="group" aria-labelledby="sk-l">
          {topics.map((s) => (
            <button key={s.key} type="button" className={chosen === s.key ? "on" : ""} aria-pressed={chosen === s.key} onClick={() => setSkill(s.key)}>
              {s.name}
            </button>
          ))}
        </div>
      </div>
      <div className="field-row">
        <span className="field-label">Language</span>
        <ScriptSwitch langs={data.options.langs} value={lang} onChange={setLang} />
      </div>
      <div className="field-row">
        <span className="field-label" id="lv-l">Level</span>
        <div className="choices" role="group" aria-labelledby="lv-l">
          {LEVELS.map(([k, name, hint]) => (
            <button key={k} type="button" className={level === k ? "on" : ""} aria-pressed={level === k} onClick={() => setLevel(k)}>
              {name}<small>{hint}</small>
            </button>
          ))}
        </div>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <button className="btn" onClick={go} disabled={busy || !chosen}>Start studying</button>
    </div>
  );
}

function SelfTestForm({ data, onStarted }) {
  const grade = data.learner.grade;
  const topics = data.options?.topics_by_grade?.[String(grade)] || [];
  const [selectedTopics, setSelectedTopics] = useState([]);
  const [count, setCount] = useState(10);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const toggleTopic = (k) => {
    setSelectedTopics((prev) =>
      prev.includes(k) ? prev.filter((t) => t !== k) : [...prev, k]
    );
  };

  const toggleSelectAll = () => {
    if (selectedTopics.length === topics.length) {
      setSelectedTopics([]);
    } else {
      setSelectedTopics(topics.map((t) => t.key));
    }
  };

  async function start(e) {
    e.preventDefault();
    if (selectedTopics.length === 0) {
      setError("Pick at least one topic for your test.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const res = await api.post("/api/learner/self-tests/", {
        topics: selectedTopics,
        count,
      });
      onStarted(res.test_id);
    } catch (err) {
      setError(err.message || "Failed to start test.");
      setBusy(false);
    }
  }

  return (
    <form onSubmit={start} className="selfstudy" style={{ marginTop: "12px" }}>
      <div className="field-row">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "4px" }}>
          <span className="field-label" id="st-topics">Topics (Class {grade})</span>
          <button type="button" className="linklike small" onClick={toggleSelectAll}>
            {selectedTopics.length === topics.length ? "Deselect all" : "Select all"}
          </button>
        </div>
        <div className="choices" role="group" aria-labelledby="st-topics">
          {topics.map((t) => {
            const on = selectedTopics.includes(t.key);
            return (
              <button
                key={t.key}
                type="button"
                className={on ? "on" : ""}
                aria-pressed={on}
                onClick={() => toggleTopic(t.key)}
              >
                {t.name}
              </button>
            );
          })}
        </div>
      </div>

      <div className="field-row">
        <span className="field-label" id="st-count">Questions</span>
        <div className="choices" role="group" aria-labelledby="st-count">
          {[5, 10, 15].map((c) => (
            <button
              key={c}
              type="button"
              className={count === c ? "on" : ""}
              aria-pressed={count === c}
              onClick={() => setCount(c)}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      {error && <p className="error" role="alert">{error}</p>}

      <button className="btn" disabled={busy || selectedTopics.length === 0}>
        {busy ? "Starting test..." : "Start test"}
      </button>
    </form>
  );
}

const phaseHint = (s) => (s.phase === "diagnostic" ? (s.answers ? "quick check" : "not started") : `${s.secure} of ${s.topics} secure`);

export default function Dashboard() {
  const navigate = useNavigate();
  const location = useLocation();
  const { data, error, loading, reload } = useFetch("/api/learner/dashboard/");
  const { data: testsData } = useFetch(data ? "/api/learner/tests/" : null, { every: 30000 });
  const [preset, setPreset] = useState(null);
  const lastScrolledRef = useRef(null);

  useEffect(() => {
    document.title = "Student dashboard · LearnBridge";
  }, []);

  useEffect(() => {
    if (loading || !data || !location.hash) return;
    const scrollKey = `${location.key || "key"}:${location.hash}`;
    if (lastScrolledRef.current === scrollKey) return;

    const id = location.hash.replace("#", "");
    const t = setTimeout(() => {
      const el = document.getElementById(id);
      if (el) {
        if (el.tagName === "DETAILS") {
          el.open = true;
        }
        el.scrollIntoView({ behavior: "smooth" });
      }
      lastScrolledRef.current = scrollKey;
    }, 60);
    return () => clearTimeout(t);
  }, [loading, data, location.key, location.hash]);

  if (error && error.status === 401)
    return (
      <main id="main" className="page narrow">
        <h1>Your dashboard</h1>
        <p>Start learning first and your progress will show up here.</p>
        <Link className="btn" to="/learn">Start learning</Link>
      </main>
    );

  async function startSelf(choice) {
    await api.post("/api/learner/self/", choice);
    navigate("/learn/play");
  }
  async function backToRecommended() {
    await api.post("/api/learner/self/exit/");
    navigate("/learn/play");
  }
  async function pickSubject(subject) {
    if (data && subject === data.subject) return;
    await api.post("/api/learner/subject/", { subject });
    setPreset(null);
    reload();
  }
  function pick(skill) {
    setPreset(skill);
    const el = document.getElementById("self-study");
    if (el) {
      if (el.tagName === "DETAILS") el.open = true;
      el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }

  const subjectName = data ? data.subject_names.en : "";
  const isSample = isSampleClass(data?.class);

  // Filter tests waiting
  const tests = testsData?.tests || [];
  const waitingTeacherTests = tests.filter((t) => !t.is_self && (t.waiting || (t.open && t.tries === 0)));
  const waitingSelfTests = tests.filter((t) => t.is_self && t.waiting);
  const allWaitingTests = [...waitingTeacherTests, ...waitingSelfTests];
  const pastTests = tests.filter((t) => t.tries > 0 && !t.waiting);

  return (
    <main id="main" className="page">
      {loading && !data && <Loading />}
      {error && <ErrorNote error={error} onRetry={reload} />}
      {data && (
        <>
          <PageHead
            kicker={`Class ${data.learner.grade}${data.class ? ` · in ${data.class.name}` : ""}`}
            title={`Hi, ${data.learner.name}`}
            lede={data.class ? "Your teacher can see your progress." : "You are not in a class yet, so no teacher can see your progress. Have a class code?"}
            actions={
              <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
                {isSample && <span className="badge small">Sample data</span>}
                {!data.class ? <JoinClass onJoined={reload} /> : null}
              </div>
            }
          />

          {/* 1. Next step */}
          <NextStepCard
            nextStep={getStudentNextStep({ ...data, tests: testsData?.tests })}
            onAction={(step) => {
              if (step.actionTarget) {
                const sel = step.actionTarget.startsWith("#") ? step.actionTarget : `#${step.actionTarget}`;
                const el = document.querySelector(sel);
                if (el?.tagName === "DETAILS") el.open = true;
                el?.scrollIntoView({ behavior: "smooth" });
                const focusable = el?.matches("input, select, textarea, button") ? el : el?.querySelector("input, select, textarea, button");
                focusable?.focus();
              }
            }}
          >
            {data.needs_pin && <SetPinPrompt inline onSaved={reload} />}
          </NextStepCard>

          {/* 2. Tests waiting */}
          {allWaitingTests.length > 0 && (
            <Panel kicker="Tests" title="Tests waiting for you" aside={`${allWaitingTests.length} waiting`}>
              <ul className="rows tall">
                {allWaitingTests.map((t) => (
                  <li key={t.id}>
                    <div>
                      <b className="skillname">{t.title}</b>
                      <p className="muted small">
                        {t.questions} questions
                        {t.last ? ` · last score ${t.last.score} of ${t.last.total}` : ""}
                        {t.is_self ? " · self-test" : " · from teacher"}
                      </p>
                    </div>
                    <Link
                      className="btn small"
                      to={`/learn/test/${t.id}`}
                    >
                      {t.waiting ? "Continue test" : "Start the test"}
                    </Link>
                  </li>
                ))}
              </ul>
            </Panel>
          )}

          {/* 3. Short progress */}
          <div id="sec-progress" style={{ margin: "16px 0" }}>
            <StudentRail stages={calculateStudentRail(data)} />
            <section className="band tight" style={{ marginTop: "12px" }}>
              <Kpis items={[
                { value: data.totals.answers, label: "questions answered", note: "all subjects" },
                { value: data.totals.accuracy === null ? "none" : `${data.totals.accuracy}%`, label: "answered right" },
                { value: data.totals.streak, label: data.totals.streak === 1 ? "day in a row" : "days in a row", note: `${data.totals.days} ${data.totals.days === 1 ? "day" : "days"} studied` },
                { value: `${data.totals.secure} of ${data.totals.topics}`, label: `${subjectName} topics secure` },
              ]} />
            </section>
          </div>

          <SubjectTabs subjects={data.subjects} value={data.subject} onChange={pickSubject} hint={phaseHint} />

          {/* Diagnostic or practice active card */}
          {data.phase === "diagnostic" ? (
            <Panel kicker="Quick check" title={`Take the ${subjectName} quick check`} id="sec-action">
              <p className="lede">
                {data.diagnostic.done === 0
                  ? `A few short questions show where you are strong in ${subjectName} and where to help. Then this page fills with your topics and progress.`
                  : `You have done ${data.diagnostic.done} of about ${data.diagnostic.total} questions.`}
              </p>
              <Link className="btn" to="/learn/play">{data.diagnostic.done === 0 ? "Start the quick check" : "Continue the quick check"}</Link>
            </Panel>
          ) : (
            <Panel kicker="Practice" title={data.mode ? "Continue your self study" : data.next ? `Practise ${data.next.skill}` : "Keep practising"} id="sec-action">
              {data.mode ? (
                <div>
                  <span className="badge">Active self study</span>
                  <p className="lede">
                    {data.mode.subject === data.subject ? "" : `${data.mode.subject}: `}{data.skills.find((s) => s.key === data.mode.skill)?.name || data.mode.skill}, {data.options.langs.find((l) => l.code === data.mode.lang)?.name}, level {data.mode.level}.
                  </p>
                  <div className="action-row">
                    <button className="btn" onClick={() => navigate("/learn/play")}>Continue studying</button>{" "}
                    <button className="btn quiet" onClick={backToRecommended}>Switch to suggested practice</button>
                  </div>
                </div>
              ) : data.next ? (
                <div>
                  <span className="badge">Suggested for you</span>
                  <p className="lede">{data.next.skill} in {data.next.lang}. {data.next.reason}</p>
                  <div className="action-row">
                    <button className="btn" onClick={backToRecommended}>Practise now</button>
                  </div>
                </div>
              ) : (
                <div>
                  <p className="lede">Pick any topic below to practise.</p>
                  <div className="action-row">
                    <button className="btn" onClick={() => navigate("/learn/play")}>Practise</button>
                  </div>
                </div>
              )}
            </Panel>
          )}

          {data.phase !== "diagnostic" && (
            <section className="band two" id="sec-topics" style={{ marginBottom: "20px" }}>
              <div>
                <h2>Your {subjectName} topics</h2>
                <p className="muted">The level goes up as you answer more questions right. Study any topic any time.</p>
              </div>
              <ul className="rows">
                {data.skills.map((s) => (
                  <li key={s.key}>
                    <div>
                      <b className="skillname">{s.name}</b> <GapTag label={s.label} text={s.text} />
                      <p className="skillmeta">
                        <Pips level={s.level} /> <span className="muted small">
                          {s.answers ? `${s.answers} answered, last 10: ${s.recent_accuracy}% right` : "Not answered yet"}
                        </span>
                      </p>
                    </div>
                    <button className="btn quiet small" onClick={() => pick(s.key)}>Study</button>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {/* Collapsed sections under clear headings */}

          {/* 1. Self-test builder & test history */}
          <details className="band" id="sec-tests" style={{ marginBottom: "16px", padding: "16px", border: "1px solid var(--line, #ccc)", borderRadius: "8px" }}>
            <summary style={{ cursor: "pointer", fontWeight: "600", fontSize: "1.15rem" }}>
              Self-test builder and past tests
            </summary>
            <div style={{ marginTop: "16px" }}>
              <h3>Test yourself</h3>
              <p className="muted small">
                Pick topics of your class level and question count. New questions are created each time.
              </p>
              <SelfTestForm data={data} onStarted={(id) => navigate(`/learn/test/${id}`)} />

              {pastTests.length > 0 && (
                <div style={{ marginTop: "24px" }}>
                  <h4>Completed tests</h4>
                  <ul className="rows">
                    {pastTests.map((t) => (
                      <li key={t.id}>
                        <div>
                          <b>{t.title}</b>
                          <p className="muted small">
                            {t.questions} questions
                            {t.last ? ` · score ${t.last.score} of ${t.last.total}` : ""}
                            {t.is_self ? " · self-test" : " · class test"}
                          </p>
                        </div>
                        <Link className="btn quiet small" to={`/learn/test/${t.id}`}>Try again</Link>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </details>

          {/* 2. Self-study builder */}
          <details className="band" id="self-study" style={{ marginBottom: "16px", padding: "16px", border: "1px solid var(--line, #ccc)", borderRadius: "8px" }}>
            <summary style={{ cursor: "pointer", fontWeight: "600", fontSize: "1.15rem" }}>
              Study at your own pace
            </summary>
            <div style={{ marginTop: "16px" }}>
              <p className="muted small">Pick a topic, a language and how hard it should be. You choose how long to keep going.</p>
              <SelfStudy key={`${data.subject}-${preset || "x"}`} data={data} preset={preset} onStart={startSelf} />
            </div>
          </details>

          {/* 3. Language details & accuracy trend */}
          {data.phase !== "diagnostic" && (
            <details className="band" id="sec-language" style={{ marginBottom: "16px", padding: "16px", border: "1px solid var(--line, #ccc)", borderRadius: "8px" }}>
              <summary style={{ cursor: "pointer", fontWeight: "600", fontSize: "1.15rem" }}>
                Language breakdown and accuracy trend
              </summary>
              <div style={{ marginTop: "16px" }}>
                <p className="muted small">
                  In {subjectName} you seem most comfortable in <b>{data.strong}</b>.
                </p>
                <div style={{ marginTop: "12px" }}>
                  <AccuracyLine points={data.trend} />
                  <h4 style={{ marginTop: "16px" }}>By language</h4>
                  <HBars rows={data.languages.map((l) => ({ name: l.name, value: l.accuracy, note: `${l.answers} answers` }))} />
                </div>
              </div>
            </details>
          )}

          {/* 4. Recent answers history */}
          {data.recent.length > 0 && (
            <details className="band" id="sec-recent" style={{ marginBottom: "16px", padding: "16px", border: "1px solid var(--line, #ccc)", borderRadius: "8px" }}>
              <summary style={{ cursor: "pointer", fontWeight: "600", fontSize: "1.15rem" }}>
                Recent answers history ({data.recent.length})
              </summary>
              <div style={{ marginTop: "16px" }}>
                <ul className="rows tight">
                  {data.recent.map((r, i) => (
                    <li key={i}>
                      <span>{r.subject} · {r.skill} · {r.lang}</span>
                      <span>
                        <span className={r.correct ? "ok-text" : "no-text"}>{r.correct ? "Right" : "Not quite"}</span>{" "}
                        <span className="muted small">{r.when}</span>
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            </details>
          )}
        </>
      )}
    </main>
  );
}
