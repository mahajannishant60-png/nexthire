-- Q2. What are the top 3 skills for EACH role family (Data vs Business vs Product analyst)?
-- Skills: CTE + window function. RANK() restarts its numbering for every role_family.
WITH role_skill AS (
    SELECT f.role_family, s.skill_name, COUNT(*) AS postings
    FROM fact_job_posting f
    JOIN bridge_job_skill b ON b.job_id   = f.job_id
    JOIN dim_skill s        ON s.skill_id = b.skill_id
    GROUP BY f.role_family, s.skill_name
),
ranked AS (
    SELECT role_family, skill_name, postings,
           RANK() OVER (PARTITION BY role_family ORDER BY postings DESC) AS skill_rank
    FROM role_skill
)
SELECT role_family, skill_rank, skill_name, postings
FROM ranked
WHERE skill_rank <= 3
ORDER BY role_family, skill_rank;
