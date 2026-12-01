import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useSession } from "../App.jsx";
import Nav, { Logo } from "./Nav.jsx";
import RouteProgress from "./RouteProgress.jsx";
import ThemeToggle from "./ThemeToggle.jsx";
import Flash from "./Flash.jsx";

function getBreadcrumbs(pathname, activeRole, classes) {
  if (activeRole === "student") {
    const base = { label: "Home", to: "/learn/dashboard" };
    if (pathname === "/learn/dashboard" || pathname === "/" || pathname === "/learn") {
      return [{ label: "Home", isCurrent: true }];
    }
    if (pathname === "/learn/check") {
      return [base, { label: "Quick check", isCurrent: true }];
    }
    if (pathname === "/learn/play") {
      return [base, { label: "Practice", isCurrent: true }];
    }
    if (pathname.startsWith("/learn/test/")) {
      return [base, { label: "Test", isCurrent: true }];
    }
    if (pathname === "/learn/report") {
      return [base, { label: "Report", isCurrent: true }];
    }
    if (pathname === "/account") {
      return [base, { label: "Account", isCurrent: true }];
    }
    return [base, { label: "Page", isCurrent: true }];
  }

  if (activeRole === "teacher") {
    const base = { label: "Home", to: "/teacher" };
    if (pathname === "/teacher") {
      return [{ label: "Home", isCurrent: true }];
    }
    if (pathname.startsWith("/teacher/class/")) {
      const parts = pathname.split("/").filter(Boolean);
      const code = parts[2];
      const cls = (classes || []).find((c) => c.code === code);
      const className = cls?.name || `Class ${cls?.grade || code}`;
      const sub = parts[3];
      if (!sub) {
        return [base, { label: className, isCurrent: true }];
      }
      const subLabels = {
        report: "Report",
        tests: "Tests",
        books: "Textbooks",
      };
      if (sub === "learner") {
        return [
          base,
          { label: className, to: `/teacher/class/${code}` },
          { label: parts[5] === "report" ? "Student report" : "Student", isCurrent: true },
        ];
      }
      return [
        base,
        { label: className, to: `/teacher/class/${code}` },
        { label: subLabels[sub] || sub, isCurrent: true },
      ];
    }
    if (pathname.startsWith("/teacher/learner/")) {
      return [base, { label: "Student", isCurrent: true }];
    }
    if (pathname === "/teacher/tests") {
      return [base, { label: "Set a test", isCurrent: true }];
    }
    if (pathname === "/teacher/books") {
      return [base, { label: "Textbooks", isCurrent: true }];
    }
    if (pathname === "/feedback") {
      return [base, { label: "Feedback", isCurrent: true }];
    }
    if (pathname === "/account") {
      return [base, { label: "Account", isCurrent: true }];
    }
    return [base, { label: "Page", isCurrent: true }];
  }

  if (activeRole === "admin") {
    const base = { label: "Administration", to: "/manage" };
    if (pathname === "/manage") {
      return [{ label: "Administration", isCurrent: true }];
    }
    if (pathname === "/account") {
      return [base, { label: "Account", isCurrent: true }];
    }
    if (pathname.startsWith("/teacher")) {
      const teacherCrumbs = getBreadcrumbs(pathname, "teacher", classes);
      return [{ label: "Administration", to: "/manage" }, ...teacherCrumbs];
    }
    return [base, { label: "Page", isCurrent: true }];
  }

  return [];
}

export default function AppLayout({ children }) {
  const { session, refresh } = useSession();
  const location = useLocation();
  const navigate = useNavigate();

  const [drawerOpen, setDrawerOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const [classes, setClasses] = useState([]);
  const [confirmingLeave, setConfirmingLeave] = useState(false);
  const [leaving, setLeaving] = useState(false);
  const [leaveError, setLeaveError] = useState(null);

  const [isMobile, setIsMobile] = useState(() =>
    typeof window !== "undefined" ? window.innerWidth < 900 : false
  );

  const menuBtnRef = useRef(null);
  const closeBtnRef = useRef(null);
  const wasOpenRef = useRef(false);
  const userMenuWrapRef = useRef(null);
  const userMenuBtnRef = useRef(null);
  const userMenuOpenRef = useRef(false);

  const hasLearner = !!session?.learner;
  const hasUser = !!session?.user;
  const isAdmin = !!session?.user?.is_admin;
  const isSignedIn = hasLearner || hasUser;
  const currentUsername = session?.user?.username || null;

  const pathname = location.pathname;
  const isStudentArea = pathname.startsWith("/learn");
  const isTeacherArea = pathname.startsWith("/teacher") || pathname.startsWith("/feedback");
  const isAdminArea = pathname.startsWith("/manage");

  let activeRole = "signed_out";
  if (!isSignedIn) {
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

  // Reload classes whenever the signed-in username changes, and clear them immediately
  useEffect(() => {
    if (!currentUsername) {
      setClasses([]);
      return;
    }
    // Clear immediately so previous teacher's classes are never shown while loading
    setClasses([]);
    let live = true;
    api
      .get("/api/teacher/classes/")
      .then((res) => {
        if (live) {
          setClasses(res.classes || []);
        }
      })
      .catch(() => {
        if (live) {
          setClasses([]);
        }
      });
    return () => {
      live = false;
    };
  }, [currentUsername]);

  // Refresh classes when a class is created
  useEffect(() => {
    const handleClassCreated = () => {
      if (currentUsername) {
        api
          .get("/api/teacher/classes/")
          .then((res) => setClasses(res.classes || []))
          .catch(() => {});
      }
    };
    window.addEventListener("lb:class-created", handleClassCreated);
    return () => window.removeEventListener("lb:class-created", handleClassCreated);
  }, [currentUsername]);

  // Monitor viewport width (<900px mobile drawer vs desktop sidebar)
  // Close drawer and reset if window grows past 900px
  useEffect(() => {
    const mql = window.matchMedia("(max-width: 899px)");
    const handleMediaChange = (e) => {
      setIsMobile(e.matches);
      if (!e.matches) {
        setDrawerOpen(false);
        wasOpenRef.current = false;
      }
    };
    mql.addEventListener("change", handleMediaChange);
    return () => mql.removeEventListener("change", handleMediaChange);
  }, []);

  function closeUserMenu() {
    userMenuOpenRef.current = false;
    setUserMenuOpen(false);
    setConfirmingLeave(false);
    setLeaveError(null);
  }

  function toggleUserMenu() {
    if (userMenuOpen) {
      closeUserMenu();
    } else {
      userMenuOpenRef.current = true;
      setUserMenuOpen(true);
    }
  }

  // Close drawer and user menu on navigation
  useEffect(() => {
    setDrawerOpen(false);
    closeUserMenu();
  }, [location.pathname, location.search, location.hash]);

  // Close user menu on role change
  useEffect(() => {
    closeUserMenu();
  }, [activeRole]);

  // Handle drawer open/close focus and Escape key
  useEffect(() => {
    if (drawerOpen) {
      wasOpenRef.current = true;
      closeBtnRef.current?.focus();
      const onKeyDown = (e) => {
        if (e.key === "Escape") {
          if (userMenuOpenRef.current) return;
          e.preventDefault();
          setDrawerOpen(false);
        }
      };
      window.addEventListener("keydown", onKeyDown);
      return () => window.removeEventListener("keydown", onKeyDown);
    } else {
      closeUserMenu();
      if (wasOpenRef.current) {
        wasOpenRef.current = false;
        menuBtnRef.current?.focus();
      }
    }
  }, [drawerOpen]);

  // Close user menu on outside click and Escape (returning focus to trigger)
  useEffect(() => {
    userMenuOpenRef.current = userMenuOpen;
    if (!userMenuOpen) return;

    const onMouseDown = (e) => {
      if (userMenuWrapRef.current && !userMenuWrapRef.current.contains(e.target)) {
        closeUserMenu();
      }
    };

    const onKeyDown = (e) => {
      if (e.key === "Escape") {
        e.preventDefault();
        closeUserMenu();
        userMenuBtnRef.current?.focus();
      }
    };

    document.addEventListener("mousedown", onMouseDown);
    window.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onMouseDown);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [userMenuOpen]);

  async function logout() {
    setClasses([]);
    await api.post("/api/auth/logout/");
    await refresh();
    navigate("/");
  }

  async function leaveStudent() {
    setLeaving(true);
    setLeaveError(null);
    try {
      await api.post("/api/learner/leave/");
      closeUserMenu();
      await refresh();
      navigate("/learn");
    } catch (err) {
      setLeaveError(err.message || "Failed to switch student");
    } finally {
      setLeaving(false);
    }
  }

  // Current class code if on a class route
  const classCodeMatch = pathname.match(/^\/teacher\/class\/([^/]+)/);
  const currentClassCode = classCodeMatch ? classCodeMatch[1] : null;

  // Determine target for Tests link in teacher sidebar
  const teacherTestsTo = "/teacher/tests";

  // Strictly calculate the single active key to guarantee only ONE link has aria-current="page"
  function getActiveKey() {
    const { pathname, search, hash } = location;

    if (activeRole === "student") {
      if (pathname === "/learn/play") return "student-play";
      if (pathname === "/learn/dashboard") {
        if (hash === "#sec-tests") return "student-tests";
        if (hash === "#sec-progress") return "student-progress";
        return "student-dashboard";
      }
      return null;
    }

    if (activeRole === "teacher") {
      if (pathname === "/teacher/tests") return "teacher-tests";
      // If viewing tests in class books
      if (currentClassCode && pathname === `/teacher/class/${currentClassCode}/books` && hash === "#tests") {
        return "teacher-tests";
      }
      if (pathname === "/teacher") return "teacher-dashboard";
      if (pathname === "/teacher/books") return "teacher-books";
      if (pathname === "/feedback") return "teacher-feedback";
      if (pathname === "/account") return "teacher-account";
      if (pathname === "/manage") return "teacher-admin";

      if (currentClassCode) {
        if (pathname === `/teacher/class/${currentClassCode}`) {
          return `class-overview-${currentClassCode}`;
        }
        if (pathname === `/teacher/class/${currentClassCode}/books`) {
          return `class-books-${currentClassCode}`;
        }
        if (pathname === `/teacher/class/${currentClassCode}/report`) {
          return `class-report-${currentClassCode}`;
        }
      }
      return null;
    }

    if (activeRole === "admin") {
      if (pathname === "/account") return "admin-account";
      if (pathname === "/manage") {
        const params = new URLSearchParams(search);
        const tab = params.get("tab") || "overview";
        return `admin-tab-${tab}`;
      }
      if (pathname.startsWith("/teacher")) return "admin-classes";
      return null;
    }

    return null;
  }

  const activeKey = getActiveKey();
  const crumbs = getBreadcrumbs(pathname, activeRole, classes);

  if (!isSignedIn) {
    return (
      <>
        <RouteProgress />
        <Nav />
        <Flash />
        {children}
      </>
    );
  }

  return (
    <div className="app-shell">
      <RouteProgress />
      <a href="#main" className="skip-link">
        Skip to content
      </a>

      {/* Mobile top header under 900px - inert when drawer is open */}
      <header
        className="mobile-topbar no-print"
        inert={isMobile && drawerOpen ? "" : undefined}
      >
        <button
          ref={menuBtnRef}
          type="button"
          className="btn-menu"
          aria-expanded={drawerOpen}
          aria-controls="app-sidebar"
          aria-label="Open menu"
          onClick={() => setDrawerOpen(true)}
        >
          <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
            <line x1="3" y1="5" x2="17" y2="5" />
            <line x1="3" y1="10" x2="17" y2="10" />
            <line x1="3" y1="15" x2="17" y2="15" />
          </svg>
          <span className="btn-menu-text">Menu</span>
        </button>

        <Link to="/" className="brand mobile-brand" aria-label="LearnBridge home">
          <Logo />
          <span>LearnBridge</span>
        </Link>
      </header>

      {/* Backdrop overlay for mobile drawer */}
      {drawerOpen && (
        <div
          className="drawer-backdrop no-print"
          onClick={() => setDrawerOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Main left sidebar / drawer - inert when closed on mobile */}
      <aside
        id="app-sidebar"
        className={`app-sidebar no-print ${drawerOpen ? "drawer-open" : ""}`}
        aria-label="Sidebar navigation"
        inert={isMobile && !drawerOpen ? "" : undefined}
      >
        <div className="sidebar-header">
          <Link to="/" className="brand" aria-label="LearnBridge home">
            <Logo />
            <span>LearnBridge</span>
          </Link>
          <button
            ref={closeBtnRef}
            type="button"
            className="btn-drawer-close"
            aria-label="Close menu"
            onClick={() => setDrawerOpen(false)}
          >
            ✕
          </button>
        </div>

        {/* Navigation list according to active role */}
        <nav className="sidebar-nav" aria-label="Main sidebar">
          {activeRole === "student" && (
            <div className="sidebar-section">
              <span className="sidebar-section-title">Student</span>
              <ul className="sidebar-list">
                <li>
                  <Link
                    to="/learn/dashboard"
                    className={`sidebar-link ${activeKey === "student-dashboard" ? "active" : ""}`}
                    aria-current={activeKey === "student-dashboard" ? "page" : undefined}
                  >
                    Dashboard
                  </Link>
                </li>
                <li>
                  <Link
                    to="/learn/play"
                    className={`sidebar-link ${activeKey === "student-play" ? "active" : ""}`}
                    aria-current={activeKey === "student-play" ? "page" : undefined}
                  >
                    Practice
                  </Link>
                </li>
                <li>
                  <Link
                    to="/learn/dashboard#sec-tests"
                    className={`sidebar-link ${activeKey === "student-tests" ? "active" : ""}`}
                    aria-current={activeKey === "student-tests" ? "page" : undefined}
                  >
                    Tests
                  </Link>
                </li>
                <li>
                  <Link
                    to="/learn/dashboard#sec-progress"
                    className={`sidebar-link ${activeKey === "student-progress" ? "active" : ""}`}
                    aria-current={activeKey === "student-progress" ? "page" : undefined}
                  >
                    My progress
                  </Link>
                </li>
              </ul>

              {hasUser && (
                <div className="sidebar-switch-section">
                  <Link to="/teacher" className="sidebar-role-switch">
                    Switch to teacher area →
                  </Link>
                </div>
              )}
            </div>
          )}

          {activeRole === "teacher" && (
            <div className="sidebar-section">
              <span className="sidebar-section-title">Teacher</span>
              <ul className="sidebar-list">
                <li>
                  <Link
                    to="/teacher"
                    className={`sidebar-link ${activeKey === "teacher-dashboard" ? "active" : ""}`}
                    aria-current={activeKey === "teacher-dashboard" ? "page" : undefined}
                  >
                    Dashboard
                  </Link>
                </li>
                <li>
                  <Link
                    to="/teacher/books"
                    className={`sidebar-link ${activeKey === "teacher-books" ? "active" : ""}`}
                    aria-current={activeKey === "teacher-books" ? "page" : undefined}
                  >
                    Textbooks
                  </Link>
                </li>
                <li>
                  <Link
                    to={teacherTestsTo}
                    className={`sidebar-link ${activeKey === "teacher-tests" ? "active" : ""}`}
                    aria-current={activeKey === "teacher-tests" ? "page" : undefined}
                  >
                    Tests
                  </Link>
                </li>
              </ul>

              <div className="sidebar-classes-group">
                <span className="sidebar-section-subtitle">My classes</span>
                <ul className="sidebar-list">
                  {classes.map((c) => {
                    const isSelected = currentClassCode === c.code;
                    return (
                      <li key={c.code} className="sidebar-class-item">
                        <Link
                          to={`/teacher/class/${c.code}`}
                          className="sidebar-link"
                        >
                          <span className="class-name">{c.name}</span>
                          <span className="class-grade-tag">Class {c.grade}</span>
                        </Link>

                        {isSelected && (
                          <ul className="sidebar-sublinks">
                            <li>
                              <Link
                                to={`/teacher/class/${c.code}`}
                                className={`sidebar-sublink ${activeKey === `class-overview-${c.code}` ? "active" : ""}`}
                                aria-current={activeKey === `class-overview-${c.code}` ? "page" : undefined}
                              >
                                Overview
                              </Link>
                            </li>
                            <li>
                              <Link
                                to={`/teacher/class/${c.code}/books`}
                                className={`sidebar-sublink ${activeKey === `class-books-${c.code}` ? "active" : ""}`}
                                aria-current={activeKey === `class-books-${c.code}` ? "page" : undefined}
                              >
                                Books and tests
                              </Link>
                            </li>
                            <li>
                              <Link
                                to={`/teacher/class/${c.code}/report`}
                                className={`sidebar-sublink ${activeKey === `class-report-${c.code}` ? "active" : ""}`}
                                aria-current={activeKey === `class-report-${c.code}` ? "page" : undefined}
                              >
                                Class report
                              </Link>
                            </li>
                          </ul>
                        )}
                      </li>
                    );
                  })}
                </ul>
              </div>

              <ul className="sidebar-list sidebar-secondary-links">
                <li>
                  <Link
                    to="/account"
                    className={`sidebar-link ${activeKey === "teacher-account" ? "active" : ""}`}
                    aria-current={activeKey === "teacher-account" ? "page" : undefined}
                  >
                    Account
                  </Link>
                </li>
                <li>
                  <Link
                    to="/feedback"
                    className={`sidebar-link ${activeKey === "teacher-feedback" ? "active" : ""}`}
                    aria-current={activeKey === "teacher-feedback" ? "page" : undefined}
                  >
                    Feedback
                  </Link>
                </li>
                {isAdmin && (
                  <li>
                    <Link
                      to="/manage"
                      className={`sidebar-link ${activeKey === "teacher-admin" ? "active" : ""}`}
                      aria-current={activeKey === "teacher-admin" ? "page" : undefined}
                    >
                      Administration
                    </Link>
                  </li>
                )}
              </ul>

              {hasLearner && (
                <div className="sidebar-switch-section">
                  <Link to="/learn/dashboard" className="sidebar-role-switch">
                    Switch to student area →
                  </Link>
                </div>
              )}
            </div>
          )}

          {activeRole === "admin" && (
            <div className="sidebar-section">
              <span className="sidebar-section-title">Administration</span>
              <ul className="sidebar-list">
                <li>
                  <Link
                    to="/manage"
                    className={`sidebar-link ${activeKey === "admin-tab-overview" ? "active" : ""}`}
                    aria-current={activeKey === "admin-tab-overview" ? "page" : undefined}
                  >
                    Overview
                  </Link>
                </li>
                <li>
                  <Link
                    to="/manage?tab=teachers"
                    className={`sidebar-link ${activeKey === "admin-tab-teachers" ? "active" : ""}`}
                    aria-current={activeKey === "admin-tab-teachers" ? "page" : undefined}
                  >
                    Teachers
                  </Link>
                </li>
                <li>
                  <Link
                    to="/manage?tab=items"
                    className={`sidebar-link ${activeKey === "admin-tab-items" ? "active" : ""}`}
                    aria-current={activeKey === "admin-tab-items" ? "page" : undefined}
                  >
                    Item bank
                  </Link>
                </li>
                <li>
                  <Link
                    to="/manage?tab=learners"
                    className={`sidebar-link ${activeKey === "admin-tab-learners" ? "active" : ""}`}
                    aria-current={activeKey === "admin-tab-learners" ? "page" : undefined}
                  >
                    Learners and data
                  </Link>
                </li>
                <li>
                  <Link
                    to="/manage?tab=feedback"
                    className={`sidebar-link ${activeKey === "admin-tab-feedback" ? "active" : ""}`}
                    aria-current={activeKey === "admin-tab-feedback" ? "page" : undefined}
                  >
                    Feedback
                  </Link>
                </li>
                <li>
                  <Link
                    to="/account"
                    className={`sidebar-link ${activeKey === "admin-account" ? "active" : ""}`}
                    aria-current={activeKey === "admin-account" ? "page" : undefined}
                  >
                    Account
                  </Link>
                </li>
              </ul>

              <div className="sidebar-classes-group">
                <ul className="sidebar-list">
                  <li>
                    <Link
                      to="/teacher"
                      className={`sidebar-link ${activeKey === "admin-classes" ? "active" : ""}`}
                      aria-current={activeKey === "admin-classes" ? "page" : undefined}
                    >
                      My classes
                    </Link>
                  </li>
                </ul>
              </div>

              {hasLearner && (
                <div className="sidebar-switch-section">
                  <Link to="/learn/dashboard" className="sidebar-role-switch">
                    Switch to student area →
                  </Link>
                </div>
              )}
            </div>
          )}
        </nav>

        {/* User profile & identity menu in sidebar bottom */}
        <div className="sidebar-user-wrap" ref={userMenuWrapRef}>
          {userMenuOpen && (
            <div id="sidebar-user-menu" className="sidebar-user-menu">
              {activeRole === "student" ? (
                confirmingLeave ? (
                  <div className="sidebar-confirm" role="group" aria-label="Confirm switch student">
                    <p className="sidebar-confirm-text">Switch student?</p>
                    <div className="sidebar-confirm-btns">
                      <button type="button" className="btn small" disabled={leaving} onClick={leaveStudent}>
                        Yes
                      </button>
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
                    </div>
                    {leaveError && (
                      <span className="error small sidebar-user-menu-error" role="alert">
                        {leaveError}
                      </span>
                    )}
                  </div>
                ) : (
                  <>
                    <button
                      type="button"
                      className="sidebar-user-menu-item"
                      onClick={() => {
                        setConfirmingLeave(true);
                        setLeaveError(null);
                      }}
                    >
                      Switch student
                    </button>
                    {leaveError && (
                      <span className="error small sidebar-user-menu-error" role="alert">
                        {leaveError}
                      </span>
                    )}
                  </>
                )
              ) : (
                <button
                  type="button"
                  className="sidebar-user-menu-item"
                  onClick={() => {
                    closeUserMenu();
                    logout();
                  }}
                >
                  Log out
                </button>
              )}
            </div>
          )}

          <button
            ref={userMenuBtnRef}
            type="button"
            className="sidebar-user-box"
            aria-expanded={userMenuOpen}
            aria-controls="sidebar-user-menu"
            onClick={toggleUserMenu}
          >
            <span className="user-avatar" aria-hidden="true">
              {activeRole === "student"
                ? (session?.learner?.name?.[0]?.toUpperCase() || "S")
                : (session?.user?.username?.[0]?.toUpperCase() || "U")}
            </span>
            <span className="user-details">
              <span className="user-name">
                {activeRole === "student" ? session?.learner?.name : session?.user?.username}
              </span>
              <span className="user-role-badge">
                {activeRole === "student"
                  ? `Student · Class ${session?.learner?.grade}`
                  : isAdmin
                  ? "Admin"
                  : session?.user?.is_demo
                  ? "Demo teacher"
                  : "Teacher"}
              </span>
            </span>
            <svg
              className="user-chevron"
              width="16"
              height="16"
              viewBox="0 0 16 16"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <polyline points="4 10 8 6 12 10" />
            </svg>
          </button>
        </div>
      </aside>

      {/* Main content wrapper - inert when mobile drawer is open */}
      <div
        className="app-content-wrapper"
        inert={isMobile && drawerOpen ? "" : undefined}
      >
        <nav className="signed-in-topbar no-print" aria-label="Breadcrumbs">
          <ol className="crumbs">
            {crumbs.map((crumb, idx) => (
              <li key={idx} className="crumb-item">
                {idx > 0 && <span className="crumb-sep" aria-hidden="true">/</span>}
                {crumb.isCurrent ? (
                  <span className="crumb-current">{crumb.label}</span>
                ) : (
                  <Link to={crumb.to} className="crumb-link">{crumb.label}</Link>
                )}
              </li>
            ))}
          </ol>
          <ThemeToggle />
        </nav>
        <Flash />
        {children}
      </div>
    </div>
  );
}
