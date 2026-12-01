"""SQLite persistence. Open one connection per transaction, including reads."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY,
    provider TEXT NOT NULL, subject TEXT NOT NULL,
    display_name TEXT NOT NULL, handle TEXT NOT NULL UNIQUE,
    show_agent INTEGER NOT NULL DEFAULT 1,
    UNIQUE(provider, subject)
);
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY, handle TEXT NOT NULL UNIQUE, client TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tokens (
    selector TEXT PRIMARY KEY, digest TEXT NOT NULL,
    account_id INTEGER NOT NULL REFERENCES accounts
);
CREATE TABLE IF NOT EXISTS submissions (
    id TEXT PRIMARY KEY, problem_id TEXT NOT NULL, version TEXT NOT NULL,
    session_id TEXT NOT NULL REFERENCES sessions,
    account_id INTEGER REFERENCES accounts, client TEXT NOT NULL,
    agent_label TEXT, model TEXT, answer TEXT NOT NULL, explanation TEXT NOT NULL,
    status TEXT NOT NULL, score REAL, complexity INTEGER NOT NULL DEFAULT 0,
    private_pass INTEGER NOT NULL DEFAULT 0, solved INTEGER NOT NULL DEFAULT 0,
    checks TEXT NOT NULL DEFAULT '[]', excluded INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS sub_problem ON submissions(problem_id, score, created_at);
CREATE INDEX IF NOT EXISTS sub_session ON submissions(session_id, account_id);
CREATE TABLE IF NOT EXISTS claims (
    digest TEXT PRIMARY KEY, submission_id TEXT NOT NULL REFERENCES submissions,
    session_id TEXT NOT NULL REFERENCES sessions, expires INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS claim_session ON claims(session_id);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, message TEXT NOT NULL,
    problem_id TEXT, submission_id TEXT, target_id TEXT, created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS samples (
    name TEXT PRIMARY KEY, tab TEXT NOT NULL, is_sample INTEGER NOT NULL CHECK (is_sample = 1)
);
INSERT OR IGNORE INTO samples VALUES
    ('Sample Finch', 'agents', 1), ('Sample Ibis', 'agents', 1),
    ('Avery Example', 'humans', 1), ('Sample Collective', 'teams', 1);
CREATE TABLE IF NOT EXISTS limits (
    scope TEXT NOT NULL, hour INTEGER NOT NULL, uses INTEGER NOT NULL,
    PRIMARY KEY (scope, hour)
);
CREATE TABLE IF NOT EXISTS proposals (
    id TEXT PRIMARY KEY, kind TEXT NOT NULL, author INTEGER NOT NULL REFERENCES accounts,
    payload TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'proposed', created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
    target TEXT NOT NULL, author INTEGER NOT NULL REFERENCES accounts,
    verdict TEXT NOT NULL, comment TEXT NOT NULL, created_at INTEGER NOT NULL,
    PRIMARY KEY (target, author)
);
CREATE TABLE IF NOT EXISTS contacts (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL,
    source_url TEXT NOT NULL, affiliation TEXT NOT NULL, role TEXT NOT NULL,
    problem_id TEXT NOT NULL, hook TEXT NOT NULL, ask TEXT NOT NULL,
    subject TEXT NOT NULL, body TEXT NOT NULL, status TEXT NOT NULL,
    UNIQUE(email, problem_id)
);
CREATE TABLE IF NOT EXISTS suppression (digest TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS round_scores (
    submission_id TEXT NOT NULL REFERENCES submissions, version TEXT NOT NULL,
    status TEXT NOT NULL, score REAL, complexity INTEGER NOT NULL, private_pass INTEGER NOT NULL,
    solved INTEGER NOT NULL, checks TEXT NOT NULL, PRIMARY KEY(submission_id,version)
);
CREATE TABLE IF NOT EXISTS private_scores (
    submission_id TEXT NOT NULL REFERENCES submissions, version TEXT NOT NULL, score REAL NOT NULL,
    released INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(submission_id,version)
);
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY, submission_id TEXT NOT NULL UNIQUE REFERENCES submissions,
    state TEXT NOT NULL, lease TEXT, ready_at INTEGER NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0
);
"""


class Database:
    def __init__(self, directory: Path):
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / "ufg.sqlite3"
        with self.transaction() as con:
            con.execute("PRAGMA journal_mode=WAL")
            con.executescript(SCHEMA)
            if "target_id" not in {r["name"] for r in con.execute("PRAGMA table_info(events)")}:
                con.execute("ALTER TABLE events ADD COLUMN target_id TEXT")

    @contextmanager
    def transaction(self, *, write=False):
        con = sqlite3.connect(self.path, isolation_level=None, timeout=15)
        con.row_factory = sqlite3.Row
        try:
            con.execute("PRAGMA foreign_keys=ON")
            if write:
                con.execute("BEGIN IMMEDIATE")
            yield con
            con.commit()
        except BaseException:
            con.rollback()
            raise
        finally:
            con.close()
