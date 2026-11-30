import { useEffect, useState } from "react";

export function showFlash(message, type = "info") {
  if (typeof window !== "undefined") {
    window.dispatchEvent(
      new CustomEvent("lb:flash", { detail: { id: Date.now() + Math.random(), message, type } })
    );
  }
}

export default function Flash() {
  const [messages, setMessages] = useState([]);

  useEffect(() => {
    const handleFlash = (e) => {
      if (e.detail?.message) {
        setMessages((prev) => [...prev, e.detail]);
      }
    };
    window.addEventListener("lb:flash", handleFlash);
    return () => window.removeEventListener("lb:flash", handleFlash);
  }, []);

  const dismiss = (id) => {
    setMessages((prev) => prev.filter((m) => m.id !== id));
  };

  return (
    <div className="flash-region" role="status" aria-live="polite">
      {messages.map((m) => (
        <div key={m.id} className={`flash-message ${m.type || "info"}`}>
          <span className="flash-text">{m.message}</span>
          <button
            type="button"
            className="flash-close-btn"
            aria-label="Dismiss message"
            onClick={() => dismiss(m.id)}
          >
            ×
          </button>
        </div>
      ))}
    </div>
  );
}
