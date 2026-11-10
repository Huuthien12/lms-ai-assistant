# Existing SQL Server and MySQL status

## SQL Server

- Windows registry confirms SQL Server 2019 default instance `MSSQLSERVER` (`MSSQL15.MSSQLSERVER`).
- Its executable path is under `D:\SQL\MSSQL15.MSSQLSERVER\...\sqlservr.exe`.
- Registry startup setting is automatic and TCP is configured for port 1433.
- No `sqlservr` process or TCP listener on 1433 was observed.
- Direct service-status APIs were denied to the current session, so stopped versus inaccessible cannot be distinguished without an operator-authorized status check.

## MySQL

- MySQL Server 8.0 is installed; service registry identifies `MySQL80` and its `mysqld.exe` path.
- Its sanitized configuration reports port 3306.
- No `mysqld` process or TCP listener on 3306 was observed.

## Database safety

No database connection, database-name enumeration, SQL query, schema check, or credential access was performed. Consequently, no conclusion can be made about which databases are test, production, or safe for FastAPI startup.
