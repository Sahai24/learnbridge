import React from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App.jsx";
import { setTheme, currentTheme } from "./theme.js";

// Initialize saved theme immediately on bundle execution (no inline scripts, CSP compliant)
try {
  const saved = localStorage.getItem("lb-theme");
  if (saved === "dark" || saved === "light") {
    setTheme(saved);
  }
} catch (_) {}
// design tokens from Open Props (MIT, github.com/argyleink/open-props)
import "open-props/easings.min.css";
import "open-props/shadows.min.css";
import "open-props/borders.min.css";
import "open-props/green.min.css";
import "open-props/red.min.css";
import "./styles.css";
import "./theme.css";

createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </React.StrictMode>
);
