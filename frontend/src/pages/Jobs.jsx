import { useState } from "react";
import { api } from "../api.js";
import { DeleteButton, ErrorNote, Loaded, useAction, useLoad } from "../ui.jsx";

const EMPTY = { job_title: "", company: "", description: "" };

export default function Jobs() {
  const state = useLoad(api.jobs);
  const [form, setForm] = useState(EMPTY);
  const set = (field) => (e) => setForm({ ...form, [field]: e.target.value });
  const save = useAction(async () => {
    await api.saveJob(form);
    setForm(EMPTY);
    await state.reload();
  });

  return (
    <>
      <h1>My Job Descriptions</h1>
      <div className="columns">
        <form className="panel" onSubmit={(e) => { e.preventDefault(); save.run(); }}>
          <h2>Add a job</h2>
          <label>Job title<input required maxLength={200} value={form.job_title} onChange={set("job_title")} /></label>
          <label>Company (optional)<input maxLength={200} value={form.company} onChange={set("company")} /></label>
          <label>Description<textarea required rows={10} value={form.description} onChange={set("description")} /></label>
          <ErrorNote>{save.error}</ErrorNote>
          <button className="button button-primary" disabled={save.busy}>{save.busy ? "Saving…" : "Save job"}</button>
        </form>
        <section className="panel">
          <h2>Saved jobs</h2>
          <Loaded state={state}>
            {(list) => list.length === 0 ? (
              <p className="muted">Jobs you save can be reused for any resume.</p>
            ) : list.map((j) => (
              <details key={j.id} className="issue">
                <summary>{j.job_title}{j.company && <span className="muted"> at {j.company}</span>}</summary>
                <p className="pre">{j.description}</p>
                <DeleteButton label={j.job_title} onDelete={async () => { await api.deleteJob(j.id); await state.reload(); }} />
              </details>
            ))}
          </Loaded>
        </section>
      </div>
    </>
  );
}
