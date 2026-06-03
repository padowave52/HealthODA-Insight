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

FLAG_MAP = {
    "남수단": "🇸🇸", "소말리아": "🇸🇴", "중앙아프리카": "🇨🇫", "중앙아프리카공화국": "🇨🇫",
    "차드": "🇹🇩", "에리트레아": "🇪🇷", "기니비사우": "🇬🇼", "부룬디": "🇧🇮",
    "말리": "🇲🇱", "니제르": "🇳🇪", "수단": "🇸🇩", "모잠비크": "🇲🇿",
    "콩고민주공화국": "🇨🇩", "콩고 민주 공화국": "🇨🇩", "콩고": "🇨🇬",
    "라이베리아": "🇱🇷", "시에라리온": "🇸🇱", "아프가니스탄": "🇦🇫",
    "예멘": "🇾🇪", "아이티": "🇭🇹", "우간다": "🇺🇬", "탄자니아": "🇹🇿",
    "에티오피아": "🇪🇹", "르완다": "🇷🇼", "케냐": "🇰🇪", "가나": "🇬🇭",
    "세네갈": "🇸🇳", "나이지리아": "🇳🇬", "카메룬": "🇨🇲", "베냉": "🇧🇯",
    "토고": "🇹🇬", "마다가스카르": "🇲🇬", "말라위": "🇲🇼", "잠비아": "🇿🇲",
    "짐바브웨": "🇿🇼", "라오스": "🇱🇦", "캄보디아": "🇰🇭", "베트남": "🇻🇳",
    "네팔": "🇳🇵", "방글라데시": "🇧🇩", "파키스탄": "🇵🇰", "필리핀": "🇵🇭",
    "몽골": "🇲🇳", "스리랑카": "🇱🇰", "인도네시아": "🇮🇩", "미얀마": "🇲🇲",
    "우즈베키스탄": "🇺🇿", "키르기스스탄": "🇰🇬", "타지키스탄": "🇹🇯",
    "볼리비아": "🇧🇴", "페루": "🇵🇪", "콜롬비아": "🇨🇴", "파라과이": "🇵🇾"
}

def flag_for(country):
    c = str(country).strip()
    return FLAG_MAP.get(c, "🌐")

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

def main():
    table_path = OUTPUT_TABLE_DIR / "top20_recommendation_table.csv"
    if not table_path.exists():
        raise FileNotFoundError("outputs/tables/top20_recommendation_table.csv가 없습니다. 먼저 02_make_recommendations.py를 실행하세요.")

    df = pd.read_csv(table_path, encoding="utf-8-sig")
    df = df.sort_values("oda_gap_score", ascending=False).reset_index(drop=True)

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
            <span class="country-flag">{flag_for(country)}</span>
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
        service = html.escape(str(r.get("recommended_service", "")))
        reason = html.escape(str(r.get("recommendation_reason", "")))
        gap = fmt_num(r.get("oda_gap_score"))
        vuln = fmt_num(r.get("vulnerability_score"))
        support = fmt_num(r.get("koica_health_support_score"))
        count = int(r.get("health_project_count", 0)) if pd.notna(r.get("health_project_count", 0)) else 0
        rows_html.append(f"""
        <tr>
          <td><span class="table-rank">{i}</span></td>
          <td class="country-cell"><span class="flag-sm">{flag_for(country)}</span><strong>{html.escape(country)}</strong></td>
          <td>{count}</td>
          <td>{vuln}</td>
          <td>{support}</td>
          <td><span class="score-pill">{gap}</span></td>
          <td>{service}</td>
          <td class="reason">{reason}</td>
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
            <p>그래프는 현재 KOICA 공공데이터 기반 1차 탐색 결과이며, 정책 판단이 아닌 사업기획 보조 지표로 해석합니다.</p>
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
      --bg: #f5f7fb;
      --surface: rgba(255,255,255,.84);
      --surface-solid: #ffffff;
      --ink: #172033;
      --sub: #687387;
      --line: #e6eaf2;
      --blue: #2563eb;
      --blue2: #0ea5e9;
      --green: #10b981;
      --navy: #0f172a;
      --rose: #e11d48;
      --shadow: 0 24px 70px rgba(15, 23, 42, .12);
      --soft-shadow: 0 14px 36px rgba(15, 23, 42, .08);
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{
      margin: 0;
      font-family: "Pretendard", "Malgun Gothic", "Apple SD Gothic Neo", Arial, sans-serif;
      background:
        radial-gradient(circle at 14% 5%, rgba(37,99,235,.14), transparent 25%),
        radial-gradient(circle at 86% 6%, rgba(16,185,129,.12), transparent 24%),
        linear-gradient(180deg, #f7f9ff 0%, var(--bg) 46%, #eef3fa 100%);
      color: var(--ink);
      letter-spacing: -0.02em;
    }}
    .shell {{
      width: min(1160px, calc(100% - 44px));
      margin: 0 auto;
    }}
    .nav {{
      height: 68px;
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
      background: conic-gradient(from 210deg, var(--blue), var(--green), var(--blue2), var(--blue));
      color: white;
      display: grid;
      place-items: center;
      font-weight: 900;
      box-shadow: 0 10px 24px rgba(37,99,235,.25);
    }}
    .team-pill {{
      padding: 9px 14px;
      border: 1px solid rgba(37,99,235,.18);
      background: rgba(255,255,255,.76);
      border-radius: 999px;
      color: var(--navy);
      font-size: 12px;
      font-weight: 900;
      box-shadow: 0 10px 24px rgba(15,23,42,.06);
    }}

    .hero-title {{
      margin: 22px 0 18px;
      padding: 44px 42px;
      border-radius: 38px;
      color: white;
      background:
        linear-gradient(135deg, rgba(15,23,42,.97) 0%, rgba(29,78,216,.94) 58%, rgba(14,165,233,.88) 100%);
      box-shadow: var(--shadow);
      position: relative;
      overflow: hidden;
    }}
    .hero-title::before {{
      content: "";
      position: absolute;
      right: -100px;
      top: -120px;
      width: 330px;
      height: 330px;
      border-radius: 999px;
      background: rgba(255,255,255,.13);
    }}
    .hero-title::after {{
      content: "";
      position: absolute;
      right: 92px;
      bottom: -56px;
      width: 160px;
      height: 160px;
      border-radius: 38px;
      background: linear-gradient(135deg, rgba(255,255,255,.18), rgba(255,255,255,.04));
      border: 1px solid rgba(255,255,255,.16);
      transform: rotate(12deg);
    }}
    .badge {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 8px 12px;
      border-radius: 999px;
      background: rgba(255,255,255,.12);
      border: 1px solid rgba(255,255,255,.22);
      font-size: 12px;
      font-weight: 780;
      color: rgba(255,255,255,.92);
      margin-bottom: 18px;
      position: relative;
      z-index: 1;
    }}
    .badge-dot {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: #7dd3fc;
      box-shadow: 0 0 0 6px rgba(125,211,252,.16);
    }}
    .hero-title h1 {{
      position: relative;
      z-index: 1;
      margin: 0;
      max-width: 1040px;
      font-size: clamp(38px, 5.3vw, 64px);
      line-height: 1.08;
      letter-spacing: -0.07em;
      font-weight: 930;
      white-space: normal;
    }}
    .hero-sub {{
      position: relative;
      z-index: 1;
      max-width: 920px;
      margin: 18px 0 0;
      color: rgba(255,255,255,.82);
      line-height: 1.65;
      font-size: 15px;
      font-weight: 500;
    }}

    .flip-zone {{
      display: grid;
      grid-template-columns: minmax(0, 1.25fr) minmax(280px, .75fr);
      gap: 18px;
      align-items: stretch;
      margin-bottom: 28px;
    }}
    .flip-card {{
      perspective: 1200px;
      min-height: 250px;
    }}
    .flip-inner {{
      position: relative;
      width: 100%;
      min-height: 250px;
      transition: transform .7s cubic-bezier(.2,.8,.2,1);
      transform-style: preserve-3d;
    }}
    .flip-card.flipped .flip-inner {{
      transform: rotateY(180deg);
    }}
    .flip-face {{
      position: absolute;
      inset: 0;
      border-radius: 30px;
      padding: 28px;
      backface-visibility: hidden;
      background: var(--surface-solid);
      border: 1px solid var(--line);
      box-shadow: var(--soft-shadow);
      overflow: hidden;
    }}
    .flip-face.front {{
      display: grid;
      align-content: center;
      background:
        linear-gradient(135deg, rgba(255,255,255,.96), rgba(255,255,255,.82)),
        radial-gradient(circle at 10% 10%, rgba(37,99,235,.08), transparent 30%);
    }}
    .flip-face.back {{
      transform: rotateY(180deg);
      background: #ffffff;
    }}
    .flip-face h2 {{
      margin: 0;
      color: var(--navy);
      font-size: 29px;
      letter-spacing: -0.055em;
      line-height: 1.24;
    }}
    .flip-face p {{
      margin: 13px 0 0;
      color: var(--sub);
      line-height: 1.65;
      font-size: 14px;
    }}
    .flip-actions {{
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      margin-top: 22px;
    }}
    .flip-btn {{
      border: 0;
      cursor: pointer;
      border-radius: 14px;
      padding: 12px 15px;
      background: var(--navy);
      color: white;
      font-size: 13px;
      font-weight: 850;
      box-shadow: 0 12px 24px rgba(15,23,42,.18);
    }}
    .flip-btn.secondary {{
      background: #eff6ff;
      color: var(--blue);
      box-shadow: none;
    }}
    .back-grid {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 12px;
      margin-top: 18px;
    }}
    .back-item {{
      border: 1px solid var(--line);
      border-radius: 18px;
      padding: 14px;
      background: #f8fafc;
    }}
    .back-item b {{
      display: block;
      color: var(--blue);
      font-size: 20px;
      margin-bottom: 6px;
    }}
    .back-item span {{
      color: var(--sub);
      font-size: 12.5px;
      line-height: 1.45;
    }}
    .metric-stack {{
      display: grid;
      gap: 12px;
    }}
    .metric {{
      background: var(--surface);
      backdrop-filter: blur(16px);
      border: 1px solid rgba(255,255,255,.9);
      border-radius: 26px;
      padding: 22px;
      box-shadow: var(--soft-shadow);
      position: relative;
      overflow: hidden;
    }}
    .metric label {{
      display: block;
      color: var(--sub);
      font-weight: 820;
      font-size: 12px;
      letter-spacing: .02em;
    }}
    .metric strong {{
      display: block;
      margin-top: 6px;
      color: var(--navy);
      font-size: 34px;
      line-height: 1;
      letter-spacing: -0.055em;
    }}
    .metric p {{
      margin: 8px 0 0;
      color: var(--sub);
      line-height: 1.5;
      font-size: 13px;
    }}

    .section {{ margin: 26px 0; }}
    .section-head {{
      display: flex;
      justify-content: space-between;
      align-items: flex-end;
      gap: 28px;
      margin-bottom: 14px;
    }}
    .eyebrow {{
      display: block;
      margin: 0 0 8px;
      color: var(--blue);
      font-size: 12px;
      font-weight: 900;
      letter-spacing: .08em;
      text-transform: uppercase;
    }}
    h2 {{
      margin: 0;
      color: var(--navy);
      font-size: clamp(23px, 2.7vw, 31px);
      line-height: 1.22;
      letter-spacing: -0.052em;
      font-weight: 900;
    }}
    .muted {{
      margin: 0;
      color: var(--sub);
      line-height: 1.6;
      font-size: 13.5px;
      max-width: 520px;
    }}

    .priority-grid {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 14px;
    }}
    .priority-card {{
      background: var(--surface-solid);
      border: 1px solid var(--line);
      border-radius: 28px;
      padding: 22px;
      box-shadow: var(--soft-shadow);
      transition: transform .2s ease, box-shadow .2s ease;
    }}
    .priority-card:hover {{ transform: translateY(-3px); box-shadow: var(--shadow); }}
    .priority-top {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 18px;
    }}
    .rank {{
      width: 38px;
      height: 38px;
      display: inline-grid;
      place-items: center;
      border-radius: 14px;
      background: #ecfeff;
      color: #0891b2;
      font-weight: 900;
      font-size: 13px;
    }}
    .country-flag {{
      font-size: 34px;
      filter: drop-shadow(0 8px 12px rgba(15,23,42,.12));
    }}
    .priority-card h3 {{
      margin: 0;
      font-size: 21px;
      color: var(--navy);
      letter-spacing: -0.045em;
    }}
    .priority-card p {{
      margin: 8px 0 16px;
      color: var(--sub);
      line-height: 1.48;
      font-size: 13.5px;
      min-height: 40px;
    }}
    .priority-bottom {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding-top: 14px;
      border-top: 1px solid var(--line);
    }}
    .priority-bottom span {{
      color: var(--sub);
      font-size: 12px;
      font-weight: 800;
    }}
    .priority-bottom strong {{
      color: var(--rose);
      font-size: 23px;
      letter-spacing: -0.045em;
    }}

    .chart-card {{
      background: var(--surface-solid);
      border: 1px solid var(--line);
      border-radius: 34px;
      box-shadow: var(--shadow);
      padding: 20px;
    }}
    .tabs {{
      display: flex;
      gap: 8px;
      margin-bottom: 16px;
      flex-wrap: wrap;
      padding: 4px;
      background: #f8fafc;
      border: 1px solid var(--line);
      border-radius: 18px;
      width: fit-content;
    }}
    .tab {{
      border: 0;
      background: transparent;
      color: var(--sub);
      padding: 10px 13px;
      border-radius: 14px;
      font-weight: 850;
      font-size: 13px;
      cursor: pointer;
    }}
    .tab.active {{
      background: var(--navy);
      color: white;
      box-shadow: 0 10px 22px rgba(15,23,42,.18);
    }}
    .chart-panel {{
      display: none;
      grid-template-columns: .72fr 1.55fr;
      gap: 18px;
      align-items: center;
    }}
    .chart-panel.active {{ display: grid; }}
    .chart-copy {{ padding: 20px 18px; }}
    .chart-copy span {{
      color: var(--blue);
      font-size: 12px;
      font-weight: 900;
    }}
    .chart-copy h2 {{
      margin-top: 8px;
      font-size: 24px;
      line-height: 1.34;
    }}
    .chart-copy p {{
      margin: 14px 0 0;
      color: var(--sub);
      line-height: 1.6;
      font-size: 13.5px;
    }}
    .chart-image-wrap {{
      background: #fbfdff;
      border: 1px solid var(--line);
      border-radius: 26px;
      padding: 12px;
    }}
    .chart-panel img {{
      width: 100%;
      display: block;
      border-radius: 18px;
    }}

    .table-card {{
      background: var(--surface-solid);
      border-radius: 34px;
      box-shadow: var(--shadow);
      border: 1px solid var(--line);
      overflow: hidden;
    }}
    .table-title {{
      padding: 24px 26px 12px;
      display: flex;
      justify-content: space-between;
      gap: 18px;
      align-items: flex-end;
    }}
    .table-wrap {{ overflow-x: auto; }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }}
    th {{
      color: #64748b;
      font-size: 11.5px;
      background: #f8fafc;
      text-align: left;
      padding: 13px 14px;
      white-space: nowrap;
      border-top: 1px solid var(--line);
    }}
    td {{
      padding: 14px;
      border-top: 1px solid var(--line);
      vertical-align: top;
    }}
    tbody tr:hover {{ background: #fbfdff; }}
    .table-rank {{
      width: 27px;
      height: 27px;
      display: inline-grid;
      place-items: center;
      border-radius: 10px;
      background: #eff6ff;
      color: var(--blue);
      font-weight: 900;
      font-size: 12px;
    }}
    .country-cell {{
      display: flex;
      align-items: center;
      gap: 9px;
      white-space: nowrap;
    }}
    .flag-sm {{
      font-size: 21px;
      line-height: 1;
    }}
    .score-pill {{
      display: inline-block;
      min-width: 48px;
      text-align: center;
      padding: 6px 9px;
      border-radius: 999px;
      background: #fff1f2;
      color: var(--rose);
      font-weight: 900;
      font-size: 12.5px;
    }}
    .reason {{
      min-width: 280px;
      color: var(--sub);
      line-height: 1.5;
      font-size: 12.5px;
    }}
    .note {{
      position: relative;
      overflow: hidden;
      background: linear-gradient(135deg, #101828, #172554);
      color: rgba(255,255,255,.88);
      border-radius: 32px;
      padding: 28px;
      line-height: 1.72;
      margin: 26px 0 52px;
      font-size: 14px;
      box-shadow: var(--shadow);
    }}
    .note strong {{
      color: #99f6e4;
      font-size: 15px;
    }}

    @media (max-width: 940px) {{
      .flip-zone, .chart-panel {{
        grid-template-columns: 1fr;
      }}
      .priority-grid {{
        grid-template-columns: 1fr;
      }}
      .hero-title {{
        padding: 32px;
      }}
      .hero-title h1 {{
        font-size: 40px;
      }}
      .section-head {{
        align-items: flex-start;
        flex-direction: column;
      }}
      .back-grid {{
        grid-template-columns: 1fr;
      }}
      .flip-card, .flip-inner {{
        min-height: 390px;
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

    <section class="hero-title">
      <div class="badge"><span class="badge-dot"></span> KOICA 공공데이터 기반 보건의료 ODA 분석</div>
      <h1>보건의료 ODA의 수요와 공백을 데이터로 찾다</h1>
      <p class="hero-sub">
        국가별 KOICA 보건지원 이력과 협력국 개발지표를 결합해 보건의료 ODA 수요-지원 불균형 가능성을 탐색하고,
        국가별 맞춤형 디지털헬스·보건사업 유형을 제안합니다.
      </p>
    </section>

    <section class="flip-zone">
      <div class="flip-card" id="infoCard">
        <div class="flip-inner">
          <div class="flip-face front">
            <span class="eyebrow">Interactive Overview</span>
            <h2>분석결과와 분석방식을 카드로 확인하세요</h2>
            <p>아래 버튼을 누르면 카드가 뒤집히면서 1차 분석 결과 또는 분석 방법 요약이 나타납니다.</p>
            <div class="flip-actions">
              <button class="flip-btn" onclick="showFlip('result')">분석결과 보기</button>
              <button class="flip-btn secondary" onclick="showFlip('method')">분석 방식보기</button>
            </div>
          </div>
          <div class="flip-face back" id="flipBack">
            <span class="eyebrow" id="flipEyebrow">Analysis Result</span>
            <h2 id="flipTitle">1차 분석 결과</h2>
            <p id="flipDesc">
              KOICA 원본 데이터에서 보건 관련 ODA 사업 833건을 필터링했고, 협력국 개발지표와 결합해 국가별 보건의료 ODA 수요-지원 불균형 점수를 산출했습니다.
            </p>
            <div class="back-grid" id="flipGrid">
              <div class="back-item"><b>833</b><span>보건·의료 관련 ODA 사업</span></div>
              <div class="back-item"><b>{html.escape(str(df.iloc[0].get("country","-")))}</b><span>현재 우선검토 점수 1위 국가</span></div>
              <div class="back-item"><b>{fmt_num(df.iloc[0].get("oda_gap_score"))}</b><span>상위 국가 불균형 점수</span></div>
            </div>
            <div class="flip-actions">
              <button class="flip-btn secondary" onclick="resetFlip()">처음으로</button>
            </div>
          </div>
        </div>
      </div>

      <aside class="metric-stack">
        <div class="metric">
          <label>Filtered Health ODA Projects</label>
          <strong>833</strong>
          <p>KOICA ODA 실적보고 로데이터에서 보건·의료 관련 사업을 탐색적으로 필터링했습니다.</p>
        </div>
        <div class="metric">
          <label>Priority Candidate Countries</label>
          <strong>{len(df)}</strong>
          <p>개발취약성과 KOICA 보건지원 수준을 결합해 우선검토 후보 국가를 도출했습니다.</p>
        </div>
      </aside>
    </section>

    <section class="section" id="results">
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
      본 점수는 특정 국가에 대한 지원 필요성을 단정하는 정책 판단 지표가 아니라,
      KOICA 공공데이터를 활용해 보건의료 ODA 수요와 사업 공백 가능성을 탐색하는 의사결정 보조 지표입니다.
      향후 산모사망률, 영아사망률, 기대수명, 의료인력, 병상 수, 예방접종률 등 보건지표를 추가해 보건수요 점수로 고도화할 수 있습니다.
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

    const card = document.getElementById('infoCard');
    const eyebrow = document.getElementById('flipEyebrow');
    const title = document.getElementById('flipTitle');
    const desc = document.getElementById('flipDesc');
    const grid = document.getElementById('flipGrid');

    function showFlip(type) {{
      if (type === 'result') {{
        eyebrow.textContent = 'Analysis Result';
        title.textContent = '1차 분석 결과';
        desc.textContent = 'KOICA 원본 데이터에서 보건 관련 ODA 사업 833건을 필터링했고, 협력국 개발지표와 결합해 국가별 보건의료 ODA 수요-지원 불균형 점수를 산출했습니다.';
        grid.innerHTML = `
          <div class="back-item"><b>833</b><span>보건·의료 관련 ODA 사업</span></div>
          <div class="back-item"><b>{html.escape(str(df.iloc[0].get("country","-")))}</b><span>현재 우선검토 점수 1위 국가</span></div>
          <div class="back-item"><b>{fmt_num(df.iloc[0].get("oda_gap_score"))}</b><span>상위 국가 불균형 점수</span></div>
        `;
      }} else {{
        eyebrow.textContent = 'Analysis Method';
        title.textContent = '분석 방식 요약';
        desc.textContent = 'ODA 실적보고 로데이터에서 보건 관련 사업을 추출하고, 협력국 개발지표를 결합해 개발취약성 점수와 KOICA 보건지원 점수를 계산했습니다.';
        grid.innerHTML = `
          <div class="back-item"><b>1</b><span>KOICA 데이터 수집 및 병합</span></div>
          <div class="back-item"><b>2</b><span>보건·의료 키워드 기반 사업 필터링</span></div>
          <div class="back-item"><b>3</b><span>수요-지원 불균형 점수 및 추천 유형 산출</span></div>
        `;
      }}
      card.classList.add('flipped');
    }}

    function resetFlip() {{
      card.classList.remove('flipped');
    }}
  </script>
</body>
</html>
"""
    (WEB_DIR / "index.html").write_text(html_text, encoding="utf-8")
    print("플립 카드 + 국기 UI로 교체 완료")
    print(f"- {WEB_DIR / 'index.html'}")
    print("브라우저에서 새로고침하거나 web/index.html을 다시 열어 확인하세요.")

if __name__ == "__main__":
    main()
