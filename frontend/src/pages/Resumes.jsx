import { api } from "../api.js";
import { DeleteButton, ErrorNote, formatDate, Loaded, ResumeUpload, useAction, useLoad } from "../ui.jsx";

export default function Resumes() {
  const state = useLoad(api.resumes);
  const download = useAction(api.downloadResume);
  return (
    <>
      <h1>My Resumes</h1>
      <ResumeUpload onUploaded={state.reload} />
      <ErrorNote>{download.error}</ErrorNote>
      <Loaded state={state}>
        {(list) => list.length > 0 && (
          <div className="panel table-wrap">
            <table>
              <thead><tr><th>File</th><th>Uploaded</th><th /></tr></thead>
              <tbody>
                {list.map((r) => (
                  <tr key={r.id}>
                    <td>{r.filename}</td>
                    <td>{formatDate(r.uploaded_at)}</td>
                    <td className="row-actions">
                      <button className="button button-quiet" aria-label={`Download ${r.filename}`} disabled={download.busy} onClick={() => download.run(r)}>
                        Download
                      </button>
                      <DeleteButton label={r.filename} onDelete={async () => { await api.deleteResume(r.id); await state.reload(); }} />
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
