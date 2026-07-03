import pandas as pd
import numpy as np
import os

# Load NAV history (processed)
NAV_PATH = '/Users/kumilivinesh/Desktop/MutualFundAnalytics/data/processed/nav_history.csv'
OUTPUT_CSV = '/Users/kumilivinesh/Desktop/MutualFundAnalytics/data/processed/var_cvar_report.csv'

# Read data
nav = pd.read_csv(NAV_PATH, parse_dates=['date'])
# Ensure sorted
nav = nav.sort_values(['amfi_code', 'date'])
# Compute daily simple returns per scheme
nav['return'] = nav.groupby('amfi_code')['nav'].pct_change()
returns = nav.dropna(subset=['return'])

# Compute VaR (5th percentile) and CVaR (mean of returns <= VaR) per scheme
var = returns.groupby('amfi_code')['return'].quantile(0.05)
# CVaR
cvar = returns.groupby('amfi_code').apply(lambda df: df.loc[df['return'] <= df['return'].quantile(0.05), 'return'].mean())

result = pd.DataFrame({'amfi_code': var.index, 'VaR_95': var.values, 'CVaR_95': cvar.values})
os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)
result.to_csv(OUTPUT_CSV, index=False)
print('VaR/CVaR report written to', OUTPUT_CSV)
