# HealthODA Insight starter

## 1. 폴더 목적
- data/raw: 공공데이터포털에서 받은 원본 CSV 10개 넣기
- data/interim: 중간 전처리 파일 저장
- data/processed: 분석용 최종 CSV 저장
- data/external: World Bank / WHO 등 외부 보건지표 저장
- outputs/figures: 그래프 저장
- outputs/tables: 표 저장
- outputs/reports: 국가별 자동 리포트 저장
- scripts: 실행용 Python 코드
- notebooks: 탐색 분석 노트북
- web: 웹서비스 코드
- docs: 기획서, 화면설계, 데이터 설명서

## 2. 실행 순서
```bash
pip install -r requirements.txt
python scripts/00_check_data.py
python scripts/01_prepare_koica.py
```

## 3. 원본 파일
공공데이터포털에서 받은 KOICA CSV 파일 10개를 data/raw 폴더에 그대로 넣으면 됩니다.
