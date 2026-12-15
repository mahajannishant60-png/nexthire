-- Q5. Is hiring going up or down week by week, for each role family?
-- Skills: date grouping + LAG() window function to compare each week with the one before.
WITH weekly AS (
    SELECT f.role_family,
           strftime('%Y-W%W', f.posted_date) AS week,
           COUNT(*)                          AS postings
    FROM fact_job_posting f
    WHERE f.posted_date IS NOT NULL
    GROUP BY f.role_family, week
)
SELECT role_family,
       week,
       postings,
       LAG(postings) OVER (PARTITION BY role_family ORDER BY week) AS previous_week,
       ROUND(100.0 * (postings - LAG(postings) OVER (PARTITION BY role_family ORDER BY week))
             / LAG(postings) OVER (PARTITION BY role_family ORDER BY week), 1) AS wow_change_pct
FROM weekly
ORDER BY role_family, week;
