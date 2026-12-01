import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useSession } from "../App.jsx";
import { GradeSelect } from "../components/bits.jsx";

export default function Start() {
  const { session, refresh } = useSession();
  const navigate = useNavigate();
  const location = useLocation();

  // Mode/choice: "code", "resume", or "solo"
  const [choice, setChoice] = useState(() => {
    const qMode = new URLSearchParams(location.search).get("mode");
    return qMode === "resume" ? "resume" : "code";
  });

  useEffect(() => {
    const qMode = new URLSearchParams(location.search).get("mode");
    if (qMode === "resume") {
      setChoice("resume");
    }
  }, [location.search]);

  // Choice 1: "I have a class code"
  const [codeName, setCodeName] = useState("");
  const [codeValue, setCodeValue] = useState("");
  const [codePin, setCodePin] = useState("");
  const [codePinConfirm, setCodePinConfirm] = useState("");

  // Choice 2: "I have been here before"
  const [resumeCode, setResumeCode] = useState("");
  const [resumeName, setResumeName] = useState("");
  const [resumePin, setResumePin] = useState("");

  // Choice 3: "Practise on my own"
  const [soloName, setSoloName] = useState("");
  const [soloGrade, setSoloGrade] = useState(4);

  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (choice === "resume") {
      document.title = "Resume learning · LearnBridge";
    } else if (choice === "solo") {
      document.title = "Practise on your own · LearnBridge";
    } else {
      document.title = "Join class · LearnBridge";
    }
  }, [choice]);

  // Handle "I have a class code"
  async function submitCode(e) {
    e.preventDefault();
    setError(null);
    if (!codeValue.trim()) {
      setError("Please enter your class code.");
      return;
    }
    if (!codeName.trim()) {
      setError("Please type your name.");
      return;
    }
    if (codePin.length < 4 || codePin.length > 6 || !/^\d+$/.test(codePin)) {
      setError("PIN must be 4 to 6 digits.");
      return;
    }
    if (codePin !== codePinConfirm) {
      setError("PINs do not match.");
      return;
    }
    setBusy(true);
    try {
      await api.post("/api/learner/start/", {
        name: codeName,
        code: codeValue,
        pin: codePin,
        pin_confirm: codePinConfirm,
      });
      await refresh();
      navigate("/learn/play");
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  // Handle "I have been here before"
  async function submitResume(e) {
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

  // Handle "Practise on my own"
  async function submitSolo(e) {
    e.preventDefault();
    setError(null);
    if (!soloName.trim()) {
      setError("Please type your name.");
      return;
    }
    setBusy(true);
    try {
      await api.post("/api/learner/start/", {
        name: soloName,
        grade: soloGrade,
      });
      await refresh();
      navigate("/learn/play");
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
          <div className="actions">
            <button className="btn" onClick={() => navigate("/learn/dashboard")}>Open my dashboard</button>
            <button className="textlink" onClick={startOver}>Not you? Start as someone new</button>
          </div>
        </section>
      )}

      {!session.learner && (
        <>
          <p className="lede" style={{ marginBottom: "1rem" }}>How would you like to start?</p>

          <div
            className="tabs"
            role="tablist"
            style={{ marginBottom: "1.5rem", display: "flex", flexWrap: "wrap", gap: "6px" }}
          >
            <button
              role="tab"
              aria-selected={choice === "code"}
              className={`tab ${choice === "code" ? "active" : ""}`}
              onClick={() => { setChoice("code"); setError(null); }}
              type="button"
            >
              I have a class code
            </button>
            <button
              role="tab"
              aria-selected={choice === "resume"}
              className={`tab ${choice === "resume" ? "active" : ""}`}
              onClick={() => { setChoice("resume"); setError(null); }}
              type="button"
            >
              I have been here before
            </button>
            <button
              role="tab"
              aria-selected={choice === "solo"}
              className={`tab ${choice === "solo" ? "active" : ""}`}
              onClick={() => { setChoice("solo"); setError(null); }}
              type="button"
            >
              Practise on my own
            </button>
          </div>

          {/* CHOICE 1: I have a class code */}
          {choice === "code" && (
            <form onSubmit={submitCode} className="form">
              <label htmlFor="code-val">Class code</label>
              <input
                id="code-val"
                value={codeValue}
                onChange={(e) => setCodeValue(e.target.value.toUpperCase())}
                maxLength={8}
                autoComplete="off"
                placeholder="Ask your teacher (e.g. 4B12XY)"
                required
              />

              <label htmlFor="code-name">Your first name</label>
              <input
                id="code-name"
                value={codeName}
                onChange={(e) => setCodeName(e.target.value)}
                maxLength={60}
                autoComplete="off"
                placeholder="e.g. Aarav"
                required
              />

              <label htmlFor="code-pin">Choose a 4–6 digit PIN</label>
              <input
                id="code-pin"
                type="password"
                inputMode="numeric"
                maxLength={6}
                value={codePin}
                onChange={(e) => setCodePin(e.target.value.replace(/\D/g, ""))}
                placeholder="4 to 6 numbers"
                autoComplete="new-password"
                required
              />

              <label htmlFor="code-pin-confirm">Confirm your PIN</label>
              <input
                id="code-pin-confirm"
                type="password"
                inputMode="numeric"
                maxLength={6}
                value={codePinConfirm}
                onChange={(e) => setCodePinConfirm(e.target.value.replace(/\D/g, ""))}
                placeholder="Type the same PIN again"
                autoComplete="new-password"
                required
              />
              <p className="muted small">
                Your PIN protects your work so you can safely sign in again later.
              </p>

              {error && <p className="error" role="alert">{error}</p>}

              <button className="btn" disabled={busy}>
                {busy ? "Joining..." : "Join class and start"}
              </button>
            </form>
          )}

          {/* CHOICE 2: I have been here before */}
          {choice === "resume" && (
            <form onSubmit={submitResume} className="form">
              <label htmlFor="res-code">Class code</label>
              <input
                id="res-code"
                value={resumeCode}
                onChange={(e) => setResumeCode(e.target.value.toUpperCase())}
                maxLength={8}
                autoComplete="off"
                placeholder="Your class code"
                required
              />

              <label htmlFor="res-name">Your first name</label>
              <input
                id="res-name"
                value={resumeName}
                onChange={(e) => setResumeName(e.target.value)}
                maxLength={60}
                autoComplete="off"
                placeholder="The name you used before"
                required
              />

              <label htmlFor="res-pin">Your 4–6 digit PIN</label>
              <input
                id="res-pin"
                type="password"
                inputMode="numeric"
                maxLength={6}
                value={resumePin}
                onChange={(e) => setResumePin(e.target.value.replace(/\D/g, ""))}
                placeholder="Your secret PIN"
                autoComplete="current-password"
                required
              />

              {error && <p className="error" role="alert">{error}</p>}

              <button className="btn" disabled={busy}>
                {busy ? "Checking..." : "Resume learning"}
              </button>
            </form>
          )}

          {/* CHOICE 3: Practise on my own */}
          {choice === "solo" && (
            <form onSubmit={submitSolo} className="form">
              <label htmlFor="solo-name">Your first name</label>
              <input
                id="solo-name"
                value={soloName}
                onChange={(e) => setSoloName(e.target.value)}
                maxLength={60}
                autoComplete="off"
                placeholder="e.g. Meera"
                required
              />

              <label htmlFor="solo-grade">Your school class</label>
              <GradeSelect id="solo-grade" value={soloGrade} onChange={setSoloGrade} grades={session.grades} />
              <p className="muted small">
                Pick the class you are in. Questions will fit that class.
              </p>

              {error && <p className="error" role="alert">{error}</p>}

              <button className="btn" disabled={busy}>
                {busy ? "Starting..." : "Start practising"}
              </button>
            </form>
          )}
        </>
      )}
    </main>
  );
}
