// Lightweight helpers for the LLM's lightly-marked-up text.
// We deliberately keep this tiny — just **bold** inline and paragraph/line breaks.

import { Fragment } from "react";

export function renderInline(text) {
  const parts = String(text).split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, i) => {
    const m = part.match(/^\*\*([^*]+)\*\*$/);
    if (m) return <strong key={i}>{m[1]}</strong>;
    return <Fragment key={i}>{part}</Fragment>;
  });
}

// Render a block of text as lines, each with inline formatting.
export function renderLines(text) {
  return String(text)
    .split("\n")
    .map((line) => line.trimEnd())
    .filter((line) => line.length > 0)
    .map((line, i) => <p key={i}>{renderInline(line)}</p>);
}

// Split the synthesis into "**Label**: value" fields where possible,
// falling back to plain lines. Returns [{ label, value }] | null.
export function parseSynthesisFields(text) {
  const lines = String(text)
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean);

  const fields = [];
  for (const line of lines) {
    const m = line.match(/^\*\*(.+?)\*\*\s*:?\s*(.*)$/);
    if (m) {
      fields.push({ label: m[1].replace(/:$/, ""), value: m[2] });
    } else if (fields.length) {
      // continuation of the previous field's value
      fields[fields.length - 1].value +=
        (fields[fields.length - 1].value ? " " : "") + line;
    }
  }
  return fields.length ? fields : null;
}

// Pull synthesis + interim care out of the physician-review prompt blob.
export function parsePhysicianPrompt(prompt) {
  const text = String(prompt || "");
  const synthMark = "CLINICAL SYNTHESIS";
  const careMark = "INTERIM CARE RECOMMENDATIONS";
  const tail = "Type APPROVED";

  const synthStart = text.indexOf(synthMark);
  const careStart = text.indexOf(careMark);
  const tailStart = text.indexOf(tail);

  const cleanup = (s) =>
    s
      .replace(/^[─\-—_\s]*$/gm, "") // drop divider rows
      .replace(/\(for physician review\)/i, "")
      .trim();

  if (synthStart === -1 || careStart === -1) {
    return { synthesis: text.trim(), interimCare: "" };
  }

  const synthesis = cleanup(
    text.slice(synthStart + synthMark.length, careStart)
  );
  const interimEnd = tailStart === -1 ? text.length : tailStart;
  const interimCare = cleanup(
    text.slice(careStart + careMark.length, interimEnd)
  );

  return { synthesis, interimCare };
}

export function detectUrgency(synthesis) {
  const m = String(synthesis).match(
    /urgency\s*level\s*:?\s*\**\s*(emergency|urgent|routine)/i
  );
  return m ? m[1].toLowerCase() : null;
}
