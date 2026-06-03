from pathlib import Path
import pandas as pd
import shutil
import html

OUTPUT_TABLE_DIR = Path("outputs/tables")
OUTPUT_FIGURE_DIR = Path("outputs/figures")
WEB_DIR = Path("web")
ASSET_DIR = WEB_DIR / "assets"

WEB_DIR.mkdir(parents=True, exist_ok=True)
ASSET_DIR.mkdir(parents=True, exist_ok=True)

def copy_if_exists(src, dst):
    if src.exists():
        shutil.copy2(src, dst)

def main():
    table_path = OUTPUT_TABLE_DIR / "top20_recommendation_table.csv"
    if not table_path.exists():
        raise FileNotFoundError("outputs/tables/top20_recommendation_table.csv가 없습니다. 먼저 02_make_recommendations.py를 실행하세요.")

    df = pd.read_csv(table_path, encoding="utf-8-sig")

    # 그래프 파일 복사
    for fname in [
        "top_oda_gap_score.png",
        "vulnerability_vs_support.png",
        "region_mean_gap_score.png",
    ]:
        copy_if_exists(OUTPUT_FIGURE_DIR / fname, ASSET_DIR / fname)

    # 표 컬럼 정리
    show_cols = [
        "country", "health_project_count", "vulnerability_score",
        "koica_health_support_score", "oda_gap_score",
        "recommended_service", "recommendation_reason"
    ]
    show_cols = [c for c in show_cols if c in df.columns]
    show_df = df[show_cols].copy()

    rename_map = {
        "country": "국가",
        "health_project_count": "KOICA 보건사업 수",
        "vulnerability_score": "개발취약성 점수",
        "koica_health_support_score": "KOICA 보건지원 점수",
        "oda_gap_score": "보건의료 ODA 수요-지원 불균형 점수",
        "recommended_service": "추천 사업 유형",
        "recommendation_reason": "추천 근거",
    }
    show_df = show_df.rename(columns=rename_map)

    # 숫자 소수점 정리
    for col in show_df.columns:
        if "점수" in col:
            show_df[col] = pd.to_numeric(show_df[col], errors="coerce").round(1)

    rows_html = []
    for _, row in show_df.iterrows():
        cells = "".join(f"<td>{html.escape(str(v))}</td>" for v in row.values)
        rows_html.append(f"<tr>{cells}</tr>")
    header_html = "".join(f"<th>{html.escape(str(c))}</th>" for c in show_df.columns)

    html_text = f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <title>HealthODA Insight</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    body {{
      margin: 0;
      font-family: Arial, 'Malgun Gothic', sans-serif;
      background: #f6f7fb;
      color: #1f2937;
    }}
    header {{
      background: linear-gradient(135deg, #1d4ed8, #6d28d9);
      color: white;
      padding: 48px 8%;
    }}
    header h1 {{
      margin: 0;
      font-size: 44px;
    }}
    header p {{
      font-size: 18px;
      line-height: 1.7;
      max-width: 920px;
    }}
    main {{
      padding: 32px 8%;
    }}
    .cards {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 16px;
      margin: 24px 0;
    }}
    .card {{
      background: white;
      border-radius: 16px;
      padding: 22px;
      box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
    }}
    .card h3 {{
      margin-top: 0;
      color: #1d4ed8;
    }}
    section {{
      background: white;
      border-radius: 16px;
      padding: 28px;
      margin: 24px 0;
      box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
    }}
    img {{
      width: 100%;
      max-width: 1100px;
      display: block;
      margin: 12px auto;
      border-radius: 12px;
      border: 1px solid #e5e7eb;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }}
    th, td {{
      border-bottom: 1px solid #e5e7eb;
      padding: 10px;
      vertical-align: top;
      text-align: left;
    }}
    th {{
      background: #eef2ff;
      color: #1e3a8a;
      position: sticky;
      top: 0;
    }}
    .table-wrap {{
      overflow-x: auto;
    }}
    .note {{
      background: #fffbeb;
      border-left: 5px solid #f59e0b;
      padding: 16px;
      border-radius: 10px;
      line-height: 1.7;
    }}
  </style>
</head>
<body>
  <header>
    <h1>HealthODA Insight</h1>
    <p>
      KOICA 공공데이터 기반 보건의료 ODA 수요 분석·효과 검증·사업 추천 웹서비스.
      KOICA ODA 실적보고 로데이터와 협력국 통합 개발 지표를 결합하여 국가별 개발취약성,
      KOICA 보건지원 수준, 보건의료 ODA 수요-지원 불균형 점수를 탐색적으로 산출합니다.
    </p>
  </header>

  <main>
    <div class="cards">
      <div class="card">
        <h3>분석 데이터</h3>
        <p>KOICA ODA 실적보고 로데이터, 사업분야별 ODA 실적통계, 국별협력사업 사업개요서, 협력국 통합 개발 지표 등</p>
      </div>
      <div class="card">
        <h3>분석 방식</h3>
        <p>보건 관련 사업 필터링 → 국가별 보건지원 규모 계산 → 개발취약성 지표 결합 → 우선검토 점수 산출</p>
      </div>
      <div class="card">
        <h3>추천 결과</h3>
        <p>모자보건·감염병 통합 디지털 모니터링, 신규 보건의료 ODA 파일럿, 기존 보건사업 확대 등</p>
      </div>
    </div>

    <section>
      <h2>1. 보건의료 ODA 수요-지원 불균형 점수 상위 국가</h2>
      <img src="assets/top_oda_gap_score.png" alt="보건의료 ODA 수요-지원 불균형 점수 상위 국가">
    </section>

    <section>
      <h2>2. 개발취약성 대비 KOICA 보건지원 수준</h2>
      <img src="assets/vulnerability_vs_support.png" alt="개발취약성 대비 KOICA 보건지원 수준">
    </section>

    <section>
      <h2>3. 지역별 평균 점수</h2>
      <img src="assets/region_mean_gap_score.png" alt="지역별 평균 보건의료 ODA 수요-지원 불균형 점수">
    </section>

    <section>
      <h2>4. 국가별 추천표</h2>
      <div class="table-wrap">
        <table>
          <thead><tr>{header_html}</tr></thead>
          <tbody>{''.join(rows_html)}</tbody>
        </table>
      </div>
    </section>

    <section>
      <h2>5. 해석상 유의사항</h2>
      <div class="note">
        본 점수는 특정 국가에 대한 지원 필요성을 단정하는 정책 판단 지표가 아니라,
        KOICA 공공데이터를 활용해 보건의료 ODA 수요와 사업 공백 가능성을 탐색하는
        의사결정 보조 지표입니다. 향후 World Bank/WHO 보건지표를 추가하여 산모사망률,
        영아사망률, 기대수명, 의료인력, 병상 수, 예방접종률 기반의 보건수요 점수로 고도화할 수 있습니다.
      </div>
    </section>
  </main>
</body>
</html>
"""
    (WEB_DIR / "index.html").write_text(html_text, encoding="utf-8")
    print("MVP 웹페이지 생성 완료")
    print(f"- {WEB_DIR / 'index.html'}")
    print("파일탐색기에서 web/index.html을 더블클릭하면 확인할 수 있습니다.")

if __name__ == "__main__":
    main()
