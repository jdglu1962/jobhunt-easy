"""SQLite connection and schema management.

The database file lives in the user's app-data folder. There is no separate
database server. Queries in the rest of the app still use ``%s`` placeholders;
this module translates them for SQLite.
"""

from __future__ import annotations

import json
import logging
import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .config import Config, get_config

log = logging.getLogger("jobhunt.db")

SCHEMA_PATH = Path(__file__).resolve().parent / "sql" / "schema.sql"

_JSON_COLUMNS = frozenset(
    {"ats_config", "tags", "embedding", "metadata", "target_titles", "skills"}
)
_BOOL_COLUMNS = frozenset({"active", "focus", "is_remote"})
_NOW_RE = re.compile(r"\bNOW\(\)", re.IGNORECASE)
_ILIKE_RE = re.compile(r"\bILIKE\b", re.IGNORECASE)


class SchemaError(RuntimeError):
    """The database holds a layout this version cannot use."""


def _now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _greatest(*values: Any) -> Any:
    present = [value for value in values if value is not None]
    return max(present) if present else None


def _tags_text(value: str | None) -> str:
    if not value:
        return ""
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return value
    if isinstance(parsed, list):
        return " ".join(str(item) for item in parsed)
    return str(parsed)


def translate_sql(sql: str) -> str:
    """Turn the small amount of PostgreSQL syntax this app uses into SQLite."""
    sql = _NOW_RE.sub("now()", sql)
    sql = _ILIKE_RE.sub("LIKE", sql)
    sql = sql.replace("array_to_string(j.tags, ' ')", "tags_text(j.tags)")
    return sql.replace("%s", "?")


def adapt(value: Any) -> Any:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=UTC)
        return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return value


def decode_row(row: sqlite3.Row) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key in row.keys():
        value = row[key]
        if key in _JSON_COLUMNS and isinstance(value, str) and value[:1] in "[{":
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                pass
        elif key in _BOOL_COLUMNS and isinstance(value, int) and not isinstance(value, bool):
            value = bool(value)
        out[key] = value
    return out


class Cursor:
    """Buffers query rows immediately so a later commit is not blocked."""

    def __init__(self, raw: sqlite3.Cursor):
        self._raw = raw
        self._rows: list[dict[str, Any]] | None = None
        self._index = 0

    def __enter__(self) -> Cursor:
        return self

    def __exit__(self, *_exc: object) -> None:
        self._raw.close()

    def execute(self, sql: str, params: tuple | list = ()) -> Cursor:
        self._raw.execute(translate_sql(sql), tuple(adapt(p) for p in params))
        self._index = 0
        if self._raw.description is not None:
            self._rows = [decode_row(row) for row in self._raw.fetchall()]
        else:
            self._rows = None
        return self

    def fetchone(self) -> dict[str, Any] | None:
        if not self._rows or self._index >= len(self._rows):
            return None
        row = self._rows[self._index]
        self._index += 1
        return row

    def fetchall(self) -> list[dict[str, Any]]:
        if not self._rows:
            return []
        rows = self._rows[self._index :]
        self._index = len(self._rows)
        return rows

    @property
    def description(self):
        return self._raw.description

    @property
    def rowcount(self) -> int:
        return self._raw.rowcount


class Connection:
    """A small stand-in for the connection object the rest of the app expects."""

    def __init__(self, raw: sqlite3.Connection):
        self._raw = raw

    def __enter__(self) -> Connection:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        try:
            if exc_type:
                self.rollback()
            else:
                self.commit()
        finally:
            self.close()

    def cursor(self) -> Cursor:
        return Cursor(self._raw.cursor())

    def execute(self, sql: str, params: tuple | list = ()) -> Cursor:
        return self.cursor().execute(sql, params)

    def executescript(self, script: str) -> None:
        self._raw.executescript(script)

    def commit(self) -> None:
        self._raw.commit()

    def rollback(self) -> None:
        self._raw.rollback()

    def close(self) -> None:
        self._raw.close()


def _prepare(raw: sqlite3.Connection) -> None:
    raw.row_factory = sqlite3.Row
    raw.create_function("now", 0, _now_iso, deterministic=False)
    raw.create_function("tags_text", 1, _tags_text, deterministic=True)
    raw.create_function("greatest", -1, _greatest, deterministic=True)
    raw.execute("PRAGMA foreign_keys = ON")
    raw.execute("PRAGMA journal_mode = WAL")
    raw.execute("PRAGMA synchronous = NORMAL")
    raw.execute("PRAGMA busy_timeout = 60000")


def connect(cfg: Config | None = None) -> Connection:
    cfg = cfg or get_config()
    path = Path(cfg.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = sqlite3.connect(path, timeout=60, isolation_level="DEFERRED")
    _prepare(raw)
    return Connection(raw)


@contextmanager
def connection(cfg: Config | None = None) -> Iterator[Connection]:
    conn = connect(cfg)
    try:
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(cfg: Config | None = None) -> None:
    """Create any missing tables. Safe to run repeatedly."""
    with connection(cfg) as conn:
        legacy = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'candidates'"
        ).fetchone()
        if legacy:
            raise SchemaError(
                "this database was created by a pre-release multi-candidate version; "
                "move it aside and start again"
            )
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    log.info("Schema is up to date")


def reset_db(conn: Connection) -> None:
    """Delete every row. Used by tests."""
    conn.execute("PRAGMA foreign_keys = OFF")
    for statement in (
        "DELETE FROM applications",
        "DELETE FROM job_events",
        "DELETE FROM alerts",
        "DELETE FROM sync_runs",
        "DELETE FROM contacts",
        "DELETE FROM profile",
        "DELETE FROM jobs",
        "DELETE FROM target_companies",
        "DELETE FROM settings",
    ):
        conn.execute(statement)
    try:
        conn.execute("DELETE FROM sqlite_sequence")
    except sqlite3.OperationalError:
        pass
    conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()
