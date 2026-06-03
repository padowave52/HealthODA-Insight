from pathlib import Path

WEB_DIR = Path("web")
index_path = WEB_DIR / "index.html"

if not index_path.exists():
    raise FileNotFoundError("web/index.html 파일이 없습니다.")

html = index_path.read_text(encoding="utf-8")

# 최신 대시보드에서 나이지리아/마다가스카르가 🌐 fallback으로 뜨는 경우,
# 화면에 표시되는 국가명 기준으로 국기 이미지를 직접 삽입합니다.
replacements = {
    '<span class="flag-fallback">🌐</span><strong>나이지리아</strong>':
    '<img class="flag-table-large" src="https://flagcdn.com/w80/ng.png" alt="나이지리아 국기" loading="lazy"><strong>나이지리아</strong>',

    '<span class="flag-fallback">🌐</span><strong>마다가스카르</strong>':
    '<img class="flag-table-large" src="https://flagcdn.com/w80/mg.png" alt="마다가스카르 국기" loading="lazy"><strong>마다가스카르</strong>',

    '<span class="flag-fallback">🌐</span><strong>마 Madagascar</strong>':
    '<img class="flag-table-large" src="https://flagcdn.com/w80/mg.png" alt="마다가스카르 국기" loading="lazy"><strong>마다가스카르</strong>',
}

changed = False
for old, new in replacements.items():
    if old in html:
        html = html.replace(old, new)
        changed = True

# 혹시 상위 카드에 뜨는 경우도 대비
card_replacements = {
    '<span class="flag-fallback">🌐</span></div>\n          <h3>나이지리아</h3>':
    '<img class="flag-large" src="https://flagcdn.com/w80/ng.png" alt="나이지리아 국기" loading="lazy"></div>\n          <h3>나이지리아</h3>',

    '<span class="flag-fallback">🌐</span></div>\n          <h3>마다가스카르</h3>':
    '<img class="flag-large" src="https://flagcdn.com/w80/mg.png" alt="마다가스카르 국기" loading="lazy"></div>\n          <h3>마다가스카르</h3>',
}
for old, new in card_replacements.items():
    if old in html:
        html = html.replace(old, new)
        changed = True

index_path.write_text(html, encoding="utf-8")

print("국기 패치 완료")
print("- 나이지리아: NG")
print("- 마다가스카르: MG")
print("브라우저에서 web/index.html을 새로고침하세요.")
if not changed:
    print("참고: 기존 HTML에서 fallback 패턴을 찾지 못했습니다. 이 경우 생성 스크립트의 COUNTRY_CODE_MAP에 아래 두 줄을 추가하세요:")
    print('"나이지리아": "ng",')
    print('"마다가스카르": "mg",')
