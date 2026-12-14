CREATE TABLE IF NOT EXISTS career_claims (
    claim_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    user_id TEXT NOT NULL,

    claim_type TEXT NOT NULL CHECK (
        claim_type IN (
            'role',
            'achievement',
            'skill',
            'responsibility',
            'credential',
            'education'
        )
    ),

    statement TEXT NOT NULL,

    org TEXT,
    title TEXT,
    start_date VARCHAR(7),
    end_date VARCHAR(7),

    proficiency TEXT,

    status TEXT NOT NULL DEFAULT 'provisional'
        CHECK (
            status IN (
                'provisional',
                'approved',
                'rejected',
                'disputed'
            )
        ),

    version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CHECK (
    start_date IS NULL
    OR start_date ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'
),

CHECK (
    end_date IS NULL
    OR end_date ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'
),

CHECK (
    end_date IS NULL
    OR start_date IS NULL
    OR end_date >= start_date
),

    UNIQUE (claim_id, user_id)
);


CREATE TABLE IF NOT EXISTS evidence_sources (
    evidence_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    user_id TEXT NOT NULL,

    document_id TEXT NOT NULL,

    span_start INTEGER,
    span_end INTEGER,

    quote TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CHECK (
        span_start IS NULL
        OR span_start >= 0
    ),

    CHECK (
        span_end IS NULL
        OR span_start IS NULL
        OR span_end >= span_start
    ),

    UNIQUE (evidence_id, user_id)
);

CREATE TABLE IF NOT EXISTS claim_evidence (
    claim_id UUID NOT NULL,
    evidence_id UUID NOT NULL,
    user_id TEXT NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    PRIMARY KEY (claim_id, evidence_id),

    FOREIGN KEY (claim_id, user_id)
        REFERENCES career_claims (claim_id, user_id),

    FOREIGN KEY (evidence_id, user_id)
        REFERENCES evidence_sources (evidence_id, user_id)
);

CREATE TABLE IF NOT EXISTS claim_revisions (
    revision_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    claim_id UUID NOT NULL,
    user_id TEXT NOT NULL,

    version INTEGER NOT NULL,

    claim_type TEXT NOT NULL CHECK (
    claim_type IN (
        'role',
        'achievement',
        'skill',
        'responsibility',
        'credential',
        'education'
    )
),
    statement TEXT NOT NULL,

    org TEXT,
    title TEXT,
    start_date VARCHAR(7),
    end_date VARCHAR(7),
    proficiency TEXT,

    status TEXT NOT NULL CHECK (
        status IN (
            'provisional',
            'approved',
            'rejected',
            'disputed'
        )
    ),

    changed_by TEXT NOT NULL,

    CHECK (
        start_date IS NULL
        OR start_date ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'
    ),

    CHECK (
        end_date IS NULL
        OR end_date ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'
    ),

    CHECK (
        end_date IS NULL
        OR start_date IS NULL
        OR end_date >= start_date
    ),

    change_reason TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (claim_id, version),

    FOREIGN KEY (claim_id, user_id)
        REFERENCES career_claims (claim_id, user_id)
);

CREATE TABLE IF NOT EXISTS claim_reviews (
    review_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    claim_id UUID NOT NULL,
    user_id TEXT NOT NULL,

    decision TEXT NOT NULL CHECK (
        decision IN ('approved', 'rejected', 'disputed')
    ),

    reviewed_by TEXT NOT NULL,

    comment TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    FOREIGN KEY (claim_id, user_id)
        REFERENCES career_claims (claim_id, user_id)
);

CREATE TABLE IF NOT EXISTS duplicate_reviews (
    duplicate_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    user_id TEXT NOT NULL,

    claim_id UUID NOT NULL,
    possible_duplicate_claim_id UUID NOT NULL,

    similarity_score NUMERIC(6,5) NOT NULL
        CHECK (similarity_score >= 0 AND similarity_score <= 1),

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (
            status IN ('pending', 'confirmed_duplicate', 'not_duplicate')
        ),

    reviewed_by TEXT,
    reviewed_at TIMESTAMPTZ,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CHECK (claim_id <> possible_duplicate_claim_id),

    FOREIGN KEY (claim_id, user_id)
        REFERENCES career_claims (claim_id, user_id),

    FOREIGN KEY (possible_duplicate_claim_id, user_id)
        REFERENCES career_claims (claim_id, user_id),

    UNIQUE (claim_id, possible_duplicate_claim_id)
);
CREATE TABLE IF NOT EXISTS event_outbox (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    user_id TEXT NOT NULL,
    claim_id UUID NOT NULL,

    event_type TEXT NOT NULL
        CHECK (event_type = 'claim.changed'),

    payload JSONB NOT NULL,

    published BOOLEAN NOT NULL DEFAULT FALSE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    published_at TIMESTAMPTZ,

    FOREIGN KEY (claim_id, user_id)
        REFERENCES career_claims (claim_id, user_id)
);

CREATE TABLE IF NOT EXISTS claim_embeddings (
    embedding_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    claim_id UUID NOT NULL,
    user_id TEXT NOT NULL,

    embedding JSONB NOT NULL,

    model_name TEXT NOT NULL,
    dimensions INTEGER NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CHECK (jsonb_typeof(embedding) = 'array'),
    CHECK (dimensions > 0),

    FOREIGN KEY (claim_id, user_id)
        REFERENCES career_claims (claim_id, user_id),

    UNIQUE (claim_id, model_name)
);