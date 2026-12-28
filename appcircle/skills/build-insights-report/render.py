#!/usr/bin/env python3
"""
render.py: Build Insights report renderer for the get_build_insights MCP tool.

Fills assets/template.html with the tool's response and writes one
self-contained HTML page (no external scripts, fonts or images).

Usage:
    python render.py <response.json> [output.html]
    cat response.json | python render.py - [output.html]

The input is the tool's full response, exactly as returned:
{"success", "data": {...}, "meta": {...}}. Nothing is added or recomputed.

For the deprecated get_build_insights_report tool, use legacy/render.py.
"""

import json
import os
import sys

TABS = ("overview", "stability", "maturity", "duration", "security")
TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "template.html")
SLOT = "__PAYLOAD__"
# Section keys of the deprecated get_build_insights_report tool.
LEGACY_SECTIONS = ("health_snapshot", "root_cause", "workflow_quality", "artifact_health",
                   "queue_time", "maturity_assessment")


def build_payload(response):
    """The template reads { tab: response } for each tab it shows.

    A tab is included when its section is present, or when meta.omitted_sections
    lists it (the tab then shows a placeholder with the reason). A failed call
    (success: false) is passed through under "overview" so the template can show
    its error panel.
    """
    if not isinstance(response, dict):
        raise ValueError("expected the tool response as a JSON object")
    if response.get("success") is False:
        return {"overview": response}

    data = response.get("data") or {}
    sections = data.get("sections") or {}
    if "current_start" in (data.get("date_range") or {}) or any(k in sections for k in LEGACY_SECTIONS):
        raise ValueError(
            "this is a get_build_insights_report response; render it with legacy/render.py instead"
        )
    omitted = {o.get("section") for o in (response.get("meta") or {}).get("omitted_sections") or []
               if isinstance(o, dict)}
    payload = {tab: response for tab in TABS if sections.get(tab) is not None or tab in omitted}
    if not payload:
        raise ValueError("the response has no section to render")
    return payload


def render(response):
    with open(TEMPLATE, encoding="utf-8") as fh:
        template = fh.read()
    if template.count(SLOT) != 1:
        raise ValueError(f"{TEMPLATE} must contain {SLOT} exactly once")
    # Escape "</" so a value such as "</script>" can't close the payload's script tag.
    payload = json.dumps(build_payload(response), ensure_ascii=False).replace("</", "<\\/")
    return template.replace(SLOT, payload)


def main():
    if len(sys.argv) < 2:
        print("usage: python render.py <response.json|-> [output.html]", file=sys.stderr)
        sys.exit(2)
    src = sys.argv[1]
    raw = sys.stdin.read() if src == "-" else open(src, encoding="utf-8").read()
    response = json.JSONDecoder().raw_decode(raw.strip())[0]
    out_path = sys.argv[2] if len(sys.argv) > 2 else "report.html"
    try:
        page = render(response)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(page)
    print(out_path)


if __name__ == "__main__":
    main()
