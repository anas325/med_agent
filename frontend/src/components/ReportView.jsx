import { useEffect, useState } from "react";
import { getReportHtml, reportUrl } from "../api.js";

export default function ReportView({ threadId }) {
  const [html, setHtml] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    getReportHtml(threadId)
      .then((text) => {
        if (!cancelled) setHtml(text);
      })
      .catch((e) => {
        if (!cancelled) setError(e.message);
      });
    return () => {
      cancelled = true;
    };
  }, [threadId]);

  return (
    <section className="report">
      <div className="report__head">
        <div>
          <p className="eyebrow eyebrow--ok">Assessment complete</p>
          <h2>Your triage report</h2>
          <p className="muted">
            Reviewed and validated. Save or print a copy for your records or your
            clinician.
          </p>
        </div>
        <div className="report__actions">
          <a
            className="btn btn--ghost"
            href={reportUrl(threadId)}
            target="_blank"
            rel="noreferrer"
          >
            Open in new tab
          </a>
          <button
            className="btn btn--primary"
            onClick={() => window.location.reload()}
          >
            New consultation
          </button>
        </div>
      </div>

      <div className="report__frame card">
        {error && (
          <div className="banner banner--error">Could not load report: {error}</div>
        )}
        {!error && html === null && (
          <div className="report__loading">Loading report…</div>
        )}
        {!error && html !== null && (
          <iframe
            title="Triage report"
            srcDoc={html}
            className="report__iframe"
          />
        )}
      </div>
    </section>
  );
}
