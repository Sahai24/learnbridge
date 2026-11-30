import { useEffect, useState } from "react";
import { api } from "../api.js";

export default function Feedback() {
  const [rating, setRating] = useState(0);
  const [change, setChange] = useState(null);
  const [comment, setComment] = useState("");
  const [error, setError] = useState(null);
  const [done, setDone] = useState(false);

  useEffect(() => {
    document.title = "Teacher feedback · LearnBridge";
  }, []);

  async function send(e) {
    e.preventDefault();
    setError(null);
    try {
      await api.post("/api/feedback/", { rating, would_change: change === "yes", comment });
      setDone(true);
    } catch (err) {
      setError(err.message);
    }
  }

  if (done)
    return (
      <main id="main" className="page narrow">
        <h1>Feedback sent</h1>
        <p>Thank you. Your answer is counted on the evaluation page.</p>
      </main>
    );

  return (
    <main id="main" className="page narrow">
      <h1>Feedback on the teacher report</h1>
      <p className="lede">Two quick questions about the class gap map and the printed report.</p>
      <form onSubmit={send} className="form">
        <fieldset>
          <legend>How useful was the report for planning your lessons?</legend>
          <div className="rate">
            {[1, 2, 3, 4, 5].map((n) => (
              <label key={n} className={rating === n ? "on" : ""}>
                <input type="radio" name="rating" value={n} checked={rating === n} onChange={() => setRating(n)} />
                {n}
              </label>
            ))}
          </div>
          <p className="muted small">1 is not useful, 5 is very useful.</p>
        </fieldset>
        <fieldset>
          <legend>Would it change something you do in class?</legend>
          <div className="rate wide">
            {["yes", "no"].map((v) => (
              <label key={v} className={change === v ? "on" : ""}>
                <input type="radio" name="change" value={v} checked={change === v} onChange={() => setChange(v)} />
                {v === "yes" ? "Yes" : "No"}
              </label>
            ))}
          </div>
        </fieldset>
        <label htmlFor="c">Anything else? <span className="muted">(optional)</span></label>
        <textarea id="c" rows="3" value={comment} onChange={(e) => setComment(e.target.value)} maxLength={1000} />
        {error && <p className="error" role="alert">{error}</p>}
        <button className="btn" disabled={!rating || change === null}>Send feedback</button>
      </form>
    </main>
  );
}
