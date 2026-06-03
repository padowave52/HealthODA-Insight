from pathlib import Path
import pandas as pd
import numpy as np
import re

RAW_DIR = Path("data/raw")
INTERIM_DIR = Path("data/interim")
PROCESSED_DIR = Path("data/processed")
OUTPUT_TABLE_DIR = Path("outputs/tables")

for d in [INTERIM_DIR, PROCESSED_DIR, OUTPUT_TABLE_DIR]:
    d.mkdir(parents=True, exist_ok=True)

def read_csv_safely(path: Path):
    encodings = ["utf-8-sig", "cp949", "euc-kr", "utf-8"]
    last_error = None
    for enc in encodings:
        try:
            return pd.read_csv(path, encoding=enc)
        except Exception as e:
            last_error = e
    raise RuntimeError(f"파일을 읽지 못했습니다: {path.name}\n마지막 오류: {last_error}")

def find_file(keyword: str) -> Path:
    matches = list(RAW_DIR.glob(f"*{keyword}*.csv"))
    if not matches:
        raise FileNotFoundError(f"data/raw에서 '{keyword}' 포함 CSV를 찾지 못했습니다.")
    return matches[0]

def normalize_numeric(s):
    return pd.to_numeric(
        pd.Series(s).astype(str).str.replace(",", "", regex=False).str.strip(),
        errors="coerce"
    )

def contains_health_text(row_text: str) -> bool:
    keywords = [
        "보건", "의료", "병원", "건강", "모자보건", "모성", "아동", "영양",
        "감염", "질병", "결핵", "말라리아", "백신", "예방접종",
        "health", "medical", "hospital", "maternal", "child", "nutrition",
        "infection", "disease", "tuberculosis", "malaria", "vaccine"
    ]
    text = str(row_text).lower()
    return any(k.lower() in text for k in keywords)

def main():
    # 1) ODA 실적보고 로데이터: 국가별·사업분야별 핵심 분석
    oda_path = find_file("ODA 실적보고 로데이터")
    oda = read_csv_safely(oda_path)

    # 보건 관련 사업 필터링: 사업분야 + 사업명 + 사업설명 + 모자보건증진 컬럼 활용
    text_cols = [c for c in ["사업분야", "사업명", "사업설명", "모자보건증진", "영양"] if c in oda.columns]
    oda["_health_text"] = oda[text_cols].fillna("").astype(str).agg(" ".join, axis=1)
    oda["is_health"] = oda["_health_text"].apply(contains_health_text)

    if "지출액" in oda.columns:
        oda["지출액_num"] = normalize_numeric(oda["지출액"])
    if "약정액" in oda.columns:
        oda["약정액_num"] = normalize_numeric(oda["약정액"])

    group_cols = [c for c in ["보고연도", "수원국", "사업분야"] if c in oda.columns]
    health_oda = oda[oda["is_health"]].copy()

    country_year = (
        health_oda
        .groupby(["보고연도", "수원국"], dropna=False)
        .agg(
            health_project_count=("사업명", "count"),
            health_disbursement=("지출액_num", "sum") if "지출액_num" in health_oda.columns else ("사업명", "count"),
            health_commitment=("약정액_num", "sum") if "약정액_num" in health_oda.columns else ("사업명", "count")
        )
        .reset_index()
        .rename(columns={"보고연도": "year", "수원국": "country"})
    )

    # 2) 협력국 통합 개발 지표: 국가별 취약성/KOICA 보건지원 규모
    indicator_path = find_file("협력국 통합 개발 지표")
    ind = read_csv_safely(indicator_path)

    keep_cols = [
        "국가명_국문(한국국제협력단)", "국가명(WB)", "지역(WB)", "소득 기준(OECD)",
        "인구수", "1인당 국내총생산", "빈곤율", "지니계수", "문해율",
        "100명당 이동통신 사용률", "인터넷 사용률", "취약국가 지수",
        "인간개발지수", "젠더 불평등 지수",
        "한국국제협력단 지원 규모_보건", "한국국제협력단 지원 규모_전체"
    ]
    keep_cols = [c for c in keep_cols if c in ind.columns]
    ind_small = ind[keep_cols].copy()
    if "국가명_국문(한국국제협력단)" in ind_small.columns:
        ind_small = ind_small.rename(columns={"국가명_국문(한국국제협력단)": "country"})

    # 간단한 점수화용 numeric 변환
    numeric_candidates = [
        "빈곤율", "지니계수", "취약국가 지수", "젠더 불평등 지수",
        "인간개발지수", "인터넷 사용률",
        "한국국제협력단 지원 규모_보건", "한국국제협력단 지원 규모_전체"
    ]
    for c in numeric_candidates:
        if c in ind_small.columns:
            ind_small[c] = normalize_numeric(ind_small[c])

    # 3) 국가별 최신 보건 ODA 요약
    country_summary = (
        health_oda
        .groupby("수원국", dropna=False)
        .agg(
            health_project_count=("사업명", "count"),
            first_year=("보고연도", "min"),
            last_year=("보고연도", "max"),
            total_health_disbursement=("지출액_num", "sum") if "지출액_num" in health_oda.columns else ("사업명", "count"),
            total_health_commitment=("약정액_num", "sum") if "약정액_num" in health_oda.columns else ("사업명", "count")
        )
        .reset_index()
        .rename(columns={"수원국": "country"})
    )

    # 4) 협력국 지표와 병합
    merged = ind_small.merge(country_summary, on="country", how="left")
    merged["health_project_count"] = merged["health_project_count"].fillna(0)

    # 5) 매우 단순한 MVP 점수 예시
    # 취약국가 지수 높을수록 취약, 인간개발지수 낮을수록 취약, KOICA 보건지원 낮을수록 공백
    def minmax_high(series):
        s = pd.to_numeric(series, errors="coerce")
        if s.notna().sum() < 2:
            return pd.Series(np.nan, index=s.index)
        return (s - s.min()) / (s.max() - s.min()) * 100

    def minmax_low(series):
        s = pd.to_numeric(series, errors="coerce")
        if s.notna().sum() < 2:
            return pd.Series(np.nan, index=s.index)
        return (s.max() - s) / (s.max() - s.min()) * 100

    score_parts = []
    if "취약국가 지수" in merged.columns:
        score_parts.append(minmax_high(merged["취약국가 지수"]))
    if "빈곤율" in merged.columns:
        score_parts.append(minmax_high(merged["빈곤율"]))
    if "인간개발지수" in merged.columns:
        score_parts.append(minmax_low(merged["인간개발지수"]))
    if "젠더 불평등 지수" in merged.columns:
        score_parts.append(minmax_high(merged["젠더 불평등 지수"]))

    if score_parts:
        merged["vulnerability_score"] = pd.concat(score_parts, axis=1).mean(axis=1)
    else:
        merged["vulnerability_score"] = np.nan

    if "한국국제협력단 지원 규모_보건" in merged.columns:
        support_score = minmax_high(merged["한국국제협력단 지원 규모_보건"].fillna(0))
    else:
        support_score = minmax_high(merged["health_project_count"].fillna(0))
    merged["koica_health_support_score"] = support_score

    merged["oda_gap_score"] = merged["vulnerability_score"] * 0.7 + (100 - merged["koica_health_support_score"]) * 0.3

    def recommend(row):
        if pd.isna(row.get("oda_gap_score")):
            return "추가 데이터 필요"
        if row["oda_gap_score"] >= 70:
            return "보건의료 ODA 우선 검토"
        if row["oda_gap_score"] >= 50:
            return "보건의료 ODA 보완 검토"
        return "기존 지원 모니터링"

    merged["recommendation_level"] = merged.apply(recommend, axis=1)

    # 6) 저장
    health_oda.drop(columns=["_health_text"], errors="ignore").to_csv(INTERIM_DIR / "koica_health_oda_projects.csv", index=False, encoding="utf-8-sig")
    country_year.to_csv(PROCESSED_DIR / "koica_health_country_year.csv", index=False, encoding="utf-8-sig")
    merged.to_csv(PROCESSED_DIR / "country_health_oda_scores.csv", index=False, encoding="utf-8-sig")

    top_gap = merged.sort_values("oda_gap_score", ascending=False).head(30)
    top_gap.to_csv(OUTPUT_TABLE_DIR / "top_oda_gap_countries.csv", index=False, encoding="utf-8-sig")

    print("전처리 완료")
    print(f"- 보건 관련 ODA 사업 수: {len(health_oda):,}")
    print(f"- 국가별 점수 파일: {PROCESSED_DIR / 'country_health_oda_scores.csv'}")
    print(f"- ODA 공백 상위 국가 표: {OUTPUT_TABLE_DIR / 'top_oda_gap_countries.csv'}")

if __name__ == "__main__":
    main()
