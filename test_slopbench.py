"""Comprehensive pytest suite for EXO Slopbench (exo.slopbench)."""

from __future__ import annotations

import asyncio
import http.server
import socket
import socketserver
import sys
import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

EXT_DIR = Path(__file__).resolve().parent
REPO_ROOT = EXT_DIR.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))
if str(EXT_DIR) not in sys.path:
    sys.path.insert(0, str(EXT_DIR))

from analyzer import analyze_content, compare_reports
from browser_scanner import scan_url_live
import cli
import mcp_server
from server import _is_allowed_client, create_app
from spec import PRESETS


def test_manifest_and_port_verification(tmp_path):
    managed = pytest.importorskip("exo.extensions.managed_extensions")
    manifest = managed.load_manifest(EXT_DIR / "exo-extension.json")
    assert manifest.id == "exo.slopbench"
    assert manifest.kind == "mcp"
    assert manifest.mcp is not None
    assert manifest.mcp["name"] == "slopbench"
    assert manifest.mcp["transport"] == "stdio"
    assert manifest.mcp["attach"] is True
    assert manifest.mcp["scope"] == ["ordinary"]
    assert manifest.command == []
    assert manifest.ports == ()
    assert manifest.dashboard_ports == (8106,)
    assert manifest.dashboard_url == "http://127.0.0.1:8106/"
    assert "--host" in manifest.dashboard_command and "0.0.0.0" in manifest.dashboard_command

    reg = managed.ExtensionRegistry(root=tmp_path / "ext_reg")
    ver = reg.verify_ports(manifest)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        port_in_use = probe.connect_ex(("127.0.0.1", 8106)) == 0
    if not port_in_use:
        assert ver["ok"] is True
        assert ver["conflicts"] == []


def test_tailnet_network_gate(monkeypatch):
    monkeypatch.delenv("LOOM_NETWORK_GATE", raising=False)
    monkeypatch.delenv("SLOPBENCH_ALLOW_ALL", raising=False)
    assert _is_allowed_client("127.0.0.1")
    assert _is_allowed_client("::1")
    assert _is_allowed_client("100.64.0.5")
    assert _is_allowed_client("fd7a:115c:a1e0::1")
    assert _is_allowed_client("::ffff:100.100.10.2")
    assert not _is_allowed_client("192.168.1.15")
    assert not _is_allowed_client("8.8.8.8")
    assert not _is_allowed_client("invalid-ip")


def test_preset_calibrations():
    plumbing = analyze_content(PRESETS["plumbing"])
    assert plumbing["summary"]["elementsDetected"] == 0
    assert plumbing["summary"]["slopstrapIndex"] == 0

    saas = analyze_content(PRESETS["saas"])
    assert saas["summary"]["elementsDetected"] == 6
    detected_saas = {k for k, v in saas["elements"].items() if v["detected"]}
    assert detected_saas == {"01", "02", "04", "08", "10", "11"}

    yc = analyze_content(PRESETS["yc"])
    assert yc["summary"]["elementsDetected"] == 11
    omitted_yc = {k for k, v in yc["elements"].items() if not v["detected"]}
    assert omitted_yc == {"02", "07", "09"}

    overdrive = analyze_content(PRESETS["overdrive"])
    assert overdrive["summary"]["elementsDetected"] == 14
    assert overdrive["summary"]["slopstrapIndex"] == 100


def test_improvements_jsx_tailwind_v4_and_false_positive_guards():
    # 1. JSX className={cn(...)} + blur-[110px] + @property --angle + inset left border
    jsx = """
    export function Hero() {
      return (
        <div className={cn("backdrop-blur-md shadow-[inset_4px_0_0_#a855f7]")}>
          <div className="blur-[110px]" />
          <button className={cn("bg-gradient-to-r from-purple-600 to-cyan-500")}>Deploy</button>
        </div>
      );
    }
    /* @property --beam-angle { syntax: '<angle>'; } */
    """
    rep = analyze_content(jsx, kind="tsx")
    assert rep["elements"]["02"]["detected"] is True
    assert rep["elements"]["03"]["detected"] is True
    assert rep["elements"]["08"]["detected"] is True
    assert any(h["line"] for h in rep["elements"]["08"]["hits"])

    # 2. Long human essay with 4 em-dashes across ~240 words should NOT trigger Element 14
    essay = (
        "When we rebuilt the municipal water pump controller in 2019, every valve actuator "
        "reported pressure over serial lines — mostly 9600 baud RS-485 loops buried under concrete. "
        "Technicians carried laminated wiring charts because wireless links failed inside flooded vaults. "
        "Each morning the shift lead walked the intake gallery — checking gaskets, clearing silt traps, "
        "and logging flow rates on waterproof paper before entering totals into the ledger. "
        "Over six winters, two sensors drifted by half a bar — enough to skew night-time leak estimates "
        "until someone compared the reservoir drop against the downstream meter readings. "
        "Calibration took forty minutes with a deadweight tester — tedious work, yet reliable and easy "
        "for any apprentice plumber to repeat without proprietary diagnostic cables or cloud accounts. "
        "Nothing about the control loop needed magic; it needed brass fittings, clean threads, and steady voltage."
    )
    essay_rep = analyze_content(essay, kind="markdown")
    assert essay_rep["elements"]["14"]["detected"] is False

    # 3. Normal square brand icon SVG inside <h1> should NOT trigger Element 07 underline
    icon_h1 = """
    <h1>
      <svg viewBox="0 0 24 24" width="20" height="20"><path d="M4 12 C8 4 16 4 20 12" /></svg>
      Acme Ledger
    </h1>
    """
    icon_rep = analyze_content(icon_h1, kind="html")
    assert icon_rep["elements"]["07"]["detected"] is False


def test_http_api_persistence_compare_and_leaderboard(tmp_path):
    db_file = tmp_path / "slopbench_test.db"
    app = create_app(db_path=db_file)
    client = TestClient(app)

    assert client.get("/health").status_code == 200
    assert client.get("/").status_code == 200
    assert "EXO Slopbench" in client.get("/llms.txt").text
    assert "Slopstrap" in client.get("/spec.md").text

    r1 = client.post(
        "/api/analyze",
        json={
            "content": PRESETS["yc"],
            "label": "YC Draft",
            "agent_name": "claude",
            "model_name": "sonnet-4",
            "save": True,
        },
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["report"]["summary"]["elementsDetected"] == 11
    assert d1["saved"]["id"]

    r2 = client.post(
        "/api/analyze",
        json={
            "content": PRESETS["plumbing"],
            "label": "De-slopped Draft",
            "agent_name": "claude",
            "model_name": "sonnet-4",
            "save": True,
        },
    )
    assert r2.status_code == 200
    assert r2.json()["report"]["summary"]["elementsDetected"] == 0

    cmp_resp = client.post(
        "/api/compare",
        json={
            "before_content": PRESETS["yc"],
            "after_content": PRESETS["plumbing"],
            "before_label": "Draft 1",
            "after_label": "Clean",
        },
    ).json()
    assert cmp_resp["delta"]["improved"] is True
    assert cmp_resp["delta"]["elementsDetected"] == -11
    assert len(cmp_resp["resolvedElements"]) == 11

    runs = client.get("/api/runs").json()["runs"]
    assert len(runs) == 2
    run_detail = client.get(f"/api/runs/{runs[0]['id']}").json()["run"]
    assert "report" in run_detail

    lb = client.get("/api/leaderboard").json()
    assert lb["totals"]["total_runs"] == 2
    assert lb["totals"]["clean_runs"] == 1
    assert lb["by_model"][0]["name"] == "sonnet-4"

    assert client.delete(f"/api/runs/{runs[0]['id']}").status_code == 200


def test_mcp_server_tools(tmp_path, monkeypatch):
    monkeypatch.setattr(mcp_server, "DEFAULT_DB_PATH", tmp_path / "mcp_slop.db")

    tools = asyncio.run(mcp_server.mcp.list_tools())
    names = {t.name for t in tools}
    assert {
        "slopbench_analyze",
        "slopbench_file",
        "slopbench_url",
        "slopbench_compare",
        "slopbench_history",
        "slopbench_spec",
    }.issubset(names)

    res = mcp_server.slopbench_analyze(
        PRESETS["saas"],
        label="MCP SaaS Check",
        agent_name="agy",
        model_name="gemini-4",
        save=True,
    )
    assert res["run_id"]
    assert res["summary"]["elementsDetected"] == 6
    assert len(res["refactorPlan"]) == 6

    sample_file = tmp_path / "clean.html"
    sample_file.write_text(PRESETS["plumbing"], encoding="utf-8")
    f_res = mcp_server.slopbench_file(str(sample_file), agent_name="agy", model_name="gemini-4")
    assert f_res["summary"]["elementsDetected"] == 0

    cmp = mcp_server.slopbench_compare(PRESETS["saas"], PRESETS["plumbing"])
    assert cmp["delta"]["elementsDetected"] == -6

    hist = mcp_server.slopbench_history(limit=10)
    assert len(hist["runs"]) == 2
    assert hist["leaderboard"]["totals"]["total_runs"] == 2

    spec = mcp_server.slopbench_spec()
    assert len(spec["elements"]) == 14


def test_live_playwright_url_scanner(tmp_path):
    html_doc = f"<!doctype html><html><body>{PRESETS['overdrive']}</body></html>".encode("utf-8")

    class _Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html_doc)))
            self.end_headers()
            self.wfile.write(html_doc)

        def log_message(self, format, *args):
            return

    class _ReusableTCP(socketserver.TCPServer):
        allow_reuse_address = True

    with _ReusableTCP(("127.0.0.1", 0), _Handler) as httpd:
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        try:
            rep = scan_url_live(f"http://127.0.0.1:{port}/", wait_ms=200)
            assert rep["sourceMode"] == "live"
            assert rep["summary"]["elementsDetected"] == 14
            assert rep["liveMeta"]["renderer"] == "chromium-playwright"

            app = create_app(db_path=tmp_path / "url_scan.db")
            client = TestClient(app)
            api_resp = client.post(
                "/api/scan-url",
                json={"url": f"http://127.0.0.1:{port}/", "wait_ms": 200, "save": True},
            )
            assert api_resp.status_code == 200
            assert api_resp.json()["report"]["summary"]["elementsDetected"] == 14
        finally:
            httpd.shutdown()


def test_stdio_mcp_handshake(tmp_path):
    import os
    from mcp import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    env = {**os.environ, "SLOPBENCH_DB": str(tmp_path / "stdio_handshake.db")}
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(EXT_DIR / "mcp_server.py")],
        cwd=str(EXT_DIR),
        env=env,
    )

    async def _run():
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools_resp = await session.list_tools()
                names = {t.name for t in tools_resp.tools}
                assert "slopbench_analyze" in names
                call_resp = await session.call_tool(
                    "slopbench_analyze",
                    {"content": PRESETS["yc"], "label": "Stdio Handshake", "save": True},
                )
                assert call_resp.isError is False
                return call_resp

    result = asyncio.run(_run())
    assert result.content


def test_dashboard_ui_end_to_end(tmp_path):
    import json
    import socket
    import time
    import uvicorn
    from playwright.sync_api import sync_playwright

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]

    app = create_app(db_path=tmp_path / "ui_e2e.db")
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    try:
        for _ in range(40):
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.1)

        console_errors = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                page.on("pageerror", lambda err: console_errors.append(str(err)))
                page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle", timeout=15000)
                page.wait_for_function(
                    "() => document.getElementById('elementsDetectedVal')?.textContent === '6'",
                    timeout=5000,
                )
                page.click('[data-preset="overdrive"]')
                page.wait_for_function(
                    "() => document.getElementById('elementsDetectedVal')?.textContent === '14'",
                    timeout=5000,
                )
                page.click('#saveRunBtn')
                page.click('[data-tab="history"]')
                page.wait_for_function(
                    "() => document.getElementById('lbTotalRuns')?.textContent === '1'",
                    timeout=5000,
                )
            finally:
                browser.close()
        assert console_errors == []
    finally:
        server.should_exit = True
        thread.join(timeout=5)


def test_cli_and_package_files(tmp_path, capsys):
    assert (EXT_DIR / "LICENSE").is_file()
    assert (EXT_DIR / "pyproject.toml").is_file()
    skill_text = (EXT_DIR / "skills" / "slopbench" / "SKILL.md").read_text(encoding="utf-8")
    assert "slopstrap.mikelacher.com" in skill_text

    before_file = tmp_path / "before.html"
    after_file = tmp_path / "after.html"
    before_file.write_text(PRESETS["overdrive"], encoding="utf-8")
    after_file.write_text(PRESETS["plumbing"], encoding="utf-8")

    assert cli.main(["analyze", str(before_file), "--json"]) == 0
    out_analyze = capsys.readouterr().out
    assert '"elementsDetected": 14' in out_analyze

    assert cli.main(["compare", str(before_file), str(after_file), "--json"]) == 0
    out_compare = capsys.readouterr().out
    assert '"slopstrapIndex": 0' in out_compare

    assert cli.main(["spec", "--json"]) == 0
    out_spec = capsys.readouterr().out
    assert "https://slopstrap.mikelacher.com/" in out_spec

