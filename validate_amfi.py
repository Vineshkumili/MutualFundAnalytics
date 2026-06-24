import pandas as pd
import os

fund_master = pd.read_csv("data/raw/fund_master.csv ")

print("Fund Master Shape:", fund_master.shape)

if os.path.exists("data/raw/nav_history.csv"):
    nav_history = pd.read_csv("data/raw/nav_history.csv")

    master_codes = set(fund_master["scheme_code"])
    nav_codes = set(nav_history["scheme_code"])

    missing_codes = master_codes - nav_codes

    print("Missing Codes:", len(missing_codes))
else:
    print("nav_history.csv not found.")
    print("AMFI validation skipped.")