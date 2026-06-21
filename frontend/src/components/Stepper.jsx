const STEPS = [
  { key: "interview", label: "Interview" },
  { key: "physician", label: "Physician review" },
  { key: "report", label: "Report" },
];

export default function Stepper({ phase }) {
  const activeIndex = STEPS.findIndex((s) => s.key === phase);

  return (
    <ol className="stepper">
      {STEPS.map((step, i) => {
        const state =
          i < activeIndex ? "done" : i === activeIndex ? "active" : "todo";
        return (
          <li key={step.key} className={`stepper__item is-${state}`}>
            <span className="stepper__dot">
              {state === "done" ? (
                <svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true">
                  <path
                    d="M3 8.5 6.5 12 13 4.5"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
              ) : (
                <span>{i + 1}</span>
              )}
            </span>
            <span className="stepper__label">{step.label}</span>
            {i < STEPS.length - 1 && <span className="stepper__line" />}
          </li>
        );
      })}
    </ol>
  );
}
