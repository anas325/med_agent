import { useState } from "react";
import {
  parsePhysicianPrompt,
  parseSynthesisFields,
  renderLines,
  detectUrgency,
} from "../format.jsx";

export default function PhysicianReview({ prompt, busy, onSubmit }) {
  const [notes, setNotes] = useState("");
  const { synthesis, interimCare } = parsePhysicianPrompt(prompt);
  const fields = parseSynthesisFields(synthesis);
  const urgency = detectUrgency(synthesis);

  const approve = () => {
    if (busy) return;
    onSubmit("APPROVED");
  };

  const submitNotes = () => {
    const value = notes.trim();
    if (!value || busy) return;
    onSubmit(value);
  };

  return (
    <section className="review">
      <div className="review__intro">
        <h2>Physician review</h2>
        <p className="muted">
          A clinician validates the preliminary synthesis before the report is
          issued. Approve as-is, or record corrections and notes.
        </p>
      </div>

      <div className="review__grid">
        <article className="card panel">
          <header className="panel__head">
            <h3>Clinical synthesis</h3>
            {urgency && (
              <span className={`pill pill--${urgency}`}>{urgency}</span>
            )}
          </header>

          {fields ? (
            <dl className="fieldset">
              {fields.map((f, i) => (
                <div className="fieldset__row" key={i}>
                  <dt>{f.label}</dt>
                  <dd>{f.value || "—"}</dd>
                </div>
              ))}
            </dl>
          ) : (
            <div className="prose">{renderLines(synthesis)}</div>
          )}
        </article>

        <article className="card panel">
          <header className="panel__head">
            <h3>Interim care</h3>
          </header>
          <div className="prose prose--care">{renderLines(interimCare)}</div>
        </article>
      </div>

      <div className="card review__action">
        <div className="review__action-text">
          <h3>Your decision</h3>
          <p className="muted">
            Approving validates the synthesis without changes. Otherwise your
            notes are attached to the patient's report.
          </p>
        </div>
        <div className="review__action-controls">
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Clinical notes or corrections (optional)…"
            rows={3}
            disabled={busy}
          />
          <div className="review__buttons">
            <button
              className="btn btn--ghost"
              onClick={submitNotes}
              disabled={busy || !notes.trim()}
            >
              Submit with notes
            </button>
            <button
              className="btn btn--primary"
              onClick={approve}
              disabled={busy}
            >
              {busy ? "Submitting…" : "Approve synthesis"}
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}
