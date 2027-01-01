import { useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight, BriefcaseBusiness, ChartColumnIncreasing, CircleCheck, CircleMinus, Download, Eye, FileText, Folder,
  History, Lightbulb, RefreshCw, Rocket, Star, Trophy, Zap,
} from "lucide-react";
import { api } from "../api.js";
import { HeroArt, Robot } from "../art.jsx";
import { CountUp, DeleteButton, ErrorNote, formatDay, Loaded, PARTS, rank, ResumeUpload, rerunLink, round, ScoreBadge, useAction, useLoad } from "../ui.jsx";
import { useAnalysis } from "../useAnalysis.jsx";

async function loadDashboard() {
  const [resumes, jobs, history] = await Promise.all([api.resumes(), api.jobs(), api.history()]);
  const latest = history.length ? await api.analysis(history[0].id) : null;
  return { resumes, jobs, history, latest };
}

const Card = ({ icon: Icon, title, more, moreLabel = "View All", className = "", children }) => (
  <section className={`card ${className}`}>
    <div className="card-head">
      <Icon /><h2>{title}</h2>
      {more && <Link to={more} aria-label={`${moreLabel}: ${title}`}>{moreLabel} <ArrowRight /></Link>}
    </div>
    {children}
  </section>
);

function Stats({ resumes, jobs, history }) {
  const average = history.length ? history.reduce((sum, a) => sum + a.ats_score, 0) / history.length : null;
  const stats = [
    ["Saved Resumes", resumes.length, FileText, "blue"],
    ["Saved JDs", jobs.length, BriefcaseBusiness, "violet"],
    ["Total Analyses", history.length, ChartColumnIncreasing, "violet"],
    ["Avg. ATS Score", average, Trophy, "amber"],
  ];
  return (
    <div className="stats">
      {stats.map(([label, value, Icon, tone], i) => (
        <div key={label} className="stat" style={{ "--i": i }}>
          <span className={`stat-icon tone-${tone}`}><Icon /></span>
          <p>{value === null ? "–" : <><CountUp target={round(value)} />{i === 3 && "%"}</>}</p>
          <span>{label}</span>
        </div>
      ))}
    </div>
  );
}

function QuickAnalysis({ resumes, jobs, reload, analysis }) {
  const [resumeId, setResumeId] = useState("");
  const [choice, setChoice] = useState(jobs[0]?.id ?? "");
  const [text, setText] = useState("");
  const resume = resumes.find((r) => r.id === resumeId) ?? resumes[0];
  const jobId = jobs.some((j) => j.id === choice) ? choice : "";
  const ready = resume && (jobId || choice === "none" || (choice === "new" && text.trim()));

  return (
    <Card icon={Zap} title="Quick Analysis" className="quick">
      <p className="muted">Upload or select a resume and choose a job description</p>
      <div className="quick-body">
        <ResumeUpload onUploaded={async (r) => { await reload(); setResumeId(r.resume_id); }} />
        <span className="or"><b>OR</b></span>
        <div className="quick-fields">
          <label>
            Select Saved Resume
            <select value={resume?.id ?? ""} disabled={!resumes.length} onChange={(e) => setResumeId(e.target.value)}>
              {!resumes.length && <option value="">No saved resumes yet</option>}
              {resumes.map((r) => <option key={r.id} value={r.id}>{r.filename}</option>)}
            </select>
          </label>
          <label>
            Select Job Description
            <select value={jobId || choice} onChange={(e) => setChoice(e.target.value)}>
              <option value="" disabled>Choose an existing JD or enter new…</option>
              {jobs.map((j) => <option key={j.id} value={j.id}>{j.job_title}{j.company && ` – ${j.company}`}</option>)}
              <option value="new">Enter a new job description…</option>
              <option value="none">No job description</option>
            </select>
          </label>
          {choice === "new" && (
            <textarea rows={4} autoFocus value={text} onChange={(e) => setText(e.target.value)} aria-label="New job description" placeholder="Paste the full job posting" />
          )}
        </div>
      </div>
      <ErrorNote>{analysis.error}</ErrorNote>
      <button
        className="button button-primary" disabled={!ready || analysis.busy}
        onClick={() => analysis.run({ resume, jobId, jobText: choice === "new" ? text : "" })}
      >
        Analyze Resume <ArrowRight />
      </button>
    </Card>
  );
}

function Donut({ value }) {
  return (
    <div className="donut">
      <svg viewBox="0 0 120 120" aria-hidden="true">
        <defs><linearGradient id="donut-g"><stop stopColor="#5b21b6" /><stop offset="1" stopColor="#8b5cf6" /></linearGradient></defs>
        <circle cx="60" cy="60" r="52" pathLength="100" />
        <circle className="donut-value" cx="60" cy="60" r="52" pathLength="100" style={{ "--gap": 100 - value }} />
      </svg>
      <p><b><CountUp target={round(value)} />%</b>ATS Score</p>
    </div>
  );
}

function Latest({ latest }) {
  const result = latest.analysis_result;
  const rows = PARTS.map(([key, label, max]) => [
    label,
    // Keywords can only be scored against a job description.
    key === "keywords" && !result.jd_match_analysis ? null : (result.component_scores[key] / max) * 100,
    100,
  ]);
  rows.push(["Skill Validation", result.component_scores.skill_validation, 15]);
  // Same cut-off as the strongest assessment text from the backend.
  const good = result.ats_score >= 85;
  return (
    <Card icon={ChartColumnIncreasing} title="Your Latest Analysis" more={`/analysis/${latest.id}`} moreLabel="View Details">
      <div className="latest">
        <Donut value={result.ats_score} />
        <ul className="parts">
          {rows.map(([label, value, max]) => {
            const strong = value !== null && value / max >= 0.75;
            return (
              <li key={label} className={strong ? "is-strong" : "is-weak"}>
                {strong ? <CircleCheck aria-label="Strong" /> : <CircleMinus aria-label="Needs work" />}
                {label}
                <span>{value === null ? "Not scored" : <><b>{round(value)}</b> / {max}</>}</span>
              </li>
            );
          })}
        </ul>
      </div>
      <div className={`verdict${good ? "" : " is-weak"}`}>
        {good ? <CircleCheck /> : <Rocket />}
        <p><b>{good ? "Great Job!" : "Room to grow"}</b>{result.issues_summary?.overall_assessment}</p>
      </div>
    </Card>
  );
}

function Insights({ result }) {
  const [tab, setTab] = useState("Strengths");
  const issues = [...(result.detailed_feedback ?? [])].sort((a, b) => rank(a) - rank(b));
  const tabs = {
    Strengths: result.strengths ?? [],
    "Areas to Improve": issues.map((i) => i.issue_title),
    Suggestions: issues.flatMap((i) => i.action_items ?? []),
  };
  const tip = issues[0]?.action_items?.[0];
  return (
    <Card icon={Lightbulb} title="Resume Insights" className="insights">
      <div className="tabs" role="group" aria-label="Insight type">
        {Object.keys(tabs).map((name) => (
          <button key={name} aria-pressed={tab === name} onClick={() => setTab(name)}>{name}</button>
        ))}
      </div>
      <ul className="checks" key={tab}>
        {tabs[tab].length === 0 && <li>Nothing here. Nice work!</li>}
        {tabs[tab].slice(0, 5).map((text, i) => <li key={text} style={{ "--i": i }}><CircleCheck />{text}</li>)}
      </ul>
      {tip && <p className="tip"><Rocket /><span><b>Tip:</b> {tip}</span></p>}
    </Card>
  );
}

function TopSkills({ result }) {
  const skills = (result.skill_validation_details?.validated ?? [])
    .map((s) => ({ name: s.skill, places: new Set(s.evidence.map((e) => e.name)).size }))
    .sort((a, b) => b.places - a.places).slice(0, 5);
  const most = skills[0]?.places ?? 1;
  return (
    <Card icon={Star} title="Top Skills" className="skills">
      <p className="muted">Jobs and projects that show each skill</p>
      {skills.length === 0 && <p>No skills are backed up by a job or project yet.</p>}
      {skills.map(({ name, places }, i) => (
        <div key={name} className="skill" style={{ "--i": i }}>
          <span>{name}</span><b>{places}</b>
          <div className="meter-track"><div style={{ width: `${(places / most) * 100}%` }} /></div>
        </div>
      ))}
    </Card>
  );
}

function SavedItem({ icon: Icon, title, note, children }) {
  return (
    <div className="saved">
      <span className="saved-icon"><Icon /></span>
      <div><b>{title}</b><small>{note}</small></div>
      {children}
    </div>
  );
}

function RecentHistory({ history }) {
  const report = useAction(api.downloadReport);
  return (
    <Card icon={History} title="Recent Analysis History" more="/history">
      {history.length === 0 ? <p className="muted">Your finished analyses will show up here.</p> : (
        <div className="table-wrap">
          <table className="striped">
            <thead><tr><th>#</th><th>Resume</th><th>Job Title</th><th>Company</th><th>ATS Score</th><th>Date</th><th>Actions</th></tr></thead>
            <tbody>
              {history.slice(0, 3).map((a, i) => (
                <tr key={a.id} style={{ "--i": i }}>
                  <td>{i + 1}</td><td className="clip" title={a.filename}>{a.filename}</td>
                  <td>{a.job_description_id ? a.job_title : "–"}</td>
                  <td>{(a.job_description_id && a.company) || "–"}</td>
                  <td><ScoreBadge score={a.ats_score} /></td><td className="nowrap">{formatDay(a.created_at)}</td>
                  <td className="nowrap">
                    <Link className="icon-button" to={`/analysis/${a.id}`} aria-label={`View analysis ${i + 1}`} title="View"><Eye /></Link>
                    <Link className="icon-button" to={rerunLink(a)} aria-label={`Analyze again ${i + 1}`} title="Analyze again"><RefreshCw /></Link>
                    <button className="icon-button" disabled={report.busy} onClick={() => report.run(a.id)} aria-label={`Download report ${i + 1}`} title="Download report"><Download /></button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <ErrorNote>{report.error}</ErrorNote>
    </Card>
  );
}

function Board({ data, reload, analysis }) {
  const { resumes, jobs, latest } = data;
  const download = useAction(api.downloadResume);
  const result = latest?.analysis_result;
  return (
    <div className="board">
      <div className="board-col">
        <QuickAnalysis resumes={resumes} jobs={jobs} reload={reload} analysis={analysis} />
        <div className="pair">
          <Card icon={Folder} title="My Saved Resumes" more="/resumes">
            {resumes.length === 0 && <p className="muted">Upload a resume to save it here.</p>}
            {resumes.slice(0, 1).map((r) => (
              <SavedItem key={r.id} icon={FileText} title={r.filename} note={`Uploaded on ${formatDay(r.uploaded_at)}`}>
                <button className="icon-button" aria-label={`Download ${r.filename}`} title="Download" onClick={() => download.run(r)}><Download /></button>
                <DeleteButton icon label={r.filename} onDelete={async () => { await api.deleteResume(r.id); await reload(); }} />
              </SavedItem>
            ))}
            <ErrorNote>{download.error}</ErrorNote>
          </Card>
          <Card icon={BriefcaseBusiness} title="My Job Descriptions" more="/jobs">
            {jobs.length === 0 && <p className="muted">Save a job to reuse it here.</p>}
            {jobs.slice(0, 1).map((j) => (
              <SavedItem key={j.id} icon={BriefcaseBusiness} title={j.job_title} note={[j.company, formatDay(j.created_at)].filter(Boolean).join(" • ")}>
                <Link className="icon-button" to="/jobs" aria-label={`View ${j.job_title}`} title="View"><Eye /></Link>
                <DeleteButton icon label={j.job_title} onDelete={async () => { await api.deleteJob(j.id); await reload(); }} />
              </SavedItem>
            ))}
          </Card>
        </div>
        <RecentHistory history={data.history} />
      </div>

      <div className="board-col">
        {latest ? <Latest key={latest.id} latest={latest} /> : (
          <Card icon={ChartColumnIncreasing} title="Your Latest Analysis">
            <p className="muted">Run your first analysis to see your score, strengths and fixes here.</p>
          </Card>
        )}
        <div className="pair pair-wide">
          {result && <Insights result={result} />}
          <div className="board-col">
            {result && <TopSkills result={result} />}
            <section className="card help">
              <div><h2>Need Help?</h2><p>See how scoring works and how to raise your score.</p><Link className="button" to="/help">View Help <ArrowRight /></Link></div>
              <Robot />
            </section>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function Dashboard({ name }) {
  const state = useLoad(loadDashboard);
  const analysis = useAnalysis();
  if (analysis.thinking) return analysis.thinking;
  return (
    <>
      <div className="top-row">
        <section className="hero">
          <div>
            <h1>Welcome back, {name.split(" ")[0]}! <span className="wave" aria-hidden="true">👋</span></h1>
            <p>Analyze your resume against job descriptions and get detailed insights to boost your chances of getting hired.</p>
            <Link className="button button-primary" to="/new">Start New Analysis <ArrowRight /></Link>
          </div>
          <HeroArt />
        </section>
        {state.data && <Stats {...state.data} />}
      </div>
      <Loaded state={state}>{(data) => <Board data={data} reload={state.reload} analysis={analysis} />}</Loaded>
    </>
  );
}
