"""Test fixtures: an isolated SQLite file, reset before every test."""

from __future__ import annotations

import os
import tempfile

_tmpdir = tempfile.mkdtemp(prefix="jobhunt-test-")
os.environ["JOBHUNT_DATA_DIR"] = _tmpdir
os.environ["JOBHUNT_DB"] = os.path.join(_tmpdir, "test.sqlite")
os.environ["OUTBOX_DIR"] = os.path.join(_tmpdir, "outbox")
for _name in (
    "JOBHUNT_TOKEN",
    "NOTIFY_CHANNEL",
    "SMTP_URL",
    "SLACK_WEBHOOK_URL",
    "NOTIFY_TO",
    "ALLOWED_HOSTS",
    "PUBLIC_BASE_URL",
    "SYNC_INTERVAL_MINUTES",
    "JOBHUNT_DESKTOP",
):
    os.environ[_name] = ""

from jobhunt.config import Config, get_config  # noqa: E402
from jobhunt.db import Connection, connect, init_db  # noqa: E402
from jobhunt.profile import save_profile  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _database() -> str:
    init_db()
    return os.environ["JOBHUNT_DB"]


@pytest.fixture()
def cfg() -> Config:
    import jobhunt.config as mod

    mod._config = None
    return get_config()


@pytest.fixture()
def db(cfg) -> Connection:
    """A connection to a freshly emptied test database."""
    from jobhunt.db import reset_db

    conn = connect(cfg)
    reset_db(conn)
    yield conn
    conn.close()


def make_company(conn: Connection, slug="acme", provider="greenhouse", **kw) -> dict:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO target_companies (name, ats_provider, slug, sector)
            VALUES (%s,%s,%s,%s) RETURNING id, name, ats_provider, slug, sector
            """,
            (kw.get("name", slug.title()), provider, slug, kw.get("sector")),
        )
        conn.commit()
        return cur.fetchone()


@pytest.fixture()
def client(cfg) -> TestClient:
    from jobhunt.server import app

    # "localhost" is an accepted Host header; TestClient's default is not.
    return TestClient(app, base_url="http://localhost")


def make_profile(conn: Connection, **overrides) -> dict:
    data = {
        "name": "Maya",
        "email": "maya@example.test",
        "headline": "ML engineer",
        "target_titles": ["Machine Learning Engineer"],
        "skills": ["python", "pytorch", "llm", "ml"],
        "proof_summary": "I shipped an eval pipeline",
        **overrides,
    }
    save_profile(conn, data)
    return data


def make_job(company: dict, external_id="1", title="Backend Engineer", **kw) -> object:
    from jobhunt.ats import NormalizedJob

    j = NormalizedJob(
        ats=company["ats_provider"],
        slug=company["slug"],
        company_id=company["id"],
        external_id=external_id,
        title=title,
        location=kw.get("location", "Remote"),
        is_remote=kw.get("is_remote", True),
        salary_min=kw.get("salary_min"),
        salary_max=kw.get("salary_max"),
        currency=kw.get("currency"),
        apply_url=kw.get("apply_url", f"https://jobs.example/{external_id}"),
        description_text=kw.get("description_text", "Build backend systems in Go and Postgres."),
        tags=kw.get("tags", ["go", "postgres", "backend"]),
    )
    j.finalize()
    return j
