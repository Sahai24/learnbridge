import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { api } from "../api.js";
import { GapTag, Loading, useReducedMotion } from "../components/bits.jsx";

export default function Summary() {
  const navigate = useNavigate();
  const reduced = useReducedMotion();
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    document.title = "Summary · LearnBridge";
  }, []);

  useEffect(() => {
    api
      .get("/api/learner/summary/")
      .then((r) => (r.status === "diagnostic" ? navigate("/learn/play", { replace: true }) : setData(r)))
      .catch((e) => (e.status === 401 ? navigate("/learn", { replace: true }) : setError(e.message)));
  }, [navigate]);

  async function go() {
    if (data.first) await api.post("/api/learner/summary/continue/");
    navigate("/learn/play");
  }

  if (error)
    return (
      <main id="main" className="page narrow">
        <div className="back-bar no-print">
          <Link to="/learn/dashboard" className="textlink back-link">Back to dashboard</Link>
        </div>
        <p className="error" role="alert">{error}</p>
      </main>
    );
  if (!data)
    return (
      <main id="main" className="page narrow">
        <Loading />
      </main>
    );

  return (
    <main id="main" className="page narrow">
      <div className="back-bar no-print">
        <Link to="/learn/dashboard" className="textlink back-link">Back to dashboard</Link>
      </div>
      <h1>Thanks, {data.learner}. Here is what we found in {data.subject}</h1>
      <p className="lede">You seem most comfortable in <b>{data.strong}</b>. Each topic shows what to work on next.</p>
      <ul className="rows tall">
        {data.rows.map((r, i) => (
          <motion.li
            key={r.skill}
            initial={reduced ? false : { opacity: 0, x: -12 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: reduced ? 0 : 0.12 * i, duration: 0.3 }}
          >
            <div>
              <b className="skillname">{r.name}</b>
              <p>{r.action}</p>
              <p className="muted small">How sure we are: {r.conf}%</p>
            </div>
            <GapTag label={r.label} text={r.text} />
          </motion.li>
        ))}
      </ul>
      <div className="actions">
        <button className="btn" onClick={go}>{data.first ? "Start practice" : "Back to practice"}</button>
        <Link className="textlink" to="/learn/dashboard">Open my dashboard</Link>
      </div>
    </main>
  );
}
