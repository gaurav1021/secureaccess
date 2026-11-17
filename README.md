# SecureAccess

A relationship-based (Zanzibar-style) authorization engine in PostgreSQL. This is a graduate database-systems research proof of concept, not a replacement for Zanzibar, OpenFGA, SpiceDB, Entra ID or Okta.

The project is under construction; see `PROGRESS.md` for status.

## Setup (Windows, PowerShell, PostgreSQL 18)

1. Create the virtual environment and install the package:

   ```powershell
   py -3.14 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m pip install -e .
   ```

   Any Python version from 3.12 up works.

2. Copy `.env.example` to `.env` and fill in `PGUSER` and `PGPASSWORD`. The file must be named exactly `.env`, not `.env.txt`.

3. Create the databases, check the connection and apply the migrations:

   ```powershell
   .\.venv\Scripts\python.exe scripts\create_databases.py
   .\.venv\Scripts\python.exe scripts\check_connection.py
   .\.venv\Scripts\python.exe scripts\migrate.py --db all
   .\.venv\Scripts\python.exe scripts\seed.py
   ```

   `seed.py` loads the sample graph into `secureaccess_dev` only, and is safe to run more than once.

   `migrate.py` applies the numbered migrations in `sql/migrations/`. It then re-applies any strategy script in `sql/rebac_cte/`, `sql/rebac_closure/` or `sql/rbac/` whose content has changed.

4. Run the tests:

   ```powershell
   .\.venv\Scripts\python.exe -m pytest
   ```

   The property-based database tests commit real transactions and clean up after themselves. Their example count is set by `SECUREACCESS_PROPERTY_EXAMPLES` (default 40):

   ```powershell
   $env:SECUREACCESS_PROPERTY_EXAMPLES = 200; .\.venv\Scripts\python.exe -m pytest tests\test_cte_property.py
   ```

## Using Strategy A (recursive CTE)

```sql
SELECT rebac_cte.check(1, 'viewer', 'document', 8);         -- current state
SELECT rebac_cte.check_at(1, 'viewer', 'document', 8, now() - interval '1 day');
SELECT * FROM rebac_cte.lookup(1, 'viewer', 'document');
SELECT * FROM rebac_cte.expand('viewer', 'document', 8);
SET rebac_cte.max_depth = 10;                                 -- default 32
```

If the search would need to go deeper than `rebac_cte.max_depth`, the call raises SQLSTATE 54000 instead of answering. A check never returns a silent FALSE because of the depth limit.

## Using Strategy B (closure table)

```sql
SELECT rebac_closure.check(1, 'viewer', 'document', 8);       -- primary-key probe
SELECT * FROM rebac_closure.lookup(1, 'viewer', 'document');
SELECT * FROM rebac_closure.expand('viewer', 'document', 8);
SELECT * FROM rebac_closure.grant_tuple('document', 8, 'viewer', 'user', 3);
-- returns (tuples_inserted, tuples_revoked, closure_inserted, closure_deleted)
SELECT * FROM rebac_closure.rebuild();   -- full recomputation, e.g. after a bulk load; returns (deleted, inserted)
SELECT * FROM rebac_closure.diff();      -- empty when the closure matches a rebuild
```

`rebuild()` and `diff()` work in batches of users (optional argument, default 100). `rebuild()` applies only the difference, so readers keep a consistent snapshot while it runs. Run `ANALYZE rebac_closure.closure` after a large rebuild or load.

The closure reflects only writes made through the `rebac_closure` mutation functions. After raw or bulk writes to `public.relationship_tuples`, or writes through Strategy A, run `rebac_closure.rebuild()`. Closure writes need READ COMMITTED isolation and are serialized by one advisory lock. The closure holds current state only; for historical checks use `rebac_cte.check_at`.
