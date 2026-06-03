from pathlib import Path
import pandas as pd
import numpy as np
import re, html, shutil

PROCESSED_DIR=Path('data/processed'); EXTERNAL_DIR=Path('data/external'); OUTPUT_TABLE_DIR=Path('outputs/tables')
OUTPUT_FIGURE_DIR=Path('outputs/figures'); WEB_DIR=Path('web'); ASSET_DIR=WEB_DIR/'assets'
for d in [OUTPUT_TABLE_DIR, WEB_DIR, ASSET_DIR]: d.mkdir(parents=True, exist_ok=True)

KOR_TO_WB={
 '남수단':'South Sudan','소말리아':'Somalia','중앙아프리카':'Central African Republic','중앙아프리카공화국':'Central African Republic',
 '차드':'Chad','에리트레아':'Eritrea','기니비사우':'Guinea-Bissau','기니':'Guinea','부룬디':'Burundi','부르키나파소':'Burkina Faso','부르키나 파소':'Burkina Faso',
 '말리':'Mali','예멘':'Yemen, Rep.','니제르':'Niger','콩고민주공화국':'Congo, Dem. Rep.','콩고 민주 공화국':'Congo, Dem. Rep.',
 '콩고공화국':'Congo, Rep.','콩고':'Congo, Rep.','수단':'Sudan','모잠비크':'Mozambique','시에라리온':'Sierra Leone','라이베리아':'Liberia',
 '아프가니스탄':'Afghanistan','아이티':'Haiti','에티오피아':'Ethiopia','우간다':'Uganda','탄자니아':'Tanzania','케냐':'Kenya','르완다':'Rwanda',
 '가나':'Ghana','세네갈':'Senegal','나이지리아':'Nigeria','카메룬':'Cameroon','베냉':'Benin','토고':'Togo','마다가스카르':'Madagascar',
 '말라위':'Malawi','잠비아':'Zambia','짐바브웨':'Zimbabwe','라오스':'Lao PDR','캄보디아':'Cambodia','베트남':'Viet Nam','네팔':'Nepal',
 '방글라데시':'Bangladesh','파키스탄':'Pakistan','필리핀':'Philippines','몽골':'Mongolia','스리랑카':'Sri Lanka','인도네시아':'Indonesia','미얀마':'Myanmar',
 '우즈베키스탄':'Uzbekistan','키르기스스탄':'Kyrgyz Republic','타지키스탄':'Tajikistan'}
WB_ALIAS={'Yemen':'Yemen, Rep.','Laos':'Lao PDR','Vietnam':'Viet Nam','Congo (Democratic Republic of the)':'Congo, Dem. Rep.','Congo (Republic of the)':'Congo, Rep.'}
COUNTRY_CODE_MAP={
 '남수단':'ss','소말리아':'so','중앙아프리카':'cf','중앙아프리카공화국':'cf','차드':'td','에리트레아':'er','기니비사우':'gw','기니':'gn',
 '부룬디':'bi','부르키나파소':'bf','부르키나 파소':'bf','말리':'ml','예멘':'ye','니제르':'ne','콩고민주공화국':'cd','콩고 민주 공화국':'cd',
 '콩고공화국':'cg','콩고':'cg','수단':'sd','모잠비크':'mz','시에라리온':'sl','라이베리아':'lr','아프가니스탄':'af','아이티':'ht',
 '에티오피아':'et','우간다':'ug','탄자니아':'tz','케냐':'ke','르완다':'rw','가나':'gh','세네갈':'sn','나이지리아':'ng','카메룬':'cm',
 '베냉':'bj','토고':'tg','마다가스카르':'mg','말라위':'mw','잠비아':'zm','짐바브웨':'zw','캄보디아':'kh','라오스':'la','베트남':'vn',
 '네팔':'np','방글라데시':'bd','파키스탄':'pk','필리핀':'ph','몽골':'mn','스리랑카':'lk','인도네시아':'id','미얀마':'mm',
 '우즈베키스탄':'uz','키르기스스탄':'kg','타지키스탄':'tj'}
HEALTH_COLS=['life_expectancy','infant_mortality','under5_mortality','maternal_mortality','physicians_per_1000','nurses_midwives_per_1000','hospital_beds_per_1000','dpt_immunization','measles_immunization','tb_incidence','health_expenditure_pc']

def norm(x): return str(x).strip().lower().replace('&','and')
def minmax_high(s):
    s=pd.to_numeric(s,errors='coerce')
    return pd.Series(np.nan,index=s.index) if s.notna().sum()<2 or s.max()==s.min() else (s-s.min())/(s.max()-s.min())*100
def minmax_low(s):
    s=pd.to_numeric(s,errors='coerce')
    return pd.Series(np.nan,index=s.index) if s.notna().sum()<2 or s.max()==s.min() else (s.max()-s)/(s.max()-s.min())*100
def fmt_num(x,digits=1):
    try:
        return '-' if pd.isna(x) else f'{float(x):.{digits}f}'
    except Exception: return '-'
def flag_img(country,size='w80',cls='flag-table-large'):
    code=COUNTRY_CODE_MAP.get(str(country).strip()); alt=html.escape(str(country))
    return f'<img class="{cls}" src="https://flagcdn.com/{size}/{code}.png" alt="{alt} 국기" loading="lazy">' if code else '<span class="flag-fallback">🌐</span>'
def recommendation(row):
    maternal=row.get('maternal_mortality',np.nan); infant=row.get('infant_mortality',np.nan); tb=row.get('tb_incidence',np.nan); dpt=row.get('dpt_immunization',np.nan); beds=row.get('hospital_beds_per_1000',np.nan); docs=row.get('physicians_per_1000',np.nan); gap=row.get('enhanced_gap_score',np.nan)
    if pd.notna(maternal) and pd.notna(infant) and maternal>=300 and infant>=35: return '모자보건·아동건강 디지털 모니터링'
    if pd.notna(tb) and tb>=150: return '감염병 대응·결핵 관리 대시보드'
    if pd.notna(dpt) and dpt<80: return '예방접종 추적·지역보건 알림 시스템'
    if (pd.notna(beds) and beds<1.0) or (pd.notna(docs) and docs<0.5): return '의료인프라·의료인력 역량강화'
    if pd.notna(gap) and gap>=70: return '보건의료 ODA 우선 파일럿 사업'
    return '기존 보건사업 성과 모니터링'
def reason_html(row):
    hp=[('산모사망률','maternal_mortality'),('영아사망률','infant_mortality'),('기대수명','life_expectancy'),('의사 수','physicians_per_1000'),('병상 수','hospital_beds_per_1000'),('DPT 예방접종률','dpt_immunization'),('결핵 발생률','tb_incidence'),('보건수요 점수','health_need_score'),('불균형 점수','enhanced_gap_score')]
    lines=[]
    for label,col in hp:
        if col in row and pd.notna(row[col]): lines.append(f'<strong>{label}</strong> {fmt_num(row[col])}')
    if lines: return '<br>'.join(lines)
    for label,col in [('취약국가 지수','취약국가 지수'),('빈곤율','빈곤율'),('HDI','인간개발지수'),('KOICA 보건사업 수','health_project_count'),('기존 ODA 공백 점수','oda_gap_score'),('불균형 점수','enhanced_gap_score')]:
        if col in row and pd.notna(row[col]): lines.append(f'<strong>{label}</strong> {fmt_num(row[col])}')
    lines.append('<strong>보건지표</strong> World Bank 매칭/최신값 추가 필요')
    return '<br>'.join(lines)

def main():
    score_path=PROCESSED_DIR/'country_health_oda_scores.csv'; wb_path=EXTERNAL_DIR/'worldbank_health_indicators_latest.csv'
    if not score_path.exists(): raise FileNotFoundError('data/processed/country_health_oda_scores.csv가 없습니다.')
    if not wb_path.exists(): raise FileNotFoundError('data/external/worldbank_health_indicators_latest.csv가 없습니다. 먼저 10_download_worldbank_health.py 실행')
    scores=pd.read_csv(score_path,encoding='utf-8-sig'); wb=pd.read_csv(wb_path,encoding='utf-8-sig')
    def resolve(row):
        kor=str(row.get('country','')).strip()
        if kor in KOR_TO_WB: return KOR_TO_WB[kor]
        wb_col=row.get('국가명(WB)',None)
        if pd.notna(wb_col) and str(wb_col).strip() and str(wb_col).strip().lower()!='nan':
            raw=str(wb_col).strip(); return WB_ALIAS.get(raw,raw)
        return kor
    scores['wb_merge_name_fixed']=scores.apply(resolve,axis=1); scores['_key']=scores['wb_merge_name_fixed'].map(norm); wb['_key']=wb['country_name_wb'].map(norm)
    merged=scores.merge(wb,on='_key',how='left',suffixes=('','_wb'))
    for c in HEALTH_COLS:
        if c in merged.columns: merged[c]=pd.to_numeric(merged[c],errors='coerce')
        else: merged[c]=np.nan
    parts=[]
    for c in ['infant_mortality','under5_mortality','maternal_mortality','tb_incidence']: parts.append(minmax_high(merged[c]))
    for c in ['life_expectancy','physicians_per_1000','nurses_midwives_per_1000','hospital_beds_per_1000','dpt_immunization','measles_immunization','health_expenditure_pc']: parts.append(minmax_low(merged[c]))
    merged['health_need_score']=pd.concat(parts,axis=1).mean(axis=1)
    merged['enhanced_gap_score']=merged['health_need_score']*0.55+merged['vulnerability_score']*0.25+(100-merged['koica_health_support_score'])*0.20
    merged['enhanced_gap_score']=merged['enhanced_gap_score'].fillna(merged['oda_gap_score'])
    merged['enhanced_recommended_service']=merged.apply(recommendation,axis=1)
    merged['enhanced_recommendation_reason']=merged.apply(lambda r: re.sub('<[^>]+>',' / ',reason_html(r)),axis=1)
    merged.to_csv(PROCESSED_DIR/'enhanced_country_health_oda_scores.csv',index=False,encoding='utf-8-sig')
    top_cols=['country','국가명(WB)','country_name_wb','wb_merge_name_fixed','countryiso3code','health_project_count','vulnerability_score','health_need_score','koica_health_support_score','oda_gap_score','enhanced_gap_score','life_expectancy','infant_mortality','under5_mortality','maternal_mortality','physicians_per_1000','hospital_beds_per_1000','dpt_immunization','tb_incidence','enhanced_recommended_service','enhanced_recommendation_reason']
    top_cols=[c for c in top_cols if c in merged.columns]
    top20=merged.sort_values('enhanced_gap_score',ascending=False).head(20)[top_cols]
    top20.to_csv(OUTPUT_TABLE_DIR/'top20_enhanced_recommendation_table.csv',index=False,encoding='utf-8-sig')
    missing=merged[merged['country_name_wb'].isna()|merged['health_need_score'].isna()][['country','국가명(WB)','wb_merge_name_fixed','country_name_wb','health_need_score','oda_gap_score','enhanced_gap_score']]
    missing.to_csv(OUTPUT_TABLE_DIR/'missing_or_partial_worldbank_health_after_fix.csv',index=False,encoding='utf-8-sig')
    for fname in ['ml_feature_importance.png','shap_feature_importance.png']:
        if (OUTPUT_FIGURE_DIR/fname).exists(): shutil.copy2(OUTPUT_FIGURE_DIR/fname,ASSET_DIR/fname)
    df=top20.reset_index(drop=True)
    top_cards=[]
    for i,(_,r) in enumerate(df.head(3).iterrows(),start=1):
        country=str(r.get('country',''))
        top_cards.append(f'''<article class="priority-card"><div class="priority-top"><span class="rank">0{i}</span>{flag_img(country,'w80','flag-large')}</div><h3>{html.escape(country)}</h3><p>{html.escape(str(r.get('enhanced_recommended_service','')))}</p><div class="priority-bottom"><span>고도화 불균형 점수</span><strong>{fmt_num(r.get('enhanced_gap_score'))}</strong></div></article>''')
    rows=[]
    for i,(_,r) in enumerate(df.head(12).iterrows(),start=1):
        country=str(r.get('country','')); count=int(r.get('health_project_count',0)) if pd.notna(r.get('health_project_count',0)) else 0
        rows.append(f'''<tr><td class="center-cell"><span class="table-rank">{i}</span></td><td class="country-cell-wrap"><div class="country-cell">{flag_img(country)}<strong>{html.escape(country)}</strong></div></td><td class="center-cell data-text">{count}</td><td class="center-cell data-text">{fmt_num(r.get('health_need_score'))}</td><td class="center-cell data-text">{fmt_num(r.get('koica_health_support_score'))}</td><td class="center-cell"><span class="score-pill">{fmt_num(r.get('enhanced_gap_score'))}</span></td><td class="service-one-line">{html.escape(str(r.get('enhanced_recommended_service','')))}</td><td class="reason">{reason_html(r)}</td></tr>''')
    feature_img='shap_feature_importance.png' if (ASSET_DIR/'shap_feature_importance.png').exists() else 'ml_feature_importance.png'
    feature_section=f'''<section class="section viz-card"><span class="eyebrow">Explainable AI</span><h2>모델 변수 중요도</h2><p class="muted">우선검토 점수 예측에 영향을 준 주요 변수를 확인합니다.</p><img src="assets/{feature_img}" alt="모델 변수 중요도"></section>''' if (ASSET_DIR/feature_img).exists() else ''
    css='''<style>:root{--bg:#f6f8fc;--surface:#fff;--ink:#10213d;--sub:#66748b;--line:#e7ecf4;--blue:#2a63f6;--navy:#11284f;--rose:#eb4d6d;--shadow:0 18px 42px rgba(17,40,79,.08)}*{box-sizing:border-box}body{margin:0;font-family:"Pretendard","Malgun Gothic",Arial,sans-serif;color:var(--ink);background:radial-gradient(circle at 10% 4%,rgba(42,99,246,.08),transparent 24%),radial-gradient(circle at 90% 5%,rgba(16,185,129,.08),transparent 22%),var(--bg)}.shell{width:min(1180px,calc(100% - 42px));margin:0 auto;padding-bottom:40px}.nav{height:66px;display:flex;align-items:center;justify-content:space-between}.brand{display:flex;align-items:center;gap:10px;font-weight:850;color:var(--navy);font-size:15px}.logo{width:34px;height:34px;border-radius:12px;background:linear-gradient(135deg,#2a63f6,#0ea5e9);color:#fff;display:grid;place-items:center;font-weight:900}.team-pill{padding:9px 14px;border:1px solid rgba(42,99,246,.14);background:rgba(255,255,255,.86);border-radius:999px;color:var(--navy);font-size:12px;font-weight:900}.hero-plain{padding:18px 2px 6px}.hero-badge{display:inline-flex;align-items:center;gap:8px;padding:7px 11px;border-radius:999px;background:#eef4ff;color:var(--blue);font-size:11.5px;font-weight:850;border:1px solid #dfe9ff;margin-bottom:12px}.hero-dot{width:7px;height:7px;border-radius:50%;background:var(--blue)}.hero-plain h1{margin:0;color:var(--navy);font-size:clamp(28px,4.2vw,48px);line-height:1.16;letter-spacing:-.06em;font-weight:930}.hero-plain p{margin:12px 0 0;color:var(--sub);font-size:13.6px;line-height:1.65;white-space:nowrap}.overview-grid{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(280px,.75fr);gap:18px;margin-top:20px;align-items:stretch}.card,.viz-card,.table-card{background:var(--surface);border:1px solid var(--line);border-radius:30px;box-shadow:var(--shadow)}.method-card{padding:28px 28px 20px}.eyebrow{display:block;color:var(--blue);font-size:12px;font-weight:900;letter-spacing:.08em;text-transform:uppercase;margin-bottom:10px}h2{margin:0;color:var(--navy);font-size:clamp(22px,2.5vw,30px);line-height:1.22;letter-spacing:-.045em;font-weight:900}.method-card>p{margin:12px 0 0;color:var(--sub);font-size:13.8px;line-height:1.68}.method-steps{margin-top:18px;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.method-step{background:#f9fbff;border:1px solid var(--line);border-radius:20px;padding:16px 14px}.method-step b{display:block;color:var(--blue);font-size:18px;margin-bottom:8px}.method-step span{color:var(--sub);font-size:13px;line-height:1.5}.metric-stack{display:grid;gap:14px}.metric{padding:22px}.metric label{display:block;color:var(--sub);font-weight:820;font-size:12px;margin-bottom:8px}.metric strong{display:block;color:var(--navy);font-size:32px;line-height:1;letter-spacing:-.05em}.metric p{margin:10px 0 0;color:var(--sub);line-height:1.56;font-size:13.3px}.section{margin-top:28px}.section-head{display:flex;justify-content:space-between;gap:20px;align-items:end;margin-bottom:14px}.muted{margin:0;color:var(--sub);line-height:1.58;font-size:13.4px;white-space:nowrap}.priority-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.priority-card{background:#fff;border:1px solid var(--line);border-radius:26px;padding:20px;box-shadow:0 10px 28px rgba(17,40,79,.05)}.priority-top{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px}.rank{width:36px;height:36px;display:grid;place-items:center;border-radius:13px;background:#eef4ff;color:var(--blue);font-size:13px;font-weight:900}.flag-large{width:44px;height:30px;object-fit:cover;border-radius:6px;border:1px solid #d8e0ef}.priority-card h3{margin:0;font-size:20px;color:var(--navy)}.priority-card p{margin:8px 0 14px;color:var(--sub);font-size:13px;line-height:1.55;min-height:36px}.priority-bottom{display:flex;justify-content:space-between;align-items:center;padding-top:12px;border-top:1px solid var(--line)}.priority-bottom span{color:var(--sub);font-size:12px;font-weight:800}.priority-bottom strong{color:var(--rose);font-size:22px}.viz-card{padding:18px}.viz-card img{width:100%;display:block;border-radius:18px;border:1px solid var(--line);background:#fff}.table-card{overflow:hidden}.table-title{padding:24px 24px 12px;display:flex;justify-content:space-between;align-items:end;gap:16px}.table-wrap{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:13px}th{padding:15px 14px;background:#f8fbff;color:#4e617d;font-size:13.2px;text-align:left;white-space:nowrap;border-top:1px solid var(--line);font-weight:900}td{padding:14px;vertical-align:top;border-top:1px solid var(--line)}.center-cell{text-align:center;vertical-align:middle}.data-text{font-size:14px;color:var(--ink)}.table-rank{width:29px;height:29px;display:inline-grid;place-items:center;border-radius:10px;background:#eef4ff;color:var(--blue);font-size:13px;font-weight:900}.country-cell-wrap{width:120px;vertical-align:middle}.country-cell{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:9px;min-width:92px}.flag-table-large{width:52px;height:36px;object-fit:cover;border-radius:6px;border:1px solid #d8e0ef;box-shadow:0 8px 18px rgba(17,40,79,.08)}.flag-fallback{width:52px;height:36px;display:inline-grid;place-items:center;font-size:24px}.country-cell strong{font-size:15px;color:var(--navy);text-align:center;line-height:1.3;word-break:keep-all}.score-pill{display:inline-block;min-width:52px;text-align:center;padding:7px 10px;border-radius:999px;background:#fff2f4;color:var(--rose);font-size:13px;font-weight:900}.service-one-line{white-space:nowrap;min-width:280px;font-size:14px;color:var(--ink);vertical-align:middle}.reason{min-width:240px;line-height:1.7;color:var(--sub);font-size:13.6px}.reason strong{color:var(--navy);font-weight:900;font-size:13.8px}.note{margin-top:26px;padding:26px;border-radius:28px;background:linear-gradient(135deg,#10213d,#17356d);color:rgba(255,255,255,.88);box-shadow:var(--shadow);line-height:1.7;font-size:14px}.note strong{color:#a7f3d0;font-size:15px}@media(max-width:940px){.overview-grid,.priority-grid{grid-template-columns:1fr}.method-steps{grid-template-columns:1fr}.section-head,.table-title{flex-direction:column;align-items:flex-start}.hero-plain p,.muted,.service-one-line{white-space:normal}}</style>'''
    html_text=f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>HealthODA Insight</title><meta name="viewport" content="width=device-width, initial-scale=1">{css}</head><body><div class="shell"><nav class="nav"><div class="brand"><div class="logo">H</div>HealthODA Insight</div><div class="team-pill">TEAM 0514_Lab</div></nav><section class="hero-plain"><div class="hero-badge"><span class="hero-dot"></span> KOICA 공공데이터 + World Bank 보건지표 기반 분석</div><h1>보건의료 ODA의 수요와 공백을 데이터로 찾다</h1><p>국가별 KOICA 보건지원 이력과 국제 보건지표를 결합해 보건의료 ODA 수요-지원 불균형 가능성을 탐색하고, 국가별 맞춤형 디지털헬스·보건사업 유형을 제안합니다.</p></section><section class="overview-grid"><div class="card method-card"><span class="eyebrow">Enhanced Analysis Method</span><h2>고도화 분석 방식 요약</h2><p>KOICA 보건 ODA 사업 833건과 World Bank 보건지표를 결합하여 보건수요 점수, KOICA 보건지원 점수, 수요-지원 불균형 점수를 산출했습니다.</p><div class="method-steps"><div class="method-step"><b>1</b><span>KOICA 데이터와 보건지표 병합</span></div><div class="method-step"><b>2</b><span>산모·아동·감염병·의료자원 점수화</span></div><div class="method-step"><b>3</b><span>ML/설명가능성 기반 추천 근거 생성</span></div></div></div><aside class="metric-stack"><div class="card metric"><label>Filtered Health ODA Projects</label><strong>833</strong><p>KOICA ODA 실적보고 로데이터에서 보건·의료 관련 사업을 탐색적으로 필터링했습니다.</p></div><div class="card metric"><label>Enhanced Candidate Countries</label><strong>{len(df)}</strong><p>보건지표와 KOICA 보건지원 수준을 결합해 우선검토 후보 국가를 도출했습니다.</p></div></aside></section><section class="section"><div class="section-head"><div><span class="eyebrow">Priority Snapshot</span><h2>우선검토 상위 국가</h2></div><p class="muted">상위 국가는 정책 판단이 아니라 공공데이터 기반 추가 검토 후보입니다.</p></div><div class="priority-grid">{''.join(top_cards)}</div></section>{feature_section}<section class="section table-card"><div class="table-title"><div><span class="eyebrow">Enhanced Recommendation Table</span><h2>보건지표 결합 국가별 추천 결과</h2></div><p class="muted">상위 12개 국가 표시</p></div><div class="table-wrap"><table><thead><tr><th>순위</th><th>국가</th><th>보건사업</th><th>보건수요</th><th>보건지원</th><th>불균형</th><th>추천 사업 유형</th><th>추천 근거</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div></section><section class="note"><strong>해석상 유의사항</strong><br>본 모델은 KOICA 공공데이터와 국제 보건지표를 결합한 탐색적 의사결정 보조 모델입니다. 보건지표가 없는 국가는 기존 KOICA·개발취약성 기반 점수를 임시 보완값으로 표시하며, 추가 매칭이 필요합니다.</section></div></body></html>'''
    (WEB_DIR/'index.html').write_text(html_text,encoding='utf-8')
    print('누락 보건지표/국기 보정 완료')
    print(f"- 업데이트 표: {OUTPUT_TABLE_DIR/'top20_enhanced_recommendation_table.csv'}")
    print(f"- 누락 확인표: {OUTPUT_TABLE_DIR/'missing_or_partial_worldbank_health_after_fix.csv'}")
    print(f"- 웹 업데이트: {WEB_DIR/'index.html'}")

if __name__=='__main__': main()
