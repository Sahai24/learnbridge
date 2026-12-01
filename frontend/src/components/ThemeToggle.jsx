import { useTheme } from "../theme.js";

// Accessible light / dark theme toggle with moon and sun icons.
export default function ThemeToggle({ className = "" }) {
  const [theme, toggle] = useTheme();
  const dark = theme === "dark";

  return (
    <button
      className={`theme-toggle ${className}`}
      type="button"
      onClick={toggle}
      aria-pressed={dark}
      aria-label={dark ? "Switch to light theme" : "Switch to dark theme"}
      title={dark ? "Switch to light theme" : "Switch to dark theme"}
    >
      <svg className="i-moon" viewBox="0 0 20 20" aria-hidden="true" focusable="false">
        <path d="M16.5 11.6A6.75 6.75 0 0 1 8.4 3.5a6.75 6.75 0 1 0 8.1 8.1z" fill="currentColor" />
      </svg>
      <svg className="i-sun" viewBox="0 0 20 20" aria-hidden="true" focusable="false">
        <circle cx="10" cy="10" r="3.4" fill="currentColor" />
        <path
          d="M10 2v2M10 16v2M2 10h2M16 10h2M4.3 4.3l1.4 1.4M14.3 14.3l1.4 1.4M4.3 15.7l1.4-1.4M14.3 5.7l1.4-1.4"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          fill="none"
        />
      </svg>
    </button>
  );
}
