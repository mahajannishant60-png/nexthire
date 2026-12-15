-- Q8. How many postings actually show a salary? (a data-quality AND a business question)
-- Skills: GROUP BY two columns, window function SUM() OVER for "percent of city total".
SELECT l.city,
       f.salary_status,
       COUNT(*) AS postings,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY l.city), 1) AS pct_of_city
FROM fact_job_posting f
JOIN dim_location l ON l.location_id = f.location_id
WHERE l.city IN (
    SELECT l2.city
    FROM fact_job_posting f2
    JOIN dim_location l2 ON l2.location_id = f2.location_id
    WHERE l2.city <> 'Unknown'
    GROUP BY l2.city
    ORDER BY COUNT(*) DESC
    LIMIT 8
)
GROUP BY l.city, f.salary_status
ORDER BY l.city, postings DESC;
