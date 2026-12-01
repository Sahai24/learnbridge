import { useEffect, useState } from "react";
import { api, LANG_FULL, SCRIPT } from "../api.js";

// Numbers are the same in every language, so they carry the highlighter.
export function Marked({ text }) {
  const parts = String(text).split(/(\d[\d,]*)/g);
  return (
    <>
      {parts.map((p, i) => (/^\d/.test(p) ? <mark key={i} className="num">{p}</mark> : <span key={i}>{p}</span>))}
    </>
  );
}

export const LABEL_NAME = {
  secure: "Secure",
  skill: "Skill gap",
  language: "Language gap",
  both: "Skill and language gap",
  unknown: "Not enough data",
};

// A label is never shown by colour alone: each kind also has its own texture.
export function GapTag({ label, text }) {
  return <span className={`gap gap-${label}`}>{text || LABEL_NAME[label]}</span>;
}

export function GapLegend() {
  return (
    <ul className="legend" aria-label="Key">
      {["secure", "language", "skill", "both", "unknown"].map((k) => (
        <li key={k}><GapTag label={k} /></li>
      ))}
    </ul>
  );
}

// Three script letters: the same letter "a" in English, Hindi and Kannada.
export function ScriptSwitch({ langs, value, onChange, disabled }) {
  return (
    <div className="scripts" role="group" aria-label="Language">
      {langs.map((l) => (
        <button
          key={l.code}
          type="button"
          className={value === l.code ? "on" : ""}
          aria-pressed={value === l.code}
          aria-label={LANG_FULL[l.code]}
          title={LANG_FULL[l.code]}
          disabled={disabled}
          onClick={() => onChange(l.code)}
        >
          <span lang={l.code}>{SCRIPT[l.code]}</span>
        </button>
      ))}
    </div>
  );
}

export function useReducedMotion() {
  const [r, setR] = useState(false);
  useEffect(() => {
    const m = window.matchMedia("(prefers-reduced-motion: reduce)");
    setR(m.matches);
    const f = () => setR(m.matches);
    m.addEventListener("change", f);
    return () => m.removeEventListener("change", f);
  }, []);
  return r;
}

export function useFetch(url, { every } = {}) {
  const [state, setState] = useState({ data: null, error: null, loading: !!url, updated: null });
  const [tick, setTick] = useState(0);

  useEffect(() => {
    if (!url) {
      setState({ data: null, error: null, loading: false, updated: null });
      return undefined;
    }
    let live = true;
    setState((s) => ({ ...s, loading: true }));
    api
      .get(url)
      .then((data) => live && setState({ data, error: null, loading: false, updated: new Date().toLocaleTimeString("en-IN") }))
      .catch((error) => live && setState((s) => ({ ...s, error, loading: false })));
    return () => {
      live = false;
    };
  }, [url, tick]);

  useEffect(() => {
    if (!url || !every) return undefined;
    const id = setInterval(() => !document.hidden && setTick((t) => t + 1), every);
    return () => clearInterval(id);
  }, [url, every]);

  return { ...state, reload: () => setTick((t) => t + 1) };
}

export function Loading({ lines = 3, label = "Loading" } = {}) {
  return (
    <div className="skeleton-wrap" role="status" aria-busy="true" aria-label={label}>
      <span className="sr-only">{label}</span>
      <div className="skeleton-card">
        {Array.from({ length: lines }).map((_, i) => (
          <div
            key={i}
            className="skeleton-line"
            style={{ width: i === 0 ? "45%" : i === lines - 1 ? "65%" : "92%" }}
          />
        ))}
      </div>
    </div>
  );
}

export function ErrorNote({ error, onRetry }) {
  return (
    <div className="error-note" role="alert">
      <p className="error">{error?.message || String(error)}</p>
      {onRetry && (
        <button type="button" className="btn small" onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  );
}

// Subject switcher used on every dashboard. `subjects` come from the API: [{key, names, ...extra}].
export function SubjectTabs({ subjects, value, onChange, hint }) {
  if (subjects.length < 2) return null;
  return (
    <div className="tabs subject-tabs" role="tablist" aria-label="Subjects">
      {subjects.map((s) => (
        <button key={s.key} role="tab" aria-selected={value === s.key} className={value === s.key ? "on" : ""} onClick={() => onChange(s.key)}>
          {s.names.en}
          {hint && <small>{hint(s)}</small>}
        </button>
      ))}
    </div>
  );
}

export function GradeSelect({ id, value, onChange, grades, label = "Class" }) {
  return (
    <select id={id} value={value} onChange={(e) => onChange(Number(e.target.value))} aria-label={label}>
      {grades.map((g) => (
        <option key={g} value={g}>Class {g}</option>
      ))}
    </select>
  );
}
