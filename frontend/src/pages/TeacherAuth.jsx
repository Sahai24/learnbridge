import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useSession } from "../App.jsx";
import { AuthLayout, PasswordField, PasswordRules } from "../components/AuthLayout.jsx";

export function TeacherLogin() {
  const { refresh } = useSession();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(false);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    document.title = "Teacher sign in · LearnBridge";
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.post("/api/auth/login/", {
        username,
        password,
        remember_me: rememberMe,
      });
      const s = await refresh();
      navigate(s && s.user && s.user.is_admin ? "/manage" : "/teacher");
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <AuthLayout
      title="Teacher sign in"
      subtitle="Sign in to manage classes, review student progress, and assign tests."
      error={error}
      footer={
        <p className="muted">
          New teacher? <Link to="/teacher/register">Create an account</Link>
        </p>
      }
    >
      <form onSubmit={handleSubmit} className="form auth-form">
        <div className="form-field-group">
          <div className="field-label-row">
            <label htmlFor="login-u">Username</label>
          </div>
          <input
            id="login-u"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            autoFocus
            required
            disabled={busy}
          />
        </div>

        <PasswordField
          id="login-p"
          label="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="current-password"
          required
          disabled={busy}
        />

        <div className="auth-row-options">
          <label className="check" htmlFor="remember-me">
            <input
              id="remember-me"
              type="checkbox"
              checked={rememberMe}
              onChange={(e) => setRememberMe(e.target.checked)}
              disabled={busy}
            />
            <span>Keep me signed in on this device</span>
          </label>
          <Link to="/teacher/forgot" className="small auth-forgot-link">
            Forgot password?
          </Link>
        </div>

        <button className="btn" disabled={busy}>
          {busy ? "Signing in..." : "Sign in"}
        </button>
      </form>
    </AuthLayout>
  );
}

export function TeacherRegister() {
  const { session, refresh } = useSession();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [code, setCode] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    document.title = "Teacher register · LearnBridge";
  }, []);

  if (!session.teacher_signup) {
    return (
      <AuthLayout
        title="Teacher accounts"
        subtitle="Sign-up is currently switched off on this server."
        footer={
          <p className="muted">
            Already have an account? <Link to="/teacher/login">Sign in</Link>
          </p>
        }
      >
        <div className="auth-instructions">
          <p>There are two ways to get an account:</p>
          <ul>
            <li>Ask your administrator to add you (Administration → Teachers).</li>
            <li>The person running the server sets <code>TEACHER_CODE</code> and restarts.</li>
          </ul>
        </div>
      </AuthLayout>
    );
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setBusy(true);
    try {
      await api.post("/api/auth/register/", {
        username,
        email,
        password,
        code,
      });
      const s = await refresh();
      navigate(s && s.user && s.user.is_admin ? "/manage" : "/teacher");
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <AuthLayout
      title="Create a teacher account"
      subtitle="Enter your details and the server teacher code to set up your account."
      error={error}
      footer={
        <p className="muted">
          Already have an account? <Link to="/teacher/login">Sign in</Link>
        </p>
      }
    >
      <form onSubmit={handleSubmit} className="form auth-form">
        <div className="form-field-group">
          <div className="field-label-row">
            <label htmlFor="reg-u">Username</label>
          </div>
          <input
            id="reg-u"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            autoFocus
            required
            disabled={busy}
          />
        </div>

        <div className="form-field-group">
          <div className="field-label-row">
            <label htmlFor="reg-email">
              Email address <span className="muted small">(for password recovery)</span>
            </label>
          </div>
          <input
            id="reg-email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            required
            disabled={busy}
          />
        </div>

        <PasswordField
          id="reg-p"
          label="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="new-password"
          required
          disabled={busy}
        />

        <PasswordRules password={password} username={username} email={email} />

        <PasswordField
          id="reg-cp"
          label="Confirm password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          autoComplete="new-password"
          required
          disabled={busy}
        />

        <div className="form-field-group">
          <div className="field-label-row">
            <label htmlFor="reg-code">
              Teacher code <span className="muted small">(from server administrator)</span>
            </label>
          </div>
          <input
            id="reg-code"
            value={code}
            onChange={(e) => setCode(e.target.value)}
            autoComplete="off"
            required
            disabled={busy}
          />
        </div>

        <button className="btn" disabled={busy}>
          {busy ? "Creating account..." : "Create account"}
        </button>
      </form>
    </AuthLayout>
  );
}

export function TeacherForgot() {
  const [loginVal, setLoginVal] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [sentNotice, setSentNotice] = useState(null);

  useEffect(() => {
    document.title = "Forgot password · LearnBridge";
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setSentNotice(null);
    try {
      const res = await api.post("/api/auth/forgot/", { login: loginVal });
      if (res.email_configured) {
        setSentNotice(
          "If an active account exists with that username or email, a password reset link has been sent to its registered email address. The link expires in 1 hour."
        );
      } else {
        setSentNotice(
          "If your account exists, a reset was prepared. However, email delivery is not configured on this server. Please contact your system administrator to generate a reset link."
        );
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthLayout
      title="Reset your password"
      subtitle="Enter your username or email address and we'll help you get back in."
      error={error}
      notice={sentNotice}
      footer={
        <p className="muted">
          Remember your password? <Link to="/teacher/login">Sign in</Link>
        </p>
      }
    >
      {!sentNotice && (
        <form onSubmit={handleSubmit} className="form auth-form">
          <div className="form-field-group">
            <div className="field-label-row">
              <label htmlFor="forgot-login">Username or email</label>
            </div>
            <input
              id="forgot-login"
              value={loginVal}
              onChange={(e) => setLoginVal(e.target.value)}
              autoComplete="username"
              autoFocus
              required
              disabled={busy}
            />
          </div>

          <button className="btn" disabled={busy}>
            {busy ? "Sending..." : "Send reset link"}
          </button>
        </form>
      )}
    </AuthLayout>
  );
}

export function TeacherReset() {
  const navigate = useNavigate();
  const [tokenParams, setTokenParams] = useState(() => {
    // Read #uid.token from URL fragment safely on initial mount
    const hash = window.location.hash.replace(/^#/, "");
    if (hash && hash.includes(".")) {
      const dotIdx = hash.indexOf(".");
      const uid = hash.slice(0, dotIdx);
      const token = hash.slice(dotIdx + 1);
      if (uid && token) {
        return { uid, token };
      }
    }
    return null;
  });
  const [parseError, setParseError] = useState(() => {
    const hash = window.location.hash.replace(/^#/, "");
    if (hash && hash.includes(".")) {
      const dotIdx = hash.indexOf(".");
      if (hash.slice(0, dotIdx) && hash.slice(dotIdx + 1)) {
        return null;
      }
    }
    return "No valid reset token was found in the link. Please request a new link.";
  });
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [success, setSuccess] = useState(false);

  useEffect(() => {
    document.title = "Set new password · LearnBridge";
    // Strip hash from address bar once tokenParams is captured
    if (tokenParams && window.location.hash) {
      window.history.replaceState(null, "", window.location.pathname);
    }
  }, [tokenParams]);

  async function handleSubmit(e) {
    e.preventDefault();
    if (!tokenParams) return;
    setError(null);
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setBusy(true);
    try {
      await api.post("/api/auth/reset/", {
        uid: tokenParams.uid,
        token: tokenParams.token,
        password,
      });
      setSuccess(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (parseError) {
    return (
      <AuthLayout
        title="Invalid reset link"
        error={parseError}
        footer={
          <p className="muted">
            <Link to="/teacher/forgot">Request a new reset link</Link> ·{" "}
            <Link to="/teacher/login">Sign in</Link>
          </p>
        }
      />
    );
  }

  if (success) {
    return (
      <AuthLayout
        title="Password updated"
        notice="Your password has been reset successfully. All other sessions have been signed out."
        footer={
          <button className="btn" onClick={() => navigate("/teacher/login")}>
            Sign in with new password
          </button>
        }
      />
    );
  }

  return (
    <AuthLayout
      title="Set a new password"
      subtitle="Choose a strong, memorable password for your account."
      error={error}
      footer={
        <p className="muted">
          Back to <Link to="/teacher/login">Sign in</Link>
        </p>
      }
    >
      <form onSubmit={handleSubmit} className="form auth-form">
        <PasswordField
          id="reset-p"
          label="New password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="new-password"
          autoFocus
          required
          disabled={busy}
        />

        <PasswordRules password={password} />

        <PasswordField
          id="reset-cp"
          label="Confirm new password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          autoComplete="new-password"
          required
          disabled={busy}
        />

        <button className="btn" disabled={busy}>
          {busy ? "Updating password..." : "Set new password"}
        </button>
      </form>
    </AuthLayout>
  );
}
