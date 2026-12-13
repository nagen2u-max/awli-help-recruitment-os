-- Corrected fresh-install baseline, logical version 1. PostgreSQL 16+.
-- Supersedes 001_initial.sql for fresh installs only; original retained unchanged.
-- Tenant table creation moved before tenant foreign keys; no domain definition changes.

BEGIN;

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE tenants (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(200) NOT NULL, 
	PRIMARY KEY (id)
)

;



CREATE TABLE agent_traces (
	actor_id VARCHAR(100) NOT NULL, 
	agent VARCHAR(60) NOT NULL, 
	tool VARCHAR(100) NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	duration_ms INTEGER NOT NULL, 
	details JSON NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, id)
)

;

CREATE INDEX ix_agent_traces_tenant_id ON agent_traces (tenant_id);

ALTER TABLE agent_traces ADD CONSTRAINT agent_traces_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE agent_traces ENABLE ROW LEVEL SECURITY;

ALTER TABLE agent_traces FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON agent_traces USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE audit_logs (
	actor_id VARCHAR(100) NOT NULL, 
	action VARCHAR(100) NOT NULL, 
	entity_id VARCHAR(100), 
	details JSON NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, id)
)

;

CREATE INDEX ix_audit_logs_tenant_id ON audit_logs (tenant_id);

ALTER TABLE audit_logs ADD CONSTRAINT audit_logs_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;

ALTER TABLE audit_logs FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON audit_logs USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE campaigns (
	name VARCHAR(200) NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	segment JSON NOT NULL, 
	cadence_days INTEGER NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, id)
)

;

CREATE INDEX ix_campaigns_tenant_id ON campaigns (tenant_id);

ALTER TABLE campaigns ADD CONSTRAINT campaigns_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE campaigns ENABLE ROW LEVEL SECURITY;

ALTER TABLE campaigns FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON campaigns USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE configurations (
	key VARCHAR(100) NOT NULL, 
	version INTEGER NOT NULL, 
	value JSON NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, key, version)
)

;

CREATE INDEX ix_configurations_tenant_id ON configurations (tenant_id);

ALTER TABLE configurations ADD CONSTRAINT configurations_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE configurations ENABLE ROW LEVEL SECURITY;

ALTER TABLE configurations FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON configurations USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE events (
	name VARCHAR(200) NOT NULL, 
	starts_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	cost FLOAT NOT NULL, 
	profile JSON NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, id)
)

;

CREATE INDEX ix_events_tenant_id ON events (tenant_id);

ALTER TABLE events ADD CONSTRAINT events_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE events ENABLE ROW LEVEL SECURITY;

ALTER TABLE events FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON events USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE knowledge (
	key VARCHAR(100) NOT NULL, 
	version INTEGER NOT NULL, 
	kind VARCHAR(30) NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	source TEXT NOT NULL, 
	content JSON NOT NULL, 
	effective_from TIMESTAMP WITH TIME ZONE NOT NULL, 
	effective_until TIMESTAMP WITH TIME ZONE NOT NULL, 
	last_verified TIMESTAMP WITH TIME ZONE, 
	verified_by VARCHAR(100), 
	status VARCHAR(30) NOT NULL, 
	confidence FLOAT NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, key, version)
)

;

CREATE INDEX ix_knowledge_tenant_id ON knowledge (tenant_id);

ALTER TABLE knowledge ADD CONSTRAINT knowledge_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE knowledge ENABLE ROW LEVEL SECURITY;

ALTER TABLE knowledge FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON knowledge USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE schools (
	name VARCHAR(200) NOT NULL, 
	stage VARCHAR(30) NOT NULL, 
	owner_id VARCHAR(100), 
	profile JSON NOT NULL, 
	signals JSON NOT NULL, 
	last_engagement TIMESTAMP WITH TIME ZONE, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, id)
)

;

CREATE INDEX ix_schools_tenant_id ON schools (tenant_id);

ALTER TABLE schools ADD CONSTRAINT schools_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE schools ENABLE ROW LEVEL SECURITY;

ALTER TABLE schools FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON schools USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));




CREATE TABLE school_events (
	school_id VARCHAR(36) NOT NULL, 
	event_id VARCHAR(36) NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, school_id, event_id), 
	FOREIGN KEY(tenant_id, school_id) REFERENCES schools (tenant_id, id), 
	FOREIGN KEY(tenant_id, event_id) REFERENCES events (tenant_id, id)
)

;

CREATE INDEX ix_school_events_tenant_id ON school_events (tenant_id);

ALTER TABLE school_events ADD CONSTRAINT school_events_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE school_events ENABLE ROW LEVEL SECURITY;

ALTER TABLE school_events FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON school_events USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE students (
	name VARCHAR(200) NOT NULL, 
	school_id VARCHAR(36), 
	owner_id VARCHAR(100), 
	stage VARCHAR(30) NOT NULL, 
	profile JSON NOT NULL, 
	signals JSON NOT NULL, 
	minor BOOLEAN NOT NULL, 
	guardian_verified BOOLEAN NOT NULL, 
	do_not_contact BOOLEAN NOT NULL, 
	retention_until TIMESTAMP WITH TIME ZONE, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, id), 
	FOREIGN KEY(tenant_id, school_id) REFERENCES schools (tenant_id, id)
)

;

CREATE INDEX ix_students_tenant_id ON students (tenant_id);

ALTER TABLE students ADD CONSTRAINT students_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE students ENABLE ROW LEVEL SECURITY;

ALTER TABLE students FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON students USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE applications (
	student_id VARCHAR(36) NOT NULL, 
	programme VARCHAR(200) NOT NULL, 
	intake VARCHAR(40) NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	missing_documents JSON NOT NULL, 
	crm_id VARCHAR(100), 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, crm_id), 
	UNIQUE (tenant_id, id), 
	FOREIGN KEY(tenant_id, student_id) REFERENCES students (tenant_id, id)
)

;

CREATE INDEX ix_applications_tenant_id ON applications (tenant_id);

ALTER TABLE applications ADD CONSTRAINT applications_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE applications ENABLE ROW LEVEL SECURITY;

ALTER TABLE applications FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON applications USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE captures (
	event_id VARCHAR(36) NOT NULL, 
	name VARCHAR(200) NOT NULL, 
	phone VARCHAR(30) NOT NULL, 
	profile JSON NOT NULL, 
	minor BOOLEAN NOT NULL, 
	marketing BOOLEAN NOT NULL, 
	ai_processing BOOLEAN NOT NULL, 
	notice_version VARCHAR(80) NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	student_id VARCHAR(36), 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, event_id, phone, name), 
	FOREIGN KEY(tenant_id, event_id) REFERENCES events (tenant_id, id), 
	FOREIGN KEY(tenant_id, student_id) REFERENCES students (tenant_id, id)
)

;

CREATE INDEX ix_captures_tenant_id ON captures (tenant_id);

ALTER TABLE captures ADD CONSTRAINT captures_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE captures ENABLE ROW LEVEL SECURITY;

ALTER TABLE captures FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON captures USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE consents (
	student_id VARCHAR(36) NOT NULL, 
	purpose VARCHAR(40) NOT NULL, 
	channel VARCHAR(30) NOT NULL, 
	granted BOOLEAN NOT NULL, 
	notice_version VARCHAR(80) NOT NULL, 
	evidence TEXT NOT NULL, 
	actor_id VARCHAR(100) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(tenant_id, student_id) REFERENCES students (tenant_id, id)
)

;

CREATE INDEX ix_consents_tenant_id ON consents (tenant_id);

ALTER TABLE consents ADD CONSTRAINT consents_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE consents ENABLE ROW LEVEL SECURITY;

ALTER TABLE consents FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON consents USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE conversations (
	student_id VARCHAR(36), 
	channel VARCHAR(30) NOT NULL, 
	external_id VARCHAR(100) NOT NULL, 
	mode VARCHAR(30) NOT NULL, 
	owner_id VARCHAR(100), 
	last_inbound TIMESTAMP WITH TIME ZONE, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, external_id), 
	UNIQUE (tenant_id, id), 
	FOREIGN KEY(tenant_id, student_id) REFERENCES students (tenant_id, id)
)

;

CREATE INDEX ix_conversations_tenant_id ON conversations (tenant_id);

ALTER TABLE conversations ADD CONSTRAINT conversations_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;

ALTER TABLE conversations FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON conversations USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE drafts (
	student_id VARCHAR(36) NOT NULL, 
	body TEXT NOT NULL, 
	purpose VARCHAR(30) NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	approved_by VARCHAR(100), 
	template_name VARCHAR(100), 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, id), 
	FOREIGN KEY(tenant_id, student_id) REFERENCES students (tenant_id, id)
)

;

CREATE INDEX ix_drafts_tenant_id ON drafts (tenant_id);

ALTER TABLE drafts ADD CONSTRAINT drafts_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE drafts ENABLE ROW LEVEL SECURITY;

ALTER TABLE drafts FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON drafts USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE identities (
	student_id VARCHAR(36) NOT NULL, 
	kind VARCHAR(30) NOT NULL, 
	value VARCHAR(300) NOT NULL, 
	verified BOOLEAN NOT NULL, 
	shared BOOLEAN NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, kind, value, student_id), 
	FOREIGN KEY(tenant_id, student_id) REFERENCES students (tenant_id, id)
)

;

CREATE INDEX ix_identities_tenant_id ON identities (tenant_id);

ALTER TABLE identities ADD CONSTRAINT identities_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE identities ENABLE ROW LEVEL SECURITY;

ALTER TABLE identities FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON identities USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE participations (
	student_id VARCHAR(36) NOT NULL, 
	event_id VARCHAR(36) NOT NULL, 
	attended BOOLEAN NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, student_id, event_id), 
	FOREIGN KEY(tenant_id, student_id) REFERENCES students (tenant_id, id), 
	FOREIGN KEY(tenant_id, event_id) REFERENCES events (tenant_id, id)
)

;

CREATE INDEX ix_participations_tenant_id ON participations (tenant_id);

ALTER TABLE participations ADD CONSTRAINT participations_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE participations ENABLE ROW LEVEL SECURITY;

ALTER TABLE participations FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON participations USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE tasks (
	student_id VARCHAR(36), 
	school_id VARCHAR(36), 
	title VARCHAR(300) NOT NULL, 
	reason TEXT NOT NULL, 
	priority INTEGER NOT NULL, 
	deadline TIMESTAMP WITH TIME ZONE NOT NULL, 
	owner_id VARCHAR(100) NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	dedupe_key VARCHAR(200), 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, dedupe_key), 
	FOREIGN KEY(tenant_id, student_id) REFERENCES students (tenant_id, id), 
	FOREIGN KEY(tenant_id, school_id) REFERENCES schools (tenant_id, id)
)

;

CREATE INDEX ix_tasks_tenant_id ON tasks (tenant_id);

ALTER TABLE tasks ADD CONSTRAINT tasks_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE tasks ENABLE ROW LEVEL SECURITY;

ALTER TABLE tasks FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON tasks USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE touchpoints (
	student_id VARCHAR(36) NOT NULL, 
	event_id VARCHAR(36), 
	school_id VARCHAR(36), 
	campaign_id VARCHAR(36), 
	kind VARCHAR(50) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(tenant_id, student_id) REFERENCES students (tenant_id, id), 
	FOREIGN KEY(tenant_id, event_id) REFERENCES events (tenant_id, id), 
	FOREIGN KEY(tenant_id, school_id) REFERENCES schools (tenant_id, id), 
	FOREIGN KEY(tenant_id, campaign_id) REFERENCES campaigns (tenant_id, id)
)

;

CREATE INDEX ix_touchpoints_tenant_id ON touchpoints (tenant_id);

ALTER TABLE touchpoints ADD CONSTRAINT touchpoints_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE touchpoints ENABLE ROW LEVEL SECURITY;

ALTER TABLE touchpoints FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON touchpoints USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE messages (
	conversation_id VARCHAR(36) NOT NULL, 
	direction VARCHAR(10) NOT NULL, 
	body TEXT NOT NULL, 
	external_id VARCHAR(150), 
	status VARCHAR(30) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, external_id), 
	FOREIGN KEY(tenant_id, conversation_id) REFERENCES conversations (tenant_id, id)
)

;

CREATE INDEX ix_messages_tenant_id ON messages (tenant_id);

ALTER TABLE messages ADD CONSTRAINT messages_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE messages ENABLE ROW LEVEL SECURITY;

ALTER TABLE messages FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON messages USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE outbox (
	draft_id VARCHAR(36) NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	attempts INTEGER NOT NULL, 
	provider_id VARCHAR(150), 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, draft_id), 
	FOREIGN KEY(tenant_id, draft_id) REFERENCES drafts (tenant_id, id)
)

;

CREATE INDEX ix_outbox_tenant_id ON outbox (tenant_id);

ALTER TABLE outbox ADD CONSTRAINT outbox_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE outbox ENABLE ROW LEVEL SECURITY;

ALTER TABLE outbox FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON outbox USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));


CREATE TABLE outcomes (
	application_id VARCHAR(36) NOT NULL, 
	kind VARCHAR(30) NOT NULL, 
	external_reference VARCHAR(200) NOT NULL, 
	value FLOAT, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, application_id, kind), 
	FOREIGN KEY(tenant_id, application_id) REFERENCES applications (tenant_id, id)
)

;

CREATE INDEX ix_outcomes_tenant_id ON outcomes (tenant_id);

ALTER TABLE outcomes ADD CONSTRAINT outcomes_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE outcomes ENABLE ROW LEVEL SECURITY;

ALTER TABLE outcomes FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON outcomes USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));

ALTER TABLE tenants ENABLE ROW LEVEL SECURITY;

ALTER TABLE tenants FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_self ON tenants USING (id = current_setting('app.tenant_id',true)) WITH CHECK (id = current_setting('app.tenant_id',true));

ALTER TABLE knowledge ADD CONSTRAINT valid_knowledge_dates CHECK (effective_until > effective_from);

ALTER TABLE knowledge ADD CONSTRAINT verified_provenance CHECK (status <> 'VERIFIED' OR (verified_by IS NOT NULL AND last_verified IS NOT NULL));

ALTER TABLE tasks ADD CONSTRAINT valid_priority CHECK (priority BETWEEN 0 AND 100);

ALTER TABLE events ADD CONSTRAINT nonnegative_cost CHECK (cost >= 0);

ALTER TABLE schools ADD CONSTRAINT valid_school_stage CHECK (stage IN ('DISCOVERED','QUALIFIED','CONTACTED','ENGAGED','ACTIVE','STRATEGIC'));

CREATE FUNCTION deny_audit_mutation() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'Audit logs are append-only'; END; $$;

CREATE TRIGGER immutable_audit BEFORE UPDATE OR DELETE ON audit_logs FOR EACH ROW EXECUTE FUNCTION deny_audit_mutation();

CREATE TABLE schema_migrations (version integer PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now());

INSERT INTO schema_migrations(version) VALUES (1);

COMMIT;