"""SQLite persistence for complete BriefReady workspaces.

The database stores a versioned JSON snapshot so reopening a project restores
all editable state, not only the source request.
"""
from __future__ import annotations
import json, os, sqlite3
from pathlib import Path
from datetime import datetime, timezone

SCHEMA_VERSION = 2

def db_path() -> Path:
    return Path(os.getenv("BRIEFREADY_DB_PATH", str(Path(__file__).parent / "briefready.db"))).expanduser()

def connect():
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("""CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        domain TEXT NOT NULL,
        original_request TEXT NOT NULL,
        payload_json TEXT NOT NULL,
        schema_version INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""")
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(projects)")}
    if "schema_version" not in cols:
        conn.execute("ALTER TABLE projects ADD COLUMN schema_version INTEGER NOT NULL DEFAULT 1")
    conn.commit()
    return conn

def save_project(title: str, domain: str, original_request: str, payload: dict, project_id: int | None = None) -> int:
    if not str(title).strip(): raise ValueError("Project title is required.")
    if not str(original_request).strip(): raise ValueError("Original request is required.")
    if not isinstance(payload, dict): raise TypeError("Workspace payload must be a dictionary.")
    now = datetime.now(timezone.utc).isoformat()
    encoded = json.dumps({**payload, "schema_version": SCHEMA_VERSION}, ensure_ascii=False, default=str)
    conn = connect()
    try:
        if project_id is not None:
            cur = conn.execute("UPDATE projects SET title=?,domain=?,original_request=?,payload_json=?,schema_version=?,updated_at=? WHERE id=?",
                (title.strip(), domain, original_request, encoded, SCHEMA_VERSION, now, int(project_id)))
            if cur.rowcount:
                conn.commit(); return int(project_id)
        cur = conn.execute("INSERT INTO projects(title,domain,original_request,payload_json,schema_version,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
            (title.strip(), domain, original_request, encoded, SCHEMA_VERSION, now, now))
        conn.commit(); return int(cur.lastrowid)
    finally: conn.close()

def list_projects(limit: int = 100) -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute("SELECT id,title,domain,created_at,updated_at FROM projects ORDER BY updated_at DESC LIMIT ?", (max(1,min(int(limit),500)),)).fetchall()
        return [dict(r) for r in rows]
    finally: conn.close()

def load_project(project_id: int) -> dict | None:
    conn = connect()
    try:
        row = conn.execute("SELECT * FROM projects WHERE id=?", (int(project_id),)).fetchone()
        if not row: return None
        result = dict(row)
        try: result["payload"] = json.loads(result.pop("payload_json"))
        except (json.JSONDecodeError, TypeError) as exc: raise ValueError(f"Saved project #{project_id} contains unreadable workspace data.") from exc
        result["payload"].setdefault("schema_version", result.get("schema_version", 1))
        return result
    finally: conn.close()

def delete_project(project_id: int) -> bool:
    conn = connect()
    try:
        cur = conn.execute("DELETE FROM projects WHERE id=?", (int(project_id),)); conn.commit(); return cur.rowcount > 0
    finally: conn.close()
