-- Q3. Do postings that ask for a skill advertise higher pay than postings that don't?
-- Skills: multiple CTEs, LEFT JOIN to find "jobs WITHOUT the skill", HAVING for minimum sample size.
-- Honesty rule: only employer-ADVERTISED salaries are used (Adzuna estimates are excluded).
WITH paid AS (
    SELECT job_id, salary_mid
    FROM fact_job_posting
    WHERE salary_status = 'Advertised'
),
skill_jobs AS (
    SELECT s.skill_name, b.job_id
    FROM bridge_job_skill b
    JOIN dim_skill s ON s.skill_id = b.skill_id
),
with_skill AS (
    SELECT sj.skill_name, COUNT(*) AS n_with, AVG(p.salary_mid) AS avg_with
    FROM skill_jobs sj
    JOIN paid p ON p.job_id = sj.job_id
    GROUP BY sj.skill_name
),
without_skill AS (
    SELECT ws.skill_name, AVG(p.salary_mid) AS avg_without
    FROM with_skill ws
    CROSS JOIN paid p
    LEFT JOIN skill_jobs sj ON sj.job_id = p.job_id AND sj.skill_name = ws.skill_name
    WHERE sj.job_id IS NULL
    GROUP BY ws.skill_name
)
SELECT w.skill_name,
       w.n_with                                                   AS paid_postings_with_skill,
       ROUND(w.avg_with)                                          AS avg_salary_with,
       ROUND(o.avg_without)                                       AS avg_salary_without,
       ROUND(100.0 * (w.avg_with - o.avg_without) / o.avg_without, 1) AS premium_pct
FROM with_skill w
JOIN without_skill o ON o.skill_name = w.skill_name
WHERE w.n_with >= 10          -- ignore skills with too few salaries to be meaningful
ORDER BY premium_pct DESC;
