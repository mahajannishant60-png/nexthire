# NextHire – Analyst Job Market Intelligence (India)

> **Business question:** *Which skills, cities and companies are driving analyst hiring in India, and what do they pay?*

An end-to-end analytics project. Live job postings come in from the **Adzuna Jobs API**. A tested **Python ETL pipeline** (packaged with **Docker**) cleans them and loads them into a **SQLite star schema**. **SQL** answers the business questions, and the results are exported for a **Power BI** dashboard (in progress). **GitHub Actions** runs the tests on every push.

![CI](https://github.com/mahajannishant60-png/nexthire/actions/workflows/ci.yml/badge.svg)

---

## Architecture

```
 Adzuna Jobs API
       │  requests: pagination, retry on rate-limit, API key from .env
       ▼
 [1] EXTRACT  src/extract.py ──► data/raw/adzuna_<timestamp>.json   (untouched copy)
       │
       ▼
 [2] TRANSFORM src/transform.py
       • de-duplicate (same ID, and same title+company+city re-posts)
       • normalise cities (Bengaluru → Bangalore), classify role, seniority, work mode
       • salary midpoint + status (Advertised / Estimated / Not provided / Out of range)
       • skill extraction with whole-word regex (config/skills.json)
       • data-quality log → data/quality_log.json
       │
       ▼
 [3] LOAD     src/load.py ──► data/warehouse.db  (SQLite star schema, upsert = no duplicates)
       │
       ▼
 [4] EXPORT   data/powerbi/*.csv ──► Power BI dashboard (in progress)

 Docker runs steps 1-4 · Pytest checks them · GitHub Actions runs the tests and builds the image on every push
```

### Star schema

```
                 dim_date
                    │
 dim_company ── fact_job_posting ── dim_location
                    │
             bridge_job_skill ── dim_skill
```

`fact_job_posting` has one row per unique posting. A job asks for many skills and a skill appears in many jobs, so `bridge_job_skill` handles that many-to-many relationship.

---

## Tech stack

| Layer | Tool | Why |
|---|---|---|
| Ingestion | Python `requests`, Adzuna REST API | Real, live data instead of a static Kaggle CSV |
| Cleaning | pandas, regex | Industry-standard data wrangling |
| Storage | SQLite | A one-file database with no server to install. PostgreSQL is the natural next step |
| Analysis | SQL (CTEs, window functions, self-joins, conditional aggregation) | Most-tested analyst skill |
| Dashboard | Power BI (star-schema model, DAX), in progress | Most-requested BI tool in Indian analyst postings |
| Quality | pytest | 15+ tests: cleaning rules, pagination, retries, no duplicate loads |
| Packaging | Docker + docker compose | Runs the same on any machine |
| Automation | GitHub Actions | Tests, a smoke run and a Docker build on every push |

---

## Project structure

```
nexthire/
├── config/
│   ├── search_config.json    # which roles to search, pages, pause between calls
│   ├── cleaning_rules.json   # city aliases, role/seniority/work-mode rules, salary bounds
│   └── skills.json           # skill dictionary (edit to add skills, no code change)
├── src/
│   ├── extract.py            # STEP 1: API → raw JSON
│   ├── transform.py          # STEP 2: clean + enrich + quality log
│   ├── load.py               # STEP 3: SQLite star schema + CSV export
│   ├── pipeline.py           # runs 1 → 2 → 3 → 4
│   └── run_analysis.py       # runs every query in sql/analysis/
├── sql/
│   ├── schema.sql            # tables
│   ├── views.sql             # reusable views
│   └── analysis/01-08_*.sql  # 8 business questions
├── tests/                    # pytest + made-up sample API response
├── docs/                     # Power BI guide, project charter, findings memo
├── powerbi/                  # Power BI report + screenshots (in progress)
├── Dockerfile, docker-compose.yml, .dockerignore
└── .github/workflows/ci.yml
```

---

## How to run (Windows PowerShell, in VS Code)

**1. One-time setup**
```powershell
git clone https://github.com/mahajannishant60-png/nexthire.git
cd nexthire
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
copy .env.example .env      # then open .env and paste your Adzuna keys
```

**2. Run the tests** (no API key needed)
```powershell
pytest -v
```

**3. Run the real pipeline**
```powershell
python -m src.pipeline
python -m src.run_analysis
```

**4. Or run it with Docker** (needs Docker Desktop)
```powershell
docker compose up --build
```

**Re-run without calling the API** (e.g. after changing a cleaning rule):
```powershell
python -m src.pipeline --from-file data\raw\adzuna_YYYYMMDD_HHMMSS.json
```

Run the pipeline every few days to build up history. Postings are upserted, so re-runs never create duplicates.

---

## Business questions answered (sql/analysis/)

1. Which skills are most in demand?
2. Top 3 skills for each role family (Data / Business / Product / Financial analyst)
3. Which skills carry a salary premium? (advertised salaries only)
4. Which cities hire which kind of analyst, and how much of it is remote or hybrid?
5. Week-over-week hiring trend per role
6. Top 5 hiring companies per role
7. Which skills are asked for together?
8. How many postings actually disclose a salary?

## Key findings

In progress. The pipeline and SQL analysis are complete; findings will be added after several collection runs, so trends are based on enough data. See `docs/findings_memo.md`.

---

## Data limitations (read before trusting the numbers)

- **One source:** Adzuna aggregates many job boards but not all of them, so this is a sample of the market, not the whole market.
- **Truncated descriptions:** the API returns only the first part of each description, so skill counts are a **lower bound**.
- **Salaries:** many postings show no salary, and some salaries are **estimated by Adzuna** rather than advertised. Salary analysis uses advertised salaries only, and the dashboard shows the disclosure rate.
- **Rule-based classification:** roles, seniority and skills come from keyword rules (`config/`). They are transparent and editable, but not perfect.
- **Snapshot-in-time:** trends become meaningful only after several pipeline runs.

## Future improvements

- PostgreSQL in a second Docker container instead of SQLite
- Scheduled daily runs (GitHub Actions cron or Windows Task Scheduler)
- LLM-based skill extraction compared against the regex baseline
- Publish to Power BI Service with scheduled refresh

## License

MIT License. See [LICENSE](LICENSE).
