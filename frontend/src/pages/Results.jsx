import { useNavigate, useParams } from "react-router-dom";
import { api } from "../api.js";
import { CountUp, DeleteButton, ErrorNote, formatDate, Loaded, PARTS, rank, round, useAction, useLoad } from "../ui.jsx";

function Meter({ label, value, max, note }) {
  return (
    <div className="meter">
      <div className="meter-label"><span>{label}</span><span><b>{round(value)}</b> of {max}</span></div>
      <div className="meter-track" role="meter" aria-label={label} aria-valuemin={0} aria-valuemax={max} aria-valuenow={round(value)}>
        <div style={{ width: `${Math.min(100, (value / max) * 100)}%` }} />
      </div>
      {note && <small className="muted">{note}</small>}
    </div>
  );
}

function Keywords({ title, items, found, empty }) {
  return (
    <div>
      <h3>{title} ({items.length})</h3>
      {items.length === 0 ? <p className="muted">{empty}</p> : (
        <ul className="tags">
          {items.map((item, i) => (
            <li key={item} style={{ "--i": Math.min(i, 15) }} className={found ? "tag-found" : "tag-missing"}>
              <span aria-hidden="true">{found ? "✓" : "✕"}</span> {item}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function JobMatch({ match }) {
  // The skill lists only consider the Skills section, while keywords consider the
  // whole resume. Don't call something missing if it was found elsewhere.
  const found = new Set((match.matched_keywords ?? []).map((k) => k.toLowerCase()));
  const notFound = (skills) => (skills ?? []).filter((s) => !found.has(s.toLowerCase()));
  const missingRequired = notFound(match.missing_required_skills);
  const missingPreferred = notFound(match.missing_preferred_skills);
  // Avoid listing a missing skill twice.
  const listed = new Set([...missingRequired, ...missingPreferred].map((s) => s.toLowerCase()));
  const otherMissing = (match.missing_keywords ?? []).filter((k) => !listed.has(k.toLowerCase()));
  return (
    <section className="panel">
      <h2>Job match: {round(match.match_percentage)}%</h2>
      <div className="stack">
        <Keywords title="Missing required skills" items={missingRequired} empty="None. Your resume covers every required skill found." />
        {missingPreferred.length > 0 && <Keywords title="Missing preferred skills" items={missingPreferred} />}
        {otherMissing.length > 0 && <Keywords title="Other missing keywords" items={otherMissing} />}
        <Keywords title="Found in your resume" items={match.matched_keywords ?? []} found empty="No keywords from this job were found." />
      </div>
      <p className="muted">Only add a skill if you really have it. Use the same wording as the job posting.</p>
    </section>
  );
}

function Issue({ issue, open }) {
  return (
    <details className="issue" open={open}>
      <summary>
        <span className={`severity severity-${rank(issue)}`}>{issue.severity_level}</span>
        {issue.issue_title}
      </summary>
      <p>{issue.explanation}</p>
      <p><b>How to fix it:</b> {issue.how_to_fix}</p>
      {issue.action_items?.length > 0 && <ul>{issue.action_items.map((a) => <li key={a}>{a}</li>)}</ul>}
      {issue.example_improvement && <blockquote>{issue.example_improvement}</blockquote>}
    </details>
  );
}

function Skills({ details }) {
  const { validated = [], unvalidated = [] } = details;
  return (
    <section className="panel">
      <h2>Skill evidence</h2>
      <p className="muted">
        {validated.length} of {validated.length + unvalidated.length} skills are backed up by a project or job.
        This is shown for guidance and isn't part of the score.
      </p>
      {unvalidated.length > 0 && (
        <Keywords title="Listed without evidence" items={unvalidated.map((s) => s.skill)} />
      )}
      {validated.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Skill</th><th>Where it's shown</th></tr></thead>
            <tbody>
              {validated.map((s) => (
                <tr key={s.skill}>
                  <td>{s.skill}</td>
                  <td>{[...new Set(s.evidence.map((e) => e.name))].join("; ")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

function Report({ record }) {
  const navigate = useNavigate();
  const pdf = useAction(() => api.downloadReport(record.id));
  const result = record.analysis_result;
  const issues = [...(result.detailed_feedback ?? [])].sort((a, b) => rank(a) - rank(b));
  const match = result.jd_match_analysis;

  return (
    <>
      <div className="page-head">
        <div>
          <h1>{record.filename}</h1>
          <p className="muted">Analyzed {formatDate(record.created_at)}</p>
        </div>
        <div className="actions">
          <button className="button" disabled={pdf.busy} onClick={() => pdf.run()}>
            {pdf.busy ? "Preparing…" : "Download PDF"}
          </button>
          <button className="button" onClick={() => window.print()}>Print</button>
          <DeleteButton label="this analysis" onDelete={async () => { await api.deleteAnalysis(record.id); navigate("/history"); }} />
        </div>
      </div>
      <ErrorNote>{pdf.error && `${pdf.error} You can use Print and choose "Save as PDF" instead.`}</ErrorNote>

      <section className="panel score">
        <div>
          <p className="score-number"><CountUp target={round(result.ats_score)} /><small> / 100</small></p>
          <p>{result.issues_summary?.overall_assessment || result.interpretation}</p>
        </div>
        <div className="stack">
          {PARTS.map(([key, label, max]) => (
            <Meter
              key={key} label={label} max={max} value={result.component_scores[key]}
              note={key === "keywords" && !match ? "Not scored: no job description was provided." : ""}
            />
          ))}
        </div>
      </section>

      <div className="columns">
        <div className="stack">
          <section className="panel">
            <h2>What to fix ({issues.length})</h2>
            {issues.length === 0 && <p className="muted">No issues found.</p>}
            {issues.map((issue, i) => <Issue key={issue.issue_title + i} issue={issue} open={i === 0} />)}
          </section>
          {result.strengths?.length > 0 && (
            <section className="panel">
              <h2>What works</h2>
              <ul className="plain">{result.strengths.map((s) => <li key={s}>{s}</li>)}</ul>
            </section>
          )}
        </div>
        <div className="stack">
          {match && <JobMatch match={match} />}
          {result.skill_validation_details && <Skills details={result.skill_validation_details} />}
        </div>
      </div>
    </>
  );
}

export default function Results() {
  const { id } = useParams();
  const state = useLoad(() => api.analysis(id), [id]);
  return <Loaded state={state}>{(record) => <Report record={record} />}</Loaded>;
}
