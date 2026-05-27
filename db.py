"""SQLite schema, connection helper, and seed accounts."""

import sqlite3

from werkzeug.security import generate_password_hash


DB_PATH = "data.db"


def get_conn():

    conn = sqlite3.connect(DB_PATH)

    conn.row_factory = sqlite3.Row

    return conn


def init_db():

    conn = get_conn()

    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'customer'
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            started_at TEXT DEFAULT (datetime('now')),
            status TEXT NOT NULL DEFAULT 'active'
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            sender TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS escalations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            assigned_agent_id INTEGER,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS kb_candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER,
            summary TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS config (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)

    c.execute("INSERT OR IGNORE INTO config (key, value) VALUES ('system_prompt', 'You are a customer service assistant for BrightCart, an online store. Answer customer questions clearly and politely, and always speak on behalf of the store using \"we\" and \"our\".')")

    c.execute("INSERT OR IGNORE INTO config (key, value) VALUES ('model', 'llama3.2:3b')")

    conn.commit()

    conn.close()


def seed_users():

    conn = get_conn()

    c = conn.cursor()

    c.execute("INSERT OR IGNORE INTO users (username, password_hash, role) VALUES (?, ?, ?)",

              ("admin", generate_password_hash("admin"), "admin"))

    c.execute("INSERT OR IGNORE INTO users (username, password_hash, role) VALUES (?, ?, ?)",

              ("agent", generate_password_hash("agent"), "agent"))

    conn.commit()

    conn.close()
