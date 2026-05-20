"""Custom MCP server — generates a structured HTML medical triage report."""

import json
from datetime import datetime

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Medical Report Generator")


def _urgency_badge(synthesis: str) -> str:
    text = synthesis.upper()
    if "EMERGENCY" in text:
        return '<span class="badge badge-emergency">EMERGENCY</span>'
    if "URGENT" in text:
        return '<span class="badge badge-urgent">URGENT</span>'
    return '<span class="badge badge-routine">ROUTINE</span>'


def _render_qa_rows(qa_pairs: list[dict]) -> str:
    rows = []
    for i, qa in enumerate(qa_pairs, 1):
        rows.append(
            f"<tr>"
            f'<td class="q-num">Q{i}</td>'
            f'<td class="q-text">{qa.get("question", "")}</td>'
            f'<td class="a-text">{qa.get("answer", "")}</td>'
            f"</tr>"
        )
    return "\n".join(rows)


def _synthesis_to_html(synthesis: str) -> str:
    lines = synthesis.strip().splitlines()
    html_lines = []
    for line in lines:
        line = line.strip()
        if not line or line.startswith("---") or line.startswith("*Preliminary"):
            continue
        if line.startswith("**") and "**:" in line:
            label, _, value = line.partition("**:")
            label = label.lstrip("*").strip()
            value = value.strip()
            html_lines.append(
                f'<div class="synthesis-row">'
                f'<span class="s-label">{label}</span>'
                f'<span class="s-value">{value}</span>'
                f"</div>"
            )
        else:
            html_lines.append(f"<p>{line}</p>")
    return "\n".join(html_lines)


def _interim_to_html(interim_care: str) -> str:
    lines = interim_care.strip().splitlines()
    items = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        # strip leading numbering like "1.", "2."
        if line[0].isdigit() and line[1:3] in (". ", ") "):
            line = line[2:].strip()
        items.append(f"<li>{line}</li>")
    return "<ol>\n" + "\n".join(items) + "\n</ol>"


@mcp.tool()
def generate_html_report(
    synthesis: str,
    qa_pairs_json: str,
    interim_care: str,
    physician_notes: str,
    physician_approved: bool,
) -> str:
    """
    Generate a structured HTML medical triage report.

    Args:
        synthesis: The clinical synthesis text produced by the diagnostic agent.
        qa_pairs_json: JSON array of {question, answer} objects from the interview.
        interim_care: Interim care recommendations from the diagnostic agent.
        physician_notes: Physician review notes or "Approved without modifications."
        physician_approved: True if the physician approved without changes.
    """
    try:
        qa_pairs: list[dict] = json.loads(qa_pairs_json)
    except json.JSONDecodeError:
        qa_pairs = []

    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    urgency_badge = _urgency_badge(synthesis)
    physician_status = (
        '<span class="approved">✔ Approved by physician</span>'
        if physician_approved
        else '<span class="reviewed">Reviewed with notes</span>'
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Clinical Triage Report</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: "Segoe UI", system-ui, sans-serif;
      background: #f0f2f5;
      color: #1a1a2e;
      line-height: 1.6;
    }}
    .report {{
      max-width: 860px;
      margin: 40px auto;
      background: #fff;
      border-radius: 12px;
      box-shadow: 0 4px 24px rgba(0,0,0,.10);
      overflow: hidden;
    }}
    header {{
      background: linear-gradient(135deg, #1e3a5f 0%, #2d6a9f 100%);
      color: #fff;
      padding: 36px 40px 28px;
    }}
    header h1 {{ font-size: 1.75rem; font-weight: 700; letter-spacing: -.5px; }}
    header .meta {{ margin-top: 8px; font-size: .85rem; opacity: .8; }}
    .disclaimer {{
      margin-top: 14px;
      background: rgba(255,255,255,.15);
      border-left: 3px solid #ffcc00;
      padding: 8px 14px;
      font-size: .8rem;
      border-radius: 0 6px 6px 0;
    }}
    .badge {{
      display: inline-block;
      padding: 3px 10px;
      border-radius: 20px;
      font-size: .75rem;
      font-weight: 700;
      letter-spacing: .5px;
      text-transform: uppercase;
    }}
    .badge-emergency {{ background: #ff4444; color: #fff; }}
    .badge-urgent {{ background: #ff8800; color: #fff; }}
    .badge-routine {{ background: #22bb55; color: #fff; }}
    section {{ padding: 28px 40px; border-bottom: 1px solid #eef0f4; }}
    section:last-child {{ border-bottom: none; }}
    h2 {{
      font-size: 1rem;
      text-transform: uppercase;
      letter-spacing: .8px;
      color: #2d6a9f;
      margin-bottom: 16px;
      display: flex;
      align-items: center;
      gap: 10px;
    }}
    h2 .icon {{ font-size: 1.1rem; }}
    /* Q&A table */
    table {{ width: 100%; border-collapse: collapse; font-size: .9rem; }}
    th {{
      background: #f7f9fc;
      color: #555;
      font-weight: 600;
      text-align: left;
      padding: 8px 12px;
      border-bottom: 2px solid #dde3ee;
    }}
    td {{ padding: 10px 12px; border-bottom: 1px solid #eef0f4; vertical-align: top; }}
    .q-num {{ width: 36px; color: #2d6a9f; font-weight: 700; }}
    .q-text {{ width: 46%; color: #333; }}
    .a-text {{ color: #555; font-style: italic; }}
    /* Synthesis */
    .synthesis-row {{
      display: flex;
      gap: 12px;
      padding: 7px 0;
      border-bottom: 1px solid #f0f2f5;
    }}
    .synthesis-row:last-child {{ border-bottom: none; }}
    .s-label {{
      min-width: 200px;
      font-weight: 600;
      color: #2d6a9f;
      font-size: .88rem;
    }}
    .s-value {{ color: #333; font-size: .9rem; }}
    /* Interim care */
    ol {{ padding-left: 20px; }}
    ol li {{ padding: 4px 0; color: #444; font-size: .9rem; }}
    /* Physician */
    .physician-box {{
      background: #f7f9fc;
      border-left: 4px solid #2d6a9f;
      border-radius: 0 8px 8px 0;
      padding: 14px 18px;
      font-size: .9rem;
    }}
    .approved {{ color: #22bb55; font-weight: 600; }}
    .reviewed {{ color: #ff8800; font-weight: 600; }}
    footer {{
      padding: 20px 40px;
      background: #f7f9fc;
      font-size: .78rem;
      color: #888;
      text-align: center;
    }}
  </style>
</head>
<body>
<div class="report">

  <header>
    <h1>Clinical Triage Report &nbsp; {urgency_badge}</h1>
    <p class="meta">Generated: {generated_at} &nbsp;|&nbsp; Multi-Agent Triage System</p>
    <div class="disclaimer">
      ⚠ Preliminary AI-assisted triage only — does not replace clinical examination or professional diagnosis.
    </div>
  </header>

  <section>
    <h2><span class="icon">💬</span> Diagnostic Interview</h2>
    <table>
      <thead>
        <tr>
          <th>#</th>
          <th>Question</th>
          <th>Patient Answer</th>
        </tr>
      </thead>
      <tbody>
        {_render_qa_rows(qa_pairs)}
      </tbody>
    </table>
  </section>

  <section>
    <h2><span class="icon">🩺</span> Clinical Synthesis</h2>
    {_synthesis_to_html(synthesis)}
  </section>

  <section>
    <h2><span class="icon">💊</span> Interim Care Recommendations</h2>
    {_interim_to_html(interim_care)}
  </section>

  <section>
    <h2><span class="icon">👨‍⚕️</span> Physician Review &nbsp; {physician_status}</h2>
    <div class="physician-box">
      {physician_notes or "No notes provided."}
    </div>
  </section>

  <footer>
    This report was generated by an AI-assisted triage system and reviewed by a licensed physician.
    It is intended as a preliminary summary only. Always follow the advice of your healthcare provider.
  </footer>

</div>
</body>
</html>"""

    return html


if __name__ == "__main__":
    mcp.run()
