import { useEffect } from "react";
import { ErrorNote, Loading, useFetch } from "../components/bits.jsx";

const pct = (v) => `${Math.round(v * 100)}%`;
const dec = (v) => v.toFixed(3);
const num = (v) => v.toFixed(1);

// Two bars on a shared scale, so the difference is visible without reading the numbers.
function Pair({ title, a, b, fmt, max, note }) {
  const top = max || Math.max(a, b) * 1.15;
  return (
    <div className="pair">
      <div className="pair-title">{title}{note && <span className="muted small"> {note}</span>}</div>
      <div className="pair-row"><span>Two-factor</span><div className="meter"><i className="a" style={{ width: `${(a / top) * 100}%` }} /></div><b>{fmt(a)}</b></div>
      <div className="pair-row"><span>Baseline</span><div className="meter"><i className="b" style={{ width: `${(b / top) * 100}%` }} /></div><b>{fmt(b)}</b></div>
    </div>
  );
}

export default function Research() {
  const { data, error, loading, reload } = useFetch("/api/research/");
  const r = data && data.results;

  useEffect(() => {
    document.title = "How well it works · LearnBridge";
  }, []);

  return (
    <main id="main" className="page narrow-wide">
      <h1>How well it works</h1>
      <p className="lede">
        These numbers come from simulated learners whose true skill and language confidence are known, so every label can
        be checked. They are not results from real children.
      </p>
      {loading && <Loading />}
      {error && <ErrorNote error={error} onRetry={reload} />}
      {data && !r && <p>The evaluation has not been run on this server yet.</p>}
      {r && (
        <>
          <section className="band">
            <h2>RQ1: finding true skill gaps</h2>
            <p className="muted">
              Two-factor model (skill plus language) against a language-agnostic baseline, on {r.rq1.n_learners} new simulated
              learners ({r.rq1.n_skill_labels} skill labels).
            </p>
            <Pair title="Skill-gap detection: accuracy" a={r.rq1.skill_gap.two_factor.accuracy} b={r.rq1.skill_gap.baseline.accuracy} fmt={pct} max={1} />
            <Pair title="Skill gaps wrongly flagged" note="(lower is better)" a={r.rq1.skill_gap.two_factor.false_positive_rate} b={r.rq1.skill_gap.baseline.false_positive_rate} fmt={pct} max={1} />
            <Pair title="Language gaps mistaken for skill gaps" note="(lower is better)" a={r.rq1.language_gap_mistaken_for_skill_gap.two_factor} b={r.rq1.language_gap_mistaken_for_skill_gap.baseline} fmt={pct} max={1} />
            <Pair title="Four-way label accuracy" a={r.rq1.four_class_accuracy.two_factor} b={r.rq1.four_class_accuracy.baseline} fmt={pct} max={1} />
            <Pair title="Predicting the next answer (AUC)" a={r.rq1.response_prediction.auc.two_factor} b={r.rq1.response_prediction.auc.baseline} fmt={dec} max={1} />
            <p>
              The language factor cuts false skill-gap flags and the share of language gaps mistaken for skill gaps. The
              four-way label is still hard from a 12-question check, with accuracy only {pct(r.rq1.four_class_accuracy.two_factor)}. More
              questions per skill would help, and the teacher can override any label.
            </p>
          </section>

          <section className="band">
            <h2>RQ2: choosing the next exercise</h2>
            <p className="muted">
              Practice questions needed until every skill is mastered, for {r.rq2.n_learners} simulated learners who started with
              at least one gap. Fewer is better.
            </p>
            <Pair title="All learners" a={r.rq2.overall.gap.mean} b={r.rq2.overall.score.mean} fmt={num} />
            <Pair title={`Learners with a language gap (${r.rq2.language_weak.n})`} a={r.rq2.language_weak.gap.mean} b={r.rq2.language_weak.score.mean} fmt={num} />
            <Pair title={`Learners without a language gap (${r.rq2.language_ok.n})`} a={r.rq2.language_ok.gap.mean} b={r.rq2.language_ok.score.mean} fmt={num} />
            <p className="muted small">Here "Two-factor" is recommending by gap type and "Baseline" is recommending by score alone.</p>
          </section>

          <section className="band">
            <h2>RQ3: the teacher report</h2>
            {data.feedback.n ? (
              <p>
                {data.feedback.n} teacher{data.feedback.n === 1 ? "" : "s"} rated the report {data.feedback.rating} out of 5 on average;{" "}
                {data.feedback.would_change} said it would change a classroom decision.
              </p>
            ) : (
              <p>No teacher feedback yet. Teachers can leave a rating from the class page.</p>
            )}
          </section>

          <section className="band">
            <h2>Assumptions behind these numbers</h2>
            <ul className="plainlist">{r.assumptions.map((a) => <li key={a}>{a}</li>)}</ul>
          </section>
        </>
      )}
    </main>
  );
}
