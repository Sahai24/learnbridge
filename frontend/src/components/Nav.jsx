import { Link, NavLink, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useSession } from "../App.jsx";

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
  async function logout() {
    await api.post("/api/auth/logout/");
    await refresh();
    navigate("/");
  }
  return (
    <header className="nav no-print">
      <Link to="/" className="brand">
        <Logo />
        <span>LearnBridge</span>
      </Link>
      <nav aria-label="Main">
        <NavLink to={session.learner ? "/learn/dashboard" : "/learn"}>{session.learner ? "My dashboard" : "Learner"}</NavLink>
        {session.user ? (
          <>
            <NavLink to="/teacher">Teacher dashboard</NavLink>
            {session.user.is_admin && <NavLink to="/manage">Administration</NavLink>}
            <button className="linklike" onClick={logout}>Log out</button>
          </>
        ) : (
          <NavLink to="/teacher/login">Teacher</NavLink>
        )}
        <NavLink to="/research">How well it works</NavLink>
      </nav>
    </header>
  );
}
