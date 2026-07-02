from pathlib import Path
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

funds = {
    "HDFC_TOP100": 125497,
    "SBI_BLUECHIP": 119551,
    "ICICI_BLUECHIP": 120503,
    "NIPPON_LARGECAP": 118632,
    "AXIS_BLUECHIP": 119092,
    "KOTAK_BLUECHIP": 120841,
}

for fund_name, scheme_code in funds.items():
    url = f"https://api.mfapi.in/mf/{scheme_code}"
    response = requests.get(url, timeout=30)
    response.raise_for_status()

    payload = response.json()
    data = payload.get("data", [])
    if not data:
        raise ValueError(f"No NAV history returned for scheme {scheme_code}")

    df = pd.DataFrame(data)
    if "date" in df.columns and "nav" in df.columns:
        df = df[["date", "nav"]].copy()
        df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
        df = df.dropna(subset=["nav"])
    else:
        raise ValueError(f"Unexpected API payload structure for scheme {scheme_code}")

    filename = RAW_DIR / f"{fund_name}.csv"
    df.to_csv(filename, index=False)
    print(f"Saved {fund_name}: {filename} with {len(df)} rows")