// Thin client over the FastAPI triage backend.
// Requests go through the Vite dev proxy (/api -> http://localhost:8001).

const BASE = "/api";

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body && body.detail) detail = body.detail;
    } catch {
      /* non-JSON error body */
    }
    throw new Error(detail);
  }

  return res.json();
}

export function createSession() {
  return request("/sessions/start", { method: "POST" });
}

export function startConsultation(threadId) {
  return request("/consultation/start", {
    method: "POST",
    body: JSON.stringify({ thread_id: threadId }),
  });
}

export function resumeConsultation(threadId, answer) {
  return request("/consultation/resume", {
    method: "POST",
    body: JSON.stringify({ thread_id: threadId, answer }),
  });
}

export function getStatus(threadId) {
  return request(`/consultation/${threadId}`);
}

// The report endpoint returns raw HTML, not JSON.
export async function getReportHtml(threadId) {
  const res = await fetch(`${BASE}/consultation/${threadId}/report`);
  if (!res.ok) throw new Error(`Could not load report (${res.status})`);
  return res.text();
}

export function reportUrl(threadId) {
  return `${BASE}/consultation/${threadId}/report`;
}
