CREATE TABLE IF NOT EXISTS sessions (
    session_id    TEXT PRIMARY KEY,
    resume_name   TEXT NOT NULL,
    target_role   TEXT NOT NULL,
    display_name  TEXT,
    started_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finished_at   TIMESTAMP,
    final_score   TEXT  -- JSON-serialized OverallScore
);

CREATE TABLE IF NOT EXISTS examined_topics (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  TEXT NOT NULL REFERENCES sessions(session_id),
    topic       TEXT NOT NULL,
    stage       TEXT NOT NULL,
    examined_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_topics_session
    ON examined_topics(session_id);

CREATE TABLE IF NOT EXISTS stage_evaluations (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id            TEXT NOT NULL REFERENCES sessions(session_id),
    stage                 TEXT NOT NULL,
    technical_depth       INTEGER NOT NULL,
    communication_clarity INTEGER NOT NULL,
    logical_reasoning     INTEGER NOT NULL,
    practical_experience  INTEGER NOT NULL,
    specific_feedback     TEXT NOT NULL,
    topics_json           TEXT NOT NULL,
    evaluated_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS conversation_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id   TEXT NOT NULL REFERENCES sessions(session_id),
    role         TEXT NOT NULL,
    content      TEXT NOT NULL,
    stage        TEXT NOT NULL,
    turn_number  INTEGER NOT NULL,
    created_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
