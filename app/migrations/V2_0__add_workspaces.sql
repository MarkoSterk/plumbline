-- The columns stay nullable in SQLite, which cannot add a required reference to a
-- table with rows. Rebuilding the tables instead would cascade into their contents.
BEGIN;

CREATE TABLE workspaces (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    created_at INTEGER NOT NULL
);

-- Everything there is so far goes into one first workspace.
INSERT INTO workspaces (name, created_at)
VALUES ('My workspace', CAST(strftime('%s', 'now') AS INTEGER) * 1000);

ALTER TABLE collections
ADD COLUMN workspace_id INTEGER REFERENCES workspaces (id) ON DELETE CASCADE;

ALTER TABLE environments
ADD COLUMN workspace_id INTEGER REFERENCES workspaces (id) ON DELETE CASCADE;

ALTER TABLE history_entries
ADD COLUMN workspace_id INTEGER REFERENCES workspaces (id) ON DELETE CASCADE;

UPDATE collections SET workspace_id = (SELECT min(id) FROM workspaces);

UPDATE environments SET workspace_id = (SELECT min(id) FROM workspaces);

UPDATE history_entries SET workspace_id = (SELECT min(id) FROM workspaces);

CREATE INDEX ix_collections_workspace ON collections (workspace_id);

CREATE INDEX ix_environments_workspace ON environments (workspace_id);

CREATE INDEX ix_history_workspace ON history_entries (workspace_id);

COMMIT;
