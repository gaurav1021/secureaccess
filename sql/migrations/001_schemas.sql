-- 001_schemas.sql
-- Purpose: create one schema per authorization strategy (CLAUDE.md 4.3).
-- Shared core tables (entities, namespace, tuples) live in `public`.
-- Idempotent: safe to execute more than once.

CREATE SCHEMA IF NOT EXISTS rebac_cte;      -- Strategy A: recursive CTE evaluation at check time
CREATE SCHEMA IF NOT EXISTS rebac_closure;  -- Strategy B: materialized closure table
CREATE SCHEMA IF NOT EXISTS rbac;           -- Strategy C: RBAC0 baseline
