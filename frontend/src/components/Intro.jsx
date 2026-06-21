export default function Intro({ onBegin, busy }) {
  return (
    <section className="intro">
      <div className="intro__lead">
        <p className="eyebrow">Guided clinical intake</p>
        <h1>
          A careful first conversation about
          <em> how you're feeling.</em>
        </h1>
        <p className="intro__body">
          Méridian walks you through a short, focused interview — five questions,
          in plain language. Your answers are synthesised into a preliminary
          clinical picture, reviewed by a physician, and turned into a structured
          report you can take with you.
        </p>
        <button className="btn btn--primary" onClick={onBegin} disabled={busy}>
          {busy ? "Preparing…" : "Begin consultation"}
        </button>
        <p className="intro__fineprint">
          Takes about three minutes. You can answer as briefly or as fully as you
          like.
        </p>
      </div>

      <aside className="intro__aside">
        <ul className="ladder">
          <li>
            <span className="ladder__num">01</span>
            <div>
              <h3>Tell us what's going on</h3>
              <p>Five questions that build on each answer — symptoms, timeline,
                 severity, and context.</p>
            </div>
          </li>
          <li>
            <span className="ladder__num">02</span>
            <div>
              <h3>A physician reviews</h3>
              <p>Nothing is finalised by the model alone. A clinician validates
                 the synthesis before it's issued.</p>
            </div>
          </li>
          <li>
            <span className="ladder__num">03</span>
            <div>
              <h3>Receive your report</h3>
              <p>A structured summary with an urgency level and safe interim
                 care guidance.</p>
            </div>
          </li>
        </ul>
      </aside>
    </section>
  );
}
