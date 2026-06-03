from pathlib import Path
import pandas as pd
import numpy as np

PROCESSED_DIR = Path("data/processed")
OUTPUT_TABLE_DIR = Path("outputs/tables")
OUTPUT_REPORT_DIR = Path("outputs/reports")

OUTPUT_TABLE_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_REPORT_DIR.mkdir(parents=True, exist_ok=True)

def classify_project_type(row):
    text = " ".join([str(v) for v in row.values]).lower()

    if any(k in text for k in ["모자", "모성", "산모", "임산부", "아동", "영유아", "maternal", "child"]):
        return "모자보건 디지털 관리"
    if any(k in text for k in ["감염", "질병", "결핵", "말라리아", "백신", "예방접종", "covid", "infection", "tuberculosis", "malaria", "vaccine"]):
        return "감염병 대응 대시보드"
    if any(k in text for k in ["병원", "의료기기", "장비", "인프라", "시설", "hospital", "equipment", "infrastructure"]):
        return "병원 인프라·의료기기 지원"
    if any(k in text for k in ["연수", "교육", "훈련", "역량", "인력", "training", "capacity"]):
        return "의료인력 교육 플랫폼"
    if any(k in text for k in ["디지털", "ict", "시스템", "정보", "데이터", "플랫폼", "digital", "system", "data"]):
        return "디지털헬스/HIS 구축"
    return "기초 보건의료 서비스 강화"

def main():
    score_path = PROCESSED_DIR / "country_health_oda_scores.csv"
    if not score_path.exists():
        raise FileNotFoundError("data/processed/country_health_oda_scores.csv가 없습니다. 먼저 01_prepare_koica.py를 실행하세요.")

    scores = pd.read_csv(score_path, encoding="utf-8-sig")

    # 추천 유형: 우선은 국가 취약성/공백 점수 기반으로 기본 추천 부여
    # 추후 World Bank 보건지표가 들어오면 산모사망률/영아사망률/병상/의사수 기반으로 더 정밀화 가능
    def recommend_service(row):
        country = str(row.get("country", ""))
        region = str(row.get("지역(WB)", ""))
        vuln = row.get("vulnerability_score", np.nan)
        gap = row.get("oda_gap_score", np.nan)
        health_count = row.get("health_project_count", 0)

        if pd.isna(gap):
            return "추가 데이터 확보 후 추천"

        # 아프리카 취약국은 감염병/모자보건을 우선 추천
        if "Sub-Saharan Africa" in region and gap >= 75:
            return "모자보건·감염병 통합 디지털 모니터링"
        if health_count == 0 and gap >= 70:
            return "신규 보건의료 ODA 파일럿 사업"
        if gap >= 70:
            return "기존 보건사업 확대 및 성과 모니터링"
        if gap >= 50:
            return "보건의료 ODA 보완 검토"
        return "기존 지원 모니터링"

    def reason_text(row):
        parts = []
        if pd.notna(row.get("취약국가 지수", np.nan)):
            parts.append(f"취약국가 지수 {row['취약국가 지수']:.1f}")
        if pd.notna(row.get("빈곤율", np.nan)):
            parts.append(f"빈곤율 {row['빈곤율']:.1f}%")
        if pd.notna(row.get("인간개발지수", np.nan)):
            parts.append(f"HDI {row['인간개발지수']:.3f}")
        parts.append(f"KOICA 보건사업 수 {int(row.get('health_project_count', 0))}건")
        if pd.notna(row.get("oda_gap_score", np.nan)):
            parts.append(f"ODA 공백 점수 {row['oda_gap_score']:.1f}")
        return " / ".join(parts)

    scores["recommended_service"] = scores.apply(recommend_service, axis=1)
    scores["recommendation_reason"] = scores.apply(reason_text, axis=1)

    # 제출/발표용 상위 20개 표
    cols = [
        "country", "국가명(WB)", "지역(WB)", "소득 기준(OECD)",
        "health_project_count", "vulnerability_score",
        "koica_health_support_score", "oda_gap_score",
        "recommendation_level", "recommended_service", "recommendation_reason"
    ]
    cols = [c for c in cols if c in scores.columns]
    top20 = scores.sort_values("oda_gap_score", ascending=False).head(20)[cols]
    top20.to_csv(OUTPUT_TABLE_DIR / "top20_recommendation_table.csv", index=False, encoding="utf-8-sig")

    # 국가별 간단 리포트 md 생성: 상위 5개
    for _, row in scores.sort_values("oda_gap_score", ascending=False).head(5).iterrows():
        country = str(row["country"])
        report = f"""# {country} 보건의료 ODA 분석 리포트

## 1. 국가 및 개발지표 요약
- 지역: {row.get('지역(WB)', '')}
- 소득 기준: {row.get('소득 기준(OECD)', '')}
- 취약국가 지수: {row.get('취약국가 지수', '')}
- 인간개발지수: {row.get('인간개발지수', '')}
- 빈곤율: {row.get('빈곤율', '')}

## 2. KOICA 보건의료 지원 현황
- 보건 관련 ODA 사업 수: {int(row.get('health_project_count', 0))}건
- KOICA 보건지원 점수: {row.get('koica_health_support_score', np.nan):.1f}

## 3. 분석 점수
- 개발취약성 점수: {row.get('vulnerability_score', np.nan):.1f}
- 보건의료 ODA 공백 점수: {row.get('oda_gap_score', np.nan):.1f}
- 판정: {row.get('recommendation_level', '')}

## 4. 추천 사업 유형
**{row.get('recommended_service', '')}**

## 5. 추천 근거
{row.get('recommendation_reason', '')}

## 6. 서비스 활용 문구
{country}은/는 개발취약성과 보건의료 ODA 공백 가능성이 높게 나타나므로, KOICA 공공데이터 기반 보건의료 ODA 우선 검토 국가로 제시될 수 있다.
"""
        safe_name = country.replace("/", "_").replace("\\", "_").replace(" ", "_")
        (OUTPUT_REPORT_DIR / f"{safe_name}_health_oda_report.md").write_text(report, encoding="utf-8")

    print("추천표/리포트 생성 완료")
    print(f"- {OUTPUT_TABLE_DIR / 'top20_recommendation_table.csv'}")
    print(f"- {OUTPUT_REPORT_DIR} 폴더에 상위 5개 국가 리포트 생성")

if __name__ == "__main__":
    main()
