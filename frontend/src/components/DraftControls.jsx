import { useState } from "react";

// Draft controls with "Draft restored", "Start from blank", and "Clear" with Undo.
export default function DraftControls({
  draftRestored,
  restored,
  onDiscardDraft,
  onStartBlank,
  onClear,
  onUndo,
  canClear = true,
  clearedValue = null,
  busy = false,
}) {
  const isRestored = Boolean(draftRestored || restored);
  const discard = onDiscardDraft || onStartBlank;
  const [localCleared, setLocalCleared] = useState(false);
  const [undoSnapshot, setUndoSnapshot] = useState(null);

  const handleClear = () => {
    let snapshot = null;
    if (onClear) {
      snapshot = onClear();
    }
    setUndoSnapshot(snapshot);
    setLocalCleared(true);
  };

  const handleUndo = () => {
    if (onUndo) {
      onUndo(undoSnapshot);
    }
    setLocalCleared(false);
    setUndoSnapshot(null);
  };

  if (clearedValue !== null || localCleared) {
    return (
      <div className="draft-banner" role="status">
        <span className="draft-status-msg">Inputs cleared.</span>
        <button
          type="button"
          className="linklike small draft-btn"
          disabled={busy}
          onClick={handleUndo}
        >
          Undo
        </button>
      </div>
    );
  }

  if (!isRestored && !canClear) return null;

  return (
    <div className="draft-banner" role="status">
      {isRestored && (
        <span className="draft-status-msg">Draft restored from this device.</span>
      )}
      <div className="draft-actions">
        {isRestored && discard && (
          <button
            type="button"
            className="linklike small draft-btn"
            disabled={busy}
            onClick={discard}
          >
            Start from blank
          </button>
        )}
        {canClear && (
          <button
            type="button"
            className="linklike small draft-btn"
            disabled={busy}
            onClick={handleClear}
          >
            Clear
          </button>
        )}
      </div>
    </div>
  );
}
