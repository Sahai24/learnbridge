import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, GapTag, GradeSelect, Loading, ScriptSwitch, SubjectTabs, useFetch } from "../components/bits.jsx";
import { AccuracyLine, HBars, Kpis, Pips } from "../components/charts.jsx";

const LEVELS = [
  ["easy", "Easy", "Start gently"],
  ["medium", "Medium", "Right in the middle"],
  ["hard", "Hard", "A real challenge"],
];

function JoinClass({ onJoined }) {
  const [code, setCode] = useState("");
  const [error, setError] = useState(null);
  async function join(e) {
    e.preventDefault();
    setError(null);
    try {
      await api.post("/api/learner/join/", { code });
      onJoined();
    } catch (err) {
      setError(err.message);
    }
  }
  return (
    <form onSubmit={join} className="inline-form">
      <label htmlFor="jc">Class code</label>
      <input id="jc" value={code} onChange={(e) => setCode(e.target.value.toUpperCase())} maxLength={8} placeholder="From your teacher" autoComplete="off" />
      <button className="btn small" disabled={!code.trim()}>Join class</button>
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
    <div className="selfstudy" id="self-study">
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

const phaseHint = (s) => (s.phase === "diagnostic" ? (s.answers ? "quick check" : "not started") : `${s.secure} of ${s.topics} secure`);

export default function Dashboard() {
  const navigate = useNavigate();
  const { data, error, loading, reload } = useFetch("/api/learner/dashboard/");
  const [preset, setPreset] = useState(null);

  if (error && error.status === 401)
    return (
      <main className="page narrow">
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
    document.getElementById("self-study")?.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  const subjectName = data ? data.subject_names.en : "";
  return (
    <main className="page">
      {loading && !data && <Loading />}
      {error && <ErrorNote error={error} />}
      {data && (
        <>
          <div className="head-row">
            <div>
              <h1>Hi, {data.learner.name}</h1>
              <p className="muted">
                Class {data.learner.grade}
                {data.class ? <> · in <b>{data.class.name}</b>. Your teacher can see your progress.</> : <>. You are not in a class yet, so no teacher can see your progress. Have a class code?</>}
              </p>
              {!data.class && <JoinClass onJoined={reload} />}
            </div>
          </div>

          <SubjectTabs subjects={data.subjects} value={data.subject} onChange={pickSubject} hint={phaseHint} />

          {data.phase === "diagnostic" ? (
            <section className="band">
              <h2>Take the {subjectName} quick check</h2>
              <p className="lede">
                {data.diagnostic.done === 0
                  ? `A few short questions show where you are strong in ${subjectName} and where to help. Then this page fills with your topics and progress.`
                  : `You have done ${data.diagnostic.done} of about ${data.diagnostic.total} questions.`}
              </p>
              <Link className="btn" to="/learn/play">{data.diagnostic.done === 0 ? "Start the quick check" : "Continue the quick check"}</Link>
            </section>
          ) : (
            <>
              <section className="band tight">
                <Kpis items={[
                  { value: data.totals.answers, label: "questions answered", note: "all subjects" },
                  { value: data.totals.accuracy === null ? "none" : `${data.totals.accuracy}%`, label: "answered right" },
                  { value: data.totals.streak, label: data.totals.streak === 1 ? "day in a row" : "days in a row", note: `${data.totals.days} ${data.totals.days === 1 ? "day" : "days"} studied` },
                  { value: `${data.totals.secure} of ${data.totals.topics}`, label: `${subjectName} topics secure` },
                ]} />
              </section>

              <section className="band two">
                <div>
                  <h2>Your {subjectName} topics</h2>
                  <p className="muted">The level goes up as you answer more questions right. Study any topic any time.</p>
                  {data.next && (
                    <div className="recommend">
                      <b>Suggested for you</b>
                      <p>{data.next.skill} in {data.next.lang}. {data.next.reason}</p>
                      <button className="btn small" onClick={backToRecommended}>Practise this</button>
                    </div>
                  )}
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

              <section className="band two">
                <div>
                  <h2>Study at your own pace</h2>
                  <p className="muted">Pick a topic, a language and how hard it should be. You choose how long to keep going.</p>
                  {data.mode && (
                    <div className="recommend">
                      <b>Self study is on</b>
                      <p>{data.mode.subject === data.subject ? "" : `${data.mode.subject}: `}{data.skills.find((s) => s.key === data.mode.skill)?.name || data.mode.skill}, {data.options.langs.find((l) => l.code === data.mode.lang)?.name}, {data.mode.level}.</p>
                      <button className="btn small" onClick={() => navigate("/learn/play")}>Continue</button>{" "}
                      <button className="textlink" onClick={backToRecommended}>Go back to suggested practice</button>
                    </div>
                  )}
                </div>
                <SelfStudy key={`${data.subject}-${preset || "x"}`} data={data} preset={preset} onStart={startSelf} />
              </section>

              <section className="band two">
                <div>
                  <h2>How you are doing</h2>
                  <p className="muted">In {subjectName} you seem most comfortable in <b>{data.strong}</b>. If another language has a lower score, practise it with reading help.</p>
                </div>
                <div>
                  <AccuracyLine points={data.trend} />
                  <h3>By language</h3>
                  <HBars rows={data.languages.map((l) => ({ name: l.name, value: l.accuracy, note: `${l.answers} answers` }))} />
                </div>
              </section>
            </>
          )}

          {data.recent.length > 0 && (
            <section className="band two">
              <div><h2>Recent answers</h2></div>
              <ul className="rows tight">
                {data.recent.map((r, i) => (
                  <li key={i}>
                    <span>{r.subject} · {r.skill} · {r.lang}</span>
                    <span><span className={r.correct ? "ok-text" : "no-text"}>{r.correct ? "Right" : "Not quite"}</span> <span className="muted small">{r.when}</span></span>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}
    </main>
  );
}
