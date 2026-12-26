"""Human-readable reports: Markdown and a single self-contained HTML file."""

from __future__ import annotations

import html

from .core import AssetHealth, QualityIssue


def markdown_report(
    assets: list[AssetHealth], issues: list[QualityIssue], source: str = ""
) -> str:
    lines = ["# MachineSentry health report", ""]
    if source:
        lines += [f"Source: `{source}`", ""]
    lines += ["## Assets by risk", "", "| Asset | Risk | Status | Top reason |", "|---|---:|---|---|"]
    for a in assets:
        lines.append(f"| {a.asset} | {a.risk:.0f}/100 | {a.status} | {a.top_reason} |")
    lines += ["", "## Data quality", ""]
    if issues:
        for i in issues:
            lines.append(f"- **{i.kind}** ({i.count}): {i.detail}")
    else:
        lines.append("- No issues detected.")
    lines += [
        "",
        ("_Risk is baseline drift, not a failure probability. Inspect high-risk "
        "assets and record what you find — that feedback is what makes the "
        "next report smarter._"),
        "",
    ]
    return "\n".join(lines)


def html_report(
    assets: list[AssetHealth], issues: list[QualityIssue], source: str = ""
) -> str:
    rows = "\n".join(
        "<tr>"
        f"<td>{html.escape(a.asset)}</td>"
        f"<td class='risk {a.status}'>{a.risk:.0f}/100</td>"
        f"<td>{a.status}</td>"
        f"<td>{html.escape(a.top_reason)}</td>"
        "</tr>"
        for a in assets
    )
    issue_items = (
        "\n".join(
            f"<li><strong>{html.escape(i.kind)}</strong> ({i.count}): {html.escape(i.detail)}</li>"
            for i in issues
        )
        or "<li>No issues detected.</li>"
    )
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>MachineSentry health report</title>
<style>
body{{font-family:system-ui,sans-serif;margin:2rem auto;max-width:880px;padding:0 1rem;color:#1a1a1a}}
table{{border-collapse:collapse;width:100%}}th,td{{border-bottom:1px solid #ddd;padding:.5rem;text-align:left}}
.risk{{font-weight:700}}.inspect{{color:#b00020}}.watch{{color:#b26a00}}.healthy{{color:#1b7a43}}
footer{{color:#666;font-size:.9rem;margin-top:2rem}}
</style></head><body>
<h1>MachineSentry health report</h1>
<p>Source: <code>{html.escape(source)}</code></p>
<h2>Assets by risk</h2>
<table><thead><tr><th>Asset</th><th>Risk</th><th>Status</th><th>Top reason</th></tr></thead>
<tbody>{rows}</tbody></table>
<h2>Data quality</h2><ul>{issue_items}</ul>
<footer>Risk is baseline drift, not a failure probability. Inspect high-risk assets
and record what you find — that feedback makes the next report smarter.</footer>
</body></html>
"""
