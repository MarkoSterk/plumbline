CREATE TABLE collections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    auth JSON NOT NULL,
    variables JSON NOT NULL,
    position INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL
);

CREATE TABLE folders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    collection_id INTEGER NOT NULL REFERENCES collections (id) ON DELETE CASCADE,
    parent_id INTEGER REFERENCES folders (id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    auth JSON NOT NULL,
    position INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX ix_folders_collection ON folders (collection_id);

CREATE INDEX ix_folders_parent ON folders (parent_id);

CREATE TABLE saved_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    collection_id INTEGER NOT NULL REFERENCES collections (id) ON DELETE CASCADE,
    folder_id INTEGER REFERENCES folders (id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    method TEXT NOT NULL,
    url TEXT NOT NULL DEFAULT '',
    draft JSON NOT NULL,
    position INTEGER NOT NULL DEFAULT 0,
    updated_at INTEGER NOT NULL
);

CREATE INDEX ix_saved_requests_collection ON saved_requests (collection_id);

CREATE INDEX ix_saved_requests_folder ON saved_requests (folder_id);

CREATE TABLE environments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    is_global BOOLEAN NOT NULL DEFAULT 0,
    variables JSON NOT NULL
);

INSERT INTO environments (name, is_global, variables) VALUES ('Globals', 1, '[]');

CREATE TABLE history_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at INTEGER NOT NULL,
    method TEXT NOT NULL,
    url TEXT NOT NULL,
    status INTEGER,
    duration_ms REAL NOT NULL DEFAULT 0,
    request_id INTEGER REFERENCES saved_requests (id) ON DELETE SET NULL,
    collection_id INTEGER REFERENCES collections (id) ON DELETE SET NULL,
    draft JSON NOT NULL,
    result JSON NOT NULL
);

CREATE INDEX ix_history_created ON history_entries (created_at);

CREATE TABLE stored_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    digest TEXT NOT NULL,
    name TEXT NOT NULL,
    content_type TEXT NOT NULL,
    size INTEGER NOT NULL,
    content BLOB NOT NULL
);

CREATE INDEX ix_stored_files_digest ON stored_files (digest);
