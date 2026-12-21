"""One-time SQL Server setup for the bundled SecurityOperations schema."""

import re
import pyodbc
from util.property_util import ROOT, PropertyUtil


def setup():
    if PropertyUtil.read()["sql"]["database"] != "SecurityOperations":
        raise ValueError("The scripts target SecurityOperations. Check the database name.")
    db = pyodbc.connect(PropertyUtil.connection_string("master"), autocommit=True, timeout=6)
    try:
        cursor = db.cursor()
        cursor.execute("SELECT DB_ID(N'SecurityOperations')")
        if cursor.fetchone()[0] is not None:
            print(
                "SecurityOperations already exists. No changes made. Run python -m util.check_setup"
            )
            return
        for filename in ("schema.sql", "sample_data.sql"):
            script = (ROOT / "sql" / filename).read_text(encoding="utf-8")
            for batch in re.split(r"(?m)^GO\s*$", script):
                if batch.strip():
                    cursor.execute(batch)
                    while cursor.nextset():
                        pass
            print(filename, "completed")
        cursor.close()
    finally:
        db.close()


if __name__ == "__main__":
    try:
        setup()
    except (pyodbc.Error, ValueError) as error:
        print("Setup stopped. Check permissions and inspect any partial database in SSMS.", error)
        raise SystemExit(1)
