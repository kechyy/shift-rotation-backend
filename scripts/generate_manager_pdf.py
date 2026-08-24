"""Generate manager guide PDF + HTML (generic policy — any staff/residents).

Run from backend/:  poetry run python scripts/generate_manager_pdf.py

Outputs:
  docs/MANAGER_ROTA_GUIDE.pdf  — open in Preview (not inside Cursor)
  docs/MANAGER_ROTA_GUIDE.html — open in browser; Print → Save as PDF
"""

import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"
PDF_PATH = DOCS / "MANAGER_ROTA_GUIDE.pdf"
HTML_PATH = DOCS / "MANAGER_ROTA_GUIDE.html"

try:
    from fpdf import FPDF
except ImportError:
    import subprocess

    subprocess.check_call([sys.executable, "-m", "pip", "install", "fpdf2", "-q"])
    from fpdf import FPDF


def _ascii(text: str) -> str:
    return (
        text.replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u2026", "...")
        .replace("\u00b7", " - ")
        .replace("\u2192", "->")
        .replace("\u00d7", "x")
    )


class GuidePDF(FPDF):
    def footer(self) -> None:
        self.set_y(-15)
        self.set_font("Helvetica", "I", 9)
        self.set_text_color(120, 120, 120)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")

    def h1(self, text: str) -> None:
        self.ln(6)
        self.set_x(self.l_margin)
        self.set_font("Helvetica", "B", 14)
        self.set_text_color(15, 23, 42)
        self.multi_cell(0, 8, _ascii(text))
        self.ln(2)

    def h2(self, text: str) -> None:
        self.ln(3)
        self.set_x(self.l_margin)
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(51, 65, 85)
        self.multi_cell(0, 7, _ascii(text))
        self.ln(1)

    def p(self, text: str) -> None:
        self.set_x(self.l_margin)
        self.set_font("Helvetica", "", 10)
        self.set_text_color(30, 41, 59)
        self.multi_cell(0, 5.5, _ascii(text))
        self.ln(1)

    def bullet(self, text: str) -> None:
        self.set_x(self.l_margin)
        self.set_font("Helvetica", "", 10)
        self.multi_cell(0, 5.5, _ascii(f"  -  {text}"))

    def table(self, headers: list[str], rows: list[list[str]], widths: list[int]) -> None:
        self.set_font("Helvetica", "B", 9)
        self.set_fill_color(241, 245, 249)
        self.set_x(self.l_margin)
        for i, h in enumerate(headers):
            self.cell(widths[i], 7, _ascii(h), border=1, fill=True)
        self.ln()
        self.set_font("Helvetica", "", 8)
        for row in rows:
            self.set_x(self.l_margin)
            for i, cell in enumerate(row):
                self.cell(widths[i], 6, _ascii(cell), border=1)
            self.ln()
        self.ln(3)
        self.set_x(self.l_margin)


def build_pdf() -> None:
    pdf = GuidePDF()
    pdf.set_margins(14, 14, 14)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(15, 23, 42)
    pdf.ln(24)
    pdf.multi_cell(0, 10, "Night Shift Rota\nManager Guide", align="C")
    pdf.ln(8)
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(100, 116, 139)
    pdf.multi_cell(
        0,
        6,
        _ascii(
            "Shift Rotation App - Version 1.0\n"
            "12-hour night (20:00-08:00) - 6 x 2-hour blocks\n"
            "Applies to any staff and residents on the floor"
        ),
        align="C",
    )
    pdf.ln(10)
    pdf.set_font("Helvetica", "I", 9)
    pdf.multi_cell(
        0,
        5,
        _ascii(
            "For home managers and floor leads. Rules stay the same when you add "
            "create staff, create resident, and login."
        ),
        align="C",
    )

    pdf.add_page()
    pdf.h1("1. Purpose")
    pdf.p(
        "When a Floor Lead generates a shift, the app assigns every present staff member "
        "to 1:1, floor watch, or break across the night. Best-effort rota plus warnings "
        "when stretched. Refuses only when HIGH-risk 1:1 cannot all be covered."
    )

    pdf.h1("2. Who is who (roles, not fixed people)")
    pdf.table(
        ["Role", "Meaning"],
        [
            ["Floor Lead", "Staff with lead flag - same ID; generate + own duties"],
            ["Rotating staff", "Everyone else present tonight"],
            ["HIGH-risk resident", "1:1 every block - never dropped"],
            ["MONITORED resident", "1:1 if spare; else sensor-only + warning"],
        ],
        [45, 135],
    )
    pdf.p(
        "1:1 and risk tier sit on each resident record, not on the generate checkboxes."
    )

    pdf.h1("3. Three types of duty")
    pdf.table(
        ["Duty", "Meaning"],
        [
            ["1:1", "Dedicated to one resident for that period"],
            ["Floor watch", "Floor cover; can cover 1:1 during a break"],
            ["Break", "1 hour off (night: start 00:00-03:00)"],
        ],
        [40, 140],
    )

    pdf.h1("4. Three passes")
    pdf.bullet("PASS 1 - Core rota: 1:1 and floor for all six 2h blocks")
    pdf.bullet("PASS 2 - Night breaks inside 00:00-04:00 with cover swaps")
    pdf.bullet("PASS 3 - Warnings for manager review")

    pdf.h1("5. Six 2-hour blocks")
    pdf.table(
        ["Block", "Time", "Notes"],
        [
            ["1", "20:00-22:00", "Full duties - no breaks"],
            ["2", "22:00-00:00", "Full duties - no breaks"],
            ["3", "00:00-02:00", "Break hour(s) may split this block"],
            ["4", "02:00-04:00", "Break hour(s) may split this block"],
            ["5", "04:00-06:00", "Break window finished"],
            ["6", "06:00-08:00", "End of shift"],
        ],
        [18, 32, 130],
    )

    pdf.add_page()
    pdf.h1("6. Rules every 2-hour block")
    pdf.h2("A - Who must be on 1:1?")
    pdf.bullet("HIGH needing 1:1 - always every block")
    pdf.bullet("MONITORED - only if spare capacity; else sensor-only")
    pdf.h2("B - How many 1:1 slots?")
    pdf.bullet("Reserve one person for floor when spare exists")
    pdf.bullet("Max 1:1 slots = staff present minus 1")
    pdf.bullet("Fill HIGH first, then MONITORED")
    pdf.h2("C - Which staff?")
    pdf.bullet("Prefer non-leads when enough available")
    pdf.bullet("Fewest 1:1 hours over ~14 days (fairness)")
    pdf.bullet("Lead stays on floor when rotators can cover 1:1")
    pdf.h2("D - Resident rotation")
    pdf.bullet("Different resident than previous block when possible")
    pdf.h2("E - Remaining staff")
    pdf.bullet("Not on 1:1 - floor watch for that block")

    pdf.h1("7. Staffing scenarios (any counts)")
    pdf.p("Patterns apply to whatever staff and residents are present.")
    pdf.h2("Over-staffed")
    pdf.bullet("Up to staff-1 on 1:1; several on floor; lead usually floor")
    pdf.h2("Just enough")
    pdf.bullet("One floor + HIGH + as many MONITORED as slots allow")
    pdf.h2("Short-staffed")
    pdf.bullet("HIGH only; MONITORED sensor-only; breaks limited")
    pdf.h2("Critical")
    pdf.bullet("Staff < HIGH count - generate fails")
    pdf.h2("No spare")
    pdf.bullet("All on 1:1; no floor; lead may be on 1:1; breaks unlikely")

    pdf.add_page()
    pdf.h1("8. Floor Lead")
    pdf.table(
        ["Situation", "Role"],
        [
            ["Enough staff", "Floor watch (default)"],
            ["Short staff", "May take 1:1"],
            ["Breaks", "1 hour like all staff"],
            ["Others' breaks", "May cover 1:1 (warning)"],
            ["Generate", "Floor Lead only"],
            ["My duties", "Same ID - their timeline"],
        ],
        [50, 130],
    )

    pdf.h1("9. Breaks")
    pdf.bullet("Night only; start at 00:00, 01:00, 02:00, or 03:00")
    pdf.bullet("Up to one 1h break per staff - not guaranteed")
    pdf.bullet("Floor (incl. lead) covers 1:1 during break hour")
    pdf.bullet("Rota still saves if some breaks skipped")

    pdf.h1("10. Warnings")
    pdf.table(
        ["Code", "Meaning"],
        [
            ["STAFFING_TIER_TIGHT", "Tier 3 — floor fixed; breaks limited"],
            ["MONITORED_SENSOR_ONLY", "Monitored on sensors only"],
            ["LEAD_ON_1TO1", "Lead on 1:1 due to shortage"],
            ["LEAD_COVERS_1TO1", "Lead covering during a break"],
            ["BREAKS_LIMITED_BY_FLOOR_COVERAGE", "Breaks blocked to keep floor"],
            ["BREAKS_PARTIAL", "Only some breaks scheduled"],
            ["BREAKS_SKIPPED", "No break without breaking cover"],
        ],
        [72, 108],
    )

    pdf.h1("11. Non-negotiable (refused)")
    pdf.p(
        "Tier 1 — Critical: staff < HIGH count. "
        "Tier 2 — Severe: spare == 0 (floor would be empty all shift)."
    )

    pdf.h1("12. Staffing tiers (when allowed)")
    pdf.bullet("Tier 3 Tight (spare == 1): fixed floor; MONITORED sensors; limited breaks")
    pdf.bullet("Tier 4 Workable (spare >= 2): floaters cover breaks including Lead")
    pdf.bullet("Lead gets one formal break like everyone else")

    pdf.h1("13. Create staff / resident / login")
    pdf.p(
        "How names enter the system will change. Allocation rules in this guide do not."
    )

    pdf.ln(4)
    pdf.h1("14. Sign-off")
    pdf.table(
        ["Role", "Name", "Date", "Signature"],
        [["Home Manager", "", "", ""], ["Floor Lead", "", "", ""]],
        [42, 42, 28, 78],
    )

    pdf.output(PDF_PATH)


def build_html() -> None:
    content = """<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Night Shift Rota - Manager Guide</title>
<style>
body{font-family:system-ui,sans-serif;line-height:1.55;max-width:820px;margin:0 auto;padding:24px;color:#0f172a}
.banner{background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:20px 24px;margin-bottom:24px}
h1{margin:0 0 8px;font-size:1.75rem} .meta{color:#64748b;margin:0}
h2{font-size:1.15rem;border-bottom:2px solid #1e40af;padding-bottom:4px;margin-top:2rem}
h3{font-size:1rem;color:#334155;margin:1.1rem 0 0.4rem}
table{width:100%;border-collapse:collapse;font-size:0.9rem;margin:12px 0}
th,td{border:1px solid #e2e8f0;padding:8px;text-align:left;vertical-align:top} th{background:#f8fafc}
pre{background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:14px;font-size:0.85rem;overflow-x:auto}
.hint{background:#eff6ff;border:1px solid #bfdbfe;padding:12px;border-radius:8px;font-size:0.9rem;margin-bottom:20px}
@media print{.hint{display:none}}
</style></head><body>
<div class="hint"><strong>Open in Safari/Chrome</strong> (not the .pdf tab in Cursor). Print to PDF: Cmd+P &rarr; Save as PDF.</div>
<div class="banner">
<h1>Night Shift Rota — Manager Guide</h1>
<p class="meta">Shift Rotation App · Version 1.0<br>
12-hour night (20:00–08:00) · 6 × 2-hour blocks · <strong>Any</strong> staff and residents</p>
</div>
<p>Rules apply to whoever is present and whichever residents need 1:1. Create staff, create resident, and login do not change this policy — only how people enter the system.</p>

<h2>1. Purpose</h2>
<p>Floor Lead generates a shift → each present staff member gets 1:1, floor watch, or break. Best-effort rota + warnings when stretched. Refuses only if HIGH-risk 1:1 cannot all be covered.</p>

<h2>2. Who is who (roles)</h2>
<table>
<tr><th>Role</th><th>Meaning</th></tr>
<tr><td>Floor Lead</td><td>Staff with lead flag — same ID; generate + own My duties</td></tr>
<tr><td>Rotating staff</td><td>Everyone else present</td></tr>
<tr><td>HIGH-risk resident</td><td>1:1 every block — never dropped</td></tr>
<tr><td>MONITORED resident</td><td>1:1 if spare; else sensor-only + warning</td></tr>
</table>

<h2>3. Duty types</h2>
<table>
<tr><th>Duty</th><th>Meaning</th></tr>
<tr><td>1:1</td><td>Dedicated to one resident</td></tr>
<tr><td>Floor watch</td><td>Floor cover; can cover 1:1 during a break</td></tr>
<tr><td>Break</td><td>1 hour off (night: start 00:00–03:00)</td></tr>
</table>

<h2>4. Three passes</h2>
<pre>PASS 1 — Core rota (six 2h blocks): 1:1 + floor + resident rotation
PASS 2 — Night breaks (00:00–04:00) with cover swaps
PASS 3 — Warnings for manager review</pre>

<h2>5. Six blocks</h2>
<table>
<tr><th>Block</th><th>Time</th><th>Notes</th></tr>
<tr><td>1</td><td>20:00–22:00</td><td>Full duties</td></tr>
<tr><td>2</td><td>22:00–00:00</td><td>Full duties</td></tr>
<tr><td>3–4</td><td>00:00–04:00</td><td>Break window; may split blocks</td></tr>
<tr><td>5–6</td><td>04:00–08:00</td><td>Full duties; handover</td></tr>
</table>

<h2>6. Every 2-hour block</h2>
<ul>
<li><strong>HIGH</strong> 1:1 always; <strong>MONITORED</strong> only if spare</li>
<li>Reserve one floor slot when spare exists → max 1:1 = staff − 1</li>
<li>Prefer non-leads; fairness over ~14 days; lead on floor when possible</li>
<li>Different resident than previous block when possible</li>
</ul>

<h2>7. Staffing scenarios (any counts)</h2>
<ul>
<li><strong>Over-staffed:</strong> several on floor; lead usually floor; best breaks</li>
<li><strong>Just enough:</strong> one floor + HIGH + some MONITORED; rest sensor-only</li>
<li><strong>Short:</strong> HIGH only; MONITORED sensor-only; limited breaks</li>
<li><strong>Critical:</strong> staff &lt; HIGH count → generate fails</li>
<li><strong>No spare:</strong> all on 1:1; no floor; breaks unlikely</li>
</ul>

<h2>8. Floor Lead</h2>
<table>
<tr><th>Situation</th><th>Role</th></tr>
<tr><td>Enough staff</td><td>Floor watch (default)</td></tr>
<tr><td>Short staff</td><td>May take 1:1</td></tr>
<tr><td>Breaks</td><td>1 hour like all staff</td></tr>
<tr><td>My duties</td><td>Same logged-in ID — their timeline</td></tr>
</table>

<h2>9. Warnings</h2>
<table>
<tr><th>Code</th><th>Meaning</th></tr>
<tr><td>STAFFING_TIER_TIGHT</td><td>Tier 3 — floor fixed; breaks limited</td></tr>
<tr><td>MONITORED_SENSOR_ONLY</td><td>Monitored on sensors only</td></tr>
<tr><td>LEAD_ON_1TO1</td><td>Lead on 1:1 due to shortage</td></tr>
<tr><td>LEAD_COVERS_1TO1</td><td>Lead covering during a break</td></tr>
<tr><td>BREAKS_LIMITED_BY_FLOOR_COVERAGE</td><td>Breaks blocked to keep floor</td></tr>
<tr><td>BREAKS_PARTIAL / SKIPPED</td><td>Not all breaks placed</td></tr>
</table>

<h2>10. Non-negotiable (refused)</h2>
<p>Tier 1 Critical: staff &lt; HIGH count. Tier 2 Severe: spare == 0 (empty floor).</p>

<h2>11. Sign-off</h2>
<table>
<tr><th>Role</th><th>Name</th><th>Date</th><th>Signature</th></tr>
<tr><td>Home Manager</td><td></td><td></td><td></td></tr>
<tr><td>Floor Lead</td><td></td><td></td><td></td></tr>
</table>
<p style="color:#64748b;font-size:0.85rem;margin-top:2rem">Technical reference: SHORTAGE_POLICY.md</p>
</body></html>
"""
    HTML_PATH.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    build_pdf()
    build_html()
    print(f"Wrote {PDF_PATH}")
    print(f"Wrote {HTML_PATH}")
    print("Open: open backend/docs/MANAGER_ROTA_GUIDE.html")
