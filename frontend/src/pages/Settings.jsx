import { useState } from "react";
import { initials } from "../Shell.jsx";
import { getTheme, setTheme } from "../theme.js";

export default function Settings({ name, email, onRename, onSignOut }) {
  const [draft, setDraft] = useState(name);
  const [saved, setSaved] = useState(false);
  const [theme, setThemeState] = useState(getTheme());
  return (
    <>
      <h1>Profile & Settings</h1>
      <div className="columns">
        <form className="panel" onSubmit={(e) => { e.preventDefault(); onRename(draft); setSaved(true); }}>
          <h2>Profile</h2>
          <span className="avatar avatar-large" aria-hidden="true">{initials(draft)}</span>
          <label>Display name<input required maxLength={60} pattern=".*\S.*" value={draft} onChange={(e) => { setDraft(e.target.value); setSaved(false); }} /></label>
          <label>Email<input value={email} disabled /></label>
          <p className="muted">Your display name is saved in this browser only.</p>
          <button className="button button-primary">Save name</button>
          {saved && <p className="note" role="status">Name saved.</p>}
        </form>
        <section className="panel">
          <h2>Appearance</h2>
          <div className="segments" role="group" aria-label="Theme">
            {["light", "dark"].map((value) => (
              <button key={value} aria-pressed={theme === value} onClick={() => { setTheme(value); setThemeState(value); }}>
                {value === "light" ? "Light" : "Dark"}
              </button>
            ))}
          </div>
          <h2>Account</h2>
          <div><button className="button" onClick={onSignOut}>Logout</button></div>
        </section>
      </div>
    </>
  );
}
