import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, Loading, useFetch } from "../components/bits.jsx";
import PageHead from "../components/PageHead.jsx";
import Panel from "../components/Panel.jsx";
import { validateBookUpload } from "../missingFields.js";

function Upload({ base, data, onDone }) {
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

  const handleUploadClick = (e) => {
    if (!validation.valid) {
      e.preventDefault();
      document.getElementById("bf")?.focus();
    }
  };

  return (
    <form id="upload" onSubmit={send} className="form">
      <h3>Upload a textbook</h3>
      <label htmlFor="bf">File</label>
      <input id="bf" type="file" accept={data.extensions.join(",")} onChange={(e) => setFile(e.target.files[0] || null)} required />
      <p className="muted small">PDF, EPUB, Word or text, up to {data.max_mb} MB. Scanned pages (pictures) cannot be read.</p>
      <label htmlFor="bt">Title <span className="muted">(optional)</span></label>
      <input id="bt" value={title} onChange={(e) => setTitle(e.target.value)} maxLength={120} placeholder="Maths textbook, Class 4" />
      {error && <p className="error" role="alert">{error}</p>}
      <div className="action-row" style={{ marginTop: "12px", display: "flex", alignItems: "center", gap: "12px", flexWrap: "wrap" }}>
        <button className="btn" type="submit" onClick={handleUploadClick}>
          {busy ? "Reading the book..." : "Upload"}
        </button>
        {!validation.valid && (
          <span className="small error" role="alert">{validation.missing}</span>
        )}
      </div>
    </form>
  );
}

function Question({ q, onReview }) {
  return (
    <li>
      <div>
        <b>{q.text}</b>
        <ol className="opts" type="A">
          {q.options.map((o, i) => <li key={i} className={i === q.answer ? "ok-text" : ""}>{o}{i === q.answer ? " (marked right)" : ""}</li>)}
        </ol>
        {q.explanation && <p className="muted small">{q.explanation}</p>}
        <p className="muted small">{q.topic} · {q.approved ? "approved" : "waiting for your check"}</p>
      </div>
      <div className="actions">
        {!q.approved && <button className="btn small" onClick={() => onReview(q.key, "approve")}>Approve</button>}
        <button className="btn quiet small" onClick={() => onReview(q.key, "delete")}>Remove</button>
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
      setMessage(`${r.n} questions written. Check each one before approving it.${r.note ? ` ${r.note}` : ""}`);
    });
  };
  const review = (key, action) => act(() => api.post(`${base}/questions/${key}/`, { action }));

  if (loading && !data) return <Loading />;
  if (error) return <ErrorNote error={error} />;
  return (
    <div className="panel">
      <p className="muted small">Starts: “{chapter.preview}…”</p>
      {data.samples.length > 0 ? (
        <>
          <b>Sample questions (students get fresh ones each time)</b>
          <ul className="plainlist">
            {data.samples.map((s, i) => <li key={i}>{s.text} <span className="muted small">({s.topic}; answer {s.options[s.answer]})</span></li>)}
          </ul>
        </>
      ) : (
        <p className="muted">No topic is ticked, so no questions can be made from the built-in topics.</p>
      )}
      <b>Questions written from this chapter's text</b>
      {!ai && <p className="muted small">Not set up on this server. The administrator can switch it on with an AI key (see the README).</p>}
      {ai && !readOnly && (
        <div className="inline-form">
          <label htmlFor={`n${chapter.id}`}>How many</label>
          <select id={`n${chapter.id}`} value={count} onChange={(e) => setCount(Number(e.target.value))}>
            {[3, 5, 10, 15].map((n) => <option key={n}>{n}</option>)}
          </select>
          <button className="btn small" onClick={generate} disabled={busy}>{busy ? "Writing, this can take a minute or two" : "Write questions"}</button>
          <span className="muted small">The chapter text is sent to Google's Gemini AI service.</span>
        </div>
      )}
      {message && <p className="notice" role="status">{message}</p>}
      {failed && <p className="error" role="alert">{failed}</p>}
      {data.questions.length > 0 && (
        <ul className="rows tall">
          {data.questions.map((q) => <Question key={q.key} q={q} onReview={review} />)}
        </ul>
      )}
    </div>
  );
}

function Chapter({ base, chapter, data, onChange }) {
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
        <button className="textlink small" onClick={() => setOpen(!open)} aria-expanded={open}>{open ? "Close" : "Questions"}</button>
      </div>
      <div className="choices small" role="group" aria-label={`Topics in ${chapter.title}`}>
        {topics.map((t) => (
          <button key={t.key} type="button" disabled={readOnly} aria-pressed={chapter.topics.includes(t.key)}
                  className={chapter.topics.includes(t.key) ? "on" : ""} onClick={() => toggle(t.key)}>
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

function NewTest({ base, data, onDone }) {
  const [title, setTitle] = useState("");
  const [chapters, setChapters] = useState([]);
  const [topics, setTopics] = useState([]);
  const [count, setCount] = useState(10);
  const [useBook, setUseBook] = useState(true);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const flip = (list, set, v) => set(list.includes(v) ? list.filter((x) => x !== v) : [...list, v]);
  const hasBookQuestions = data.books.some((b) => b.chapters.some((c) => c.approved));

  async function create(e) {
    e.preventDefault();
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

  const testValidation = !title.trim()
    ? { valid: false, missing: "Enter a test name" }
    : !chapters.length && !topics.length
    ? { valid: false, missing: "Select at least one chapter or topic" }
    : { valid: true, missing: null };

  const handleTestClick = (e) => {
    if (!testValidation.valid) {
      e.preventDefault();
      if (!title.trim()) {
        document.getElementById("tt")?.focus();
      } else {
        document.getElementById("et")?.scrollIntoView({ behavior: "smooth" });
      }
    }
  };

  return (
    <form onSubmit={create} className="selfstudy">
      <div className="field-row">
        <label className="field-label" htmlFor="tt">Test name</label>
        <input id="tt" value={title} onChange={(e) => setTitle(e.target.value)} maxLength={120} placeholder="Unit test 1" required />
      </div>
      {data.books.map((b) => (
        <fieldset key={b.id} className="picks">
          <legend className="field-label">Chapters from {b.title}</legend>
          {b.chapters.map((c) => (
            <label key={c.id} className="check">
              <input type="checkbox" checked={chapters.includes(c.id)} onChange={() => flip(chapters, setChapters, c.id)} />
              {c.title}
            </label>
          ))}
        </fieldset>
      ))}
      <div className="field-row">
        <span className="field-label" id="et">{data.books.length ? "Add more topics (optional)" : "Topics"}</span>
        <div className="choices" role="group" aria-labelledby="et">
          {data.topics.filter((t) => t.in_class).map((t) => (
            <button key={t.key} type="button" aria-pressed={topics.includes(t.key)} className={topics.includes(t.key) ? "on" : ""}
                    onClick={() => flip(topics, setTopics, t.key)}>{t.name}</button>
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
      <div className="action-row" style={{ marginTop: "12px", display: "flex", alignItems: "center", gap: "12px", flexWrap: "wrap" }}>
        <button className="btn" type="submit" onClick={handleTestClick}>
          {busy ? "Giving test..." : "Give this test to the class"}
        </button>
        {!testValidation.valid && (
          <span className="small error" role="alert">{testValidation.missing}</span>
        )}
      </div>
    </form>
  );
}

export default function ClassBooks() {
  const { code } = useParams();
  const location = useLocation();
  const base = `/api/teacher/classes/${code}`;
  const { data, error, loading, reload } = useFetch(`${base}/books/`);
  const [failed, setFailed] = useState(null);
  const lastScrolledRef = useRef(null);

  async function removeBook(b) {
    if (!window.confirm(`Remove “${b.title}”? Answers students have already given are kept.`)) return;
    setFailed(null);
    try {
      await api.post(`${base}/books/${b.id}/delete/`);
      reload();
    } catch (e) {
      setFailed(e.message);
    }
  }

  useEffect(() => {
    document.title = data ? `Books and tests: ${data.class.name} · LearnBridge` : "Books and tests · LearnBridge";
  }, [data]);

  useEffect(() => {
    if (!data || !location.hash) return;
    const scrollKey = `${location.key || "key"}:${location.hash}`;
    if (lastScrolledRef.current === scrollKey) return;

    const hash = location.hash;
    const t = setTimeout(() => {
      if (hash === "#upload") {
        const formEl = document.getElementById("upload");
        if (formEl) {
          formEl.scrollIntoView({ behavior: "smooth", block: "start" });
          const fileInput = formEl.querySelector("input[type='file']") || formEl.querySelector("input");
          fileInput?.focus();
        }
      } else {
        const el = document.querySelector(hash);
        el?.scrollIntoView({ behavior: "smooth", block: "start" });
      }
      lastScrolledRef.current = scrollKey;
    }, 50);

    return () => clearTimeout(t);
  }, [data, location.key, location.hash]);

  return (
    <main id="main" className="page">
      {loading && !data && <Loading />}
      {error && <ErrorNote error={error} onRetry={reload} />}
      {data && (
        <>
          <PageHead
            kicker={`Class ${data.class.grade} · ${data.class.code}`}
            title={`Books and tests: ${data.class.name}`}
            lede={data.class.is_demo ? "Demo account (read-only)." : "Class textbooks, chapters and topic-based tests."}
          />

          <Panel kicker="Curriculum" title="Books">
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "24px" }}>
              <div>
                <p className="muted">Upload the class textbook. It is split into chapters and each chapter is matched to maths topics. Correct the ticks if a match is wrong.</p>
                {!data.class.is_demo && <Upload base={base} data={data} onDone={reload} />}
              </div>
              <div>
                {data.books.length === 0 && <p className="muted">No books yet.</p>}
                {failed && <p className="error" role="alert">{failed}</p>}
                {data.books.map((b) => (
                  <div key={b.id} className="book">
                    <div className="head-row">
                      <h3>{b.title} <span className="muted small">added {b.added}</span></h3>
                      {!data.class.is_demo && <button className="textlink small" onClick={() => removeBook(b)}>Remove book</button>}
                    </div>
                    <ul className="chapters">
                      {b.chapters.map((c) => <Chapter key={c.id} base={base} chapter={c} data={data} onChange={reload} />)}
                    </ul>
                  </div>
                ))}
              </div>
            </div>
          </Panel>

          <Panel kicker="Assessments" title="Tests" id="tests">
            {data.tests.length === 0 ? (
              <p className="muted">No tests yet. Set one below.</p>
            ) : (
              <ul className="rows">
                {data.tests.map((t) => (
                  <li key={t.id}>
                    <div>
                      <b className="skillname"><Link to={`/teacher/class/${code}/test/${t.id}`}>{t.title}</Link></b>
                      <p className="muted">{t.questions} questions · {t.done} of {t.learners} students have taken it · set {t.created}{t.open ? "" : " · closed"}</p>
                    </div>
                    <Link className="btn quiet small" to={`/teacher/class/${code}/test/${t.id}`}>Results</Link>
                  </li>
                ))}
              </ul>
            )}
          </Panel>

          {!data.class.is_demo && (
            <Panel kicker="New test" title="Set a test" id="new-test">
              <p className="muted" style={{ marginBottom: "14px" }}>Choose chapters or topics. Students find the test on their dashboard.</p>
              <NewTest base={base} data={data} onDone={reload} />
            </Panel>
          )}
        </>
      )}
    </main>
  );
}
