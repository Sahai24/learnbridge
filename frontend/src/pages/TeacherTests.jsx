import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, Loading, useFetch } from "../components/bits.jsx";

const QUESTION_COUNTS = [5, 10, 15, 20];

export default function TeacherTests() {
  const navigate = useNavigate();
  const { data, error, loading, reload } = useFetch("/api/teacher/tests/");

  const [classCode, setClassCode] = useState("");
  const [selectedTopics, setSelectedTopics] = useState([]);
  const [count, setCount] = useState(10);
  const [title, setTitle] = useState("");
  const [titleTouched, setTitleTouched] = useState(false);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState(null);

  useEffect(() => {
    document.title = "Tests · LearnBridge";
  }, []);

  const classes = data?.classes || [];
  const tests = data?.tests || [];
  const isDemo = data?.is_demo;

  // Preselect class when classes load
  useEffect(() => {
    if (classes.length > 0 && !classCode) {
      setClassCode(classes[0].code);
    }
  }, [classes, classCode]);

  const currentClass = classes.find((c) => c.code === classCode) || classes[0];
  const classTopics = currentClass?.topics || [];

  // Reset topics and prefilled title when class changes
  const handleClassChange = (newCode) => {
    setClassCode(newCode);
    setSelectedTopics([]);
    setTitle("");
    setTitleTouched(false);
  };

  // Toggle single topic
  const toggleTopic = (key) => {
    const next = selectedTopics.includes(key)
      ? selectedTopics.filter((k) => k !== key)
      : [...selectedTopics, key];
    setSelectedTopics(next);

    if (!titleTouched) {
      if (next.length === 0) {
        setTitle("");
      } else {
        const names = next
          .map((k) => classTopics.find((t) => t.key === k)?.name || k)
          .slice(0, 3);
        const nameStr = names.join(", ");
        setTitle(next.length > 3 ? `${nameStr} +${next.length - 3} more` : nameStr);
      }
    }
  };

  // Select all or deselect all
  const toggleSelectAll = () => {
    if (selectedTopics.length === classTopics.length) {
      setSelectedTopics([]);
      if (!titleTouched) setTitle("");
    } else {
      const allKeys = classTopics.map((t) => t.key);
      setSelectedTopics(allKeys);
      if (!titleTouched) {
        setTitle(currentClass ? `${currentClass.name} maths test` : "All topics test");
      }
    }
  };

  async function handleCreate(e) {
    e.preventDefault();
    if (!classCode) return;
    if (selectedTopics.length === 0) {
      setFormError("Tick at least one topic for the test.");
      return;
    }
    setBusy(true);
    setFormError(null);
    try {
      const res = await api.post(`/api/teacher/classes/${classCode}/tests/`, {
        title: title.trim() || `${currentClass?.name || "Class"} test`,
        topics: selectedTopics,
        count,
        chapters: [],
      });
      setSelectedTopics([]);
      setTitle("");
      setTitleTouched(false);
      await reload();
      navigate(`/teacher/class/${classCode}/test/${res.id}`);
    } catch (err) {
      setFormError(err.message || "Failed to create test.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main id="main" className="page">
      <div className="head-row">
        <div>
          <h1>Tests</h1>
          <p className="muted">
            Create topic-based tests for your classes. Questions are created fresh for every student.
          </p>
        </div>
      </div>

      {loading && !data && <Loading />}
      {error && <ErrorNote error={error} onRetry={reload} />}

      {data && (
        <>
          {/* Create test section */}
          <section className="band" id="create-test">
            <h2>Set a new test</h2>

            {classes.length === 0 ? (
              <div>
                <p className="muted">You need to create a class before setting tests.</p>
                <Link to="/teacher" className="btn small">Create a class</Link>
              </div>
            ) : isDemo ? (
              <p className="notice">
                Creating tests is disabled on the demo account because it is shared and read-only.
                Create your own teacher account to set tests.
              </p>
            ) : (
              <form onSubmit={handleCreate} className="selfstudy" style={{ marginTop: "16px" }}>
                {classes.length > 1 ? (
                  <div className="field-row">
                    <label className="field-label" htmlFor="tc-class">Class</label>
                    <select
                      id="tc-class"
                      value={classCode}
                      onChange={(e) => handleClassChange(e.target.value)}
                    >
                      {classes.map((c) => (
                        <option key={c.code} value={c.code}>
                          {c.name} (Class {c.grade})
                        </option>
                      ))}
                    </select>
                  </div>
                ) : (
                  <div className="field-row">
                    <span className="field-label">Class</span>
                    <b>{classes[0]?.name} (Class {classes[0]?.grade})</b>
                  </div>
                )}

                <div className="field-row">
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "6px" }}>
                    <span className="field-label" id="topics-label">
                      Topics ({selectedTopics.length} of {classTopics.length} selected)
                    </span>
                    <button
                      type="button"
                      className="linklike small"
                      onClick={toggleSelectAll}
                    >
                      {selectedTopics.length === classTopics.length ? "Deselect all" : "Select all"}
                    </button>
                  </div>
                  <div className="choices" role="group" aria-labelledby="topics-label">
                    {classTopics.map((t) => {
                      const on = selectedTopics.includes(t.key);
                      return (
                        <button
                          key={t.key}
                          type="button"
                          className={on ? "on" : ""}
                          aria-pressed={on}
                          onClick={() => toggleTopic(t.key)}
                        >
                          {t.name}
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div className="field-row">
                  <span className="field-label" id="count-label">Number of questions</span>
                  <div className="choices" role="group" aria-labelledby="count-label">
                    {QUESTION_COUNTS.map((c) => (
                      <button
                        key={c}
                        type="button"
                        className={count === c ? "on" : ""}
                        aria-pressed={count === c}
                        onClick={() => setCount(c)}
                      >
                        {c}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="field-row">
                  <label className="field-label" htmlFor="test-title">Test name</label>
                  <input
                    id="test-title"
                    value={title}
                    onChange={(e) => {
                      setTitle(e.target.value);
                      setTitleTouched(true);
                    }}
                    placeholder="e.g. Unit 1 Maths Test"
                    maxLength={120}
                    required
                  />
                </div>

                {formError && <p className="error" role="alert">{formError}</p>}

                <div className="action-row" style={{ marginTop: "14px" }}>
                  <button
                    type="submit"
                    className="btn"
                    disabled={busy || selectedTopics.length === 0 || !title.trim()}
                  >
                    {busy ? "Creating test..." : "Give this test"}
                  </button>
                </div>
              </form>
            )}
          </section>

          {/* Existing tests list across all classes */}
          <section className="band" id="existing-tests" style={{ marginTop: "24px" }}>
            <h2>All tests</h2>
            {tests.length === 0 ? (
              <p className="muted">No tests have been set yet.</p>
            ) : (
              <ul className="rows">
                {tests.map((t) => (
                  <li key={t.id}>
                    <div>
                      <b className="skillname">
                        <Link to={`/teacher/class/${t.class_code}/test/${t.id}`}>{t.title}</Link>
                      </b>
                      <p className="muted small">
                        {t.class_name} (Class {t.grade}) · {t.questions} questions ·{" "}
                        {t.done} of {t.learners} completed · set {t.created}
                        {t.open ? "" : " · closed"}
                      </p>
                    </div>
                    <Link
                      className="btn quiet small"
                      to={`/teacher/class/${t.class_code}/test/${t.id}`}
                    >
                      Results
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </main>
  );
}
