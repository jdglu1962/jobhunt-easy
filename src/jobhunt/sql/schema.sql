-- jobHunt schema (SQLite). Safe to apply repeatedly.
-- Timestamps are UTC text written by the now() function registered in db.py.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS target_companies (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT NOT NULL,
    ats_provider   TEXT NOT NULL CHECK (ats_provider IN ('greenhouse', 'lever', 'ashby', 'workday')),
    slug           TEXT NOT NULL,
    ats_config     TEXT NOT NULL DEFAULT '{}',
    sector         TEXT,
    active         INTEGER NOT NULL DEFAULT 1,
    focus          INTEGER NOT NULL DEFAULT 0,
    created_at     TEXT NOT NULL DEFAULT (now()),
    last_synced_at TEXT,
    last_success_at TEXT,
    last_error     TEXT,
    last_job_count INTEGER NOT NULL DEFAULT 0,
    consecutive_failures INTEGER NOT NULL DEFAULT 0,
    UNIQUE (ats_provider, slug)
);

CREATE TABLE IF NOT EXISTS jobs (
    job_uid          TEXT PRIMARY KEY,
    company_id       INTEGER NOT NULL REFERENCES target_companies(id) ON DELETE CASCADE,
    external_id      TEXT NOT NULL,
    title            TEXT NOT NULL,
    title_hash       TEXT NOT NULL,
    location         TEXT,
    is_remote        INTEGER NOT NULL DEFAULT 0,
    salary_min       INTEGER,
    salary_max       INTEGER,
    salary_interval  TEXT,
    currency         TEXT,
    department       TEXT,
    employment_type  TEXT,
    seniority        TEXT,
    tags             TEXT,
    apply_url        TEXT NOT NULL,
    description_text TEXT,
    description_hash TEXT,
    status           TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed')),
    repost_count     INTEGER NOT NULL DEFAULT 0,
    first_seen_at    TEXT NOT NULL DEFAULT (now()),
    last_seen_at     TEXT NOT NULL DEFAULT (now()),
    closed_at        TEXT,
    embedding        TEXT
);

CREATE INDEX IF NOT EXISTS idx_jobs_status     ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_jobs_company    ON jobs(company_id);
CREATE INDEX IF NOT EXISTS idx_jobs_title_hash ON jobs(title_hash);
CREATE INDEX IF NOT EXISTS idx_jobs_first_seen ON jobs(first_seen_at DESC);

CREATE TABLE IF NOT EXISTS job_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    job_uid     TEXT NOT NULL REFERENCES jobs(job_uid) ON DELETE CASCADE,
    event_type  TEXT NOT NULL CHECK (event_type IN ('opened', 'closed', 'reopened', 'updated')),
    occurred_at TEXT NOT NULL DEFAULT (now()),
    metadata    TEXT NOT NULL DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_job_events_uid ON job_events(job_uid, occurred_at);

CREATE TABLE IF NOT EXISTS profile (
    id             INTEGER PRIMARY KEY CHECK (id = 1),
    name           TEXT NOT NULL,
    email          TEXT,
    headline       TEXT,
    target_titles  TEXT NOT NULL,
    skills         TEXT NOT NULL,
    proof_url      TEXT,
    proof_summary  TEXT,
    embedding      TEXT NOT NULL,
    updated_at     TEXT NOT NULL DEFAULT (now())
);

CREATE TABLE IF NOT EXISTS contacts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    email         TEXT,
    company_id    INTEGER REFERENCES target_companies(id) ON DELETE SET NULL,
    company_guess TEXT,
    relationship  TEXT,
    notes         TEXT,
    created_at    TEXT NOT NULL DEFAULT (now())
);

CREATE INDEX IF NOT EXISTS idx_contacts_company ON contacts(company_id);

CREATE TABLE IF NOT EXISTS applications (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    job_uid      TEXT NOT NULL UNIQUE REFERENCES jobs(job_uid) ON DELETE CASCADE,
    stage        TEXT NOT NULL DEFAULT 'applied' CHECK (stage IN (
                     'saved', 'applied', 'intro_requested', 'intro_sent',
                     'replied', 'interviewing', 'offer', 'rejected', 'withdrawn')),
    notes        TEXT,
    created_at   TEXT NOT NULL DEFAULT (now()),
    updated_at   TEXT NOT NULL DEFAULT (now())
);

CREATE TABLE IF NOT EXISTS alerts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    kind         TEXT NOT NULL CHECK (kind IN ('job_match', 'warm_intro')),
    job_uid      TEXT REFERENCES jobs(job_uid) ON DELETE SET NULL,
    contact_id   INTEGER REFERENCES contacts(id) ON DELETE SET NULL,
    channel      TEXT NOT NULL DEFAULT 'console',
    subject      TEXT,
    body         TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'sending', 'sent', 'failed', 'skipped')),
    dedupe_key   TEXT UNIQUE,
    created_at   TEXT NOT NULL DEFAULT (now()),
    sent_at      TEXT
);

CREATE INDEX IF NOT EXISTS idx_alerts_status ON alerts(status);

CREATE TABLE IF NOT EXISTS sync_runs (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id     INTEGER NOT NULL REFERENCES target_companies(id) ON DELETE CASCADE,
    started_at     TEXT NOT NULL DEFAULT (now()),
    finished_at    TEXT,
    fetched_count  INTEGER NOT NULL DEFAULT 0,
    new_count      INTEGER NOT NULL DEFAULT 0,
    updated_count  INTEGER NOT NULL DEFAULT 0,
    closed_count   INTEGER NOT NULL DEFAULT 0,
    repost_count   INTEGER NOT NULL DEFAULT 0,
    status         TEXT NOT NULL DEFAULT 'running' CHECK (status IN ('running', 'ok', 'partial', 'failed')),
    error          TEXT
);

CREATE INDEX IF NOT EXISTS idx_sync_runs_company ON sync_runs(company_id, started_at DESC);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
