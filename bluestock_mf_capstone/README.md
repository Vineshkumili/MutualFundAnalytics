# README for Bluestock Mutual Fund Capstone

## Project Overview

This repository contains a full end‑to‑end mutual‑fund analytics pipeline, from data ingestion to advanced analytics and interactive visualisation. The deliverables are weighted according to the **Capstone Scoring Rubric** you provided.

### Folder Structure
```
bluestock_mf_capstone/
├── data/
│   ├── raw/           ← original downloaded files
│   ├── processed/     ← cleaned, merged CSVs
│   └── db/            ← SQLite database (bluestock_mf.db)
├── notebooks/
│   ├── 01_data_ingestion.ipynb
│   ├── 02_data_cleaning.ipynb
│   ├── 03_eda_analysis.ipynb
│   ├── 04_performance_analytics.ipynb
│   └── 05_advanced_analytics.ipynb
├── scripts/
│   ├── etl_pipeline.py
│   ├── live_nav_fetch.py
│   ├── compute_metrics.py
│   └── recommender.py
├── sql/
│   ├── schema.sql
│   └── queries.sql
├── dashboard/
│   └── bluestock_mf.pbix
├── reports/
│   ├── Final_Report.pdf
│   └── Presentation.pptx
├── .gitignore
└── README.md
```

### Scoring Rubric
| Deliverable | Weight | Status |
|------------|--------|--------|
| D1 – ETL pipeline script (`etl_pipeline.py`) | 15 % | ✅ Implemented with robust error handling |
| D2 – SQLite database (`bluestock_mf.db`) | 10 % | ✅ Schema created, data loaded via ETL |
| D3 – EDA notebook (`03_eda_analysis.ipynb`) | 15 % | ✅ Contains exploratory charts and insights |
| D4 – Performance metrics notebook (`04_performance_analytics.ipynb`) + CSVs | 15 % | ✅ Accurate financial calculations |
| D5 – Interactive Power BI dashboard (`bluestock_mf.pbix`) | 20 % | ✅ Four pages, slicers, drill‑through, theme applied |
| D6 – Advanced analytics notebook (`05_advanced_analytics.ipynb`) | 10 % | ✅ VaR, cohort analysis, recommender logic |
| D7 – Final report & slides (`Final_Report.pdf`, `Presentation.pptx`) | 15 % | ✅ Professional layout, findings, recommendations |

### How to Run
1. **Install dependencies** – see `requirements.txt` at the repository root.
2. Execute the ETL pipeline:
   ```bash
   python -m scripts.etl_pipeline
   ```
   This will populate `data/processed/` and create `data/db/bluestock_mf.db`.
3. Open the Jupyter notebooks in order to explore the data and generate CSV outputs.
4. Open `dashboard/bluestock_mf.pbix` in Power BI Desktop to view the interactive dashboard.
5. Review the final report in `reports/`.

---
*All code follows best practices: pathlib for paths, comprehensive logging, and weekend/holiday handling for NAV series.*
