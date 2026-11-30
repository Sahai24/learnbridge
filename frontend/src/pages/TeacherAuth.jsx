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
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const { submit, error, busy } = useSubmit("/api/auth/login/", { username, password });

  useEffect(() => {
    document.title = "Teacher sign in · LearnBridge";
  }, []);

  return (
    <main id="main" className="page narrow">
      <h1>Teacher sign in</h1>
      <form onSubmit={submit} className="form">
        <label htmlFor="u">Username</label>
        <input id="u" value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required />
        <label htmlFor="p">Password</label>
        <input id="p" type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
        {error && <p className="error" role="alert">{error}</p>}
        <button className="btn" disabled={busy}>Sign in</button>
      </form>
      <p className="muted">New teacher? <Link to="/teacher/register">Create an account</Link></p>
    </main>
  );
}

export function TeacherRegister() {
  const { session } = useSession();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [code, setCode] = useState("");
  const [localError, setLocalError] = useState(null);
  const { submit: doSubmit, error: apiError, busy } = useSubmit("/api/auth/register/", { username, password, code });

  useEffect(() => {
    document.title = "Teacher register · LearnBridge";
  }, []);

  function handleSubmit(e) {
    e.preventDefault();
    setLocalError(null);
    if (password !== confirmPassword) {
      setLocalError("Passwords do not match.");
      return;
    }
    doSubmit(e);
  }

  const error = localError || apiError;

  if (!session.teacher_signup)
    return (
      <main id="main" className="page narrow">
        <h1>Teacher accounts</h1>
        <p>Sign-up is currently switched off on this server.</p>
        <p>There are two ways to get an account:</p>
        <ul>
          <li>Ask the administrator to add you (Administration, Teachers).</li>
          <li>The person running the server sets <code>TEACHER_CODE</code> and restarts.</li>
        </ul>
        <p className="muted"><Link to="/teacher/login">Sign in</Link></p>
      </main>
    );

  return (
    <main id="main" className="page narrow">
      <h1>Create a teacher account</h1>
      <form onSubmit={handleSubmit} className="form">
        <label htmlFor="u">Username</label>
        <input id="u" value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required />
        <label htmlFor="p">Password <span className="muted">(at least 8 characters)</span></label>
        <input id="p" type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" required />
        <label htmlFor="cp">Confirm password</label>
        <input id="cp" type="password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} autoComplete="new-password" required />
        <label htmlFor="c">Teacher code</label>
        <input id="c" value={code} onChange={(e) => setCode(e.target.value)} autoComplete="off" required />
        <p className="muted small">The teacher code comes from whoever set up this server.</p>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="btn" disabled={busy}>Create account</button>
      </form>
      <p className="muted">Already have an account? <Link to="/teacher/login">Sign in</Link></p>
    </main>
  );
}
