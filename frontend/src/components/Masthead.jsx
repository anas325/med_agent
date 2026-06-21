export default function Masthead() {
  return (
    <header className="masthead">
      <div className="masthead__brand">
        <span className="mark" aria-hidden="true">
          <svg viewBox="0 0 32 32" width="26" height="26">
            <path
              d="M16 3 C9 3 4 8 4 15 c0 8 7 12 12 14 c5-2 12-6 12-14 C28 8 23 3 16 3 Z"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.6"
            />
            <path
              d="M9 16 h3 l2-4 3 8 2-4 h3"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.6"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </span>
        <div className="masthead__title">
          <span className="masthead__name">Méridian</span>
          <span className="masthead__sub">Clinical Triage</span>
        </div>
      </div>
      <div className="masthead__meta">Human-in-the-loop assessment</div>
    </header>
  );
}
