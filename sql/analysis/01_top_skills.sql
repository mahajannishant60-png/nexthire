-- Q1. Which skills are most in demand across all analyst postings?
-- Skills: JOIN across a bridge table, GROUP BY, percentage with a scalar subquery
SELECT s.skill_name,
       s.skill_category,
       COUNT(*)                                                             AS postings,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fact_job_posting), 1) AS pct_of_postings
FROM bridge_job_skill b
JOIN dim_skill s ON s.skill_id = b.skill_id
GROUP BY s.skill_name, s.skill_category
ORDER BY postings DESC
LIMIT 15;
