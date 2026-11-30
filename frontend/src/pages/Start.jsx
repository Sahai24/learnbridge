import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useSession } from "../App.jsx";
import { GradeSelect } from "../components/bits.jsx";

export default function Start() {
  const { session, refresh } = useSession();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [grade, setGrade] = useState(4);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    document.title = "Start learning · LearnBridge";
  }, []);

  async function begin(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.post("/api/learner/start/", { name, code, grade });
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
          <button className="btn" onClick={() => navigate("/learn/dashboard")}>Open my dashboard</button>
          <button className="textlink" onClick={startOver}>Not you? Start as someone new</button>
        </section>
      )}
      {!session.learner && (
        <form onSubmit={begin} className="form">
          <label htmlFor="name">Your first name</label>
          <input id="name" value={name} onChange={(e) => setName(e.target.value)} maxLength={60} autoComplete="off" required />
          <label htmlFor="grade">Your class</label>
          <GradeSelect id="grade" value={grade} onChange={setGrade} grades={session.grades} />
          <p className="muted small">{code.trim() ? "Your teacher's class code sets your class for you." : "Pick the class you are in. Questions fit that class."}</p>
          <label htmlFor="code">Class code <span className="muted">(from your teacher)</span></label>
          <input id="code" value={code} onChange={(e) => setCode(e.target.value.toUpperCase())} maxLength={8} autoComplete="off" placeholder="Ask your teacher" />
          <p className="muted small">
            With a class code your teacher can see your progress. You can also join a class later from your dashboard. Use your first name only.
          </p>
          {error && <p className="error" role="alert">{error}</p>}
          <button className="btn" disabled={busy || !name.trim()}>Start</button>
        </form>
      )}
    </main>
  );
}
