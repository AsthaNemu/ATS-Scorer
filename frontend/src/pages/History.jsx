import { Link } from "react-router-dom";
import { api } from "../api.js";
import { DeleteButton, formatDate, Loaded, rerunLink, ScoreBadge, useLoad } from "../ui.jsx";

export default function History() {
  const state = useLoad(api.history);
  return (
    <>
      <h1>Analysis History</h1>
      <Loaded state={state}>
        {(list) => list.length === 0 ? (
          <p>No analyses yet. <Link to="/new">Analyze a resume</Link> to see it here.</p>
        ) : (
          <div className="panel table-wrap">
            <table>
              <thead>
                <tr><th>Resume</th><th>Job</th><th className="num">Score</th><th className="num">Job match</th><th>Date</th><th /></tr>
              </thead>
              <tbody>
                {list.map((a) => (
                  <tr key={a.id}>
                    <td><Link to={`/analysis/${a.id}`}>{a.filename}</Link></td>
                    <td>{a.job_description_id ? a.job_title : "–"}</td>
                    <td className="num"><ScoreBadge score={a.ats_score} /></td>
                    <td className="num">{a.keyword_match ? `${Math.round(a.keyword_match)}%` : "–"}</td>
                    <td>{formatDate(a.created_at)}</td>
                    <td className="row-actions">
                      <Link className="button button-quiet" to={rerunLink(a)} aria-label={`Analyze ${a.filename} again`}>Analyze again</Link>
                      <DeleteButton label={`analysis of ${a.filename}`} onDelete={async () => { await api.deleteAnalysis(a.id); await state.reload(); }} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Loaded>
    </>
  );
}
