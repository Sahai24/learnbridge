import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, Loading, useFetch } from "../components/bits.jsx";
import PageHead from "../components/PageHead.jsx";
import Panel from "../components/Panel.jsx";

export default function TeacherBooks() {
  const { data: classesData, error: classesError, loading: classesLoading, reload: reloadClasses } =
    useFetch("/api/teacher/classes/");

  const [booksByCode, setBooksByCode] = useState({});
  const [booksLoading, setBooksLoading] = useState(false);
  const [booksError, setBooksError] = useState(null);
  const [retryCount, setRetryCount] = useState(0);

  useEffect(() => {
    document.title = "Textbooks · LearnBridge";
  }, []);

  const reloadAll = () => {
    reloadClasses();
    setRetryCount((c) => c + 1);
  };

  useEffect(() => {
    if (!classesData || !classesData.classes) {
      setBooksByCode({});
      setBooksLoading(false);
      return;
    }
    if (classesData.classes.length === 0) {
      setBooksByCode({});
      setBooksLoading(false);
      setBooksError(null);
      return;
    }

    let live = true;
    setBooksLoading(true);
    setBooksError(null);

    Promise.all(
      classesData.classes.map((c) =>
        api
          .get(`/api/teacher/classes/${c.code}/books/`)
          .then((res) => ({ code: c.code, books: res.books || [] }))
      )
    )
      .then((results) => {
        if (!live) return;
        const map = {};
        results.forEach((r) => {
          map[r.code] = r.books;
        });
        setBooksByCode(map);
        setBooksLoading(false);
        setBooksError(null);
      })
      .catch((err) => {
        if (!live) return;
        setBooksError(err.message || "Failed to load textbooks");
        setBooksLoading(false);
      });

    return () => {
      live = false;
    };
  }, [classesData, retryCount]);

  const classes = classesData?.classes || [];
  const isDemo = classesData?.is_demo;
  const isLoading = classesLoading || (classes.length > 0 && booksLoading && !booksError);

  return (
    <main id="main" className="page">
      <PageHead
        kicker="Curriculum"
        title="Textbooks"
        lede="Upload class textbooks to generate questions and tests matched to your curriculum."
      />

      {isLoading && <Loading />}
      {classesError && <ErrorNote error={classesError} onRetry={reloadAll} />}
      {!classesError && booksError && <ErrorNote error={{ message: booksError }} onRetry={reloadAll} />}

      {!isLoading && !classesError && !booksError && classesData && classes.length === 0 && (
        <Panel kicker="Getting started" title="No classes yet">
          <p className="lede">You don't have any classes yet.</p>
          <p className="muted">
            Textbooks belong to a class so their chapters and questions match what that class is studying.
          </p>
          <div className="actions" style={{ marginTop: "16px" }}>
            <Link className="btn" to="/teacher">Create a class first</Link>
          </div>
        </Panel>
      )}

      {!isLoading && !classesError && !booksError && classesData && classes.length === 1 && (
        <Panel kicker={`Class ${classes[0].grade}`} title={classes[0].name} aside={`Code: ${classes[0].code}`}>
          {isDemo && (
            <p className="notice" style={{ marginBottom: "20px" }}>
              Uploading is not available on the demo account because it is shared and read-only. Create your own teacher account to upload textbooks.
            </p>
          )}

          <div style={{ padding: "8px 0" }}>
            <p style={{ margin: "0 0 14px" }}>
              <b>{booksByCode[classes[0].code]?.length || 0}</b>{" "}
              {booksByCode[classes[0].code]?.length === 1 ? "textbook uploaded" : "textbooks uploaded"}
            </p>

            {booksByCode[classes[0].code] && booksByCode[classes[0].code].length > 0 && (
              <ul className="rows" style={{ margin: "14px 0" }}>
                {booksByCode[classes[0].code].map((b) => (
                  <li key={b.id}>
                    <div>
                      <b>{b.title}</b>
                      <p className="muted small">
                        {b.chapters.length} {b.chapters.length === 1 ? "chapter" : "chapters"} · added {b.added}
                      </p>
                    </div>
                    <Link className="btn quiet small" to={`/teacher/class/${classes[0].code}/books`}>
                      View chapters
                    </Link>
                  </li>
                ))}
              </ul>
            )}

            <div className="actions" style={{ marginTop: "20px" }}>
              {!isDemo ? (
                <Link className="btn" to={`/teacher/class/${classes[0].code}/books#upload`}>
                  Upload textbook
                </Link>
              ) : null}
              <Link className="btn quiet" to={`/teacher/class/${classes[0].code}/books`}>
                Books and tests
              </Link>
            </div>
          </div>
        </Panel>
      )}

      {!isLoading && !classesError && !booksError && classesData && classes.length > 1 && (
        <Panel kicker="All classes" title="Class textbooks">
          {isDemo && (
            <p className="notice" style={{ marginBottom: "20px" }}>
              Uploading is not available on the demo account because it is shared and read-only. Create your own teacher account to upload textbooks.
            </p>
          )}

          <ul className="rows tall">
            {classes.map((c) => {
              const bookList = booksByCode[c.code] || [];
              return (
                <li key={c.code}>
                  <div>
                    <b className="skillname">
                      <Link to={`/teacher/class/${c.code}?tab=textbooks`}>{c.name}</Link>
                    </b>
                    {(c.is_demo || c.name.includes("Sample data") || c.name.includes("simulated learners")) && (
                      <span className="badge small" style={{ marginLeft: "8px" }}>Sample data</span>
                    )}
                    <p className="muted">
                      Class {c.grade} · Code <b className="code">{c.code}</b> ·{" "}
                      <b>{bookList.length}</b> {bookList.length === 1 ? "textbook" : "textbooks"}
                    </p>
                    {bookList.length > 0 && (
                      <p className="muted small">
                        {bookList.map((b) => b.title).join(", ")}
                      </p>
                    )}
                  </div>
                  <div className="actions" style={{ margin: 0 }}>
                    {!isDemo && (
                      <Link className="btn small quiet" to={`/teacher/class/${c.code}?tab=textbooks`}>
                        Upload textbook
                      </Link>
                    )}
                    <Link className="btn small quiet" to={`/teacher/class/${c.code}?tab=textbooks`}>
                      Open
                    </Link>
                  </div>
                </li>
              );
            })}
          </ul>
        </Panel>
      )}
    </main>
  );
}
