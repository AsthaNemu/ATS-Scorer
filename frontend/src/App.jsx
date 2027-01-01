import { useEffect, useLayoutEffect, useState } from "react";
import { flushSync } from "react-dom";
import { Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { api, session, SESSION_KEY } from "./api.js";
import { Sidebar, Topbar } from "./Shell.jsx";
import { getName, setName } from "./theme.js";
import Dashboard from "./pages/Dashboard.jsx";
import Help from "./pages/Help.jsx";
import Settings from "./pages/Settings.jsx";
import SignIn from "./pages/SignIn.jsx";
import NewAnalysis from "./pages/NewAnalysis.jsx";
import Results from "./pages/Results.jsx";
import History from "./pages/History.jsx";
import Resumes from "./pages/Resumes.jsx";
import Jobs from "./pages/Jobs.jsx";

// Menu order, used to slide forwards or backwards. Results sit after New Analysis.
const ORDER = ["", "resumes", "jobs", "new", "analysis", "history", "settings", "help"];
const position = (location) => ORDER.indexOf(location.pathname.split("/")[1]);

/** The location to render. Lags the real one so the old page can slide out first. */
function useSlidingLocation() {
  const location = useLocation();
  const [shown, setShown] = useState(location);
  useLayoutEffect(() => {
    if (location === shown) return;
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!document.startViewTransition || still || location.pathname === shown.pathname) {
      setShown(location);
      return;
    }
    document.documentElement.dataset.slide = position(location) < position(shown) ? "back" : "forward";
    const transition = document.startViewTransition(() => flushSync(() => setShown(location)));
    // Rejects when skipped, for example by another click. The page still changes.
    transition.ready.catch(() => {});
  }, [location]);
  return shown;
}

export default function App() {
  const location = useSlidingLocation();
  const [email, setEmail] = useState(session.token ? session.email : null);
  const navigate = useNavigate();
  // Shown on the sign-in page: why the user is there.
  const [notice, setNotice] = useState("");
  const [demo, setDemo] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [, refreshName] = useState(0);
  const name = email && getName(email);
  const rename = (value) => { setName(email, value); refreshName((n) => n + 1); };

  useEffect(() => {
    // The backend takes a while to load its models, so keep trying.
    let timer;
    const checkStatus = () => api.status().then(
      (s) => setDemo(s.demo_mode),
      () => { timer = setTimeout(checkStatus, 3000); },
    );
    checkStatus();
    const onExpired = () => {
      setEmail(null);
      setNotice("Your session ended. Sign in again to continue.");
    };
    // Follow sign-ins and sign-outs made in other tabs.
    const onStorage = (e) => {
      if (e.key === SESSION_KEY || e.key === null) setEmail(session.token ? session.email : null);
    };
    window.addEventListener("session-expired", onExpired);
    window.addEventListener("storage", onStorage);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("session-expired", onExpired);
      window.removeEventListener("storage", onStorage);
    };
  }, []);

  function signOut() {
    // Sign out locally even if the server can't be reached.
    api.logout().catch(() => {});
    session.clear();
    setMenuOpen(false);
    setNotice("You're signed out.");
    setEmail(null);
    navigate("/");
  }

  function signIn(newEmail) {
    setNotice("");
    setEmail(newEmail);
  }

  const banner = demo && (
    <p className="demo-banner">
      Demo mode: resumes are read by simple rules instead of the AI model. Accounts and resumes stay on this computer.
    </p>
  );

  if (!email) {
    return (
      <>
        {banner}
        <SignIn demo={demo} reason={notice} onSignedIn={signIn} />
      </>
    );
  }

  return (
    <>
      <Sidebar open={menuOpen} onClose={() => setMenuOpen(false)} onSignOut={signOut} />
      <div className="content">
        <Topbar name={name} email={email} onMenu={() => setMenuOpen(true)} onSignOut={signOut} />
        {banner}
        {/* The key replays the entrance animation on every page change. */}
        <main key={location.pathname} className="page">
          <Routes location={location}>
            <Route path="/" element={<Dashboard name={name} />} />
            <Route path="/new" element={<NewAnalysis />} />
            <Route path="/analysis/:id" element={<Results />} />
            <Route path="/history" element={<History />} />
            <Route path="/resumes" element={<Resumes />} />
            <Route path="/jobs" element={<Jobs />} />
            <Route path="/settings" element={<Settings name={name} email={email} onRename={rename} onSignOut={signOut} />} />
            <Route path="/help" element={<Help />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </>
  );
}
