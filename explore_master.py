from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
fund_master = pd.read_csv(ROOT / "data" / "raw" / "01_fund_master.csv")

print("Columns in fund master:")
print(fund_master.columns.tolist())

print("\nFirst 5 rows:")
print(fund_master.head().to_string(index=False))

print("\nUnique fund houses:")
print(sorted(fund_master["fund_house"].dropna().unique().tolist()))

print("\nUnique categories:")
print(sorted(fund_master["category"].dropna().unique().tolist()))

print("\nUnique sub-categories:")
print(sorted(fund_master["sub_category"].dropna().unique().tolist()))

print("\nUnique risk grades:")
print(sorted(fund_master["risk_category"].dropna().unique().tolist()))