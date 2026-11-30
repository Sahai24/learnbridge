import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { api } from "../api.js";
import { Marked, ScriptSwitch, useReducedMotion } from "../components/bits.jsx";

function Ticks({ done, total }) {
  return (
    <div className="ticks" role="img" aria-label={`${done} of ${total} done`}>
      {Array.from({ length: total }, (_, i) => (
        <i key={i} className={i < done ? "on" : ""} />
      ))}
    </div>
  );
}

function speak(q) {
  if (!("speechSynthesis" in window)) return false;
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(q.text);
  u.lang = q.tts;
  window.speechSynthesis.speak(u);
  return true;
}

export default function Play() {
  const navigate = useNavigate();
  const reduced = useReducedMotion();
  const [q, setQ] = useState(null);
  const [choice, setChoice] = useState(null);   // index of the chosen answer, the same in every language
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [audioNote, setAudioNote] = useState(false);

  const load = useCallback(
    async (lang) => {
      try {
        const r = await api.get(`/api/learner/activity/${lang ? `?lang=${lang}` : ""}`);
        if (r.status === "summary") return navigate("/learn/summary", { replace: true });
        setQ(r.question);
        setError(null);
      } catch (e) {
        if (e.status === 401) navigate("/learn", { replace: true });
        else setError(e.message);
      }
    },
    [navigate]
  );

  useEffect(() => {
    load();
  }, [load]);

  async function check() {
    setBusy(true);
    setError(null);
    try {
      setResult(await api.post("/api/learner/answer/", { choice, shown_lang: q.lang }));
    } catch (e) {
      setError(e.message);
    }
    setBusy(false);
  }

  async function next() {
    setChoice(null);
    setResult(null);
    setQ(null);
    await load();
  }

  function listen() {
    const ok = speak(q);
    const voices = "speechSynthesis" in window ? window.speechSynthesis.getVoices() : [];
    const prefix = q.tts.slice(0, 2);
    setAudioNote(!ok || (voices.length > 0 && !voices.some((v) => v.lang && v.lang.toLowerCase().startsWith(prefix))));
  }

  if (!q) return <main className="page narrow">{error ? <p className="error" role="alert">{error}</p> : <p className="muted" role="status">Getting your question</p>}</main>;

  const done = q.progress.done + (result ? 1 : 0);
  const options = result ? result.options : q.options;
  return (
    <main className="page play">
      <div className="play-bar">
        <div>
          <b>{q.progress.label}</b>
          <span className="muted"> · {q.subject}: {q.skill_name}</span>
          {" "}<Link className="textlink small" to="/learn/dashboard">My dashboard</Link>
        </div>
        {q.progress.total ? <Ticks done={done} total={q.progress.total} /> : <span className="muted">{done} practised</span>}
      </div>

      {q.langs.length > 1 && <ScriptSwitch langs={q.langs} value={q.lang} onChange={(l) => load(l)} disabled={!!result} />}

      {q.reason && <p className="why">{q.reason}</p>}

      <div className="question" lang={q.lang}>
        <AnimatePresence mode="wait" initial={false}>
          <motion.p
            key={`${q.key}-${q.lang}`}
            className="q"
            initial={reduced ? false : { opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.22 }}
          >
            <Marked text={q.text} />
          </motion.p>
        </AnimatePresence>
      </div>

      <button className="btn quiet small" onClick={listen}>{q.ui.listen}</button>
      {audioNote && <span className="muted small"> Audio for this language may not be installed on this device.</span>}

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
            className={`key ${choice === i ? "on" : ""} ${result && i === result.answer ? "right" : ""} ${result && choice === i && !result.correct ? "wrong" : ""}`}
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
            <p>{result.ui.answer_is}: <mark className="num">{result.answer_text}</mark></p>
            <button className="btn" onClick={next} autoFocus>{result.ui.next}</button>
          </motion.div>
        )}
      </AnimatePresence>
    </main>
  );
}
