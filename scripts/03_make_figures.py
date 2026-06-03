from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

import matplotlib.font_manager as fm
import platform

if platform.system() == "Windows":
    plt.rcParams["font.family"] = "Malgun Gothic"
elif platform.system() == "Darwin":
    plt.rcParams["font.family"] = "AppleGothic"
else:
    plt.rcParams["font.family"] = "DejaVu Sans"

plt.rcParams["axes.unicode_minus"] = False

PROCESSED_DIR = Path("data/processed")
OUTPUT_FIGURE_DIR = Path("outputs/figures")
OUTPUT_FIGURE_DIR.mkdir(parents=True, exist_ok=True)

def main():
    score_path = PROCESSED_DIR / "country_health_oda_scores.csv"
    scores = pd.read_csv(score_path, encoding="utf-8-sig")

    top = scores.sort_values("oda_gap_score", ascending=False).head(15)

    # 1. ODA 공백 점수 상위 국가
    plt.figure(figsize=(10, 6))
    plt.barh(top["country"][::-1], top["oda_gap_score"][::-1])
    plt.xlabel("ODA gap score")
    plt.ylabel("Country")
    plt.title("Top countries by Health ODA gap score")
    plt.tight_layout()
    plt.savefig(OUTPUT_FIGURE_DIR / "top_oda_gap_score.png", dpi=200)
    plt.close()

    # 2. 취약성 점수 vs KOICA 보건지원 점수
    plot_df = scores.dropna(subset=["vulnerability_score", "koica_health_support_score", "oda_gap_score"])
    plt.figure(figsize=(8, 6))
    plt.scatter(plot_df["koica_health_support_score"], plot_df["vulnerability_score"], s=35)
    plt.xlabel("KOICA health support score")
    plt.ylabel("Vulnerability score")
    plt.title("Vulnerability vs KOICA health support")
    plt.tight_layout()
    plt.savefig(OUTPUT_FIGURE_DIR / "vulnerability_vs_support.png", dpi=200)
    plt.close()

    # 3. 지역별 평균 공백 점수
    if "지역(WB)" in scores.columns:
        region = (
            scores.groupby("지역(WB)", dropna=False)["oda_gap_score"]
            .mean()
            .sort_values(ascending=False)
            .dropna()
        )
        plt.figure(figsize=(10, 6))
        plt.barh(region.index[::-1], region.values[::-1])
        plt.xlabel("Mean ODA gap score")
        plt.ylabel("Region")
        plt.title("Mean Health ODA gap score by region")
        plt.tight_layout()
        plt.savefig(OUTPUT_FIGURE_DIR / "region_mean_gap_score.png", dpi=200)
        plt.close()

    print("그래프 생성 완료")
    print(f"- {OUTPUT_FIGURE_DIR / 'top_oda_gap_score.png'}")
    print(f"- {OUTPUT_FIGURE_DIR / 'vulnerability_vs_support.png'}")
    print(f"- {OUTPUT_FIGURE_DIR / 'region_mean_gap_score.png'}")

if __name__ == "__main__":
    main()
