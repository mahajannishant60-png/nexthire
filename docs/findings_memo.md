# Findings memo (template)

> Fill this in with **your own numbers** after running the pipeline (`python -m src.run_analysis`) and building the dashboard. Don't publish made-up figures.

**Data:** N postings from the Adzuna Jobs API, collected between DATE and DATE, across 5 analyst search terms. Salary figures are based on M postings that advertised a salary.

## Top findings
1. **Most-demanded skill:** ___ appears in __% of postings, followed by ___ (__%) and ___ (__%).  *(Q1)*
2. **Roles differ:** Data Analyst postings lean on ___, while Business Analyst postings emphasise ___.  *(Q2)*
3. **Pay:** postings asking for ___ advertise __% more than those that don't (n = __).  *(Q3)*
4. **Where:** ___ has the most postings; ___ has the highest share of remote/hybrid roles (__%).  *(Q4)*
5. **Transparency:** only __% of postings disclose a salary.  *(Q8)*

## Recommendations
- **For a fresher:** learn ___ first, then ___. They appear together in __ postings. *(Q7)*
- **For a training institute:** ___
- **For recruiters:** ___

## Caveats
One data source, truncated descriptions (skill counts are a lower bound), rule-based classification, and __ pipeline runs so far.
