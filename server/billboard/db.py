"""SQLite migrations and request-scoped connections; no destructive startup work."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from flask import current_app, g


def connect(path, timeout=2):
    connection = sqlite3.connect(str(path), timeout=timeout)
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA foreign_keys=ON')
    return connection


@contextmanager
def transaction(path, timeout=2):
    """Commit/rollback and always close an owned connection."""
    connection = connect(path, timeout)
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def get_db():
    if 'db' not in g:
        g.db = connect(current_app.config['DATABASE'])
    return g.db


def close_db(error=None):
    connection = g.pop('db', None)
    if connection is not None:
        connection.close()


def migrate(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with transaction(path) as connection:
        connection.execute('PRAGMA journal_mode=WAL')
        connection.execute('CREATE TABLE IF NOT EXISTS schema_migrations (version TEXT PRIMARY KEY)')
        for file in sorted(Path(__file__).with_name('migrations').glob('*.sql')):
            if connection.execute('SELECT 1 FROM schema_migrations WHERE version=?', (file.name,)).fetchone():
                continue
            # Script and migration marker commit atomically.
            name = file.name.replace("'", "''")
            connection.executescript("BEGIN IMMEDIATE;\n" + file.read_text() +
                                     f"\nINSERT INTO schema_migrations VALUES ('{name}');\nCOMMIT;")
