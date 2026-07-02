# database.py
import sqlite3
from datetime import datetime
import os

DB_PATH = "pdf_locker.db"
LOG_FILE = "logs.txt"

def init_db():
    """Create tables if they don't exist."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            passphrase_hash TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            action TEXT,
            file_name TEXT,
            success INTEGER,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def save_user(username, passphrase_hash):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute("INSERT INTO users (username, passphrase_hash) VALUES (?, ?)",
                  (username, passphrase_hash))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_user(username):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT passphrase_hash FROM users WHERE username = ?", (username,))
    row = c.fetchone()
    conn.close()
    if row:
        return row[0]
    return None

def log_action(username, action, file_name, success):
    """Log to both SQLite and a plain text file."""
    # 1. SQLite (optional – keep for future use)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO logs (username, action, file_name, success) VALUES (?, ?, ?, ?)",
              (username, action, file_name, 1 if success else 0))
    conn.commit()
    conn.close()

    # 2. Append to text file inside the same folder
    status = "SUCCESS" if success else "FAILURE"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_line = f"[{timestamp}] {username} | {action} | {file_name} | {status}\n"
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(log_line)

# (Remove get_recent_logs – we don't need it anymore)