"""STEP 3 - LOAD
Write the clean tables into a SQLite star schema, then export CSVs for Power BI.

Running the pipeline again does NOT create duplicates: postings already in the
database are updated ("upsert"), new ones are added. So history builds up run after run.
"""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from src.config import DB_PATH, EXPORT_DIR, SQL_DIR

EXPORT_TABLES = [
    "fact_job_posting", "dim_company", "dim_location", "dim_skill",
    "dim_date", "bridge_job_skill", "pipeline_run_log",
]


def connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")  # SQLite only checks foreign keys when asked
    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
    conn.executescript((SQL_DIR / "views.sql").read_text(encoding="utf-8"))


def to_rows(df: pd.DataFrame, columns: list[str]) -> list[tuple]:
    """pandas uses NaN for missing values; SQLite needs None (NULL)."""
    clean = df[columns].astype(object).where(df[columns].notna(), None)
    return list(clean.itertuples(index=False, name=None))


def fill_dim_date(conn: sqlite3.Connection) -> None:
    """Make a continuous calendar from the first to the last posting date.
    Power BI time intelligence (week-over-week etc.) needs a date table with no gaps."""
    first, last = conn.execute(
        "SELECT MIN(posted_date), MAX(posted_date) FROM fact_job_posting").fetchone()
    if not first:
        return
    dates = pd.date_range(first, last, freq="D")
    rows = [(d.strftime("%Y-%m-%d"), d.year, d.quarter, d.month, d.strftime("%B"),
             int(d.isocalendar().week), d.strftime("%A")) for d in dates]
    conn.executemany("INSERT OR IGNORE INTO dim_date VALUES (?, ?, ?, ?, ?, ?, ?)", rows)


def load(jobs: pd.DataFrame, job_skills: pd.DataFrame, quality: dict, db_path: Path = DB_PATH) -> dict:
    run_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    conn = connect(db_path)
    try:
        create_schema(conn)
        with conn:  # one transaction: either everything is saved or nothing is
            before = conn.execute("SELECT COUNT(*) FROM fact_job_posting").fetchone()[0]

            # --- dimensions first (the fact table points at them)
            conn.executemany("INSERT OR IGNORE INTO dim_company (company_name) VALUES (?)",
                             [(c,) for c in jobs["company"].unique()])
            conn.executemany("INSERT OR IGNORE INTO dim_location (city, state) VALUES (?, ?)",
                             to_rows(jobs.drop_duplicates(["city", "state"]), ["city", "state"]))
            conn.executemany("INSERT OR IGNORE INTO dim_skill (skill_name, skill_category) VALUES (?, ?)",
                             to_rows(job_skills.drop_duplicates("skill"), ["skill", "skill_category"]))

            # posting dates must exist in dim_date before the fact rows reference them
            batch_dates = jobs["posted_date"].dropna()
            if not batch_dates.empty:
                for d in pd.to_datetime(batch_dates.unique()):
                    conn.execute(
                        "INSERT OR IGNORE INTO dim_date VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (d.strftime("%Y-%m-%d"), d.year, d.quarter, d.month, d.strftime("%B"),
                         int(d.isocalendar().week), d.strftime("%A")))

            # --- look up the surrogate keys (IDs) the database gave each dimension row
            company_ids = dict(conn.execute("SELECT company_name, company_id FROM dim_company"))
            location_ids = {(city, state): lid for lid, city, state in
                            conn.execute("SELECT location_id, city, state FROM dim_location")}
            skill_ids = dict(conn.execute("SELECT skill_name, skill_id FROM dim_skill"))

            facts = jobs.copy()
            facts["company_id"] = facts["company"].map(company_ids)
            facts["location_id"] = [location_ids[(c, s)] for c, s in zip(facts["city"], facts["state"])]
            facts["first_seen_at"] = run_at
            facts["last_seen_at"] = run_at

            fact_cols = ["job_id", "title", "role_family", "seniority", "work_mode", "company_id",
                         "location_id", "posted_date", "contract_type", "contract_time", "salary_min",
                         "salary_max", "salary_mid", "salary_status", "search_term", "redirect_url",
                         "description", "first_seen_at", "last_seen_at"]
            placeholders = ", ".join("?" for _ in fact_cols)
            # UPSERT: insert new postings; for existing ones, refresh details but keep first_seen_at
            conn.executemany(
                f"""INSERT INTO fact_job_posting ({", ".join(fact_cols)}) VALUES ({placeholders})
                    ON CONFLICT(job_id) DO UPDATE SET
                        title = excluded.title, salary_min = excluded.salary_min,
                        salary_max = excluded.salary_max, salary_mid = excluded.salary_mid,
                        salary_status = excluded.salary_status, description = excluded.description,
                        last_seen_at = excluded.last_seen_at""",
                to_rows(facts, fact_cols))

            # --- bridge: replace the skill list for the postings in this batch
            conn.executemany("DELETE FROM bridge_job_skill WHERE job_id = ?",
                             [(j,) for j in jobs["job_id"]])
            conn.executemany("INSERT OR IGNORE INTO bridge_job_skill (job_id, skill_id) VALUES (?, ?)",
                             [(j, skill_ids[s]) for j, s in zip(job_skills["job_id"], job_skills["skill"])])

            fill_dim_date(conn)

            after = conn.execute("SELECT COUNT(*) FROM fact_job_posting").fetchone()[0]
            stats = {"rows_loaded": len(jobs), "new_postings": after - before, "total_postings": after}
            conn.execute(
                "INSERT INTO pipeline_run_log (run_at, rows_received, rows_loaded, new_postings, quality_json) "
                "VALUES (?, ?, ?, ?, ?)",
                (run_at, quality.get("rows_received", 0), len(jobs), stats["new_postings"], json.dumps(quality)))
    finally:
        conn.close()
    print(f"Loaded {stats['rows_loaded']} postings ({stats['new_postings']} new). "
          f"Warehouse now holds {stats['total_postings']}.")
    return stats


def export_for_powerbi(db_path: Path = DB_PATH, export_dir: Path = EXPORT_DIR) -> None:
    """Write each table to CSV. Power BI imports CSVs without any extra driver."""
    export_dir.mkdir(parents=True, exist_ok=True)
    conn = connect(db_path)
    try:
        for table in EXPORT_TABLES:
            pd.read_sql(f"SELECT * FROM {table}", conn).to_csv(
                export_dir / f"{table}.csv", index=False, encoding="utf-8-sig")
    finally:
        conn.close()
    print(f"Exported {len(EXPORT_TABLES)} tables to {export_dir} for Power BI")
