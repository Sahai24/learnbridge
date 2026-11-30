import { useEffect } from "react";
import { Link, useParams } from "react-router-dom";
import { ErrorNote, Loading, useFetch } from "../components/bits.jsx";
import { HBars, Kpis } from "../components/charts.jsx";
import ClassHeader from "../components/ClassHeader.jsx";

const TAG = { needs: "gap-skill", developing: "gap-language", more: "gap-unknown", secure: "gap-secure" };

function Topic({ t }) {
  const weak = t.status === "needs" || t.status === "developing";
  return (
    <article className="topic">
      <h3>{t.name} <span className={`gap ${TAG[t.status]}`}>{t.status_text}</span></h3>
      <p className="muted small">
        {t.correct} of {t.answers} answered right{t.status !== "more" ? `; ${t.accuracy}% of the latest ones` : ""}
        {t.blanks > 0 ? ` · ${t.blanks} left blank` : ""}
      </p>
      {(weak || t.mistakes.length > 0) && (
        <>
          {t.mistakes.length > 0 && (
            <>
              <h4>What is going wrong, and how to fix it</h4>
              <ul className="plainlist">
                {t.mistakes.map((m) => (
                  <li key={m.code}><b>{m.what}</b> <span className="muted small">seen {m.times} {m.times === 1 ? "time" : "times"}</span><br />{m.fix}</li>
                ))}
              </ul>
            </>
          )}
          {weak && (
            <>
              <h4>How to improve</h4>
              <ul className="plainlist">
                <li>In class: {t.plan.teach}</li>
                <li>At home: {t.plan.home}</li>
                {t.chapters.map((c) => (
                  <li key={c.id}>Revisit “{c.chapter}” in {c.book}{c.pages ? `, ${c.pages}` : ""}.</li>
                ))}
                {t.language && <li>{t.language}</li>}
              </ul>
            </>
          )}
          {t.examples.length > 0 && (
            <>
              <h4>Examples from the student's answers</h4>
              <ul className="plainlist">
                {t.examples.map((e, i) => (
                  <li key={i}>
                    {e.question}<br />
                    <span className="no-text">Answered: {e.chosen}</span> · <span className="ok-text">Right answer: {e.right}</span>
                    {e.why && <><br /><span className="muted small">{e.why}</span></>}
                  </li>
                ))}
              </ul>
            </>
          )}
        </>
      )}
    </article>
  );
}

export default function StudentReport() {
  const { code, id } = useParams();
  const { data, error, loading, reload } = useFetch(`/api/teacher/classes/${code}/learners/${id}/report/`);
  const today = new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });
  useEffect(() => {
    document.title = data ? `${data.learner.name} report · LearnBridge` : "Student report · LearnBridge";
  }, [data]);

  return (
    <main id="main" className="page report">
      {loading && !data && <Loading />}
      {error && <ErrorNote error={error} onRetry={reload} />}
      {data && (
        <>
          <ClassHeader classInfo={data.class} currentPage={`${data.learner.name}: report`} />
          <p className="small no-print">
            <Link to={`/teacher/class/${code}/learner/${id}`}>View learner overview and recommendations</Link>
          </p>
          <div className="head-row">
            <div>
              <h1>{data.learner.name}: maths report</h1>
              <p className="muted">{data.class.name} · Class {data.learner.grade} · {today}</p>
            </div>
            <button className="btn no-print" onClick={() => window.print()}>Print or save as PDF</button>
          </div>
          <p className="lede">{data.summary}</p>

          {data.answers > 0 && (
            <>
              <section className="band tight">
                <Kpis items={[
                  { value: data.answers, label: "questions answered" },
                  { value: `${data.accuracy}%`, label: "answered right" },
                  { value: data.tests.length, label: data.tests.length === 1 ? "test taken" : "tests taken" },
                ]} />
              </section>

              {data.tests.length > 0 && (
                <section className="band two">
                  <div><h2>Test scores</h2></div>
                  <HBars rows={data.tests.map((t, i) => {
                    const earlier = data.tests.slice(0, i).filter((x) => x.title === t.title).length;
                    return { name: earlier ? `${t.title}, try ${earlier + 1}` : t.title, value: t.percent, note: `${t.score} of ${t.total}, ${t.when}` };
                  })} />
                </section>
              )}

              <section className="band">
                <h2>Topic by topic</h2>
                <p className="muted">Topics that need the most help come first.</p>
                {data.topics.map((t) => <Topic key={t.topic} t={t} />)}
              </section>

              {data.languages.length > 1 && (
                <section className="band two">
                  <div>
                    <h2>By language</h2>
                    <p className="muted">A language far below the others suggests the words, not the maths, are getting in the way.</p>
                  </div>
                  <HBars rows={data.languages.map((l) => ({ name: l.name, value: l.accuracy, note: `${l.answers} ${l.answers === 1 ? "answer" : "answers"}` }))} />
                </section>
              )}
            </>
          )}

          {data.untested.length > 0 && (
            <section className="band">
              <h2>Not checked yet</h2>
              <p>{data.untested.join(", ")}</p>
            </section>
          )}
          <p className="muted small">
            This report is worked out from the student's answers using fixed rules. A wrong choice suggests a likely mistake; it does not prove it
            (children also guess). Confirm by asking the student to explain their working.
            {data.ai_questions ? " Some questions were written by AI and approved by a teacher." : ""}
          </p>
        </>
      )}
    </main>
  );
}
