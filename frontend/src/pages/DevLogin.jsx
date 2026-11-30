import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useSession } from "../App.jsx";
import { ErrorNote, Loading, useFetch } from "../components/bits.jsx";

export default function DevLogin() {
  const { refresh } = useSession();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState(null);
  const [q, setQ] = useState("");
  const [debouncedQ, setDebouncedQ] = useState("");

  useEffect(() => {
    document.title = "Dev login · LearnBridge";
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedQ(q.trim());
    }, 250);
    return () => clearTimeout(timer);
  }, [q]);

  const url = debouncedQ
    ? `/api/auth/dev/accounts/?q=${encodeURIComponent(debouncedQ)}`
    : "/api/auth/dev/accounts/";

  const { data, error: fetchError, loading, reload } = useFetch(url);

  async function loginAs({ role, id, to }) {
    setBusy(true);
    setActionError(null);
    try {
      const payload = { role };
      if (id !== undefined && id !== null) {
        payload.id = id;
      }
      await api.post("/api/auth/dev/", payload);
      await refresh();
      navigate(to);
    } catch (err) {
      setActionError(err.message || "Failed to log in.");
      setBusy(false);
    }
  }

  return (
    <main id="main" className="page narrow-wide">
      <h1>Dev login</h1>
      <p className="muted">
        Sign in to any registered student, teacher or administrator without a password.
      </p>

      {actionError && <ErrorNote error={{ message: actionError }} />}

      <section className="band dev-section">
        <h2>Quick test accounts</h2>
        <p className="muted">Default dev accounts for rapid testing.</p>
        <div className="dev-quick-btns">
          <button
            type="button"
            className="btn small"
            disabled={busy}
            onClick={() => loginAs({ role: "student", to: "/learn/dashboard" })}
          >
            Dev student
          </button>
          <button
            type="button"
            className="btn small"
            disabled={busy}
            onClick={() => loginAs({ role: "teacher", to: "/teacher" })}
          >
            Dev teacher
          </button>
          <button
            type="button"
            className="btn small"
            disabled={busy}
            onClick={() => loginAs({ role: "admin", to: "/manage" })}
          >
            Dev admin
          </button>
        </div>
      </section>

      {loading && !data && <Loading />}
      {fetchError && <ErrorNote error={fetchError} onRetry={reload} />}

      {data && (
        <>
          <section className="band dev-section">
            <div className="dev-heading-row">
              <h2>Students</h2>
              <span className="muted small">
                {data.learners_total} {data.learners_total === 1 ? "student" : "students"}
              </span>
            </div>
            <div className="dev-search-bar">
              <label htmlFor="dev-student-search" className="sr-only">
                Search students by name or class code
              </label>
              <input
                id="dev-student-search"
                type="search"
                placeholder="Search students by name or class code..."
                value={q}
                onChange={(e) => setQ(e.target.value)}
                autoComplete="off"
              />
              {q && (
                <button
                  type="button"
                  className="textlink small dev-clear-btn"
                  onClick={() => setQ("")}
                >
                  Clear
                </button>
              )}
            </div>

            {data.learners_total > 100 && data.learners.length === 100 && (
              <p className="notice small">
                Showing first 100 of {data.learners_total} students. Use the search box above to narrow results.
              </p>
            )}

            {data.learners.length === 0 ? (
              <p className="muted">No students found matching your search.</p>
            ) : (
              <ul className="rows">
                {data.learners.map((learner) => (
                  <li key={learner.id}>
                    <div>
                      <b>{learner.name}</b>
                      <p className="muted small">
                        Class {learner.grade}
                        {learner.class_name
                          ? ` · ${learner.class_name} (${learner.code})`
                          : " · No class"}
                        {` · ${learner.answers} ${learner.answers === 1 ? "answer" : "answers"}`}
                      </p>
                    </div>
                    <button
                      type="button"
                      className="btn small quiet"
                      disabled={busy}
                      onClick={() =>
                        loginAs({ role: "student", id: learner.id, to: "/learn/dashboard" })
                      }
                    >
                      Log in
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="band dev-section">
            <div className="dev-heading-row">
              <h2>Teachers</h2>
              <span className="muted small">
                {data.teachers.length} {data.teachers.length === 1 ? "teacher" : "teachers"}
              </span>
            </div>
            {data.teachers.length === 0 ? (
              <p className="muted">No teachers found.</p>
            ) : (
              <ul className="rows">
                {data.teachers.map((teacher) => (
                  <li key={teacher.id}>
                    <div>
                      <b>{teacher.username}</b>
                      {teacher.is_demo && (
                        <span className="muted small"> · sample data, read only</span>
                      )}
                      <p className="muted small">
                        {teacher.classes.length > 0
                          ? teacher.classes
                              .map((c) => `${c.name} (${c.code}, Class ${c.grade})`)
                              .join(" · ")
                          : "No classes"}
                      </p>
                    </div>
                    <button
                      type="button"
                      className="btn small quiet"
                      disabled={busy}
                      onClick={() =>
                        loginAs({ role: "teacher", id: teacher.id, to: "/teacher" })
                      }
                    >
                      Log in
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="band dev-section">
            <div className="dev-heading-row">
              <h2>Super admin</h2>
              <span className="muted small">
                {data.admins.length} {data.admins.length === 1 ? "admin" : "admins"}
              </span>
            </div>
            {data.admins.length === 0 ? (
              <p className="muted">No super admin accounts found.</p>
            ) : (
              <ul className="rows">
                {data.admins.map((admin) => (
                  <li key={admin.id}>
                    <div>
                      <b>{admin.username}</b>
                      <p className="muted small">Full system access</p>
                    </div>
                    <button
                      type="button"
                      className="btn small quiet"
                      disabled={busy}
                      onClick={() => loginAs({ role: "admin", id: admin.id, to: "/manage" })}
                    >
                      Log in
                    </button>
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
