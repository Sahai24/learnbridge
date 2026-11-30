import { useEffect } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { ErrorNote, GapTag, Loading, SubjectTabs, useFetch } from "../components/bits.jsx";
import PageHead from "../components/PageHead.jsx";
import Panel from "../components/Panel.jsx";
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
          <PageHead
            kicker={`Class ${data.class.grade} · ${today}`}
            title={`${data.class.name}: progress report`}
            lede={`Class code ${data.class.code} · ${data.subjects.find((x) => x.key === data.subject)?.names?.en || ""}`}
            actions={
              <button className="btn no-print small" onClick={() => window.print()}>Print or save as PDF</button>
            }
          />
          <div className="no-print"><SubjectTabs subjects={data.subjects} value={data.subject} onChange={(k) => setParams({ subject: k })} /></div>
          <Panel kicker="Mastery" title="Where the class stands">
            <SkillBars summary={data.summary} />
          </Panel>
          <Panel kicker="Diagnostic" title="Gap map">
            <GapMap data={data} linkLearners={false} />
          </Panel>
          <Panel kicker="Guidance" title="Suggested next steps">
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
          </Panel>
          <p className="muted small">Labels come from a short diagnostic and are estimates. A teacher's judgement comes first.</p>
        </>
      )}
    </main>
  );
}
