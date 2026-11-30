// StepFlow component: keeps answers/inputs above StepFlow so values survive navigation between steps.
// Renders accessible step chips with step index, completion mark, and current step indicator.
export default function StepFlow({
  steps = [],
  activeKey,
  onSelectKey,
  busy = false,
  children,
}) {
  const currentIndex = steps.findIndex((s) => s.key === activeKey);
  const activeStep = steps[currentIndex] || steps[0];

  return (
    <div className="step-flow">
      <div className="step-flow-head">
        <ol className="step-flow-chips" aria-label="Creation stages">
          {steps.map((step, idx) => {
            const isCurrent = step.key === activeStep?.key;
            const canNavigate = step.done || idx <= currentIndex;

            return (
              <li key={step.key} className="step-flow-item">
                <button
                  type="button"
                  className={`step-flow-chip ${isCurrent ? "is-current" : ""} ${step.done ? "is-done" : ""}`}
                  aria-current={isCurrent ? "step" : undefined}
                  aria-label={`${step.label}${step.done && !isCurrent ? " (complete)" : ""}`}
                  disabled={busy || !canNavigate}
                  onClick={() => onSelectKey(step.key)}
                >
                  <span className="step-chip-num" aria-hidden="true">
                    {step.done && !isCurrent ? "✓" : idx + 1}
                  </span>
                  <span className="step-chip-label">{step.label}</span>
                </button>
              </li>
            );
          })}
        </ol>
        {children && <div className="step-flow-tools">{children}</div>}
      </div>

      <div
        className="step-flow-content"
        role="region"
        aria-label={activeStep?.label}
      >
        {activeStep?.content}
      </div>
    </div>
  );
}
