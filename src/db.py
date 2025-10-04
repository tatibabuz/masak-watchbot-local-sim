from sqlalchemy import create_engine, text
import os
from dotenv import  load_dotenv
load_dotenv()

ENGINE = create_engine(os.getenv("DATABASE_URL", "sqlite:///masak_watch.db"), pool_pre_ping=True)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS source_documents(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  url TEXT, 
  fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  sha256 TEXT, 
  filetype TEXT, 
  local_name TEXT
);

CREATE TABLE IF NOT EXISTS raw_entities(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  source_id INTEGER,
  full_name TEXT, 
  tckn TEXT, 
  vkn TEXT, 
  passport_no TEXT,
  birth_date TEXT, 
  nationality TEXT, 
  payload_json TEXT
);

CREATE TABLE IF NOT EXISTS watchlist_items(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  raw_entity_id INTEGER,
  status TEXT, 
  first_seen TIMESTAMP, 
  last_seen TIMESTAMP,
  fingerprint TEXT
);

CREATE TABLE IF NOT EXISTS matches(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  customer_id TEXT, 
  item_id INTEGER,
  method TEXT, 
  score INTEGER, 
  matched_fields_json TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS your_customers(
  customer_id TEXT PRIMARY KEY,
  full_name   TEXT,
  tckn        TEXT,
  passport_no TEXT,
  birth_date  TEXT
);

-- Tekilleştirme: fingerprint benzersiz
CREATE UNIQUE INDEX IF NOT EXISTS ux_watchlist_fingerprint
ON watchlist_items(fingerprint);
"""


def ensure_schema():
    with ENGINE.begin() as con:
        for stmt in SCHEMA_SQL.strip().split(";"):
            s = stmt.strip()
            if s:
                con.execute(text(s))
