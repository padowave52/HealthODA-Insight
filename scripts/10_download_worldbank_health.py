from pathlib import Path
import json
import time
import urllib.parse
import urllib.request
import pandas as pd

EXTERNAL_DIR = Path("data/external")
EXTERNAL_DIR.mkdir(parents=True, exist_ok=True)

# World Bank WDI indicators for the enhanced HealthODA model.
# These cover maternal/child health, health resources, immunization, and infectious disease burden.
INDICATORS = {
    "life_expectancy": "SP.DYN.LE00.IN",
    "infant_mortality": "SP.DYN.IMRT.IN",
    "under5_mortality": "SH.DYN.MORT",
    "maternal_mortality": "SH.STA.MMRT",
    "physicians_per_1000": "SH.MED.PHYS.ZS",
    "nurses_midwives_per_1000": "SH.MED.NUMW.P3",
    "hospital_beds_per_1000": "SH.MED.BEDS.ZS",
    "dpt_immunization": "SH.IMM.IDPT",
    "measles_immunization": "SH.IMM.MEAS",
    "tb_incidence": "SH.TBS.INCD",
    "health_expenditure_pc": "SH.XPD.CHEX.PC.CD",
}

def fetch_indicator(indicator_code: str, start_year=2010, end_year=2023):
    params = {
        "format": "json",
        "per_page": 20000,
        "date": f"{start_year}:{end_year}",
    }
    url = (
        f"https://api.worldbank.org/v2/country/all/indicator/{indicator_code}"
        + "?"
        + urllib.parse.urlencode(params)
    )

    with urllib.request.urlopen(url, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if not isinstance(data, list) or len(data) < 2:
        return []

    return data[1]

def main():
    all_rows = []

    for label, code in INDICATORS.items():
        print(f"Downloading {label} ({code})...")
        try:
            rows = fetch_indicator(code)
        except Exception as e:
            print(f"  실패: {label} / {e}")
            continue

        for r in rows:
            if not r:
                continue

            country_info = r.get("country") or {}
            all_rows.append({
                "indicator_label": label,
                "indicator_code": code,
                "country_name_wb": country_info.get("value"),
                "country_id": country_info.get("id"),
                "countryiso3code": r.get("countryiso3code"),
                "year": int(r.get("date")) if str(r.get("date", "")).isdigit() else r.get("date"),
                "value": r.get("value"),
            })

        time.sleep(0.2)

    long_df = pd.DataFrame(all_rows)
    long_path = EXTERNAL_DIR / "worldbank_health_indicators_long.csv"
    long_df.to_csv(long_path, index=False, encoding="utf-8-sig")

    # Wide format by country-year
    wide = (
        long_df
        .pivot_table(
            index=["country_name_wb", "country_id", "countryiso3code", "year"],
            columns="indicator_label",
            values="value",
            aggfunc="first"
        )
        .reset_index()
    )
    wide.columns.name = None
    wide_path = EXTERNAL_DIR / "worldbank_health_indicators_wide.csv"
    wide.to_csv(wide_path, index=False, encoding="utf-8-sig")

    # Latest available value by country and indicator
    latest_rows = []
    for (country, iso, label), g in long_df.dropna(subset=["value"]).groupby(["country_name_wb", "countryiso3code", "indicator_label"]):
        g2 = g.sort_values("year", ascending=False)
        r = g2.iloc[0]
        latest_rows.append({
            "country_name_wb": country,
            "countryiso3code": iso,
            "indicator_label": label,
            "latest_year": r["year"],
            "latest_value": r["value"],
        })
    latest_long = pd.DataFrame(latest_rows)

    latest_wide = latest_long.pivot_table(
        index=["country_name_wb", "countryiso3code"],
        columns="indicator_label",
        values="latest_value",
        aggfunc="first"
    ).reset_index()
    latest_wide.columns.name = None

    # Add year columns too
    latest_years = latest_long.pivot_table(
        index=["country_name_wb", "countryiso3code"],
        columns="indicator_label",
        values="latest_year",
        aggfunc="first"
    ).reset_index()
    latest_years.columns = [
        c if c in ["country_name_wb", "countryiso3code"] else f"{c}_year"
        for c in latest_years.columns
    ]

    latest = latest_wide.merge(latest_years, on=["country_name_wb", "countryiso3code"], how="left")
    latest_path = EXTERNAL_DIR / "worldbank_health_indicators_latest.csv"
    latest.to_csv(latest_path, index=False, encoding="utf-8-sig")

    print("World Bank 보건지표 다운로드 완료")
    print(f"- {long_path}")
    print(f"- {wide_path}")
    print(f"- {latest_path}")
    print(f"총 행 수(long): {len(long_df):,}")

if __name__ == "__main__":
    main()
