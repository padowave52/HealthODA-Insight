from pathlib import Path
import pandas as pd
import shutil
import html
import json

OUTPUT_TABLE_DIR = Path("outputs/tables")
OUTPUT_FIGURE_DIR = Path("outputs/figures")
WEB_DIR = Path("web")
ASSET_DIR = WEB_DIR / "assets"

WEB_DIR.mkdir(parents=True, exist_ok=True)
ASSET_DIR.mkdir(parents=True, exist_ok=True)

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

    # copy figures
    for fname in [
        "top_oda_gap_score.png",
        "vulnerability_vs_support.png",
        "region_mean_gap_score.png",
    ]:
        copy_if_exists(OUTPUT_FIGURE_DIR / fname, ASSET_DIR / fname)

    # top cards
    top3 = df.sort_values("oda_gap_score", ascending=False).head(3).copy()
    top_cards = []
    for i, (_, r) in enumerate(top3.iterrows(), start=1):
        top_cards.append(f"""
          <article class="priority-card">
            <div class="rank">0{i}</div>
            <div>
              <h3>{html.escape(str(r.get("country","")))}</h3>
              <p>{html.escape(str(r.get("recommended_service","")))}</p>
            </div>
            <strong>{fmt_num(r.get("oda_gap_score"))}</strong>
          </article>
        """)

    # table rows
    rows_html = []
    for i, (_, r) in enumerate(df.head(12).iterrows(), start=1):
        country = html.escape(str(r.get("country", "")))
        service = html.escape(str(r.get("recommended_service", "")))
        reason = html.escape(str(r.get("recommendation_reason", "")))
        gap = fmt_num(r.get("oda_gap_score"))
        vuln = fmt_num(r.get("vulnerability_score"))
        support = fmt_num(r.get("koica_health_support_score"))
        count = int(r.get("health_project_count", 0)) if pd.notna(r.get("health_project_count", 0)) else 0
        rows_html.append(f"""
          <tr>
            <td><span class="table-rank">{i}</span></td>
            <td><strong>{country}</strong></td>
            <td>{count}건</td>
            <td>{vuln}</td>
            <td>{support}</td>
            <td><span class="score-pill">{gap}</span></td>
            <td>{service}</td>
            <td class="reason">{reason}</td>
          </tr>
        """)

    # chart tabs data existence
    chart_blocks = []
    charts = [
        ("top_oda_gap_score.png", "우선검토 국가", "수요-지원 불균형 점수가 높은 국가를 우선 탐색합니다."),
        ("vulnerability_vs_support.png", "취약성-지원 비교", "개발취약성과 KOICA 보건지원 수준의 상대적 위치를 확인합니다."),
        ("region_mean_gap_score.png", "지역별 평균", "지역 단위의 평균 불균형 점수를 비교합니다."),
    ]
    for idx, (fname, title, desc) in enumerate(charts):
        active = " active" if idx == 0 else ""
        chart_blocks.append(f"""
          <div class="chart-panel{active}" data-panel="{idx}">
            <div class="chart-copy">
              <p class="eyebrow">{title}</p>
              <h2>{desc}</h2>
            </div>
            <img src="assets/{fname}" alt="{title}">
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
      --navy: #14213d;
      --ink: #202635;
      --muted: #697386;
      --line: #e5e8ef;
      --bg: #f3f6fb;
      --card: #ffffff;
      --accent: #2f80ed;
      --accent2: #00a896;
      --warm: #f5b942;
      --danger: #ef476f;
      --shadow: 0 18px 45px rgba(20, 33, 61, .12);
      --radius: 24px;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Malgun Gothic", "Apple SD Gothic Neo", Arial, sans-serif;
      background:
        radial-gradient(circle at 10% 0%, rgba(47,128,237,.12), transparent 30%),
        radial-gradient(circle at 90% 12%, rgba(0,168,150,.12), transparent 28%),
        var(--bg);
      color: var(--ink);
    }}
    a {{ color: inherit; }}
    .shell {{
      width: min(1180px, calc(100% - 40px));
      margin: 0 auto;
    }}
    .nav {{
      height: 72px;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }}
    .brand {{
      display: flex;
      align-items: center;
      gap: 12px;
      font-weight: 800;
      letter-spacing: -.02em;
      color: var(--navy);
    }}
    .logo {{
      width: 38px;
      height: 38px;
      border-radius: 12px;
      background: linear-gradient(135deg, var(--accent), var(--accent2));
      display: grid;
      place-items: center;
      color: white;
      font-weight: 900;
    }}
    .nav small {{
      color: var(--muted);
      font-weight: 600;
    }}
    .hero {{
      display: grid;
      grid-template-columns: 1.1fr .9fr;
      gap: 28px;
      align-items: stretch;
      padding: 32px 0 18px;
    }}
    .hero-main {{
      background: linear-gradient(135deg, #13213f 0%, #224a75 52%, #12796f 100%);
      border-radius: 34px;
      padding: 46px;
      color: white;
      box-shadow: var(--shadow);
      position: relative;
      overflow: hidden;
      min-height: 420px;
    }}
    .hero-main::after {{
      content: "";
      position: absolute;
      width: 360px;
      height: 360px;
      right: -120px;
      top: -90px;
      border-radius: 50%;
      background: rgba(255,255,255,.11);
    }}
    .badge {{
      display: inline-flex;
      gap: 8px;
      align-items: center;
      padding: 9px 13px;
      border: 1px solid rgba(255,255,255,.28);
      background: rgba(255,255,255,.12);
      border-radius: 999px;
      font-size: 13px;
      font-weight: 700;
      margin-bottom: 24px;
    }}
    .hero h1 {{
      margin: 0;
      font-size: clamp(38px, 6vw, 72px);
      line-height: .98;
      letter-spacing: -.055em;
    }}
    .hero p {{
      margin: 22px 0 0;
      max-width: 720px;
      color: rgba(255,255,255,.86);
      line-height: 1.8;
      font-size: 17px;
    }}
    .hero-actions {{
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      margin-top: 30px;
    }}
    .btn {{
      border: none;
      border-radius: 14px;
      padding: 13px 18px;
      font-weight: 800;
      background: white;
      color: var(--navy);
      box-shadow: 0 8px 24px rgba(0,0,0,.12);
    }}
    .btn.secondary {{
      background: rgba(255,255,255,.14);
      color: white;
      border: 1px solid rgba(255,255,255,.25);
    }}
    .hero-side {{
      display: grid;
      gap: 16px;
    }}
    .metric {{
      background: rgba(255,255,255,.72);
      backdrop-filter: blur(14px);
      border: 1px solid rgba(255,255,255,.9);
      border-radius: 28px;
      padding: 26px;
      box-shadow: var(--shadow);
    }}
    .metric span {{
      color: var(--muted);
      font-weight: 800;
      font-size: 13px;
    }}
    .metric strong {{
      display: block;
      font-size: 42px;
      margin-top: 8px;
      letter-spacing: -.04em;
      color: var(--navy);
    }}
    .metric p {{
      color: var(--muted);
      margin: 8px 0 0;
      line-height: 1.6;
    }}
    .section {{
      margin: 28px 0;
    }}
    .section-head {{
      display: flex;
      align-items: end;
      justify-content: space-between;
      gap: 20px;
      margin-bottom: 16px;
    }}
    .eyebrow {{
      margin: 0 0 8px;
      color: var(--accent);
      font-size: 13px;
      font-weight: 900;
      letter-spacing: .08em;
      text-transform: uppercase;
    }}
    h2 {{
      margin: 0;
      font-size: clamp(24px, 3vw, 34px);
      letter-spacing: -.035em;
      color: var(--navy);
    }}
    .muted {{
      color: var(--muted);
      line-height: 1.7;
    }}
    .pipeline {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 14px;
    }}
    .step {{
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      padding: 24px;
      box-shadow: 0 10px 28px rgba(20,33,61,.06);
      min-height: 170px;
    }}
    .step b {{
      display: inline-grid;
      place-items: center;
      width: 34px;
      height: 34px;
      border-radius: 12px;
      background: #edf5ff;
      color: var(--accent);
      margin-bottom: 18px;
    }}
    .step h3 {{
      margin: 0 0 10px;
      font-size: 18px;
      color: var(--navy);
    }}
    .step p {{
      margin: 0;
      color: var(--muted);
      line-height: 1.65;
      font-size: 14px;
    }}
    .priority-grid {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 16px;
    }}
    .priority-card {{
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      padding: 24px;
      box-shadow: var(--shadow);
      display: grid;
      grid-template-columns: auto 1fr auto;
      gap: 16px;
      align-items: start;
    }}
    .rank {{
      width: 44px;
      height: 44px;
      display: grid;
      place-items: center;
      border-radius: 15px;
      background: #fff4d6;
      color: #9a6500;
      font-weight: 900;
    }}
    .priority-card h3 {{
      margin: 0;
      color: var(--navy);
      font-size: 22px;
    }}
    .priority-card p {{
      margin: 8px 0 0;
      color: var(--muted);
      line-height: 1.5;
      font-size: 14px;
    }}
    .priority-card strong {{
      color: var(--danger);
      font-size: 26px;
    }}
    .chart-card {{
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 32px;
      box-shadow: var(--shadow);
      padding: 22px;
    }}
    .tabs {{
      display: flex;
      gap: 8px;
      margin-bottom: 16px;
      flex-wrap: wrap;
    }}
    .tab {{
      border: 1px solid var(--line);
      background: #f8fafc;
      padding: 11px 15px;
      border-radius: 999px;
      font-weight: 800;
      color: var(--muted);
      cursor: pointer;
    }}
    .tab.active {{
      background: var(--navy);
      color: white;
      border-color: var(--navy);
    }}
    .chart-panel {{
      display: none;
      grid-template-columns: .85fr 1.6fr;
      gap: 22px;
      align-items: center;
    }}
    .chart-panel.active {{
      display: grid;
    }}
    .chart-copy {{
      padding: 20px;
    }}
    .chart-copy h2 {{
      font-size: 26px;
      line-height: 1.35;
    }}
    .chart-panel img {{
      width: 100%;
      border-radius: 22px;
      border: 1px solid var(--line);
      background: white;
    }}
    .table-card {{
      background: var(--card);
      border-radius: 32px;
      box-shadow: var(--shadow);
      border: 1px solid var(--line);
      overflow: hidden;
    }}
    .table-title {{
      padding: 26px 28px 12px;
      display: flex;
      justify-content: space-between;
      gap: 16px;
      align-items: end;
    }}
    .table-wrap {{
      overflow-x: auto;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }}
    th {{
      color: var(--muted);
      font-size: 12px;
      letter-spacing: -.01em;
      background: #f8fafc;
      text-align: left;
      padding: 14px 16px;
      white-space: nowrap;
    }}
    td {{
      padding: 16px;
      border-top: 1px solid var(--line);
      vertical-align: top;
    }}
    .table-rank {{
      width: 28px;
      height: 28px;
      display: inline-grid;
      place-items: center;
      border-radius: 10px;
      background: #edf5ff;
      color: var(--accent);
      font-weight: 900;
    }}
    .score-pill {{
      display: inline-block;
      min-width: 52px;
      text-align: center;
      padding: 7px 10px;
      border-radius: 999px;
      background: #fff0f4;
      color: var(--danger);
      font-weight: 900;
    }}
    .reason {{
      min-width: 280px;
      color: var(--muted);
      line-height: 1.55;
    }}
    .note {{
      background: #101828;
      color: white;
      border-radius: 30px;
      padding: 30px;
      line-height: 1.8;
      margin: 28px 0 56px;
    }}
    .note strong {{
      color: #8ee3d0;
    }}
    @media (max-width: 920px) {{
      .hero, .chart-panel {{
        grid-template-columns: 1fr;
      }}
      .pipeline, .priority-grid {{
        grid-template-columns: 1fr;
      }}
      .hero-main {{
        padding: 32px;
      }}
    }}
  </style>
</head>
<body>
  <div class="shell">
    <nav class="nav">
      <div class="brand"><div class="logo">H</div> HealthODA Insight</div>
      <small>KOICA public data challenge MVP</small>
    </nav>

    <section class="hero">
      <div class="hero-main">
        <div class="badge">KOICA 공공데이터 기반 · 보건의료 ODA 분석</div>
        <h1>보건의료 ODA의<br>수요와 공백을<br>데이터로 찾다</h1>
        <p>
          국가별 KOICA 보건지원 이력과 협력국 개발지표를 결합해
          보건의료 ODA 수요-지원 불균형 가능성을 탐색하고,
          국가별 맞춤형 디지털헬스·보건사업 유형을 제안합니다.
        </p>
        <div class="hero-actions">
          <button class="btn" onclick="document.querySelector('#results').scrollIntoView({{behavior:'smooth'}})">분석 결과 보기</button>
          <button class="btn secondary" onclick="document.querySelector('#method').scrollIntoView({{behavior:'smooth'}})">분석 방식 보기</button>
        </div>
      </div>

      <aside class="hero-side">
        <div class="metric">
          <span>Filtered Health ODA Projects</span>
          <strong>833</strong>
          <p>KOICA ODA 실적보고 로데이터에서 보건·의료 관련 사업을 탐색적으로 필터링했습니다.</p>
        </div>
        <div class="metric">
          <span>Priority Countries</span>
          <strong>{len(df)}</strong>
          <p>개발취약성과 KOICA 보건지원 수준을 결합해 상위 후보 국가를 도출했습니다.</p>
        </div>
      </aside>
    </section>

    <section class="section" id="method">
      <div class="section-head">
        <div>
          <p class="eyebrow">Method</p>
          <h2>데이터가 서비스로 이어지는 흐름</h2>
        </div>
        <p class="muted">초기 MVP는 설명 가능한 규칙 기반 점수화로 구현하고, 향후 World Bank/WHO 보건지표와 ML 모델로 고도화합니다.</p>
      </div>
      <div class="pipeline">
        <div class="step"><b>1</b><h3>KOICA 데이터 수집</h3><p>ODA 실적보고, 사업분야별 실적, 국별사업 자료, 협력국 지표를 통합합니다.</p></div>
        <div class="step"><b>2</b><h3>보건사업 필터링</h3><p>보건, 의료, 감염병, 모자보건, 병원, 의료기기 관련 사업을 추출합니다.</p></div>
        <div class="step"><b>3</b><h3>불균형 점수 산출</h3><p>개발취약성은 높지만 보건지원이 낮은 국가를 우선검토 후보로 계산합니다.</p></div>
        <div class="step"><b>4</b><h3>사업 유형 추천</h3><p>모자보건, 감염병 대응, 의료인력 교육, 디지털헬스 등 사업 방향을 제안합니다.</p></div>
      </div>
    </section>

    <section class="section" id="results">
      <div class="section-head">
        <div>
          <p class="eyebrow">Priority Snapshot</p>
          <h2>우선검토 상위 국가</h2>
        </div>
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
          <p class="eyebrow">Recommendation Table</p>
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
  </script>
</body>
</html>
"""
    (WEB_DIR / "index.html").write_text(html_text, encoding="utf-8")
    print("세련된 MVP 웹페이지로 교체 완료")
    print(f"- {WEB_DIR / 'index.html'}")
    print("web/index.html을 새로고침하거나 다시 열어 확인하세요.")

if __name__ == "__main__":
    main()
