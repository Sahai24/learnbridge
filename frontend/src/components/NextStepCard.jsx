import { useState } from "react";
import { Link } from "react-router-dom";

export default function NextStepCard({ step, nextStep, onAction, children }) {
  const [copied, setCopied] = useState(false);
  const effectiveStep = step || nextStep;

  if (!effectiveStep) return null;

  const handleCopy = async () => {
    if (!effectiveStep.copyText) return;
    try {
      await navigator.clipboard.writeText(effectiveStep.copyText);
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    } catch (_) {
      // Fallback if clipboard API is restricted
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    }
  };

  const handleTarget = () => {
    if (onAction) {
      onAction(effectiveStep);
      return;
    }
    if (effectiveStep.actionTarget) {
      const sel = effectiveStep.actionTarget.startsWith("#")
        ? effectiveStep.actionTarget
        : `#${effectiveStep.actionTarget}`;
      const el = document.querySelector(sel);
      if (el) {
        el.scrollIntoView({ behavior: "smooth", block: "start" });
        const focusable = el.matches("input, select, textarea, button")
          ? el
          : el.querySelector("input, select, textarea, button");
        if (focusable) focusable.focus();
        else el.focus?.();
      }
    }
  };

  let actionBtn = null;
  if (effectiveStep.href) {
    actionBtn = (
      <Link to={effectiveStep.href} className="btn next-step-btn">
        {effectiveStep.actionLabel} <span aria-hidden="true">→</span>
      </Link>
    );
  } else if (effectiveStep.copyText) {
    actionBtn = (
      <button
        type="button"
        className="btn next-step-btn"
        onClick={handleCopy}
        aria-live="polite"
      >
        {copied ? "Code copied ✓" : effectiveStep.actionLabel}
      </button>
    );
  } else {
    actionBtn = (
      <button
        type="button"
        className="btn next-step-btn"
        onClick={handleTarget}
      >
        {effectiveStep.actionLabel} <span aria-hidden="true">→</span>
      </button>
    );
  }

  return (
    <section className="next-step-card" aria-labelledby="next-step-title">
      <div className="next-step-header">
        <span className="next-step-kicker">{effectiveStep.kicker || "Next step"}</span>
        <h2 id="next-step-title">{effectiveStep.title}</h2>
        <p className="next-step-desc">{effectiveStep.desc}</p>
      </div>
      {children ? (
        <div className="next-step-content">{children}</div>
      ) : (
        <div className="next-step-action">{actionBtn}</div>
      )}
    </section>
  );
}
