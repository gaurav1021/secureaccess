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

4. Run the tests:

   ```powershell
   .\.venv\Scripts\python.exe -m pytest
   ```
