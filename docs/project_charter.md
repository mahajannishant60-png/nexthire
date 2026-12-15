# Project charter: NextHire – Analyst Job Market Intelligence

*A short Business Analyst-style document: what we're solving, for whom, and how we'll know it worked.*

## Problem statement
People applying for analyst jobs in India don't know which skills to prioritise, which cities have the most openings, or what salaries to expect. Job boards show individual postings, but nobody summarises the market.

## Stakeholders
| Stakeholder | Need |
|---|---|
| Job seekers / freshers | "What should I learn first, and where should I apply?" |
| Training institutes / bootcamps | "Which skills should our syllabus cover?" |
| Recruiters / HR | "What are competitors offering for similar roles?" |

## Objectives
1. Measure demand for each skill across analyst roles.
2. Compare role families (Data, Business, Product, Financial analyst).
3. Show advertised salary levels and how often salaries are disclosed.
4. Track how hiring changes over time.

## Scope
**In scope:** analyst postings in India from the Adzuna API, within the last 30 days for each run.
**Out of scope:** other job boards, non-analyst roles, predicting salaries.

## Requirements
| ID | Requirement | Type |
|---|---|---|
| R1 | The pipeline fetches postings for 5 analyst search terms | Functional |
| R2 | Duplicate postings are removed and the count is logged | Functional / data quality |
| R3 | Salary analysis uses only employer-advertised salaries | Business rule |
| R4 | The dashboard filters by role, city and seniority | Functional |
| R5 | The pipeline can be re-run without creating duplicates | Non-functional |
| R6 | API keys are never stored in code | Security |

## Success metrics (KPIs)
- Total postings analysed
- Skill share % for the top 15 skills
- Median advertised salary by role
- Salary disclosure %

## Risks and mitigations
| Risk | Mitigation |
|---|---|
| API rate limits | Pauses between calls, retries with exponential backoff |
| Truncated descriptions undercount skills | State it as a limitation; treat counts as a lower bound |
| Estimated salaries look like real ones | `salary_status` column; advertised-only measures |
| Messy city names | Alias table in `config/cleaning_rules.json` |
