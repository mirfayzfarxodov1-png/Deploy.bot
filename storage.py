"""Single-worker relational store. No awaits inside transactions."""
import os
import sqlite3
from contextlib import contextmanager

dsn = os.getenv("DATABASE_URL")
db = None

def connect():
    global db
    if dsn:
        import psycopg
        db = psycopg.connect(dsn, autocommit=True, connect_timeout=5,
                             options="-c statement_timeout=5000 -c lock_timeout=2500")
    else:
        if os.getenv("RENDER") and not os.getenv("DB_PATH"):
            raise RuntimeError("Set DATABASE_URL on Render")
        db = sqlite3.connect(os.getenv("DB_PATH", "bots.db"), isolation_level=None)
        db.execute("PRAGMA journal_mode=WAL")
    return db

def q(sql, params=()):
    if db is None or (dsn and db.closed):
        connect()
    return db.execute(sql.replace("?", "%s") if dsn else sql, params)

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
    connect()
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
    print("Storage ready:", "PostgreSQL" if dsn else "SQLite", flush=True)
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
