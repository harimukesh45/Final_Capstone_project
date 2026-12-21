"""Read-only connectivity and schema checks for the Windows installation."""

import sys
import pyodbc
from util.db_connection import DBConnection
from util.mongo_connection import get_database
from dao.security_service_impl import REPORTS

failed = False
try:
    print("ODBC drivers:", pyodbc.drivers())
    c = DBConnection.get_connection().cursor()
    for table in (
        "assets",
        "vulnerabilities",
        "findings",
        "incidents",
        "analysts",
        "incident_actions",
        "remediation_tasks",
        "pending_logs",
    ):
        c.execute(f"SELECT COUNT(*) FROM {table}")
        print(table, c.fetchone()[0])
    for report in REPORTS:
        c.execute(report)
        c.fetchall()
    c.close()
    print("SQL Server and all three report queries OK")
except Exception as error:
    failed = True
    print("SQL check failed:", error)
finally:
    DBConnection.close()
try:
    db = get_database()
    with db.client:
        db.command("ping")
        db.activity_log.find_one()
    print("MongoDB OK")
except Exception as error:
    failed = True
    print("MongoDB check failed:", error)
sys.exit(int(failed))
