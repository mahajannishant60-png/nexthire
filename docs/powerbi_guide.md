# Power BI build guide

This guide builds the dashboard step by step from the CSVs in `data/powerbi/`. You'll need **Power BI Desktop**, which is free from the Microsoft Store.

---

## 1. Load the data

1. **Home → Get data → Text/CSV**. Load each file from `data\powerbi\`:
   `fact_job_posting`, `dim_company`, `dim_location`, `dim_skill`, `dim_date`, `bridge_job_skill`.
2. In **Power Query** (Transform data), check the column types:
   - `dim_date[date_key]` and `fact_job_posting[posted_date]` → **Date**
   - `salary_min`, `salary_max`, `salary_mid` → **Decimal number**
   - all `*_id` columns → **Whole number**. `job_id` stays as **Text** in both tables.
3. **Close & Apply**.

> Why CSVs and not a direct SQLite connection? Power BI needs an extra ODBC driver to read SQLite. CSVs work with zero setup. The SQLite database is still the single source of truth, and the CSVs are just its export.

## 2. Build the model (Model view)

Create these relationships (drag one column onto the other):

| From (many side) | To (one side) | Cross-filter |
|---|---|---|
| fact_job_posting[company_id] | dim_company[company_id] | Single |
| fact_job_posting[location_id] | dim_location[location_id] | Single |
| fact_job_posting[posted_date] | dim_date[date_key] | Single |
| bridge_job_skill[skill_id] | dim_skill[skill_id] | Single |
| bridge_job_skill[job_id] | fact_job_posting[job_id] | **Both** |

**Why "Both" on the bridge?** When you click a skill such as *Power BI*, the filter has to travel dim_skill → bridge → fact so that only jobs needing that skill are counted. Bidirectional filtering is used only on this one relationship, to avoid ambiguity elsewhere.

Then select `dim_date` → **Table tools → Mark as date table** → choose `date_key`.

## 3. DAX measures

Create a blank table called `_Measures` (Home → Enter data → OK) and add:

```dax
Total Postings = DISTINCTCOUNT ( fact_job_posting[job_id] )

Advertised Salary Postings =
    CALCULATE ( [Total Postings], fact_job_posting[salary_status] = "Advertised" )

Salary Disclosure % = DIVIDE ( [Advertised Salary Postings], [Total Postings] )

Median Advertised Salary =
    CALCULATE ( MEDIAN ( fact_job_posting[salary_mid] ),
                fact_job_posting[salary_status] = "Advertised" )

Median Salary (LPA) = DIVIDE ( [Median Advertised Salary], 100000 )

Skill Share % =
    DIVIDE ( [Total Postings],
             CALCULATE ( [Total Postings], REMOVEFILTERS ( dim_skill ) ) )

Remote or Hybrid % =
    DIVIDE ( CALCULATE ( [Total Postings],
                         fact_job_posting[work_mode] IN { "Remote", "Hybrid" } ),
             [Total Postings] )

Postings Last 7 Days =
    CALCULATE ( [Total Postings],
                DATESINPERIOD ( dim_date[date_key], MAX ( dim_date[date_key] ), -7, DAY ) )

Postings Previous 7 Days =
    CALCULATE ( [Total Postings],
                DATESINPERIOD ( dim_date[date_key], MAX ( dim_date[date_key] ) - 7, -7, DAY ) )

WoW Change % =
    DIVIDE ( [Postings Last 7 Days] - [Postings Previous 7 Days], [Postings Previous 7 Days] )

Dynamic Title =
    "Analyst hiring: " & SELECTEDVALUE ( fact_job_posting[role_family], "all roles" )
        & " in " & SELECTEDVALUE ( dim_location[city], "India" )
```

Format `%` measures as Percentage and `Median Salary (LPA)` with 1 decimal place.

**Why the median and not the average?** A few very high salaries pull the average up. The median shows what a typical posting pays.

## 4. Pages

| Page | Visuals |
|---|---|
| **1. Market Overview** | KPI cards: Total Postings, Salary Disclosure %, Remote or Hybrid %, WoW Change %. Line chart: postings by `dim_date[date_key]` (by week). Bar: postings by `role_family`. Map or bar: top cities |
| **2. Skills Demand** | Bar: `dim_skill[skill_name]` × Skill Share % (top 15). Matrix: role_family × skill. Slicer: skill_category |
| **3. Salary Insights** | Bar: Median Salary (LPA) by role_family and by seniority. Bar: by city. Card: "Based on N advertised salaries" (Advertised Salary Postings) |
| **4. Companies & Cities** | Table: top companies with Total Postings and Median Salary. Bar: work_mode share by city |

**Add to every page:** slicers for role_family, city and seniority (sync them with View → Sync slicers), a text box bound to `Dynamic Title`, and **navigation buttons** (Insert → Buttons → Navigator → Page navigator).

**Extra touches that show Power BI skill:**
- **Tooltip page:** a small page (Page information → Allow use as tooltip) showing the top 5 skills. Set it as the tooltip on the city chart, so hovering over a city shows its top skills.
- **Drill-through:** a "City detail" page with `dim_location[city]` in the drill-through well. Right-click a city → Drill through.
- **Bookmarks:** "Advertised salaries only" vs "All salaries" views.

## 5. Refresh with new data

1. Run `python -m src.pipeline` (or `docker compose up`).
2. In Power BI, click **Home → Refresh**. The CSV paths stay the same, so everything updates.

**Optional:** publish to Power BI Service (free account) and share the link. Scheduled refresh from local files needs an on-premises gateway, which you can list as future work.

## 6. Save to the repo

Save the file as `powerbi/NextHire.pbix`, and export screenshots of each page to `powerbi/screenshots/`. Add the screenshots to the README, because most reviewers won't open a .pbix file.
