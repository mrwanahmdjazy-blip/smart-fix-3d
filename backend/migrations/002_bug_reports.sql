-- SMART FIX 3D - migration 002: bug reports / user feedback (PostgreSQL)
-- Usage: psql "$DATABASE_URL" -f migrations/002_bug_reports.sql

CREATE TABLE IF NOT EXISTS bug_reports (
    id SERIAL NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    kind VARCHAR(20) NOT NULL DEFAULT 'bug',
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    page VARCHAR(200) NOT NULL DEFAULT '',
    status VARCHAR(20) NOT NULL DEFAULT 'open',
    admin_note TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    resolved_at TIMESTAMP WITHOUT TIME ZONE,
    PRIMARY KEY (id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS ix_bug_reports_user_id ON bug_reports (user_id);
CREATE INDEX IF NOT EXISTS ix_bug_reports_status ON bug_reports (status);
CREATE INDEX IF NOT EXISTS ix_bug_reports_created_at ON bug_reports (created_at);

ALTER TABLE bug_reports ENABLE ROW LEVEL SECURITY;
CREATE POLICY bug_reports_owner ON bug_reports FOR ALL TO authenticated
  USING (user_id::text = auth.uid()::text) WITH CHECK (user_id::text = auth.uid()::text);
