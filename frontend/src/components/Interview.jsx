import { useEffect, useRef, useState } from "react";

export default function Interview({
  transcript,
  question,
  questionNumber,
  total,
  busy,
  onSubmit,
}) {
  const [draft, setDraft] = useState("");
  const threadRef = useRef(null);
  const inputRef = useRef(null);

  // Keep the latest exchange in view and refocus the input on each new question.
  useEffect(() => {
    if (threadRef.current) {
      threadRef.current.scrollTop = threadRef.current.scrollHeight;
    }
  }, [transcript, question]);

  useEffect(() => {
    if (!busy && question && inputRef.current) inputRef.current.focus();
  }, [busy, question]);

  const send = () => {
    const value = draft.trim();
    if (!value || busy) return;
    onSubmit(value);
    setDraft("");
  };

  const onKeyDown = (e) => {
    if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
      e.preventDefault();
      send();
    }
  };

  const answered = transcript.length;
  const progress = Math.min(answered / total, 1);

  return (
    <section className="interview card">
      <div className="interview__head">
        <div>
          <h2>Diagnostic interview</h2>
          <p className="muted">
            Question {Math.min(questionNumber || answered + 1, total)} of {total}
          </p>
        </div>
        <div className="progress" aria-hidden="true">
          <span className="progress__bar" style={{ width: `${progress * 100}%` }} />
        </div>
      </div>

      <div className="thread" ref={threadRef}>
        {transcript.map((qa, i) => (
          <div className="exchange" key={i}>
            <div className="bubble bubble--clinician">
              <span className="bubble__who">Triage assistant</span>
              <p>{qa.question}</p>
            </div>
            <div className="bubble bubble--patient">
              <span className="bubble__who">You</span>
              <p>{qa.answer}</p>
            </div>
          </div>
        ))}

        {question && (
          <div className="exchange">
            <div className="bubble bubble--clinician bubble--current">
              <span className="bubble__who">Triage assistant</span>
              <p>{question}</p>
            </div>
          </div>
        )}

        {busy && (
          <div className="typing" aria-live="polite">
            <span></span>
            <span></span>
            <span></span>
          </div>
        )}
      </div>

      <div className="composer">
        <textarea
          ref={inputRef}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={onKeyDown}
          placeholder="Type your answer…"
          rows={3}
          disabled={busy || !question}
        />
        <div className="composer__row">
          <span className="composer__hint">Press ⌘ / Ctrl + Enter to send</span>
          <button
            className="btn btn--primary"
            onClick={send}
            disabled={busy || !draft.trim() || !question}
          >
            Send answer
          </button>
        </div>
      </div>
    </section>
  );
}
