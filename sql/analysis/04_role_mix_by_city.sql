-- Q4. Which cities hire which kind of analyst?
-- Skills: conditional aggregation - SUM(CASE WHEN ...) turns rows into columns (a pivot).
SELECT l.city,
       COUNT(*)                                                         AS total_postings,
       SUM(CASE WHEN f.role_family = 'Data Analyst'      THEN 1 ELSE 0 END) AS data_analyst,
       SUM(CASE WHEN f.role_family = 'Business Analyst'  THEN 1 ELSE 0 END) AS business_analyst,
       SUM(CASE WHEN f.role_family = 'Product Analyst'   THEN 1 ELSE 0 END) AS product_analyst,
       SUM(CASE WHEN f.role_family = 'Financial Analyst' THEN 1 ELSE 0 END) AS financial_analyst,
       ROUND(100.0 * SUM(CASE WHEN f.work_mode IN ('Remote', 'Hybrid') THEN 1 ELSE 0 END) / COUNT(*), 1)
                                                                        AS pct_remote_or_hybrid
FROM fact_job_posting f
JOIN dim_location l ON l.location_id = f.location_id
WHERE l.city <> 'Unknown'
GROUP BY l.city
HAVING COUNT(*) >= 5
ORDER BY total_postings DESC
LIMIT 15;
