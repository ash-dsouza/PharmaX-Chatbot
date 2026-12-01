import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional, Tuple

from dotenv import load_dotenv

# Project root is two levels above this file.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / "backend" / ".env")

_default_db_path = PROJECT_ROOT / "database" / "pharmacy.db"
_configured_db_path = os.getenv("SQLITE_DB_PATH")
DATABASE_PATH = (
    Path(_configured_db_path).expanduser()
    if _configured_db_path
    else _default_db_path
)

if not DATABASE_PATH.is_absolute():
    DATABASE_PATH = (PROJECT_ROOT / DATABASE_PATH).resolve()


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Open and reliably close a SQLite connection."""
    if not DATABASE_PATH.exists():
        raise FileNotFoundError(
            f"SQLite database not found at {DATABASE_PATH}. "
            "Run the medicine import step first."
        )

    connection = sqlite3.connect(
        str(DATABASE_PATH),
        timeout=30,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
    finally:
        connection.close()


def check_database_connection() -> Tuple[bool, Optional[str]]:
    try:
        with get_connection() as connection:
            connection.execute("SELECT COUNT(*) FROM medicines").fetchone()
        return True, None
    except Exception as exc:
        # Log locally; do not expose paths or database details to API clients.
        print(f"SQLite connection check failed: {type(exc).__name__}: {exc}")
        return False, "Could not connect to the SQLite database."
