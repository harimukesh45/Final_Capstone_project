"""Run real service queries against disposable SQLite tables, translating T-SQL syntax only."""

import re
import sqlite3
from datetime import datetime
from util.property_util import ROOT

sqlite3.register_adapter(datetime, lambda dt: dt.isoformat())


class TestCursor(sqlite3.Cursor):
    def execute(self, sql, params=()):
        if sql.startswith("SET TRANSACTION"):
            return super().execute("BEGIN")
        match = re.search(r"OUTPUT INSERTED\.(\w+)", sql)
        if match:
            sql = sql.replace(match[0], "") + " RETURNING " + match[1]
        if "TOP (10)" in sql:
            sql = sql.replace("TOP (10)", "").strip().rstrip(";") + " LIMIT 10"
        return super().execute(sql, params)


class TestConnection(sqlite3.Connection):
    def cursor(self):
        return super().cursor(factory=TestCursor)


def sample_database():
    db = sqlite3.connect(":memory:", factory=TestConnection)
    db.execute("PRAGMA foreign_keys=ON")
    schema = (ROOT / "sql/schema.sql").read_text().split("BEGIN TRANSACTION;")[1]
    schema = schema.replace("INT IDENTITY(1,1)", "INTEGER").replace("NVARCHAR(MAX)", "TEXT")
    seed = (ROOT / "sql/sample_data.sql").read_text()
    seed = "INSERT INTO assets" + seed.split("INSERT INTO assets")[1]
    db.executescript("BEGIN;" + schema.replace("\nGO\n", "\n"))
    db.executescript("BEGIN;" + seed.replace("\nGO\n", "\n"))
    return db
