PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('reader','editor'))
);
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS posters (
    id INTEGER PRIMARY KEY,
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    title TEXT NOT NULL UNIQUE CHECK(length(trim(title)) BETWEEN 1 AND 70),
    price_rub INTEGER NOT NULL CHECK (price_rub BETWEEN 1 AND 1000000),
    artwork TEXT NOT NULL CHECK (artwork IN ('tide','arc','field'))
);
-- Отзыв принадлежит одному автору и одной работе. При удалении постера его обсуждение тоже удаляется.
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY,
    poster_id INTEGER NOT NULL REFERENCES posters(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    body TEXT NOT NULL CHECK(length(trim(body)) BETWEEN 1 AND 500),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS reviews_poster ON reviews(poster_id);
