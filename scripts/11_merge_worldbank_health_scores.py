from pathlib import Path
import pandas as pd
import numpy as np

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
    "Micronesia": "Micronesia, Fed. Sts.",
    "Venezuela": "Venezuela, RB",
    "Iran": "Iran, Islamic Rep.",
    "Tanzania": "Tanzania",
    "Cote d'Ivoire": "Cote d'Ivoire",
    "Ivory Coast": "Cote d'Ivoire",
    "Slovakia": "Slovak Republic",
    "North Macedonia": "North Macedonia",
}

def norm_name(x):
    return str(x).strip().lower().replace("&", "and")

def minmax_high(s):
    s = pd.to_numeric(s, errors="coerce")
    if s.notna().sum() < 2 or s.max() == s.min():
        return pd.Series(np.nan, index=s.index)
    return (s - s.min()) / (s.max() - s.min()) * 100

def minmax_low(s):
    s = pd.to_numeric(s, errors="coerce")
    if s.notna().sum() < 2 or s.max() == s.min():
        return pd.Series(np.nan, index=s.index)
    return (s.max() - s) / (s.max() - s.min()) * 100

def choose_recommendation(row):
    # A simple transparent rule, now using real health indicators.
    maternal = row.get("maternal_mortality", np.nan)
    infant = row.get("infant_mortality", np.nan)
    tb = row.get("tb_incidence", np.nan)
    dpt = row.get("dpt_immunization", np.nan)
    beds = row.get("hospital_beds_per_1000", np.nan)
    doctors = row.get("physicians_per_1000", np.nan)
    health_need = row.get("health_need_score", np.nan)
    gap = row.get("enhanced_gap_score", np.nan)

    if pd.notna(maternal) and pd.notna(infant) and maternal >= 300 and infant >= 35:
        return "모자보건·아동건강 디지털 모니터링"
    if pd.notna(tb) and tb >= 150:
        return "감염병 대응·결핵 관리 대시보드"
    if pd.notna(dpt) and dpt < 80:
        return "예방접종 추적·지역보건 알림 시스템"
    if (pd.notna(beds) and beds < 1.0) or (pd.notna(doctors) and doctors < 0.5):
        return "의료인프라·의료인력 역량강화"
    if pd.notna(gap) and gap >= 70:
        return "보건의료 ODA 우선 파일럿 사업"
    if pd.notna(health_need) and health_need >= 60:
        return "보건의료 서비스 접근성 개선"
    return "기존 보건사업 성과 모니터링"

def reason_text(row):
    items = []
    for label, col, suffix in [
        ("산모사망률", "maternal_mortality", ""),
        ("영아사망률", "infant_mortality", ""),
        ("기대수명", "life_expectancy", "세"),
        ("의사 수", "physicians_per_1000", "/1천명"),
        ("병상 수", "hospital_beds_per_1000", "/1천명"),
        ("DPT 예방접종률", "dpt_immunization", "%"),
        ("결핵 발생률", "tb_incidence", ""),
        ("보건수요 점수", "health_need_score", ""),
        ("수요-지원 불균형 점수", "enhanced_gap_score", ""),
    ]:
        v = row.get(col, np.nan)
        if pd.notna(v):
            try:
                items.append(f"{label} {float(v):.1f}{suffix}")
            except Exception:
                items.append(f"{label} {v}{suffix}")
    return " / ".join(items)

def main():
    score_path = PROCESSED_DIR / "country_health_oda_scores.csv"
    wb_path = EXTERNAL_DIR / "worldbank_health_indicators_latest.csv"

    if not score_path.exists():
        raise FileNotFoundError("data/processed/country_health_oda_scores.csv가 없습니다.")
    if not wb_path.exists():
        raise FileNotFoundError("data/external/worldbank_health_indicators_latest.csv가 없습니다. 먼저 10_download_worldbank_health.py를 실행하세요.")

    scores = pd.read_csv(score_path, encoding="utf-8-sig")
    wb = pd.read_csv(wb_path, encoding="utf-8-sig")

    scores["wb_merge_name"] = scores["국가명(WB)"].fillna(scores["country"]).map(lambda x: ALIAS_TO_WB.get(str(x).strip(), str(x).strip()))
    scores["_key"] = scores["wb_merge_name"].map(norm_name)
    wb["_key"] = wb["country_name_wb"].map(norm_name)

    merged = scores.merge(wb, on="_key", how="left", suffixes=("", "_wb"))

    unmatched = merged[merged["country_name_wb"].isna()][["country", "국가명(WB)", "wb_merge_name"]].drop_duplicates()
    unmatched.to_csv(OUTPUT_TABLE_DIR / "unmatched_worldbank_countries.csv", index=False, encoding="utf-8-sig")

    # Health need score:
    # Higher is worse for mortality/TB; lower is worse for life expectancy/resources/immunization.
    parts = []
    high_risk_cols = ["infant_mortality", "under5_mortality", "maternal_mortality", "tb_incidence"]
    low_risk_cols = ["life_expectancy", "physicians_per_1000", "nurses_midwives_per_1000", "hospital_beds_per_1000", "dpt_immunization", "measles_immunization", "health_expenditure_pc"]

    for c in high_risk_cols:
        if c in merged.columns:
            parts.append(minmax_high(merged[c]))
    for c in low_risk_cols:
        if c in merged.columns:
            parts.append(minmax_low(merged[c]))

    if parts:
        merged["health_need_score"] = pd.concat(parts, axis=1).mean(axis=1)
    else:
        merged["health_need_score"] = np.nan

    if "vulnerability_score" not in merged.columns:
        merged["vulnerability_score"] = np.nan
    if "koica_health_support_score" not in merged.columns:
        merged["koica_health_support_score"] = np.nan

    merged["enhanced_gap_score"] = (
        merged["health_need_score"] * 0.55
        + merged["vulnerability_score"] * 0.25
        + (100 - merged["koica_health_support_score"]) * 0.20
    )

    # Fallback when health indicators are missing
    merged["enhanced_gap_score"] = merged["enhanced_gap_score"].fillna(merged.get("oda_gap_score"))

    merged["enhanced_recommended_service"] = merged.apply(choose_recommendation, axis=1)
    merged["enhanced_recommendation_reason"] = merged.apply(reason_text, axis=1)

    processed_path = PROCESSED_DIR / "enhanced_country_health_oda_scores.csv"
    merged.drop(columns=["_key"], errors="ignore").to_csv(processed_path, index=False, encoding="utf-8-sig")

    top_cols = [
        "country", "국가명(WB)", "country_name_wb", "countryiso3code",
        "health_project_count", "vulnerability_score", "health_need_score",
        "koica_health_support_score", "oda_gap_score", "enhanced_gap_score",
        "life_expectancy", "infant_mortality", "under5_mortality", "maternal_mortality",
        "physicians_per_1000", "hospital_beds_per_1000", "dpt_immunization", "tb_incidence",
        "enhanced_recommended_service", "enhanced_recommendation_reason"
    ]
    top_cols = [c for c in top_cols if c in merged.columns]
    top20 = merged.sort_values("enhanced_gap_score", ascending=False).head(20)[top_cols]
    top_path = OUTPUT_TABLE_DIR / "top20_enhanced_recommendation_table.csv"
    top20.to_csv(top_path, index=False, encoding="utf-8-sig")

    print("World Bank 보건지표 결합 및 고도화 점수 생성 완료")
    print(f"- {processed_path}")
    print(f"- {top_path}")
    print(f"- 매칭 실패 국가 목록: {OUTPUT_TABLE_DIR / 'unmatched_worldbank_countries.csv'}")
    print(f"World Bank 지표 매칭 성공 국가 수: {merged['country_name_wb'].notna().sum():,} / {len(merged):,}")
    print("\n상위 10개 국가:")
    print(top20[["country", "enhanced_gap_score", "enhanced_recommended_service"]].head(10).to_string(index=False))

if __name__ == "__main__":
    main()
