from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import pickle
from sklearn.impute import SimpleImputer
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
OUTPUT_TABLE_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_FIGURE_DIR.mkdir(parents=True, exist_ok=True)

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
    model_path = MODEL_DIR / "health_oda_priority_rf.pkl"
    data_path = PROCESSED_DIR / "enhanced_country_health_oda_scores.csv"
    if not model_path.exists():
        raise FileNotFoundError("outputs/models/health_oda_priority_rf.pkl가 없습니다. 먼저 12_train_ml_priority_model.py를 실행하세요.")
    if not data_path.exists():
        raise FileNotFoundError("data/processed/enhanced_country_health_oda_scores.csv가 없습니다.")

    with open(model_path, "rb") as f:
        model = pickle.load(f)

    df = pd.read_csv(data_path, encoding="utf-8-sig")
    use_cols = [c for c in FEATURE_COLS if c in df.columns]
    d = df.dropna(subset=["enhanced_gap_score"]).copy()
    X = d[use_cols].apply(pd.to_numeric, errors="coerce")
    y = pd.to_numeric(d["enhanced_gap_score"], errors="coerce")
    valid = y.notna()
    X = X.loc[valid]
    d = d.loc[valid].copy()

    try:
        import shap
        # Pipeline: imputer + RF model
        imputer = model.named_steps["imputer"]
        rf = model.named_steps["model"]
        X_imp = pd.DataFrame(imputer.transform(X), columns=use_cols, index=X.index)

        explainer = shap.TreeExplainer(rf)
        shap_values = explainer.shap_values(X_imp)
        shap_abs = np.abs(shap_values).mean(axis=0)
        shap_df = pd.DataFrame({"feature": use_cols, "mean_abs_shap": shap_abs}).sort_values("mean_abs_shap", ascending=False)
        shap_df.to_csv(OUTPUT_TABLE_DIR / "shap_feature_importance.csv", index=False, encoding="utf-8-sig")

        top = shap_df.head(12).sort_values("mean_abs_shap", ascending=True)
        plt.figure(figsize=(9, 6))
        plt.barh(top["feature"], top["mean_abs_shap"])
        plt.xlabel("Mean |SHAP value|")
        plt.title("SHAP 기반 변수 영향도")
        plt.tight_layout()
        plt.savefig(OUTPUT_FIGURE_DIR / "shap_feature_importance.png", dpi=220)
        plt.close()

        print("SHAP 분석 완료")
        print(f"- {OUTPUT_TABLE_DIR / 'shap_feature_importance.csv'}")
        print(f"- {OUTPUT_FIGURE_DIR / 'shap_feature_importance.png'}")

    except Exception as e:
        print("SHAP 실행 실패 또는 shap 미설치:", e)
        print("대신 12_train_ml_priority_model.py에서 생성한 permutation importance를 사용하세요.")
        print("설치하려면: pip install shap")

if __name__ == "__main__":
    main()
