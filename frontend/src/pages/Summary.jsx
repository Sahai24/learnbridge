import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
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
        <p className="error" role="alert">{error}</p>
      </main>
    );

  if (!data)
    return (
      <main id="main" className="page narrow">
        <Loading />
      </main>
    );

  const strongSkills = data.rows.filter((r) => r.label === "secure");
  const practiceSkills = data.rows.filter((r) => r.label !== "secure");

  return (
    <main id="main" className="page narrow">
      <h1>Quick check complete</h1>
      <p className="lede">
        Thanks, <b>{data.learner}</b>. In <b>{data.subject}</b> you seem most comfortable in <b>{data.strong}</b>.
      </p>

      {/* 1. What is strong */}
      <section style={{ marginTop: "24px" }}>
        <h2>What is strong</h2>
        {strongSkills.length > 0 ? (
          <ul className="rows tall" style={{ marginTop: "12px" }}>
            {strongSkills.map((r, i) => (
              <motion.li
                key={r.skill}
                initial={reduced ? false : { opacity: 0, x: -12 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: reduced ? 0 : 0.08 * i, duration: 0.25 }}
              >
                <div>
                  <b className="skillname">{r.name}</b>
                  <p className="muted small">{r.action}</p>
                </div>
                <GapTag label={r.label} text={r.text} />
              </motion.li>
            ))}
          </ul>
        ) : (
          <p className="muted">Keep going with daily practice to build secure skills.</p>
        )}
      </section>

      {/* 2. What to practise */}
      <section style={{ marginTop: "28px" }}>
        <h2>What to practise</h2>
        {practiceSkills.length > 0 ? (
          <ul className="rows tall" style={{ marginTop: "12px" }}>
            {practiceSkills.map((r, i) => (
              <motion.li
                key={r.skill}
                initial={reduced ? false : { opacity: 0, x: -12 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: reduced ? 0 : 0.08 * (i + strongSkills.length), duration: 0.25 }}
              >
                <div>
                  <b className="skillname">{r.name}</b>
                  <p>{r.action}</p>
                  <p className="muted small">Language: {r.text}</p>
                </div>
                <GapTag label={r.label} text={r.text} />
              </motion.li>
            ))}
          </ul>
        ) : (
          <p className="muted">All checked skills are looking secure! We will challenge you with higher-level questions.</p>
        )}
      </section>

      {/* 3. One main button */}
      <div className="actions" style={{ marginTop: "32px" }}>
        <button className="btn" onClick={go}>
          {data.first ? "Start practice" : "Continue practice"}
        </button>
      </div>
    </main>
  );
}
