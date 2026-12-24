-- SMART FIX 3D - initial PostgreSQL schema (generated from app/models.py)
-- Usage: psql "$DATABASE_URL" -f migrations/001_initial.sql
-- Row Level Security below assumes Supabase-style roles: anon + authenticated with JWT claim `sub` = user id.
-- The FastAPI backend connects with the service/owner role and additionally enforces ownership in every query.

CREATE TABLE device_models (
	id SERIAL NOT NULL, 
	category_id INTEGER NOT NULL, 
	manufacturer_id INTEGER NOT NULL, 
	asset_id INTEGER, 
	name VARCHAR(160) NOT NULL, 
	slug VARCHAR(180) NOT NULL, 
	version VARCHAR(80) NOT NULL, 
	release_year INTEGER, 
	is_supported BOOLEAN NOT NULL, 
	notes_en TEXT NOT NULL, 
	notes_ar TEXT NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (slug)
);

CREATE INDEX ix_device_models_category_id ON device_models (category_id);
CREATE INDEX ix_device_models_manufacturer_id ON device_models (manufacturer_id);

CREATE TABLE devices (
	id SERIAL NOT NULL, 
	slug VARCHAR(60) NOT NULL, 
	name_en VARCHAR(120) NOT NULL, 
	name_ar VARCHAR(120) NOT NULL, 
	description_en TEXT NOT NULL, 
	description_ar TEXT NOT NULL, 
	icon VARCHAR(40) NOT NULL, 
	sort_order INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (slug)
);

CREATE TABLE knowledge_articles (
	id SERIAL NOT NULL, 
	slug VARCHAR(160) NOT NULL, 
	category VARCHAR(60) NOT NULL, 
	title_en VARCHAR(240) NOT NULL, 
	title_ar VARCHAR(240) NOT NULL, 
	summary_en TEXT NOT NULL, 
	summary_ar TEXT NOT NULL, 
	body_en TEXT NOT NULL, 
	body_ar TEXT NOT NULL, 
	tags JSON NOT NULL, 
	published BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (slug)
);

CREATE INDEX ix_knowledge_articles_category ON knowledge_articles (category);

CREATE TABLE manufacturers (
	id SERIAL NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	slug VARCHAR(120) NOT NULL, 
	country VARCHAR(80) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name), 
	UNIQUE (slug)
);

CREATE TABLE three_d_assets (
	id SERIAL NOT NULL, 
	asset_uid VARCHAR(80) NOT NULL, 
	category_id INTEGER NOT NULL, 
	manufacturer_id INTEGER, 
	device_model_id INTEGER, 
	name VARCHAR(160) NOT NULL, 
	file_url VARCHAR(500) NOT NULL, 
	preview_url VARCHAR(500) NOT NULL, 
	version VARCHAR(20) NOT NULL, 
	license VARCHAR(160) NOT NULL, 
	license_url VARCHAR(500) NOT NULL, 
	is_representative BOOLEAN NOT NULL, 
	asset_metadata JSON NOT NULL, 
	animations JSON NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (asset_uid)
);

CREATE INDEX ix_three_d_assets_category_id ON three_d_assets (category_id);

CREATE TABLE users (
	id VARCHAR(36) NOT NULL, 
	email VARCHAR(320) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	role VARCHAR(20) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	email_verified BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE TABLE ai_usage_logs (
	id SERIAL NOT NULL, 
	user_id VARCHAR(36), 
	endpoint VARCHAR(60) NOT NULL, 
	provider VARCHAR(40) NOT NULL, 
	model VARCHAR(80) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	input_tokens INTEGER NOT NULL, 
	output_tokens INTEGER NOT NULL, 
	latency_ms INTEGER NOT NULL, 
	error TEXT NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_ai_usage_logs_created_at ON ai_usage_logs (created_at);
CREATE INDEX ix_ai_usage_logs_user_id ON ai_usage_logs (user_id);

CREATE TABLE asset_versions (
	id SERIAL NOT NULL, 
	asset_id INTEGER NOT NULL, 
	version VARCHAR(20) NOT NULL, 
	file_url VARCHAR(500) NOT NULL, 
	checksum_sha256 VARCHAR(64) NOT NULL, 
	polygon_count INTEGER NOT NULL, 
	notes TEXT NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_asset_versions_asset_id ON asset_versions (asset_id);

CREATE TABLE audit_logs (
	id SERIAL NOT NULL, 
	user_id VARCHAR(36), 
	action VARCHAR(80) NOT NULL, 
	entity VARCHAR(80) NOT NULL, 
	entity_id VARCHAR(80) NOT NULL, 
	detail JSON NOT NULL, 
	ip_address VARCHAR(64) NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_audit_logs_action ON audit_logs (action);
CREATE INDEX ix_audit_logs_created_at ON audit_logs (created_at);
CREATE INDEX ix_audit_logs_user_id ON audit_logs (user_id);

CREATE TABLE bug_reports (
	id SERIAL NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	kind VARCHAR(20) NOT NULL, 
	title TEXT NOT NULL, 
	description TEXT NOT NULL, 
	page VARCHAR(200) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	admin_note TEXT NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	resolved_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_bug_reports_created_at ON bug_reports (created_at);
CREATE INDEX ix_bug_reports_status ON bug_reports (status);
CREATE INDEX ix_bug_reports_user_id ON bug_reports (user_id);

CREATE TABLE components (
	id SERIAL NOT NULL, 
	category_id INTEGER NOT NULL, 
	device_model_id INTEGER NOT NULL, 
	slug VARCHAR(80) NOT NULL, 
	node_name VARCHAR(120) NOT NULL, 
	name_en VARCHAR(160) NOT NULL, 
	name_ar VARCHAR(160) NOT NULL, 
	description_en TEXT NOT NULL, 
	description_ar TEXT NOT NULL, 
	specs JSON NOT NULL, 
	safety_tags JSON NOT NULL, 
	related_slugs JSON NOT NULL, 
	sort_order INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_component_model_slug UNIQUE (device_model_id, slug)
);

CREATE INDEX ix_components_category_id ON components (category_id);
CREATE INDEX ix_components_device_model_id ON components (device_model_id);

CREATE TABLE diagnostics (
	id SERIAL NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	device_model_id INTEGER NOT NULL, 
	problem_description TEXT NOT NULL, 
	symptoms TEXT NOT NULL, 
	answers TEXT NOT NULL, 
	language VARCHAR(5) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	confidence FLOAT NOT NULL, 
	ai_status VARCHAR(20) NOT NULL, 
	summary TEXT NOT NULL, 
	safety_level VARCHAR(20) NOT NULL, 
	professional_help_required BOOLEAN NOT NULL, 
	result TEXT NOT NULL, 
	model_name VARCHAR(160) NOT NULL, 
	provider VARCHAR(40) NOT NULL, 
	model_used VARCHAR(80) NOT NULL, 
	share_token VARCHAR(80), 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (share_token)
);

CREATE INDEX ix_diagnostics_created_at ON diagnostics (created_at);
CREATE INDEX ix_diagnostics_user_id ON diagnostics (user_id);

CREATE TABLE knowledge_references (
	id SERIAL NOT NULL, 
	article_id INTEGER NOT NULL, 
	title VARCHAR(300) NOT NULL, 
	publisher VARCHAR(160) NOT NULL, 
	url VARCHAR(600) NOT NULL, 
	accessed_at VARCHAR(40) NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_knowledge_references_article_id ON knowledge_references (article_id);

CREATE TABLE notifications (
	id SERIAL NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	kind VARCHAR(40) NOT NULL, 
	title_en VARCHAR(200) NOT NULL, 
	title_ar VARCHAR(200) NOT NULL, 
	body_en TEXT NOT NULL, 
	body_ar TEXT NOT NULL, 
	dedupe_key VARCHAR(120) NOT NULL, 
	read_at TIMESTAMP WITHOUT TIME ZONE, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_notification_dedupe UNIQUE (user_id, dedupe_key)
);

CREATE INDEX ix_notifications_created_at ON notifications (created_at);
CREATE INDEX ix_notifications_user_id ON notifications (user_id);

CREATE TABLE profiles (
	user_id VARCHAR(36) NOT NULL, 
	full_name TEXT NOT NULL, 
	language VARCHAR(5) NOT NULL, 
	country TEXT NOT NULL, 
	notifications_enabled BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (user_id)
);

CREATE TABLE saved_devices (
	id SERIAL NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	device_model_id INTEGER NOT NULL, 
	nickname TEXT NOT NULL, 
	serial_note TEXT NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_saved_user_model UNIQUE (user_id, device_model_id)
);

CREATE INDEX ix_saved_devices_user_id ON saved_devices (user_id);

CREATE TABLE user_favorites (
	id SERIAL NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	device_model_id INTEGER NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_favorite_user_model UNIQUE (user_id, device_model_id)
);

CREATE INDEX ix_user_favorites_user_id ON user_favorites (user_id);

CREATE TABLE diagnostic_images (
	id SERIAL NOT NULL, 
	diagnostic_id INTEGER NOT NULL, 
	original_name VARCHAR(255) NOT NULL, 
	storage_path VARCHAR(500) NOT NULL, 
	mime_type VARCHAR(40) NOT NULL, 
	size_bytes INTEGER NOT NULL, 
	sha256 VARCHAR(64) NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_diagnostic_images_diagnostic_id ON diagnostic_images (diagnostic_id);

CREATE TABLE diagnostic_observations (
	id SERIAL NOT NULL, 
	diagnostic_id INTEGER NOT NULL, 
	source VARCHAR(20) NOT NULL, 
	detail TEXT NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_diagnostic_observations_diagnostic_id ON diagnostic_observations (diagnostic_id);

CREATE TABLE diagnostic_reports (
	id SERIAL NOT NULL, 
	diagnostic_id INTEGER NOT NULL, 
	screenshots JSON NOT NULL, 
	generated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (diagnostic_id)
);

-- ================= Foreign keys ==============================
ALTER TABLE device_models ADD FOREIGN KEY(manufacturer_id) REFERENCES manufacturers (id) ON DELETE RESTRICT;
ALTER TABLE device_models ADD FOREIGN KEY(category_id) REFERENCES devices (id) ON DELETE RESTRICT;
ALTER TABLE device_models ADD FOREIGN KEY(asset_id) REFERENCES three_d_assets (id) ON DELETE SET NULL;
ALTER TABLE three_d_assets ADD FOREIGN KEY(category_id) REFERENCES devices (id) ON DELETE RESTRICT;
ALTER TABLE three_d_assets ADD FOREIGN KEY(manufacturer_id) REFERENCES manufacturers (id) ON DELETE SET NULL;
ALTER TABLE three_d_assets ADD FOREIGN KEY(device_model_id) REFERENCES device_models (id) ON DELETE SET NULL;
ALTER TABLE ai_usage_logs ADD FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL;
ALTER TABLE asset_versions ADD FOREIGN KEY(asset_id) REFERENCES three_d_assets (id) ON DELETE CASCADE;
ALTER TABLE audit_logs ADD FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL;
ALTER TABLE bug_reports ADD FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE;
ALTER TABLE components ADD FOREIGN KEY(device_model_id) REFERENCES device_models (id) ON DELETE CASCADE;
ALTER TABLE components ADD FOREIGN KEY(category_id) REFERENCES devices (id) ON DELETE RESTRICT;
ALTER TABLE diagnostics ADD FOREIGN KEY(device_model_id) REFERENCES device_models (id) ON DELETE RESTRICT;
ALTER TABLE diagnostics ADD FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE;
ALTER TABLE knowledge_references ADD FOREIGN KEY(article_id) REFERENCES knowledge_articles (id) ON DELETE CASCADE;
ALTER TABLE notifications ADD FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE;
ALTER TABLE profiles ADD FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE;
ALTER TABLE saved_devices ADD FOREIGN KEY(device_model_id) REFERENCES device_models (id) ON DELETE CASCADE;
ALTER TABLE saved_devices ADD FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE;
ALTER TABLE user_favorites ADD FOREIGN KEY(device_model_id) REFERENCES device_models (id) ON DELETE CASCADE;
ALTER TABLE user_favorites ADD FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE;
ALTER TABLE diagnostic_images ADD FOREIGN KEY(diagnostic_id) REFERENCES diagnostics (id) ON DELETE CASCADE;
ALTER TABLE diagnostic_observations ADD FOREIGN KEY(diagnostic_id) REFERENCES diagnostics (id) ON DELETE CASCADE;
ALTER TABLE diagnostic_reports ADD FOREIGN KEY(diagnostic_id) REFERENCES diagnostics (id) ON DELETE CASCADE;

-- ================= Row Level Security =========================
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
CREATE POLICY profiles_owner ON profiles FOR ALL TO authenticated
  USING (user_id::text = auth.uid()::text) WITH CHECK (user_id::text = auth.uid()::text);

ALTER TABLE diagnostics ENABLE ROW LEVEL SECURITY;
CREATE POLICY diagnostics_owner ON diagnostics FOR ALL TO authenticated
  USING (user_id::text = auth.uid()::text) WITH CHECK (user_id::text = auth.uid()::text);

ALTER TABLE diagnostic_images ENABLE ROW LEVEL SECURITY;
CREATE POLICY diagnostic_images_owner ON diagnostic_images FOR ALL TO authenticated
  USING (EXISTS (SELECT 1 FROM diagnostics d WHERE d.id = diagnostic_images.diagnostic_id AND d.user_id::text = auth.uid()::text))
  WITH CHECK (EXISTS (SELECT 1 FROM diagnostics d WHERE d.id = diagnostic_images.diagnostic_id AND d.user_id::text = auth.uid()::text));

ALTER TABLE diagnostic_observations ENABLE ROW LEVEL SECURITY;
CREATE POLICY diagnostic_observations_owner ON diagnostic_observations FOR ALL TO authenticated
  USING (EXISTS (SELECT 1 FROM diagnostics d WHERE d.id = diagnostic_observations.diagnostic_id AND d.user_id::text = auth.uid()::text))
  WITH CHECK (EXISTS (SELECT 1 FROM diagnostics d WHERE d.id = diagnostic_observations.diagnostic_id AND d.user_id::text = auth.uid()::text));

ALTER TABLE diagnostic_reports ENABLE ROW LEVEL SECURITY;
CREATE POLICY diagnostic_reports_owner ON diagnostic_reports FOR ALL TO authenticated
  USING (EXISTS (SELECT 1 FROM diagnostics d WHERE d.id = diagnostic_reports.diagnostic_id AND d.user_id::text = auth.uid()::text))
  WITH CHECK (EXISTS (SELECT 1 FROM diagnostics d WHERE d.id = diagnostic_reports.diagnostic_id AND d.user_id::text = auth.uid()::text));

ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;
CREATE POLICY notifications_owner ON notifications FOR ALL TO authenticated
  USING (user_id::text = auth.uid()::text) WITH CHECK (user_id::text = auth.uid()::text);

ALTER TABLE user_favorites ENABLE ROW LEVEL SECURITY;
CREATE POLICY user_favorites_owner ON user_favorites FOR ALL TO authenticated
  USING (user_id::text = auth.uid()::text) WITH CHECK (user_id::text = auth.uid()::text);

ALTER TABLE saved_devices ENABLE ROW LEVEL SECURITY;
CREATE POLICY saved_devices_owner ON saved_devices FOR ALL TO authenticated
  USING (user_id::text = auth.uid()::text) WITH CHECK (user_id::text = auth.uid()::text);

-- Public read-only catalog and knowledge tables
ALTER TABLE devices ENABLE ROW LEVEL SECURITY;
ALTER TABLE manufacturers ENABLE ROW LEVEL SECURITY;
ALTER TABLE device_models ENABLE ROW LEVEL SECURITY;
ALTER TABLE components ENABLE ROW LEVEL SECURITY;
ALTER TABLE three_d_assets ENABLE ROW LEVEL SECURITY;
ALTER TABLE asset_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE knowledge_articles ENABLE ROW LEVEL SECURITY;
ALTER TABLE knowledge_references ENABLE ROW LEVEL SECURITY;
CREATE POLICY catalog_read_devices ON devices FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY catalog_read_mfr ON manufacturers FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY catalog_read_models ON device_models FOR SELECT TO anon, authenticated USING (is_supported = true);
CREATE POLICY catalog_read_components ON components FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY catalog_read_assets ON three_d_assets FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY catalog_read_versions ON asset_versions FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY knowledge_read_articles ON knowledge_articles FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY knowledge_read_refs ON knowledge_references FOR SELECT TO anon, authenticated USING (true);

-- Tables without client policies (service role only): users, ai_usage_logs, audit_logs.
-- Enable RLS with no permissive policies so anon/authenticated get no direct access.
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_usage_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;
