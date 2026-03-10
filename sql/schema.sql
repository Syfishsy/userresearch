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
