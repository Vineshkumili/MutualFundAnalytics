import pandas as pd

df = pd.read_csv("data/raw/fund_master.csv ")

print("Columns in CSV:")
print(df.columns.tolist())

print("\nFirst 5 rows:")
print(df.head())