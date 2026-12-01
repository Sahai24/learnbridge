import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { Link, Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { api } from "./api.js";
import AppLayout from "./components/AppLayout.jsx";
import ErrorBoundary from "./components/ErrorBoundary.jsx";
import Home from "./pages/Home.jsx";
import Start from "./pages/Start.jsx";
import Play from "./pages/Play.jsx";
import Summary from "./pages/Summary.jsx";
import Privacy from "./pages/Privacy.jsx";
import { TeacherLogin, TeacherRegister, TeacherForgot, TeacherReset } from "./pages/TeacherAuth.jsx";
import { AccountPage } from "./pages/Account.jsx";
import TeacherHome from "./pages/TeacherHome.jsx";
import TeacherBooks from "./pages/TeacherBooks.jsx";
import TeacherTests from "./pages/TeacherTests.jsx";
import ClassView from "./pages/ClassView.jsx";
import LearnerView from "./pages/LearnerView.jsx";
import Report from "./pages/Report.jsx";
import Research from "./pages/Research.jsx";
import Feedback from "./pages/Feedback.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import AdminDashboard from "./pages/AdminDashboard.jsx";
import ClassBooks from "./pages/ClassBooks.jsx";
import TestResults from "./pages/TestResults.jsx";
import StudentReport from "./pages/StudentReport.jsx";
import TakeTest from "./pages/TakeTest.jsx";
import DevLogin from "./pages/DevLogin.jsx";

const SessionContext = createContext(null);
export const useSession = () => useContext(SessionContext);

function RequireTeacher({ children }) {
  const { session } = useSession();
  if (!session.user) return <Navigate to="/teacher/login" replace />;
  return children;
}

function RequireAdmin({ children }) {
  const { session } = useSession();
  if (!session.user) return <Navigate to="/teacher/login" replace />;
  if (!session.user.is_admin)
    return (
      <main className="page narrow">
        <h1>Administrators only</h1>
        <p>This page is for the site administrator. Your teacher pages are under "My classes".</p>
      </main>
    );
  return children;
}

function ScrollTop() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  return null;
}

// Alt+Shift+D opens /dev, when the server allows it.
function DevShortcut({ allowed }) {
  const navigate = useNavigate();
  useEffect(() => {
    if (!allowed) return undefined;
    const onKey = (e) => {
      if (e.altKey && e.shiftKey && e.code === "KeyD") {
        e.preventDefault();
        navigate("/dev");
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [allowed, navigate]);
  return null;
}

const DEV_CLICKS = 5;
const DEV_WINDOW_MS = 6000;

// Five clicks within six seconds on the footer note of the landing page open /dev, when the server allows it.
function Footer({ devAllowed }) {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const clicks = useRef([]);
  const armed = devAllowed && pathname === "/";
  // Clicks made before leaving the page don't count.
  useEffect(() => {
    clicks.current = [];
  }, [pathname]);
  function onClick() {
    if (!armed) return;
    const now = Date.now();
    clicks.current = [...clicks.current.filter((t) => now - t < DEV_WINDOW_MS), now];
    if (clicks.current.length >= DEV_CLICKS) {
      clicks.current = [];
      navigate("/dev");
    }
  }
  return (
    <footer
      className="foot no-print"
      // Stops the repeated clicks from highlighting the text.
      onMouseDown={(e) => armed && e.detail > 1 && e.preventDefault()}
      onClick={onClick}
    >
      <span>
        A student project. The Hindi and Kannada wording is a draft until native speakers have reviewed it.
        {" · "}
        <Link to="/privacy" style={{ color: "inherit", textDecoration: "underline" }} onClick={(e) => e.stopPropagation()}>
          Privacy
        </Link>
      </span>
    </footer>
  );
}

function NotFound() {
  useEffect(() => {
    document.title = "Page not found · LearnBridge";
  }, []);
  return (
    <main id="main" className="page narrow">
      <h1>Page not found</h1>
      <p>Use the menu above to go back.</p>
    </main>
  );
}

export default function App() {
  const location = useLocation();
  const [session, setSession] = useState(null);
  const [failed, setFailed] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const s = await api.get("/api/session/");
      setSession(s);
      setFailed(false);
      return s;
    } catch (e) {
      setFailed(true);
      return null;
    }
  }, []);
  useEffect(() => {
    refresh();
  }, [refresh]);

  if (failed)
    return (
      <main className="page narrow">
        <h1>Can't reach the server</h1>
        <p>Check your connection and reload the page.</p>
        <button className="btn" onClick={refresh}>
          Try again
        </button>
      </main>
    );
  if (!session) return <div className="boot" aria-label="Loading" />;

  return (
    <ErrorBoundary>
      <SessionContext.Provider value={{ session, refresh }}>
        <ScrollTop />
        <DevShortcut allowed={session.dev_login} />
        <AppLayout>
          <ErrorBoundary resetKey={location.pathname}>
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/learn" element={<Start />} />
              <Route path="/learn/play" element={<Play />} />
              <Route path="/learn/summary" element={<Summary />} />
              <Route path="/learn/dashboard" element={<Dashboard />} />
              <Route path="/privacy" element={<Privacy />} />
              <Route path="/manage" element={<RequireAdmin><AdminDashboard /></RequireAdmin>} />
              <Route path="/teacher/login" element={<TeacherLogin />} />
              <Route path="/teacher/register" element={<TeacherRegister />} />
              <Route path="/teacher/forgot" element={<TeacherForgot />} />
              <Route path="/teacher/reset" element={<TeacherReset />} />
              <Route path="/account" element={<RequireTeacher><AccountPage /></RequireTeacher>} />
              <Route path="/teacher" element={<RequireTeacher><TeacherHome /></RequireTeacher>} />
              <Route path="/teacher/tests" element={<RequireTeacher><TeacherTests /></RequireTeacher>} />
              <Route path="/teacher/books" element={<RequireTeacher><TeacherBooks /></RequireTeacher>} />
              <Route path="/teacher/class/:code" element={<RequireTeacher><ClassView /></RequireTeacher>} />
              <Route path="/teacher/class/:code/report" element={<RequireTeacher><ClassView initialTab="report" /></RequireTeacher>} />
              <Route path="/teacher/class/:code/learner/:id" element={<RequireTeacher><LearnerView /></RequireTeacher>} />
              <Route path="/learn/test/:id" element={<TakeTest />} />
              <Route path="/teacher/class/:code/books" element={<RequireTeacher><ClassView initialTab="textbooks" /></RequireTeacher>} />
              <Route path="/teacher/class/:code/test/:id" element={<RequireTeacher><TestResults /></RequireTeacher>} />
              <Route path="/teacher/class/:code/learner/:id/report" element={<RequireTeacher><StudentReport /></RequireTeacher>} />
              <Route path="/research" element={<Research />} />
              <Route path="/feedback" element={<Feedback />} />
              <Route path="/dev" element={session.dev_login ? <DevLogin /> : <NotFound />} />
              <Route path="*" element={<NotFound />} />
            </Routes>
          </ErrorBoundary>
          <Footer devAllowed={session.dev_login} />
        </AppLayout>
      </SessionContext.Provider>
    </ErrorBoundary>
  );
}
