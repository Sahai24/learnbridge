// Safe localStorage draft manager with serialization, try/catch resilience, and undo support.

export function saveDraft(key, data) {
  try {
    if (typeof localStorage === "undefined") return false;
    if (data == null) {
      localStorage.removeItem(key);
    } else {
      localStorage.setItem(key, JSON.stringify(data));
    }
    return true;
  } catch (_) {
    return false;
  }
}

export function loadDraft(key, fallback = null) {
  try {
    if (typeof localStorage === "undefined") return fallback;
    const raw = localStorage.getItem(key);
    if (!raw) return fallback;
    const parsed = JSON.parse(raw);
    return parsed !== null && parsed !== undefined ? parsed : fallback;
  } catch (_) {
    return fallback;
  }
}

export function removeDraft(key) {
  try {
    if (typeof localStorage === "undefined") return;
    localStorage.removeItem(key);
  } catch (_) {}
}

export function createDraftManager(key, emptyDefault = null) {
  return {
    load: (fallback = emptyDefault) => loadDraft(key, fallback),
    save: (data) => saveDraft(key, data),
    remove: () => removeDraft(key),
    clear: () => removeDraft(key),
    get initial() {
      return loadDraft(key, emptyDefault);
    },
    get restored() {
      const val = loadDraft(key);
      return val !== null && val !== undefined;
    },
  };
}
