import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { api } from "../api.js";
import { ScriptSwitch, useReducedMotion } from "../components/bits.jsx";
import SpokenText from "../components/SpokenText.jsx";
import { useSpeaker } from "../speech.js";

function Ticks({ done, total }) {
  return (
    <div className="ticks" role="img" aria-label={`${done} of ${total} done`}>
      {Array.from({ length: total }, (_, i) => (
        <i key={i} className={i < done ? "on" : ""} />
      ))}
    </div>
  );
}

export default function Play() {
  const navigate = useNavigate();
  const reduced = useReducedMotion();
  const [q, setQ] = useState(null);
  const [choice, setChoice] = useState(null);   // index of the chosen answer, the same in every language
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const { at, failed, speak, stop } = useSpeaker();

  const load = useCallback(
    async (lang, fresh) => {
      try {
        const query = new URLSearchParams({ ...(lang && { lang }), ...(fresh && { fresh: 1 }) }).toString();
        const r = await api.get(`/api/learner/activity/${query ? `?${query}` : ""}`);
        if (r.status === "summary") return navigate("/learn/summary", { replace: true });
        stop();
        setQ(r.question);
        setError(null);
      } catch (e) {
        if (e.status === 401) navigate("/learn", { replace: true });
        else setError(e.message);
      }
    },
    [navigate, stop]
  );

  // every visit to this page starts with a newly made question (once, even when React runs effects twice)
  const visited = useRef(false);
  useEffect(() => {
    document.title = "Practice · LearnBridge";
  }, []);

  useEffect(() => {
    if (q?.skill_name) {
      document.title = `${q.skill_name} · Practice · LearnBridge`;
    }
  }, [q]);

  useEffect(() => {
    if (visited.current) return;
    visited.current = true;
    load(undefined, true);
  }, [load]);

  function sayAnswer(r) {
    speak([{ id: "answer", text: `${r.ui.answer_is} ${r.answer_text}`, lang: q.tts }]);
  }

  async function check() {
    setBusy(true);
    setError(null);
    stop();
    try {
      const r = await api.post("/api/learner/answer/", { choice, shown_lang: q.lang, key: q.key });
      setResult(r);
      // say the right answer straight away, so the student hears and sees which one it was
      sayAnswer(r);
    } catch (e) {
      setError(e.message);
    }
    setBusy(false);
  }

  async function next() {
    stop();
    setChoice(null);
    setResult(null);
    setQ(null);
    await load();
  }

  // the question first, then each choice, which lights up while it is read
  function listen() {
    speak([
      { id: "q", text: q.text, lang: q.tts },
      ...q.options.map((o, i) => ({ id: `option-${i}`, text: o, lang: q.tts })),
    ]);
  }

  if (!q)
    return (
      <main id="main" className="page narrow">
        <h1 className="sr-only">Practice question</h1>
        <div className="back-bar no-print">
          <Link to="/learn/dashboard" className="textlink back-link">Back to dashboard</Link>
        </div>
        {error ? <p className="error" role="alert">{error}</p> : <p className="muted" role="status">Getting your question</p>}
      </main>
    );

  const done = q.progress.done + (result ? 1 : 0);
  const options = result ? result.options : q.options;
  return (
    <main id="main" className="page play">
      <h1 className="sr-only">{q.progress.label}: {q.skill_name}</h1>
      <div className="back-bar no-print">
        <Link to="/learn/dashboard" className="textlink back-link">Back to dashboard</Link>
      </div>

      <div className="play-bar">
        <div>
          <b>{q.progress.label}</b>
          <span className="muted"> · {q.subject}: {q.skill_name}</span>
        </div>
        {q.progress.total ? <Ticks done={done} total={q.progress.total} /> : <span className="muted">{done} practised</span>}
      </div>

      {q.langs.length > 1 && <ScriptSwitch langs={q.langs} value={q.lang} onChange={(l) => load(l)} disabled={!!result} />}

      {q.reason && <p className="why">{q.reason}</p>}

      <div className="slate question" lang={q.lang}>
        <AnimatePresence mode="wait" initial={false}>
          <motion.p
            key={`${q.key}-${q.lang}`}
            className="q"
            initial={reduced ? false : { opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.22 }}
          >
            <SpokenText text={q.text} id="q" at={at} />
          </motion.p>
        </AnimatePresence>
      </div>

      <button className="btn quiet small" onClick={listen} disabled={!!result}>{q.ui.listen}</button>
      {at && <button className="textlink small stop" onClick={stop} aria-label="Stop reading">■</button>}
      {failed && <span className="muted small"> No sound for this language right now, so the words light up without sound.</span>}

      {q.help && (
        <div className="helpbox" lang={q.help.lang}>
          <b>{q.ui.help}</b>
          <p>{q.help.text}</p>
          <p className="muted small">{q.help.options.join("  ·  ")}</p>
        </div>
      )}

      {q.glossary && (
        <table className="words" aria-label={q.ui.words}>
          <caption>{q.ui.words}</caption>
          <tbody>
            {q.glossary.map((g) => (
              <tr key={g.en}>
                <td lang="en">{g.en}</td>
                <td lang="hi">{g.hi}</td>
                <td lang="kn">{g.kn}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <div className="keys" role="radiogroup" aria-label="Answers" lang={q.lang}>
        {options.map((o, i) => (
          <motion.button
            key={i}
            type="button"
            role="radio"
            aria-checked={choice === i}
            className={`key ${choice === i ? "on" : ""} ${result && i === result.answer ? "right" : ""} ${result && choice === i && !result.correct ? "wrong" : ""} ${at && (at.id === `option-${i}` || (at.id === "answer" && result && i === result.answer)) ? "speaking" : ""}`}
            disabled={!!result}
            onClick={() => setChoice(i)}
            whileTap={reduced ? undefined : { scale: 0.96 }}
          >
            {o}
          </motion.button>
        ))}
      </div>

      {error && <p className="error" role="alert">{error}</p>}

      <AnimatePresence mode="wait" initial={false}>
        {!result ? (
          <motion.div key="check" exit={{ opacity: 0 }} transition={{ duration: 0.12 }}>
            <button className="btn" disabled={choice === null || busy} onClick={check}>{q.ui.check}</button>
          </motion.div>
        ) : (
          <motion.div
            key="result"
            className={`result ${result.correct ? "ok" : "no"}`}
            role="status"
            initial={reduced ? false : { opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ type: "spring", stiffness: 380, damping: 28 }}
            lang={result.lang}
          >
            <p className="verdict">{result.correct ? result.ui.correct : result.ui.wrong}</p>
            <p className="answer-line"><SpokenText text={`${result.ui.answer_is} ${result.answer_text}`} id="answer" at={at} /></p>
            <div className="result-actions">
              <button className="btn" onClick={next} autoFocus>{result.ui.next}</button>
              <button className="btn quiet" onClick={() => sayAnswer(result)}>{q.ui.listen}</button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </main>
  );
}
