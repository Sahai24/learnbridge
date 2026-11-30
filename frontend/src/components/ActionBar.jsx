import { Link } from "react-router-dom";

// Sticky action bar at the bottom of the viewport:
// Shows progress, draft/activity status, secondary actions, and the one main action.
// The main action is NEVER disabled or greyed out:
// When something is missing, missing explains what, and clicking takes the user there (onBlocked).
export default function ActionBar({
  progress,
  progressText,
  progressValue,
  status,
  primary,
  actionLabel,
  onAction,
  missing,
  onBlocked,
  busy,
  secondaryActions,
  sticky = true,
  children,
}) {
  // Normalize primary
  const effectivePrimary =
    primary ||
    (actionLabel
      ? {
          label: actionLabel,
          onClick: onAction,
          onBlocked: onBlocked,
          missing: missing,
          ready: !missing,
          busy: busy,
        }
      : null);

  const ready = effectivePrimary?.ready !== false && !effectivePrimary?.missing;
  const missingText = effectivePrimary?.missing || missing;

  // Normalize progress
  let pct = null;
  let countText = null;
  if (progress && progress.total > 0) {
    pct = Math.round((progress.done / progress.total) * 100);
    countText = (
      <>
        <b>{progress.done}</b> of {progress.total} {progress.label || "done"}
      </>
    );
  } else if (progressValue !== undefined || progressText) {
    pct = progressValue !== undefined ? Math.round(progressValue) : null;
    countText = progressText;
  }

  let mainAction = null;
  if (effectivePrimary?.href) {
    const rawLabel = effectivePrimary.label || "";
    const cleanLabel = rawLabel.replace(/\s*(?:→|->)\s*$/, "");
    mainAction = (
      <Link to={effectivePrimary.href} className="btn actionbar-main-btn">
        {cleanLabel} <span aria-hidden="true">→</span>
      </Link>
    );
  } else if (effectivePrimary) {
    const rawLabel = effectivePrimary.busy ? "Working..." : effectivePrimary.label || "";
    const cleanLabel = rawLabel.replace(/\s*(?:→|->)\s*$/, "");
    mainAction = (
      <button
        type="button"
        className={`btn actionbar-main-btn ${!ready ? "blocked" : ""}`}
        aria-describedby={!ready && missingText ? "actionbar-missing-desc" : undefined}
        onClick={() => {
          if (effectivePrimary.busy) return;
          if (ready) {
            effectivePrimary.onClick?.();
          } else {
            effectivePrimary.onBlocked?.();
          }
        }}
      >
        {cleanLabel} <span aria-hidden="true">→</span>
      </button>
    );
  }

  return (
    <div
      className={`actionbar-wrap ${sticky ? "is-sticky" : ""}`}
      role="region"
      aria-label="Step actions"
    >
      <div className="actionbar-inner">
        <div className="actionbar-state">
          {(pct !== null || countText) && (
            <div className="actionbar-progress">
              {countText && <span className="actionbar-count">{countText}</span>}
              {pct !== null && (
                <div
                  className="actionbar-meter"
                  role="progressbar"
                  aria-valuenow={pct}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-label={typeof countText === "string" ? countText : `${pct}% completed`}
                >
                  <div className="actionbar-meter-fill" style={{ width: `${pct}%` }} />
                </div>
              )}
            </div>
          )}
          {status && <span className="actionbar-status">{status}</span>}
        </div>

        <div className="actionbar-actions">
          {secondaryActions}
          {children}
          {!ready && missingText && (
            <span id="actionbar-missing-desc" className="actionbar-missing" role="status">
              {missingText}
            </span>
          )}
          {mainAction}
        </div>
      </div>
    </div>
  );
}
