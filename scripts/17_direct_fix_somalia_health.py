from pathlib import Path
import json
import urllib.parse
import urllib.request
import pandas as pd
import numpy as np
import html
import shutil
import re

PROCESSED_DIR = Path("data/processed")
EXTERNAL_DIR = Path("data/external")
OUTPUT_TABLE_DIR = Path("outputs/tables")
OUTPUT_FIGURE_DIR = Path("outputs/figures")
WEB_DIR = Path("web")
ASSET_DIR = WEB_DIR / "assets"

for d in [PROCESSED_DIR, EXTERNAL_DIR, OUTPUT_TABLE_DIR, WEB_DIR, ASSET_DIR]:
    d.mkdir(parents=True, exist_ok=True)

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

# 표 상위권에서 자주 문제나는 국가를 ISO3로 직접 보정
KOR_TO_ISO3 = {
    "남수단": "SSD",
    "소말리아": "SOM",
    "중앙아프리카": "CAF",
    "중앙아프리카공화국": "CAF",
    "차드": "TCD",
    "에리트레아": "ERI",
    "기니": "GIN",
    "기니비사우": "GNB",
    "부르키나파소": "BFA",
    "부르키나 파소": "BFA",
    "부룬디": "BDI",
    "말리": "MLI",
    "예멘": "YEM",
    "니제르": "NER",
    "콩고민주공화국": "COD",
    "콩고 민주 공화국": "COD",
    "수단": "SDN",
    "모잠비크": "MOZ",
    "라이베리아": "LBR",
    "시에라리온": "SLE",
    "아프가니스탄": "AFG",
    "아이티": "HTI",
}

COUNTRY_CODE_MAP = {
    "남수단": "ss", "소말리아": "so", "중앙아프리카": "cf", "중앙아프리카공화국": "cf",
    "차드": "td", "에리트레아": "er", "기니비사우": "gw", "기니": "gn",
    "부룬디": "bi", "부르키나파소": "bf", "부르키나 파소": "bf",
    "말리": "ml", "예멘": "ye", "니제르": "ne", "콩고민주공화국": "cd", "콩고 민주 공화국": "cd",
    "수단": "sd", "모잠비크": "mz", "라이베리아": "lr", "시에라리온": "sl",
    "아프가니스탄": "af", "아이티": "ht"
}

HEALTH_COLS = list(INDICATORS.keys())

def fetch_latest_by_iso3(iso3, start_year=2010, end_year=2023):
    out = {"countryiso3code": iso3}
    out_years = {}
    for label, code in INDICATORS.items():
        params = {"format": "json", "per_page": 20000, "date": f"{start_year}:{end_year}"}
        url = f"https://api.worldbank.org/v2/country/{iso3}/indicator/{code}?" + urllib.parse.urlencode(params)
        try:
            with urllib.request.urlopen(url, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            rows = data[1] if isinstance(data, list) and len(data) > 1 else []
            valid = [r for r in rows if r.get("value") is not None]
            if valid:
                valid.sort(key=lambda r: int(r.get("date", 0)), reverse=True)
                r = valid[0]
                out[label] = r.get("value")
                out_years[f"{label}_year"] = int(r.get("date"))
                if "country_name_wb" not in out:
                    out["country_name_wb"] = (r.get("country") or {}).get("value")
            else:
                out[label] = np.nan
                out_years[f"{label}_year"] = np.nan
        except Exception:
            out[label] = np.nan
            out_years[f"{label}_year"] = np.nan
    out.update(out_years)
    return out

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

def fmt_num(x, digits=1):
    try:
        if pd.isna(x):
            return "-"
        return f"{float(x):.{digits}f}"
    except Exception:
        return "-"

def recommendation(row):
    maternal = row.get("maternal_mortality", np.nan)
    infant = row.get("infant_mortality", np.nan)
    tb = row.get("tb_incidence", np.nan)
    dpt = row.get("dpt_immunization", np.nan)
    beds = row.get("hospital_beds_per_1000", np.nan)
    docs = row.get("physicians_per_1000", np.nan)
    gap = row.get("enhanced_gap_score", np.nan)

    if pd.notna(maternal) and pd.notna(infant) and maternal >= 300 and infant >= 35:
        return "모자보건·아동건강 디지털 모니터링"
    if pd.notna(tb) and tb >= 150:
        return "감염병 대응·결핵 관리 대시보드"
    if pd.notna(dpt) and dpt < 80:
        return "예방접종 추적·지역보건 알림 시스템"
    if (pd.notna(beds) and beds < 1.0) or (pd.notna(docs) and docs < 0.5):
        return "의료인프라·의료인력 역량강화"
    if pd.notna(gap) and gap >= 70:
        return "보건의료 ODA 우선 파일럿 사업"
    return "기존 보건사업 성과 모니터링"

def reason_health_html(row):
    pairs = [
        ("산모사망률", "maternal_mortality"),
        ("영아사망률", "infant_mortality"),
        ("기대수명", "life_expectancy"),
        ("의사 수", "physicians_per_1000"),
        ("병상 수", "hospital_beds_per_1000"),
        ("DPT 예방접종률", "dpt_immunization"),
        ("결핵 발생률", "tb_incidence"),
        ("보건수요 점수", "health_need_score"),
        ("불균형 점수", "enhanced_gap_score"),
    ]
    lines = []
    for label, col in pairs:
        if col in row and pd.notna(row[col]):
            lines.append(f"<strong>{label}</strong> {fmt_num(row[col])}")
    if not lines:
        lines.append("<strong>보건지표</strong> 최신값 부족")
        if "enhanced_gap_score" in row and pd.notna(row["enhanced_gap_score"]):
            lines.append(f"<strong>불균형 점수</strong> {fmt_num(row['enhanced_gap_score'])}")
    return "<br>".join(lines)

def flag_img(country, size="w80", cls="flag-table-large"):
    code = COUNTRY_CODE_MAP.get(str(country).strip())
    alt = html.escape(str(country))
    if code:
        return f'<img class="{cls}" src="https://flagcdn.com/{size}/{code}.png" alt="{alt} 국기" loading="lazy">'
    return '<span class="flag-fallback">🌐</span>'

def copy_if_exists(src, dst):
    if src.exists():
        shutil.copy2(src, dst)

def main():
    enhanced_path = PROCESSED_DIR / "enhanced_country_health_oda_scores.csv"
    base_path = PROCESSED_DIR / "country_health_oda_scores.csv"

    if enhanced_path.exists():
        df = pd.read_csv(enhanced_path, encoding="utf-8-sig")
    elif base_path.exists():
        df = pd.read_csv(base_path, encoding="utf-8-sig")
    else:
        raise FileNotFoundError("data/processed/enhanced_country_health_oda_scores.csv 또는 country_health_oda_scores.csv가 없습니다.")

    for col in HEALTH_COLS:
        if col not in df.columns:
            df[col] = np.nan

    # direct ISO3 health fetch for missing/partial countries
    direct_rows = []
    for country, iso3 in KOR_TO_ISO3.items():
        mask = df["country"].astype(str).str.strip().eq(country)
        if not mask.any():
            continue

        need_fill = df.loc[mask, HEALTH_COLS].isna().all(axis=1).any() or df.loc[mask, "health_need_score"].isna().any() if "health_need_score" in df.columns else True
        if need_fill:
            print(f"World Bank 직접 조회: {country} ({iso3})")
            fetched = fetch_latest_by_iso3(iso3)
            fetched["country"] = country
            direct_rows.append(fetched)
            for col in HEALTH_COLS:
                if col in fetched and pd.notna(fetched[col]):
                    df.loc[mask, col] = df.loc[mask, col].fillna(fetched[col])
            if "country_name_wb" not in df.columns:
                df["country_name_wb"] = np.nan
            if "countryiso3code" not in df.columns:
                df["countryiso3code"] = np.nan
            df.loc[mask, "country_name_wb"] = df.loc[mask, "country_name_wb"].fillna(fetched.get("country_name_wb"))
            df.loc[mask, "countryiso3code"] = df.loc[mask, "countryiso3code"].fillna(iso3)

    pd.DataFrame(direct_rows).to_csv(EXTERNAL_DIR / "worldbank_direct_country_fills.csv", index=False, encoding="utf-8-sig")

    # Recalculate health_need_score across current df
    for col in HEALTH_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    parts = []
    for col in ["infant_mortality", "under5_mortality", "maternal_mortality", "tb_incidence"]:
        parts.append(minmax_high(df[col]))
    for col in ["life_expectancy", "physicians_per_1000", "nurses_midwives_per_1000", "hospital_beds_per_1000", "dpt_immunization", "measles_immunization", "health_expenditure_pc"]:
        parts.append(minmax_low(df[col]))

    df["health_need_score"] = pd.concat(parts, axis=1).mean(axis=1)

    for col in ["vulnerability_score", "koica_health_support_score", "oda_gap_score"]:
        if col not in df.columns:
            df[col] = np.nan

    df["enhanced_gap_score"] = (
        df["health_need_score"] * 0.55
        + df["vulnerability_score"] * 0.25
        + (100 - df["koica_health_support_score"]) * 0.20
    )
    df["enhanced_gap_score"] = df["enhanced_gap_score"].fillna(df["oda_gap_score"])
    df["enhanced_recommended_service"] = df.apply(recommendation, axis=1)
    df["enhanced_recommendation_reason"] = df.apply(lambda r: re.sub("<[^>]+>", " / ", reason_health_html(r)), axis=1)

    df.to_csv(PROCESSED_DIR / "enhanced_country_health_oda_scores.csv", index=False, encoding="utf-8-sig")

    top_cols = [
        "country", "국가명(WB)", "country_name_wb", "countryiso3code",
        "health_project_count", "vulnerability_score", "health_need_score",
        "koica_health_support_score", "oda_gap_score", "enhanced_gap_score",
        "life_expectancy", "infant_mortality", "under5_mortality", "maternal_mortality",
        "physicians_per_1000", "hospital_beds_per_1000", "dpt_immunization", "tb_incidence",
        "enhanced_recommended_service", "enhanced_recommendation_reason"
    ]
    top_cols = [c for c in top_cols if c in df.columns]
    top20 = df.sort_values("enhanced_gap_score", ascending=False).head(20)[top_cols]
    top20.to_csv(OUTPUT_TABLE_DIR / "top20_enhanced_recommendation_table.csv", index=False, encoding="utf-8-sig")

    # Rebuild dashboard table
    for fname in ["top_oda_gap_score.png", "vulnerability_vs_support.png", "region_mean_gap_score.png", "ml_feature_importance.png", "shap_feature_importance.png"]:
        copy_if_exists(OUTPUT_FIGURE_DIR / fname, ASSET_DIR / fname)

    webdf = top20.reset_index(drop=True)

    top_cards = []
    for i, (_, r) in enumerate(webdf.head(3).iterrows(), start=1):
        country = str(r.get("country",""))
        top_cards.append(f"""
        <article class="priority-card">
          <div class="priority-top"><span class="rank">0{i}</span>{flag_img(country, size="w80", cls="flag-large")}</div>
          <h3>{html.escape(country)}</h3>
          <p>{html.escape(str(r.get("enhanced_recommended_service","")))}</p>
          <div class="priority-bottom"><span>고도화 불균형 점수</span><strong>{fmt_num(r.get("enhanced_gap_score"))}</strong></div>
        </article>
        """)

    rows = []
    for i, (_, r) in enumerate(webdf.head(12).iterrows(), start=1):
        country = str(r.get("country",""))
        count = int(r.get("health_project_count", 0)) if pd.notna(r.get("health_project_count", 0)) else 0
        rows.append(f"""
        <tr>
          <td class="center-cell"><span class="table-rank">{i}</span></td>
          <td class="country-cell-wrap"><div class="country-cell">{flag_img(country, size="w80", cls="flag-table-large")}<strong>{html.escape(country)}</strong></div></td>
          <td class="center-cell data-text">{count}</td>
          <td class="center-cell data-text">{fmt_num(r.get("health_need_score"))}</td>
          <td class="center-cell data-text">{fmt_num(r.get("koica_health_support_score"))}</td>
          <td class="center-cell"><span class="score-pill">{fmt_num(r.get("enhanced_gap_score"))}</span></td>
          <td class="service-one-line">{html.escape(str(r.get("enhanced_recommended_service","")))}</td>
          <td class="reason">{reason_health_html(r)}</td>
        </tr>
        """)

    html_text = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>HealthODA Insight</title>
<style>
:root{{--bg:#f6f8fc;--surface:#fff;--ink:#10213d;--sub:#66748b;--line:#e7ecf4;--blue:#2a63f6;--navy:#11284f;--rose:#eb4d6d;--shadow:0 18px 42px rgba(17,40,79,.08)}}
*{{box-sizing:border-box}} body{{margin:0;font-family:"Pretendard","Malgun Gothic",Arial,sans-serif;color:var(--ink);background:radial-gradient(circle at 10% 4%,rgba(42,99,246,.08),transparent 24%),radial-gradient(circle at 90% 5%,rgba(16,185,129,.08),transparent 22%),var(--bg)}}
.shell{{width:min(1180px,calc(100% - 42px));margin:0 auto;padding-bottom:40px}} .nav{{height:66px;display:flex;align-items:center;justify-content:space-between}}
.brand{{display:flex;align-items:center;gap:10px;font-weight:850;color:var(--navy);font-size:15px}} .logo{{width:34px;height:34px;border-radius:12px;background:linear-gradient(135deg,#2a63f6,#0ea5e9);color:#fff;display:grid;place-items:center;font-weight:900}}
.team-pill{{padding:9px 14px;border:1px solid rgba(42,99,246,.14);background:rgba(255,255,255,.86);border-radius:999px;color:var(--navy);font-size:12px;font-weight:900}}
.hero-plain{{padding:18px 2px 6px}} .hero-badge{{display:inline-flex;align-items:center;gap:8px;padding:7px 11px;border-radius:999px;background:#eef4ff;color:var(--blue);font-size:11.5px;font-weight:850;border:1px solid #dfe9ff;margin-bottom:12px}}
.hero-dot{{width:7px;height:7px;border-radius:50%;background:var(--blue)}} .hero-plain h1{{margin:0;color:var(--navy);font-size:clamp(28px,4.2vw,48px);line-height:1.16;letter-spacing:-.06em;font-weight:930}}
.hero-plain p{{margin:12px 0 0;color:var(--sub);font-size:13.6px;line-height:1.65;white-space:nowrap}} .overview-grid{{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(280px,.75fr);gap:18px;margin-top:20px;align-items:stretch}}
.card,.table-card{{background:var(--surface);border:1px solid var(--line);border-radius:30px;box-shadow:var(--shadow)}} .method-card{{padding:28px 28px 20px}} .eyebrow{{display:block;color:var(--blue);font-size:12px;font-weight:900;letter-spacing:.08em;text-transform:uppercase;margin-bottom:10px}}
h2{{margin:0;color:var(--navy);font-size:clamp(22px,2.5vw,30px);line-height:1.22;letter-spacing:-.045em;font-weight:900}} .method-card>p{{margin:12px 0 0;color:var(--sub);font-size:13.8px;line-height:1.68}}
.method-steps{{margin-top:18px;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}} .method-step{{background:#f9fbff;border:1px solid var(--line);border-radius:20px;padding:16px 14px}} .method-step b{{display:block;color:var(--blue);font-size:18px;margin-bottom:8px}} .method-step span{{color:var(--sub);font-size:13px;line-height:1.5}}
.metric-stack{{display:grid;gap:14px}} .metric{{padding:22px}} .metric label{{display:block;color:var(--sub);font-weight:820;font-size:12px;margin-bottom:8px}} .metric strong{{display:block;color:var(--navy);font-size:32px;line-height:1;letter-spacing:-.05em}} .metric p{{margin:10px 0 0;color:var(--sub);line-height:1.56;font-size:13.3px}}
.section{{margin-top:28px}} .section-head{{display:flex;justify-content:space-between;gap:20px;align-items:end;margin-bottom:14px}} .muted{{margin:0;color:var(--sub);line-height:1.58;font-size:13.4px;white-space:nowrap}}
.priority-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}} .priority-card{{background:#fff;border:1px solid var(--line);border-radius:26px;padding:20px;box-shadow:0 10px 28px rgba(17,40,79,.05)}} .priority-top{{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px}}
.rank{{width:36px;height:36px;display:grid;place-items:center;border-radius:13px;background:#eef4ff;color:var(--blue);font-size:13px;font-weight:900}} .flag-large{{width:44px;height:30px;object-fit:cover;border-radius:6px;border:1px solid #d8e0ef}} .priority-card h3{{margin:0;font-size:20px;color:var(--navy)}} .priority-card p{{margin:8px 0 14px;color:var(--sub);font-size:13px;line-height:1.55;min-height:36px}} .priority-bottom{{display:flex;justify-content:space-between;align-items:center;padding-top:12px;border-top:1px solid var(--line)}} .priority-bottom span{{color:var(--sub);font-size:12px;font-weight:800}} .priority-bottom strong{{color:var(--rose);font-size:22px}}
.table-card{{overflow:hidden}} .table-title{{padding:24px 24px 12px;display:flex;justify-content:space-between;align-items:end;gap:16px}} .table-wrap{{overflow-x:auto}} table{{width:100%;border-collapse:collapse;font-size:13px}} th{{padding:15px 14px;background:#f8fbff;color:#4e617d;font-size:13.2px;text-align:left;white-space:nowrap;border-top:1px solid var(--line);font-weight:900}} td{{padding:14px;vertical-align:top;border-top:1px solid var(--line)}} .center-cell{{text-align:center;vertical-align:middle}} .data-text{{font-size:14px;color:var(--ink)}} .table-rank{{width:29px;height:29px;display:inline-grid;place-items:center;border-radius:10px;background:#eef4ff;color:var(--blue);font-size:13px;font-weight:900}} .country-cell-wrap{{width:120px;vertical-align:middle}} .country-cell{{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:9px;min-width:92px}} .flag-table-large{{width:52px;height:36px;object-fit:cover;border-radius:6px;border:1px solid #d8e0ef;box-shadow:0 8px 18px rgba(17,40,79,.08)}} .flag-fallback{{width:52px;height:36px;display:inline-grid;place-items:center;font-size:24px}} .country-cell strong{{font-size:15px;color:var(--navy);text-align:center;line-height:1.3;word-break:keep-all}} .score-pill{{display:inline-block;min-width:52px;text-align:center;padding:7px 10px;border-radius:999px;background:#fff2f4;color:var(--rose);font-size:13px;font-weight:900}} .service-one-line{{white-space:nowrap;min-width:280px;font-size:14px;color:var(--ink);vertical-align:middle}} .reason{{min-width:240px;line-height:1.7;color:var(--sub);font-size:13.6px}} .reason strong{{color:var(--navy);font-weight:900;font-size:13.8px}}
.note{{margin-top:26px;padding:26px;border-radius:28px;background:linear-gradient(135deg,#10213d,#17356d);color:rgba(255,255,255,.88);box-shadow:var(--shadow);line-height:1.7;font-size:14px}} .note strong{{color:#a7f3d0;font-size:15px}}
@media(max-width:940px){{.overview-grid,.priority-grid{{grid-template-columns:1fr}}.method-steps{{grid-template-columns:1fr}}.section-head,.table-title{{flex-direction:column;align-items:flex-start}}.hero-plain p,.muted,.service-one-line{{white-space:normal}}}}
</style>
</head>
<body>
<div class="shell">
<nav class="nav"><div class="brand"><div class="logo">H</div>HealthODA Insight</div><div class="team-pill">TEAM 0514_Lab</div></nav>
<section class="hero-plain"><div class="hero-badge"><span class="hero-dot"></span> KOICA 공공데이터 + World Bank 보건지표 기반 분석</div><h1>보건의료 ODA의 수요와 공백을 데이터로 찾다</h1><p>국가별 KOICA 보건지원 이력과 국제 보건지표를 결합해 보건의료 ODA 수요-지원 불균형 가능성을 탐색하고, 국가별 맞춤형 디지털헬스·보건사업 유형을 제안합니다.</p></section>
<section class="overview-grid"><div class="card method-card"><span class="eyebrow">Enhanced Analysis Method</span><h2>고도화 분석 방식 요약</h2><p>KOICA 보건 ODA 사업 833건과 World Bank 보건지표를 결합하여 보건수요 점수, KOICA 보건지원 점수, 수요-지원 불균형 점수를 산출했습니다.</p><div class="method-steps"><div class="method-step"><b>1</b><span>KOICA 데이터와 보건지표 병합</span></div><div class="method-step"><b>2</b><span>산모·아동·감염병·의료자원 점수화</span></div><div class="method-step"><b>3</b><span>ML/설명가능성 기반 추천 근거 생성</span></div></div></div><aside class="metric-stack"><div class="card metric"><label>Filtered Health ODA Projects</label><strong>833</strong><p>KOICA ODA 실적보고 로데이터에서 보건·의료 관련 사업을 탐색적으로 필터링했습니다.</p></div><div class="card metric"><label>Enhanced Candidate Countries</label><strong>{len(webdf)}</strong><p>보건지표와 KOICA 보건지원 수준을 결합해 우선검토 후보 국가를 도출했습니다.</p></div></aside></section>
<section class="section"><div class="section-head"><div><span class="eyebrow">Priority Snapshot</span><h2>우선검토 상위 국가</h2></div><p class="muted">상위 국가는 정책 판단이 아니라 공공데이터 기반 추가 검토 후보입니다.</p></div><div class="priority-grid">{''.join(top_cards)}</div></section>
<section class="section table-card"><div class="table-title"><div><span class="eyebrow">Enhanced Recommendation Table</span><h2>보건지표 결합 국가별 추천 결과</h2></div><p class="muted">상위 12개 국가 표시</p></div><div class="table-wrap"><table><thead><tr><th>순위</th><th>국가</th><th>보건사업</th><th>보건수요</th><th>보건지원</th><th>불균형</th><th>추천 사업 유형</th><th>추천 근거</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div></section>
<section class="note"><strong>해석상 유의사항</strong><br>본 모델은 KOICA 공공데이터와 국제 보건지표를 결합한 탐색적 의사결정 보조 모델입니다. 일부 국가는 World Bank 최신 보건지표가 제한적일 수 있으므로 최종 정책판단이 아니라 추가 검토 후보로 해석해야 합니다.</section>
</div>
</body>
</html>
"""
    (WEB_DIR / "index.html").write_text(html_text, encoding="utf-8")

    som = df[df["country"].astype(str).str.strip().eq("소말리아")]
    if not som.empty:
        print("\n소말리아 확인:")
        print(som[["country", "country_name_wb", "countryiso3code", "health_need_score", "maternal_mortality", "infant_mortality", "life_expectancy", "enhanced_gap_score"]].to_string(index=False))

    print("\n직접 보정 완료")
    print(f"- 직접 조회 저장: {EXTERNAL_DIR / 'worldbank_direct_country_fills.csv'}")
    print(f"- 업데이트 표: {OUTPUT_TABLE_DIR / 'top20_enhanced_recommendation_table.csv'}")
    print(f"- 웹 업데이트: {WEB_DIR / 'index.html'}")

if __name__ == "__main__":
    main()
