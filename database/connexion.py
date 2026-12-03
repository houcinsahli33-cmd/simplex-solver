
import os
import ssl
try:
    import certifi
except ImportError:
    certifi = None
from functools import lru_cache
from contextvars import ContextVar
from contextlib import contextmanager
import pymysql

from pathlib import Path
from dotenv import load_dotenv

# Charger le fichier .env
racine = Path(__file__).resolve().parent.parent
load_dotenv(racine / ".env")


# Reuse TLS trust configuration, not authenticated database sessions.
@lru_cache(maxsize=1)
def _tls_context():
    return ssl.create_default_context(cafile=certifi.where() if certifi else None)

_read_scope = ContextVar('simplex_read_scope', default=None)

class _ReadLease:
    def __init__(self, connection):
        self.connection = connection
    def cursor(self, *args, **kwargs):
        return self.connection.cursor(*args, **kwargs)
    def close(self):
        pass  # The enclosing read scope owns the connection.

@contextmanager
def read_scope():
    # Only used for the read-only dashboard aggregation; no cross-request pool.
    token = _read_scope.set([])
    try:
        yield
    finally:
        connections = _read_scope.get()
        _read_scope.reset(token)
        for connection in connections:
            connection.close()

def get_connection():
    scope = _read_scope.get()
    if scope is None:
        return _connect()
    if not scope:
        connection = _connect()
        try:
            connection.autocommit(True)
        except Exception:
            connection.close()
            raise
        scope.append(connection)
    return _ReadLease(scope[0])

def _connect():

    options_tls = {}

    if os.getenv("DB_SSL", "0") == "1" or os.getenv("VERCEL") == "1":
        options_tls["ssl"] = _tls_context()

    return pymysql.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=15, read_timeout=15, write_timeout=15,
        **options_tls
    )


# Tester la connexion
if __name__ == "__main__":

    try:
        connexion = get_connection()

        try:
            print("Connexion MySQL reussie !")

            with connexion.cursor() as cursor:

                cursor.execute("SHOW TABLES")
                tables = cursor.fetchall()

                print("Nombre de tables :", len(tables))

                for table in tables:
                    print("-", list(table.values())[0])

        finally:
            connexion.close()

    except (pymysql.MySQLError, KeyError, ValueError) as erreur:
        print("Erreur de connexion :", erreur)
        raise SystemExit(1)
