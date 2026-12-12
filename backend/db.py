from __future__ import annotations
from typing import Optional
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from .paths import database_path, resource_root

class ClosingConnection(sqlite3.Connection):
    def __exit__(self, exc_type, exc, tb):
        try:
            return super().__exit__(exc_type, exc, tb)
        finally:
            self.close()


def connect(path: Optional[Path] = None) -> sqlite3.Connection:
    db_path = path or database_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db_path), timeout=30, isolation_level=None, factory=ClosingConnection)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=NORMAL")
    con.execute("PRAGMA busy_timeout=30000")
    return con


def initialize(path: Optional[Path] = None) -> None:
    schema = resource_root() / "database" / "schema.sql"
    if not schema.exists():
        schema = Path(__file__).resolve().parents[1] / "database" / "schema.sql"
    with connect(path) as con:
        con.executescript(schema.read_text(encoding="utf-8"))


@contextmanager
def transaction(path: Optional[Path] = None):
    con = connect(path)
    try:
        con.execute("BEGIN IMMEDIATE")
        yield con
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def rows(query: str, args=(), path: Optional[Path] = None):
    with connect(path) as con:
        return [dict(r) for r in con.execute(query, args).fetchall()]


def one(query: str, args=(), path: Optional[Path] = None):
    with connect(path) as con:
        row = con.execute(query, args).fetchone()
        return dict(row) if row else None
