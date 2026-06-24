import requests
import pandas as pd

funds = {
    "HDFC_TOP100":125497,
    "SBI_BLUECHIP":119551,
    "ICICI_BLUECHIP":120503,
    "NIPPON_LARGECAP":118632,
    "AXIS_BLUECHIP":119092,
    "KOTAK_BLUECHIP":120841
}

for fund_name, scheme_code in funds.items():

    url = f"https://api.mfapi.in/mf/{scheme_code}"

    response = requests.get(url)

    data = response.json()

    df = pd.DataFrame(data["data"])

    filename = f"data/raw/{fund_name}.csv"

    df.to_csv(filename,index=False)

    print(f"{fund_name} Saved")