import sqlite3

from src.load import export_for_powerbi, load
from src.transform import transform


def build(sample_postings):
    postings, extracted_at = sample_postings
    return transform(postings, extracted_at)


def test_load_creates_star_schema(tmp_path, sample_postings):
    db = tmp_path / "test.db"
    jobs, job_skills, quality = build(sample_postings)
    stats = load(jobs, job_skills, quality, db)

    assert stats["new_postings"] == 4
    conn = sqlite3.connect(db)
    assert conn.execute("SELECT COUNT(*) FROM fact_job_posting").fetchone()[0] == 4
    assert conn.execute("SELECT COUNT(*) FROM bridge_job_skill").fetchone()[0] == len(job_skills)
    # every fact row points at a real company and location (no broken links)
    orphans = conn.execute("""
        SELECT COUNT(*) FROM fact_job_posting f
        LEFT JOIN dim_company c ON c.company_id = f.company_id
        LEFT JOIN dim_location l ON l.location_id = f.location_id
        WHERE c.company_id IS NULL OR l.location_id IS NULL""").fetchone()[0]
    assert orphans == 0
    # the date table has no gaps between first and last posting
    first, last, days = conn.execute("SELECT MIN(date_key), MAX(date_key), COUNT(*) FROM dim_date").fetchone()
    assert (first, last, days) == ("2026-11-20", "2026-11-30", 11)
    # views work
    assert conn.execute("SELECT COUNT(*) FROM vw_skill_demand").fetchone()[0] > 0
    conn.close()


def test_rerun_does_not_duplicate(tmp_path, sample_postings):
    db = tmp_path / "test.db"
    jobs, job_skills, quality = build(sample_postings)
    load(jobs, job_skills, quality, db)
    stats = load(jobs, job_skills, quality, db)

    assert stats["new_postings"] == 0
    assert stats["total_postings"] == 4
    conn = sqlite3.connect(db)
    assert conn.execute("SELECT COUNT(*) FROM pipeline_run_log").fetchone()[0] == 2
    assert conn.execute("SELECT COUNT(*) FROM bridge_job_skill").fetchone()[0] == len(job_skills)
    conn.close()


def test_export_writes_csvs(tmp_path, sample_postings):
    db = tmp_path / "test.db"
    jobs, job_skills, quality = build(sample_postings)
    load(jobs, job_skills, quality, db)
    export_for_powerbi(db, tmp_path / "powerbi")
    assert (tmp_path / "powerbi" / "fact_job_posting.csv").exists()
    assert (tmp_path / "powerbi" / "dim_date.csv").exists()
