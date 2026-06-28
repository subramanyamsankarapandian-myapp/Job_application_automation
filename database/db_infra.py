import sqlite3
import os
import logging

logger = logging.getLogger("platform.db_infra")

class DatabaseEngine:
    """
    SQLite Database Infrastructure Layer.
    Configures journal mode (WAL), executes queries inside transactions,
    and handles automatic resource cleanups.
    """
    def __init__(self, db_path="storage/applications.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

    def get_connection(self):
        """Creates and configures an active SQLite connection with busy timeout."""
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL")
        except Exception as e:
            logger.warning(f"Failed to enable SQLite WAL mode: {e}")
        return conn

    def execute_query(self, query, params=None):
        """
        Executes a single read/write query.
        For updates, commits the transaction immediately.
        """
        if params is None:
            params = ()
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(query, params)
            conn.commit()
            query_upper = query.strip().upper()
            if query_upper.startswith("SELECT") or query_upper.startswith("PRAGMA"):
                return [dict(row) for row in cursor.fetchall()]
            return cursor.rowcount
        except Exception as e:
            conn.rollback()
            logger.error(f"SQL execution failure: {e} | Query: {query}")
            raise e
        finally:
            conn.close()

    def execute_transaction(self, queries):
        """
        Executes a list of (sql, params) tuples inside a single transaction.
        If any query fails, rolls back the entire batch.
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            for sql, params in queries:
                cursor.execute(sql, params or ())
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            logger.error(f"SQL transaction failure: {e}")
            raise e
        finally:
            conn.close()
