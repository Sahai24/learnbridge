import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api.js";
import { Marked, ScriptSwitch } from "../components/bits.jsx";
import ActionBar from "../components/ActionBar.jsx";
import { validateTestSubmission } from "../missingFields.js";

// Answers are kept in this browser until the test is handed in, so a reload does not lose them.
const saved = {
  read(id) {
    try {
      return JSON.parse(localStorage.getItem(`lb-test-${id}`)) || {};
    } catch (e) {
      return {};
    }
  },
  write(id, value) {
    try {
      localStorage.setItem(`lb-test-${id}`, JSON.stringify(value));
    } catch (e) {
      /* private browsing */
    }
  },
  clear(id) {
    try {
      localStorage.removeItem(`lb-test-${id}`);
    } catch (e) {
      /* private browsing */
    }
  },
};

function Result({ result }) {
  return (
    <>
      <h1>{result.title}</h1>
      <p className="lede">You got <b>{result.score} of {result.total}</b> right.
        {result.practise.length > 0 ? ` Practise next: ${result.practise.join(", ")}.` : " Well done!"}</p>
      <ol className="paper">
        {result.questions.map((q, i) => (
          <li key={i} lang={q.lang}>
            <p className="q-small"><Marked text={q.text} /></p>
            <p>
              <span className={q.correct ? "ok-text" : "no-text"}>{q.correct ? "Right" : "Not right"}</span>
              {" · "}You answered: {q.chosen ?? "nothing"}
              {!q.correct && <> · Right answer: <mark className="num">{q.answer}</mark></>}
            </p>
            {!q.correct && q.explanation && <p className="muted small">{q.explanation}</p>}
          </li>
        ))}
      </ol>
      <Link className="btn" to="/learn/dashboard">Back to my dashboard</Link>
    </>
  );
}

export default function TakeTest() {
  const { id } = useParams();
  const [paper, setPaper] = useState(null);
  const [answers, setAnswers] = useState({});     // question key -> choice index
  const [lang, setLang] = useState("en");
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const used = useRef({});                        // the language each question was answered in
  const started = useRef(false);

  useEffect(() => {
    document.title = "Test · LearnBridge";
  }, []);

  useEffect(() => {
    if (paper?.title) {
      document.title = `${paper.title} · LearnBridge`;
    }
  }, [paper]);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    api.post(`/api/learner/tests/${id}/start/`)
      .then((p) => {
        const kept = saved.read(p.attempt);
        setAnswers(kept.answers || {});
        used.current = kept.used || {};
        setPaper(p);
      })
      .catch((e) => setError(e.message));
  }, [id]);

  const shownIn = (q) => (q.text[lang] ? lang : "en");

  function choose(q, i) {
    const next = { ...answers, [q.key]: i };
    used.current = { ...used.current, [q.key]: shownIn(q) };
    setAnswers(next);
    saved.write(paper.attempt, { answers: next, used: used.current });
  }

  async function handIn(e) {
    e.preventDefault();
    const blank = paper.questions.filter((q) => answers[q.key] === undefined).length;
    if (blank && !window.confirm(`${blank} ${blank === 1 ? "question has" : "questions have"} no answer. Hand in anyway?`)) return;
    setBusy(true);
    setError(null);
    const body = {};
    paper.questions.forEach((q) => {
      body[q.key] = { choice: answers[q.key] ?? null, lang: used.current[q.key] || shownIn(q) };
    });
    try {
      const r = await api.post(`/api/learner/attempts/${paper.attempt}/submit/`, { answers: body });
      saved.clear(paper.attempt);
      setResult(r);
      window.scrollTo(0, 0);
    } catch (err) {
      setError(err.message);
    }
    setBusy(false);
  }

  const answered = paper ? paper.questions.filter((q) => answers[q.key] !== undefined).length : 0;
  const total = paper ? paper.questions.length : 0;
  const validation = paper ? validateTestSubmission(paper.questions, answers) : { valid: true, missing: null };

  return (
    <main id="main" className="page play">
      {!paper && !error && <p className="muted" role="status">Getting your test</p>}
      {!paper && error && (
        <>
          <p className="error" role="alert">{error}</p>
          <Link className="btn" to="/learn/dashboard">Back to my dashboard</Link>
        </>
      )}
      {result && <Result result={result} />}
      {paper && !result && (
        <form onSubmit={handIn}>
          <h1>{paper.title}</h1>
          <p className="muted">{answered} of {paper.questions.length} answered. Answers are kept in this browser if you leave, so you can change an answer until you hand in.</p>
          <ScriptSwitch langs={paper.langs} value={lang} onChange={setLang} />
          <ol className="paper">
            {paper.questions.map((q) => {
              const l = shownIn(q);
              return (
                <li key={q.key} id={`q-item-${q.key}`} tabIndex={-1} lang={l}>
                  <p className="q-small" id={`q-${q.key}`}><Marked text={q.text[l]} /></p>
                  <div className="keys small-keys" role="radiogroup" aria-labelledby={`q-${q.key}`}>
                    {q.options[l].map((o, i) => (
                      <button key={i} type="button" role="radio" aria-checked={answers[q.key] === i}
                              className={`key ${answers[q.key] === i ? "on" : ""}`} onClick={() => choose(q, i)}>
                        {o}
                      </button>
                    ))}
                  </div>
                </li>
              );
            })}
          </ol>
          {error && <p className="error" role="alert">{error}</p>}
          <ActionBar
            progressText={`${answered} of ${total} answered`}
            progressValue={total > 0 ? (answered / total) * 100 : 0}
            actionLabel={busy ? "Handing in..." : "Hand in the test"}
            onAction={handIn}
            missing={validation.missing}
            onBlocked={() => {
              if (validation.firstUnansweredKey) {
                const el = document.getElementById(`q-item-${validation.firstUnansweredKey}`);
                el?.scrollIntoView({ behavior: "smooth", block: "center" });
                el?.focus?.();
              }
            }}
            secondaryActions={
              !validation.valid ? (
                <button type="submit" className="btn quiet small" disabled={busy}>
                  Hand in anyway
                </button>
              ) : null
            }
          />
        </form>
      )}
    </main>
  );
}
