CREATE TABLE campaigns (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE,
 starts_on TEXT NOT NULL DEFAULT '', ends_on TEXT NOT NULL DEFAULT '',
 notes TEXT NOT NULL DEFAULT '', active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1))
);
CREATE TABLE ads (
 id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE COLLATE NOCASE,
 name TEXT NOT NULL, campaign_id INTEGER REFERENCES campaigns(id),
 category TEXT NOT NULL CHECK(category IN ('Billboard','Instagram','Facebook','Broşür','Afiş','Kartvizit','Diğer')),
 location TEXT NOT NULL DEFAULT '', street TEXT NOT NULL DEFAULT '', neighborhood TEXT NOT NULL DEFAULT '',
 map_url TEXT NOT NULL DEFAULT '', image TEXT NOT NULL DEFAULT '',
 phone TEXT NOT NULL, message TEXT NOT NULL, append_code INTEGER NOT NULL DEFAULT 1,
 target_url TEXT NOT NULL DEFAULT '', fallback_url TEXT NOT NULL DEFAULT '',
 starts_on TEXT NOT NULL DEFAULT '', ends_on TEXT NOT NULL DEFAULT '',
 cost_cents INTEGER NOT NULL DEFAULT 0 CHECK(cost_cents >= 0),
 active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
 archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0,1)), notes TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TRIGGER permanent_ad_code BEFORE UPDATE OF code ON ads
 WHEN NEW.code != OLD.code BEGIN SELECT RAISE(ABORT, 'Ad codes are permanent'); END;
CREATE TRIGGER preserve_ad_codes BEFORE DELETE ON ads
 BEGIN SELECT RAISE(ABORT, 'Archive ads instead of deleting'); END;
CREATE INDEX ads_filters ON ads(campaign_id, category, location);
CREATE TABLE openings (
 ad_id INTEGER NOT NULL REFERENCES ads(id), hour TEXT NOT NULL,
 count INTEGER NOT NULL CHECK(count > 0), PRIMARY KEY(ad_id, hour)
);
CREATE INDEX openings_hour ON openings(hour, ad_id);
CREATE TABLE conversions (
 ad_id INTEGER NOT NULL REFERENCES ads(id), day TEXT NOT NULL,
 messages INTEGER NOT NULL DEFAULT 0 CHECK(messages >= 0),
 calls INTEGER NOT NULL DEFAULT 0 CHECK(calls >= 0),
 meetings INTEGER NOT NULL DEFAULT 0 CHECK(meetings >= 0),
 registrations INTEGER NOT NULL DEFAULT 0 CHECK(registrations >= 0),
 PRIMARY KEY(ad_id, day)
);
CREATE INDEX conversions_day ON conversions(day, ad_id);
-- Short-lived pseudonymous anti-abuse keys only; never store IP or user-agent.
CREATE TABLE request_guards (
 bucket TEXT NOT NULL, token TEXT NOT NULL, expires INTEGER NOT NULL,
 hits INTEGER NOT NULL DEFAULT 1, PRIMARY KEY(bucket, token)
);
CREATE INDEX guards_expiry ON request_guards(expires);
CREATE TABLE users (
 id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE,
 password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','viewer')),
 auth_version INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
