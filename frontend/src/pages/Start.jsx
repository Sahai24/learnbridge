import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useSession } from "../App.jsx";
import { GradeSelect } from "../components/bits.jsx";

export default function Start() {
  const { session, refresh } = useSession();
  const navigate = useNavigate();

  // Mode: "new" or "resume"
  const [mode, setMode] = useState("new");

  // New student form state
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [grade, setGrade] = useState(4);
  const [pin, setPin] = useState("");
  const [pinConfirm, setPinConfirm] = useState("");

  // Resume form state
  const [resumeCode, setResumeCode] = useState("");
  const [resumeName, setResumeName] = useState("");
  const [resumePin, setResumePin] = useState("");

  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    document.title = mode === "resume" ? "Resume learning · LearnBridge" : "Start learning · LearnBridge";
  }, [mode]);

  async function beginNew(e) {
    e.preventDefault();
    setError(null);
    if (code.trim()) {
      if (pin.length < 4 || pin.length > 6 || !/^\d+$/.test(pin)) {
        setError("PIN must be 4 to 6 digits.");
        return;
      }
      if (pin !== pinConfirm) {
        setError("PINs do not match.");
        return;
      }
    }
    setBusy(true);
    try {
      await api.post("/api/learner/start/", {
        name,
        code,
        grade,
        pin: code.trim() ? pin : undefined,
        pin_confirm: code.trim() ? pinConfirm : undefined,
      });
      await refresh();
      navigate("/learn/play");
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  async function resumeStudent(e) {
    e.preventDefault();
    setError(null);
    if (!resumeCode.trim() || !resumeName.trim() || !resumePin.trim()) {
      setError("Please fill in class code, name, and PIN.");
      return;
    }
    if (resumePin.length < 4 || resumePin.length > 6 || !/^\d+$/.test(resumePin)) {
      setError("PIN must be 4 to 6 digits.");
      return;
    }
    setBusy(true);
    try {
      await api.post("/api/learner/resume/", {
        code: resumeCode,
        name: resumeName,
        pin: resumePin,
      });
      await refresh();
      navigate("/learn/dashboard");
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  async function startOver() {
    await api.post("/api/learner/leave/");
    await refresh();
  }

  return (
    <main id="main" className="page narrow">
      <h1>Let's begin</h1>
      {session.learner && (
        <section className="block">
          <p className="lede">Welcome back, {session.learner.name}.</p>
          <button className="btn" onClick={() => navigate("/learn/dashboard")}>Open my dashboard</button>
          <button className="textlink" onClick={startOver}>Not you? Start as someone new</button>
        </section>
      )}
      {!session.learner && (
        <>
          <div className="tabs" role="tablist" style={{ marginBottom: "1.5rem" }}>
            <button
              role="tab"
              aria-selected={mode === "new"}
              className={`tab ${mode === "new" ? "active" : ""}`}
              onClick={() => { setMode("new"); setError(null); }}
              type="button"
            >
              New student
            </button>
            <button
              role="tab"
              aria-selected={mode === "resume"}
              className={`tab ${mode === "resume" ? "active" : ""}`}
              onClick={() => { setMode("resume"); setError(null); }}
              type="button"
            >
              I have been here before
            </button>
          </div>

          {mode === "new" ? (
            <form onSubmit={beginNew} className="form">
              <label htmlFor="name">Your first name</label>
              <input
                id="name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                maxLength={60}
                autoComplete="off"
                required
              />

              <label htmlFor="grade">Your class</label>
              <GradeSelect id="grade" value={grade} onChange={setGrade} grades={session.grades} />
              <p className="muted small">
                {code.trim()
                  ? "Your teacher's class code sets your class for you."
                  : "Pick the class you are in. Questions fit that class."}
              </p>

              <label htmlFor="code">Class code <span className="muted">(from your teacher, optional)</span></label>
              <input
                id="code"
                value={code}
                onChange={(e) => setCode(e.target.value.toUpperCase())}
                maxLength={8}
                autoComplete="off"
                placeholder="Ask your teacher"
              />

              {code.trim() && (
                <>
                  <label htmlFor="pin">Choose a 4–6 digit PIN</label>
                  <input
                    id="pin"
                    type="password"
                    inputMode="numeric"
                    maxLength={6}
                    value={pin}
                    onChange={(e) => setPin(e.target.value.replace(/\D/g, ""))}
                    placeholder="4 to 6 numbers"
                    autoComplete="new-password"
                    required
                  />

                  <label htmlFor="pin-confirm">Confirm your PIN</label>
                  <input
                    id="pin-confirm"
                    type="password"
                    inputMode="numeric"
                    maxLength={6}
                    value={pinConfirm}
                    onChange={(e) => setPinConfirm(e.target.value.replace(/\D/g, ""))}
                    placeholder="Type the same PIN again"
                    autoComplete="new-password"
                    required
                  />
                  <p className="muted small">
                    Your PIN protects your work so you can safely sign in again later.
                  </p>
                </>
              )}

              <p className="muted small">
                With a class code your teacher can see your progress. You can also join a class later from your dashboard. Use your first name only.
              </p>
              <p className="muted small">
                We store only your first name and practice answers. See our <Link to="/privacy">Privacy Policy</Link>.
              </p>

              {error && <p className="error" role="alert">{error}</p>}

              <button className="btn" disabled={busy || !name.trim() || (code.trim() && (pin.length < 4 || pinConfirm.length < 4))}>
                {busy ? "Starting..." : "Start"}
              </button>

              <p className="muted small" style={{ marginTop: "1rem" }}>
                Been here before with a class code?{" "}
                <button type="button" className="textlink" onClick={() => { setMode("resume"); setError(null); }}>
                  I have been here before
                </button>
              </p>
            </form>
          ) : (
            <form onSubmit={resumeStudent} className="form">
              <label htmlFor="resume-code">Class code <span className="muted">(from your teacher)</span></label>
              <input
                id="resume-code"
                value={resumeCode}
                onChange={(e) => setResumeCode(e.target.value.toUpperCase())}
                maxLength={8}
                autoComplete="off"
                placeholder="e.g. CLASS4"
                required
              />

              <label htmlFor="resume-name">Your first name</label>
              <input
                id="resume-name"
                value={resumeName}
                onChange={(e) => setResumeName(e.target.value)}
                maxLength={60}
                autoComplete="off"
                placeholder="First name you used before"
                required
              />

              <label htmlFor="resume-pin">Your PIN <span className="muted">(4–6 digits)</span></label>
              <input
                id="resume-pin"
                type="password"
                inputMode="numeric"
                maxLength={6}
                value={resumePin}
                onChange={(e) => setResumePin(e.target.value.replace(/\D/g, ""))}
                placeholder="Your 4 to 6 digit PIN"
                autoComplete="current-password"
                required
              />

              {error && <p className="error" role="alert">{error}</p>}

              <button className="btn" disabled={busy || !resumeCode.trim() || !resumeName.trim() || resumePin.length < 4}>
                {busy ? "Signing in..." : "Resume my work"}
              </button>

              <p className="muted small" style={{ marginTop: "1rem" }}>
                Starting fresh or studying on your own?{" "}
                <button type="button" className="textlink" onClick={() => { setMode("new"); setError(null); }}>
                  New student
                </button>
              </p>
            </form>
          )}
        </>
      )}
    </main>
  );
}
