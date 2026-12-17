import json, sqlite3
from datetime import datetime
from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS ideas(
  id INTEGER PRIMARY KEY, topic TEXT NOT NULL, topic_key TEXT UNIQUE NOT NULL,
  pillar TEXT NOT NULL, source TEXT, created_at TEXT, used INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS posts(
  id INTEGER PRIMARY KEY, slot TEXT UNIQUE NOT NULL, pillar TEXT NOT NULL, topic TEXT NOT NULL,
  kind TEXT, spec TEXT, caption TEXT, media TEXT, content_hash TEXT UNIQUE,
  status TEXT NOT NULL DEFAULT 'planned', hold_reason TEXT, attempts INTEGER DEFAULT 0,
  media_id TEXT, permalink TEXT, published_at TEXT, error TEXT);
CREATE TABLE IF NOT EXISTS comments(
  comment_id TEXT PRIMARY KEY, username TEXT, text TEXT, category TEXT,
  status TEXT NOT NULL, reply TEXT, seen_at TEXT);
CREATE TABLE IF NOT EXISTS account_metrics(
  day TEXT, metric TEXT, value REAL, PRIMARY KEY(day, metric));
CREATE TABLE IF NOT EXISTS media_metrics(
  media_id TEXT, day TEXT, data TEXT, PRIMARY KEY(media_id, day));
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS logs(
  id INTEGER PRIMARY KEY, ts TEXT, job TEXT, level TEXT, message TEXT, data TEXT);
"""
DEFAULTS = {"automation_enabled": "false", "comments_enabled": "false", "post_time": "19:00"}

def connect():
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(config.DB_PATH, timeout=15)
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    for k, v in DEFAULTS.items():
        c.execute("INSERT OR IGNORE INTO settings VALUES(?,?)", (k, v))
    c.commit()
    return c

def now():
    return datetime.now(config.TZ)

def get(c, key):
    return c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()[0]

def put(c, key, value):
    c.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (key, str(value))); c.commit()

def log(c, job, level, message, **data):
    c.execute("INSERT INTO logs(ts,job,level,message,data) VALUES(?,?,?,?,?)",
              (now().isoformat(timespec="seconds"), job, level, message, json.dumps(data, default=str)))
    c.commit()
    print(f"[{level}] {job}: {message}")
