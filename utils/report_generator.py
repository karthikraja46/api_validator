"""
ReportGenerator — produces an HTML test report with pass/fail stats.
"""

from datetime import datetime


class ReportGenerator:
    def __init__(self):
        self.results = []
        self.started = datetime.now()

    def record_pass(self, name: str):
        self.results.append({"name": name, "status": "PASS"})

    def record_fail(self, name: str, error: str):
        self.results.append({"name": name, "status": "FAIL", "error": error})

    def save(self, path: str):
        passed = sum(1 for r in self.results if r["status"] == "PASS")
        failed = len(self.results) - passed
        duration = (datetime.now() - self.started).total_seconds()

        rows = ""
        for r in self.results:
            color = "#2ecc71" if r["status"] == "PASS" else "#e74c3c"
            err = r.get("error", "")
            rows += f"""
            <tr>
              <td>{r['name']}</td>
              <td style="color:{color};font-weight:bold">{r['status']}</td>
              <td style="color:#888;font-size:0.85em">{err}</td>
            </tr>"""

        html = f"""<!DOCTYPE html>
<html>
<head>
  <title>API Test Report</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }}
    h1 {{ color: #1F497D; }}
    .summary {{ display:flex; gap:30px; margin:20px 0; }}
    .card {{ background:#fff; border-radius:8px; padding:20px 30px; box-shadow:0 2px 6px #0001; }}
    .card h2 {{ margin:0 0 6px; font-size:2em; }}
    .pass {{ color:#2ecc71; }} .fail {{ color:#e74c3c; }} .total {{ color:#333; }}
    table {{ width:100%; border-collapse:collapse; background:#fff; border-radius:8px;
             box-shadow:0 2px 6px #0001; overflow:hidden; }}
    th {{ background:#1F497D; color:#fff; padding:12px 16px; text-align:left; }}
    td {{ padding:10px 16px; border-bottom:1px solid #eee; }}
    tr:last-child td {{ border-bottom:none; }}
  </style>
</head>
<body>
  <h1>Automated REST API Validation Report</h1>
  <p style="color:#888">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} &nbsp;|&nbsp; Duration: {duration:.1f}s</p>
  <div class="summary">
    <div class="card"><h2 class="total">{len(self.results)}</h2><p>Total Tests</p></div>
    <div class="card"><h2 class="pass">{passed}</h2><p>Passed</p></div>
    <div class="card"><h2 class="fail">{failed}</h2><p>Failed</p></div>
  </div>
  <table>
    <thead><tr><th>Test Name</th><th>Status</th><th>Error</th></tr></thead>
    <tbody>{rows}</tbody>
  </table>
</body>
</html>"""
        with open(path, "w") as f:
            f.write(html)
        print(f"Report saved to {path}")
