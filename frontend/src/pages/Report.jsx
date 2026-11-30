import { useEffect } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { ErrorNote, GapTag, Loading, SubjectTabs, useFetch } from "../components/bits.jsx";
import ClassHeader from "../components/ClassHeader.jsx";
import { GapMap, SkillBars } from "../components/classparts.jsx";

export default function Report() {
  const { code } = useParams();
  const [params, setParams] = useSearchParams();
  const subject = params.get("subject");
  const { data, error, loading, reload } = useFetch(`/api/teacher/classes/${code}/${subject ? `?subject=${subject}` : ""}`);
  const today = new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });

  useEffect(() => {
    document.title = data ? `Class report: ${data.class.name} · LearnBridge` : "Class report · LearnBridge";
  }, [data]);

  return (
    <main id="main" className="page report">
      {loading && <Loading />}
      {error && <ErrorNote error={error} onRetry={reload} />}
      {data && (
        <>
          <ClassHeader classInfo={data.class} currentPage="Class report" />
          <div className="head-row">
            <div>
              <h1>{data.class.name}: progress report</h1>
              <p className="muted">Class {data.class.grade} · {data.subjects.find((x) => x.key === data.subject).names.en} · {today} · class code {data.class.code}</p>
            </div>
            <button className="btn no-print" onClick={() => window.print()}>Print or save as PDF</button>
          </div>
          <div className="no-print"><SubjectTabs subjects={data.subjects} value={data.subject} onChange={(k) => setParams({ subject: k })} /></div>
          <section className="band">
            <h2>Where the class stands</h2>
            <SkillBars summary={data.summary} />
          </section>
          <section className="band">
            <h2>Gap map</h2>
            <GapMap data={data} linkLearners={false} />
          </section>
          <section className="band">
            <h2>Suggested next steps</h2>
            <ul className="rows">
              {data.rows.map((r) => {
                const todo = r.cells.filter((c) => !["secure", "unknown"].includes(c.label));
                return (
                  <li key={r.learner.id}>
                    <div>
                      <b>{r.learner.name}</b>
                      {todo.length === 0 ? (
                        <p className="muted">{r.learner.n === 0 ? "Has not started yet." : "No gaps found so far."}</p>
                      ) : (
                        todo.map((c) => {
                          const skill = data.skills.find((s) => s.key === c.skill).name;
                          return (
                            <p key={c.skill}>
                              {skill}: <GapTag label={c.label} text={c.text} /> {data.actions[c.label]}
                            </p>
                          );
                        })
                      )}
                    </div>
                  </li>
                );
              })}
            </ul>
          </section>
          <p className="muted small">Labels come from a short diagnostic and are estimates. A teacher's judgement comes first.</p>
        </>
      )}
    </main>
  );
}
