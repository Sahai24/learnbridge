import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, Loading, useFetch } from "../components/bits.jsx";
import { DayBars, HBars, Kpis, LabelStack } from "../components/charts.jsx";

const TABS = [
  ["overview", "Overview"],
  ["teachers", "Teachers"],
  ["items", "Item bank"],
  ["learners", "Learners and data"],
  ["feedback", "Feedback"],
];

function Overview() {
  const { data, error, loading, reload } = useFetch("/api/admin/overview/", { every: 30000 });
  if (loading) return <Loading />;
  if (error) return <ErrorNote error={error} onRetry={reload} />;
  const t = data.totals;
  return (
    <>
      <section className="band tight">
        <Kpis items={[
          { value: t.teachers, label: t.teachers === 1 ? "teacher" : "teachers" },
          { value: t.classes, label: t.classes === 1 ? "class" : "classes" },
          { value: t.learners, label: t.learners === 1 ? "learner" : "learners", note: t.no_class ? `${t.no_class} without a class` : undefined },
          { value: t.answers, label: "answers" },
          { value: t.active_week, label: "active this week" },
        ]} />
      </section>
      <section className="band two">
        <div><h2>Activity</h2><p className="muted">Answers per day over the last three weeks, from every class.</p></div>
        <DayBars data={data.daily} />
      </section>
      <section className="band two">
        <div><h2>How learners are doing</h2><p className="muted">Gap labels across every learner and skill on the platform.</p></div>
        <div className="skillbars"><LabelStack name="All skills" parts={data.labels} /></div>
      </section>
      <section className="band two">
        <div><h2>Accuracy</h2><p className="muted">Share of answers right. A language far below the others can mean unclear wording.</p></div>
        <div>
          <h3>By language</h3>
          <HBars rows={data.languages.map((l) => ({ name: l.name, value: l.accuracy, note: `${l.answers} answers` }))} />
          <h3>By subject</h3>
          <HBars rows={data.subjects.map((s) => ({ name: s.name, value: s.accuracy, note: `${s.answers} answers` }))} />
        </div>
      </section>
      <section className="band two">
        <div><h2>Learners by class</h2><p className="muted">How many learners are studying at each school class, and how much they have answered.</p></div>
        <HBars unit="" max={Math.max(1, ...data.grades.map((g) => g.learners))}
               rows={data.grades.filter((g) => g.learners || g.answers).map((g) => ({ name: g.name, value: g.learners, note: `${g.answers} answers` }))} />
      </section>
      <section className="band two">
        <div><h2>Server</h2></div>
        <dl className="facts">
          <div><dt>Database</dt><dd>{data.settings.database}</dd></div>
          <div><dt>Dev login</dt><dd>{data.settings.dev_login ? "On" : "Off"}</dd></div>
          <div><dt>Teacher sign-up</dt><dd>{data.settings.teacher_signup ? "On, needs the teacher code" : "Off"}</dd></div>
          <div><dt>Debug mode</dt><dd>{data.settings.debug ? "On: turn this off before sharing" : "Off"}</dd></div>
          <div><dt>Teacher feedback</dt><dd>{data.feedback.n ? `${data.feedback.n} replies, average ${data.feedback.rating} of 5, ${data.feedback.would_change} would change a decision` : "None yet"}</dd></div>
        </dl>
      </section>
    </>
  );
}

function Teachers() {
  const { data, error, loading, reload } = useFetch("/api/admin/users/");
  const [err, setErr] = useState(null);
  const [newUsername, setNewUsername] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [addBusy, setAddBusy] = useState(false);
  const [addErr, setAddErr] = useState(null);
  const [addSuccess, setAddSuccess] = useState(null);

  async function handleAddTeacher(e) {
    e.preventDefault();
    setAddErr(null);
    setAddSuccess(null);
    if (newPassword !== confirmPassword) {
      setAddErr("Passwords do not match.");
      return;
    }
    setAddBusy(true);
    try {
      const res = await api.post("/api/admin/users/", {
        username: newUsername,
        password: newPassword,
      });
      const createdName = res.user?.username || newUsername;
      setAddSuccess(`Teacher account "${createdName}" created. Give the teacher their password privately.`);
      setNewUsername("");
      setNewPassword("");
      setConfirmPassword("");
      reload();
    } catch (e) {
      setAddErr(e.message);
    } finally {
      setAddBusy(false);
    }
  }

  async function toggle(u) {
    setErr(null);
    try {
      await api.post(`/api/admin/users/${u.id}/`, { active: !u.active });
      reload();
    } catch (e) {
      setErr(e.message);
    }
  }

  if (loading) return <Loading />;
  if (error) return <ErrorNote error={error} onRetry={reload} />;

  return (
    <section className="band">
      <h2>Add a teacher</h2>
      <p className="muted">Create an account for a teacher who needs access to LearnBridge.</p>
      {addSuccess && <p className="notice" role="status">{addSuccess}</p>}
      {addErr && <p className="error" role="alert">{addErr}</p>}
      <form onSubmit={handleAddTeacher} className="form" style={{ maxWidth: 420, marginBottom: "2rem" }}>
        <label htmlFor="tu">Username</label>
        <input
          id="tu"
          value={newUsername}
          onChange={(e) => setNewUsername(e.target.value)}
          autoComplete="username"
          required
        />
        <label htmlFor="tp">Password <span className="muted">(at least 8 characters)</span></label>
        <input
          id="tp"
          type="password"
          value={newPassword}
          onChange={(e) => setNewPassword(e.target.value)}
          autoComplete="new-password"
          required
        />
        <label htmlFor="tcp">Confirm password</label>
        <input
          id="tcp"
          type="password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          autoComplete="new-password"
          required
        />
        <button className="btn" disabled={addBusy}>
          {addBusy ? "Adding..." : "Add teacher"}
        </button>
      </form>

      <h2>Accounts</h2>
      <p className="muted">Switch a teacher off to block their login. Their classes and learners stay.</p>
      {err && <p className="error" role="alert">{err}</p>}
      <div className="scroll">
        <table className="plain">
          <thead><tr><th>Username</th><th>Role</th><th>Classes</th><th>Learners</th><th>Last login</th><th>Status</th><th /></tr></thead>
          <tbody>
            {data.users.map((u) => (
              <tr key={u.id}>
                <td><b>{u.username}</b></td>
                <td>{u.is_admin ? "Administrator" : u.is_demo ? "Demo account" : "Teacher"}</td>
                <td>{u.classes}</td>
                <td>{u.learners}</td>
                <td className="muted">{u.last_login}</td>
                <td>{u.active ? "Active" : "Switched off"}</td>
                <td>{!u.is_admin && <button className="btn quiet small" onClick={() => toggle(u)}>{u.active ? "Switch off" : "Switch on"}</button>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function Items() {
  const { data, error, loading, reload } = useFetch("/api/admin/items/");
  const [only, setOnly] = useState(false);
  const [subject, setSubject] = useState("all");
  const [cap, setCap] = useState(100);
  if (loading) return <Loading />;
  if (error) return <ErrorNote error={error} onRetry={reload} />;
  const rows = [...data.items].sort((a, b) => (b.flag ? 1 : 0) - (a.flag ? 1 : 0) || a.key.localeCompare(b.key));
  const inSubject = subject === "all" ? rows : rows.filter((r) => r.subject === subject);
  const filtered = only ? inSubject.filter((r) => r.flag) : inSubject;
  const shown = filtered.slice(0, cap);
  const flagged = rows.filter((r) => r.flag).length;
  const cell = (l) => (l.n ? `${l.acc}% (${l.n})` : "none");
  return (
    <section className="band">
      <h2>Item bank</h2>
      <p className="muted">
        Accuracy per item and language, with the number of answers in brackets. An item is flagged when Hindi or Kannada is at least
        20 points below English with 8 or more answers each, which usually means the wording needs a native speaker's look.
      </p>
      <div className="filters">
        <label htmlFor="isub">Subject</label>
        <select id="isub" value={subject} onChange={(e) => { setSubject(e.target.value); setCap(100); }}>
          <option value="all">All subjects ({rows.length} questions)</option>
          {data.subjects.map((s) => <option key={s.key} value={s.key}>{s.names.en}</option>)}
        </select>
        <label className="check"><input type="checkbox" checked={only} onChange={(e) => setOnly(e.target.checked)} /> Show only flagged items ({flagged})</label>
      </div>
      <div className="scroll">
        <table className="plain">
          <thead><tr><th>Item</th><th>Question</th><th>All</th><th>English</th><th>Hindi</th><th>Kannada</th></tr></thead>
          <tbody>
            {shown.map((r) => (
              <tr key={r.key}>
                <td><b>{r.key}</b><br /><span className="muted small">{r.subject_name}: {r.topic}, class {r.grades}</span></td>
                <td className="qcell">{r.text}{r.flag && <><br /><span className="error small">{r.flag}</span></>}</td>
                <td>{r.answers ? `${r.accuracy}% (${r.answers})` : "none"}</td>
                <td>{cell(r.langs.en)}</td><td>{cell(r.langs.hi)}</td><td>{cell(r.langs.kn)}</td>
              </tr>
            ))}
            {shown.length === 0 && <tr><td colSpan="6" className="muted">Nothing to show.</td></tr>}
          </tbody>
        </table>
      </div>
      {filtered.length > cap && (
        <p className="muted">Showing {cap} of {filtered.length}. <button className="textlink" onClick={() => setCap(cap + 200)}>Show 200 more</button></p>
      )}
    </section>
  );
}

function Learners() {
  const { data, error, loading, reload } = useFetch("/api/admin/learners/");
  const [err, setErr] = useState(null);
  async function remove(l) {
    if (!window.confirm(`Delete ${l.name} and all their answers? This cannot be undone.`)) return;
    setErr(null);
    try {
      await api.post(`/api/admin/learners/${l.id}/delete/`);
      reload();
    } catch (e) {
      setErr(e.message);
    }
  }
  return (
    <>
      <section className="band">
        <h2>Export for analysis</h2>
        <p className="muted">Every answer as a spreadsheet file. Learners appear as numbers only, never by name.</p>
        <a className="btn" href="/api/admin/export/" download>Download answers (CSV)</a>
      </section>
      <section className="band">
        <h2>Learners</h2>
        <p className="muted">
          {data ? `Newest ${data.learners.length} of ${data.total}. ` : ""}
          Learners without a class can't be seen by any teacher. Delete a learner to remove a child's data on request.
        </p>
        {loading && <Loading />}
        {error && <ErrorNote error={error} onRetry={reload} />}
        {err && <p className="error" role="alert">{err}</p>}
        {data && (
          <div className="scroll">
            <table className="plain">
              <thead><tr><th>Name</th><th>Joined class</th><th>School class</th><th>Answers</th><th>Last answer</th><th /></tr></thead>
              <tbody>
                {data.learners.map((l) => (
                  <tr key={l.id}>
                    <td><b>{l.name}</b></td>
                    <td>{l.class ? `${l.class} (${l.code})` : <span className="gap gap-unknown">No class</span>}</td>
                    <td>Class {l.grade}</td>
                    <td>{l.answers}</td><td className="muted">{l.last}</td>
                    <td><button className="btn quiet small" onClick={() => remove(l)}>Delete</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}

function Feedback() {
  const { data, error, loading, reload } = useFetch("/api/admin/feedback/");
  if (loading) return <Loading />;
  if (error) return <ErrorNote error={error} onRetry={reload} />;
  return (
    <section className="band">
      <h2>Teacher feedback</h2>
      {data.feedback.length === 0 ? <p className="muted">No feedback yet.</p> : (
        <ul className="rows">
          {data.feedback.map((f, i) => (
            <li key={i}>
              <div>
                <b>{f.rating} out of 5</b> <span className="muted small">· {f.would_change ? "would change a decision" : "would not change a decision"} · {f.when}</span>
                {f.comment && <p>{f.comment}</p>}
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export default function AdminDashboard() {
  const [searchParams, setSearchParams] = useSearchParams();
  const rawTab = searchParams.get("tab");
  const tab = TABS.some(([k]) => k === rawTab) ? rawTab : "overview";

  const setTab = (k) => {
    setSearchParams(k === "overview" ? {} : { tab: k });
  };

  useEffect(() => {
    document.title = "Administration · LearnBridge";
  }, []);

  return (
    <main id="main" className="page">
      <h1>Site administration</h1>
      <div className="tabs" role="tablist" aria-label="Sections">
        {TABS.map(([k, name]) => (
          <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>{name}</button>
        ))}
      </div>
      {tab === "overview" && <Overview />}
      {tab === "teachers" && <Teachers />}
      {tab === "items" && <Items />}
      {tab === "learners" && <Learners />}
      {tab === "feedback" && <Feedback />}
    </main>
  );
}
