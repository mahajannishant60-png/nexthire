"""STEP 2 - TRANSFORM
Turn raw API JSON into clean tables, and record every cleaning decision in a quality log.

Output:
  jobs        - one row per unique job posting (cleaned)
  job_skills  - one row per (job, skill) pair found in the posting text
  quality     - counts of what was dropped / flagged, for the data-quality log
"""
import re

import pandas as pd

from src.config import load_json

# ---------------------------------------------------------------- small helpers


def clean_text(text) -> str:
    """Remove HTML tags and extra spaces. Adzuna descriptions sometimes contain <strong> etc."""
    if not isinstance(text, str):
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def whole_word_regex(pattern: str, case_sensitive: bool = False) -> re.Pattern:
    """Match a pattern only as a whole word: 'excel' matches 'Excel,' but not 'excellent'."""
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(rf"(?<![A-Za-z0-9])(?:{pattern})(?![A-Za-z0-9])", flags)


def first_matching_rule(text: str, rules: list[dict], label_key: str, default: str) -> str:
    """Go through rules top to bottom; return the label of the first rule whose keyword appears."""
    for rule in rules:
        for keyword in rule["keywords"]:
            if whole_word_regex(re.escape(keyword)).search(text or ""):
                return rule[label_key]
    return default


def normalise_city(raw, aliases: dict) -> str:
    """'Bengaluru' and 'Bangalore' are the same city - map spelling variants to one name."""
    if not isinstance(raw, str) or not raw.strip():
        return "Unknown"
    key = raw.strip().lower()
    return aliases.get(key, raw.strip().title())


def salary_midpoint(salary_min, salary_max, bounds: dict):
    """Return the middle of the salary range, or None if missing or unrealistic.

    Returns (value, status) where status explains why a value might be missing.
    """
    values = [v for v in (salary_min, salary_max) if pd.notna(v)]
    if not values:
        return None, "Not provided"
    mid = sum(values) / len(values)
    if not bounds["min"] <= mid <= bounds["max"]:
        return None, "Out of range (removed)"
    return round(mid, 2), "OK"


def compile_skills(skills_cfg: dict) -> list[tuple[str, str, list[re.Pattern]]]:
    """Pre-compile every skill's patterns once (faster than compiling per posting)."""
    compiled = []
    for name, spec in skills_cfg["skills"].items():
        case_sensitive = spec.get("case_sensitive", False)
        patterns = [whole_word_regex(p, case_sensitive) for p in spec["patterns"]]
        compiled.append((name, spec["category"], patterns))
    return compiled


def extract_skills(text: str, compiled_skills) -> list[tuple[str, str]]:
    """Return [(skill, category), ...] for every skill mentioned in the text."""
    found = []
    for name, category, patterns in compiled_skills:
        if any(p.search(text) for p in patterns):
            found.append((name, category))
    return found


# ---------------------------------------------------------------- main steps


def flatten(postings: list[dict], extracted_at: str) -> pd.DataFrame:
    """The API returns nested JSON (company -> display_name). Flatten it into one row per posting."""
    rows = []
    for p in postings:
        location = p.get("location") or {}
        area = location.get("area") or []  # e.g. ["India", "Karnataka", "Bangalore"]
        rows.append({
            "job_id": str(p["id"]) if p.get("id") is not None else None,
            "title": clean_text(p.get("title")),
            "description": clean_text(p.get("description")),
            "company": clean_text((p.get("company") or {}).get("display_name")) or "Not disclosed",
            "state": area[1] if len(area) > 1 else "Unknown",
            "city_raw": area[2] if len(area) > 2 else None,
            "category": (p.get("category") or {}).get("label"),
            "contract_type": p.get("contract_type") or "Not stated",
            "contract_time": p.get("contract_time") or "Not stated",
            "salary_min": p.get("salary_min"),
            "salary_max": p.get("salary_max"),
            "salary_is_predicted": str(p.get("salary_is_predicted", "0")) == "1",
            "created": p.get("created"),
            "redirect_url": p.get("redirect_url"),
            "search_term": p.get("_search_term"),
            "extracted_at": extracted_at,
        })
    return pd.DataFrame(rows)


def transform(postings: list[dict], extracted_at: str, rules: dict = None, skills_cfg: dict = None):
    rules = rules or load_json("cleaning_rules.json")
    skills_cfg = skills_cfg or load_json("skills.json")
    quality = {"rows_received": len(postings)}

    df = flatten(postings, extracted_at)
    if df.empty:
        quality["rows_clean"] = 0
        return df, pd.DataFrame(columns=["job_id", "skill", "skill_category"]), quality

    # 1. Drop rows without an ID (cannot be tracked or de-duplicated)
    before = len(df)
    df = df[df["job_id"].notna()]
    quality["dropped_missing_id"] = before - len(df)

    # 2. Exact duplicates: the same job can appear under two search terms
    #    ("data analyst" and "business analyst"). Keep one copy.
    before = len(df)
    df = df.drop_duplicates(subset="job_id", keep="first")
    quality["dropped_duplicate_id"] = before - len(df)

    # 3. Standardise fields using the rules in config/cleaning_rules.json
    df["city"] = df["city_raw"].apply(lambda c: normalise_city(c, rules["city_aliases"]))
    df["role_family"] = df["title"].apply(
        lambda t: first_matching_rule(t, rules["role_rules"], "family", rules["role_default"]))
    df["seniority"] = df["title"].apply(
        lambda t: first_matching_rule(t, rules["seniority_rules"], "level", rules["seniority_default"]))
    df["work_mode"] = (df["title"] + " " + df["description"]).apply(
        lambda t: first_matching_rule(t, rules["work_mode_rules"], "mode", rules["work_mode_default"]))
    df["posted_date"] = pd.to_datetime(df["created"], utc=True, errors="coerce").dt.strftime("%Y-%m-%d")

    # 4. Near-duplicates: same title + company + city re-posted with a new ID. Keep the newest.
    before = len(df)
    df["_key"] = df["title"].str.lower() + "|" + df["company"].str.lower() + "|" + df["city"].str.lower()
    df = df.sort_values("created", ascending=False).drop_duplicates(subset="_key", keep="first")
    df = df.drop(columns="_key")
    quality["dropped_near_duplicate"] = before - len(df)

    # 5. Salary: midpoint of the range, plus a status saying how trustworthy it is.
    #    Adzuna sometimes ESTIMATES a salary when the employer did not give one
    #    (salary_is_predicted). We keep those, but label them, so the dashboard can
    #    show advertised salaries only.
    bounds = rules["salary_bounds_inr_per_year"]
    results = df.apply(lambda r: salary_midpoint(r["salary_min"], r["salary_max"], bounds), axis=1)
    df["salary_mid"] = [value for value, _ in results]
    status = [s for _, s in results]
    df["salary_status"] = [
        "Estimated by Adzuna" if s == "OK" and predicted else ("Advertised" if s == "OK" else s)
        for s, predicted in zip(status, df["salary_is_predicted"])
    ]
    for label, count in df["salary_status"].value_counts().items():
        quality[f"salary_{label.lower().replace(' ', '_').replace('(', '').replace(')', '')}"] = int(count)

    # 6. Skill extraction from title + description
    compiled = compile_skills(skills_cfg)
    skill_rows = []
    for job_id, title, description in zip(df["job_id"], df["title"], df["description"]):
        for skill, category in extract_skills(f"{title} {description}", compiled):
            skill_rows.append({"job_id": job_id, "skill": skill, "skill_category": category})
    job_skills = pd.DataFrame(skill_rows, columns=["job_id", "skill", "skill_category"])
    quality["postings_with_no_skill_found"] = int((~df["job_id"].isin(job_skills["job_id"])).sum())
    quality["unknown_city"] = int((df["city"] == "Unknown").sum())
    quality["rows_clean"] = len(df)

    columns = [
        "job_id", "title", "role_family", "seniority", "work_mode", "company", "city", "state",
        "category", "contract_type", "contract_time", "salary_min", "salary_max", "salary_mid",
        "salary_status", "posted_date", "search_term", "redirect_url", "description", "extracted_at",
    ]
    jobs = df[columns].reset_index(drop=True)
    print(f"Transformed: {quality['rows_received']} received -> {quality['rows_clean']} clean postings, "
          f"{len(job_skills)} skill mentions")
    return jobs, job_skills, quality
