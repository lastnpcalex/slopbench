"""SQLite WAL persistence for Slopbench runs, agent telemetry, and leaderboard queries."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class SlopbenchStore:
    """Stores Slopbench audit reports and aggregates agent/model benchmarks."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS bench_runs (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    label TEXT NOT NULL DEFAULT '',
                    target TEXT NOT NULL DEFAULT '',
                    agent_name TEXT NOT NULL DEFAULT '',
                    model_name TEXT NOT NULL DEFAULT '',
                    conversation_id TEXT NOT NULL DEFAULT '',
                    detected_count INTEGER NOT NULL,
                    slop_index INTEGER NOT NULL,
                    total_instances INTEGER NOT NULL,
                    tier_label TEXT NOT NULL,
                    tier_cls TEXT NOT NULL,
                    input_chars INTEGER NOT NULL DEFAULT 0,
                    input_lines INTEGER NOT NULL DEFAULT 0,
                    input_sha256 TEXT NOT NULL DEFAULT '',
                    input_preview TEXT NOT NULL DEFAULT '',
                    category_scores_json TEXT NOT NULL,
                    report_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_bench_runs_created ON bench_runs(created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_bench_runs_agent ON bench_runs(agent_name);
                CREATE INDEX IF NOT EXISTS idx_bench_runs_model ON bench_runs(model_name);
                """
            )

    def save_run(
        self,
        report: Dict[str, Any],
        *,
        raw_content: str = "",
        source_type: str = "api",
        kind: str = "auto",
        label: str = "",
        target: str = "",
        agent_name: str = "",
        model_name: str = "",
        conversation_id: str = "",
    ) -> Dict[str, Any]:
        run_id = uuid.uuid4().hex[:12]
        created_at = report.get("generatedAt") or _utc_now()
        summary = report["summary"]
        raw_str = str(raw_content or "")
        preview = raw_str[:6000]
        sha = hashlib.sha256(raw_str.encode("utf-8", errors="replace")).hexdigest() if raw_str else ""

        row = {
            "id": run_id,
            "created_at": created_at,
            "source_type": str(source_type or "api")[:32],
            "kind": str(kind or "auto")[:32],
            "label": str(label or "")[:160],
            "target": str(target or "")[:300],
            "agent_name": str(agent_name or "")[:80],
            "model_name": str(model_name or "")[:120],
            "conversation_id": str(conversation_id or "")[:120],
            "detected_count": int(summary["elementsDetected"]),
            "slop_index": int(summary["slopstrapIndex"]),
            "total_instances": int(summary["totalInstances"]),
            "tier_label": str(summary["tier"]),
            "tier_cls": str(summary.get("tierCls", "tier-0")),
            "input_chars": len(raw_str),
            "input_lines": len(raw_str.splitlines()) if raw_str else 0,
            "input_sha256": sha,
            "input_preview": preview,
            "category_scores_json": json.dumps(report.get("categories", [])),
            "report_json": json.dumps(report),
        }

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO bench_runs (
                    id, created_at, source_type, kind, label, target,
                    agent_name, model_name, conversation_id,
                    detected_count, slop_index, total_instances,
                    tier_label, tier_cls, input_chars, input_lines,
                    input_sha256, input_preview, category_scores_json, report_json
                ) VALUES (
                    :id, :created_at, :source_type, :kind, :label, :target,
                    :agent_name, :model_name, :conversation_id,
                    :detected_count, :slop_index, :total_instances,
                    :tier_label, :tier_cls, :input_chars, :input_lines,
                    :input_sha256, :input_preview, :category_scores_json, :report_json
                )
                """,
                row,
            )
        return self.get_run(run_id)  # type: ignore[return-value]

    def _row_to_summary(self, r: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": r["id"],
            "created_at": r["created_at"],
            "source_type": r["source_type"],
            "kind": r["kind"],
            "label": r["label"],
            "target": r["target"],
            "agent_name": r["agent_name"],
            "model_name": r["model_name"],
            "conversation_id": r["conversation_id"],
            "detected_count": r["detected_count"],
            "slop_index": r["slop_index"],
            "total_instances": r["total_instances"],
            "tier_label": r["tier_label"],
            "tier_cls": r["tier_cls"],
            "input_chars": r["input_chars"],
            "input_lines": r["input_lines"],
            "input_sha256": r["input_sha256"],
            "categories": json.loads(r["category_scores_json"]),
        }

    def list_runs(
        self,
        *,
        limit: int = 30,
        offset: int = 0,
        agent_name: str = "",
        model_name: str = "",
        source_type: str = "",
        q: str = "",
    ) -> List[Dict[str, Any]]:
        limit = max(1, min(200, int(limit)))
        offset = max(0, int(offset))
        clauses = []
        params: List[Any] = []
        if agent_name.strip():
            clauses.append("LOWER(agent_name) = LOWER(?)")
            params.append(agent_name.strip())
        if model_name.strip():
            clauses.append("LOWER(model_name) LIKE LOWER(?)")
            params.append(f"%{model_name.strip()}%")
        if source_type.strip():
            clauses.append("LOWER(source_type) = LOWER(?)")
            params.append(source_type.strip())
        if q.strip():
            clauses.append("(LOWER(label) LIKE LOWER(?) OR LOWER(target) LIKE LOWER(?) OR LOWER(agent_name) LIKE LOWER(?) OR LOWER(model_name) LIKE LOWER(?))")
            pat = f"%{q.strip()}%"
            params.extend([pat, pat, pat, pat])

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT * FROM bench_runs {where} ORDER BY created_at DESC, rowid DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._row_to_summary(r) for r in rows]

    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            r = conn.execute("SELECT * FROM bench_runs WHERE id = ?", (run_id,)).fetchone()
        if not r:
            return None
        out = self._row_to_summary(r)
        out["input_preview"] = r["input_preview"]
        out["report"] = json.loads(r["report_json"])
        return out

    def delete_run(self, run_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM bench_runs WHERE id = ?", (run_id,))
            return cur.rowcount > 0

    def leaderboard(self, limit: int = 20) -> Dict[str, Any]:
        with self._connect() as conn:
            totals = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_runs,
                    COALESCE(AVG(slop_index), 0) AS avg_slop_index,
                    COALESCE(AVG(detected_count), 0) AS avg_detected,
                    SUM(CASE WHEN detected_count = 0 THEN 1 ELSE 0 END) AS clean_runs
                FROM bench_runs
                """
            ).fetchone()

            by_model = conn.execute(
                """
                SELECT
                    CASE WHEN model_name = '' THEN '(unspecified)' ELSE model_name END AS name,
                    COUNT(*) AS runs,
                    ROUND(AVG(slop_index), 1) AS avg_index,
                    ROUND(AVG(detected_count), 1) AS avg_detected,
                    MIN(slop_index) AS best_index,
                    MAX(slop_index) AS worst_index,
                    SUM(CASE WHEN detected_count = 0 THEN 1 ELSE 0 END) AS clean_runs
                FROM bench_runs
                GROUP BY name
                ORDER BY avg_index ASC, runs DESC
                LIMIT ?
                """,
                (max(1, min(100, int(limit))),),
            ).fetchall()

            by_agent = conn.execute(
                """
                SELECT
                    CASE WHEN agent_name = '' THEN '(anonymous)' ELSE agent_name END AS name,
                    COUNT(*) AS runs,
                    ROUND(AVG(slop_index), 1) AS avg_index,
                    ROUND(AVG(detected_count), 1) AS avg_detected,
                    MIN(slop_index) AS best_index,
                    MAX(slop_index) AS worst_index,
                    SUM(CASE WHEN detected_count = 0 THEN 1 ELSE 0 END) AS clean_runs
                FROM bench_runs
                GROUP BY name
                ORDER BY avg_index ASC, runs DESC
                LIMIT ?
                """,
                (max(1, min(100, int(limit))),),
            ).fetchall()

            recent_reports = conn.execute(
                "SELECT report_json FROM bench_runs ORDER BY created_at DESC LIMIT 200"
            ).fetchall()

        element_hits: Dict[str, Dict[str, Any]] = {}
        for row in recent_reports:
            try:
                rep = json.loads(row["report_json"])
                for code, entry in (rep.get("elements") or {}).items():
                    if entry.get("detected"):
                        stat = element_hits.setdefault(
                            code,
                            {"code": code, "name": entry.get("name", code), "runs_triggered": 0, "total_instances": 0},
                        )
                        stat["runs_triggered"] += 1
                        stat["total_instances"] += int(entry.get("count", 0))
            except (ValueError, TypeError):
                continue

        top_elements = sorted(
            element_hits.values(),
            key=lambda x: (-x["runs_triggered"], -x["total_instances"]),
        )

        return {
            "totals": {
                "total_runs": int(totals["total_runs"]),
                "avg_slop_index": round(float(totals["avg_slop_index"]), 1),
                "avg_detected": round(float(totals["avg_detected"]), 1),
                "clean_runs": int(totals["clean_runs"] or 0),
            },
            "by_model": [dict(r) for r in by_model],
            "by_agent": [dict(r) for r in by_agent],
            "top_elements": top_elements,
        }
