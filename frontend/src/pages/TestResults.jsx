import { useEffect } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, Loading, useFetch } from "../components/bits.jsx";
import { HBars, Kpis } from "../components/charts.jsx";
import ClassHeader from "../components/ClassHeader.jsx";

export default function TestResults() {
  const { code, id } = useParams();
  const navigate = useNavigate();
  const url = `/api/teacher/classes/${code}/tests/${id}/`;
  const { data, error, loading, reload } = useFetch(url, { every: 15000 });
  const report = (learner) => `/teacher/class/${code}/learner/${learner}/report`;

  async function setOpen(open) {
    await api.post(url, { open });
    reload();
  }
  async function remove() {
    if (!window.confirm("Delete this test? Answers already given stay in each student's report.")) return;
    await api.post(url, { delete: true });
    navigate(`/teacher/class/${code}/books`);
  }

  useEffect(() => {
    document.title = data ? `${data.test.title}: results · LearnBridge` : "Test results · LearnBridge";
  }, [data]);

  return (
    <main id="main" className="page">
      {loading && !data && <Loading />}
      {error && <ErrorNote error={error} onRetry={reload} />}
      {data && (
        <>
          <ClassHeader classInfo={data.class} currentPage={data.test.title} />
          <div className="head-row">
            <div>
              <h1>{data.test.title}</h1>
              <p className="muted">{data.class.name} · {data.test.questions} questions · set {data.test.created}{data.test.open ? "" : " · closed"}</p>
            </div>
            <div className="actions no-print">
              <button className="btn" onClick={() => window.print()}>Print or save as PDF</button>
              {data.class.code.startsWith("DEMO") ? null : (
                <>
                  <button className="btn quiet" onClick={() => setOpen(!data.test.open)}>{data.test.open ? "Close the test" : "Open the test again"}</button>
                  <button className="textlink" onClick={remove}>Delete</button>
                </>
              )}
            </div>
          </div>

          <section className="band tight">
            <Kpis items={[
              { value: data.students.length, label: "have taken it" },
              { value: data.missing.length, label: "still to take it" },
              { value: data.average === null ? "none" : `${data.average}%`, label: "class average" },
            ]} />
          </section>

          {data.students.length > 0 && (
            <>
              <section className="band two">
                <div>
                  <h2>By topic</h2>
                  <p className="muted">Share of questions answered right by the whole class. Low bars are worth teaching again.</p>
                </div>
                <HBars rows={data.topics.map((t) => ({ name: t.name, value: t.percent }))} />
              </section>
              <section className="band">
                <h2>By student</h2>
                <p className="muted">Lowest score first. Select a name for the full report. The latest attempt is shown.</p>
                <div className="scroll">
                  <table className="map">
                    <thead>
                      <tr>
                        <th scope="col">Student</th>
                        <th scope="col">Score</th>
                        {data.topics.map((t) => <th key={t.key} scope="col">{t.name}</th>)}
                      </tr>
                    </thead>
                    <tbody>
                      {data.students.map((s) => (
                        <tr key={s.id}>
                          <th scope="row">
                            <Link to={report(s.id)}>{s.name}</Link>
                            {s.tries > 1 && <small className="muted">{s.tries} attempts</small>}
                          </th>
                          <td><b>{s.score} of {s.total}</b><small className="muted">{s.percent}%</small></td>
                          {data.topics.map((t) => {
                            const v = s.topics[t.key];
                            const band = v === undefined ? "" : v >= 80 ? "gap gap-secure" : v >= 50 ? "gap gap-language" : "gap gap-skill";
                            return <td key={t.key}>{v === undefined ? <span className="muted">not asked</span> : <span className={band}>{v}%</span>}</td>;
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </>
          )}

          {data.missing.length > 0 && (
            <section className="band">
              <h2>Still to take it</h2>
              <p>{data.missing.map((m) => m.name).join(", ")}</p>
            </section>
          )}
        </>
      )}
    </main>
  );
}
