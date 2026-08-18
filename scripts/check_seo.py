"""배포 전 SEO·색인 정합성 점검 (개발용, 배포되지 않음).

애드센스 심사를 겨냥한 색인 정책이 실제 파일과 어긋나지 않는지 한 번에 확인한다.
`anime-semantle`의 안티패턴 #2("진단만 적어 두고 조치 없이 재신청")를 막는 장치이며,
**배포 전과 애드센스 재신청 전에 반드시 돌린다.**

문자열 검사는 오검출에 약하다 — 그 리포에서는 `grep noindex`가 본문의 "noindex"
언급까지 셌고, 이 스크립트도 처음엔 robots.txt 주석의 "이전에는 Disallow: /"를
실제 지시어로 잡았다. 그래서 메타 태그는 정규식으로 정확히 매칭하고 robots.txt는
주석줄을 걸러낸 뒤 본다.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://bdanalyzer.tyoujungzz.workers.dev"

NOINDEX_RE = re.compile(r'<meta\s+name="robots"\s+content="noindex', re.I)
CANON_RE = re.compile(r'<link\s+rel="canonical"\s+href="([^"]+)"', re.I)
DESC_RE = re.compile(r'<meta\s+name="description"\s+content="([^"]*)"', re.I)
TITLE_RE = re.compile(r"<title>(.*?)</title>", re.S)

fails = []
def check(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)

html_files = sorted(p for p in ROOT.rglob("*.html")
                    if ".git" not in p.parts and "node_modules" not in p.parts)

indexable, noindexed = [], []
for f in html_files:
    s = f.read_text(encoding="utf-8")
    (noindexed if NOINDEX_RE.search(s) else indexable).append((f, s))

rel = lambda f: str(f.relative_to(ROOT)).replace("\\", "/")

print(f"HTML {len(html_files)}개 — 색인 {len(indexable)} / noindex {len(noindexed)}\n")

print("[1] 색인 대상 페이지에 canonical·description·title 이 있는가")
canon_urls = set()
for f, s in indexable:
    name = rel(f)
    m = CANON_RE.search(s)
    check(bool(m), f"{name}: canonical")
    if m:
        canon_urls.add(m.group(1))
    d = DESC_RE.search(s)
    check(bool(d) and len(d.group(1)) >= 40, f"{name}: description (40자 이상)")
    t = TITLE_RE.search(s)
    check(bool(t) and len(t.group(1).strip()) > 0, f"{name}: title")

print("\n[2] description 이 페이지마다 다른가 (중복 = thin 신호)")
descs = [DESC_RE.search(s).group(1) for _, s in indexable if DESC_RE.search(s)]
check(len(descs) == len(set(descs)), f"description {len(descs)}개 중 고유 {len(set(descs))}개")

print("\n[3] noindex 페이지가 'noindex, follow' 인가 (follow 를 빼면 정책 페이지 링크가 끊긴다)")
for f, s in noindexed:
    check('content="noindex, follow"' in s or rel(f) == "404.html", f"{rel(f)}: noindex, follow")

print("\n[4] robots.txt 가 크롤을 허용하고 sitemap 을 가리키는가")
robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
# 주석줄은 제외한다 — 본문의 "Disallow: /" 언급까지 세면 오검출이 난다(playbook 실측 사례).
directives = [ln for ln in robots.splitlines() if ln.strip() and not ln.strip().startswith("#")]
check(not any(ln.strip() == "Disallow: /" for ln in directives), "robots.txt: 전면 Disallow 없음")
check("Allow: /" in robots, "robots.txt: Allow: /")
check(f"Sitemap: {SITE}/sitemap.xml" in robots, "robots.txt: Sitemap 선언")

print("\n[5] sitemap URL 집합 == 색인 대상 canonical 집합")
sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
sm_urls = set(re.findall(r"<loc>([^<]+)</loc>", sm))
check(sm_urls == canon_urls,
      f"sitemap {len(sm_urls)}개 vs canonical {len(canon_urls)}개")
if sm_urls != canon_urls:
    print("    sitemap에만:", sorted(sm_urls - canon_urls))
    print("    canonical에만:", sorted(canon_urls - sm_urls))

print("\n[6] sitemap 에 noindex 페이지가 섞이지 않았는가")
noindex_paths = {f"{SITE}/{rel(f)[:-5]}".replace("/index", "/") for f, _ in noindexed}
check(not (sm_urls & noindex_paths), "sitemap ∩ noindex = 공집합")

print("\n[7] changefreq 가 프로토콜 허용값인가 (오류값은 재수집을 막는다)")
allowed = {"always", "hourly", "daily", "weekly", "monthly", "yearly", "never"}
freqs = set(re.findall(r"<changefreq>([^<]+)</changefreq>", sm))
check(freqs <= allowed, f"changefreq={sorted(freqs)}")

print("\n[8] 링크가 살아 있는가 (내부 링크 → 실제 파일)")
missing = set()
for f, s in html_files and [(f, f.read_text(encoding="utf-8")) for f in html_files]:
    for href in re.findall(r'href="(/[^"#?]*)', s):
        if href.startswith("/data/") or href in ("/",):
            continue
        cands = [ROOT / href.lstrip("/"), ROOT / (href.lstrip("/") + ".html")]
        if not any(c.exists() for c in cands):
            missing.add(f"{rel(f)} -> {href}")
check(not missing, f"끊긴 내부 링크 {len(missing)}건")
for m in sorted(missing):
    print("    ", m)

print("\n[9] 애드센스 필수 페이지")
check((ROOT / "pages/privacy.html").exists(), "개인정보처리방침 존재")
priv = (ROOT / "pages/privacy.html").read_text(encoding="utf-8")
check("google.com/settings/ads" in priv, "맞춤 광고 옵트아웃 링크 (Google)")
check("optout.aboutads.info" in priv, "맞춤 광고 옵트아웃 링크 (aboutads)")
check("쿠키" in priv, "광고 쿠키 설명")
check((ROOT / "pages/about.html").exists(), "사이트 소개 존재")
check((ROOT / "pages/contact.html").exists(), "문의 존재")

print("\n[10] 색인 코퍼스 실측 (심사자가 보는 텍스트 총량)")
def rendered(s):
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s, flags=re.S | re.I)
    return re.sub(r"\s+", "", re.sub(r"<[^>]+>", " ", s))
corpus = sum(len(rendered(s)) for _, s in indexable)
print(f"  색인 대상 {len(indexable)}개 페이지 렌더 텍스트: {corpus:,}자")
check(corpus >= 28000, "코퍼스 28,000자 이상 (anime-semantle 5차 신청 기준선)")

print()
if fails:
    print(f"FAILED — {len(fails)}건")
    sys.exit(1)
print("전체 통과")
