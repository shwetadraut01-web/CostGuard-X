import json
import os
import shutil
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from src.utils.logger import get_logger

logger = get_logger("SQLiteStore")

DEFAULT_DB_PATH = os.path.join("data", "costguard.db")


class SQLiteStore:
    """Lightweight SQLite persistence for pipeline snapshots, alerts, and backups."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path) or ".", exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS pipeline_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    data_dir TEXT NOT NULL,
                    total_spend REAL,
                    anomalies_count INTEGER,
                    waste_count INTEGER,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS alerts_state (
                    alert_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    snoozed_until TEXT,
                    updated_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def save_pipeline_run(self, data_dir: str, payload: Dict[str, Any]) -> None:
        kpis = payload.get("summary_kpis", {})
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO pipeline_runs (created_at, data_dir, total_spend, anomalies_count, waste_count, payload_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now(timezone.utc).isoformat(),
                    data_dir,
                    float(kpis.get("total_spend", 0.0)),
                    int(kpis.get("total_anomalies", 0)),
                    int(kpis.get("total_waste_cases", 0)),
                    json.dumps(payload, default=str),
                ),
            )
            conn.commit()

    def load_latest_pipeline_run(self) -> Optional[Dict[str, Any]]:
        try:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT payload_json FROM pipeline_runs ORDER BY id DESC LIMIT 1"
                ).fetchone()
                if row:
                    return json.loads(row["payload_json"])
        except Exception as exc:
            logger.warning(f"Failed to load pipeline run from SQLite: {exc}")
        return None

    def save_alerts(self, alerts: List[Dict[str, Any]]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            for a in alerts:
                conn.execute(
                    """
                    INSERT INTO alerts_state (alert_id, status, snoozed_until, updated_at, payload_json)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(alert_id) DO UPDATE SET
                        status=excluded.status,
                        snoozed_until=excluded.snoozed_until,
                        updated_at=excluded.updated_at,
                        payload_json=excluded.payload_json
                    """,
                    (a["alert_id"], a.get("status", "Active"), a.get("snoozed_until"), now, json.dumps(a, default=str)),
                )
            conn.commit()

    def load_alerts(self) -> List[Dict[str, Any]]:
        try:
            with self._connect() as conn:
                rows = conn.execute("SELECT payload_json FROM alerts_state ORDER BY updated_at DESC").fetchall()
                return [json.loads(r["payload_json"]) for r in rows]
        except Exception:
            return []

    def create_backup(self, backup_dir: str = os.path.join("data", "backups")) -> str:
        os.makedirs(backup_dir, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        dest = os.path.join(backup_dir, f"costguard_backup_{ts}.db")
        if os.path.exists(self.db_path):
            shutil.copy2(self.db_path, dest)
        return dest
