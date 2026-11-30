// Theme manager: light default, remembered in localStorage, no inline script (CSP compliant).
import { useState, useEffect } from "react";

const STORAGE_KEY = "lb-theme";

export function currentTheme() {
  if (typeof document === "undefined") return "light";
  return document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
}

export function setTheme(theme) {
  if (typeof document === "undefined") return;
  const next = theme === "dark" ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", next);
  try {
    localStorage.setItem(STORAGE_KEY, next);
  } catch (_) {
    // Storage can be blocked; theme choice lasts in memory for current session.
  }
}

export function useTheme() {
  const [theme, setState] = useState(currentTheme);

  useEffect(() => {
    const handleStorage = (e) => {
      if (e.key === STORAGE_KEY && e.newValue) {
        setTheme(e.newValue);
        setState(e.newValue);
      }
    };
    window.addEventListener("storage", handleStorage);
    return () => window.removeEventListener("storage", handleStorage);
  }, []);

  const toggle = () => {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    setState(next);
  };

  return [theme, toggle];
}
