export const SESSION_KEY = "ats.session";

// Kept in localStorage so the user stays signed in across tabs and restarts.
const readSession = () => {
  try { return JSON.parse(localStorage.getItem(SESSION_KEY)) ?? {}; } catch { return {}; }
};

export const session = {
  get token() { return readSession().token; },
  get refreshToken() { return readSession().refreshToken; },
  get email() { return readSession().email; },
  save(result, email) {
    localStorage.setItem(SESSION_KEY, JSON.stringify({
      token: result.access_token, refreshToken: result.refresh_token, email,
    }));
  },
  clear() { localStorage.removeItem(SESSION_KEY); },
};

/**
 * Replace an expired token. Returns true when a newer one is ready to use, or
 * false when the user has to sign in again.
 */
function renewSession(expiredToken) {
  const renew = async () => {
    // Another request or tab may have renewed it, or the user signed out.
    if (session.token !== expiredToken) return Boolean(session.token);
    const { refreshToken, email } = session;
    const response = refreshToken && await fetch("/api/auth/refresh", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (response && !response.ok && response.status !== 401) {
      // The server is struggling. Keep the session so the user can try again.
      throw new Error(errorMessage(await response.json().catch(() => null), response.status));
    }
    const result = response && response.ok && await response.json();
    // Don't bring back a session the user signed out of in the meantime.
    if (session.token !== expiredToken) return Boolean(session.token);
    if (result) {
      session.save(result, email);
      return true;
    }
    session.clear();
    window.dispatchEvent(new Event("session-expired"));
    return false;
  };
  // One renewal at a time across all tabs: a refresh token only works once.
  return navigator.locks ? navigator.locks.request("ats-renew", renew) : renew();
}

function errorMessage(body, status) {
  if (typeof body?.detail === "string") return body.detail;
  // FastAPI validation errors arrive as a list.
  if (Array.isArray(body?.detail)) {
    return body.detail.map((d) => `${d.loc?.at(-1)}: ${d.msg}`).join(". ");
  }
  return status >= 502
    ? "Can't reach the server. Check that the backend is running."
    : `The request failed (${status}).`;
}

async function send(path, options = {}, renewed = false) {
  const { method = "GET", json, form, signal, token = session.token } = options;
  const headers = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (json) headers["Content-Type"] = "application/json";

  let response;
  try {
    response = await fetch(`/api${path}`, {
      method, headers, signal, body: json ? JSON.stringify(json) : form,
    });
  } catch (e) {
    if (e.name === "AbortError") throw e;
    throw new Error("Can't reach the server. Check your connection.");
  }

  if (!response.ok) {
    if (response.status === 401 && token && !renewed && !path.startsWith("/auth/")) {
      if (await renewSession(token)) return send(path, options, true);
    }
    const body = await response.json().catch(() => null);
    throw Object.assign(new Error(errorMessage(body, response.status)), { status: response.status });
  }
  return response;
}

const request = (path, options) => send(path, options).then((r) => r.json());

/** Yields each line of a newline-delimited JSON response as it arrives. */
async function* readLines(response) {
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) return;
    buffer += value;
    const lines = buffer.split("\n");
    buffer = lines.pop();
    for (const line of lines) yield JSON.parse(line);
  }
}

/** Runs an analysis, awaiting onProgress(step, detail) as each step finishes. */
async function analyse(body, { onProgress, signal }) {
  let response;
  try {
    response = await send("/analysis/run/stream", { method: "POST", json: body, signal });
  } catch (e) {
    // A backend started before progress streaming was added.
    if (e.status !== 404) throw e;
    return (await send("/analysis/run", { method: "POST", json: body, signal })).json();
  }
  for await (const event of readLines(response)) {
    if (event.type === "error") throw new Error(event.detail);
    if (event.type === "result") return event;
    await onProgress(event.step, event.detail);
  }
  throw new Error("The analysis stopped unexpectedly. Try again.");
}

async function download(path, filename) {
  const url = URL.createObjectURL(await (await send(path)).blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export const api = {
  status: () => request("/status"),
  login: (email, password) => request("/auth/login", { method: "POST", token: "", json: { email, password } }),
  signup: (email, password) => request("/auth/signup", { method: "POST", token: "", json: { email, password } }),
  logout: () => request("/auth/logout", { method: "POST" }),

  resumes: () => request("/resume/list").then((r) => r.data),
  uploadResume: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/resume/upload", { method: "POST", form }).then((r) => r.data);
  },
  downloadResume: (resume) => download(`/resume/${resume.id}/download`, resume.filename),
  deleteResume: (id) => request(`/resume/${id}`, { method: "DELETE" }),

  jobs: () => request("/jd/list").then((r) => r.data),
  saveJob: (job) => request("/jd/save", { method: "POST", json: job }),
  deleteJob: (id) => request(`/jd/${id}`, { method: "DELETE" }),

  analyse,
  history: () => request("/history/list").then((r) => r.history),
  analysis: (id) => request(`/history/${id}`).then((r) => r.analysis),
  deleteAnalysis: (id) => request(`/history/${id}`, { method: "DELETE" }),
  downloadReport: (id) => download(`/history/${id}/report`, "ATS_Report.pdf"),
};
