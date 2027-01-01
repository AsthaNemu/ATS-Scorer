import { Link } from "react-router-dom";
import { PARTS } from "../ui.jsx";

const ABOUT = {
  formatting: "Clear sections, standard headings and bullet points.",
  keywords: "How many of the job's keywords appear in your resume. Needs a job description.",
  content: "Action verbs, measurable results, and described jobs and projects.",
  ats_compatibility: "Whether software can read your resume without unusual characters or thin sections.",
};

export default function Help() {
  return (
    <>
      <h1>Help</h1>
      <div className="columns">
        <section className="panel">
          <h2>How your score works</h2>
          <p>The ATS score is out of 100 and adds up four parts:</p>
          <dl>{PARTS.map(([key, label, max]) => <div key={key}><dt>{label} <span className="muted">{max} points</span></dt><dd>{ABOUT[key]}</dd></div>)}</dl>
          <p className="note">Without a job description, keywords can't be scored, so the highest possible score is 75.</p>
        </section>
        <section className="panel">
          <h2>How to raise it</h2>
          <ul className="plain">
            <li>Use plain headings: Experience, Education, Skills, Projects.</li>
            <li>Start bullet points with verbs such as built, designed or improved.</li>
            <li>Add numbers: how many, how much, how fast.</li>
            <li>Show each important skill in a job or project.</li>
            <li>Use the job posting's own wording, but only for skills you have.</li>
          </ul>
          <h2>Common problems</h2>
          <ul className="plain">
            <li>Uploads must be PDF or DOCX, up to 5 MB.</li>
            <li>Scanned PDFs have no readable text. Export from your editor instead.</li>
            <li>If the PDF report isn't available, open the results and use Print.</li>
          </ul>
          <div><Link className="button button-primary" to="/new">Start New Analysis</Link></div>
        </section>
      </div>
    </>
  );
}
