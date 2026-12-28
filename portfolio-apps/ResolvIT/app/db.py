"""Small parameterized SQL adapter; SQLite locally or PostgreSQL via DATABASE_URL."""
import os
import sqlite3
from contextlib import contextmanager

@contextmanager
def connection():
    url = os.getenv("DATABASE_URL")
    if url:
        import psycopg
        from psycopg.rows import dict_row
        conn = psycopg.connect(url, row_factory=dict_row)
    else:
        conn = sqlite3.connect(os.getenv("DB_PATH", "app.db"), timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def execute(conn, sql, params=()):
    return conn.execute(sql.replace("?", "%s") if os.getenv("DATABASE_URL") else sql, params)

def records(conn, sql, params=()):
    return [dict(row) for row in execute(conn, sql, params).fetchall()]
