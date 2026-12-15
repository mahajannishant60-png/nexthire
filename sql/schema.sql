-- STAR SCHEMA for the job market warehouse
--
--                 dim_date
--                    |
--  dim_company -- fact_job_posting -- dim_location
--                    |
--             bridge_job_skill -- dim_skill
--
-- fact table  = the events we count (one row per job posting)
-- dim tables  = descriptions we filter/group by (who, where, when, what skill)
-- bridge      = one job needs MANY skills, one skill appears in MANY jobs (many-to-many)

CREATE TABLE IF NOT EXISTS dim_company (
    company_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    company_name  TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS dim_location (
    location_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    city          TEXT NOT NULL,
    state         TEXT NOT NULL DEFAULT 'Unknown',
    UNIQUE (city, state)
);

CREATE TABLE IF NOT EXISTS dim_skill (
    skill_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    skill_name      TEXT NOT NULL UNIQUE,
    skill_category  TEXT
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_key      TEXT PRIMARY KEY,      -- 'YYYY-MM-DD'
    year          INTEGER,
    quarter       INTEGER,
    month         INTEGER,
    month_name    TEXT,
    week_of_year  INTEGER,
    day_name      TEXT
);

CREATE TABLE IF NOT EXISTS fact_job_posting (
    job_id         TEXT PRIMARY KEY,
    title          TEXT,
    role_family    TEXT,
    seniority      TEXT,
    work_mode      TEXT,
    company_id     INTEGER REFERENCES dim_company (company_id),
    location_id    INTEGER REFERENCES dim_location (location_id),
    posted_date    TEXT REFERENCES dim_date (date_key),
    contract_type  TEXT,
    contract_time  TEXT,
    salary_min     REAL,
    salary_max     REAL,
    salary_mid     REAL,
    salary_status  TEXT,   -- Advertised / Estimated by Adzuna / Not provided / Out of range (removed)
    search_term    TEXT,
    redirect_url   TEXT,
    description    TEXT,
    first_seen_at  TEXT,   -- first pipeline run that saw this posting
    last_seen_at   TEXT    -- latest pipeline run that saw it (history builds up over runs)
);

CREATE TABLE IF NOT EXISTS bridge_job_skill (
    job_id    TEXT    REFERENCES fact_job_posting (job_id),
    skill_id  INTEGER REFERENCES dim_skill (skill_id),
    PRIMARY KEY (job_id, skill_id)
);

CREATE TABLE IF NOT EXISTS pipeline_run_log (
    run_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    run_at         TEXT,
    rows_received  INTEGER,
    rows_loaded    INTEGER,
    new_postings   INTEGER,
    quality_json   TEXT
);
