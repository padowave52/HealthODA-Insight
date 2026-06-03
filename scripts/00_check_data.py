from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")

def read_csv_safely(path: Path, nrows=None):
    encodings = ["utf-8-sig", "cp949", "euc-kr", "utf-8"]
    last_error = None
    for enc in encodings:
        try:
            return pd.read_csv(path, encoding=enc, nrows=nrows)
        except Exception as e:
            last_error = e
    raise RuntimeError(f"파일을 읽지 못했습니다: {path.name}\n마지막 오류: {last_error}")

def main():
    files = sorted(RAW_DIR.glob("*.csv"))
    if not files:
        print("data/raw 폴더에 CSV 파일이 없습니다.")
        print("공공데이터포털에서 받은 KOICA CSV 10개를 data/raw에 넣어주세요.")
        return

    print(f"CSV 파일 {len(files)}개 발견\n")
    for path in files:
        df = read_csv_safely(path, nrows=5)
        print("=" * 80)
        print(path.name)
        print(f"미리보기 행/열: {df.shape}")
        print("컬럼:")
        for col in df.columns:
            print(f" - {col}")
        print()

if __name__ == "__main__":
    main()
