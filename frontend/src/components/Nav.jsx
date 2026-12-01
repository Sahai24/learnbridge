import { useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useSession } from "../App.jsx";
import ThemeToggle from "./ThemeToggle.jsx";

export function Logo() {
  return (
    <svg className="logo" viewBox="0 0 40 28" aria-hidden="true">
      <path d="M2 24 Q20 -2 38 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
      <path d="M2 24 H38" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
      <circle cx="20" cy="9.5" r="3.2" fill="var(--marker)" />
    </svg>
  );
}

export default function Nav() {
  const { session, refresh } = useSession();
  const navigate = useNavigate();
  const location = useLocation();
  const pathname = location.pathname;

  const [confirmingLeave, setConfirmingLeave] = useState(false);
  const [leaving, setLeaving] = useState(false);
  const [leaveError, setLeaveError] = useState(null);

  const isStudentArea = pathname.startsWith("/learn");
  const isTeacherArea = pathname.startsWith("/teacher") || pathname.startsWith("/feedback");
  const isAdminArea = pathname.startsWith("/manage");

  const hasLearner = !!session?.learner;
  const hasUser = !!session?.user;
  const isAdmin = !!session?.user?.is_admin;

  let activeRole = "signed_out";
  if (!hasLearner && !hasUser) {
    activeRole = "signed_out";
  } else if (hasLearner && hasUser) {
    if (isAdminArea && isAdmin) {
      activeRole = "admin";
    } else if (isTeacherArea) {
      activeRole = "teacher";
    } else {
      activeRole = "student";
    }
  } else if (hasUser) {
    if (isAdminArea && isAdmin) {
      activeRole = "admin";
    } else {
      activeRole = "teacher";
    }
  } else if (hasLearner) {
    activeRole = "student";
  }

  async function logout() {
    await api.post("/api/auth/logout/");
    await refresh();
    navigate("/");
  }

  async function leaveStudent() {
    setLeaving(true);
    setLeaveError(null);
    try {
      await api.post("/api/learner/leave/");
      setConfirmingLeave(false);
      await refresh();
      navigate("/learn");
    } catch (err) {
      setLeaveError(err.message || "Failed to switch student");
    } finally {
      setLeaving(false);
    }
  }

  return (
    <>
      <a href="#main" className="skip-link">Skip to content</a>
      <header className="nav no-print">
        <Link to="/" className="brand" aria-label="LearnBridge home">
          <Logo />
          <span>LearnBridge</span>
        </Link>

        <nav aria-label="Main" className="nav-menu">
          {activeRole === "student" && (
            <>
              <NavLink to="/learn/dashboard" end>My dashboard</NavLink>
              <NavLink to="/learn/play">Practice</NavLink>

              {confirmingLeave ? (
                <span className="nav-confirm" role="group" aria-label="Confirm switch student">
                  <span>Switch student?</span>
                  <button type="button" className="btn small quiet" disabled={leaving} onClick={leaveStudent}>Yes</button>
                  <button
                    type="button"
                    className="btn small quiet"
                    disabled={leaving}
                    onClick={() => {
                      setConfirmingLeave(false);
                      setLeaveError(null);
                    }}
                  >
                    Cancel
                  </button>
                  {leaveError && <span className="error small" role="alert">{leaveError}</span>}
                </span>
              ) : (
                <>
                  <button
                    type="button"
                    className="linklike"
                    onClick={() => {
                      setConfirmingLeave(true);
                      setLeaveError(null);
                    }}
                  >
                    Switch student
                  </button>
                  {leaveError && <span className="error small" role="alert">{leaveError}</span>}
                </>
              )}

              {hasUser && (
                <NavLink to="/teacher" className="nav-switch-link">
                  Teacher area
                </NavLink>
              )}
              {isAdmin && (
                <NavLink to="/manage">Administration</NavLink>
              )}

              {session?.learner && (
                <span className="nav-identity">
                  Student: {session.learner.name}
                </span>
              )}
            </>
          )}

          {activeRole === "teacher" && (
            <>
              <NavLink to="/teacher" end>My classes</NavLink>
              <NavLink to="/feedback">Feedback</NavLink>
              {isAdmin && (
                <NavLink to="/manage">Administration</NavLink>
              )}
              {hasLearner && (
                <NavLink to="/learn/dashboard" className="nav-switch-link">
                  Student area
                </NavLink>
              )}
              <button type="button" className="linklike" onClick={logout}>Log out</button>

              {session?.user && (
                <span className="nav-identity">
                  Teacher: {session.user.username}
                </span>
              )}
            </>
          )}

          {activeRole === "admin" && (
            <>
              <NavLink to="/manage" end>Administration</NavLink>
              <NavLink to="/teacher">My classes</NavLink>
              {hasLearner && (
                <NavLink to="/learn/dashboard" className="nav-switch-link">
                  Student area
                </NavLink>
              )}
              <button type="button" className="linklike" onClick={logout}>Log out</button>
              {session?.user && (
                <span className="nav-identity">
                  Admin: {session.user.username}
                </span>
              )}
            </>
          )}

          {activeRole === "signed_out" && (
            <>
              <NavLink to="/learn">Student</NavLink>
              <NavLink to="/teacher/login">Teacher</NavLink>
              <NavLink to="/research">How well it works</NavLink>
            </>
          )}
          <ThemeToggle />
        </nav>
      </header>
    </>
  );
}
