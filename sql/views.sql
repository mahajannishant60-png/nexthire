-- Reusable views: saved queries that Power BI (or anyone) can read like tables.
-- Dropped and re-created on every run so edits here always take effect.

DROP VIEW IF EXISTS vw_job_postings;
CREATE VIEW vw_job_postings AS
SELECT f.job_id, f.title, f.role_family, f.seniority, f.work_mode,
       c.company_name, l.city, l.state, f.posted_date,
       f.salary_mid, f.salary_status
FROM fact_job_posting f
JOIN dim_company  c ON c.company_id  = f.company_id
JOIN dim_location l ON l.location_id = f.location_id;

-- How many postings mention each skill, and what share of all postings that is
DROP VIEW IF EXISTS vw_skill_demand;
CREATE VIEW vw_skill_demand AS
SELECT s.skill_name,
       s.skill_category,
       COUNT(*) AS postings,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fact_job_posting), 1) AS pct_of_postings
FROM bridge_job_skill b
JOIN dim_skill s ON s.skill_id = b.skill_id
GROUP BY s.skill_name, s.skill_category;

-- Top 3 skills inside each city (window function: RANK restarts for every city)
DROP VIEW IF EXISTS vw_top_skills_per_city;
CREATE VIEW vw_top_skills_per_city AS
WITH city_skill AS (
    SELECT l.city, s.skill_name, COUNT(*) AS postings
    FROM fact_job_posting f
    JOIN dim_location l     ON l.location_id = f.location_id
    JOIN bridge_job_skill b ON b.job_id      = f.job_id
    JOIN dim_skill s        ON s.skill_id    = b.skill_id
    GROUP BY l.city, s.skill_name
),
ranked AS (
    SELECT city, skill_name, postings,
           RANK() OVER (PARTITION BY city ORDER BY postings DESC) AS skill_rank
    FROM city_skill
)
SELECT * FROM ranked WHERE skill_rank <= 3;
