import { useEffect, useRef, useState } from "react";

const STEPS = [
  ["read", "Opening your resume"],
  ["parse", "Understanding your experience"],
  ["evidence", "Looking for proof of each skill"],
  ["job", "Comparing with the job"],
  ["score", "Scoring and finding fixes"],
  ["save", "Saving your report"],
];

function Elapsed() {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const start = Date.now();
    const timer = setInterval(() => setSeconds(Math.floor((Date.now() - start) / 1000)), 1000);
    return () => clearInterval(timer);
  }, []);
  return <span className="muted">{seconds}s</span>;
}

/** Shows each step of a running analysis. `done` maps finished steps to what was found. */
export default function Thinking({ filename, hasJob, done, onCancel }) {
  const steps = STEPS.filter(([id]) => id !== "job" || hasJob);
  const current = steps.findIndex(([id]) => !(id in done));
  const finished = current === -1;
  const heading = useRef(null);
  useEffect(() => heading.current.focus(), []);

  return (
    <section className={`thinking${finished ? " is-finished" : ""}`}>
      <div className="scan" aria-hidden="true">
        <div className="scan-glow" />
        <div className="scan-page">
          <i className="scan-name" />
          {Array.from({ length: 11 }, (_, i) => <i key={i} style={{ "--i": i }} />)}
          <div className="scan-beam" />
        </div>
      </div>

      <div className="thinking-body">
        <h1 ref={heading} tabIndex={-1}>{finished ? "Your report is ready" : "Analyzing your resume"}</h1>
        <p className="muted thinking-file">{filename}</p>
        <ol className="steps">
          {steps.map(([id, label], i) => {
            const state = id in done ? "done" : i === current ? "active" : "waiting";
            return (
              <li key={id} className={`step is-${state}`} aria-current={state === "active" ? "step" : undefined}>
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <circle cx="12" cy="12" r="10" />
                  <path d="M7.5 12.5l3 3 6-6.5" pathLength="1" />
                </svg>
                <div>
                  <span className="step-label">{label}</span>
                  {done[id] && <small>{done[id]}</small>}
                </div>
              </li>
            );
          })}
        </ol>
        <p className="visually-hidden" role="status">
          {finished ? "Your report is ready" : `${steps[current][1]}…`}
        </p>
        <div className="thinking-foot">
          <button className="button" onClick={onCancel} disabled={finished}>Cancel</button>
          <Elapsed />
        </div>
      </div>
    </section>
  );
}
