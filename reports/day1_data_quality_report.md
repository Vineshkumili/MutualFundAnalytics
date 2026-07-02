# Day 1 Data Quality Summary

- Loaded 10 raw datasets from data/raw and inspected shape, dtypes, and sample rows for each source.
- The fund master dataset contains 40 scheme rows with a six-digit amfi_code used across the NAV and performance datasets.
- AMFI validation shows that all fund master codes are present in nav_history.csv, so the core join key is valid.
- Notable anomalies: the SIP inflows dataset includes missing values in the `yoy_growth_pct` column, and several date-like columns are stored as strings and should be parsed before time-series analysis.
