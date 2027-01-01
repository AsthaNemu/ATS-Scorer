import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, formatDate, Loaded, ResumeUpload, useLoad } from "../ui.jsx";
import { useAnalysis } from "../useAnalysis.jsx";

const MODES = [
  ["saved", "Saved job"],
  ["paste", "Paste text"],
  ["none", "No job"],
];

export default function NewAnalysis() {
  const [params] = useSearchParams();
  const resumes = useLoad(api.resumes);
  const jobs = useLoad(api.jobs);
  const [resumeId, setResumeId] = useState(params.get("resume") ?? "");
  const [chosenMode, setMode] = useState("");
  const [jobId, setJobId] = useState(params.get("job") ?? "");
  const [text, setText] = useState("");

  // Default to the newest resume and job until the user picks one.
  const pick = (list, id) => (list?.find((item) => item.id === id) ?? list?.[0])?.id ?? "";
  const resume = pick(resumes.data, resumeId);
  const mode = chosenMode || (jobs.data?.length ? "saved" : "paste");
  const job = pick(jobs.data, jobId);

  const analysis = useAnalysis();
  const ready = resume && (mode === "none" || (mode === "saved" ? job : text.trim()));
  const start = () => analysis.run({
    resume: resumes.data.find((r) => r.id === resume),
    jobId: mode === "saved" ? job : "",
    jobText: mode === "paste" ? text : "",
  });

  if (analysis.thinking) return analysis.thinking;

  return (
    <>
      <h1>New Analysis</h1>
      <div className="columns">
        <section className="panel" aria-labelledby="resume-heading">
          <h2 id="resume-heading">Resume</h2>
          <ResumeUpload onUploaded={async (r) => { await resumes.reload(); setResumeId(r.resume_id); }} />
          <Loaded state={resumes}>
            {(list) => list.length > 0 && (
              <fieldset className="choices">
                <legend>Or use a saved resume</legend>
                {list.map((r) => (
                  <label key={r.id} className="choice">
                    <input type="radio" name="resume" checked={r.id === resume} onChange={() => setResumeId(r.id)} />
                    <span>{r.filename}<small className="muted">{formatDate(r.uploaded_at)}</small></span>
                  </label>
                ))}
              </fieldset>
            )}
          </Loaded>
        </section>

        <section className="panel" aria-labelledby="job-heading">
          <h2 id="job-heading">Job description</h2>
          <div className="segments" role="group" aria-label="Job description source">
            {MODES.map(([value, label]) => (
              <button key={value} aria-pressed={mode === value} onClick={() => setMode(value)}>{label}</button>
            ))}
          </div>

          {mode === "saved" && (
            <Loaded state={jobs}>
              {(list) => list.length === 0 ? (
                <p className="muted">No saved jobs yet. Add one under Job descriptions, or paste the text instead.</p>
              ) : (
                <div className="choices" role="radiogroup" aria-label="Saved jobs">
                  {list.map((j) => (
                    <label key={j.id} className="choice">
                      <input type="radio" name="job" checked={j.id === job} onChange={() => setJobId(j.id)} />
                      <span>{j.job_title}<small className="muted">{j.company}</small></span>
                    </label>
                  ))}
                </div>
              )}
            </Loaded>
          )}
          {mode === "paste" && (
            <textarea
              rows={12} value={text} onChange={(e) => setText(e.target.value)}
              aria-label="Job description text" placeholder="Paste the full job posting"
            />
          )}
          {mode === "none" && (
            <p className="note">
              Keywords are worth 25 of the 100 points and can only be scored against a job,
              so the highest possible score without one is 75.
            </p>
          )}
        </section>
      </div>

      <div className="run">
        <button className="button button-primary" disabled={!ready || analysis.busy} onClick={start}>
          Analyze resume
        </button>
      </div>
      <ErrorNote>{analysis.error}</ErrorNote>
    </>
  );
}
