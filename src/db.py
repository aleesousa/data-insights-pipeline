"""Conexão e acesso aos dados do pipeline."""

from contextlib import closing, contextmanager

import psycopg2
from psycopg2.extensions import parse_dsn
from psycopg2.extras import RealDictCursor

if __package__:
    from .config import DATABASE_URL, DB_CONFIG
else:
    from config import DATABASE_URL, DB_CONFIG


@contextmanager
def cursor():
    if DATABASE_URL:
        options = parse_dsn(DATABASE_URL)
        options.setdefault("sslmode", "require")
        options.setdefault("connect_timeout", 5)
        connection = psycopg2.connect(**options)
    else:
        connection = psycopg2.connect(**DB_CONFIG, connect_timeout=5)
    with closing(connection), connection, connection.cursor(cursor_factory=RealDictCursor) as db:
        yield db


def list_products():
    with cursor() as db:
        db.execute("SELECT * FROM products ORDER BY id")
        return db.fetchall()


def save_report(markdown):
    with cursor() as db:
        db.execute("INSERT INTO insight_reports (markdown) VALUES (%s)", (markdown,))


def list_reports():
    with cursor() as db:
        db.execute("SELECT id, created_at FROM insight_reports ORDER BY id DESC")
        return db.fetchall()


def get_report(report_id=None):
    with cursor() as db:
        if report_id is None:
            db.execute("SELECT markdown FROM insight_reports ORDER BY id DESC LIMIT 1")
        else:
            db.execute("SELECT markdown FROM insight_reports WHERE id = %s", (report_id,))
        row = db.fetchone()
        return row["markdown"] if row else None
