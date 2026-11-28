"""EXO Slopbench stdio MCP server for Loom agents."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

from mcp.server.fastmcp import FastMCP

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from analyzer import (
    analyze_content,
    compare_reports,
    format_markdown_report,
)
from browser_scanner import scan_html_in_browser, scan_url_live
from spec import CATEGORIES, SLOP_ELEMENTS
from store import SlopbenchStore

DEFAULT_DB_PATH = Path(os.environ.get("SLOPBENCH_DB") or (HERE / "data" / "slopbench.db"))


def _get_store() -> SlopbenchStore:
    return SlopbenchStore(DEFAULT_DB_PATH)


def _compact_agent_result(report: Dict[str, Any], saved: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    triggered = [
        {
            "code": el["code"],
            "name": el["name"],
            "count": el["count"],
            "evidence": el["evidence"][:5],
            "hits": el["hits"][:5],
            "fix": el["fix"],
        }
        for el in report["elements"].values()
        if el["detected"]
    ]
    return {
        "run_id": saved["id"] if saved else None,
        "summary": report["summary"],
        "categories": report["categories"],
        "triggered": triggered,
        "bonusDiagnostics": report.get("bonusDiagnostics", []),
        "refactorPlan": report.get("refactorPlan", []),
        "markdown": format_markdown_report(report),
    }


mcp = FastMCP(
    "slopbench",
    instructions=(
        "14-point forensic Slopstrap benchmark for auditing agent UI, HTML, JSX/TSX, CSS, Markdown, "
        "and live URLs against LLM vibecoding tropes (https://slopstrap.mikelacher.com/)."
    ),
)


@mcp.tool()
def slopbench_analyze(
    content: str,
    kind: str = "auto",
    label: str = "",
    agent_name: str = "",
    model_name: str = "",
    save: bool = True,
) -> Dict[str, Any]:
    """Benchmark HTML, JSX/TSX, CSS, Markdown, or copy against all 14 Slopstrap elements.

    Returns elementsDetected (0-14), slopstrapIndex (0-100), tier, line-numbered evidence,
    targeted de-slop fixes, and a Markdown scorecard. When save=True, logs the run to the
    shared Slopbench history & leaderboard.
    """
    report = analyze_content(content, kind=kind, target=label or "Agent Output")
    saved = None
    if save:
        saved = _get_store().save_run(
            report,
            raw_content=content,
            source_type="mcp",
            kind=kind,
            label=label,
            target=label or "Agent Output",
            agent_name=agent_name,
            model_name=model_name,
            conversation_id=os.environ.get("LOOM_CONVERSATION_ID", ""),
        )
    return _compact_agent_result(report, saved)


@mcp.tool()
def slopbench_file(
    file_path: str,
    render_browser: bool = False,
    label: str = "",
    agent_name: str = "",
    model_name: str = "",
    save: bool = True,
) -> Dict[str, Any]:
    """Read and slopbench a local file (HTML, JSX/TSX, CSS, MD, or text).

    Set render_browser=True on HTML files to also evaluate computed styles in headless Chromium.
    """
    path = Path(file_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    if path.stat().st_size > 2 * 1024 * 1024:
        raise ValueError(f"File exceeds 2 MiB limit: {path}")

    raw = path.read_text(encoding="utf-8", errors="replace")
    ext = path.suffix.lower().lstrip(".") or "auto"
    target = label or str(path)

    if render_browser and ext in {"html", "htm"}:
        report = scan_html_in_browser(raw)
        report["target"] = target
    else:
        report = analyze_content(raw, kind=ext, target=target)

    saved = None
    if save:
        saved = _get_store().save_run(
            report,
            raw_content=raw,
            source_type="file",
            kind=ext,
            label=label or path.name,
            target=target,
            agent_name=agent_name,
            model_name=model_name,
            conversation_id=os.environ.get("LOOM_CONVERSATION_ID", ""),
        )
    return _compact_agent_result(report, saved)


@mcp.tool()
def slopbench_url(
    url: str,
    wait_ms: int = 900,
    label: str = "",
    agent_name: str = "",
    model_name: str = "",
    save: bool = True,
) -> Dict[str, Any]:
    """Render a live http(s) URL in headless Chromium and run computed-style + static Slopbench."""
    report = scan_url_live(url, wait_ms=wait_ms)
    saved = None
    if save:
        saved = _get_store().save_run(
            report,
            raw_content="",
            source_type="url",
            kind="url",
            label=label or (report.get("liveMeta") or {}).get("title") or url,
            target=url,
            agent_name=agent_name,
            model_name=model_name,
            conversation_id=os.environ.get("LOOM_CONVERSATION_ID", ""),
        )
    return _compact_agent_result(report, saved)


@mcp.tool()
def slopbench_compare(
    before_content: str,
    after_content: str,
    before_label: str = "Before",
    after_label: str = "After",
) -> Dict[str, Any]:
    """Compare two outputs side-by-side to verify slop reduction across iterations."""
    before_report = analyze_content(before_content, target=before_label)
    after_report = analyze_content(after_content, target=after_label)
    diff = compare_reports(
        before_report,
        after_report,
        before_label=before_label,
        after_label=after_label,
    )
    return {
        "beforeSummary": diff["beforeSummary"],
        "afterSummary": diff["afterSummary"],
        "delta": diff["delta"],
        "resolvedElements": diff["resolvedElements"],
        "introducedElements": diff["introducedElements"],
        "remainingElements": diff["remainingElements"],
        "reducedInstanceElements": diff["reducedInstanceElements"],
    }


@mcp.tool()
def slopbench_history(
    limit: int = 15,
    agent_name: str = "",
    model_name: str = "",
    run_id: str = "",
) -> Dict[str, Any]:
    """Inspect recent Slopbench runs, retrieve a saved run by run_id, or view leaderboard stats."""
    store = _get_store()
    if run_id.strip():
        run = store.get_run(run_id.strip())
        if not run:
            return {"error": f"Run not found: {run_id}"}
        return {"run": run}
    return {
        "runs": store.list_runs(limit=limit, agent_name=agent_name, model_name=model_name),
        "leaderboard": store.leaderboard(limit=15),
    }


@mcp.tool()
def slopbench_spec() -> Dict[str, Any]:
    """Return the official 14-point Slopstrap rubric, categories, and de-slop rules."""
    return {
        "spec": "https://slopstrap.mikelacher.com/",
        "categories": CATEGORIES,
        "elements": SLOP_ELEMENTS,
        "scoring": "index = min(100, round((detected/14)*78 + min(22, round(log2(1 + instances)*4.4))))",
    }


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
