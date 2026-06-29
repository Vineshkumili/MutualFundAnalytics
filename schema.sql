PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_aum;
DROP TABLE IF EXISTS fact_performance;
DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS fact_nav;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_fund;

CREATE TABLE dim_fund (
    fund_key INTEGER PRIMARY KEY,
    amfi_code INTEGER NOT NULL UNIQUE,
    scheme_name TEXT NOT NULL,
    fund_house TEXT NOT NULL,
    scheme_type TEXT,
    scheme_category TEXT,
    category_group TEXT,
    isin_growth TEXT,
    isin_div_reinvestment TEXT,
    raw_label TEXT,
    source_file TEXT
);

CREATE TABLE dim_date (
    date_key INTEGER PRIMARY KEY,
    full_date TEXT NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    month INTEGER NOT NULL,
    month_name TEXT NOT NULL,
    day INTEGER NOT NULL,
    week_of_year INTEGER NOT NULL,
    day_name TEXT NOT NULL,
    is_weekend INTEGER NOT NULL,
    is_month_start INTEGER NOT NULL,
    is_month_end INTEGER NOT NULL
);

CREATE TABLE fact_nav (
    nav_fact_key INTEGER PRIMARY KEY,
    fund_key INTEGER NOT NULL,
    date_key INTEGER NOT NULL,
    amfi_code INTEGER NOT NULL,
    date TEXT NOT NULL,
    nav REAL NOT NULL CHECK (nav > 0),
    is_imputed INTEGER NOT NULL,
    nav_valid INTEGER NOT NULL,
    FOREIGN KEY (fund_key) REFERENCES dim_fund (fund_key),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE TABLE fact_transactions (
    transaction_fact_key INTEGER PRIMARY KEY,
    fund_key INTEGER,
    date_key INTEGER,
    transaction_id TEXT,
    investor_id TEXT,
    transaction_date TEXT,
    transaction_type TEXT CHECK (transaction_type IN ('SIP', 'Lumpsum', 'Redemption')),
    amount REAL CHECK (amount > 0),
    state TEXT,
    kyc_status TEXT CHECK (kyc_status IN ('Verified', 'Pending', 'Rejected', 'Unknown')),
    FOREIGN KEY (fund_key) REFERENCES dim_fund (fund_key),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE TABLE fact_performance (
    performance_fact_key INTEGER PRIMARY KEY,
    fund_key INTEGER NOT NULL,
    date_key INTEGER NOT NULL,
    amfi_code INTEGER NOT NULL,
    performance_date TEXT NOT NULL,
    latest_nav REAL NOT NULL CHECK (latest_nav > 0),
    return_1d_pct REAL,
    return_30d_pct REAL,
    return_90d_pct REAL,
    return_180d_pct REAL,
    return_365d_pct REAL,
    expense_ratio_pct REAL,
    expense_ratio_in_range INTEGER NOT NULL,
    all_returns_numeric INTEGER NOT NULL,
    anomaly_flag INTEGER NOT NULL,
    anomaly_reason TEXT,
    FOREIGN KEY (fund_key) REFERENCES dim_fund (fund_key),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE TABLE fact_aum (
    aum_fact_key INTEGER PRIMARY KEY,
    fund_key INTEGER NOT NULL,
    date_key INTEGER NOT NULL,
    amfi_code INTEGER NOT NULL,
    aum_date TEXT NOT NULL,
    aum_crore REAL NOT NULL CHECK (aum_crore > 0),
    source_reference TEXT,
    FOREIGN KEY (fund_key) REFERENCES dim_fund (fund_key),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);
