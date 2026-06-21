import { useState, useCallback } from "react";
import {
  createSession,
  startConsultation,
  resumeConsultation,
} from "./api.js";
import Masthead from "./components/Masthead.jsx";
import Stepper from "./components/Stepper.jsx";
import Intro from "./components/Intro.jsx";
import Interview from "./components/Interview.jsx";
import PhysicianReview from "./components/PhysicianReview.jsx";
import ReportView from "./components/ReportView.jsx";

const PHASES = {
  INTRO: "intro",
  INTERVIEW: "interview",
  PHYSICIAN: "physician",
  REPORT: "report",
};

export default function App() {
  const [phase, setPhase] = useState(PHASES.INTRO);
  const [threadId, setThreadId] = useState(null);
  const [transcript, setTranscript] = useState([]); // [{question, answer}]
  const [question, setQuestion] = useState(null);
  const [questionNumber, setQuestionNumber] = useState(0);
  const [physicianPrompt, setPhysicianPrompt] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const applyStatus = useCallback((status) => {
    if (status.status === "awaiting_patient_answer") {
      setPhase(PHASES.INTERVIEW);
      setQuestion(status.prompt);
      setQuestionNumber(status.question_count || 0);
    } else if (status.status === "awaiting_physician_review") {
      setPhase(PHASES.PHYSICIAN);
      setPhysicianPrompt(status.prompt || "");
      setQuestion(null);
    } else if (status.status === "complete") {
      setPhase(PHASES.REPORT);
      setQuestion(null);
    }
  }, []);

  const begin = useCallback(async () => {
    setBusy(true);
    setError(null);
    try {
      const { thread_id } = await createSession();
      setThreadId(thread_id);
      const status = await startConsultation(thread_id);
      applyStatus(status);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }, [applyStatus]);

  const submitAnswer = useCallback(
    async (answer) => {
      if (!threadId) return;
      setBusy(true);
      setError(null);
      const asked = question;
      try {
        const status = await resumeConsultation(threadId, answer);
        setTranscript((prev) => [...prev, { question: asked, answer }]);
        applyStatus(status);
      } catch (e) {
        setError(e.message);
      } finally {
        setBusy(false);
      }
    },
    [threadId, question, applyStatus]
  );

  const submitReview = useCallback(
    async (input) => {
      if (!threadId) return;
      setBusy(true);
      setError(null);
      try {
        const status = await resumeConsultation(threadId, input);
        applyStatus(status);
      } catch (e) {
        setError(e.message);
      } finally {
        setBusy(false);
      }
    },
    [threadId, applyStatus]
  );

  return (
    <div className="app">
      <Masthead />

      <main className="stage">
        {phase !== PHASES.INTRO && <Stepper phase={phase} />}

        {error && (
          <div className="banner banner--error" role="alert">
            <span>{error}</span>
          </div>
        )}

        {phase === PHASES.INTRO && <Intro onBegin={begin} busy={busy} />}

        {phase === PHASES.INTERVIEW && (
          <Interview
            transcript={transcript}
            question={question}
            questionNumber={questionNumber}
            total={5}
            busy={busy}
            onSubmit={submitAnswer}
          />
        )}

        {phase === PHASES.PHYSICIAN && (
          <PhysicianReview
            prompt={physicianPrompt}
            busy={busy}
            onSubmit={submitReview}
          />
        )}

        {phase === PHASES.REPORT && <ReportView threadId={threadId} />}
      </main>

      <footer className="site-foot">
        <span>
          Méridian Clinical Triage — preliminary assessment only. Not a
          substitute for professional medical care.
        </span>
      </footer>
    </div>
  );
}
