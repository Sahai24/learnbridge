import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { api, SCRIPT } from "../api.js";
import { useSession } from "../App.jsx";
import { GapLegend, GapTag, Marked, ScriptSwitch, useReducedMotion } from "../components/bits.jsx";

const DEMO = {
  en: "Ravi has 12 mangoes and gives away 5. How many mangoes are left?",
  hi: "रवि के पास 12 आम हैं। वह 5 आम दे देता है। अब कितने आम बचे हैं?",
  kn: "ರವಿಯ ಬಳಿ 12 ಮಾವಿನಹಣ್ಣುಗಳಿವೆ. ಅವನು 5 ಹಣ್ಣುಗಳನ್ನು ಕೊಡುತ್ತಾನೆ. ಈಗ ಎಷ್ಟು ಮಾವಿನಹಣ್ಣುಗಳು ಉಳಿದಿವೆ?",
};
const LANGS = [
  { code: "en", name: "English" },
  { code: "hi", name: "Hindi" },
  { code: "kn", name: "Kannada" },
];

// The one orchestrated moment: the words change script, the numbers never move.
function HeroDemo() {
  const [lang, setLang] = useState("en");
  const touched = useRef(false);
  const reduced = useReducedMotion();

  useEffect(() => {
    if (reduced) return undefined;
    const steps = [[1700, "hi"], [3900, "kn"], [6100, "en"]];
    const timers = steps.map(([ms, l]) => setTimeout(() => !touched.current && setLang(l), ms));
    return () => timers.forEach(clearTimeout);
  }, [reduced]);

  return (
    <figure className="demo" aria-label="The same problem in three languages">
      <div className="demo-sum" aria-hidden="true">
        <mark className="num big">12</mark>
        <span className="minus">−</span>
        <mark className="num big">5</mark>
      </div>
      <div className="demo-text" lang={lang}>
        <AnimatePresence mode="wait" initial={false}>
          <motion.p
            key={lang}
            initial={reduced ? false : { opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={reduced ? { opacity: 0 } : { opacity: 0, y: -10 }}
            transition={{ duration: 0.28, ease: "easeOut" }}
          >
            <Marked text={DEMO[lang]} />
          </motion.p>
        </AnimatePresence>
      </div>
      <figcaption>
        <ScriptSwitch
          langs={LANGS}
          value={lang}
          onChange={(l) => {
            touched.current = true;
            setLang(l);
          }}
        />
        <span className="muted">Same numbers in every language. Try the three letters.</span>
      </figcaption>
    </figure>
  );
}

const SAMPLE = [
  { name: "Ananya", cells: ["secure", "secure", "language", "secure"] },
  { name: "Rohan", cells: ["skill", "secure", "skill", "both"] },
  { name: "Meera", cells: ["language", "language", "secure", "language"] },
  { name: "Arjun", cells: ["secure", "skill", "secure", "unknown"] },
];
const SKILL_NAMES = ["Fractions", "Money", "Perimeter and area", "Time"];

const CAUSES = [
  ["Right in both languages", "secure", "Nothing to fix. A harder item comes next."],
  ["Right in the stronger language, wrong in the other", "language", "The maths is fine. The words are the barrier."],
  ["Wrong in every language", "skill", "The concept needs practice, in the stronger language."],
  ["Wrong in the stronger language, right in the other", "unknown", "Probably a slip. One more question settles it."],
];

const NEXT = [
  ["skill", "Concept practice at the right difficulty, in the stronger language."],
  ["language", "Word help first, then the same skill in the weaker language without help."],
  ["both", "Start in the stronger language, then add the other language with word help."],
  ["secure", "Harder items, with the odd question in the other language."],
];

export default function Home() {
  const { session, refresh } = useSession();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  async function openDemo() {
    setBusy(true);
    setError(null);
    try {
      await api.post("/api/auth/demo/");
      await refresh();
      navigate("/teacher");
    } catch (e) {
      setError(e.message);
      setBusy(false);
    }
  }

  return (
    <main className="page">
      <section className="hero">
        <div className="hero-copy">
          <h1>A wrong answer: is it the maths, or the words?</h1>
          <p className="lede">
            LearnBridge asks the same question in English, Hindi and Kannada. How a child answers across the
            languages shows whether they need help with the subject, help with the language, or both.
          </p>
          <div className="actions">
            <Link className="btn" to="/learn">Start learning</Link>
            {session.demo_mode && (
              <button className="btn quiet" onClick={openDemo} disabled={busy}>Open the demo class</button>
            )}
            <Link className="textlink" to="/teacher/login">Teacher log in</Link>
          </div>
          {error && <p className="error" role="alert">{error}</p>}
          {session.demo_mode && (
            <p className="muted small">
              The demo class holds simulated learners only. To appear in it, start learning with class code{" "}
              <b>{session.demo_code}</b>.
            </p>
          )}
        </div>
        <HeroDemo />
      </section>

      <section className="band">
        <div className="band-head">
          <h2>What a teacher sees</h2>
          <p>One row per child, one column per skill. Colour and texture both say what kind of help is needed.</p>
        </div>
        <div className="scroll">
          <table className="map" aria-label="Sample gap map">
            <thead>
              <tr><th scope="col">Learner</th>{SKILL_NAMES.map((s) => <th key={s} scope="col">{s}</th>)}</tr>
            </thead>
            <tbody>
              {SAMPLE.map((r) => (
                <tr key={r.name}>
                  <th scope="row">{r.name}</th>
                  {r.cells.map((c, i) => (
                    <td key={i}><GapTag label={c} /></td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <GapLegend />
        <p className="muted small">Sample layout. The demo class shows the real thing.</p>
      </section>

      <section className="band two">
        <div>
          <h2>Classes 1 to 10, six subjects</h2>
          <p className="muted">Questions are matched to the learner's class, and every topic can be studied in three languages.</p>
        </div>
        <ul className="rows">
          {session.subjects.map((s) => (
            <li key={s.key}>
              <div>
                <b>{s.names.en}</b>
                <p className="muted" lang="hi">{s.names.hi} · <span lang="kn">{s.names.kn}</span></p>
              </div>
              <span className="muted small">{s.kind === "language" ? "Instructions in the other two languages" : "In English, Hindi or Kannada"}</span>
            </li>
          ))}
        </ul>
      </section>

      <section className="band two">
        <div>
          <h2>How the cause is found</h2>
          <p className="muted">The problem is asked in two languages, far apart in the session. The pattern of answers points to the cause.</p>
        </div>
        <ul className="rows">
          {CAUSES.map(([when, label, what]) => (
            <li key={when}>
              <div>
                <b>{when}</b>
                <p>{what}</p>
              </div>
              <GapTag label={label} text={label === "unknown" ? "Ask again" : undefined} />
            </li>
          ))}
        </ul>
      </section>

      <section className="band two">
        <div>
          <h2>What the child gets next</h2>
          <p className="muted">The next exercise follows the gap type. Teachers can override any of it.</p>
        </div>
        <ul className="rows">
          {NEXT.map(([label, what]) => (
            <li key={label}>
              <p>{what}</p>
              <GapTag label={label} />
            </li>
          ))}
        </ul>
      </section>

      <section className="band end">
        <h2>See how well it works</h2>
        <p>Results from simulated learners, with the assumptions written next to them.</p>
        <Link className="btn quiet" to="/research">Read the evaluation</Link>
      </section>
    </main>
  );
}
