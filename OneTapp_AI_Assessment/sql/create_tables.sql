-- =============================================================================
-- FMCG Analytics Database Schema
-- OneTapp Consulting AI Engineer Assessment
-- Purpose: Normalized star-schema-lite design for beverage sales analytics
-- =============================================================================

DROP TABLE IF EXISTS sales_fact;
DROP INDEX IF EXISTS idx_sales_date;
DROP INDEX IF EXISTS idx_sales_region;
DROP INDEX IF EXISTS idx_sales_product;
DROP INDEX IF EXISTS idx_sales_promotion;
DROP INDEX IF EXISTS idx_sales_campaign;

CREATE TABLE sales_fact (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_date           DATE            NOT NULL,
    week_num            INTEGER         NOT NULL,
    month_name          TEXT            NOT NULL,
    region              TEXT            NOT NULL,
    state               TEXT            NOT NULL,
    product             TEXT            NOT NULL,
    category            TEXT            NOT NULL,
    promotion           TEXT            NOT NULL,
    promotion_type      TEXT            NOT NULL,
    units_sold          INTEGER         NOT NULL CHECK (units_sold >= 0),
    revenue             REAL            NOT NULL CHECK (revenue >= 0),
    inventory_before    INTEGER         NOT NULL CHECK (inventory_before >= 0),
    inventory_after     INTEGER         NOT NULL CHECK (inventory_after >= 0),
    discount_pct        REAL            NOT NULL CHECK (discount_pct >= 0 AND discount_pct <= 100),
    campaign_name       TEXT            NOT NULL,
    cost                REAL            NOT NULL CHECK (cost >= 0),
    profit              REAL            NOT NULL,
    margin_pct          REAL            NOT NULL
);

-- Performance indexes for common analytical filters and group-bys
CREATE INDEX idx_sales_date ON sales_fact (sale_date);
CREATE INDEX idx_sales_region ON sales_fact (region);
CREATE INDEX idx_sales_product ON sales_fact (product);
CREATE INDEX idx_sales_promotion ON sales_fact (promotion);
CREATE INDEX idx_sales_campaign ON sales_fact (campaign_name);
CREATE INDEX idx_sales_month ON sales_fact (month_name);
CREATE INDEX idx_sales_category ON sales_fact (category);
