from database.connection import db_session

_DDL = """
CREATE TABLE IF NOT EXISTS projects (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL,
    objective       TEXT,
    owner           TEXT    NOT NULL DEFAULT '',
    phase           TEXT    NOT NULL DEFAULT 'Initiation'
                      CHECK(phase IN ('Initiation','Planning','Execution','Closure')),
    rag_status      TEXT    NOT NULL DEFAULT 'Amber'
                      CHECK(rag_status IN ('Red','Amber','Green')),
    rag_rationale   TEXT,
    as_is_status    TEXT,
    next_steps      TEXT,
    start_date      TEXT,
    end_date        TEXT,
    budget_hkd      REAL    DEFAULT 0,
    spend_to_date   REAL    DEFAULT 0,
    pct_complete    REAL    DEFAULT 0 CHECK(pct_complete BETWEEN 0 AND 100),
    priority        INTEGER DEFAULT 3 CHECK(priority BETWEEN 1 AND 5),
    programme       TEXT    DEFAULT '',
    created_at      TEXT    DEFAULT (datetime('now')),
    updated_at      TEXT    DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS project_team_members (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id  INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name        TEXT    NOT NULL,
    role        TEXT,
    email       TEXT,
    department  TEXT
);

CREATE TABLE IF NOT EXISTS workstreams (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id   INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name         TEXT    NOT NULL,
    lead         TEXT,
    rag_status   TEXT    DEFAULT 'Green'
                   CHECK(rag_status IN ('Red','Amber','Green')),
    pct_complete REAL    DEFAULT 0,
    notes        TEXT
);

CREATE TABLE IF NOT EXISTS milestones (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id     INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name           TEXT    NOT NULL,
    due_date       TEXT    NOT NULL,
    completed_date TEXT,
    status         TEXT    DEFAULT 'Pending'
                     CHECK(status IN ('Pending','Complete','Overdue','At Risk')),
    description    TEXT,
    owner          TEXT
);

CREATE TABLE IF NOT EXISTS risks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id  INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title       TEXT    NOT NULL,
    description TEXT,
    type        TEXT    DEFAULT 'Risk' CHECK(type IN ('Risk','Issue')),
    probability TEXT    CHECK(probability IN ('Low','Medium','High')),
    impact      TEXT    CHECK(impact IN ('Low','Medium','High')),
    mitigation  TEXT,
    owner       TEXT,
    status      TEXT    DEFAULT 'Open' CHECK(status IN ('Open','Mitigated','Closed')),
    raised_date TEXT    DEFAULT (date('now'))
);

CREATE TABLE IF NOT EXISTS stakeholders (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    name                    TEXT    NOT NULL,
    role                    TEXT,
    department              TEXT,
    email                   TEXT,
    phone                   TEXT,
    engagement_level        TEXT    DEFAULT 'Informed'
                              CHECK(engagement_level IN
                                ('Decision Maker','Sponsor','Workstream Lead','Informed')),
    communication_frequency TEXT    DEFAULT 'Monthly'
                              CHECK(communication_frequency IN
                                ('Weekly','Fortnightly','Monthly','Ad Hoc')),
    last_contact_date       TEXT,
    next_touchpoint_date    TEXT,
    notes                   TEXT,
    created_at              TEXT    DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS stakeholder_project_links (
    stakeholder_id  INTEGER NOT NULL REFERENCES stakeholders(id) ON DELETE CASCADE,
    project_id      INTEGER NOT NULL REFERENCES projects(id)     ON DELETE CASCADE,
    role_on_project TEXT,
    PRIMARY KEY (stakeholder_id, project_id)
);

CREATE TABLE IF NOT EXISTS communication_log (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    stakeholder_id INTEGER NOT NULL REFERENCES stakeholders(id) ON DELETE CASCADE,
    project_id     INTEGER REFERENCES projects(id) ON DELETE SET NULL,
    contact_date   TEXT    NOT NULL DEFAULT (date('now')),
    method         TEXT    DEFAULT 'Meeting'
                     CHECK(method IN ('Email','Meeting','Call','Workshop','Teams')),
    summary        TEXT,
    follow_up      TEXT,
    logged_by      TEXT
);

CREATE TABLE IF NOT EXISTS project_updates (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id  INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    update_date TEXT    NOT NULL DEFAULT (date('now')),
    author      TEXT,
    summary     TEXT    NOT NULL,
    highlights  TEXT,
    blockers    TEXT,
    rag_status  TEXT    CHECK(rag_status IN ('Red','Amber','Green'))
);

CREATE TABLE IF NOT EXISTS action_items (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id  INTEGER REFERENCES projects(id) ON DELETE CASCADE,
    update_id   INTEGER REFERENCES project_updates(id) ON DELETE SET NULL,
    title       TEXT    NOT NULL,
    description TEXT,
    owner       TEXT    NOT NULL DEFAULT '',
    due_date    TEXT,
    status      TEXT    DEFAULT 'Open'
                  CHECK(status IN ('Open','In Progress','Closed','Cancelled')),
    priority    TEXT    DEFAULT 'Medium'
                  CHECK(priority IN ('Low','Medium','High')),
    created_at  TEXT    DEFAULT (datetime('now')),
    closed_at   TEXT
);

CREATE INDEX IF NOT EXISTS idx_milestones_due_date       ON milestones(due_date);
CREATE INDEX IF NOT EXISTS idx_milestones_project        ON milestones(project_id);
CREATE INDEX IF NOT EXISTS idx_action_items_due_date     ON action_items(due_date);
CREATE INDEX IF NOT EXISTS idx_action_items_status       ON action_items(status);
CREATE INDEX IF NOT EXISTS idx_stakeholders_last_contact ON stakeholders(last_contact_date);
CREATE INDEX IF NOT EXISTS idx_communication_log_date    ON communication_log(contact_date);
CREATE INDEX IF NOT EXISTS idx_project_updates_date      ON project_updates(update_date);
CREATE INDEX IF NOT EXISTS idx_team_members_project      ON project_team_members(project_id);
"""


def initialize_database():
    with db_session() as conn:
        conn.executescript(_DDL)


def needs_seeding() -> bool:
    with db_session() as conn:
        count = conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
        return count == 0
