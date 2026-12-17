-- =============================================================
-- Data Insights Pipeline — Schema
-- =============================================================

CREATE TABLE IF NOT EXISTS products (
    id           INTEGER PRIMARY KEY,
    title        TEXT NOT NULL,
    category     TEXT NOT NULL,
    description  TEXT NOT NULL,
    price        NUMERIC(12, 2) NOT NULL CHECK (price >= 0),
    image        TEXT,
    rating       NUMERIC(3, 2) CHECK (rating BETWEEN 0 AND 5),
    rating_count INTEGER NOT NULL DEFAULT 0 CHECK (rating_count >= 0)
);

CREATE TABLE IF NOT EXISTS insight_reports (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    markdown   TEXT NOT NULL
);

ALTER TABLE products ENABLE ROW LEVEL SECURITY;
ALTER TABLE insight_reports ENABLE ROW LEVEL SECURITY;
