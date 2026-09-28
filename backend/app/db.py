"""SQLite 存储。第一版只用标准库 sqlite3，后续可换 SQLAlchemy。"""
import sqlite3
from contextlib import contextmanager

from app.config import DATA_DIR, SQLITE_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS sold_listings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    source      TEXT NOT NULL,          -- bring_a_trailer / cars_and_bids
    url         TEXT UNIQUE,
    title       TEXT,
    make        TEXT NOT NULL,
    model       TEXT NOT NULL,
    chassis     TEXT,
    year        INTEGER,
    mileage     INTEGER,
    sold_price  INTEGER,
    sold_date   TEXT,
    description TEXT,
    scraped_at  TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_sold_model_year ON sold_listings (chassis, model, year);
"""


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with get_conn() as conn:
        conn.executescript(SCHEMA)


@contextmanager
def get_conn():
    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


# TODO: upsert_sold_listing(listing) —— 供 scraper 写入
# TODO: query_sold_listings(chassis, model, year_range, mileage_range) —— 供 pricing 读取
