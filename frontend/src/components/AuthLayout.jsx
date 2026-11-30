import { useState } from "react";

export function AuthLayout({
  title,
  subtitle,
  error,
  notice,
  children,
  footer,
}) {
  return (
    <main id="main" className="page narrow auth-page">
      <div className="auth-card">
        <header className="auth-header">
          <h1>{title}</h1>
          {subtitle && <p className="muted auth-subtitle">{subtitle}</p>}
        </header>

        {notice && (
          <div className="notice auth-banner" role="status" aria-live="polite">
            {notice}
          </div>
        )}

        {error && (
          <div className="error auth-banner" role="alert" aria-live="assertive">
            {error}
          </div>
        )}

        {children}

        {footer && <div className="auth-footer">{footer}</div>}
      </div>
    </main>
  );
}

export function PasswordField({
  id,
  label,
  value,
  onChange,
  autoComplete = "current-password",
  required = false,
  autoFocus = false,
  placeholder = "",
  disabled = false,
  hint = null,
}) {
  const [show, setShow] = useState(false);
  const [capsLock, setCapsLock] = useState(false);

  function handleKey(e) {
    if (e.getModifierState) {
      setCapsLock(e.getModifierState("CapsLock"));
    }
  }

  return (
    <div className="form-field-group">
      <div className="field-label-row">
        <label htmlFor={id}>
          {label} {hint && <span className="muted small">{hint}</span>}
        </label>
        {capsLock && (
          <span className="caps-lock-hint" role="status" aria-live="polite">
            ⚠️ Caps Lock is on
          </span>
        )}
      </div>

      <div className="password-input-wrapper">
        <input
          id={id}
          type={show ? "text" : "password"}
          value={value}
          onChange={onChange}
          onKeyDown={handleKey}
          onKeyUp={handleKey}
          autoComplete={autoComplete}
          required={required}
          autoFocus={autoFocus}
          placeholder={placeholder}
          disabled={disabled}
          className="password-input"
        />
        <button
          type="button"
          className="btn-pw-toggle"
          onClick={() => setShow((s) => !s)}
          aria-label={show ? "Hide password" : "Show password"}
          aria-pressed={show}
          tabIndex={0}
        >
          {show ? "Hide" : "Show"}
        </button>
      </div>
    </div>
  );
}

export function PasswordRules({ password, username = "", email = "" }) {
  if (!password) return null;

  const isLongEnough = password.length >= 8;
  const isNotNumeric = !/^\d+$/.test(password);

  const cleanUser = (username || "").toLowerCase().trim();
  const cleanEmailName = (email || "").split("@")[0].toLowerCase().trim();
  const isSimilar =
    (cleanUser.length >= 3 && password.toLowerCase().includes(cleanUser)) ||
    (cleanEmailName.length >= 3 && password.toLowerCase().includes(cleanEmailName));

  return (
    <div className="password-rules-box" aria-label="Password requirements">
      <span className="rules-heading small muted">Password rules:</span>
      <ul className="rules-list small">
        <li className={isLongEnough ? "rule-met" : "rule-unmet"}>
          {isLongEnough ? "✓" : "•"} At least 8 characters
        </li>
        <li className={isNotNumeric ? "rule-met" : "rule-unmet"}>
          {isNotNumeric ? "✓" : "•"} Cannot be entirely numeric
        </li>
        <li className={!isSimilar ? "rule-met" : "rule-unmet"}>
          {!isSimilar ? "✓" : "•"} Cannot be similar to your username or email
        </li>
      </ul>
      <p className="small muted" style={{ margin: "6px 0 0", fontSize: "0.82rem" }}>
        The server will also verify that your password is not commonly used.
      </p>
    </div>
  );
}
