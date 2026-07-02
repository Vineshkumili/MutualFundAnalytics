# Mutual Fund Data Dictionary

## Scope
- Project: Mutual fund analytics day-2 ETL
- Database: `bluestock_mf.db`
- Load method: SQLAlchemy `create_engine()` and pandas `to_sql()`
- Note: `data/raw/investor_transactions.csv` and `data/raw/scheme_performance.csv` were not present in the repository, so the pipeline creates an empty cleaned `investor_transactions.csv` and derives `scheme_performance.csv` from cleaned NAV histories plus curated public AUM and expense-ratio references.

## Processed Files
- `data/processed/fund_master.csv`: 40 rows
- `data/processed/nav_history.csv`: 64320 rows
- `data/processed/investor_transactions.csv`: 32778 rows
- `data/processed/scheme_performance.csv`: 40 rows
- `data/processed/dim_fund.csv`: 40 rows
- `data/processed/dim_date.csv`: 1608 rows
- `data/processed/fact_nav.csv`: 64320 rows
- `data/processed/fact_transactions.csv`: 32778 rows
- `data/processed/fact_performance.csv`: 40 rows
- `data/processed/fact_aum.csv`: 40 rows

## Row Count Verification
The counts below confirm that each SQLite table row count matches its processed CSV source.

| csv_name | table_name | csv_rows | sqlite_rows | counts_match |
|---|---|---|---|---|
| fund_master.csv | stg_fund_master | 40 | 40 | True |
| nav_history.csv | stg_nav_history | 64320 | 64320 | True |
| investor_transactions.csv | stg_investor_transactions | 32778 | 32778 | True |
| scheme_performance.csv | stg_scheme_performance | 40 | 40 | True |
| dim_fund.csv | dim_fund | 40 | 40 | True |
| dim_date.csv | dim_date | 1608 | 1608 | True |
| fact_nav.csv | fact_nav | 64320 | 64320 | True |
| fact_transactions.csv | fact_transactions | 32778 | 32778 | True |
| fact_performance.csv | fact_performance | 40 | 40 | True |
| fact_aum.csv | fact_aum | 40 | 40 | True |

## Source References
- NAV histories: `data/raw/HDFC_TOP100.csv`, `data/raw/SBI_BLUECHIP.csv`, `data/raw/ICICI_BLUECHIP.csv`, `data/raw/NIPPON_LARGECAP.csv`, `data/raw/AXIS_BLUECHIP.csv`, `data/raw/KOTAK_BLUECHIP.csv`
- Scheme metadata: `https://api.mfapi.in/mf/<amfi_code>`
- Curated AUM / expense ratio references:
  - `https://www.etmoney.com/mutual-funds/sbi-small-cap-fund-direct-growth/15354`
  - `https://www.valueresearchonline.com/funds/15941/aditya-birla-sun-life-banking-psu-debt-fund-direct-plan/`
  - `https://www.axismf.com/mutual-funds/equity-funds/axis-elss-tax-saver-fund/ts-dg/direct`
  - `https://www.etmoney.com/mutual-funds/nippon-india-large-cap-fund-direct-growth/15759`
  - `https://www.etmoney.com/mutual-funds/hdfc-money-market-fund-direct-growth/15571`
  - `https://www.valueresearchonline.com/funds/17375/quant-mid-cap-fund-direct-plan/`

## Column Definitions
### `fund_master.csv`
| Column | Data Type | Business Definition | Source |
|---|---|---|---|
| `amfi_code` | INTEGER | AMFI / scheme code used as the natural fund identifier | MFAPI metadata |
| `raw_label` | TEXT | Original repository filename stem used for ingestion | Repo raw files |
| `source_file` | TEXT | Relative source CSV path for the NAV history file | Repo raw files |
| `fund_house` | TEXT | Asset management company / fund house name | MFAPI metadata |
| `scheme_type` | TEXT | Open-ended scheme classification | MFAPI metadata |
| `scheme_category` | TEXT | AMFI category label such as Large Cap or Money Market | MFAPI metadata |
| `scheme_name` | TEXT | Canonical scheme name resolved from AMFI code | MFAPI metadata |
| `isin_growth` | TEXT | Growth plan ISIN where available | MFAPI metadata |
| `isin_div_reinvestment` | TEXT | IDCW / dividend reinvestment ISIN where available | MFAPI metadata |
| `category_group` | TEXT | High-level category family derived from `scheme_category` | Derived |
| `metrics_source_reference` | TEXT | Public source used for AUM / expense ratio enrichment | Curated web metadata |

### `nav_history.csv`
| Column | Data Type | Business Definition | Source |
|---|---|---|---|
| `amfi_code` | INTEGER | Fund identifier | Derived from raw label map |
| `scheme_name` | TEXT | Canonical fund name | MFAPI metadata |
| `fund_house` | TEXT | AMC name | MFAPI metadata |
| `scheme_category` | TEXT | AMFI scheme category | MFAPI metadata |
| `date` | DATE | NAV calendar date after parsing and expansion to daily grain | Raw NAV files |
| `nav` | REAL | Daily net asset value; missing holiday / weekend dates are forward-filled | Raw NAV files + derived fill |
| `is_imputed` | BOOLEAN | True when NAV is forward-filled for a missing calendar date | Derived |
| `nav_valid` | BOOLEAN | True when NAV is strictly greater than zero | Derived validation |
| `raw_label` | TEXT | Original filename stem for the source NAV file | Repo raw files |
| `source_file` | TEXT | Relative source CSV path | Repo raw files |

### `investor_transactions.csv`
| Column | Data Type | Business Definition | Source |
|---|---|---|---|
| `transaction_id` | TEXT | Unique investor transaction identifier | Source file or generated placeholder |
| `amfi_code` | INTEGER | Fund identifier for the transaction | Source file |
| `investor_id` | TEXT | Investor identifier | Source file |
| `transaction_date` | DATE | Standardized transaction booking date | Source file |
| `transaction_type` | TEXT | Standardized transaction type in `SIP`, `Lumpsum`, or `Redemption` | Source file / derived mapping |
| `amount` | REAL | Transaction amount validated to be positive | Source file / derived validation |
| `state` | TEXT | Investor state or region | Source file |
| `kyc_status` | TEXT | Standardized KYC status enum | Source file / derived mapping |

### `scheme_performance.csv`
| Column | Data Type | Business Definition | Source |
|---|---|---|---|
| `amfi_code` | INTEGER | Fund identifier | Derived |
| `scheme_name` | TEXT | Canonical fund name | MFAPI metadata |
| `scheme_category` | TEXT | AMFI scheme category | MFAPI metadata |
| `performance_date` | DATE | Snapshot date used for return and expense analysis | Derived |
| `latest_nav` | REAL | Latest available NAV on `performance_date` | Cleaned NAV history |
| `return_1d_pct` | REAL | Trailing 1-day return percentage | Derived from NAV history |
| `return_30d_pct` | REAL | Trailing 30-day return percentage | Derived from NAV history |
| `return_90d_pct` | REAL | Trailing 90-day return percentage | Derived from NAV history |
| `return_180d_pct` | REAL | Trailing 180-day return percentage | Derived from NAV history |
| `return_365d_pct` | REAL | Trailing 365-day return percentage | Derived from NAV history |
| `expense_ratio_pct` | REAL | Direct-plan expense ratio percentage | Curated public fund pages |
| `expense_ratio_in_range` | BOOLEAN | True when expense ratio lies in 0.1% to 2.5% | Derived validation |
| `all_returns_numeric` | BOOLEAN | True when all populated return fields are numeric | Derived validation |
| `anomaly_flag` | BOOLEAN | True when a return or expense-ratio anomaly is detected | Derived validation |
| `anomaly_reason` | TEXT | Human-readable anomaly explanation | Derived validation |
| `source_reference` | TEXT | Public page used for expense ratio enrichment | Curated web metadata |

### `dim_fund.csv`
| Column | Data Type | Business Definition | Source |
|---|---|---|---|
| `fund_key` | INTEGER | Surrogate key for the fund dimension | Derived |
| `amfi_code` | INTEGER | Natural fund key | Cleaned fund master |
| `scheme_name` | TEXT | Scheme name | Cleaned fund master |
| `fund_house` | TEXT | AMC / fund house | Cleaned fund master |
| `scheme_type` | TEXT | Scheme type | Cleaned fund master |
| `scheme_category` | TEXT | Scheme category | Cleaned fund master |
| `category_group` | TEXT | High-level category family | Cleaned fund master |
| `isin_growth` | TEXT | Growth ISIN | Cleaned fund master |
| `isin_div_reinvestment` | TEXT | IDCW reinvestment ISIN | Cleaned fund master |
| `raw_label` | TEXT | Original raw label | Cleaned fund master |
| `source_file` | TEXT | Source NAV file path | Cleaned fund master |

### `dim_date.csv`
| Column | Data Type | Business Definition | Source |
|---|---|---|---|
| `date_key` | INTEGER | Surrogate date key in `YYYYMMDD` format | Derived |
| `full_date` | DATE | Full calendar date | Derived |
| `year` | INTEGER | Calendar year | Derived |
| `quarter` | INTEGER | Calendar quarter | Derived |
| `month` | INTEGER | Calendar month number | Derived |
| `month_name` | TEXT | Calendar month name | Derived |
| `day` | INTEGER | Day of month | Derived |
| `week_of_year` | INTEGER | ISO week number | Derived |
| `day_name` | TEXT | Weekday name | Derived |
| `is_weekend` | BOOLEAN | True for Saturday / Sunday | Derived |
| `is_month_start` | BOOLEAN | True for first day of the month | Derived |
| `is_month_end` | BOOLEAN | True for last day of the month | Derived |

### `fact_nav.csv`
| Column | Data Type | Business Definition | Source |
|---|---|---|---|
| `nav_fact_key` | INTEGER | Surrogate key for NAV fact rows | Derived |
| `fund_key` | INTEGER | Foreign key to `dim_fund` | Derived |
| `date_key` | INTEGER | Foreign key to `dim_date` | Derived |
| `amfi_code` | INTEGER | Natural fund identifier retained for traceability | Cleaned NAV history |
| `date` | DATE | NAV date | Cleaned NAV history |
| `nav` | REAL | Daily NAV value | Cleaned NAV history |
| `is_imputed` | BOOLEAN | Forward-filled NAV indicator | Cleaned NAV history |
| `nav_valid` | BOOLEAN | Positive NAV validation result | Cleaned NAV history |

### `fact_transactions.csv`
| Column | Data Type | Business Definition | Source |
|---|---|---|---|
| `transaction_fact_key` | INTEGER | Surrogate key for transaction facts | Derived |
| `fund_key` | INTEGER | Foreign key to `dim_fund` | Derived |
| `date_key` | INTEGER | Foreign key to `dim_date` | Derived |
| `transaction_id` | TEXT | Source transaction identifier | Cleaned transactions |
| `investor_id` | TEXT | Investor identifier | Cleaned transactions |
| `transaction_date` | DATE | Standardized transaction date | Cleaned transactions |
| `transaction_type` | TEXT | Standardized type (`SIP`, `Lumpsum`, `Redemption`) | Cleaned transactions |
| `amount` | REAL | Positive transaction amount | Cleaned transactions |
| `state` | TEXT | Investor geography | Cleaned transactions |
| `kyc_status` | TEXT | Standardized KYC status | Cleaned transactions |

### `fact_performance.csv`
| Column | Data Type | Business Definition | Source |
|---|---|---|---|
| `performance_fact_key` | INTEGER | Surrogate key for performance fact rows | Derived |
| `fund_key` | INTEGER | Foreign key to `dim_fund` | Derived |
| `date_key` | INTEGER | Foreign key to `dim_date` | Derived |
| `amfi_code` | INTEGER | Natural fund identifier retained for traceability | Cleaned scheme performance |
| `performance_date` | DATE | Snapshot date for the performance row | Cleaned scheme performance |
| `latest_nav` | REAL | Latest NAV at the snapshot date | Cleaned scheme performance |
| `return_1d_pct` | REAL | Trailing 1-day return | Cleaned scheme performance |
| `return_30d_pct` | REAL | Trailing 30-day return | Cleaned scheme performance |
| `return_90d_pct` | REAL | Trailing 90-day return | Cleaned scheme performance |
| `return_180d_pct` | REAL | Trailing 180-day return | Cleaned scheme performance |
| `return_365d_pct` | REAL | Trailing 365-day return | Cleaned scheme performance |
| `expense_ratio_pct` | REAL | Expense ratio percentage | Cleaned scheme performance |
| `expense_ratio_in_range` | BOOLEAN | Expense ratio range validation result | Cleaned scheme performance |
| `all_returns_numeric` | BOOLEAN | Numeric validation result for return fields | Cleaned scheme performance |
| `anomaly_flag` | BOOLEAN | Performance anomaly indicator | Cleaned scheme performance |
| `anomaly_reason` | TEXT | Performance anomaly explanation | Cleaned scheme performance |

### `fact_aum.csv`
| Column | Data Type | Business Definition | Source |
|---|---|---|---|
| `aum_fact_key` | INTEGER | Surrogate key for AUM fact rows | Derived |
| `fund_key` | INTEGER | Foreign key to `dim_fund` | Derived |
| `date_key` | INTEGER | Foreign key to `dim_date` | Derived |
| `amfi_code` | INTEGER | Natural fund identifier retained for traceability | Curated metrics |
| `aum_date` | DATE | Date associated with the AUM snapshot | Curated metrics |
| `aum_crore` | REAL | Assets under management in INR crore | Curated web metadata |
| `source_reference` | TEXT | Public page used for the AUM figure | Curated web metadata |
