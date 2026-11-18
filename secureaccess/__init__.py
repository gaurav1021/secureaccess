"""SecureAccess: relationship-based authorization engine in PostgreSQL.

Research proof of concept. Not a replacement for Zanzibar, OpenFGA, SpiceDB,
Entra ID, or Okta.
"""

from secureaccess import driver as _driver

_driver.configure()   # must run before psycopg is first imported (see secureaccess/driver.py)
