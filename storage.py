"""Single-worker relational store. No awaits inside transactions."""
import os
import sqlite3
from contextlib import contextmanager

import recovery
original = os.getenv("DATABASE_URL")
target = os.getenv("NEON_DATABASE_URL")
dsn = target or original
db = None
changes = 0

def connect():
    global db
    if dsn:
        db=recovery.open_pg(dsn)
    else:
        if os.getenv("RENDER") and not os.getenv("DB_PATH"):
            raise RuntimeError("Set DATABASE_URL on Render")
        db = sqlite3.connect(os.getenv("DB_PATH", "bots.db"), isolation_level=None)
        db.execute("PRAGMA journal_mode=WAL")
    return db

def q(sql, params=()):
    global changes
    if db is None or (dsn and db.closed):
        connect()
    result=db.execute(sql.replace("?", "%s") if dsn else sql, params)
    if result.rowcount and sql.lstrip().upper().startswith(("INSERT","UPDATE","DELETE")) and "delivery" not in sql:
        changes+=1
    return result

@contextmanager
def transaction():
    conn = db
    if dsn:
        with conn.transaction():
            yield
    else:
        q("BEGIN IMMEDIATE")
        try:
            yield
            q("COMMIT")
        except BaseException:
            q("ROLLBACK")
            raise

def init():
    conn=connect()
    schema(conn)
    if target:
        recovery.migrate(original,conn)
    elif dsn and q("SELECT 1 FROM bm_status WHERE name='moved'").fetchone():
        raise RuntimeError('This database was migrated. Configure the verified target.')
    print("Storage ready:", "Neon" if target else "PostgreSQL" if dsn else "SQLite", flush=True)

def schema(conn):
    q=conn.execute
    q("""CREATE TABLE IF NOT EXISTS bots(
        id BIGINT PRIMARY KEY, owner BIGINT NOT NULL, name TEXT NOT NULL,
        token BYTEA NOT NULL, active INT NOT NULL, cursor BIGINT DEFAULT 0)""")
    q("CREATE INDEX IF NOT EXISTS bots_owner ON bots(owner)")
    q("""CREATE TABLE IF NOT EXISTS versions(
        bot BIGINT REFERENCES bots(id), v INT, src TEXT, PRIMARY KEY(bot,v))""")
    q("""CREATE TABLE IF NOT EXISTS entries(
        bot BIGINT REFERENCES bots(id), person BIGINT, key TEXT, value TEXT,
        PRIMARY KEY(bot,person,key))""")
    q("""CREATE TABLE IF NOT EXISTS videos(
        bot BIGINT REFERENCES bots(id), title TEXT, file_id TEXT, PRIMARY KEY(bot,title))""")
    q("""CREATE TABLE IF NOT EXISTS delivery(
        bot BIGINT, event BIGINT, received BIGINT, PRIMARY KEY(bot,event))""")
    q("CREATE INDEX IF NOT EXISTS delivery_time ON delivery(received)")
    q("""CREATE TABLE IF NOT EXISTS bot_controls(
         bot BIGINT PRIMARY KEY REFERENCES bots(id), config TEXT NOT NULL)""")
    q("""CREATE TABLE IF NOT EXISTS conversations(
         bot BIGINT REFERENCES bots(id), person BIGINT, value TEXT NOT NULL,
         PRIMARY KEY(bot,person))""")
    q("""CREATE TABLE IF NOT EXISTS studio_threads(
        owner BIGINT NOT NULL, tid TEXT NOT NULL, rev BIGINT NOT NULL,
        updated BIGINT NOT NULL, title BYTEA NOT NULL, body BYTEA NOT NULL,
        PRIMARY KEY(owner,tid))""")
    q("CREATE INDEX IF NOT EXISTS studio_recent ON studio_threads(owner,updated DESC)")

    q("CREATE TABLE IF NOT EXISTS bm_status(name TEXT PRIMARY KEY, stamp BIGINT NOT NULL)")
    q("CREATE TABLE IF NOT EXISTS integration_checks(name TEXT PRIMARY KEY, result TEXT)")
    recovery.create_store(conn)

def begin_request():
    # Keep old in-flight Telegram and API writes together across a Render cutover.
    if target or not dsn:return True
    if not q("SELECT pg_try_advisory_lock_shared(?)",(recovery.FENCE,)).fetchone()[0]:return False
    if q("SELECT 1 FROM bm_status WHERE name='moved'").fetchone():
        end_request()
        return False
    return True

def end_request():
    if dsn and not target and db and not db.closed:
        q("SELECT pg_advisory_unlock_shared(?)",(recovery.FENCE,))
