"""Alert and schedule settings stored next to the database, not in the environment."""

from __future__ import annotations

from typing import Any

from .config import Config, get_config
from .db import Connection, connection

_STRING_KEYS = (
    "notify_channel",
    "smtp_url",
    "slack_webhook_url",
    "notify_from",
    "notify_to",
)
_INT_KEYS = ("sync_interval_minutes",)


def load_settings(cfg: Config | None = None) -> None:
    """Copy saved settings onto the running config. Missing keys are left alone."""
    cfg = cfg or get_config()
    try:
        with connection(cfg) as conn:
            rows = conn.execute("SELECT key, value FROM settings").fetchall()
    except Exception:  # noqa: BLE001 - a brand-new file has no table until init_db
        return
    saved = {row["key"]: row["value"] for row in rows}
    for key in _STRING_KEYS:
        if saved.get(key):
            setattr(cfg, key, saved[key])
    if "sync_interval_minutes" in saved:
        try:
            cfg.sync_interval_minutes = int(saved["sync_interval_minutes"])
        except ValueError:
            pass


def save_settings(conn: Connection, values: dict[str, Any]) -> None:
    for key, value in values.items():
        conn.execute(
            """
            INSERT INTO settings (key, value) VALUES (%s, %s)
            ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
            """,
            (key, "" if value is None else str(value)),
        )
    conn.commit()


def apply_to_config(values: dict[str, Any], cfg: Config | None = None) -> None:
    cfg = cfg or get_config()
    for key in _STRING_KEYS:
        if key in values:
            setattr(cfg, key, values[key] or "")
    if "sync_interval_minutes" in values:
        cfg.sync_interval_minutes = int(values["sync_interval_minutes"])


def public_settings(cfg: Config | None = None) -> dict[str, Any]:
    cfg = cfg or get_config()
    return {
        "notify_channel": cfg.notify_channel or "console",
        "smtp_url": cfg.smtp_url,
        "slack_webhook_url": cfg.slack_webhook_url,
        "notify_from": cfg.notify_from,
        "notify_to": cfg.notify_to,
        "sync_interval_minutes": cfg.sync_interval_minutes,
    }
