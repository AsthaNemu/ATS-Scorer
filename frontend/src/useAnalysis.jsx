import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "./api.js";
import Thinking from "./Thinking.jsx";
import { useAction } from "./ui.jsx";

// Steps can finish within milliseconds. Hold each one long enough to be read.
const STEP_MS = matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 650;
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/**
 * Runs an analysis and opens its results. While it runs, `thinking` is the
 * progress screen to show in place of the page.
 */
export function useAnalysis() {
  const navigate = useNavigate();
  const [running, setRunning] = useState(null);
  const controller = useRef(null);
  useEffect(() => () => controller.current?.abort(), []);

  const { run, busy, error } = useAction(async ({ resume, jobId, jobText }) => {
    const { signal } = (controller.current = new AbortController());
    const body = { resume_id: resume.id };
    if (jobId) body.job_description_id = jobId;
    else if (jobText) body.job_description = jobText;
    // `done` maps each finished step to what it found.
    setRunning({ filename: resume.filename, hasJob: Boolean(jobId || jobText), done: {} });
    try {
      let shownAt = Date.now();
      const result = await api.analyse(body, {
        signal,
        onProgress: async (step, detail) => {
          await wait(shownAt + STEP_MS - Date.now());
          signal.throwIfAborted();
          shownAt = Date.now();
          setRunning((r) => ({ ...r, done: { ...r.done, [step]: detail } }));
        },
      });
      await wait(STEP_MS);
      if (!signal.aborted) navigate(`/analysis/${result.analysis_id}`);
    } catch (e) {
      setRunning(null);
      if (!signal.aborted) throw e;
    }
  });

  const thinking = running && <Thinking {...running} onCancel={() => controller.current.abort()} />;
  return { run, busy, error, thinking };
}
