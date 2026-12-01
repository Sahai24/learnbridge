import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, GapTag, Loading, SubjectTabs, useFetch } from "../components/bits.jsx";
import PageHead from "../components/PageHead.jsx";
import Panel from "../components/Panel.jsx";
import { GapMap, SkillBars } from "../components/classparts.jsx";
import { validateBookUpload } from "../missingFields.js";

function isSampleClass(c) {
  return c?.is_demo || (c?.name && (c.name.includes("Sample data") || c.name.includes("simulated learners")));
}

function UploadBook({ base, data, onDone }) {
  const [file, setFile] = useState(null);
  const [title, setTitle] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const validation = validateBookUpload({ file, title });

  async function send(e) {
    e.preventDefault();
    if (!validation.valid) {
      document.getElementById("bf")?.focus();
      return;
    }
    const form = e.target;
    setBusy(true);
    setError(null);
    const body = new FormData();
    body.append("file", file);
    body.append("title", title);
    try {
      await api.post(`${base}/books/`, body);
      setFile(null);
      setTitle("");
      form.reset();
      onDone();
    } catch (err) {
      setError(err.message);
    }
    setBusy(false);
  }

  return (
    <form id="upload" onSubmit={send} className="form" style={{ marginBottom: "20px" }}>
      <h3>Upload a textbook</h3>
      <label htmlFor="bf">File</label>
      <input
        id="bf"
        type="file"
        accept={(data.extensions || [".pdf", ".epub", ".docx", ".txt"]).join(",")}
        onChange={(e) => setFile(e.target.files[0] || null)}
        required
      />
      <p className="muted small">PDF, EPUB, Word or text, up to {data.max_mb || 10} MB. Scanned pages (pictures) cannot be read.</p>
      <label htmlFor="bt">Title <span className="muted">(optional)</span></label>
      <input
        id="bt"
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        maxLength={120}
        placeholder="Maths textbook, Class 4"
      />
      {error && <p className="error" role="alert">{error}</p>}
      <div className="action-row" style={{ marginTop: "12px", display: "flex", alignItems: "center", gap: "12px", flexWrap: "wrap" }}>
        <button className="btn" type="submit" disabled={busy || !file}>
          {busy ? "Reading the book..." : "Upload"}
        </button>
        {!validation.valid && (
          <span className="small error" role="alert">{validation.missing}</span>
        )}
      </div>
    </form>
  );
}

function QuestionItem({ q, onReview }) {
  const [busy, setBusy] = useState(false);
  const act = async (action) => {
    setBusy(true);
    await onReview(q.key, action);
    setBusy(false);
  };
  return (
    <li key={q.key}>
      <div>
        <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap", marginBottom: "4px" }}>
          <b>{q.text}</b>
          {q.source_note && <span className="badge small">{q.source_note}</span>}
        </div>
        <ol className="opts" type="A">
          {(q.options || []).map((o, i) => (
            <li key={i} className={i === q.answer ? "ok-text" : ""}>
              {o}{i === q.answer ? " (marked right)" : ""}
            </li>
          ))}
        </ol>
        {q.explanation && <p className="muted small">{q.explanation}</p>}
        <p className="muted small">{q.topic} · {q.approved ? "approved" : "waiting for your check"}</p>
      </div>
      <div className="actions">
        {!q.approved && (
          <button className="btn small" disabled={busy} onClick={() => act("approve")}>
            Approve
          </button>
        )}
        <button className="btn quiet small" disabled={busy} onClick={() => act("delete")}>
          Remove
        </button>
      </div>
    </li>
  );
}

function ChapterPanel({ base, chapter, ai, readOnly, onChange }) {
  const { data, error, loading, reload } = useFetch(`${base}/chapters/${chapter.id}/`);
  const [count, setCount] = useState(5);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null);
  const [failed, setFailed] = useState(null);

  async function act(fn) {
    setFailed(null);
    setMessage(null);
    try {
      await fn();
      reload();
      onChange();
    } catch (e) {
      setFailed(e.message);
    }
    setBusy(false);
  }

  const generate = () => {
    setBusy(true);
    act(async () => {
      const r = await api.post(`${base}/chapters/${chapter.id}/generate/`, { count });
      setMessage(`${r.n} questions written in English, Hindi and Kannada. Check each one before approving it.${r.note ? ` ${r.note}` : ""}`);
    });
  };

  const review = (key, action) => act(() => api.post(`${base}/questions/${key}/`, { action }));

  if (loading && !data) return <Loading />;
  if (error) return <ErrorNote error={error} />;
  return (
    <div className="panel" style={{ marginTop: "12px" }}>
      <p className="muted small">Starts: “{chapter.preview}…”</p>
      {data.samples.length > 0 ? (
        <>
          <b>Sample questions (students get fresh ones each time)</b>
          <ul className="plainlist">
            {data.samples.map((s, i) => (
              <li key={i}>{s.text} <span className="muted small">({s.topic}; answer {s.options[s.answer]})</span></li>
            ))}
          </ul>
        </>
      ) : (
        <p className="muted">No topic is ticked, so no questions can be made from the built-in topics.</p>
      )}
      <b>Questions written from this chapter's text</b>
      {!ai && <p className="muted small">AI generation is not set up on this server (no GEMINI_API_KEY).</p>}
      {ai && !readOnly && (
        <div className="inline-form" style={{ margin: "10px 0" }}>
          <label htmlFor={`n${chapter.id}`}>How many</label>
          <select id={`n${chapter.id}`} value={count} onChange={(e) => setCount(Number(e.target.value))}>
            {[3, 5, 10, 15].map((n) => <option key={n}>{n}</option>)}
          </select>
          <button className="btn small" onClick={generate} disabled={busy}>
            {busy ? "Writing questions..." : "Write questions"}
          </button>
          <span className="muted small">Requests English, Hindi and Kannada.</span>
        </div>
      )}
      {message && <p className="notice" role="status">{message}</p>}
      {failed && <p className="error" role="alert">{failed}</p>}
      {data.questions.length > 0 && (
        <ul className="rows tall" style={{ marginTop: "12px" }}>
          {data.questions.map((q) => <QuestionItem key={q.key} q={q} onReview={review} />)}
        </ul>
      )}
    </div>
  );
}

function ChapterItem({ base, chapter, data, onChange }) {
  const [open, setOpen] = useState(false);
  const [showAll, setShowAll] = useState(false);
  const [error, setError] = useState(null);
  const readOnly = data.class.is_demo;
  const topics = data.topics.filter((t) => showAll || t.in_class || chapter.topics.includes(t.key));

  async function toggle(key) {
    const next = chapter.topics.includes(key) ? chapter.topics.filter((t) => t !== key) : [...chapter.topics, key];
    setError(null);
    try {
      await api.post(`${base}/chapters/${chapter.id}/`, { topics: next });
      onChange();
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <li className="chapter">
      <div className="head-row">
        <div>
          <b>{chapter.title}</b>
          <p className="muted small">
            {chapter.pages ? `Pages ${chapter.pages} · ` : ""}{chapter.words} words
            {chapter.approved ? ` · ${chapter.approved} approved book questions` : ""}
            {chapter.waiting ? ` · ${chapter.waiting} waiting for your check` : ""}
          </p>
        </div>
        <button className="textlink small" onClick={() => setOpen(!open)} aria-expanded={open}>
          {open ? "Close" : "Questions & AI"}
        </button>
      </div>
      <div className="choices small" role="group" aria-label={`Topics in ${chapter.title}`}>
        {topics.map((t) => (
          <button
            key={t.key}
            type="button"
            disabled={readOnly}
            aria-pressed={chapter.topics.includes(t.key)}
            className={chapter.topics.includes(t.key) ? "on" : ""}
            onClick={() => toggle(t.key)}
          >
            {t.name}
          </button>
        ))}
        {!showAll && <button type="button" onClick={() => setShowAll(true)}>Other classes' topics</button>}
      </div>
      {chapter.topics.length === 0 && <p className="muted small">No topic found. Tick the topics this chapter covers.</p>}
      {error && <p className="error" role="alert">{error}</p>}
      {open && <ChapterPanel key={chapter.topics.join()} base={base} chapter={chapter} ai={data.ai} readOnly={readOnly} onChange={onChange} />}
    </li>
  );
}

function CreateTestForm({ base, data, onDone }) {
  const [title, setTitle] = useState("");
  const [chapters, setChapters] = useState([]);
  const [topics, setTopics] = useState([]);
  const [count, setCount] = useState(10);
  const [useBook, setUseBook] = useState(true);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const flip = (list, set, v) => set(list.includes(v) ? list.filter((x) => x !== v) : [...list, v]);
  const hasBookQuestions = (data.books || []).some((b) => (b.chapters || []).some((c) => c.approved));

  async function create(e) {
    e.preventDefault();
    if (!title.trim()) {
      setError("Enter a test name.");
      return;
    }
    if (!chapters.length && !topics.length) {
      setError("Select at least one chapter or curriculum topic.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await api.post(`${base}/tests/`, { title, chapters, topics, count, use_book: useBook && hasBookQuestions });
      setTitle("");
      setChapters([]);
      setTopics([]);
      onDone();
    } catch (err) {
      setError(err.message);
    }
    setBusy(false);
  }

  return (
    <form onSubmit={create} className="selfstudy" style={{ marginBottom: "24px" }}>
      <h3>Set a new class test</h3>
      <div className="field-row">
        <label className="field-label" htmlFor="tt">Test name</label>
        <input
          id="tt"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          maxLength={120}
          placeholder="Unit test 1"
          required
        />
      </div>
      {(data.books || []).map((b) => (
        <fieldset key={b.id} className="picks">
          <legend className="field-label">Chapters from {b.title}</legend>
          {(b.chapters || []).map((c) => (
            <label key={c.id} className="check">
              <input type="checkbox" checked={chapters.includes(c.id)} onChange={() => flip(chapters, setChapters, c.id)} />
              {c.title}
            </label>
          ))}
        </fieldset>
      ))}
      <div className="field-row">
        <span className="field-label" id="et">{(data.books || []).length ? "Add curriculum topics (optional)" : "Topics"}</span>
        <div className="choices" role="group" aria-labelledby="et">
          {(data.topics || []).filter((t) => t.in_class).map((t) => (
            <button
              key={t.key}
              type="button"
              aria-pressed={topics.includes(t.key)}
              className={topics.includes(t.key) ? "on" : ""}
              onClick={() => flip(topics, setTopics, t.key)}
            >
              {t.name}
            </button>
          ))}
        </div>
      </div>
      <div className="field-row">
        <label className="field-label" htmlFor="tn">Number of questions</label>
        <select id="tn" value={count} onChange={(e) => setCount(Number(e.target.value))}>
          {[5, 8, 10, 15, 20, 25, 30].map((n) => <option key={n}>{n}</option>)}
        </select>
      </div>
      {hasBookQuestions && (
        <label className="check">
          <input type="checkbox" checked={useBook} onChange={(e) => setUseBook(e.target.checked)} />
          Include approved questions from the chosen chapters
        </label>
      )}
      <p className="muted small">Every student gets the same topics at the same difficulty, with their own questions.</p>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="action-row" style={{ marginTop: "12px" }}>
        <button className="btn" type="submit" disabled={busy || !title.trim()}>
          {busy ? "Giving test..." : "Give this test to the class"}
        </button>
      </div>
    </form>
  );
}

export default function ClassView({ initialTab }) {
  const { code } = useParams();
  const location = useLocation();
  const [params, setParams] = useSearchParams();
  const searchTab = params.get("tab") || initialTab || "students";
  const [activeTab, setActiveTab] = useState(searchTab === "books" ? "textbooks" : searchTab);

  // Sync tab with URL
  useEffect(() => {
    const qTab = params.get("tab") || initialTab;
    if (qTab) {
      setActiveTab(qTab === "books" ? "textbooks" : qTab);
    }
  }, [params, initialTab]);

  const [subject, setSubject] = useState(null);
  const { data, error, loading, updated, reload } = useFetch(`/api/teacher/classes/${code}/${subject ? `?subject=${subject}` : ""}`, { every: 10000 });
  const { data: booksData, reload: reloadBooks } = useFetch(`/api/teacher/classes/${code}/books/`);

  // Class is ready state
  const isCreated = new URLSearchParams(location.search).get("created") === "1";
  const [showReady, setShowReady] = useState(isCreated);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    document.title = data ? `${data.class.name} · LearnBridge` : "Class overview · LearnBridge";
  }, [data]);

  const handleTabChange = (newTab) => {
    setActiveTab(newTab);
    setParams({ tab: newTab });
  };

  const isSample = isSampleClass(data?.class);
  const base = `/api/teacher/classes/${code}`;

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
              <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
                {isSample && <span className="badge small">Sample data</span>}
                <Link className="btn quiet small" to="/feedback">Give feedback</Link>
              </div>
            }
          />

          {/* "Class is ready" panel shown after creating a class */}
          {showReady && (
            <div className="band class-ready-panel" role="region" aria-label="Class is ready" style={{ margin: "16px 0", padding: "20px", border: "2px solid var(--border, #123C3A)", borderRadius: "8px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: "12px" }}>
                <div>
                  <span className="badge">Class is ready</span>
                  <h2 style={{ margin: "8px 0 4px" }}>{data.class.name} is ready for students</h2>
                  <p className="muted">Share the class code with your students so they can join.</p>
                </div>
                <button type="button" className="btn quiet small" onClick={() => setShowReady(false)}>Dismiss</button>
              </div>

              <div style={{ margin: "16px 0", padding: "16px", background: "var(--box-bg, #f4f6f8)", borderRadius: "8px", textAlign: "center" }}>
                <p className="muted small" style={{ margin: 0 }}>Class Code</p>
                <div style={{ fontSize: "2.4rem", fontWeight: "800", letterSpacing: "4px", margin: "6px 0" }}>
                  {data.class.code}
                </div>
                <button
                  type="button"
                  className="btn small"
                  onClick={() => {
                    navigator.clipboard.writeText(data.class.code);
                    setCopied(true);
                    setTimeout(() => setCopied(false), 2000);
                  }}
                >
                  {copied ? "Copied!" : "Copy code"}
                </button>
              </div>

              <div style={{ padding: "12px 16px", border: "1px dashed var(--line, #ccc)", borderRadius: "6px", marginBottom: "16px" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "8px" }}>
                  <b>Join instructions for students</b>
                  <button type="button" className="btn quiet small" onClick={() => window.print()}>Print instructions</button>
                </div>
                <ol style={{ margin: "8px 0 0", paddingLeft: "20px" }}>
                  <li>Go to LearnBridge at <b>{window.location.origin}/learn</b></li>
                  <li>Select <b>“I have a class code”</b></li>
                  <li>Enter class code <b className="code">{data.class.code}</b> and your first name</li>
                  <li>Choose a 4–6 digit PIN to start learning</li>
                </ol>
              </div>

              <div className="ready-actions">
                <p className="muted small" style={{ marginBottom: "8px" }}>Next actions:</p>
                <div style={{ display: "flex", gap: "12px", flexWrap: "wrap" }}>
                  <button type="button" className="btn" onClick={() => { handleTabChange("textbooks"); setShowReady(false); }}>
                    Upload a textbook
                  </button>
                  <button type="button" className="btn quiet" onClick={() => { handleTabChange("tests"); setShowReady(false); }}>
                    Set first class test
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Class Navigation Tabs */}
          <div className="tabs" role="tablist" style={{ margin: "16px 0 24px" }}>
            <button
              role="tab"
              aria-selected={activeTab === "students"}
              className={`tab ${activeTab === "students" ? "active" : ""}`}
              onClick={() => handleTabChange("students")}
              type="button"
            >
              Students
            </button>
            <button
              role="tab"
              aria-selected={activeTab === "textbooks"}
              className={`tab ${activeTab === "textbooks" ? "active" : ""}`}
              onClick={() => handleTabChange("textbooks")}
              type="button"
            >
              Textbooks and questions
            </button>
            <button
              role="tab"
              aria-selected={activeTab === "tests"}
              className={`tab ${activeTab === "tests" ? "active" : ""}`}
              onClick={() => handleTabChange("tests")}
              type="button"
            >
              Tests
            </button>
            <button
              role="tab"
              aria-selected={activeTab === "report"}
              className={`tab ${activeTab === "report" ? "active" : ""}`}
              onClick={() => handleTabChange("report")}
              type="button"
            >
              Report
            </button>
          </div>

          {/* TAB 1: Students */}
          {activeTab === "students" && (
            <>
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

          {/* TAB 2: Textbooks and questions */}
          {activeTab === "textbooks" && (
            <>
              {booksData && !data.class.is_demo && (
                <Panel kicker="Upload" title="Add a textbook">
                  <UploadBook base={base} data={booksData} onDone={() => { reloadBooks(); reload(); }} />
                </Panel>
              )}

              <Panel kicker="Curriculum" title="Textbooks and chapters">
                {!booksData || booksData.books.length === 0 ? (
                  <p className="muted">No textbooks uploaded yet. Upload a PDF or EPUB to map chapters and generate questions.</p>
                ) : (
                  <ul className="rows tall">
                    {booksData.books.map((b) => (
                      <li key={b.id}>
                        <div style={{ width: "100%" }}>
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                            <b>{b.title}</b>
                            <span className="muted small">Uploaded {b.added}</span>
                          </div>
                          <p className="muted small" style={{ margin: "4px 0 12px" }}>File: {b.filename}</p>
                          <ul className="plainlist" style={{ marginTop: "8px" }}>
                            {b.chapters.map((ch) => (
                              <ChapterItem
                                key={ch.id}
                                base={base}
                                chapter={ch}
                                data={booksData}
                                onChange={() => { reloadBooks(); reload(); }}
                              />
                            ))}
                          </ul>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </Panel>
            </>
          )}

          {/* TAB 3: Tests */}
          {activeTab === "tests" && (
            <>
              {booksData && !data.class.is_demo && (
                <Panel kicker="New test" title="Create a class test">
                  <CreateTestForm base={base} data={booksData} onDone={() => { reloadBooks(); reload(); }} />
                </Panel>
              )}

              <Panel kicker="Class tests" title="Tests given to this class">
                {!booksData || booksData.tests.length === 0 ? (
                  <p className="muted">No tests have been given to this class yet. Use the form above to set a test.</p>
                ) : (
                  <ul className="rows tall">
                    {booksData.tests.map((t) => (
                      <li key={t.id}>
                        <div>
                          <b className="skillname">
                            <Link to={`/teacher/class/${code}/test/${t.id}`}>{t.title}</Link>
                          </b>
                          <p className="muted small">
                            {t.questions} questions · created {t.created} · {t.open ? "open for students" : "closed"}
                          </p>
                          <p style={{ marginTop: "4px" }}>
                            <b>{t.done} of {t.learners}</b> students completed
                          </p>
                        </div>
                        <div className="actions">
                          <Link className="btn small quiet" to={`/teacher/class/${code}/test/${t.id}`}>
                            View results
                          </Link>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </Panel>
            </>
          )}

          {/* TAB 4: Report */}
          {activeTab === "report" && (
            <div className="report">
              <Panel
                kicker={`Class ${data.class.grade} · Report`}
                title={`${data.class.name}: progress report`}
                actions={
                  <button className="btn no-print small" onClick={() => window.print()}>Print or save as PDF</button>
                }
              >
                <div className="no-print" style={{ marginBottom: "16px" }}>
                  <SubjectTabs subjects={data.subjects} value={data.subject} onChange={setSubject} />
                </div>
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
                              const skill = data.skills.find((s) => s.key === c.skill)?.name || c.skill;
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
            </div>
          )}
        </>
      )}
    </main>
  );
}
