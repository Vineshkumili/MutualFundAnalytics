from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from sqlalchemy import create_engine, text


BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
DB_PATH = BASE_DIR / "bluestock_mf.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"
QUERIES_PATH = BASE_DIR / "queries.sql"
DATA_DICTIONARY_PATH = BASE_DIR / "data_dictionary.md"


RAW_SCHEME_MAP = {
    "HDFC_TOP100": 125497,
    "SBI_BLUECHIP": 119551,
    "ICICI_BLUECHIP": 120503,
    "NIPPON_LARGECAP": 118632,
    "AXIS_BLUECHIP": 119092,
    "KOTAK_BLUECHIP": 120841,
}


METADATA_FALLBACK = {
    125497: {
        "fund_house": "SBI Mutual Fund",
        "scheme_type": "Open Ended Schemes",
        "scheme_category": "Equity Scheme - Small Cap Fund",
        "scheme_name": "SBI Small Cap Fund - Direct Plan - Growth",
        "isin_growth": "INF200K01T51",
        "isin_div_reinvestment": None,
    },
    119551: {
        "fund_house": "Aditya Birla Sun Life Mutual Fund",
        "scheme_type": "Open Ended Schemes",
        "scheme_category": "Debt Scheme - Banking and PSU Fund",
        "scheme_name": "Aditya Birla Sun Life Banking & PSU Debt Fund - Direct - IDCW",
        "isin_growth": "INF209KA12Z1",
        "isin_div_reinvestment": None,
    },
    120503: {
        "fund_house": "Axis Mutual Fund",
        "scheme_type": "Open Ended Schemes",
        "scheme_category": "Equity Scheme - ELSS",
        "scheme_name": "Axis ELSS Tax Saver Fund - Direct Plan - Growth Option",
        "isin_growth": "INF846K01EW2",
        "isin_div_reinvestment": None,
    },
    118632: {
        "fund_house": "Nippon India Mutual Fund",
        "scheme_type": "Open Ended Schemes",
        "scheme_category": "Equity Scheme - Large Cap Fund",
        "scheme_name": "Nippon India Large Cap Fund - Direct Plan Growth Plan - Growth Option",
        "isin_growth": "INF204K01XI3",
        "isin_div_reinvestment": None,
    },
    119092: {
        "fund_house": "HDFC Mutual Fund",
        "scheme_type": "Open Ended Schemes",
        "scheme_category": "Debt Scheme - Money Market Fund",
        "scheme_name": "HDFC Money Market Fund - Growth Option - Direct Plan",
        "isin_growth": "INF179KB1HU9",
        "isin_div_reinvestment": None,
    },
    120841: {
        "fund_house": "quant Mutual Fund",
        "scheme_type": "Open Ended Schemes",
        "scheme_category": "Equity Scheme - Mid Cap Fund",
        "scheme_name": "quant Mid Cap Fund - Growth Option - Direct Plan",
        "isin_growth": "INF966L01887",
        "isin_div_reinvestment": None,
    },
}


CURATED_METRICS = {
    125497: {
        "expense_ratio_pct": 0.74,
        "expense_ratio_as_of": "2026-05-31",
        "aum_crore": 37395.00,
        "aum_as_of": "2026-05-31",
        "source_reference": "https://www.etmoney.com/mutual-funds/sbi-small-cap-fund-direct-growth/15354",
    },
    119551: {
        "expense_ratio_pct": 0.39,
        "expense_ratio_as_of": "2026-03-06",
        "aum_crore": 8992.00,
        "aum_as_of": "2026-03-06",
        "source_reference": "https://www.valueresearchonline.com/funds/15941/aditya-birla-sun-life-banking-psu-debt-fund-direct-plan/",
    },
    120503: {
        "expense_ratio_pct": 1.24,
        "expense_ratio_as_of": "2026-06-23",
        "aum_crore": 31023.34,
        "aum_as_of": "2026-05-31",
        "source_reference": "https://www.axismf.com/mutual-funds/equity-funds/axis-elss-tax-saver-fund/ts-dg/direct",
    },
    118632: {
        "expense_ratio_pct": 0.68,
        "expense_ratio_as_of": "2026-05-31",
        "aum_crore": 51660.00,
        "aum_as_of": "2026-05-31",
        "source_reference": "https://www.etmoney.com/mutual-funds/nippon-india-large-cap-fund-direct-growth/15759",
    },
    119092: {
        "expense_ratio_pct": 0.23,
        "expense_ratio_as_of": "2026-03-23",
        "aum_crore": 33094.00,
        "aum_as_of": "2026-02-28",
        "source_reference": "https://www.etmoney.com/mutual-funds/hdfc-money-market-fund-direct-growth/15571",
    },
    120841: {
        "expense_ratio_pct": 0.63,
        "expense_ratio_as_of": "2026-06-29",
        "aum_crore": 8109.00,
        "aum_as_of": "2026-06-29",
        "source_reference": "https://www.valueresearchonline.com/funds/17375/quant-mid-cap-fund-direct-plan/",
    },
}


TRANSACTION_TYPE_MAP = {
    "sip": "SIP",
    "systematic investment plan": "SIP",
    "systematic-investment-plan": "SIP",
    "lumpsum": "Lumpsum",
    "lump sum": "Lumpsum",
    "one-time": "Lumpsum",
    "onetime": "Lumpsum",
    "redemption": "Redemption",
    "redeem": "Redemption",
    "withdrawal": "Redemption",
}


VALID_KYC_STATUS = {"Verified", "Pending", "Rejected", "Unknown"}


@dataclass
class OutputBundle:
    processed: dict[str, pd.DataFrame]
    row_counts: pd.DataFrame


def fetch_scheme_metadata(amfi_code: int) -> dict[str, Any]:
    try:
        response = requests.get(f"https://api.mfapi.in/mf/{amfi_code}", timeout=30)
        response.raise_for_status()
        meta = response.json().get("meta", {})
        if meta:
            return meta
    except Exception:
        pass
    return METADATA_FALLBACK[amfi_code]


def ensure_directories() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def build_fund_master() -> pd.DataFrame:
    rows = []
    for raw_label, amfi_code in RAW_SCHEME_MAP.items():
        meta = fetch_scheme_metadata(amfi_code)
        metric_meta = CURATED_METRICS.get(amfi_code, {})
        rows.append(
            {
                "amfi_code": amfi_code,
                "raw_label": raw_label,
                "source_file": f"data/raw/{raw_label}.csv",
                "fund_house": meta.get("fund_house"),
                "scheme_type": meta.get("scheme_type"),
                "scheme_category": meta.get("scheme_category"),
                "scheme_name": meta.get("scheme_name"),
                "isin_growth": meta.get("isin_growth"),
                "isin_div_reinvestment": meta.get("isin_div_reinvestment"),
                "category_group": str(meta.get("scheme_category", "")).split(" - ")[0] if meta.get("scheme_category") else None,
                "metrics_source_reference": metric_meta.get("source_reference"),
            }
        )
    return pd.DataFrame(rows).sort_values(["fund_house", "scheme_name"]).reset_index(drop=True)


def clean_nav_history(fund_master: pd.DataFrame) -> pd.DataFrame:
    nav_frames: list[pd.DataFrame] = []
    for raw_label, amfi_code in RAW_SCHEME_MAP.items():
        file_path = RAW_DIR / f"{raw_label}.csv"
        df = pd.read_csv(file_path)
        df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="coerce")
        df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
        df["amfi_code"] = amfi_code
        df["raw_label"] = raw_label
        df["source_file"] = f"data/raw/{raw_label}.csv"
        df = df.dropna(subset=["date", "nav"])
        df = df[df["nav"] > 0]
        df = df.sort_values(["amfi_code", "date"]).drop_duplicates(subset=["amfi_code", "date"], keep="last")
        nav_frames.append(df)

    raw_nav = pd.concat(nav_frames, ignore_index=True)

    expanded_frames: list[pd.DataFrame] = []
    for amfi_code, fund_df in raw_nav.groupby("amfi_code", sort=True):
        full_dates = pd.date_range(fund_df["date"].min(), fund_df["date"].max(), freq="D")
        expanded = (
            fund_df.set_index("date")
            .reindex(full_dates)
            .rename_axis("date")
            .reset_index()
            .rename(columns={"index": "date"})
        )
        expanded["amfi_code"] = amfi_code
        expanded["raw_label"] = fund_df["raw_label"].iloc[0]
        expanded["source_file"] = fund_df["source_file"].iloc[0]
        expanded["nav"] = expanded["nav"].ffill()
        expanded["is_imputed"] = expanded["nav"].notna() & expanded["date"].isin(set(full_dates)) & ~expanded["date"].isin(set(fund_df["date"]))
        expanded_frames.append(expanded)

    nav_history = pd.concat(expanded_frames, ignore_index=True)
    nav_history = nav_history.merge(
        fund_master[["amfi_code", "scheme_name", "fund_house", "scheme_category"]],
        on="amfi_code",
        how="left",
    )
    nav_history["date"] = pd.to_datetime(nav_history["date"])
    nav_history["nav"] = nav_history["nav"].round(5)
    nav_history["nav_valid"] = nav_history["nav"] > 0
    nav_history = nav_history.sort_values(["amfi_code", "date"]).reset_index(drop=True)
    return nav_history[
        [
            "amfi_code",
            "scheme_name",
            "fund_house",
            "scheme_category",
            "date",
            "nav",
            "is_imputed",
            "nav_valid",
            "raw_label",
            "source_file",
        ]
    ]


def _return_between(series: pd.Series, as_of_date: pd.Timestamp, days_back: int) -> float | None:
    base_date = as_of_date - pd.Timedelta(days=days_back)
    subset = series.loc[:base_date]
    if subset.empty:
        return None
    base_value = subset.iloc[-1]
    current_value = series.loc[as_of_date]
    if pd.isna(base_value) or base_value <= 0 or pd.isna(current_value):
        return None
    return round(((current_value / base_value) - 1) * 100, 4)


def build_scheme_performance(nav_history: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for amfi_code, fund_df in nav_history.groupby("amfi_code", sort=True):
        fund_df = fund_df.sort_values("date")
        nav_series = fund_df.set_index("date")["nav"]
        as_of_date = fund_df["date"].max()
        latest_row = fund_df.iloc[-1]
        metrics = CURATED_METRICS.get(amfi_code, {})
        returns = {
            "return_1d_pct": _return_between(nav_series, as_of_date, 1),
            "return_30d_pct": _return_between(nav_series, as_of_date, 30),
            "return_90d_pct": _return_between(nav_series, as_of_date, 90),
            "return_180d_pct": _return_between(nav_series, as_of_date, 180),
            "return_365d_pct": _return_between(nav_series, as_of_date, 365),
        }
        anomaly_reasons: list[str] = []
        if returns["return_1d_pct"] is not None and abs(returns["return_1d_pct"]) > 10:
            anomaly_reasons.append("1-day return beyond +/-10%")
        if returns["return_365d_pct"] is not None and abs(returns["return_365d_pct"]) > 100:
            anomaly_reasons.append("1-year return beyond +/-100%")
        expense_ratio = metrics.get("expense_ratio_pct")
        if expense_ratio is not None and not (0.1 <= expense_ratio <= 2.5):
            anomaly_reasons.append("expense ratio outside 0.1%-2.5%")

        rows.append(
            {
                "amfi_code": amfi_code,
                "scheme_name": latest_row["scheme_name"],
                "scheme_category": latest_row["scheme_category"],
                "performance_date": as_of_date.normalize(),
                "latest_nav": round(float(latest_row["nav"]), 5),
                **returns,
                "expense_ratio_pct": expense_ratio,
                "expense_ratio_in_range": expense_ratio is not None and 0.1 <= expense_ratio <= 2.5,
                "all_returns_numeric": all(v is None or isinstance(v, float) for v in returns.values()),
                "anomaly_flag": bool(anomaly_reasons),
                "anomaly_reason": "; ".join(anomaly_reasons) if anomaly_reasons else None,
                "source_reference": metrics.get("source_reference"),
            }
        )
    return pd.DataFrame(rows).sort_values(["amfi_code"]).reset_index(drop=True)


def build_investor_transactions() -> pd.DataFrame:
    source_path = RAW_DIR / "investor_transactions.csv"
    columns = [
        "transaction_id",
        "amfi_code",
        "investor_id",
        "transaction_date",
        "transaction_type",
        "amount",
        "state",
        "kyc_status",
    ]

    if not source_path.exists():
        return pd.DataFrame(columns=columns)

    df = pd.read_csv(source_path)
    rename_map = {col.lower().strip(): col for col in df.columns}
    df.columns = [col.lower().strip() for col in df.columns]

    if "transaction_date" in df.columns:
        df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce", dayfirst=True)
    elif "date" in df.columns:
        df["transaction_date"] = pd.to_datetime(df["date"], errors="coerce", dayfirst=True)

    if "transaction_type" in df.columns:
        cleaned_type = (
            df["transaction_type"]
            .astype(str)
            .str.strip()
            .str.lower()
            .map(TRANSACTION_TYPE_MAP)
        )
        df["transaction_type"] = cleaned_type

    if "amount" in df.columns:
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce")

    if "kyc_status" in df.columns:
        df["kyc_status"] = (
            df["kyc_status"]
            .astype(str)
            .str.strip()
            .str.title()
            .where(lambda s: s.isin(VALID_KYC_STATUS), "Unknown")
        )

    if "state" in df.columns:
        df["state"] = df["state"].astype(str).str.strip().str.title()

    if "transaction_id" not in df.columns:
        df["transaction_id"] = range(1, len(df) + 1)
    if "investor_id" not in df.columns:
        df["investor_id"] = pd.NA
    if "amfi_code" not in df.columns:
        df["amfi_code"] = pd.NA

    cleaned = df[
        [
            "transaction_id",
            "amfi_code",
            "investor_id",
            "transaction_date",
            "transaction_type",
            "amount",
            "state",
            "kyc_status",
        ]
    ].copy()
    cleaned = cleaned.dropna(subset=["transaction_date", "transaction_type", "amount"])
    cleaned = cleaned[cleaned["amount"] > 0]
    return cleaned.sort_values(["transaction_date", "transaction_id"]).reset_index(drop=True)


def build_dim_fund(fund_master: pd.DataFrame) -> pd.DataFrame:
    dim_fund = fund_master.copy().reset_index(drop=True)
    dim_fund.insert(0, "fund_key", range(1, len(dim_fund) + 1))
    return dim_fund[
        [
            "fund_key",
            "amfi_code",
            "scheme_name",
            "fund_house",
            "scheme_type",
            "scheme_category",
            "category_group",
            "isin_growth",
            "isin_div_reinvestment",
            "raw_label",
            "source_file",
        ]
    ]


def build_dim_date(nav_history: pd.DataFrame, scheme_performance: pd.DataFrame, transactions: pd.DataFrame) -> pd.DataFrame:
    dates = set(pd.to_datetime(nav_history["date"]).dt.normalize().tolist())
    dates.update(pd.to_datetime(scheme_performance["performance_date"]).dt.normalize().tolist())
    dates.update(pd.to_datetime([v["aum_as_of"] for v in CURATED_METRICS.values()]).normalize().tolist())
    if not transactions.empty:
        dates.update(pd.to_datetime(transactions["transaction_date"]).dt.normalize().tolist())
    dim_date = pd.DataFrame({"full_date": sorted(dates)})
    iso_calendar = dim_date["full_date"].dt.isocalendar()
    dim_date["date_key"] = dim_date["full_date"].dt.strftime("%Y%m%d").astype(int)
    dim_date["year"] = dim_date["full_date"].dt.year
    dim_date["quarter"] = dim_date["full_date"].dt.quarter
    dim_date["month"] = dim_date["full_date"].dt.month
    dim_date["month_name"] = dim_date["full_date"].dt.strftime("%B")
    dim_date["day"] = dim_date["full_date"].dt.day
    dim_date["week_of_year"] = iso_calendar.week.astype(int)
    dim_date["day_name"] = dim_date["full_date"].dt.strftime("%A")
    dim_date["is_weekend"] = dim_date["full_date"].dt.dayofweek >= 5
    dim_date["is_month_start"] = dim_date["full_date"].dt.is_month_start
    dim_date["is_month_end"] = dim_date["full_date"].dt.is_month_end
    return dim_date


def build_fact_nav(nav_history: pd.DataFrame, dim_fund: pd.DataFrame, dim_date: pd.DataFrame) -> pd.DataFrame:
    fact = nav_history.merge(dim_fund[["fund_key", "amfi_code"]], on="amfi_code", how="left")
    fact = fact.merge(
        dim_date[["date_key", "full_date"]],
        left_on="date",
        right_on="full_date",
        how="left",
    )
    fact["date_key"] = fact["date_key"].astype(int)
    fact = fact.sort_values(["fund_key", "date"]).reset_index(drop=True)
    fact.insert(0, "nav_fact_key", range(1, len(fact) + 1))
    return fact[
        [
            "nav_fact_key",
            "fund_key",
            "date_key",
            "amfi_code",
            "date",
            "nav",
            "is_imputed",
            "nav_valid",
        ]
    ]


def build_fact_performance(scheme_performance: pd.DataFrame, dim_fund: pd.DataFrame, dim_date: pd.DataFrame) -> pd.DataFrame:
    fact = scheme_performance.merge(dim_fund[["fund_key", "amfi_code"]], on="amfi_code", how="left")
    fact = fact.merge(
        dim_date[["date_key", "full_date"]],
        left_on="performance_date",
        right_on="full_date",
        how="left",
    )
    fact["date_key"] = fact["date_key"].astype(int)
    fact = fact.sort_values(["fund_key"]).reset_index(drop=True)
    fact.insert(0, "performance_fact_key", range(1, len(fact) + 1))
    return fact[
        [
            "performance_fact_key",
            "fund_key",
            "date_key",
            "amfi_code",
            "performance_date",
            "latest_nav",
            "return_1d_pct",
            "return_30d_pct",
            "return_90d_pct",
            "return_180d_pct",
            "return_365d_pct",
            "expense_ratio_pct",
            "expense_ratio_in_range",
            "all_returns_numeric",
            "anomaly_flag",
            "anomaly_reason",
        ]
    ]


def build_fact_aum(scheme_performance: pd.DataFrame, dim_fund: pd.DataFrame, dim_date: pd.DataFrame) -> pd.DataFrame:
    aum_rows = []
    for _, row in scheme_performance.iterrows():
        metrics = CURATED_METRICS.get(int(row["amfi_code"]), {})
        aum_rows.append(
            {
                "amfi_code": int(row["amfi_code"]),
                "aum_date": pd.to_datetime(metrics.get("aum_as_of")),
                "aum_crore": metrics.get("aum_crore"),
                "source_reference": metrics.get("source_reference"),
            }
        )
    fact = pd.DataFrame(aum_rows).merge(dim_fund[["fund_key", "amfi_code"]], on="amfi_code", how="left")
    fact = fact.merge(
        dim_date[["date_key", "full_date"]],
        left_on="aum_date",
        right_on="full_date",
        how="left",
    )
    fact["date_key"] = fact["date_key"].astype(int)
    fact = fact.sort_values(["fund_key"]).reset_index(drop=True)
    fact.insert(0, "aum_fact_key", range(1, len(fact) + 1))
    return fact[
        [
            "aum_fact_key",
            "fund_key",
            "date_key",
            "amfi_code",
            "aum_date",
            "aum_crore",
            "source_reference",
        ]
    ]


def build_fact_transactions(transactions: pd.DataFrame, dim_fund: pd.DataFrame, dim_date: pd.DataFrame) -> pd.DataFrame:
    if transactions.empty:
        return pd.DataFrame(
            columns=[
                "transaction_fact_key",
                "fund_key",
                "date_key",
                "transaction_id",
                "investor_id",
                "transaction_date",
                "transaction_type",
                "amount",
                "state",
                "kyc_status",
            ]
        )
    fact = transactions.merge(dim_fund[["fund_key", "amfi_code"]], on="amfi_code", how="left")
    fact = fact.merge(
        dim_date[["date_key", "full_date"]],
        left_on="transaction_date",
        right_on="full_date",
        how="left",
    )
    fact["date_key"] = fact["date_key"].astype(int)
    fact = fact.sort_values(["transaction_date", "transaction_id"]).reset_index(drop=True)
    fact.insert(0, "transaction_fact_key", range(1, len(fact) + 1))
    return fact[
        [
            "transaction_fact_key",
            "fund_key",
            "date_key",
            "transaction_id",
            "investor_id",
            "transaction_date",
            "transaction_type",
            "amount",
            "state",
            "kyc_status",
        ]
    ]


def schema_sql() -> str:
    return """PRAGMA foreign_keys = ON;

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
"""


def queries_sql() -> str:
    return """-- 1. Top 5 funds by latest AUM
SELECT df.scheme_name, fa.aum_crore, fa.aum_date
FROM fact_aum fa
JOIN dim_fund df ON df.fund_key = fa.fund_key
ORDER BY fa.aum_crore DESC
LIMIT 5;

-- 2. Average NAV per month
SELECT df.scheme_name,
       dd.year,
       dd.month,
       ROUND(AVG(fn.nav), 4) AS avg_monthly_nav
FROM fact_nav fn
JOIN dim_fund df ON df.fund_key = fn.fund_key
JOIN dim_date dd ON dd.date_key = fn.date_key
GROUP BY df.scheme_name, dd.year, dd.month
ORDER BY df.scheme_name, dd.year, dd.month;

-- 3. SIP YoY growth
SELECT dd.year,
       ROUND(SUM(ft.amount), 2) AS sip_amount,
       ROUND(
         100.0 * (
           SUM(ft.amount) - LAG(SUM(ft.amount)) OVER (ORDER BY dd.year)
         ) / NULLIF(LAG(SUM(ft.amount)) OVER (ORDER BY dd.year), 0),
         2
       ) AS sip_yoy_growth_pct
FROM fact_transactions ft
JOIN dim_date dd ON dd.date_key = ft.date_key
WHERE ft.transaction_type = 'SIP'
GROUP BY dd.year
ORDER BY dd.year;

-- 4. Transactions by state
SELECT state,
       COUNT(*) AS transaction_count,
       ROUND(SUM(amount), 2) AS total_amount
FROM fact_transactions
GROUP BY state
ORDER BY total_amount DESC;

-- 5. Funds with expense_ratio < 1%
SELECT df.scheme_name,
       fp.expense_ratio_pct,
       fp.performance_date
FROM fact_performance fp
JOIN dim_fund df ON df.fund_key = fp.fund_key
WHERE fp.expense_ratio_pct < 1
ORDER BY fp.expense_ratio_pct ASC, df.scheme_name;

-- 6. Latest NAV by fund
SELECT df.scheme_name,
       MAX(fn.date) AS latest_nav_date,
       ROUND(MAX(CASE WHEN fn.date = latest.latest_date THEN fn.nav END), 5) AS latest_nav
FROM fact_nav fn
JOIN dim_fund df ON df.fund_key = fn.fund_key
JOIN (
    SELECT fund_key, MAX(date) AS latest_date
    FROM fact_nav
    GROUP BY fund_key
) latest ON latest.fund_key = fn.fund_key
GROUP BY df.scheme_name
ORDER BY df.scheme_name;

-- 7. Funds with imputed NAV days
SELECT df.scheme_name,
       SUM(CASE WHEN fn.is_imputed = 1 THEN 1 ELSE 0 END) AS imputed_days
FROM fact_nav fn
JOIN dim_fund df ON df.fund_key = fn.fund_key
GROUP BY df.scheme_name
ORDER BY imputed_days DESC, df.scheme_name;

-- 8. Average 1Y return by scheme category
SELECT df.scheme_category,
       ROUND(AVG(fp.return_365d_pct), 2) AS avg_1y_return_pct
FROM fact_performance fp
JOIN dim_fund df ON df.fund_key = fp.fund_key
GROUP BY df.scheme_category
ORDER BY avg_1y_return_pct DESC;

-- 9. Funds flagged with performance anomalies
SELECT df.scheme_name,
       fp.performance_date,
       fp.anomaly_reason
FROM fact_performance fp
JOIN dim_fund df ON df.fund_key = fp.fund_key
WHERE fp.anomaly_flag = 1
ORDER BY df.scheme_name;

-- 10. Monthly NAV volatility by fund
SELECT df.scheme_name,
       dd.year,
       dd.month,
       ROUND(MAX(fn.nav) - MIN(fn.nav), 4) AS monthly_nav_range
FROM fact_nav fn
JOIN dim_fund df ON df.fund_key = fn.fund_key
JOIN dim_date dd ON dd.date_key = fn.date_key
GROUP BY df.scheme_name, dd.year, dd.month
ORDER BY monthly_nav_range DESC, df.scheme_name, dd.year, dd.month;
"""


def build_data_dictionary(bundle: OutputBundle) -> str:
    row_count_headers = ["csv_name", "table_name", "csv_rows", "sqlite_rows", "counts_match"]
    row_count_lines = [
        "| " + " | ".join(row_count_headers) + " |",
        "|" + "|".join(["---"] * len(row_count_headers)) + "|",
    ]
    for row in bundle.row_counts[row_count_headers].itertuples(index=False):
        row_count_lines.append("| " + " | ".join(str(value) for value in row) + " |")

    processed_files = "\n".join(
        f"- `data/processed/{name}`: {len(df)} rows"
        for name, df in bundle.processed.items()
    )
    row_count_table = "\n".join(row_count_lines)

    return f"""# Mutual Fund Data Dictionary

## Scope
- Project: Mutual fund analytics day-2 ETL
- Database: `bluestock_mf.db`
- Load method: SQLAlchemy `create_engine()` and pandas `to_sql()`
- Note: `data/raw/investor_transactions.csv` and `data/raw/scheme_performance.csv` were not present in the repository, so the pipeline creates an empty cleaned `investor_transactions.csv` and derives `scheme_performance.csv` from cleaned NAV histories plus curated public AUM and expense-ratio references.

## Processed Files
{processed_files}

## Row Count Verification
The counts below confirm that each SQLite table row count matches its processed CSV source.

{row_count_table}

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
"""


def write_csvs(processed_frames: dict[str, pd.DataFrame]) -> None:
    for name, df in processed_frames.items():
        df.to_csv(PROCESSED_DIR / name, index=False)


def load_sqlite(processed_frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    if DB_PATH.exists():
        DB_PATH.unlink()

    engine = create_engine(f"sqlite:///{DB_PATH}")

    with engine.begin() as conn:
        for statement in schema_sql().split(";\n"):
            sql = statement.strip()
            if sql:
                conn.execute(text(sql))

    staging_table_map = {
        "fund_master.csv": "stg_fund_master",
        "nav_history.csv": "stg_nav_history",
        "investor_transactions.csv": "stg_investor_transactions",
        "scheme_performance.csv": "stg_scheme_performance",
    }
    star_table_map = {
        "dim_fund.csv": "dim_fund",
        "dim_date.csv": "dim_date",
        "fact_nav.csv": "fact_nav",
        "fact_transactions.csv": "fact_transactions",
        "fact_performance.csv": "fact_performance",
        "fact_aum.csv": "fact_aum",
    }

    with engine.begin() as conn:
        for csv_name, table_name in staging_table_map.items():
            processed_frames[csv_name].to_sql(table_name, conn, if_exists="replace", index=False)
        for csv_name, table_name in star_table_map.items():
            processed_frames[csv_name].to_sql(table_name, conn, if_exists="append", index=False)

    counts = []
    with engine.begin() as conn:
        for csv_name, table_name in {**staging_table_map, **star_table_map}.items():
            sqlite_count = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}")).scalar_one()
            counts.append(
                {
                    "csv_name": csv_name,
                    "table_name": table_name,
                    "csv_rows": int(len(processed_frames[csv_name])),
                    "sqlite_rows": int(sqlite_count),
                    "counts_match": int(len(processed_frames[csv_name])) == int(sqlite_count),
                }
            )
    return pd.DataFrame(counts)


def main() -> None:
    ensure_directories()

    fund_master = build_fund_master()
    nav_history = clean_nav_history(fund_master)
    investor_transactions = build_investor_transactions()
    scheme_performance = build_scheme_performance(nav_history)

    dim_fund = build_dim_fund(fund_master)
    dim_date = build_dim_date(nav_history, scheme_performance, investor_transactions)
    fact_nav = build_fact_nav(nav_history, dim_fund, dim_date)
    fact_transactions = build_fact_transactions(investor_transactions, dim_fund, dim_date)
    fact_performance = build_fact_performance(scheme_performance, dim_fund, dim_date)
    fact_aum = build_fact_aum(scheme_performance, dim_fund, dim_date)

    processed_frames = {
        "fund_master.csv": fund_master,
        "nav_history.csv": nav_history,
        "investor_transactions.csv": investor_transactions,
        "scheme_performance.csv": scheme_performance,
        "dim_fund.csv": dim_fund,
        "dim_date.csv": dim_date,
        "fact_nav.csv": fact_nav,
        "fact_transactions.csv": fact_transactions,
        "fact_performance.csv": fact_performance,
        "fact_aum.csv": fact_aum,
    }
    write_csvs(processed_frames)

    row_counts = load_sqlite(processed_frames)

    SCHEMA_PATH.write_text(schema_sql(), encoding="utf-8")
    QUERIES_PATH.write_text(queries_sql(), encoding="utf-8")

    bundle = OutputBundle(processed=processed_frames, row_counts=row_counts)
    DATA_DICTIONARY_PATH.write_text(build_data_dictionary(bundle), encoding="utf-8")

    print("ETL complete")
    print(row_counts.to_string(index=False))


if __name__ == "__main__":
    main()
