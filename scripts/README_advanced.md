# KOICA advanced analysis scripts

실행 순서:

```powershell
python scripts/10_download_worldbank_health.py
python scripts/11_merge_worldbank_health_scores.py
python scripts/12_train_ml_priority_model.py
python scripts/13_run_shap_explainability.py
python scripts/14_before_after_effect_check.py
python scripts/15_update_dashboard_enhanced.py
```

SHAP이 설치되어 있지 않으면 13번은 permutation importance 결과를 대신 사용하면 됩니다.

선택 설치:
```powershell
pip install shap
```
