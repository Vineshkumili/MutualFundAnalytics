from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
fund_master = pd.read_csv(ROOT / "data" / "raw" / "01_fund_master.csv")
nav_history = pd.read_csv(ROOT / "data" / "raw" / "02_nav_history.csv")

master_codes = set(fund_master["amfi_code"].astype(int))
nav_codes = set(nav_history["amfi_code"].astype(int))
missing_codes = sorted(master_codes - nav_codes)

print("Fund master shape:", fund_master.shape)
print("NAV history shape:", nav_history.shape)
print("Master AMFI codes:", len(master_codes))
print("NAV AMFI codes:", len(nav_codes))
print("Missing AMFI codes:", len(missing_codes))
if missing_codes:
    print("Missing codes:", missing_codes)
else:
    print("All fund master AMFI codes are present in nav_history.csv")