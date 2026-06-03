from pathlib import Path
import json
import pickle
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.inspection import permutation_importance
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import platform

if platform.system() == "Windows":
    plt.rcParams["font.family"] = "Malgun Gothic"
elif platform.system() == "Darwin":
    plt.rcParams["font.family"] = "AppleGothic"
plt.rcParams["axes.unicode_minus"] = False

PROCESSED_DIR = Path("data/processed")
OUTPUT_TABLE_DIR = Path("outputs/tables")
OUTPUT_FIGURE_DIR = Path("outputs/figures")
MODEL_DIR = Path("outputs/models")
for d in [OUTPUT_TABLE_DIR, OUTPUT_FIGURE_DIR, MODEL_DIR]:
    d.mkdir(parents=True, exist_ok=True)

FEATURE_COLS = [
    "vulnerability_score",
    "koica_health_support_score",
    "life_expectancy",
    "infant_mortality",
    "under5_mortality",
    "maternal_mortality",
    "physicians_per_1000",
    "nurses_midwives_per_1000",
    "hospital_beds_per_1000",
    "dpt_immunization",
    "measles_immunization",
    "tb_incidence",
    "health_expenditure_pc",
    "health_project_count",
]

def main():
    path = PROCESSED_DIR / "enhanced_country_health_oda_scores.csv"
    if not path.exists():
        raise FileNotFoundError("data/processed/enhanced_country_health_oda_scores.csv가 없습니다. 먼저 11_merge_worldbank_health_scores.py를 실행하세요.")

    df = pd.read_csv(path, encoding="utf-8-sig")
    use_cols = [c for c in FEATURE_COLS if c in df.columns]
    model_df = df.dropna(subset=["enhanced_gap_score"]).copy()

    X = model_df[use_cols].apply(pd.to_numeric, errors="coerce")
    y = pd.to_numeric(model_df["enhanced_gap_score"], errors="coerce")

    valid = y.notna()
    X = X.loc[valid]
    y = y.loc[valid]
    model_df = model_df.loc[valid].copy()

    # This is an MVP predictive model that learns the enhanced priority score.
    # It is not yet a causal outcome model.
    rf = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("model", RandomForestRegressor(n_estimators=500, random_state=42, min_samples_leaf=2))
    ])

    cv = KFold(n_splits=min(5, len(X)), shuffle=True, random_state=42)
    pred = cross_val_predict(rf, X, y, cv=cv)

    metrics = {
        "model_type": "RandomForestRegressor",
        "target": "enhanced_gap_score",
        "note": "MVP model learns the data-derived priority score, not causal health outcome.",
        "n_samples": int(len(X)),
        "n_features": int(len(use_cols)),
        "mae_cv": float(mean_absolute_error(y, pred)),
        "r2_cv": float(r2_score(y, pred)),
        "features": use_cols,
    }

    rf.fit(X, y)
    with open(MODEL_DIR / "health_oda_priority_rf.pkl", "wb") as f:
        pickle.dump(rf, f)

    model_df["ml_predicted_gap_score"] = rf.predict(X)
    model_df[["country", "enhanced_gap_score", "ml_predicted_gap_score"] + use_cols].to_csv(
        OUTPUT_TABLE_DIR / "ml_gap_score_predictions.csv",
        index=False,
        encoding="utf-8-sig"
    )

    # Permutation importance as explainable AI baseline
    result = permutation_importance(rf, X, y, n_repeats=30, random_state=42, scoring="neg_mean_absolute_error")
    imp = pd.DataFrame({
        "feature": use_cols,
        "importance_mean": result.importances_mean,
        "importance_std": result.importances_std,
    }).sort_values("importance_mean", ascending=False)
    imp.to_csv(OUTPUT_TABLE_DIR / "ml_permutation_importance.csv", index=False, encoding="utf-8-sig")

    with open(OUTPUT_TABLE_DIR / "ml_model_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)

    # Figure
    top = imp.head(12).sort_values("importance_mean", ascending=True)
    plt.figure(figsize=(9, 6))
    plt.barh(top["feature"], top["importance_mean"])
    plt.xlabel("Permutation importance")
    plt.title("보건의료 ODA 우선검토 점수 예측모델 변수 중요도")
    plt.tight_layout()
    plt.savefig(OUTPUT_FIGURE_DIR / "ml_feature_importance.png", dpi=220)
    plt.close()

    print("ML 모델 학습 및 설명가능성 분석 완료")
    print(f"- {MODEL_DIR / 'health_oda_priority_rf.pkl'}")
    print(f"- {OUTPUT_TABLE_DIR / 'ml_model_metrics.json'}")
    print(f"- {OUTPUT_TABLE_DIR / 'ml_permutation_importance.csv'}")
    print(f"- {OUTPUT_FIGURE_DIR / 'ml_feature_importance.png'}")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
