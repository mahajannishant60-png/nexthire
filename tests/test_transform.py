from src.config import load_json
from src.transform import (
    clean_text, compile_skills, extract_skills, first_matching_rule,
    normalise_city, salary_midpoint, transform,
)

RULES = load_json("cleaning_rules.json")
SKILLS = compile_skills(load_json("skills.json"))
BOUNDS = RULES["salary_bounds_inr_per_year"]


def skill_names(text):
    return {name for name, _ in extract_skills(text, SKILLS)}


# ---------- helpers

def test_clean_text_removes_html_and_extra_spaces():
    assert clean_text("We need <strong>SQL</strong>   now") == "We need SQL now"
    assert clean_text(None) == ""


def test_city_aliases_merge_spelling_variants():
    assert normalise_city("Bengaluru", RULES["city_aliases"]) == "Bangalore"
    assert normalise_city("gurugram", RULES["city_aliases"]) == "Gurgaon"
    assert normalise_city("pune", RULES["city_aliases"]) == "Pune"
    assert normalise_city(None, RULES["city_aliases"]) == "Unknown"


def test_salary_midpoint():
    assert salary_midpoint(1_000_000, 2_000_000, BOUNDS) == (1_500_000, "OK")
    assert salary_midpoint(900_000, None, BOUNDS) == (900_000, "OK")
    assert salary_midpoint(None, None, BOUNDS) == (None, "Not provided")
    assert salary_midpoint(50, 60, BOUNDS) == (None, "Out of range (removed)")


def test_skills_match_whole_words_only():
    assert "Excel" in skill_names("Advanced Excel required")
    assert "Excel" not in skill_names("Excellent communication")
    assert "Power BI" in skill_names("PowerBI dashboards")
    assert "SQL" in skill_names("Strong SQL.")


def test_r_skill_is_case_sensitive():
    assert "R" in skill_names("Python or R")
    assert "R" not in skill_names("a rest api for r&d")


def test_role_rules_first_match_wins_and_whole_words():
    rules = RULES["role_rules"]
    assert first_matching_rule("Business Analyst - Data", rules, "family", "Other") == "Business Analyst"
    assert first_matching_rule("MIS Executive", rules, "family", "Other") == "Reporting / MIS Analyst"
    assert first_matching_rule("Commission Analyst", rules, "family", "Other") == "Other"


# ---------- full transform on the made-up fixture

def test_transform_cleans_fixture(sample_postings):
    postings, extracted_at = sample_postings
    jobs, job_skills, quality = transform(postings, extracted_at, RULES, load_json("skills.json"))

    assert quality["rows_received"] == 7
    assert quality["dropped_missing_id"] == 1
    assert quality["dropped_duplicate_id"] == 1      # job 1001 found by two search terms
    assert quality["dropped_near_duplicate"] == 1    # 1003/1004 same title+company+city
    assert len(jobs) == 4
    assert jobs["job_id"].is_unique

    by_id = jobs.set_index("job_id")
    assert "1004" in by_id.index                     # newest re-post kept
    assert by_id.loc["1001", "city"] == "Bangalore"
    assert by_id.loc["1001", "seniority"] == "Senior"
    assert by_id.loc["1001", "work_mode"] == "Hybrid"
    assert by_id.loc["1002", "salary_status"] == "Estimated by Adzuna"
    assert by_id.loc["1004", "salary_status"] == "Not provided"
    assert by_id.loc["1005", "salary_status"] == "Out of range (removed)"
    assert by_id.loc["1005", "city"] == "Unknown"    # only the state was given

    skills_1001 = set(job_skills.loc[job_skills["job_id"] == "1001", "skill"])
    assert {"SQL", "Python", "Power BI", "Communication"} <= skills_1001
    assert "Excel" not in skills_1001                # "Excellent" must not count


def test_transform_handles_empty_input():
    jobs, job_skills, quality = transform([], "2026-12-01T00:00:00+00:00", RULES, load_json("skills.json"))
    assert jobs.empty and job_skills.empty
    assert quality["rows_clean"] == 0
