import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useSession } from "../App.jsx";

function useSubmit(url, fields) {
  const { refresh } = useSession();
  const navigate = useNavigate();
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.post(url, fields);
      const s = await refresh();
      navigate(s && s.user && s.user.is_admin ? "/manage" : "/teacher");
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }
  return { submit, error, busy };
}

export function TeacherLogin() {
  const { session } = useSession();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const { submit, error, busy } = useSubmit("/api/auth/login/", { username, password });

  useEffect(() => {
    document.title = "Teacher log in · LearnBridge";
  }, []);

  return (
    <main id="main" className="page narrow">
      <h1>Teacher log in</h1>
      <form onSubmit={submit} className="form">
        <label htmlFor="u">Username</label>
        <input id="u" value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required />
        <label htmlFor="p">Password</label>
        <input id="p" type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
        {error && <p className="error" role="alert">{error}</p>}
        <button className="btn" disabled={busy}>Log in</button>
      </form>
      {session.teacher_signup && <p className="muted">New here? <Link to="/teacher/register">Create a teacher account</Link></p>}
    </main>
  );
}

export function TeacherRegister() {
  const { session } = useSession();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const { submit, error, busy } = useSubmit("/api/auth/register/", { username, password, code });

  useEffect(() => {
    document.title = "Teacher sign up · LearnBridge";
  }, []);

  if (!session.teacher_signup)
    return (
      <main id="main" className="page narrow">
        <h1>Teacher accounts</h1>
        <p>Sign-up is switched off on this server. Ask the person who runs it for an account.</p>
      </main>
    );
  return (
    <main id="main" className="page narrow">
      <h1>Create a teacher account</h1>
      <form onSubmit={submit} className="form">
        <label htmlFor="u">Username</label>
        <input id="u" value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required />
        <label htmlFor="p">Password <span className="muted">(at least 8 characters)</span></label>
        <input id="p" type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" required />
        <label htmlFor="c">Teacher code</label>
        <input id="c" value={code} onChange={(e) => setCode(e.target.value)} autoComplete="off" required />
        <p className="muted small">The teacher code comes from whoever set up this server.</p>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="btn" disabled={busy}>Create account</button>
      </form>
    </main>
  );
}
