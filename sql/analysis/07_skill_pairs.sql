-- Q7. Which skills are asked for TOGETHER? (e.g. "SQL + Power BI")
-- Skills: SELF-JOIN - joining the bridge table to itself on the same job.
-- a.skill_id < b.skill_id stops counting each pair twice (SQL+Excel and Excel+SQL).
SELECT s1.skill_name AS skill_1,
       s2.skill_name AS skill_2,
       COUNT(*)      AS postings_with_both
FROM bridge_job_skill a
JOIN bridge_job_skill b ON a.job_id = b.job_id AND a.skill_id < b.skill_id
JOIN dim_skill s1 ON s1.skill_id = a.skill_id
JOIN dim_skill s2 ON s2.skill_id = b.skill_id
GROUP BY s1.skill_name, s2.skill_name
ORDER BY postings_with_both DESC
LIMIT 15;
