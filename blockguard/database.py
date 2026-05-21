"""
BlockGuard Database Module.

Handles all SQLite connection management and schema initialisation.
Uses context managers to guarantee connections are always closed properly.
"""
import sqlite3
from contextlib import contextmanager
from typing import Generator

# This is set once at app startup and used by the context manager.
_DATABASE_PATH: str = "blockguard_ledger.db"

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS ledger (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    filename              TEXT    NOT NULL,
    originating_node_hash TEXT    NOT NULL UNIQUE,
    perceptual_hash       TEXT,
    content_hash          TEXT,
    full_text             TEXT,
    previous_block_hash   TEXT    NOT NULL,
    owner                 TEXT    NOT NULL DEFAULT 'Anonymous',
    status                TEXT    NOT NULL DEFAULT 'Protected',
    timestamp             DATETIME DEFAULT CURRENT_TIMESTAMP
);
"""


def init_db(database_path: str) -> None:
    """Initialise the SQLite database and create the schema if it does not exist.

    This function is idempotent — safe to call multiple times on the same DB.

    Args:
        database_path: Filesystem path to the SQLite database file.
    """
    global _DATABASE_PATH
    _DATABASE_PATH = database_path

    with get_db() as db:
        db.executescript(_SCHEMA_SQL)


@contextmanager
def get_db() -> Generator[sqlite3.Connection, None, None]:
    """Provide a transactional database connection as a context manager.

    Yields:
        An open sqlite3.Connection with row_factory set to sqlite3.Row.

    Example::

        with get_db() as db:
            rows = db.execute("SELECT * FROM ledger").fetchall()
    """
    conn = sqlite3.connect(_DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")   # Better concurrent read performance
    conn.execute("PRAGMA foreign_keys=ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
