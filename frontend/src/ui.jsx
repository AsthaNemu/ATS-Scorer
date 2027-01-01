import { useCallback, useEffect, useRef, useState } from "react";
import { CloudUpload, Trash2 } from "lucide-react";
import { api } from "./api.js";

export const formatDate = (value) =>
  value
    ? new Date(value).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" })
    : "";

export const formatDay = (value) =>
  value ? new Date(value).toLocaleDateString(undefined, { dateStyle: "medium" }) : "";

export const PARTS = [
  ["formatting", "Formatting", 20],
  ["keywords", "Keywords", 25],
  ["content", "Content", 25],
  ["ats_compatibility", "ATS Compatibility", 30],
];

const SEVERITY = { critical: 0, high: 1, moderate: 2, medium: 2, low: 3 };
export const rank = (issue) => SEVERITY[issue.severity_level?.toLowerCase()] ?? 4;
export const round = (n) => Math.round(Number(n) || 0);

/** Counts up to `target` once, unless the user prefers less motion. */
export function CountUp({ target }) {
  const still = document.hidden || matchMedia("(prefers-reduced-motion: reduce)").matches;
  const [value, setValue] = useState(still ? target : 0);
  useEffect(() => {
    if (still) return;
    const start = performance.now();
    let frame = requestAnimationFrame(function tick(now) {
      const t = Math.min(1, Math.max(0, now - start) / 1100);
      setValue(Math.round(target * (1 - (1 - t) ** 4)));
      if (t < 1) frame = requestAnimationFrame(tick);
    });
    return () => cancelAnimationFrame(frame);
  }, [target]);
  return <><span className="visually-hidden">{target}</span><b aria-hidden="true">{value}</b></>;
}

export const ScoreBadge = ({ score }) => (
  <span className={`badge ${score >= 70 ? "tag-found" : "tag-missing"}`}>{round(score)}%</span>
);

/** New Analysis, filled in with the resume and job of an earlier analysis. */
export const rerunLink = (a) =>
  `/new?${new URLSearchParams({ resume: a.resume_id ?? "", job: a.job_description_id ?? "" })}`;

/** Load data on mount; `reload` fetches it again. */
export function useLoad(load, deps = []) {
  const [state, setState] = useState({ data: null, error: "" });
  const latest = useRef(0);
  const reload = useCallback(() => {
    const id = ++latest.current;
    return load().then(
      (data) => id === latest.current && setState({ data, error: "" }),
      (e) => id === latest.current && setState({ data: null, error: e.message }),
    );
  }, deps);
  useEffect(() => { reload(); }, [reload]);
  return { ...state, reload };
}

/** Run an action, tracking whether it is busy and its last error. */
export function useAction(action) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function run(...args) {
    setBusy(true);
    setError("");
    try {
      return await action(...args);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return { run, busy, error, clearError: () => setError("") };
}

export const ErrorNote = ({ children }) =>
  children ? <p className="note note-error" role="alert">{children}</p> : null;

export const EMPTY_JOB = { job_title: "", company: "", job_description: "" };
export const isJobComplete = (job) => Object.values(job).every((v) => v.trim());

/** Fields for a job that isn't saved yet. Running the analysis saves it. */
export function NewJobFields({ job, onChange, rows }) {
  const set = (key) => (e) => onChange({ ...job, [key]: e.target.value });
  return (
    <div className="new-job">
      <label>Job title<input maxLength={200} value={job.job_title} onChange={set("job_title")} /></label>
      <label>Company<input maxLength={200} value={job.company} onChange={set("company")} /></label>
      <label>
        Description
        <textarea rows={rows} value={job.job_description} onChange={set("job_description")} placeholder="Paste the full job posting" />
      </label>
      <small className="muted">This job is also saved to My Job Descriptions.</small>
    </div>
  );
}

export function Loaded({ state, children }) {
  if (state.error) {
    return (
      <div>
        <ErrorNote>{state.error}</ErrorNote>
        <button className="button" onClick={state.reload}>Try again</button>
      </div>
    );
  }
  return state.data ? children(state.data) : <p className="muted" role="status">Loading…</p>;
}

/** Asks for a second click before deleting. */
export function DeleteButton({ onDelete, label, icon }) {
  const [armed, setArmed] = useState(false);
  const { run, busy, error } = useAction(onDelete);
  if (!armed) {
    return (
      <button className={icon ? "icon-button" : "button button-quiet"} title="Delete" aria-label={`Delete ${label}`} onClick={() => setArmed(true)}>
        {icon ? <Trash2 /> : "Delete"}
      </button>
    );
  }
  return (
    <span className="confirm">
      <button className="button button-danger" disabled={busy} autoFocus onClick={() => run()}>
        {busy ? "Deleting…" : "Confirm delete"}
      </button>
      <button className="button button-quiet" disabled={busy} onClick={() => setArmed(false)}>Cancel</button>
      <ErrorNote>{error}</ErrorNote>
    </span>
  );
}

const MAX_BYTES = 5 * 1024 * 1024;

export function ResumeUpload({ onUploaded }) {
  const [dragging, setDragging] = useState(false);
  const { run, busy, error } = useAction(async (file) => {
    if (!/\.(pdf|docx)$/i.test(file.name)) throw new Error("Choose a PDF or DOCX file.");
    if (file.size > MAX_BYTES) throw new Error("That file is larger than 5 MB.");
    await onUploaded(await api.uploadResume(file));
  });

  return (
    <div>
      <label
        className={`dropzone${dragging ? " is-dragging" : ""}`}
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          if (!busy && e.dataTransfer.files[0]) run(e.dataTransfer.files[0]);
        }}
      >
        <input
          type="file" className="visually-hidden" accept=".pdf,.docx" disabled={busy}
          onChange={(e) => {
            const [file] = e.target.files;
            e.target.value = "";
            if (file) run(file);
          }}
        />
        <CloudUpload className={busy ? "is-busy" : ""} />
        <strong>{busy ? "Uploading…" : "Drag & drop your resume here"}</strong>
        <span className="browse">or click to browse</span>
        <small>Supports: PDF, DOCX (Max 5MB)</small>
      </label>
      <ErrorNote>{error}</ErrorNote>
    </div>
  );
}
