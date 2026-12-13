# PostgreSQL physical ERD

## Identity and relationships

```mermaid
erDiagram
    schools {
        string name
        string stage
        string owner_id
        json profile
        json signals
        datetime last_engagement
        string id PK
        string tenant_id
        datetime created_at
    }
    students {
        string name
        string school_id
        string owner_id
        string stage
        json profile
        json signals
        boolean minor
        boolean guardian_verified
        boolean do_not_contact
        datetime retention_until
        string id PK
        string tenant_id
        datetime created_at
    }
    schools ||--o{ students : references
    identities {
        string student_id
        string kind
        string value
        boolean verified
        boolean shared
        string id PK
        string tenant_id
        datetime created_at
    }
    students ||--o{ identities : references
    consents {
        string student_id
        string purpose
        string channel
        boolean granted
        string notice_version
        string evidence
        string actor_id
        string id PK
        string tenant_id
        datetime created_at
    }
    students ||--o{ consents : references
    captures {
        string event_id
        string name
        string phone
        json profile
        boolean minor
        boolean marketing
        boolean ai_processing
        string notice_version
        string status
        string student_id
        string id PK
        string tenant_id
        datetime created_at
    }
    events ||--o{ captures : references
    students ||--o{ captures : references
```

## Recruitment funnel

```mermaid
erDiagram
    events {
        string name
        datetime starts_at
        number cost
        json profile
        string id PK
        string tenant_id
        datetime created_at
    }
    school_events {
        string school_id
        string event_id
        string status
        string id PK
        string tenant_id
        datetime created_at
    }
    events ||--o{ school_events : references
    schools ||--o{ school_events : references
    participations {
        string student_id
        string event_id
        boolean attended
        string id PK
        string tenant_id
        datetime created_at
    }
    events ||--o{ participations : references
    students ||--o{ participations : references
    applications {
        string student_id
        string programme
        string intake
        string status
        json missing_documents
        string crm_id
        string id PK
        string tenant_id
        datetime created_at
    }
    students ||--o{ applications : references
    outcomes {
        string application_id
        string kind
        string external_reference
        number value
        string id PK
        string tenant_id
        datetime created_at
    }
    applications ||--o{ outcomes : references
    touchpoints {
        string student_id
        string event_id
        string school_id
        string campaign_id
        string kind
        string id PK
        string tenant_id
        datetime created_at
    }
    students ||--o{ touchpoints : references
    events ||--o{ touchpoints : references
    schools ||--o{ touchpoints : references
    campaigns ||--o{ touchpoints : references
    campaigns {
        string name
        string status
        json segment
        number cadence_days
        string id PK
        string tenant_id
        datetime created_at
    }
```

## Operations and conversations

```mermaid
erDiagram
    tasks {
        string student_id
        string school_id
        string title
        string reason
        number priority
        datetime deadline
        string owner_id
        string status
        string dedupe_key
        string id PK
        string tenant_id
        datetime created_at
    }
    schools ||--o{ tasks : references
    students ||--o{ tasks : references
    recommendation_states {
        string scope_key
        string student_id
        string school_id
        string fingerprint
        number generation
        json payload
        string status
        datetime completed_at
        string id PK
        string tenant_id
        datetime created_at
    }
    students ||--o{ recommendation_states : references
    schools ||--o{ recommendation_states : references
    conversations {
        string student_id
        string channel
        string external_id
        string mode
        string owner_id
        datetime last_inbound
        string id PK
        string tenant_id
        datetime created_at
    }
    students ||--o{ conversations : references
    messages {
        string conversation_id
        string direction
        string body
        string external_id
        string status
        string id PK
        string tenant_id
        datetime created_at
    }
    conversations ||--o{ messages : references
    drafts {
        string student_id
        string body
        string purpose
        string status
        string approved_by
        string template_name
        string id PK
        string tenant_id
        datetime created_at
    }
    students ||--o{ drafts : references
    outbox {
        string draft_id
        string status
        number attempts
        string provider_id
        string id PK
        string tenant_id
        datetime created_at
    }
    drafts ||--o{ outbox : references
```

## Governance

`tenants` scopes every domain record. `knowledge` stores immutable content versions with review metadata; `configurations` stores scoring-weight versions; `audit_logs` and `agent_traces` store actor-scoped operational evidence. Full column types, indexes, constraints and policies are in `migrations/001_initial.sql`. Tenant references are enforced in PostgreSQL in addition to every composite domain reference.