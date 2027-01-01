import { useState } from "react";
import { Eye, EyeOff } from "lucide-react";
import { api, session } from "../api.js";
import { Logo } from "../art.jsx";
import { ErrorNote, useAction } from "../ui.jsx";

// The account seeded by backend/dev/mock_services.py. It only exists in demo mode.
const DEMO = { email: "demo@example.com", password: "demo-password" };

export default function SignIn({ demo, reason, onSignedIn }) {
  const [creating, setCreating] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [visible, setVisible] = useState(false);
  const [notice, setNotice] = useState(reason);

  const { run, busy, error, clearError } = useAction(async (credentials) => {
    setNotice("");
    const result = credentials.create
      ? await api.signup(credentials.email, credentials.password)
      : await api.login(credentials.email, credentials.password);
    if (!result.access_token) {
      setCreating(false);
      setNotice("Check your email for a confirmation link, then sign in. If you already have an account, just sign in.");
      return;
    }
    session.save(result, credentials.email);
    onSignedIn(credentials.email);
  });

  return (
    <main className="signin page">
      <Logo />
      <h1>ATS Resume Analyzer</h1>
      <p className="muted">See how applicant tracking systems read your resume, and what to fix before you apply.</p>

      <form className="panel" onSubmit={(e) => { e.preventDefault(); run({ email, password, create: creating }); }}>
        <h2>{creating ? "Create an account" : "Sign in"}</h2>
        {notice && <p className="note" role="status">{notice}</p>}
        <label>
          Email
          <input type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label>
          Password
          <span className="password">
            <input
              type={visible ? "text" : "password"} required minLength={6} value={password}
              autoComplete={creating ? "new-password" : "current-password"}
              onChange={(e) => setPassword(e.target.value)}
            />
            <button type="button" className="icon-button" aria-label={visible ? "Hide password" : "Show password"} onClick={() => setVisible(!visible)}>
              {visible ? <EyeOff /> : <Eye />}
            </button>
          </span>
          {creating && <small className="muted">At least 6 characters</small>}
        </label>
        <ErrorNote>{error}</ErrorNote>
        <button className="button button-primary" disabled={busy}>
          {busy ? (creating ? "Creating account…" : "Signing in…") : creating ? "Create account" : "Sign in"}
        </button>
        {demo && (
          <button type="button" className="button" disabled={busy} onClick={() => run(DEMO)}>
            Use the demo account
          </button>
        )}
      </form>

      <button className="link" onClick={() => { setCreating(!creating); setNotice(""); clearError(); }}>
        {creating ? "I already have an account" : "Create an account"}
      </button>
    </main>
  );
}
