import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ErrorNote, Loading, SubjectTabs, useFetch } from "../components/bits.jsx";
import ClassHeader from "../components/ClassHeader.jsx";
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
          <ClassHeader classInfo={data.class} currentPage="Overview" />
          <div className="head-row">
            <div>
              <h1>{data.class.name}</h1>
              <p className="muted">Class {data.class.grade} · learners join with class code <b className="code">{data.class.code}</b></p>
            </div>
            <div className="actions">
              <Link className="btn quiet" to="/feedback">Give feedback</Link>
            </div>
          </div>
          <SubjectTabs subjects={data.subjects} value={data.subject} onChange={setSubject} />
          <section className="band">
            <h2>Where the class stands</h2>
            <SkillBars summary={data.summary} />
          </section>
          <section className="band">
            <h2>Gap map</h2>
            <p className="muted">
              Select a name to see the answers behind a label and to change the recommendation. This table refreshes by itself
              {updated ? `; last updated ${updated}` : ""}. <button type="button" className="textlink" onClick={reload}>Refresh now</button>
            </p>
            <GapMap data={data} />
          </section>
        </>
      )}
    </main>
  );
}
