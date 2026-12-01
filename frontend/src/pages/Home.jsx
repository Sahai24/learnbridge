import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useSession } from "../App.jsx";
import { GapLegend, GapTag } from "../components/bits.jsx";
import { getDiagnosticVerdict } from "../landingVerdict.js";
import "../landing.css";

const MANGO_QUESTIONS = {
  hi: {
    lang: "hi",
    label: "Hindi",
    text: (
      <>
        रवि के पास <mark className="lp-num">12</mark> आम हैं। वह <mark className="lp-num">5</mark> आम दे देता है। अब कितने आम बचे हैं?
      </>
    ),
  },
  kn: {
    lang: "kn",
    label: "Kannada",
    text: (
      <>
        ರವಿಯ ಬಳಿ <mark className="lp-num">12</mark> ಮಾವಿನಹಣ್ಣುಗಳಿವೆ. ಅವನು <mark className="lp-num">5</mark> ಹಣ್ಣುಗಳನ್ನು ಕೊಡುತ್ತಾನೆ. ಈಗ ಎಷ್ಟು ಮಾವಿನಹಣ್ಣುಗಳು ಉಳಿದಿವೆ?
      </>
    ),
  },
  en: {
    lang: "en",
    label: "English",
    text: (
      <>
        Ravi has <mark className="lp-num">12</mark> mangoes and gives away <mark className="lp-num">5</mark>. How many mangoes are left?
      </>
    ),
  },
};

const SAMPLE_STUDENTS = [
  { name: "Ananya", cells: ["secure", "secure", "language", "secure"] },
  { name: "Rohan", cells: ["skill", "secure", "skill", "both"] },
  { name: "Meera", cells: ["language", "language", "secure", "language"] },
  { name: "Arjun", cells: ["secure", "skill", "secure", "unknown"] },
];
const SAMPLE_SKILLS = ["Fractions", "Money", "Perimeter and area", "Time"];

const FOUR_STEPS = [
  {
    num: "1",
    title: "Quick check",
    desc: "A short diagnostic finds what the student knows and which language they understand best.",
  },
  {
    num: "2",
    title: "Gap map",
    desc: "The class view shows skill gaps, language gaps, or both for every topic.",
  },
  {
    num: "3",
    title: "Practice that fits",
    desc: "Students practise topics at their level, with word help when language gets in the way.",
  },
  {
    num: "4",
    title: "Class tests and reports",
    desc: "Teachers set topic tests from syllabus or textbooks and get clear student reports.",
  },
];

export default function Home() {
  const { session } = useSession();

  // Try-it panel state
  const [comfortLang, setComfortLang] = useState("hi");
  const [comfortRight, setComfortRight] = useState(true);
  const [englishRight, setEnglishRight] = useState(false);

  useEffect(() => {
    document.title = "LearnBridge · Language-aware learning";
  }, []);

  const studentDest = session?.learner ? "/learn/dashboard" : "/learn";
  const studentLabel = session?.learner ? "Open my dashboard" : "Start learning";

  const teacherDest = session?.user ? "/teacher" : "/teacher/login";
  const teacherLabel = session?.user ? "Teacher dashboard" : "Teacher sign in";

  const verdict = getDiagnosticVerdict(comfortRight, englishRight);
  const activeQuestion = MANGO_QUESTIONS[comfortLang];
  const englishQuestion = MANGO_QUESTIONS.en;

  return (
    <main id="main" className="lp-wrap">
      {/* 1 & 2. Hero Band & Interactive Chalkboard Try-It Panel */}
      <section className="lp-hero-band" aria-label="Introduction and diagnosis demo">
        <div className="lp-container">
          <div className="lp-hero-grid">
            <div className="lp-hero-copy">
              <h1 className="lp-headline">Wrong answer. Is it the maths, or the words?</h1>
              <p className="lp-lede">
                LearnBridge asks the same question in two languages and uses the pattern of answers to find what a child needs.
              </p>
              <div className="lp-hero-actions">
                <Link className="lp-btn-primary" to={studentDest}>
                  {studentLabel}
                </Link>
                <Link className="lp-btn-secondary" to={teacherDest}>
                  {teacherLabel}
                </Link>
              </div>
              {!session?.learner && (
                <div>
                  <Link className="lp-resume-link" to="/learn?mode=resume">
                    I have been here before
                  </Link>
                </div>
              )}
            </div>

            <div className="lp-try-panel" role="region" aria-label="Interactive diagnosis demo">
              <div className="lp-comfort-bar">
                <span id="comfort-label" className="lp-comfort-label">
                  Meera is more comfortable in
                </span>
                <div className="lp-toggle-pill" role="radiogroup" aria-labelledby="comfort-label">
                  <button
                    type="button"
                    role="radio"
                    aria-checked={comfortLang === "hi"}
                    className={`lp-toggle-btn ${comfortLang === "hi" ? "is-active" : ""}`}
                    onClick={() => setComfortLang("hi")}
                  >
                    Hindi
                  </button>
                  <button
                    type="button"
                    role="radio"
                    aria-checked={comfortLang === "kn"}
                    className={`lp-toggle-btn ${comfortLang === "kn" ? "is-active" : ""}`}
                    onClick={() => setComfortLang("kn")}
                  >
                    Kannada
                  </button>
                </div>
              </div>

              <div className="lp-sheets-row">
                {/* Sheet 1: Comfortable Language */}
                <div className="lp-sheet" lang={activeQuestion.lang}>
                  <div>
                    <div className="lp-sheet-lang">{activeQuestion.label}</div>
                    <p className="lp-sheet-text">{activeQuestion.text}</p>
                  </div>
                  <div
                    className="lp-sheet-choices"
                    role="radiogroup"
                    aria-label={`Meera's answer in ${activeQuestion.label}`}
                  >
                    <button
                      type="button"
                      role="radio"
                      aria-checked={comfortRight}
                      className={`lp-choice-btn ${comfortRight ? "is-selected is-right" : ""}`}
                      onClick={() => setComfortRight(true)}
                    >
                      <span className="lp-radio-shape" aria-hidden="true" />
                      <span>Meera got it right</span>
                    </button>
                    <button
                      type="button"
                      role="radio"
                      aria-checked={!comfortRight}
                      className={`lp-choice-btn ${!comfortRight ? "is-selected is-wrong" : ""}`}
                      onClick={() => setComfortRight(false)}
                    >
                      <span className="lp-radio-shape" aria-hidden="true" />
                      <span>Meera got it wrong</span>
                    </button>
                  </div>
                </div>

                {/* Sheet 2: English */}
                <div className="lp-sheet" lang={englishQuestion.lang}>
                  <div>
                    <div className="lp-sheet-lang">{englishQuestion.label}</div>
                    <p className="lp-sheet-text">{englishQuestion.text}</p>
                  </div>
                  <div
                    className="lp-sheet-choices"
                    role="radiogroup"
                    aria-label="Meera's answer in English"
                  >
                    <button
                      type="button"
                      role="radio"
                      aria-checked={englishRight}
                      className={`lp-choice-btn ${englishRight ? "is-selected is-right" : ""}`}
                      onClick={() => setEnglishRight(true)}
                    >
                      <span className="lp-radio-shape" aria-hidden="true" />
                      <span>Meera got it right</span>
                    </button>
                    <button
                      type="button"
                      role="radio"
                      aria-checked={!englishRight}
                      className={`lp-choice-btn ${!englishRight ? "is-selected is-wrong" : ""}`}
                      onClick={() => setEnglishRight(false)}
                    >
                      <span className="lp-radio-shape" aria-hidden="true" />
                      <span>Meera got it wrong</span>
                    </button>
                  </div>
                </div>
              </div>

              {/* Diagnosis Verdict */}
              <div className="lp-verdict-wrap" aria-live="polite">
                <div className={`lp-verdict-box lp-verdict-${verdict.key}`}>
                  <h2 className="lp-verdict-title">{verdict.title}</h2>
                  <p className="lp-verdict-desc">{verdict.desc}</p>
                </div>
              </div>

              <p className="lp-quiet-note">
                A simplified example: the app looks at many answers before it decides.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* 3. Teachers Section: Page Background */}
      <section className="lp-section-teachers" aria-labelledby="teachers-heading">
        <div className="lp-container">
          <h2 id="teachers-heading" className="lp-section-heading">
            See the whole class at once
          </h2>
          <p className="lp-section-sub">
            One row per child, one column per skill. Gaps show where help is needed before it turns into confusion.
          </p>

          <div className="lp-teachers-grid">
            <div className="lp-gap-map-wrap">
              <div className="scroll">
                <table className="map" aria-label="Sample class gap map">
                  <thead>
                    <tr>
                      <th scope="col">Learner</th>
                      {SAMPLE_SKILLS.map((s) => (
                        <th key={s} scope="col">
                          {s}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {SAMPLE_STUDENTS.map((r) => (
                      <tr key={r.name}>
                        <th scope="row">{r.name}</th>
                        {r.cells.map((c, i) => (
                          <td key={i}>
                            <GapTag label={c} />
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <GapLegend />
              <p className="muted small">Sample layout with made-up names.</p>
            </div>

            <div className="lp-teacher-col">
              <ul className="lp-teacher-abilities">
                <li className="lp-ability-item">
                  <span className="lp-ability-bullet" aria-hidden="true">•</span>
                  <span>Upload a textbook to ground practice questions in your syllabus</span>
                </li>
                <li className="lp-ability-item">
                  <span className="lp-ability-bullet" aria-hidden="true">•</span>
                  <span>Set a test where each student gets different questions on the same topics</span>
                </li>
                <li className="lp-ability-item">
                  <span className="lp-ability-bullet" aria-hidden="true">•</span>
                  <span>Open a report for each student with likely mistakes and revision tips</span>
                </li>
              </ul>
              <div>
                <Link className="lp-btn-secondary-page" to={teacherDest}>
                  {teacherLabel}
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 4. "How it goes" Section: Soft Background */}
      <section className="lp-section-path" aria-labelledby="path-heading">
        <div className="lp-container">
          <h2 id="path-heading" className="lp-section-heading">
            How it goes
          </h2>
          <div className="lp-path" role="list">
            {FOUR_STEPS.map((step) => (
              <div key={step.num} className="lp-path-step" role="listitem">
                <div className="lp-path-num" aria-hidden="true">
                  {step.num}
                </div>
                <div>
                  <h3 className="lp-path-title">{step.title}</h3>
                  <p className="lp-path-desc">{step.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 5. Closing Strip */}
      <section className="lp-section-closing" aria-labelledby="closing-heading">
        <div className="lp-container">
          <div className="lp-closing-content">
            <h2 id="closing-heading" className="lp-closing-headline">
              Maths for Classes 1 to 10, in English, Hindi and Kannada.
            </h2>
            <div className="lp-closing-actions">
              <Link className="lp-btn-primary" to={studentDest}>
                {studentLabel}
              </Link>
              <Link className="lp-btn-secondary-page" to={teacherDest}>
                {teacherLabel}
              </Link>
            </div>
            <p className="lp-eval-line">
              Tested so far with simulated learners only.{" "}
              <Link className="lp-eval-link" to="/research">
                Read the evaluation
              </Link>
            </p>
          </div>
        </div>
      </section>
    </main>
  );
}
