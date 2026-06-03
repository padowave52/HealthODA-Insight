from pathlib import Path
import shutil
import re

WEB_DIR = Path("web")
DOCS_DIR = Path("docs")
index_path = WEB_DIR / "index.html"

if not index_path.exists():
    raise FileNotFoundError("web/index.html 파일이 없습니다.")

html = index_path.read_text(encoding="utf-8")

# 1) 흰색 배경 박스 라운드 줄이기
# 너무 둥근 카드/표/섹션을 조금 더 정돈된 서비스 UI 느낌으로 조정
replace_pairs = [
    ("border-radius:30px", "border-radius:20px"),
    ("border-radius: 30px", "border-radius: 20px"),
    ("border-radius:28px", "border-radius:18px"),
    ("border-radius: 28px", "border-radius: 18px"),
    ("border-radius:26px", "border-radius:18px"),
    ("border-radius: 26px", "border-radius: 18px"),
    ("border-radius:24px", "border-radius:16px"),
    ("border-radius: 24px", "border-radius: 16px"),
    ("border-radius:20px", "border-radius:14px"),
    ("border-radius: 20px", "border-radius: 14px"),
]

for old, new in replace_pairs:
    html = html.replace(old, new)

# 2) 국기 라운드 줄이기: 기존 6px/4px 계열을 2px로 조정
html = html.replace("border-radius:6px", "border-radius:2px")
html = html.replace("border-radius: 6px", "border-radius: 2px")
html = html.replace("border-radius:4px", "border-radius:2px")
html = html.replace("border-radius: 4px", "border-radius: 2px")

# 3) 카드가 너무 각져 보이지 않도록 큰 레이아웃 일부는 18~20px 유지
# 위 replace가 모든 20px을 14px로 바꾼 경우를 보정
html = html.replace(".card,.table-card{background:var(--surface);border:1px solid var(--line);border-radius:14px", 
                    ".card,.table-card{background:var(--surface);border:1px solid var(--line);border-radius:20px")
html = html.replace(".priority-card{background:#fff;border:1px solid var(--line);border-radius:18px", 
                    ".priority-card{background:#fff;border:1px solid var(--line);border-radius:18px")

# 4) 배포용 docs 폴더 생성
index_path.write_text(html, encoding="utf-8")

if DOCS_DIR.exists():
    shutil.rmtree(DOCS_DIR)
DOCS_DIR.mkdir(parents=True, exist_ok=True)

# GitHub Pages에서 /docs를 publishing source로 쓰기 위해 web 내용 복사
shutil.copy2(WEB_DIR / "index.html", DOCS_DIR / "index.html")

if (WEB_DIR / "assets").exists():
    shutil.copytree(WEB_DIR / "assets", DOCS_DIR / "assets")

# GitHub Pages Jekyll 처리 방지
(DOCS_DIR / ".nojekyll").write_text("", encoding="utf-8")

print("UI 라운드 조정 및 GitHub Pages 배포용 docs 폴더 생성 완료")
print("- 수정됨: web/index.html")
print("- 생성됨: docs/index.html")
print("- 생성됨: docs/assets/")
print("다음 단계: GitHub에 전체 프로젝트를 올리고 Pages source를 main branch /docs로 설정하세요.")
