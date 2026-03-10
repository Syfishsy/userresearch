from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Iterable

from .models import ListingSnapshot

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS raw_listing_samples (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sample_batch_id TEXT,
    listing_id TEXT NOT NULL,
    game_name TEXT NOT NULL,
    title TEXT NOT NULL,
    seller_id TEXT,
    seller_name TEXT,
    price REAL NOT NULL,
    view_count INTEGER,
    favorite_count INTEGER,
    published_at TEXT,
    collected_at TEXT NOT NULL,
    url TEXT,
    status TEXT NOT NULL,
    publish_label TEXT,
    publish_time_raw TEXT,
    system_type TEXT,
    login_type TEXT,
    hero_count INTEGER,
    raw_text TEXT,
    page_no INTEGER,
    position_in_page INTEGER
);

CREATE INDEX IF NOT EXISTS idx_raw_listing_samples_listing_id
ON raw_listing_samples (listing_id);

CREATE INDEX IF NOT EXISTS idx_raw_listing_samples_collected_at
ON raw_listing_samples (collected_at);
"""


def save_snapshots_jsonl(path: str | Path, snapshots: Iterable[ListingSnapshot]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as fh:
        for snapshot in snapshots:
            fh.write(json.dumps(snapshot.model_dump(mode="json"), ensure_ascii=False) + "\n")


def init_sqlite(path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(target) as conn:
        conn.executescript(SCHEMA_SQL)


def save_snapshots_sqlite(path: str | Path, snapshots: Iterable[ListingSnapshot]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    rows = [snapshot.model_dump(mode="json") for snapshot in snapshots]
    if not rows:
        return

    with sqlite3.connect(target) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.executemany(
            """
            INSERT INTO raw_listing_samples (
                sample_batch_id, listing_id, game_name, title, seller_id, seller_name,
                price, view_count, favorite_count, published_at, collected_at, url, status,
                publish_label, publish_time_raw, system_type, login_type, hero_count,
                raw_text, page_no, position_in_page
            ) VALUES (
                :sample_batch_id, :listing_id, :game_name, :title, :seller_id, :seller_name,
                :price, :view_count, :favorite_count, :published_at, :collected_at, :url, :status,
                :publish_label, :publish_time_raw, :system_type, :login_type, :hero_count,
                :raw_text, :page_no, :position_in_page
            )
            """,
            rows,
        )
