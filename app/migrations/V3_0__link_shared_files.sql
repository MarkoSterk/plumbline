-- The file a workspace is refreshed from, what was last read from it, and what
-- the workspace held right after that, to notice changes on either side.
ALTER TABLE workspaces ADD COLUMN shared_file TEXT;

ALTER TABLE workspaces ADD COLUMN shared_digest TEXT;

ALTER TABLE workspaces ADD COLUMN shared_state TEXT;

CREATE UNIQUE INDEX ix_workspaces_shared_file ON workspaces (shared_file);
