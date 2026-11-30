import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ErrorNote, Loading, SubjectTabs, useFetch } from "../components/bits.jsx";
import PageHead from "../components/PageHead.jsx";
import Panel from "../components/Panel.jsx";
import { GapMap, SkillBars } from "../components/classparts.jsx";

export default function ClassView() {
  const { code } = useParams();
  const [subject, setSubject] = useState(null);
  const { data, error, loading, updated, reload } = useFetch(`/api/teacher/classes/${code}/${subject ? `?subject=${subject}` : ""}`, { every: 10000 });

  useEffect(() => {
    document.title = data ? `${data.class.name} · LearnBridge` : "Class overview · LearnBridge";
  }, [data]);

  return (
    <main id="main" className="page">
      {loading && !data && <Loading />}
      {error && <ErrorNote error={error} onRetry={reload} />}
      {data && (
        <>
          <PageHead
            kicker={`Class ${data.class.grade} · Code ${data.class.code}`}
            title={data.class.name}
            lede={`Learners join with class code ${data.class.code}.`}
            actions={
              <Link className="btn quiet small" to="/feedback">Give feedback</Link>
            }
          />
          <SubjectTabs subjects={data.subjects} value={data.subject} onChange={setSubject} />
          <Panel kicker="Mastery" title="Where the class stands">
            <SkillBars summary={data.summary} />
          </Panel>
          <Panel
            kicker="Diagnostic"
            title="Gap map"
            aside={updated ? `Last updated ${updated}` : null}
          >
            <p className="muted" style={{ marginBottom: "14px" }}>
              Select a name to see the answers behind a label and to change the recommendation. This table refreshes by itself.{" "}
              <button type="button" className="textlink" onClick={reload}>Refresh now</button>
            </p>
            <GapMap data={data} />
          </Panel>
        </>
      )}
    </main>
  );
}
