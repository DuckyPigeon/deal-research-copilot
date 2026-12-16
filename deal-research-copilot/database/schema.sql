
CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    company_name TEXT NOT NULL,
    normalized_name TEXT NOT NULL UNIQUE,
    website TEXT,
    domain TEXT,

    industry TEXT,
    headquarters TEXT,
    business_model TEXT,
    description TEXT,

    research_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (research_status IN (
            'pending',
            'in_progress',
            'completed',
            'needs_review'
        )),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    company_id INTEGER NOT NULL,
    url TEXT NOT NULL,
    title TEXT,

    retrieved_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    http_status INTEGER,
    crawl_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (crawl_status IN (
            'pending',
            'success',
            'failed',
            'skipped'
        )),

    error_message TEXT,

    source_type TEXT NOT NULL DEFAULT 'unknown',

    quality_label TEXT NOT NULL DEFAULT 'unknown'
        CHECK (quality_label IN (
            'high',
            'medium',
            'low',
            'unknown'
        )),

    quality_explanation TEXT,

    FOREIGN KEY (company_id)
        REFERENCES companies(id)
        ON DELETE CASCADE,

    UNIQUE(company_id, url)
);


CREATE TABLE IF NOT EXISTS extracted_facts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    company_id INTEGER NOT NULL,
    source_id INTEGER,

    field_name TEXT NOT NULL,
    extracted_value TEXT NOT NULL,

    extraction_method TEXT NOT NULL DEFAULT 'automatic',

    review_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (review_status IN (
            'pending',
            'verified',
            'rejected'
        )),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (company_id)
        REFERENCES companies(id)
        ON DELETE CASCADE,

    FOREIGN KEY (source_id)
        REFERENCES sources(id)
        ON DELETE SET NULL
);


-- Consolidated research claims.
-- Original extracted facts remain unchanged.
CREATE TABLE IF NOT EXISTS research_claims (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    company_id INTEGER NOT NULL,
    field_name TEXT NOT NULL,

    normalized_value TEXT NOT NULL,
    display_value TEXT NOT NULL,

    consolidation_method TEXT NOT NULL DEFAULT 'exact'
        CHECK (consolidation_method IN (
            'exact',
            'analyst'
        )),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (company_id)
        REFERENCES companies(id)
        ON DELETE CASCADE,

    UNIQUE(company_id, field_name, normalized_value)
);


-- Connects original extracted facts to consolidated claims.
CREATE TABLE IF NOT EXISTS claim_evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    claim_id INTEGER NOT NULL,
    fact_id INTEGER NOT NULL,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (claim_id)
        REFERENCES research_claims(id)
        ON DELETE CASCADE,

    FOREIGN KEY (fact_id)
        REFERENCES extracted_facts(id)
        ON DELETE CASCADE,

    UNIQUE(claim_id, fact_id)
);


CREATE INDEX IF NOT EXISTS idx_claims_company
ON research_claims(company_id);

CREATE INDEX IF NOT EXISTS idx_claims_field
ON research_claims(company_id, field_name);

CREATE INDEX IF NOT EXISTS idx_claim_evidence_claim
ON claim_evidence(claim_id);

CREATE INDEX IF NOT EXISTS idx_claim_evidence_fact
ON claim_evidence(fact_id);




CREATE TABLE IF NOT EXISTS research_gaps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    company_id INTEGER NOT NULL,
    field_name TEXT NOT NULL,
    description TEXT,

    status TEXT NOT NULL DEFAULT 'open'
        CHECK (status IN (
            'open',
            'resolved',
            'not_applicable'
        )),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (company_id)
        REFERENCES companies(id)
        ON DELETE CASCADE
);


CREATE TABLE IF NOT EXISTS research_actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    company_id INTEGER NOT NULL,

    field_name TEXT NOT NULL,
    action_title TEXT NOT NULL,
    action_description TEXT NOT NULL,

    priority TEXT NOT NULL
        CHECK (priority IN ('high', 'medium', 'low')),

    status TEXT NOT NULL DEFAULT 'recommended'
        CHECK (status IN (
            'recommended',
            'in_progress',
            'completed',
            'deferred',
            'retired'
        )),

    rationale TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TEXT,

    FOREIGN KEY (company_id)
        REFERENCES companies(id)
        ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sources_company
ON sources(company_id);

CREATE INDEX IF NOT EXISTS idx_facts_company
ON extracted_facts(company_id);

CREATE INDEX IF NOT EXISTS idx_gaps_company
ON research_gaps(company_id);