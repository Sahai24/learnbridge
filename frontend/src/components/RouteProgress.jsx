import { useEffect, useState } from "react";

const SLOW_MS = 600;

export default function RouteProgress() {
  const [busy, setBusy] = useState(false);
  const [slow, setSlow] = useState(false);

  useEffect(() => {
    let timer = null;
    let pending = 0;

    const handleStart = () => {
      pending++;
      setBusy(true);
      if (!timer) {
        timer = setTimeout(() => {
          setSlow(true);
        }, SLOW_MS);
      }
    };

    const handleFinish = (e) => {
      pending = Math.max(0, e?.detail?.activeCount ?? (pending - 1));
      if (pending === 0) {
        if (timer) {
          clearTimeout(timer);
          timer = null;
        }
        setBusy(false);
        setSlow(false);
      }
    };

    window.addEventListener("lb:api-start", handleStart);
    window.addEventListener("lb:api-finish", handleFinish);

    return () => {
      if (timer) clearTimeout(timer);
      window.removeEventListener("lb:api-start", handleStart);
      window.removeEventListener("lb:api-finish", handleFinish);
    };
  }, []);

  if (!busy) return null;

  return (
    <>
      <div className="route-progress-bar" aria-hidden="true" />
      {slow && (
        <div className="route-slow-badge" role="status" aria-label="Loading is taking a moment">
          <span className="dot" />
          <span className="dot" />
          <span className="dot" />
        </div>
      )}
    </>
  );
}
