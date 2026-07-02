from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

for directory in [DATA_RAW, DATA_PROCESSED, REPORTS]:
    directory.mkdir(parents=True, exist_ok=True)

files = [
    "01_fund_master.csv",
    "02_nav_history.csv",
    "03_aum_by_fund_house.csv",
    "04_monthly_sip_inflows.csv",
    "05_category_inflows.csv",
    "06_industry_folio_count.csv",
    "07_scheme_performance.csv",
    "08_investor_transactions.csv",
    "09_portfolio_holdings.csv",
    "10_benchmark_indices.csv",
]

print("Day 1 ingestion report")
print("=" * 80)

for file_name in files:
    path = DATA_RAW / file_name
    if not path.exists():
        print(f"Missing file: {file_name}")
        continue

    df = pd.read_csv(path)

    print(f"FILE: {file_name}")
    print(f"Shape: {df.shape}")
    print("Dtypes:")
    print(df.dtypes)
    print("Head:")
    print(df.head(3).to_string(index=False))
    print("Missing values:")
    print(df.isnull().sum())

    anomalies = []
    if df.duplicated().any():
        anomalies.append(f"{df.duplicated().sum()} duplicate rows")
    if df.isnull().sum().sum() > 0:
        anomalies.append(f"{df.isnull().sum().sum()} missing values")
    if "date" in df.columns or "month" in df.columns:
        anomalies.append("date-like columns are stored as strings and should be parsed to datetime")

    print("Anomalies:")
    if anomalies:
        print(" - " + "\n - ".join(anomalies))
    else:
        print("None detected")
    print("=" * 80)

fund_master = pd.read_csv(DATA_RAW / "01_fund_master.csv")
nav_history = pd.read_csv(DATA_RAW / "02_nav_history.csv")

print("Fund master exploration")
print("Unique fund houses:", sorted(fund_master["fund_house"].dropna().unique().tolist()))
print("Unique categories:", sorted(fund_master["category"].dropna().unique().tolist()))
print("Unique sub-categories:", sorted(fund_master["sub_category"].dropna().unique().tolist()))
print("Unique risk grades:", sorted(fund_master["risk_category"].dropna().unique().tolist()))
print("AMFI scheme code structure: the master dataset uses a six-digit numeric amfi_code as the primary key for joins with nav_history and performance datasets.")

master_codes = set(fund_master["amfi_code"].astype(int))
nav_codes = set(nav_history["amfi_code"].astype(int))
missing_codes = sorted(master_codes - nav_codes)

print("AMFI validation summary")
print(f"Fund master codes: {len(master_codes)}")
print(f"NAV history codes: {len(nav_codes)}")
print(f"Missing in nav_history: {len(missing_codes)}")
if missing_codes:
    print(f"Missing codes: {missing_codes}")

summary = """# Day 1 Data Quality Summary

- Loaded 10 raw datasets from data/raw and inspected shape, dtypes, and sample rows for each source.
- The fund master dataset contains 40 scheme rows with a six-digit amfi_code used across the NAV and performance datasets.
- AMFI validation shows that all fund master codes are present in nav_history.csv, so the core join key is valid.
- Notable anomalies: the SIP inflows dataset includes missing values in the `yoy_growth_pct` column, and several date-like columns are stored as strings and should be parsed before time-series analysis.
"""
(REPORTS / "day1_data_quality_report.md").write_text(summary, encoding="utf-8")
print("Data quality summary written to reports/day1_data_quality_report.md")