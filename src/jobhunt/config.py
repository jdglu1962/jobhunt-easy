"""Configuration from the environment, an optional .env file, and saved settings.

Real environment variables take priority over .env. Saved settings (the Settings
page) are applied later by settings_store.load_settings.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path.cwd() / ".env")

_TRUE = ("1", "true", "yes", "on")


def data_dir() -> Path:
    """Where this person's jobHunt data lives. Created on first use."""
    override = os.getenv("JOBHUNT_DATA_DIR", "").strip()
    if override:
        path = Path(override)
    elif sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        path = Path(base) / "jobHunt"
    elif sys.platform == "darwin":
        path = Path.home() / "Library" / "Application Support" / "jobHunt"
    else:
        base = os.environ.get("XDG_DATA_HOME", "").strip()
        path = Path(base) / "jobhunt" if base else Path.home() / ".local" / "share" / "jobhunt"
    path.mkdir(parents=True, exist_ok=True)
    return path


def default_database_path() -> str:
    explicit = os.getenv("JOBHUNT_DB", "").strip()
    if explicit:
        return explicit
    return str(data_dir() / "jobhunt.sqlite")


def _str(name: str, default: str = "") -> str:
    return os.getenv(name, "").strip() or default


def _int(name: str, default: int) -> int:
    try:
        return int(_str(name, str(default)))
    except ValueError:
        raise ValueError(f"{name} must be a whole number") from None


def _float(name: str, default: float) -> float:
    try:
        return float(_str(name, str(default)))
    except ValueError:
        raise ValueError(f"{name} must be a number") from None


def _bool(name: str, default: bool) -> bool:
    value = _str(name)
    return value.lower() in _TRUE if value else default


def _env(parser, name, default):
    return field(default_factory=lambda: parser(name, default))


@dataclass
class Config:
    database_path: str = field(default_factory=default_database_path)

    # Server. The desktop app overrides the port with a free one.
    host: str = _env(_str, "HOST", "127.0.0.1")
    port: int = _env(_int, "PORT", 8741)
    access_token: str = _env(_str, "JOBHUNT_TOKEN", "")
    allow_unauthenticated: bool = _env(_bool, "JOBHUNT_ALLOW_UNAUTHENTICATED", False)
    allowed_hosts: str = _env(_str, "ALLOWED_HOSTS", "")
    sync_interval_minutes: int = _env(_int, "SYNC_INTERVAL_MINUTES", 0)

    # Ingestion
    poll_concurrency: int = _env(_int, "POLL_CONCURRENCY", 4)
    http_timeout: float = _env(_float, "HTTP_TIMEOUT", 25.0)
    user_agent: str = _env(
        _str, "USER_AGENT", "jobHunt/1.0 (personal job search; public ATS feeds)"
    )
    close_guard_ratio: float = _env(_float, "CLOSE_GUARD_RATIO", 0.5)
    close_guard_min_floor: int = _env(_int, "CLOSE_GUARD_MIN_FLOOR", 3)
    repost_window_days: int = _env(_int, "REPOST_WINDOW_DAYS", 90)
    workday_max_jobs: int = _env(_int, "WORKDAY_MAX_JOBS", 200)
    workday_concurrency: int = _env(_int, "WORKDAY_CONCURRENCY", 2)
    workday_fetch_details: bool = _env(_bool, "WORKDAY_FETCH_DETAILS", True)

    # Matching
    match_min_score: float = _env(_float, "MATCH_MIN_SCORE", 0.20)
    warm_intro_min_score: float = _env(_float, "WARM_INTRO_MIN_SCORE", 0.42)

    # Notifications. The Settings page can replace these while the app is open.
    notify_channel: str = _env(_str, "NOTIFY_CHANNEL", "console")
    slack_webhook_url: str = _env(_str, "SLACK_WEBHOOK_URL", "")
    smtp_url: str = _env(_str, "SMTP_URL", "")
    notify_from: str = _env(_str, "NOTIFY_FROM", "jobhunt@localhost")
    notify_to: str = _env(_str, "NOTIFY_TO", "")
    outbox_dir: str = field(
        default_factory=lambda: _str("OUTBOX_DIR") or str(data_dir() / "outbox")
    )
    public_base_url: str = _env(_str, "PUBLIC_BASE_URL", "http://127.0.0.1:8741")
    auto_dispatch: bool = _env(_bool, "AUTO_DISPATCH", True)

    github_token: str = field(default_factory=lambda: _str("GITHUB_TOKEN") or _str("GH_TOKEN"))


_config: Config | None = None


def get_config() -> Config:
    global _config
    if _config is None:
        _config = Config()
    return _config
