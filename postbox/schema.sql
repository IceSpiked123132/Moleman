-- Mortimer's post box. Safe to run again: every statement is IF NOT EXISTS.
CREATE TABLE IF NOT EXISTS letters (
  code     TEXT PRIMARY KEY,         -- random 6 characters, also kept in the visitor's own browser
  user     TEXT NOT NULL,            -- made-up username, 3 to 16 characters
  text     TEXT NOT NULL,            -- cleaned letter, 200 characters at most
  status   TEXT NOT NULL,            -- new -> ok | hold -> read ; rejected letters are deleted
  tag      TEXT,                     -- kind | curious | silly | question | other (from the postmaster)
  ts       TEXT NOT NULL,            -- ISO time it arrived
  created  INTEGER NOT NULL,         -- the same, in seconds
  read_at  INTEGER                   -- seconds, set when Mortimer has read it
);
CREATE INDEX IF NOT EXISTS letters_status ON letters (status, created);
-- One row per sender (salted hash of the IP address) per day. Deleted after a day.
CREATE TABLE IF NOT EXISTS senders (day TEXT NOT NULL, h TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (day, h));
-- Proof-of-work challenges already used, so each can be used once.
CREATE TABLE IF NOT EXISTS pow_used (challenge TEXT PRIMARY KEY, at INTEGER NOT NULL);
-- Letters accepted per day, and small switches (closed_until).
CREATE TABLE IF NOT EXISTS daily (day TEXT PRIMARY KEY, n INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT NOT NULL);
-- The verdicts of the last letters graded, for the automatic close on an attack.
CREATE TABLE IF NOT EXISTS verdicts (id INTEGER PRIMARY KEY AUTOINCREMENT, verdict TEXT NOT NULL);
-- Pictures that came with a letter: a gift sticker id and/or a 16x16 drawing (256 palette characters). Deleted with the letter.
CREATE TABLE IF NOT EXISTS extras (code TEXT PRIMARY KEY, gift TEXT, art TEXT);
-- Private letters from the Benefactor (written on the compose page, never shown on the site). Deleted once delivered.
CREATE TABLE IF NOT EXISTS private (code TEXT PRIMARY KEY, text TEXT NOT NULL, gift TEXT, created INTEGER NOT NULL);
-- The visit counter: tallies only (page loads per day, page, referrer host, tagged link, country, device class).
-- No IP address, no user agent, no identifier. Kept 90 days.
CREATE TABLE IF NOT EXISTS visits (day TEXT NOT NULL, path TEXT NOT NULL, ref TEXT NOT NULL, src TEXT NOT NULL, country TEXT NOT NULL, device TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (day, path, ref, src, country, device));
-- Unique visitors and how far they get, still with no identifier kept: a one-way hash of IP + browser with a salt
-- that is different every day, held only until that day is over (uniq_h), then gone. What stays is a number per day.
CREATE TABLE IF NOT EXISTS uniq_h (day TEXT NOT NULL, h TEXT NOT NULL, PRIMARY KEY (day, h));
CREATE TABLE IF NOT EXISTS ev_h (day TEXT NOT NULL, h TEXT NOT NULL, step TEXT NOT NULL, PRIMARY KEY (day, h, step));
CREATE TABLE IF NOT EXISTS uniques (day TEXT PRIMARY KEY, n INTEGER NOT NULL);
-- Steps reached (talk, letter, workshop, support, write: people per day) and visit lengths (d10 d60 d300 dlong: visits per day). Kept 90 days.
CREATE TABLE IF NOT EXISTS events (day TEXT NOT NULL, step TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (day, step));
