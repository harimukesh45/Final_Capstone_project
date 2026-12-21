from contextlib import contextmanager
from util.property_util import PropertyUtil


class DBConnection:
    connection = None

    @staticmethod
    def get_connection():
        import pyodbc

        if DBConnection.connection is None:
            db = pyodbc.connect(PropertyUtil.connection_string(), timeout=5)
            db.timeout = 10
            DBConnection.connection = db
        return DBConnection.connection

    @staticmethod
    def close():
        if DBConnection.connection is not None:
            db, DBConnection.connection = DBConnection.connection, None
            db.close()


@contextmanager
def transaction(connection):
    """Commit all the work inside a with block together, or undo it on error."""
    cursor = connection.cursor()
    try:
        # Keep concurrent assignments from filling the same last analyst slot.
        cursor.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE")
        yield cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
