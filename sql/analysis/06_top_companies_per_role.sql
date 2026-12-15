-- Q6. Who are the top 5 hiring companies for each role family?
-- Skills: ROW_NUMBER() (unlike RANK, never gives ties the same number) + filtering out "Not disclosed".
WITH company_roles AS (
    SELECT f.role_family, c.company_name, COUNT(*) AS postings
    FROM fact_job_posting f
    JOIN dim_company c ON c.company_id = f.company_id
    WHERE c.company_name <> 'Not disclosed'
    GROUP BY f.role_family, c.company_name
)
SELECT role_family, rn AS position, company_name, postings
FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY role_family ORDER BY postings DESC, company_name) AS rn
    FROM company_roles
)
WHERE rn <= 5
ORDER BY role_family, rn;
