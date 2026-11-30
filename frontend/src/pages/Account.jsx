import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { useSession } from "../App.jsx";
import { Loading } from "../components/bits.jsx";
import { AuthLayout, PasswordField, PasswordRules } from "../components/AuthLayout.jsx";

export function AccountPage() {
  const { session } = useSession();
  const [loading, setLoading] = useState(true);
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [readOnly, setReadOnly] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    document.title = "Account settings · LearnBridge";
    api
      .get("/api/auth/account/")
      .then((res) => {
        setUsername(res.username);
        setEmail(res.email || "");
        setReadOnly(Boolean(res.read_only || res.is_demo));
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setNotice(null);

    if (newPassword && newPassword !== confirmPassword) {
      setError("New passwords do not match.");
      return;
    }

    setBusy(true);
    try {
      const res = await api.post("/api/auth/account/", {
        current_password: currentPassword,
        email,
        password: newPassword || undefined,
      });
      setEmail(res.email || "");
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setNotice("Account settings updated successfully. All other active sessions have been signed out.");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (loading) {
    return (
      <main id="main" className="page narrow">
        <Loading label="Loading account settings" />
      </main>
    );
  }

  return (
    <AuthLayout
      title="Account settings"
      subtitle={readOnly ? `Signed in as ${username}. This account is read-only.` : `Signed in as ${username}. Change your recovery email or password below.`}
      error={error}
      notice={notice}
      footer={
        <p className="muted">
          Back to <Link to="/teacher">Teacher dashboard</Link>
        </p>
      }
    >
      {readOnly ? (
        <div className="form auth-form">
          <div className="notice auth-banner" role="status">
            This demo or development account is read-only and cannot be modified.
          </div>
          <div className="form-field-group">
            <div className="field-label-row">
              <label htmlFor="acc-u">Username</label>
            </div>
            <input id="acc-u" value={username} disabled readOnly className="input-disabled" />
          </div>

          <div className="form-field-group">
            <div className="field-label-row">
              <label htmlFor="acc-email">Recovery email</label>
            </div>
            <input id="acc-email" value={email || "—"} disabled readOnly className="input-disabled" />
          </div>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="form auth-form">
          <div className="form-field-group">
            <div className="field-label-row">
              <label htmlFor="acc-u">Username</label>
            </div>
            <input id="acc-u" value={username} disabled readOnly className="input-disabled" />
          </div>

          <div className="form-field-group">
            <div className="field-label-row">
              <label htmlFor="acc-email">
                Recovery email <span className="muted small">(used for password resets)</span>
              </label>
            </div>
            <input
              id="acc-email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              disabled={busy}
            />
          </div>

          <hr style={{ margin: "1.5rem 0", borderColor: "var(--border, #e0dacf)" }} />

          <p className="muted small" style={{ marginBottom: "1rem" }}>
            To change your email or password, please verify your current password:
          </p>

          <PasswordField
            id="acc-curr-p"
            label="Current password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            autoComplete="current-password"
            required
            disabled={busy}
          />

          <PasswordField
            id="acc-new-p"
            label="New password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            autoComplete="new-password"
            disabled={busy}
            hint="(optional)"
          />

          {newPassword && (
            <>
              <PasswordRules password={newPassword} username={username} email={email} />

              <PasswordField
                id="acc-conf-p"
                label="Confirm new password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                autoComplete="new-password"
                required={Boolean(newPassword)}
                disabled={busy}
              />
            </>
          )}

          <button className="btn" disabled={busy}>
            {busy ? "Saving changes..." : "Save changes"}
          </button>
        </form>
      )}
    </AuthLayout>
  );
}
