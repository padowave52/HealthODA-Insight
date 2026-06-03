from pathlib import Path
import pandas as pd
import shutil
import html
import re

OUTPUT_TABLE_DIR = Path("outputs/tables")
OUTPUT_FIGURE_DIR = Path("outputs/figures")
WEB_DIR = Path("web")
ASSET_DIR = WEB_DIR / "assets"

WEB_DIR.mkdir(parents=True, exist_ok=True)
ASSET_DIR.mkdir(parents=True, exist_ok=True)

COUNTRY_CODE_MAP = {
    "남수단": "ss", "소말리아": "so", "중앙아프리카": "cf", "중앙아프리카공화국": "cf",
    "차드": "td", "에리트레아": "er", "기니비사우": "gw", "부룬디": "bi",
    "말리": "ml", "예멘": "ye", "니제르": "ne", "콩고민주공화국": "cd", "콩고 민주 공화국": "cd",
    "콩고공화국": "cg", "콩고": "cg", "수단": "sd", "모잠비크": "mz", "시에라리온": "sl",
    "라이베리아": "lr", "아프가니스탄": "af", "아이티": "ht", "에티오피아": "et",
    "우간다": "ug", "탄자니아": "tz", "케냐": "ke", "르완다": "rw", "가나": "gh",
    "세네갈": "sn", "나이지리아": "ng", "카메룬": "cm", "베냉": "bj", "토고": "tg",
    "마다가스카르": "mg", "말라위": "mw", "잠비아": "zm", "짐바브웨": "zw",
    "캄보디아": "kh", "라오스": "la", "베트남": "vn", "네팔": "np", "방글라데시": "bd",
    "파키스탄": "pk", "필리핀": "ph", "몽골": "mn", "스리랑카": "lk", "인도네시아": "id",
    "미얀마": "mm", "우즈베키스탄": "uz", "키르기스스탄": "kg", "타지키스탄": "tj",
    "볼리비아": "bo", "페루": "pe", "콜롬비아": "co", "파라과이": "py"
}

def copy_if_exists(src, dst):
    if src.exists():
        shutil.copy2(src, dst)

def fmt_num(x, digits=1):
    try:
        if pd.isna(x):
            return "-"
        return f"{float(x):.{digits}f}"
    except Exception:
        return "-"

def flag_img(country, size="w40", cls="flag-table"):
    code = COUNTRY_CODE_MAP.get(str(country).strip())
    alt = html.escape(str(country))
    if code:
        return f'<img class="{cls}" src="https://flagcdn.com/{size}/{code}.png" alt="{alt} 국기" loading="lazy">'
    return '<span class="flag-fallback">🌐</span>'

def parse_reason_parts(text):
    s = str(text)
    patterns = {
        "취약국가 지수": r"취약국가 지수\s*([0-9.]+)",
        "빈곤율": r"빈곤율\s*([0-9.]+%?)",
        "HDI": r"HDI\s*([0-9.]+)",
        "KOICA 보건사업 수": r"KOICA 보건사업 수\s*([0-9]+건?)",
        "ODA 공백 점수": r"ODA 공백 점수\s*([0-9.]+)"
    }
    out = {}
    for k, p in patterns.items():
        m = re.search(p, s)
        out[k] = m.group(1) if m else "-"
    return out

def build_reason_html(row):
    reason = parse_reason_parts(row.get("recommendation_reason", ""))
    return (
        f"<strong>취약국가 지수</strong> {html.escape(str(reason['취약국가 지수']))}<br>"
        f"<strong>빈곤율</strong> {html.escape(str(reason['빈곤율']))}<br>"
        f"<strong>HDI</strong> {html.escape(str(reason['HDI']))}<br>"
        f"<strong>KOICA 보건사업 수</strong> {html.escape(str(reason['KOICA 보건사업 수']))}<br>"
        f"<strong>ODA 공백 점수</strong> {html.escape(str(reason['ODA 공백 점수']))}"
    )

def main():
    table_path = OUTPUT_TABLE_DIR / "top20_recommendation_table.csv"
    if not table_path.exists():
        raise FileNotFoundError("outputs/tables/top20_recommendation_table.csv가 없습니다. 먼저 02_make_recommendations.py를 실행하세요.")

    df = pd.read_csv(table_path, encoding="utf-8-sig").sort_values("oda_gap_score", ascending=False).reset_index(drop=True)

    for fname in ["top_oda_gap_score.png", "vulnerability_vs_support.png", "region_mean_gap_score.png"]:
        copy_if_exists(OUTPUT_FIGURE_DIR / fname, ASSET_DIR / fname)

    top3 = df.head(3).copy()
    top_cards = []
    for i, (_, r) in enumerate(top3.iterrows(), start=1):
        country = str(r.get("country",""))
        top_cards.append(f"""
        <article class="priority-card">
          <div class="priority-top">
            <span class="rank">0{i}</span>
            {flag_img(country, size="w80", cls="flag-large")}
          </div>
          <h3>{html.escape(country)}</h3>
          <p>{html.escape(str(r.get("recommended_service","")))}</p>
          <div class="priority-bottom">
            <span>불균형 점수</span>
            <strong>{fmt_num(r.get("oda_gap_score"))}</strong>
          </div>
        </article>
        """)

    rows_html = []
    for i, (_, r) in enumerate(df.head(12).iterrows(), start=1):
        country = str(r.get("country", ""))
        count = int(r.get("health_project_count", 0)) if pd.notna(r.get("health_project_count", 0)) else 0
        rows_html.append(f"""
        <tr>
          <td class="center-cell"><span class="table-rank">{i}</span></td>
          <td class="country-cell-wrap">
            <div class="country-cell">
              {flag_img(country, size="w80", cls="flag-table-large")}
              <strong>{html.escape(country)}</strong>
            </div>
          </td>
          <td class="center-cell data-text">{count}</td>
          <td class="center-cell data-text">{fmt_num(r.get("vulnerability_score"))}</td>
          <td class="center-cell data-text">{fmt_num(r.get("koica_health_support_score"))}</td>
          <td class="center-cell"><span class="score-pill">{fmt_num(r.get("oda_gap_score"))}</span></td>
          <td class="service-one-line">{html.escape(str(r.get("recommended_service", "")))}</td>
          <td class="reason">{build_reason_html(r)}</td>
        </tr>
        """)

    charts = [
        ("top_oda_gap_score.png", "우선검토 국가", "수요-지원 불균형 점수가 높은 국가를 우선 탐색합니다."),
        ("vulnerability_vs_support.png", "취약성-지원 비교", "개발취약성과 KOICA 보건지원 수준의 상대적 위치를 확인합니다."),
        ("region_mean_gap_score.png", "지역별 평균", "지역 단위의 평균 불균형 점수를 비교합니다."),
    ]
    chart_blocks = []
    for idx, (fname, title, desc) in enumerate(charts):
        active = " active" if idx == 0 else ""
        chart_blocks.append(f"""
        <div class="chart-panel{active}" data-panel="{idx}">
          <div class="chart-copy">
            <span>{title}</span>
            <h2>{desc}</h2>
            <p>현재 그래프는 KOICA 공공데이터 기반 1차 탐색 결과이며, 정책 판단이 아닌 사업기획 보조 지표로 해석합니다.</p>
          </div>
          <div class="chart-image-wrap">
            <img src="assets/{fname}" alt="{title}">
          </div>
        </div>
        """)

    html_text = f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <title>HealthODA Insight</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    :root {{
      --bg: #f6f8fc;
      --surface: #ffffff;
      --ink: #10213d;
      --sub: #66748b;
      --line: #e7ecf4;
      --blue: #2a63f6;
      --navy: #11284f;
      --rose: #eb4d6d;
      --shadow: 0 18px 42px rgba(17, 40, 79, .08);
      --soft: 0 10px 28px rgba(17, 40, 79, .05);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Pretendard", "Malgun Gothic", Arial, sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at 10% 4%, rgba(42,99,246,.08), transparent 24%),
        radial-gradient(circle at 90% 5%, rgba(16,185,129,.08), transparent 22%),
        var(--bg);
    }}
    .shell {{
      width: min(1180px, calc(100% - 42px));
      margin: 0 auto;
      padding-bottom: 40px;
    }}
    .nav {{
      height: 66px;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }}
    .brand {{
      display: flex;
      align-items: center;
      gap: 10px;
      font-weight: 850;
      color: var(--navy);
      font-size: 15px;
    }}
    .logo {{
      width: 34px;
      height: 34px;
      border-radius: 12px;
      background: linear-gradient(135deg, #2a63f6, #0ea5e9);
      color: white;
      display: grid;
      place-items: center;
      font-weight: 900;
      box-shadow: 0 10px 24px rgba(42,99,246,.25);
    }}
    .team-pill {{
      padding: 9px 14px;
      border: 1px solid rgba(42,99,246,.14);
      background: rgba(255,255,255,.86);
      border-radius: 999px;
      color: var(--navy);
      font-size: 12px;
      font-weight: 900;
      box-shadow: 0 10px 20px rgba(17,40,79,.04);
    }}

    .hero-plain {{
      padding: 18px 2px 6px;
    }}
    .hero-badge {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 7px 11px;
      border-radius: 999px;
      background: #eef4ff;
      color: var(--blue);
      font-size: 11.5px;
      font-weight: 850;
      border: 1px solid #dfe9ff;
      margin-bottom: 12px;
    }}
    .hero-dot {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--blue);
    }}
    .hero-plain h1 {{
      margin: 0;
      color: var(--navy);
      font-size: clamp(28px, 4.2vw, 48px);
      line-height: 1.16;
      letter-spacing: -0.06em;
      font-weight: 930;
    }}
    .hero-plain p {{
      margin: 12px 0 0;
      max-width: none;
      color: var(--sub);
      font-size: 13.6px;
      line-height: 1.65;
      white-space: nowrap;
    }}

    .overview-grid {{
      display: grid;
      grid-template-columns: minmax(0, 1.25fr) minmax(280px, .75fr);
      gap: 18px;
      margin-top: 20px;
      align-items: stretch;
    }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 30px;
      box-shadow: var(--shadow);
    }}
    .method-card {{
      padding: 28px 28px 20px;
      overflow: visible;
    }}
    .eyebrow {{
      display: block;
      color: var(--blue);
      font-size: 12px;
      font-weight: 900;
      letter-spacing: .08em;
      text-transform: uppercase;
      margin-bottom: 10px;
    }}
    .method-card h2, .section-head h2, .chart-copy h2 {{
      margin: 0;
      color: var(--navy);
      font-size: clamp(22px, 2.5vw, 30px);
      line-height: 1.22;
      letter-spacing: -0.045em;
      font-weight: 900;
    }}
    .method-card > p {{
      margin: 12px 0 0;
      color: var(--sub);
      font-size: 13.8px;
      line-height: 1.68;
    }}
    .method-steps {{
      margin-top: 18px;
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
    }}
    .method-step {{
      min-width: 0;
      background: #f9fbff;
      border: 1px solid var(--line);
      border-radius: 20px;
      padding: 16px 14px;
    }}
    .method-step b {{
      display: block;
      color: var(--blue);
      font-size: 18px;
      margin-bottom: 8px;
    }}
    .method-step span {{
      display: block;
      color: var(--sub);
      font-size: 13px;
      line-height: 1.5;
      word-break: keep-all;
    }}
    .metric-stack {{
      display: grid;
      gap: 14px;
    }}
    .metric {{
      padding: 22px 22px 20px;
    }}
    .metric label {{
      display: block;
      color: var(--sub);
      font-weight: 820;
      font-size: 12px;
      margin-bottom: 8px;
    }}
    .metric strong {{
      display: block;
      color: var(--navy);
      font-size: 32px;
      line-height: 1;
      letter-spacing: -0.05em;
    }}
    .metric p {{
      margin: 10px 0 0;
      color: var(--sub);
      line-height: 1.56;
      font-size: 13.3px;
    }}

    .section {{ margin-top: 28px; }}
    .section-head {{
      display: flex;
      justify-content: space-between;
      gap: 20px;
      align-items: end;
      margin-bottom: 14px;
    }}
    .muted {{
      margin: 0;
      color: var(--sub);
      line-height: 1.58;
      font-size: 13.4px;
      max-width: none;
      white-space: nowrap;
    }}

    .priority-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px;
    }}
    .priority-card {{
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 26px;
      padding: 20px;
      box-shadow: var(--soft);
    }}
    .priority-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 14px;
    }}
    .rank {{
      width: 36px;
      height: 36px;
      display: grid;
      place-items: center;
      border-radius: 13px;
      background: #eef4ff;
      color: var(--blue);
      font-size: 13px;
      font-weight: 900;
    }}
    .flag-large {{
      width: 44px;
      height: 30px;
      object-fit: cover;
      border-radius: 6px;
      border: 1px solid #d8e0ef;
      box-shadow: 0 6px 14px rgba(17,40,79,.08);
      background: #fff;
    }}
    .priority-card h3 {{
      margin: 0;
      font-size: 20px;
      color: var(--navy);
      letter-spacing: -0.03em;
    }}
    .priority-card p {{
      margin: 8px 0 14px;
      color: var(--sub);
      font-size: 13px;
      line-height: 1.55;
      min-height: 36px;
    }}
    .priority-bottom {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding-top: 12px;
      border-top: 1px solid var(--line);
    }}
    .priority-bottom span {{
      color: var(--sub);
      font-size: 12px;
      font-weight: 800;
    }}
    .priority-bottom strong {{
      color: var(--rose);
      font-size: 22px;
      letter-spacing: -0.04em;
    }}

    .chart-card {{
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 30px;
      box-shadow: var(--shadow);
      padding: 18px;
    }}
    .tabs {{
      display: flex;
      gap: 8px;
      padding: 4px;
      width: fit-content;
      background: #f8fbff;
      border: 1px solid var(--line);
      border-radius: 18px;
      margin-bottom: 16px;
      flex-wrap: wrap;
    }}
    .tab {{
      border: 0;
      cursor: pointer;
      padding: 10px 13px;
      border-radius: 14px;
      background: transparent;
      color: var(--sub);
      font-size: 13px;
      font-weight: 850;
    }}
    .tab.active {{
      background: var(--navy);
      color: white;
      box-shadow: 0 10px 20px rgba(17,40,79,.18);
    }}
    .chart-panel {{
      display: none;
      grid-template-columns: .72fr 1.55fr;
      gap: 18px;
      align-items: center;
    }}
    .chart-panel.active {{ display: grid; }}
    .chart-copy {{
      padding: 18px 16px;
    }}
    .chart-copy span {{
      display: block;
      color: var(--blue);
      font-size: 12px;
      font-weight: 900;
      margin-bottom: 8px;
    }}
    .chart-copy p {{
      margin: 14px 0 0;
      color: var(--sub);
      line-height: 1.6;
      font-size: 13px;
    }}
    .chart-image-wrap {{
      background: #fbfdff;
      border: 1px solid var(--line);
      border-radius: 24px;
      padding: 12px;
    }}
    .chart-panel img {{
      width: 100%;
      display: block;
      border-radius: 16px;
    }}

    .table-card {{
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 30px;
      box-shadow: var(--shadow);
      overflow: hidden;
    }}
    .table-title {{
      padding: 24px 24px 12px;
      display: flex;
      justify-content: space-between;
      align-items: end;
      gap: 16px;
    }}
    .table-wrap {{
      overflow-x: auto;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }}
    th {{
      padding: 15px 14px;
      background: #f8fbff;
      color: #4e617d;
      font-size: 13.2px;
      text-align: left;
      white-space: nowrap;
      border-top: 1px solid var(--line);
      font-weight: 900;
    }}
    td {{
      padding: 14px;
      vertical-align: top;
      border-top: 1px solid var(--line);
    }}
    tbody tr:hover {{
      background: #fbfdff;
    }}
    .center-cell {{
      text-align: center;
      vertical-align: middle;
    }}
    .data-text {{
      font-size: 14px;
      color: var(--ink);
    }}
    .table-rank {{
      width: 29px;
      height: 29px;
      display: inline-grid;
      place-items: center;
      border-radius: 10px;
      background: #eef4ff;
      color: var(--blue);
      font-size: 13px;
      font-weight: 900;
    }}
    .country-cell-wrap {{
      width: 120px;
      vertical-align: middle;
    }}
    .country-cell {{
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 9px;
      min-width: 92px;
    }}
    .flag-table-large {{
      width: 52px;
      height: 36px;
      object-fit: cover;
      border-radius: 6px;
      border: 1px solid #d8e0ef;
      background: #fff;
      box-shadow: 0 8px 18px rgba(17,40,79,.08);
      flex: 0 0 auto;
    }}
    .flag-fallback {{
      width: 52px;
      height: 36px;
      display: inline-grid;
      place-items: center;
      font-size: 24px;
    }}
    .country-cell strong {{
      font-size: 15px;
      color: var(--navy);
      text-align: center;
      line-height: 1.3;
      word-break: keep-all;
    }}
    .score-pill {{
      display: inline-block;
      min-width: 52px;
      text-align: center;
      padding: 7px 10px;
      border-radius: 999px;
      background: #fff2f4;
      color: var(--rose);
      font-size: 13px;
      font-weight: 900;
    }}
    .service-one-line {{
      white-space: nowrap;
      min-width: 280px;
      font-size: 14px;
      color: var(--ink);
      vertical-align: middle;
    }}
    .reason {{
      min-width: 230px;
      line-height: 1.7;
      color: var(--sub);
      font-size: 13.6px;
    }}
    .reason strong {{
      color: var(--navy);
      font-weight: 900;
      font-size: 13.8px;
    }}

    .note {{
      margin-top: 26px;
      padding: 26px;
      border-radius: 28px;
      background: linear-gradient(135deg, #10213d, #17356d);
      color: rgba(255,255,255,.88);
      box-shadow: var(--shadow);
      line-height: 1.7;
      font-size: 14px;
    }}
    .note strong {{
      color: #a7f3d0;
      font-size: 15px;
    }}

    @media (max-width: 940px) {{
      .overview-grid, .chart-panel, .priority-grid {{
        grid-template-columns: 1fr;
      }}
      .method-steps {{
        grid-template-columns: 1fr;
      }}
      .section-head, .table-title {{
        flex-direction: column;
        align-items: flex-start;
      }}
      .hero-plain h1 {{
        font-size: 34px;
      }}
      .hero-plain p, .muted {{
        white-space: normal;
      }}
      .service-one-line {{
        white-space: normal;
      }}
    }}
  </style>
</head>
<body>
  <div class="shell">
    <nav class="nav">
      <div class="brand"><div class="logo">H</div>HealthODA Insight</div>
      <div class="team-pill">TEAM 0514_Lab</div>
    </nav>

    <section class="hero-plain">
      <div class="hero-badge"><span class="hero-dot"></span> KOICA 공공데이터 기반 보건의료 ODA 분석</div>
      <h1>보건의료 ODA의 수요와 공백을 데이터로 찾다</h1>
      <p>국가별 KOICA 보건지원 이력과 협력국 개발지표를 결합해 보건의료 ODA 수요-지원 불균형 가능성을 탐색하고, 국가별 맞춤형 디지털헬스·보건사업 유형을 제안합니다.</p>
    </section>

    <section class="overview-grid">
      <div class="card method-card">
        <span class="eyebrow">Analysis Method</span>
        <h2>분석 방식 요약</h2>
        <p>ODA 실적보고 로데이터에서 보건 관련 사업을 추출하고, 협력국 개발지표를 결합해 개발취약성 점수와 KOICA 보건지원 점수를 계산했습니다.</p>
        <div class="method-steps">
          <div class="method-step"><b>1</b><span>KOICA 데이터 수집 및 병합</span></div>
          <div class="method-step"><b>2</b><span>보건·의료 키워드 기반 사업 필터링</span></div>
          <div class="method-step"><b>3</b><span>수요-지원 불균형 점수 및 추천 유형 산출</span></div>
        </div>
      </div>

      <aside class="metric-stack">
        <div class="card metric">
          <label>Filtered Health ODA Projects</label>
          <strong>833</strong>
          <p>KOICA ODA 실적보고 로데이터에서 보건·의료 관련 사업을 탐색적으로 필터링했습니다.</p>
        </div>
        <div class="card metric">
          <label>Priority Candidate Countries</label>
          <strong>{len(df)}</strong>
          <p>개발취약성과 KOICA 보건지원 수준을 결합해 우선검토 후보 국가를 도출했습니다.</p>
        </div>
      </aside>
    </section>

    <section class="section">
      <div class="section-head">
        <div>
          <span class="eyebrow">Priority Snapshot</span>
          <h2>우선검토 상위 국가</h2>
        </div>
        <p class="muted">상위 국가는 지원 필요성을 단정하는 결과가 아니라, 공공데이터 기반으로 추가 검토가 필요한 후보를 보여줍니다.</p>
      </div>
      <div class="priority-grid">
        {''.join(top_cards)}
      </div>
    </section>

    <section class="section chart-card">
      <div class="tabs">
        <button class="tab active" data-tab="0">상위 국가</button>
        <button class="tab" data-tab="1">취약성-지원 비교</button>
        <button class="tab" data-tab="2">지역별 평균</button>
      </div>
      {''.join(chart_blocks)}
    </section>

    <section class="section table-card">
      <div class="table-title">
        <div>
          <span class="eyebrow">Recommendation Table</span>
          <h2>국가별 추천 결과</h2>
        </div>
        <p class="muted">상위 12개 국가 표시</p>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>순위</th>
              <th>국가</th>
              <th>보건사업</th>
              <th>취약성</th>
              <th>보건지원</th>
              <th>불균형</th>
              <th>추천 사업 유형</th>
              <th>추천 근거</th>
            </tr>
          </thead>
          <tbody>
            {''.join(rows_html)}
          </tbody>
        </table>
      </div>
    </section>

    <section class="note">
      <strong>해석상 유의사항</strong><br>
      본 점수는 특정 국가에 대한 지원 필요성을 단정하는 정책 판단 지표가 아니라, KOICA 공공데이터를 활용해 보건의료 ODA 수요와 사업 공백 가능성을 탐색하는 의사결정 보조 지표입니다. 향후 산모사망률, 영아사망률, 기대수명, 의료인력, 병상 수, 예방접종률 등 보건지표를 추가해 보건수요 점수로 고도화할 수 있습니다.
    </section>
  </div>

  <script>
    const tabs = document.querySelectorAll('.tab');
    const panels = document.querySelectorAll('.chart-panel');
    tabs.forEach(tab => {{
      tab.addEventListener('click', () => {{
        tabs.forEach(t => t.classList.remove('active'));
        panels.forEach(p => p.classList.remove('active'));
        tab.classList.add('active');
        document.querySelector(`.chart-panel[data-panel="${{tab.dataset.tab}}"]`).classList.add('active');
      }});
    }});
  </script>
</body>
</html>
"""
    (WEB_DIR / "index.html").write_text(html_text, encoding="utf-8")
    print("세부 수정 반영 UI로 교체 완료")
    print(f"- {WEB_DIR / 'index.html'}")
    print("브라우저에서 새로고침하거나 web/index.html을 다시 열어 확인하세요.")
    print("참고: 국기 이미지는 flagcdn.com을 사용하므로 인터넷 연결이 있어야 표시됩니다.")

if __name__ == "__main__":
    main()
