"""EXO Slopbench companion dashboard & tailnet HTTP/Markdown API."""

from __future__ import annotations

import argparse
import ipaddress
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import uvicorn
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from analyzer import analyze_content, compare_reports, format_markdown_report
from browser_scanner import scan_html_in_browser, scan_url_live
from spec import CATEGORIES, PRESETS, SLOP_ELEMENTS
from store import SlopbenchStore

DEFAULT_DB_PATH = Path(os.environ.get("SLOPBENCH_DB") or (HERE / "data" / "slopbench.db"))
STATIC_DIR = HERE / "static"

_TAILSCALE_NETWORKS = (
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("fd7a:115c:a1e0::/48"),
)


def _is_allowed_client(host: Optional[str]) -> bool:
    if os.environ.get("LOOM_NETWORK_GATE", "").strip().lower() in {"off", "0", "false"}:
        return True
    if os.environ.get("SLOPBENCH_ALLOW_ALL", "").strip().lower() in {"1", "true", "yes"}:
        return True
    if not host or host in {"127.0.0.1", "::1", "localhost", "testclient"}:
        return True
    try:
        addr = ipaddress.ip_address(host)
        if addr.is_loopback:
            return True
        if addr.version == 6 and addr.ipv4_mapped:
            addr = addr.ipv4_mapped
        return any(addr in net for net in _TAILSCALE_NETWORKS)
    except ValueError:
        return False


def _base_url(request: Request) -> str:
    return str(request.base_url).rstrip("/")


class AnalyzeRequest(BaseModel):
    content: str = Field(default="")
    kind: str = Field(default="auto")
    label: str = Field(default="")
    agent_name: str = Field(default="")
    model_name: str = Field(default="")
    conversation_id: str = Field(default="")
    save: bool = Field(default=False)
    render_browser: bool = Field(default=False)


class ScanUrlRequest(BaseModel):
    url: str
    wait_ms: int = Field(default=900, ge=0, le=5000)
    label: str = Field(default="")
    agent_name: str = Field(default="")
    model_name: str = Field(default="")
    conversation_id: str = Field(default="")
    save: bool = Field(default=True)


class CompareRequest(BaseModel):
    before_content: str = Field(default="")
    after_content: str = Field(default="")
    before_label: str = Field(default="Before")
    after_label: str = Field(default="After")


def _format_llms_txt(base_url: str, stats: Dict[str, Any]) -> str:
    totals = stats.get("totals", {})
    lines = [
        "# EXO Slopbench — 14-Point Forensic Slopstrap Benchmark",
        "",
        f"Base URL: {base_url}",
        f"Logged runs: {totals.get('total_runs', 0)} | Avg Slop Index: {totals.get('avg_slop_index', 0)}/100 | Clean runs: {totals.get('clean_runs', 0)}",
        "",
        "## Endpoints for Loom Agents (HTTP / No-MCP Fallback)",
        f"- Benchmark rubric (Markdown):   GET  {base_url}/spec.md",
        f"- Benchmark rubric (JSON):       GET  {base_url}/api/spec",
        f"- Analyze HTML/JSX/CSS/Copy:     POST {base_url}/api/analyze",
        f"- Live Chromium URL scan:        POST {base_url}/api/scan-url",
        f"- Compare before/after outputs:  POST {base_url}/api/compare",
        f"- Recent runs & leaderboard:     GET  {base_url}/api/runs , GET {base_url}/api/leaderboard",
        "",
        "## Quick Analyze Example",
        f"  curl -sS -X POST {base_url}/api/analyze \\",
        "    -H 'Content-Type: application/json' \\",
        '    -d \'{"content": "<div>...</div>", "kind": "html", "agent_name": "claude", "model_name": "sonnet", "save": true}\'',
        "",
        "## Official 14 Slopstrap Elements",
    ]
    for el in SLOP_ELEMENTS:
        lines.append(f"- {el['code']}: {el['name']} ({el['tag']}) — {el['fix']}")
    return "\n".join(lines) + "\n"


def _format_spec_markdown() -> str:
    lines = [
        "# EXO Slopbench — 14-Point Slopstrap Specification",
        "",
        "Based on `https://slopstrap.mikelacher.com/`, extended for Loom agent outputs (HTML, JSX/TSX, CSS, Markdown, and live Chromium DOM telemetry).",
        "",
        "| # | Element | Tag / Class | Category | De-Slop Fix |",
        "| :-: | --- | --- | --- | --- |",
    ]
    for el in SLOP_ELEMENTS:
        lines.append(
            f"| {el['code']} | {el['name']} | `{el['tag']}` | {el['categoryLabel']} | {el['fix']} |"
        )
    return "\n".join(lines) + "\n"


def create_app(db_path: Optional[Path] = None) -> FastAPI:
    store = SlopbenchStore(db_path or DEFAULT_DB_PATH)
    app = FastAPI(title="EXO Slopbench", version="1.0.0")
    app.state.store = store

    @app.middleware("http")
    async def tailscale_gate(request: Request, call_next):
        client_ip = request.client.host if request.client else None
        if not _is_allowed_client(client_ip):
            return JSONResponse(
                {"error": "Forbidden: Slopbench is restricted to loopback and Tailscale clients."},
                status_code=403,
            )
        return await call_next(request)

    if STATIC_DIR.is_dir():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/health")
    def health() -> Dict[str, Any]:
        totals = store.leaderboard(limit=1)["totals"]
        return {"status": "ok", "service": "exo.slopbench", **totals}

    @app.get("/", response_class=HTMLResponse)
    def index():
        idx = STATIC_DIR / "index.html"
        if not idx.is_file():
            return HTMLResponse("<h1>EXO Slopbench</h1><p>Static UI missing.</p>", status_code=200)
        return FileResponse(str(idx))

    @app.get("/llms.txt", response_class=PlainTextResponse)
    def llms_txt(request: Request) -> PlainTextResponse:
        return PlainTextResponse(_format_llms_txt(_base_url(request), store.leaderboard(limit=10)))

    @app.get("/spec.md", response_class=PlainTextResponse)
    def spec_md() -> PlainTextResponse:
        return PlainTextResponse(_format_spec_markdown())

    @app.get("/api/spec")
    def api_spec() -> Dict[str, Any]:
        return {
            "spec": "https://slopstrap.mikelacher.com/",
            "categories": CATEGORIES,
            "elements": SLOP_ELEMENTS,
            "presets": PRESETS,
        }

    @app.post("/api/analyze")
    def api_analyze(req: AnalyzeRequest) -> Dict[str, Any]:
        target = req.label or "Direct Input"
        if req.render_browser and req.content.strip():
            report = scan_html_in_browser(req.content)
            report["target"] = target
        else:
            report = analyze_content(req.content, kind=req.kind, target=target)

        saved_summary = None
        if req.save and req.content.strip():
            saved = store.save_run(
                report,
                raw_content=req.content,
                source_type="dashboard" if not req.agent_name else "agent",
                kind=req.kind,
                label=req.label,
                target=target,
                agent_name=req.agent_name,
                model_name=req.model_name,
                conversation_id=req.conversation_id,
            )
            saved_summary = {"id": saved["id"], "created_at": saved["created_at"]}

        return {
            "report": report,
            "markdown": format_markdown_report(report),
            "saved": saved_summary,
        }

    @app.post("/api/scan-url")
    def api_scan_url(req: ScanUrlRequest) -> Dict[str, Any]:
        try:
            report = scan_url_live(req.url, wait_ms=req.wait_ms)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Live Chromium scan failed: {exc}") from exc

        saved_summary = None
        if req.save:
            title = (report.get("liveMeta") or {}).get("title") or req.url
            saved = store.save_run(
                report,
                raw_content="",
                source_type="url",
                kind="url",
                label=req.label or title,
                target=req.url,
                agent_name=req.agent_name,
                model_name=req.model_name,
                conversation_id=req.conversation_id,
            )
            saved_summary = {"id": saved["id"], "created_at": saved["created_at"]}

        return {
            "report": report,
            "markdown": format_markdown_report(report),
            "saved": saved_summary,
        }

    @app.post("/api/compare")
    def api_compare(req: CompareRequest) -> Dict[str, Any]:
        before_rep = analyze_content(req.before_content, target=req.before_label)
        after_rep = analyze_content(req.after_content, target=req.after_label)
        return compare_reports(
            before_rep,
            after_rep,
            before_label=req.before_label,
            after_label=req.after_label,
        )

    @app.get("/api/runs")
    def api_list_runs(
        limit: int = Query(default=30, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
        agent_name: str = Query(default=""),
        model_name: str = Query(default=""),
        source_type: str = Query(default=""),
        q: str = Query(default=""),
    ) -> Dict[str, Any]:
        runs = store.list_runs(
            limit=limit,
            offset=offset,
            agent_name=agent_name,
            model_name=model_name,
            source_type=source_type,
            q=q,
        )
        return {"runs": runs}

    @app.get("/api/runs/{run_id}")
    def api_get_run(run_id: str) -> Dict[str, Any]:
        run = store.get_run(run_id)
        if not run:
            raise HTTPException(status_code=404, detail="Run not found")
        return {"run": run}

    @app.delete("/api/runs/{run_id}")
    def api_delete_run(run_id: str) -> Dict[str, Any]:
        if not store.delete_run(run_id):
            raise HTTPException(status_code=404, detail="Run not found")
        return {"deleted": True, "id": run_id}

    @app.get("/api/leaderboard")
    def api_leaderboard(limit: int = Query(default=20, ge=1, le=100)) -> Dict[str, Any]:
        return store.leaderboard(limit=limit)

    return app


app = create_app()


def main() -> None:
    parser = argparse.ArgumentParser(description="EXO Slopbench Dashboard & API server")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8106)
    parser.add_argument("--db", default=str(DEFAULT_DB_PATH))
    args = parser.parse_args()
    srv_app = create_app(db_path=Path(args.db))
    uvicorn.run(srv_app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
