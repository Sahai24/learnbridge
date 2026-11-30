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
  const [newEmail, setNewEmail] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [addBusy, setAddBusy] = useState(false);
  const [addErr, setAddErr] = useState(null);
  const [addSuccess, setAddSuccess] = useState(null);

  const [resetLinkData, setResetLinkData] = useState(null);
  const [resetLinkErr, setResetLinkErr] = useState(null);
  const [resetLinkBusy, setResetLinkBusy] = useState(false);
  const [copied, setCopied] = useState(false);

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
        email: newEmail.trim() || undefined,
        password: newPassword,
      });
      const createdName = res.user?.username || newUsername;
      setAddSuccess(`Teacher account "${createdName}" created. Give the teacher their password privately.`);
      setNewUsername("");
      setNewEmail("");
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

  async function handleCreateResetLink(u) {
    setResetLinkErr(null);
    setResetLinkData(null);
    setCopied(false);
    setResetLinkBusy(true);
    try {
      const res = await api.post(`/api/admin/users/${u.id}/reset-link/`);
      setResetLinkData({ username: u.username, link: res.link });
    } catch (e) {
      setResetLinkErr(e.message || "Failed to create reset link");
    } finally {
      setResetLinkBusy(false);
    }
  }

  async function copyLink() {
    if (!resetLinkData?.link) return;
    try {
      await navigator.clipboard.writeText(resetLinkData.link);
      setCopied(true);
      setTimeout(() => setCopied(false), 3000);
    } catch {
      // ignore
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
        <label htmlFor="te">Email <span className="muted">(optional, for password reset)</span></label>
        <input
          id="te"
          type="email"
          value={newEmail}
          onChange={(e) => setNewEmail(e.target.value)}
          autoComplete="email"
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

      {resetLinkData && (
        <div className="reset-link-box notice" role="status" style={{ margin: "1rem 0", padding: "1rem", border: "1px solid var(--border)", borderRadius: "6px" }}>
          <p style={{ margin: "0 0 0.5rem" }}>
            <strong>Password reset link for {resetLinkData.username}:</strong>
          </p>
          <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
            <input
              type="text"
              readOnly
              value={resetLinkData.link}
              style={{ flex: 1, minWidth: 260, padding: "0.4rem 0.6rem", fontFamily: "monospace", fontSize: "0.85rem" }}
              onFocus={(e) => e.target.select()}
            />
            <button type="button" className="btn small" onClick={copyLink}>
              {copied ? "Copied!" : "Copy link"}
            </button>
            <button type="button" className="btn quiet small" onClick={() => setResetLinkData(null)}>
              Dismiss
            </button>
          </div>
          <p className="muted" style={{ margin: "0.5rem 0 0", fontSize: "0.85rem" }}>
            This link is valid for 1 hour. Share it with the teacher privately. It will not be shown again.
          </p>
        </div>
      )}
      {resetLinkErr && <p className="error" role="alert">{resetLinkErr}</p>}

      <div className="scroll">
        <table className="plain">
          <thead>
            <tr>
              <th>Username</th>
              <th>Email</th>
              <th>Role</th>
              <th>Classes</th>
              <th>Learners</th>
              <th>Last login</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {data.users.map((u) => (
              <tr key={u.id}>
                <td><b>{u.username}</b></td>
                <td>{u.email || <span className="muted">—</span>}</td>
                <td>{u.is_admin ? "Administrator" : u.is_demo ? "Demo account" : "Teacher"}</td>
                <td>{u.classes}</td>
                <td>{u.learners}</td>
                <td className="muted">{u.last_login}</td>
                <td>{u.active ? "Active" : "Switched off"}</td>
                <td>
                  <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                    {!u.is_admin && (
                      <button className="btn quiet small" onClick={() => toggle(u)}>
                        {u.active ? "Switch off" : "Switch on"}
                      </button>
                    )}
                    {!u.is_admin && !u.is_demo && u.id !== data.you && u.active && (
                      <button
                        type="button"
                        className="btn quiet small"
                        disabled={resetLinkBusy}
                        onClick={() => handleCreateResetLink(u)}
                        title="Create a one-time 1-hour password reset link"
                      >
                        Create reset link
                      </button>
                    )}
                  </div>
                </td>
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
  const [deletingLearner, setDeletingLearner] = useState(null);
  const [confirmName, setConfirmName] = useState("");
  const [deleteBusy, setDeleteBusy] = useState(false);

  const [pinLearner, setPinLearner] = useState(null);
  const [adminPin, setAdminPin] = useState("");
  const [pinBusy, setPinBusy] = useState(false);
  const [pinMsg, setPinMsg] = useState(null);

  async function executeSetPin(e) {
    if (e) e.preventDefault();
    if (!pinLearner) return;
    setErr(null);
    setPinMsg(null);
    if (adminPin.length < 4 || adminPin.length > 6 || !/^\d+$/.test(adminPin)) {
      setErr("PIN must be 4 to 6 digits.");
      return;
    }
    setPinBusy(true);
    try {
      await api.post(`/api/admin/learners/${pinLearner.id}/pin/`, { pin: adminPin });
      setPinMsg(`PIN updated for ${pinLearner.name} and lockout cleared.`);
      setPinLearner(null);
      setAdminPin("");
      reload();
    } catch (e) {
      setErr(e.message);
    } finally {
      setPinBusy(false);
    }
  }

  async function executeDelete(e) {
    if (e) e.preventDefault();
    if (!deletingLearner) return;
    setErr(null);
    if (confirmName.trim().toLowerCase() !== deletingLearner.name.trim().toLowerCase()) {
      setErr(`Name did not match. Type "${deletingLearner.name}" exactly to delete.`);
      return;
    }
    setDeleteBusy(true);
    try {
      await api.post(`/api/admin/learners/${deletingLearner.id}/delete/`, { confirm_name: confirmName });
      setDeletingLearner(null);
      setConfirmName("");
      reload();
    } catch (e) {
      setErr(e.message);
    } finally {
      setDeleteBusy(false);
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

        {deletingLearner && (
          <div className="band tight" role="region" aria-label="Confirm learner deletion" style={{ marginBottom: "1.5rem", borderColor: "var(--red-5, #e53e3e)" }}>
            <p style={{ fontWeight: 650, color: "var(--red-8, #9b2c2c)", margin: "0 0 0.5rem" }}>
              Permanently delete learner &ldquo;{deletingLearner.name}&rdquo; and all their answers?
            </p>
            <p className="small muted" style={{ margin: "0 0 0.75rem" }}>
              This action cannot be undone. To confirm, type <strong>{deletingLearner.name}</strong> below:
            </p>
            <form onSubmit={executeDelete} style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center" }}>
              <label htmlFor="admin-confirm-del-name" className="sr-only">Confirm student name to delete</label>
              <input
                id="admin-confirm-del-name"
                type="text"
                value={confirmName}
                onChange={(e) => setConfirmName(e.target.value)}
                placeholder={`Type "${deletingLearner.name}"`}
                style={{ maxWidth: "260px" }}
                autoFocus
                required
              />
              <button
                className="btn"
                style={{ background: "var(--red-7, #c53030)", color: "#fff", borderColor: "var(--red-7, #c53030)" }}
                disabled={deleteBusy || confirmName.trim().toLowerCase() !== deletingLearner.name.trim().toLowerCase()}
              >
                {deleteBusy ? "Deleting..." : "Delete permanently"}
              </button>
              <button
                className="btn outline"
                type="button"
                onClick={() => { setDeletingLearner(null); setConfirmName(""); setErr(null); }}
              >
                Cancel
              </button>
            </form>
          </div>
        )}

        {pinLearner && (
          <div className="band tight" role="region" aria-label="Set student PIN" style={{ marginBottom: "1.5rem" }}>
            <p style={{ fontWeight: 650, margin: "0 0 0.5rem" }}>
              Set new PIN for learner &ldquo;{pinLearner.name}&rdquo;
            </p>
            <p className="small muted" style={{ margin: "0 0 0.75rem" }}>
              Enter a 4 to 6 digit PIN. Saving will set the PIN and clear any rate limit locks.
            </p>
            <form onSubmit={executeSetPin} style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center" }}>
              <label htmlFor="admin-set-pin" className="sr-only">New 4–6 digit PIN</label>
              <input
                id="admin-set-pin"
                type="password"
                inputMode="numeric"
                maxLength={6}
                value={adminPin}
                onChange={(e) => setAdminPin(e.target.value.replace(/\D/g, ""))}
                placeholder="New 4–6 digit PIN"
                style={{ maxWidth: "200px" }}
                autoFocus
                required
              />
              <button className="btn" disabled={pinBusy || adminPin.length < 4}>
                {pinBusy ? "Saving..." : "Save PIN"}
              </button>
              <button
                className="btn outline"
                type="button"
                onClick={() => { setPinLearner(null); setAdminPin(""); setErr(null); }}
              >
                Cancel
              </button>
            </form>
          </div>
        )}

        {pinMsg && <p className="success" role="status">{pinMsg}</p>}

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
                    <td>
                      <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                        <button
                          className="btn quiet small"
                          type="button"
                          onClick={() => { setPinLearner(l); setAdminPin(""); setErr(null); setPinMsg(null); }}
                        >
                          Reset PIN
                        </button>
                        <a className="btn quiet small" href={`/api/admin/learners/${l.id}/export/`} download>
                          Export JSON
                        </a>
                        <button
                          className="btn quiet small"
                          style={{ color: "var(--red-7, #c53030)" }}
                          type="button"
                          onClick={() => { setDeletingLearner(l); setConfirmName(""); setErr(null); }}
                        >
                          Delete
                        </button>
                      </div>
                    </td>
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
