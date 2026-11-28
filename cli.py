"""Command-line interface for Slopbench (14-point forensic Slopstrap benchmark)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from analyzer import analyze_content, compare_reports, format_markdown_report
from browser_scanner import scan_html_in_browser, scan_url_live
from spec import CATEGORIES, SLOP_ELEMENTS
from store import SlopbenchStore

DEFAULT_DB_PATH = Path(os.environ.get("SLOPBENCH_DB") or (HERE / "data" / "slopbench.db"))


def _read_input(target: str) -> tuple[str, str, str]:
    if target == "-":
        return sys.stdin.read(), "auto", "stdin"
    path = Path(target).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    raw = path.read_text(encoding="utf-8", errors="replace")
    ext = path.suffix.lower().lstrip(".") or "auto"
    return raw, ext, str(path)


def _print_result(data: Dict[str, Any], as_json: bool, markdown_text: Optional[str] = None) -> None:
    if as_json or markdown_text is None:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(markdown_text)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="slopbench",
        description="14-point forensic Slopstrap benchmark (inspired by https://slopstrap.mikelacher.com/).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_analyze = sub.add_parser("analyze", help="Benchmark a local file or stdin ('-')")
    p_analyze.add_argument("target", help="File path or '-' for stdin")
    p_analyze.add_argument("--kind", default="auto", help="Input kind (auto, html, jsx, tsx, css, md, txt)")
    p_analyze.add_argument("--browser", action="store_true", help="Render HTML in headless Chromium")
    p_analyze.add_argument("--label", default="", help="Optional run label")
    p_analyze.add_argument("--agent", default="", help="Optional agent name")
    p_analyze.add_argument("--model", default="", help="Optional model name")
    p_analyze.add_argument("--save", action="store_true", help="Save run to local SQLite store")
    p_analyze.add_argument("--json", action="store_true", help="Output JSON instead of Markdown")

    p_url = sub.add_parser("url", help="Render and benchmark a live http(s) URL in headless Chromium")
    p_url.add_argument("url", help="Target http(s) URL")
    p_url.add_argument("--wait-ms", type=int, default=900, help="Post-load wait in milliseconds")
    p_url.add_argument("--label", default="", help="Optional run label")
    p_url.add_argument("--agent", default="", help="Optional agent name")
    p_url.add_argument("--model", default="", help="Optional model name")
    p_url.add_argument("--save", action="store_true", help="Save run to local SQLite store")
    p_url.add_argument("--json", action="store_true", help="Output JSON instead of Markdown")

    p_cmp = sub.add_parser("compare", help="Compare two files side-by-side to verify slop reduction")
    p_cmp.add_argument("before", help="Before file path")
    p_cmp.add_argument("after", help="After file path")
    p_cmp.add_argument("--json", action="store_true", help="Output JSON summary")

    p_spec = sub.add_parser("spec", help="Print the 14-point Slopstrap rubric")
    p_spec.add_argument("--json", action="store_true", help="Output JSON specification")

    sub.add_parser("mcp", help="Run the stdio MCP server")

    p_serve = sub.add_parser("serve", help="Run the HTTP API and companion web dashboard")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8106)
    p_serve.add_argument("--db", default=str(DEFAULT_DB_PATH))

    args = parser.parse_args(argv)

    if args.command == "analyze":
        raw, inferred_kind, resolved_target = _read_input(args.target)
        kind = args.kind if args.kind != "auto" else inferred_kind
        if args.browser and kind in {"html", "htm"}:
            report = scan_html_in_browser(raw)
            report["target"] = args.label or resolved_target
        else:
            report = analyze_content(raw, kind=kind, target=args.label or resolved_target)
        if args.save:
            SlopbenchStore(DEFAULT_DB_PATH).save_run(
                report,
                raw_content=raw,
                source_type="cli",
                kind=kind,
                label=args.label,
                target=resolved_target,
                agent_name=args.agent,
                model_name=args.model,
            )
        _print_result(report, args.json, format_markdown_report(report))
        return 0

    if args.command == "url":
        report = scan_url_live(args.url, wait_ms=args.wait_ms)
        if args.save:
            SlopbenchStore(DEFAULT_DB_PATH).save_run(
                report,
                raw_content="",
                source_type="url",
                kind="url",
                label=args.label or args.url,
                target=args.url,
                agent_name=args.agent,
                model_name=args.model,
            )
        _print_result(report, args.json, format_markdown_report(report))
        return 0

    if args.command == "compare":
        before_raw, before_kind, before_target = _read_input(args.before)
        after_raw, after_kind, after_target = _read_input(args.after)
        before_rep = analyze_content(before_raw, kind=before_kind, target=before_target)
        after_rep = analyze_content(after_raw, kind=after_kind, target=after_target)
        diff = compare_reports(before_rep, after_rep, before_label=args.before, after_label=args.after)
        if args.json:
            _print_result(diff, True)
        else:
            b = diff["beforeSummary"]
            a = diff["afterSummary"]
            d = diff["delta"]
            print(
                f"Before ({args.before}): {b['elementsDetected']}/14 ({b['slopstrapIndex']}/100, {b['tier']['label']})\n"
                f"After  ({args.after}):  {a['elementsDetected']}/14 ({a['slopstrapIndex']}/100, {a['tier']['label']})\n"
                f"Delta: elements {d['elements']:+d}, index {d['index']:+d}, instances {d['instances']:+d}\n"
                f"Resolved: {', '.join(diff['resolvedElements']) or 'none'}\n"
                f"Introduced: {', '.join(diff['introducedElements']) or 'none'}"
            )
        return 0

    if args.command == "spec":
        payload = {
            "inspiration": "https://slopstrap.mikelacher.com/",
            "categories": CATEGORIES,
            "elements": SLOP_ELEMENTS,
            "scoring": "index = min(100, round((detected/14)*78 + min(22, round(log2(1 + instances)*4.4))))",
        }
        if args.json:
            _print_result(payload, True)
        else:
            lines = ["# Slopbench 14-Point Rubric", "", "Basis: https://slopstrap.mikelacher.com/", ""]
            for el in SLOP_ELEMENTS:
                lines.append(f"- **{el['code']} — {el['name']}** ({el['categoryLabel']}): {el['shortDesc']}")
                lines.append(f"  - Fix: {el['fix']}")
            print("\n".join(lines))
        return 0

    if args.command == "mcp":
        import mcp_server
        mcp_server.main()
        return 0

    if args.command == "serve":
        import uvicorn
        from server import create_app
        app = create_app(db_path=Path(args.db))
        uvicorn.run(app, host=args.host, port=args.port, log_level="info")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
