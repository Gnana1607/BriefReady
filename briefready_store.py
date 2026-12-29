"""Persistent, owner-scoped BriefReady workspaces (SQLite locally, PostgreSQL in deployment)."""
from __future__ import annotations
import hashlib, hmac, json, os, secrets
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

SCHEMA_VERSION = 4
_ENGINE: Engine | None = None

def database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    if url:
        return url
    if os.name == "nt":
        default_root = Path(os.getenv("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
    else:
        default_root = Path(os.getenv("XDG_DATA_HOME", str(Path.home() / ".local" / "share")))
    default_path = default_root / "BriefReady" / "briefready.db"
    path = Path(os.getenv("BRIEFREADY_DB_PATH", str(default_path))).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    return "sqlite:///" + str(path)

def _engine() -> Engine:
    global _ENGINE
    url = database_url()
    if _ENGINE is None or str(_ENGINE.url) != url:
        if _ENGINE is not None:
            _ENGINE.dispose()
        _ENGINE = create_engine(url, pool_pre_ping=True, future=True)
    return _ENGINE

def _is_postgres() -> bool:
    return _engine().dialect.name == "postgresql"


def database_backend() -> str:
    """Return the active storage backend without exposing connection details."""
    return "PostgreSQL" if _is_postgres() else "SQLite"


def migrate_to_public_demo_workspace() -> None:
    """Move existing workspace and client-response ownership into public owner 0.

    The no-login evaluator build is intentionally shared. This migration keeps
    projects created under the former demo/login accounts visible after auth is
    removed; it also keeps their client invitation and response associations valid.
    """
    init_store()
    with _engine().begin() as c:
        c.execute(text("UPDATE projects SET owner_id=0 WHERE owner_id IS NULL OR owner_id<>0"))
        c.execute(text("UPDATE client_invites SET owner_id=0 WHERE owner_id IS NULL OR owner_id<>0"))
        c.execute(text("UPDATE client_responses SET owner_id=0 WHERE owner_id IS NULL OR owner_id<>0"))

def init_store() -> None:
    identity = "BIGSERIAL PRIMARY KEY" if _is_postgres() else "INTEGER PRIMARY KEY AUTOINCREMENT"
    with _engine().begin() as c:
        c.execute(text(f"""CREATE TABLE IF NOT EXISTS users (
            id {identity}, email VARCHAR(320) NOT NULL UNIQUE, password_hash VARCHAR(256) NOT NULL,
            created_at VARCHAR(40) NOT NULL)"""))
        c.execute(text(f"""CREATE TABLE IF NOT EXISTS projects (
            id {identity}, owner_id BIGINT, title TEXT NOT NULL, domain TEXT NOT NULL,
            original_request TEXT NOT NULL, payload_json TEXT NOT NULL,
            schema_version INTEGER NOT NULL DEFAULT 1, created_at VARCHAR(40) NOT NULL,
            updated_at VARCHAR(40) NOT NULL)"""))
        # Additive migrations preserve older local and hosted databases.
        if _is_postgres():
            c.execute(text("ALTER TABLE projects ADD COLUMN IF NOT EXISTS owner_id BIGINT"))
            c.execute(text("ALTER TABLE projects ADD COLUMN IF NOT EXISTS schema_version INTEGER NOT NULL DEFAULT 1"))
        else:
            cols = {r["name"] for r in c.execute(text("PRAGMA table_info(projects)")).mappings()}
            if "owner_id" not in cols:
                c.execute(text("ALTER TABLE projects ADD COLUMN owner_id BIGINT"))
            if "schema_version" not in cols:
                c.execute(text("ALTER TABLE projects ADD COLUMN schema_version INTEGER NOT NULL DEFAULT 1"))
        # Legacy unowned records are preserved under owner 0 rather than exposed
        # to the first authenticated account that happens to sign in.
        c.execute(text("UPDATE projects SET owner_id=0 WHERE owner_id IS NULL"))
        c.execute(text("CREATE INDEX IF NOT EXISTS idx_projects_owner_updated ON projects(owner_id, updated_at)"))
        c.execute(text(f"""CREATE TABLE IF NOT EXISTS client_invites (
            id {identity}, token_hash VARCHAR(64) NOT NULL UNIQUE, project_id BIGINT NOT NULL,
            owner_id BIGINT NOT NULL, created_at VARCHAR(40) NOT NULL,
            expires_at VARCHAR(40) NOT NULL, revoked_at VARCHAR(40))"""))
        c.execute(text(f"""CREATE TABLE IF NOT EXISTS client_responses (
            id {identity}, invite_id BIGINT NOT NULL, project_id BIGINT NOT NULL,
            owner_id BIGINT NOT NULL, question_id VARCHAR(40) NOT NULL,
            answer TEXT NOT NULL, submitted_at VARCHAR(40) NOT NULL,
            integrated_at VARCHAR(40), reviewer_decision VARCHAR(32), reviewer_notes TEXT)"""))
        c.execute(text("CREATE INDEX IF NOT EXISTS idx_client_invites_project ON client_invites(project_id, owner_id)"))
        c.execute(text("CREATE INDEX IF NOT EXISTS idx_client_responses_project ON client_responses(project_id, owner_id, integrated_at)"))

def _password_hash(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return salt.hex() + "$" + digest.hex()

def _verify_password(password: str, encoded: str) -> bool:
    try:
        salt_hex, digest_hex = encoded.split("$", 1)
        candidate = _password_hash(password, bytes.fromhex(salt_hex)).split("$", 1)[1]
        return hmac.compare_digest(candidate, digest_hex)
    except (ValueError, TypeError):
        return False

def register_user(email: str, password: str) -> int:
    init_store(); email = email.strip().lower()
    if "@" not in email or len(email) > 320: raise ValueError("Enter a valid email address.")
    if len(password) < 10: raise ValueError("Use a password with at least 10 characters.")
    now = datetime.now(timezone.utc).isoformat()
    try:
        with _engine().begin() as c:
            statement = "INSERT INTO users(email,password_hash,created_at) VALUES(:e,:p,:t)"
            if _is_postgres():
                result = c.execute(text(statement + " RETURNING id"),
                                   {"e":email,"p":_password_hash(password),"t":now})
                return int(result.scalar_one())
            result = c.execute(text(statement), {"e":email,"p":_password_hash(password),"t":now})
            return int(result.lastrowid or c.execute(text("SELECT id FROM users WHERE email=:e"), {"e":email}).scalar_one())
    except Exception as exc:
        if "unique" in str(exc).lower() or "duplicate" in str(exc).lower():
            raise ValueError("An account with this email already exists.") from exc
        raise

def authenticate_user(email: str, password: str) -> dict | None:
    init_store()
    with _engine().connect() as c:
        row = c.execute(text("SELECT id,email,password_hash FROM users WHERE email=:e"), {"e":email.strip().lower()}).mappings().first()
    if not row or not _verify_password(password, row["password_hash"]): return None
    return {"id":int(row["id"]),"email":row["email"]}

def _owner(owner_id):
    # Unauthenticated public demo mode uses the shared owner-0 workspace on
    # both SQLite and PostgreSQL. Authenticated callers may still pass explicit IDs.
    if owner_id is None:
        return 0
    return int(owner_id)

def save_project(title: str, domain: str, original_request: str, payload: dict, project_id: int | None = None, owner_id: int | None = None) -> int:
    init_store(); owner = _owner(owner_id)
    if not str(title).strip(): raise ValueError("Project title is required.")
    if not str(original_request).strip(): raise ValueError("Original request is required.")
    if not isinstance(payload, dict): raise TypeError("Workspace payload must be a dictionary.")
    now = datetime.now(timezone.utc).isoformat()
    encoded = json.dumps({**payload, "schema_version": SCHEMA_VERSION}, ensure_ascii=False, default=str)
    with _engine().begin() as c:
        if project_id is not None:
            cur = c.execute(text("UPDATE projects SET title=:title,domain=:domain,original_request=:req,payload_json=:payload,schema_version=:sv,updated_at=:now WHERE id=:id AND owner_id=:owner"),
                {"title":title.strip(),"domain":domain,"req":original_request,"payload":encoded,"sv":SCHEMA_VERSION,"now":now,"id":int(project_id),"owner":owner})
            if cur.rowcount:
                return int(project_id)
            raise ValueError("The selected project does not exist in this account's workspace.")
        statement = "INSERT INTO projects(owner_id,title,domain,original_request,payload_json,schema_version,created_at,updated_at) VALUES(:owner,:title,:domain,:req,:payload,:sv,:now,:now)"
        params = {"owner":owner,"title":title.strip(),"domain":domain,"req":original_request,"payload":encoded,"sv":SCHEMA_VERSION,"now":now}
        if _is_postgres():
            result = c.execute(text(statement + " RETURNING id"), params)
            return int(result.scalar_one())
        result = c.execute(text(statement), params)
        return int(result.lastrowid)

def list_projects(limit: int = 100, owner_id: int | None = None) -> list[dict]:
    init_store(); owner = _owner(owner_id)
    with _engine().connect() as c:
        rows = c.execute(text("SELECT id,title,domain,created_at,updated_at FROM projects WHERE owner_id=:owner ORDER BY updated_at DESC LIMIT :lim"), {"owner":owner,"lim":max(1,min(int(limit),500))}).mappings().all()
        return [dict(r) for r in rows]

def load_project(project_id: int, owner_id: int | None = None) -> dict | None:
    init_store(); owner = _owner(owner_id)
    with _engine().connect() as c:
        row = c.execute(text("SELECT * FROM projects WHERE id=:id AND owner_id=:owner"), {"id":int(project_id),"owner":owner}).mappings().first()
    if not row: return None
    result = dict(row)
    try: result["payload"] = json.loads(result.pop("payload_json"))
    except (json.JSONDecodeError, TypeError) as exc: raise ValueError(f"Saved project #{project_id} contains unreadable workspace data.") from exc
    result["payload"].setdefault("schema_version", result.get("schema_version", 1))
    return result

def delete_project(project_id: int, owner_id: int | None = None) -> bool:
    init_store(); owner = _owner(owner_id)
    with _engine().begin() as c:
        exists = c.execute(text("SELECT 1 FROM projects WHERE id=:id AND owner_id=:owner"),
                            {"id": int(project_id), "owner": owner}).first()
        if not exists:
            return False
        # Client answers and invitation hashes are private project data too.
        c.execute(text("DELETE FROM client_responses WHERE project_id=:id AND owner_id=:owner"),
                  {"id": int(project_id), "owner": owner})
        c.execute(text("DELETE FROM client_invites WHERE project_id=:id AND owner_id=:owner"),
                  {"id": int(project_id), "owner": owner})
        cur = c.execute(text("DELETE FROM projects WHERE id=:id AND owner_id=:owner"),
                        {"id": int(project_id), "owner": owner})
        return cur.rowcount > 0


# Client clarification links are project-scoped bearer tokens. Only a SHA-256
# digest is stored; the raw token is shown once to the project owner.
def create_client_invite(project_id: int, owner_id: int, ttl_days: int = 7) -> tuple[str, str]:
    from datetime import timedelta
    if not 1 <= int(ttl_days) <= 30:
        raise ValueError("Client links must expire within 1 to 30 days.")
    project = load_project(project_id, owner_id=owner_id)
    if not project:
        raise ValueError("The selected project does not exist in this account's workspace.")
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=int(ttl_days))
    with _engine().begin() as c:
        c.execute(text("UPDATE client_invites SET revoked_at=:now WHERE project_id=:pid AND owner_id=:owner AND revoked_at IS NULL"),
                  {"now": now.isoformat(), "pid": int(project_id), "owner": int(owner_id)})
        c.execute(text("INSERT INTO client_invites(token_hash,project_id,owner_id,created_at,expires_at,revoked_at) VALUES(:h,:pid,:owner,:created,:expires,NULL)"),
                  {"h": token_hash, "pid": int(project_id), "owner": int(owner_id), "created": now.isoformat(), "expires": expires.isoformat()})
    return token, expires.isoformat()


def get_client_invite(token: str) -> dict | None:
    init_store()
    token = str(token or "").strip()
    if len(token) < 32 or len(token) > 256:
        return None
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc).isoformat()
    with _engine().connect() as c:
        invite = c.execute(text("SELECT id,project_id,owner_id,expires_at,revoked_at FROM client_invites WHERE token_hash=:h"),
                           {"h": token_hash}).mappings().first()
    if not invite or invite["revoked_at"] is not None or str(invite["expires_at"]) <= now:
        return None
    project = load_project(int(invite["project_id"]), owner_id=int(invite["owner_id"]))
    if not project:
        return None
    payload = project.get("payload", {}) or {}
    questions = []
    for q in payload.get("client_clarifications", []) or []:
        if not q.get("Include", True):
            continue
        if str(q.get("Clarification status", "Open")) in ("Resolved", "Rejected"):
            continue
        questions.append({"id": str(q.get("ID", "")), "topic": str(q.get("Topic", "General")),
                          "question": str(q.get("Question", ""))})
    return {"invite_id": int(invite["id"]), "project_id": int(invite["project_id"]),
            "owner_id": int(invite["owner_id"]), "project_title": str(project.get("title", "Client project")),
            "domain": str(project.get("domain", "Other")), "questions": questions,
            "expires_at": str(invite["expires_at"])}


def submit_client_response(token: str, question_id: str, answer: str) -> int:
    invite = get_client_invite(token)
    if not invite:
        raise ValueError("This client link is invalid, expired or revoked. Ask the project owner for a new link.")
    answer = str(answer or "").strip()
    if not answer:
        raise ValueError("Enter an answer before submitting.")
    if len(answer) > 10000:
        raise ValueError("Please keep the answer under 10,000 characters.")
    if not any(q["id"] == str(question_id) for q in invite["questions"]):
        raise ValueError("This question is no longer open on the shared project.")
    now = datetime.now(timezone.utc).isoformat()
    with _engine().begin() as c:
        statement = "INSERT INTO client_responses(invite_id,project_id,owner_id,question_id,answer,submitted_at,integrated_at,reviewer_decision,reviewer_notes) VALUES(:iid,:pid,:owner,:qid,:answer,:now,NULL,NULL,NULL)"
        params = {"iid": invite["invite_id"], "pid": invite["project_id"], "owner": invite["owner_id"],
                  "qid": str(question_id), "answer": answer, "now": now}
        if _is_postgres():
            return int(c.execute(text(statement + " RETURNING id"), params).scalar_one())
        result = c.execute(text(statement), params)
        return int(result.lastrowid)


def list_client_responses(project_id: int, owner_id: int, pending_only: bool = True) -> list[dict]:
    init_store()
    query = "SELECT id,question_id,answer,submitted_at,integrated_at,reviewer_decision,reviewer_notes FROM client_responses WHERE project_id=:pid AND owner_id=:owner"
    if pending_only:
        query += " AND integrated_at IS NULL"
    query += " ORDER BY submitted_at ASC"
    with _engine().connect() as c:
        rows = c.execute(text(query), {"pid": int(project_id), "owner": int(owner_id)}).mappings().all()
    return [dict(r) for r in rows]


def mark_client_response_integrated(response_id: int, owner_id: int, decision: str, notes: str = "") -> bool:
    init_store()
    if decision not in ("Accepted", "Needs follow-up", "Rejected"):
        raise ValueError("Choose Accepted, Needs follow-up or Rejected.")
    now = datetime.now(timezone.utc).isoformat()
    with _engine().begin() as c:
        result = c.execute(text("UPDATE client_responses SET integrated_at=:now,reviewer_decision=:decision,reviewer_notes=:notes WHERE id=:id AND owner_id=:owner AND integrated_at IS NULL"),
                           {"now": now, "decision": decision, "notes": str(notes or "").strip(),
                            "id": int(response_id), "owner": int(owner_id)})
        return result.rowcount > 0
