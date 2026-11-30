import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { api } from "./api.js";
import Nav from "./components/Nav.jsx";
import Home from "./pages/Home.jsx";
import Start from "./pages/Start.jsx";
import Play from "./pages/Play.jsx";
import Summary from "./pages/Summary.jsx";
import { TeacherLogin, TeacherRegister } from "./pages/TeacherAuth.jsx";
import TeacherHome from "./pages/TeacherHome.jsx";
import ClassView from "./pages/ClassView.jsx";
import LearnerView from "./pages/LearnerView.jsx";
import Report from "./pages/Report.jsx";
import Research from "./pages/Research.jsx";
import Feedback from "./pages/Feedback.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import AdminDashboard from "./pages/AdminDashboard.jsx";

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

export default function App() {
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
    <SessionContext.Provider value={{ session, refresh }}>
      <ScrollTop />
      <Nav />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/learn" element={<Start />} />
        <Route path="/learn/play" element={<Play />} />
        <Route path="/learn/summary" element={<Summary />} />
        <Route path="/learn/dashboard" element={<Dashboard />} />
        <Route path="/manage" element={<RequireAdmin><AdminDashboard /></RequireAdmin>} />
        <Route path="/teacher/login" element={<TeacherLogin />} />
        <Route path="/teacher/register" element={<TeacherRegister />} />
        <Route path="/teacher" element={<RequireTeacher><TeacherHome /></RequireTeacher>} />
        <Route path="/teacher/class/:code" element={<RequireTeacher><ClassView /></RequireTeacher>} />
        <Route path="/teacher/class/:code/report" element={<RequireTeacher><Report /></RequireTeacher>} />
        <Route path="/teacher/class/:code/learner/:id" element={<RequireTeacher><LearnerView /></RequireTeacher>} />
        <Route path="/research" element={<Research />} />
        <Route path="/feedback" element={<Feedback />} />
        <Route path="*" element={<main className="page narrow"><h1>Page not found</h1><p>Use the menu above to go back.</p></main>} />
      </Routes>
      <footer className="foot no-print">
        A student project. The Hindi and Kannada wording is a draft until native speakers have reviewed it.
      </footer>
    </SessionContext.Provider>
  );
}
