"""Render PPAReport into a single-file HTML dashboard.

Strategy: read frontend/dist/index.html (built by `pnpm build` with
vite-plugin-singlefile), inject `window.PPA_DATA` before </head>, write out.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from orpt.schema.report import PPAReport

TEMPLATE_CANDIDATES = [
    Path(__file__).parent / "templates" / "dashboard.html",
    Path(__file__).parent.parent / "frontend" / "dist" / "index.html",
]


def find_template() -> Path:
    for cand in TEMPLATE_CANDIDATES:
        if cand.exists():
            return cand
    raise FileNotFoundError(
        "No dashboard template found. Build the frontend first: "
        "cd frontend && pnpm install && pnpm build"
    )


def render_dashboard(report: PPAReport, output_path: Path) -> int:
    """Inject PPA data into HTML template, write to output. Return file size."""
    template_path = find_template()
    template = template_path.read_text()

    payload = report.model_dump_json()

    injection = (
        f'<script id="ppa-data" type="application/json">{payload}</script>\n'
        f'<script>window.PPA_DATA = JSON.parse('
        f'document.getElementById("ppa-data").textContent);</script>\n'
        f"</head>"
    )

    if "</head>" in template:
        html = template.replace("</head>", injection, 1)
    else:
        html = injection + template

    output_path.write_text(html)
    return output_path.stat().st_size
