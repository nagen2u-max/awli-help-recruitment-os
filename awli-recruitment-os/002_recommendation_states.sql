-- Forward migration 002. Run once as migration owner after 001.

BEGIN;


CREATE TABLE recommendation_states (
	scope_key VARCHAR(100) NOT NULL, 
	student_id VARCHAR(36), 
	school_id VARCHAR(36), 
	fingerprint VARCHAR(64) NOT NULL, 
	generation INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	completed_at TIMESTAMP WITH TIME ZONE, 
	id VARCHAR(36) NOT NULL, 
	tenant_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tenant_id, scope_key), 
	FOREIGN KEY(tenant_id, student_id) REFERENCES students (tenant_id, id), 
	FOREIGN KEY(tenant_id, school_id) REFERENCES schools (tenant_id, id)
)

;

CREATE INDEX ix_recommendation_states_tenant_id ON recommendation_states (tenant_id);

ALTER TABLE recommendation_states ADD CONSTRAINT recommendation_tenant_fk FOREIGN KEY (tenant_id) REFERENCES tenants(id);

ALTER TABLE recommendation_states ENABLE ROW LEVEL SECURITY;

ALTER TABLE recommendation_states FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON recommendation_states USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true));

DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='awli_app') THEN GRANT SELECT,INSERT,UPDATE,DELETE ON recommendation_states TO awli_app; END IF; END $$;

INSERT INTO schema_migrations(version) VALUES (2);

COMMIT;
