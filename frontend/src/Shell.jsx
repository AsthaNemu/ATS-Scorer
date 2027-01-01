import { useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  Bell, BriefcaseBusiness, ChevronDown, FileText, History, House, LogOut, Menu, Play, Search, Settings, X,
} from "lucide-react";
import { api } from "./api.js";
import { Logo, TrendArt } from "./art.jsx";
import { getSeen, setSeen } from "./theme.js";
import { formatDate } from "./ui.jsx";

const LINKS = [
  ["/", "Dashboard", House],
  ["/resumes", "My Resumes", FileText],
  ["/jobs", "My Job Descriptions", BriefcaseBusiness],
  ["/new", "New Analysis", Play],
  ["/history", "Analysis History", History],
  ["/settings", "Profile & Settings", Settings],
];

/** Close a popup on Escape or a click outside `ref`. */
function useDismiss(ref, open, close) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e) => e.key === "Escape" && close();
    const onClick = (e) => !ref.current?.contains(e.target) && close();
    document.addEventListener("keydown", onKey);
    document.addEventListener("pointerdown", onClick);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("pointerdown", onClick);
    };
  }, [open]);
}

export function Sidebar({ open, onClose, onSignOut }) {
  return (
    <>
      {open && <div className="backdrop" onClick={onClose} />}
      <aside className={`sidebar${open ? " is-open" : ""}`}>
        <Link to="/" className="brand" onClick={onClose}>
          <Logo />
          <span>ATS Resume Analyzer<small>Analyze • Improve • Get Hired</small></span>
        </Link>
        <button className="icon-button sidebar-close" aria-label="Close menu" onClick={onClose}><X /></button>
        <nav aria-label="Main">
          {LINKS.map(([to, label, Icon], i) => (
            <NavLink key={to} to={to} end={to === "/"} onClick={onClose} style={{ "--i": i }}><Icon />{label}</NavLink>
          ))}
          <button onClick={onSignOut} style={{ "--i": LINKS.length }}><LogOut />Logout</button>
        </nav>
        <div className="promo">
          <span className="promo-star" aria-hidden="true">✦</span>
          <b>Your Career<br />Our Priority</b>
          <p>Build a stronger resume and get noticed!</p>
          <TrendArt />
        </div>
        <footer>v1.0.0<br />Made with <span className="heart" role="img" aria-label="love">❤️</span> for your career</footer>
      </aside>
    </>
  );
}

function SearchBox() {
  const [query, setQuery] = useState("");
  const [items, setItems] = useState(null);
  const [open, setOpen] = useState(false);
  const box = useRef(null);
  useDismiss(box, open, () => setOpen(false));

  // Fetched on focus so new uploads are always included.
  const load = () => Promise.all([api.resumes(), api.jobs(), api.history()]).then(
    ([resumes, jobs, history]) => setItems([
      ...resumes.map((r) => ({ key: r.id, to: "/resumes", Icon: FileText, title: r.filename, note: "Resume", text: r.filename })),
      ...jobs.map((j) => ({ key: j.id, to: "/jobs", Icon: BriefcaseBusiness, title: j.job_title, note: j.company || "Job description", text: `${j.job_title} ${j.company ?? ""} ${j.description}` })),
      ...history.map((a) => ({
        key: a.id, to: `/analysis/${a.id}`, Icon: History, title: a.filename,
        note: `Scored ${Math.round(a.ats_score)}% on ${formatDate(a.created_at)}`, text: `${a.filename} ${a.job_title} ${a.company}`,
      })),
    ]),
    () => setItems([]),
  );

  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  const found = words.length && items
    ? items.filter((item) => words.every((w) => item.text.toLowerCase().includes(w))).slice(0, 8)
    : [];

  return (
    <div className="search" ref={box} role="search">
      <Search />
      <input
        type="search" value={query} placeholder="Search resumes, JDs or analyses…" aria-label="Search resumes, job descriptions and analyses"
        onFocus={() => { load(); setOpen(true); }}
        onChange={(e) => { if (!items) load(); setQuery(e.target.value); setOpen(true); }}
      />
      {open && words.length > 0 && items && (
        <div className="popup search-results">
          {found.length === 0 && <p className="muted">Nothing matches “{query}”.</p>}
          {found.map(({ key, to, Icon, title, note }) => (
            <Link key={key} to={to} onClick={() => { setOpen(false); setQuery(""); }}>
              <Icon /><span>{title}<small>{note}</small></span>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

/** Finished analyses the user hasn't seen in this menu yet. */
function Notifications({ email }) {
  const { pathname } = useLocation();
  const [recent, setRecent] = useState([]);
  const [seen, setSeenState] = useState(getSeen(email));
  const [open, setOpen] = useState(false);
  const box = useRef(null);
  useDismiss(box, open, () => setOpen(false));
  useEffect(() => { api.history().then((h) => setRecent(h.slice(0, 5)), () => {}); }, [pathname]);

  const unread = recent.filter((a) => a.created_at > seen).length;
  function toggle() {
    setOpen(!open);
    if (!open && recent[0]) {
      setSeen(email, recent[0].created_at);
      setSeenState(recent[0].created_at);
    }
  }
  return (
    <div className="menu" ref={box}>
      <button className={`icon-button bell${unread ? " has-unread" : ""}`} aria-expanded={open} aria-label={`Notifications, ${unread} new`} onClick={toggle}>
        <Bell />{unread > 0 && <span className="count">{unread}</span>}
      </button>
      {open && (
        <div className="popup">
          <b>Recent results</b>
          {recent.length === 0 && <p className="muted">Finished analyses will show up here.</p>}
          {recent.map((a) => (
            <Link key={a.id} to={`/analysis/${a.id}`} onClick={() => setOpen(false)}>
              <History /><span>{a.filename} scored {Math.round(a.ats_score)}%<small>{formatDate(a.created_at)}</small></span>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

export const initials = (name) => name.split(" ").filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("");

function Account({ name, email, onSignOut }) {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const box = useRef(null);
  useDismiss(box, open, () => setOpen(false));
  return (
    <div className="menu" ref={box}>
      <button className="account" aria-expanded={open} onClick={() => setOpen(!open)}>
        <span className="avatar" aria-hidden="true">{initials(name)}</span><b>{name}</b><ChevronDown />
      </button>
      {open && (
        <div className="popup">
          <p className="muted">{email}</p>
          <button onClick={() => { setOpen(false); navigate("/settings"); }}><Settings />Profile & Settings</button>
          <button onClick={onSignOut}><LogOut />Logout</button>
        </div>
      )}
    </div>
  );
}

export function Topbar({ name, email, onMenu, onSignOut }) {
  return (
    <header className="topbar">
      <button className="icon-button menu-button" aria-label="Open menu" onClick={onMenu}><Menu /></button>
      <SearchBox />
      <div className="topbar-end">
        <Notifications email={email} />
        <Account name={name} email={email} onSignOut={onSignOut} />
      </div>
    </header>
  );
}
