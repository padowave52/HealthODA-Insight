from pathlib import Path
import pandas as pd
import numpy as np

INTERIM_DIR = Path("data/interim")
PROCESSED_DIR = Path("data/processed")
EXTERNAL_DIR = Path("data/external")
OUTPUT_TABLE_DIR = Path("outputs/tables")
OUTPUT_TABLE_DIR.mkdir(parents=True, exist_ok=True)

ALIAS_TO_WB = {
    "Congo (Democratic Republic of the)": "Congo, Dem. Rep.",
    "Congo (Republic of the)": "Congo, Rep.",
    "Yemen": "Yemen, Rep.",
    "Egypt": "Egypt, Arab Rep.",
    "Kyrgyzstan": "Kyrgyz Republic",
    "Laos": "Lao PDR",
    "Syria": "Syrian Arab Republic",
    "Gambia": "Gambia, The",
    "Venezuela": "Venezuela, RB",
    "Iran": "Iran, Islamic Rep.",
}

INDICATOR_DIRECTION = {
    "life_expectancy": "increase_good",
    "dpt_immunization": "increase_good",
    "measles_immunization": "increase_good",
    "infant_mortality": "decrease_good",
    "under5_mortality": "decrease_good",
    "maternal_mortality": "decrease_good",
    "tb_incidence": "decrease_good",
    "physicians_per_1000": "increase_good",
    "nurses_midwives_per_1000": "increase_good",
    "hospital_beds_per_1000": "increase_good",
    "health_expenditure_pc": "increase_good",
}

def norm_name(x):
    return str(x).strip().lower().replace("&", "and")

def main():
    project_path = INTERIM_DIR / "koica_health_oda_projects.csv"
    score_path = PROCESSED_DIR / "country_health_oda_scores.csv"
    wb_long_path = EXTERNAL_DIR / "worldbank_health_indicators_long.csv"

    if not project_path.exists():
        raise FileNotFoundError("data/interim/koica_health_oda_projects.csv가 없습니다.")
    if not score_path.exists():
        raise FileNotFoundError("data/processed/country_health_oda_scores.csv가 없습니다.")
    if not wb_long_path.exists():
        raise FileNotFoundError("data/external/worldbank_health_indicators_long.csv가 없습니다. 먼저 10_download_worldbank_health.py를 실행하세요.")

    projects = pd.read_csv(project_path, encoding="utf-8-sig")
    scores = pd.read_csv(score_path, encoding="utf-8-sig")
    wb = pd.read_csv(wb_long_path, encoding="utf-8-sig")

    if "보고연도" not in projects.columns or "수원국" not in projects.columns:
        raise ValueError("koica_health_oda_projects.csv에 보고연도/수원국 컬럼이 필요합니다.")

    # Korean country -> WB country name
    country_map = scores[["country", "국가명(WB)"]].drop_duplicates()
    country_map["wb_merge_name"] = country_map["국가명(WB)"].map(lambda x: ALIAS_TO_WB.get(str(x).strip(), str(x).strip()))
    projects = projects.merge(country_map, left_on="수원국", right_on="country", how="left")
    projects["project_year"] = pd.to_numeric(projects["보고연도"], errors="coerce")

    wb = wb.dropna(subset=["value"]).copy()
    wb["year"] = pd.to_numeric(wb["year"], errors="coerce")
    wb["value"] = pd.to_numeric(wb["value"], errors="coerce")
    wb["_key"] = wb["country_name_wb"].map(norm_name)
    projects["_key"] = projects["wb_merge_name"].map(norm_name)

    results = []
    # Aggregate project events by country-year to avoid duplicate inflation
    events = projects.dropna(subset=["project_year", "_key"]).groupby(["수원국", "wb_merge_name", "_key", "project_year"]).size().reset_index(name="project_count")

    for _, ev in events.iterrows():
        ckey = ev["_key"]
        year = int(ev["project_year"])
        country_ko = ev["수원국"]
        wb_name = ev["wb_merge_name"]

        wbc = wb[wb["_key"] == ckey]
        if wbc.empty:
            continue

        for indicator, direction in INDICATOR_DIRECTION.items():
            g = wbc[wbc["indicator_label"] == indicator]
            if g.empty:
                continue

            before = g[(g["year"] >= year - 3) & (g["year"] <= year - 1)]["value"].mean()
            after = g[(g["year"] >= year + 1) & (g["year"] <= year + 3)]["value"].mean()

            if pd.isna(before) or pd.isna(after):
                continue

            raw_change = after - before
            if direction == "decrease_good":
                improvement = before - after
            else:
                improvement = after - before

            pct_change = (raw_change / before * 100) if before != 0 else np.nan
            results.append({
                "country": country_ko,
                "country_name_wb": wb_name,
                "project_year": year,
                "project_count": ev["project_count"],
                "indicator": indicator,
                "direction": direction,
                "before_mean_t_minus_3_to_1": before,
                "after_mean_t_plus_1_to_3": after,
                "raw_change_after_minus_before": raw_change,
                "pct_change_after_vs_before": pct_change,
                "improvement_direction_value": improvement,
                "improved": improvement > 0,
            })

    res = pd.DataFrame(results)
    out_path = OUTPUT_TABLE_DIR / "exploratory_before_after_effects.csv"
    res.to_csv(out_path, index=False, encoding="utf-8-sig")

    if not res.empty:
        summary = (
            res.groupby("indicator")
            .agg(
                n_events=("indicator", "count"),
                improved_rate=("improved", "mean"),
                mean_improvement=("improvement_direction_value", "mean"),
                median_improvement=("improvement_direction_value", "median"),
            )
            .reset_index()
            .sort_values("improved_rate", ascending=False)
        )
        summary["improved_rate"] = summary["improved_rate"] * 100
        summary_path = OUTPUT_TABLE_DIR / "exploratory_effect_summary_by_indicator.csv"
        summary.to_csv(summary_path, index=False, encoding="utf-8-sig")

        examples = res.sort_values("improvement_direction_value", ascending=False).head(50)
        examples_path = OUTPUT_TABLE_DIR / "top_before_after_improvement_examples.csv"
        examples.to_csv(examples_path, index=False, encoding="utf-8-sig")
    else:
        summary_path = OUTPUT_TABLE_DIR / "exploratory_effect_summary_by_indicator.csv"
        pd.DataFrame().to_csv(summary_path, index=False, encoding="utf-8-sig")

    print("사업 전후 탐색적 효과검증 완료")
    print(f"- {out_path}")
    print(f"- {summary_path}")
    print("주의: 단순 전후 비교이며 인과효과를 의미하지 않습니다.")

if __name__ == "__main__":
    main()
